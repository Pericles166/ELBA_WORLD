from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, BinaryIO, Callable, Mapping

from .composition import ControlPlaneConfiguration, compose_control_plane
from .contracts import REQUEST_SCHEMA, RESPONSE_SCHEMA, typed_ref, validate_document
from .protocol.errors import ControlError, ErrorDescriptor
from .protocol.framing import decode_frame, encode_frame
from .protocol.handshake import ServerHello, build_server_hello, negotiate
from .protocol.messages import CommandEnvelope
from .protocol.aliases import ConvenienceRouteResolver
from .protocol.routes import RouteCatalog, Router
from .queries.base import QueryService
from .queries.registry import QueryRegistry
from elba_world_runtime.identity import HistoricalInstant


class ControlServer:
    def __init__(
        self,
        catalog: RouteCatalog,
        hello: ServerHello,
        *,
        queries: QueryRegistry | None = None,
        command_handlers: Mapping[str, Callable[[CommandEnvelope], Any]] | None = None,
        audit_receipt_query: Callable[[Mapping[str, Any]], Any] | None = None,
    ) -> None:
        self.catalog = catalog
        self.hello = hello
        self.queries = queries or QueryRegistry()
        self.command_handlers = dict(command_handlers or {})
        self.router = Router(catalog)
        self.aliases = ConvenienceRouteResolver(catalog)
        self.audit_receipts = QueryService(
            "audit-receipt-service",
            {"query-receipts": audit_receipt_query} if audit_receipt_query is not None else None,
        )
        for entry in catalog.entries:
            if entry.kind == "query":
                self.router.bind(entry.key, lambda payload, service=entry.service_id, operation=entry.operation_id: self.queries.dispatch(str(service), str(operation), payload))
            else:
                self.router.bind(entry.key, lambda payload, command_type=entry.command_type: self._command(str(command_type), payload))
        self.router.assert_complete()

    def _command(self, command_type: str, payload: Mapping[str, Any]) -> Any:
        envelope = CommandEnvelope.from_dict(payload)
        if envelope.command_type != command_type:
            raise ControlError(ErrorDescriptor("EW-PROTO-422-COMMAND_ROUTE_MISMATCH", "COMMAND_ROUTE_MISMATCH", "Command type does not match the selected normative route."))
        handler = self.command_handlers.get(command_type)
        if handler is None:
            raise ControlError(ErrorDescriptor("EW-CAP-503-COMMAND_GATEWAY_UNAVAILABLE", "COMMAND_GATEWAY_UNAVAILABLE", "No configured gateway exposes this command."))
        return handler(envelope)

    def handle(self, method: str, path: str, payload: Mapping[str, Any]) -> Any:
        alias = self.aliases.resolve(method, path, payload)
        if alias is None:
            return self.router.dispatch(method, path, payload)
        if alias.special_handler == "audit-receipts":
            return self.audit_receipts.execute("query-receipts", alias.payload)
        if alias.path is None:
            raise ControlError(ErrorDescriptor("EW-PROTO-500-ALIAS_HANDLER_MISSING", "ALIAS_HANDLER_MISSING", "Alias has no bound handler."))
        return self.router.dispatch(alias.method, alias.path, alias.payload)


class StdioSession:
    def __init__(self, server: ControlServer, reader: BinaryIO, writer: BinaryIO) -> None:
        self.server = server
        self.reader = reader
        self.writer = writer
        self.handshake_complete = False

    def run(self) -> int:
        while True:
            try:
                message = decode_frame(self.reader)
            except EOFError:
                return 0
            except ControlError as exc:
                self._write({"session_error": exc.descriptor.code})
                return 2
            try:
                response = self._handle_message(message)
            except ControlError as exc:
                response = self._response(message, status="ERROR", payload={"error_descriptor": exc.descriptor.to_dict()}, error=exc.descriptor.code)
            self._write(response)

    def _handle_message(self, message: Mapping[str, Any]) -> dict[str, Any]:
        if not self.handshake_complete:
            result = negotiate(message, self.server.hello)
            self.handshake_complete = True
            return result
        validate_document(REQUEST_SCHEMA, dict(message))
        if message["contract_version"] != self.server.hello.contract_version:
            raise ControlError(ErrorDescriptor("EW-PROTO-409-PROTOCOL_INCOMPATIBLE", "PROTOCOL_INCOMPATIBLE", "Request contract version differs from the handshake."))
        try:
            deadline = datetime.fromisoformat(str(message["deadline"]).replace("Z", "+00:00"))
        except ValueError as exc:
            raise ControlError(ErrorDescriptor("EW-PROTO-400-PAYLOAD_INVALID", "PAYLOAD_INVALID", "Request deadline is invalid.")) from exc
        if deadline.tzinfo is None or deadline <= datetime.now(timezone.utc):
            raise ControlError(ErrorDescriptor("EW-AUTH-403-COMMAND_EXPIRED", "COMMAND_EXPIRED", "Request deadline has expired."))
        typed_ref(message["principal_context_ref"], field="principal_context_ref")
        payload = message["payload"]
        if not isinstance(payload, dict):
            raise ControlError(ErrorDescriptor("EW-PROTO-400-PAYLOAD_INVALID", "PAYLOAD_INVALID", "Request payload must be an object."))
        method_parts = str(message["method"]).split(" ", 1)
        if len(method_parts) != 2:
            raise ControlError(ErrorDescriptor("EW-PROTO-400-PAYLOAD_INVALID", "PAYLOAD_INVALID", "Request method must be '<VERB> <NORMATIVE_OR_ALIAS_PATH>'."))
        verb, path = method_parts
        bound_payload = dict(payload)
        supplied_snapshot = bound_payload.get("snapshot_token")
        if supplied_snapshot is not None and supplied_snapshot != message["snapshot_token"]:
            raise ControlError(ErrorDescriptor("EW-STATE-409-SNAPSHOT_STALE", "SNAPSHOT_STALE", "Outer and payload snapshot tokens differ."))
        bound_payload["snapshot_token"] = message["snapshot_token"]
        if verb.upper() == "POST":
            if bound_payload.get("correlation_id") != message["correlation_id"]:
                raise ControlError(ErrorDescriptor("EW-PROTO-400-PAYLOAD_INVALID", "PAYLOAD_INVALID", "Command correlation ID differs from the request envelope."))
            if bound_payload.get("principal_ref") != message["principal_context_ref"]:
                raise ControlError(ErrorDescriptor("EW-AUTH-403-ACCESS_DENIED", "ACCESS_DENIED", "Command principal differs from the authenticated request context."))
            if bound_payload.get("expected_snapshot_id") != message["snapshot_token"]:
                raise ControlError(ErrorDescriptor("EW-STATE-409-SNAPSHOT_STALE", "SNAPSHOT_STALE", "Command and request snapshots differ."))
            bound_payload.pop("snapshot_token", None)
        result = self.server.handle(verb, path, bound_payload)
        projection = result if isinstance(result, Mapping) else {"result": result}
        return self._response(message, status="OK", payload=dict(projection), error=None)

    @staticmethod
    def _historical_instant() -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        value = HistoricalInstant.parse(now.strftime("%Y-%m-%dT%H:%M:%S")).to_dict()
        # The WP01 wire contract requires an object even when uncertainty is
        # empty; the shared runtime type permits None for internal use.
        value["uncertainty"] = {}
        return value

    def _response(self, request: Mapping[str, Any], *, status: str, payload: dict[str, Any], error: str | None) -> dict[str, Any]:
        source_refs = payload.get("source_refs", [])
        if not isinstance(source_refs, list):
            source_refs = []
        for index, reference in enumerate(source_refs):
            typed_ref(reference, field=f"response.source_refs[{index}]")
        snapshot_id = str(payload.get("snapshot_id") or request.get("snapshot_token") or "UNAVAILABLE")
        response = {
            "request_id": str(request.get("request_id") or "UNAVAILABLE"),
            "correlation_id": str(request.get("correlation_id") or "UNAVAILABLE"),
            "status": status,
            "contract_version": self.server.hello.contract_version,
            "snapshot_id": snapshot_id,
            "source_refs": source_refs,
            "as_of_transaction_time": self._historical_instant(),
            "staleness": "UNKNOWN" if status == "ERROR" else ("PARTIAL" if payload.get("partial") else "FRESH"),
            "payload": payload,
            "error": error,
        }
        validate_document(RESPONSE_SCHEMA, response)
        return response

    def _write(self, message: dict[str, Any]) -> None:
        self.writer.write(encode_frame(message))
        self.writer.flush()


def _default_paths() -> tuple[Path, Path]:
    workspace = Path(__file__).resolve().parents[3]
    return workspace / "contracts/v3/schema_catalog.json", workspace / "contracts/v3/protocol/route-catalog.json"


def main(argv: list[str] | None = None) -> int:
    schema_default, route_default = _default_paths()
    parser = argparse.ArgumentParser(description="ELBA WORLD V3 local stdio control plane")
    parser.add_argument("--schema-catalog", type=Path, default=schema_default)
    parser.add_argument("--route-catalog", type=Path, default=route_default)
    parser.add_argument("--config", type=Path, default=None)
    parser.add_argument("--state-root", type=Path, default=schema_default.parents[2] / "runtime" / "scratch" / "control-plane" / "default")
    parser.add_argument(
        "--allow-local-state-root",
        action="store_true",
        help="Allow --state-root only beneath the process OS temp root for an installed local GUI session.",
    )
    args = parser.parse_args(argv)
    schema_path = args.schema_catalog.resolve(strict=True)
    route_path = args.route_catalog.resolve(strict=True)
    workspace_root = schema_path.parents[2]
    if schema_path != workspace_root / "contracts" / "v3" / "schema_catalog.json" or route_path != workspace_root / "contracts" / "v3" / "protocol" / "route-catalog.json":
        raise ValueError("schema and route catalogs must share the exact V3 workspace layout")
    catalog = RouteCatalog.load(args.route_catalog)
    configuration = ControlPlaneConfiguration.load(
        workspace_root=workspace_root,
        state_root=args.state_root,
        configuration_path=args.config,
        allow_local_state_root=args.allow_local_state_root,
    )
    hello = build_server_hello(
        schema_catalog_path=args.schema_catalog,
        route_catalog_path=args.route_catalog,
        capabilities=(entry.key for entry in catalog.entries),
        configuration_binding_sha256=configuration.state_root_binding_sha256,
    )
    composition = compose_control_plane(catalog, configuration)
    server = ControlServer(
        catalog,
        hello,
        queries=composition.queries,
        command_handlers=composition.command_handlers,
        audit_receipt_query=composition.audit_receipts.query,
    )
    return StdioSession(server, sys.stdin.buffer, sys.stdout.buffer).run()


if __name__ == "__main__":
    raise SystemExit(main())
