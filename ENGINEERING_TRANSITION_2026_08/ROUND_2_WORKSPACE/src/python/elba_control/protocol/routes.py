from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping

from .command_actions import COMMAND_ACTIONS
from .errors import ErrorDescriptor, ControlError

EXPECTED_QUERY_COUNT = 81
EXPECTED_COMMAND_COUNT = 69


@dataclass(frozen=True, slots=True)
class RouteEntry:
    kind: str
    method: str
    path: str
    service_id: str | None = None
    operation_id: str | None = None
    command_type: str | None = None
    aliases: tuple[tuple[str, str], ...] = ()

    @property
    def key(self) -> str:
        if self.kind == "query":
            return f"query:{self.service_id}:{self.operation_id}"
        return f"command:{self.command_type}"


def _route_error(detail_reason: str, **details: Any) -> ControlError:
    return ControlError(ErrorDescriptor(
        "EW-PROTO-422-ROUTE_CATALOG_INVALID",
        "ROUTE_CATALOG_INVALID",
        "Normative route catalog is invalid.",
        details={"detail_reason": detail_reason, **details},
    ))


class RouteCatalog:
    """Exact route registry loaded from the shared contracts catalog.

    The tracked catalog is the only accepted source shape; compatibility
    aliases live in ``aliases.py`` and cannot mutate the normative catalog.
    """

    def __init__(self, entries: Iterable[RouteEntry], *, source_sha256: str, version: str) -> None:
        self.entries = tuple(entries)
        self.source_sha256 = source_sha256
        self.version = version
        self._by_wire: dict[tuple[str, str], RouteEntry] = {}
        self._templates: list[tuple[str, re.Pattern[str], RouteEntry]] = []
        self._by_key: dict[str, RouteEntry] = {}
        for entry in self.entries:
            if entry.key in self._by_key:
                raise _route_error("DUPLICATE_ROUTE_KEY", key=entry.key)
            self._by_key[entry.key] = entry
            for method, path in ((entry.method, entry.path), *entry.aliases):
                if "{" in path:
                    pattern = "^" + re.sub(r"\\\{[^/{}]+\\\}", r"[^/]+", re.escape(path)) + "$"
                    self._templates.append((method, re.compile(pattern), entry))
                    continue
                wire = (method, path)
                existing = self._by_wire.get(wire)
                if existing and existing.key != entry.key:
                    raise _route_error("AMBIGUOUS_ROUTE", method=method, path=path)
                self._by_wire[wire] = entry
        self._validate_complete()

    @classmethod
    def load(cls, path: str | Path) -> "RouteCatalog":
        import hashlib

        source = Path(path)
        raw = source.read_bytes()
        try:
            document = json.loads(raw.decode("utf-8", "strict"))
        except (UnicodeError, json.JSONDecodeError) as exc:
            raise _route_error("ROUTE_CATALOG_NOT_UTF8_JSON", path=str(source)) from exc
        if not isinstance(document, dict):
            raise _route_error("ROUTE_CATALOG_ROOT_NOT_OBJECT")
        required_top = {"catalog_id", "schema_version", "contract_version", "query_count", "command_count", "routes"}
        if set(document) != required_top or document.get("query_count") != EXPECTED_QUERY_COUNT or document.get("command_count") != EXPECTED_COMMAND_COUNT:
            raise _route_error("ROUTE_CATALOG_HEADER_INVALID")
        if not isinstance(document["routes"], list):
            raise _route_error("ROUTE_CATALOG_ROUTES_NOT_ARRAY")
        entries: list[RouteEntry] = []
        for raw_entry in document["routes"]:
            if not isinstance(raw_entry, dict):
                raise _route_error("ROUTE_ENTRY_NOT_OBJECT")
            raw_kind = raw_entry.get("kind")
            if raw_kind == "QUERY":
                expected_fields = {"route_id", "kind", "interface", "operation", "method", "path", "authority_effect"}
            elif raw_kind == "COMMAND":
                expected_fields = {"route_id", "kind", "gateway", "command_type", "method", "path", "authority_effect"}
            else:
                raise _route_error("UNKNOWN_ROUTE_KIND", kind=raw_kind)
            if set(raw_entry) != expected_fields:
                raise _route_error("ROUTE_ENTRY_FIELDS_INVALID", route_id=raw_entry.get("route_id"))
            kind = str(raw_kind).lower()
            method = str(raw_entry.get("method") or "").upper()
            path_value = str(raw_entry.get("path") or "")
            path_parts = path_value.split("/")
            derived_service = path_parts[4] if len(path_parts) > 5 and path_parts[1:4] == ["api", "v3", "query"] else None
            derived_operation = path_parts[5] if len(path_parts) > 5 and path_parts[1:4] == ["api", "v3", "query"] else None
            if raw_entry.get("authority_effect") not in {"NONE", "ROUTING_ONLY"}:
                raise _route_error("ROUTE_AUTHORITY_EFFECT_INVALID", route_id=raw_entry.get("route_id"))
            entries.append(RouteEntry(
                kind=kind,
                method=method,
                path=path_value,
                service_id=raw_entry.get("service_id") or derived_service,
                operation_id=raw_entry.get("operation_id") or derived_operation,
                command_type=raw_entry.get("command_type"),
                aliases=(),
            ))
            expected_route_id = (
                f"query:{raw_entry['interface']}.{raw_entry['operation']}"
                if kind == "query"
                else f"command:{raw_entry['command_type']}"
            )
            if raw_entry.get("route_id") != expected_route_id:
                raise _route_error("ROUTE_ID_INVALID", expected=expected_route_id, actual=raw_entry.get("route_id"))
        return cls(entries, source_sha256=hashlib.sha256(raw).hexdigest(), version=str(document.get("contract_version") or document.get("version") or document.get("schema_version") or "UNKNOWN"))

    def _validate_complete(self) -> None:
        queries = [entry for entry in self.entries if entry.kind == "query"]
        commands = [entry for entry in self.entries if entry.kind == "command"]
        unknown = [entry.key for entry in self.entries if entry.kind not in {"query", "command"}]
        if unknown:
            raise _route_error("UNKNOWN_ROUTE_KIND", keys=unknown)
        if len(queries) != EXPECTED_QUERY_COUNT or len(commands) != EXPECTED_COMMAND_COUNT:
            raise _route_error(
                "ROUTE_COUNT_MISMATCH",
                expected_queries=EXPECTED_QUERY_COUNT,
                actual_queries=len(queries),
                expected_commands=EXPECTED_COMMAND_COUNT,
                actual_commands=len(commands),
            )
        catalog_command_types = {str(route.command_type) for route in commands}
        if catalog_command_types != set(COMMAND_ACTIONS):
            raise _route_error(
                "COMMAND_ACTION_CATALOG_MISMATCH",
                missing_actions=sorted(catalog_command_types - set(COMMAND_ACTIONS)),
                orphaned_actions=sorted(set(COMMAND_ACTIONS) - catalog_command_types),
            )
        for route in queries:
            expected = f"/api/v3/query/{route.service_id}/{route.operation_id}"
            if route.method != "GET" or not route.service_id or not route.operation_id or route.path != expected:
                raise _route_error("NONDETERMINISTIC_QUERY_ROUTE", key=route.key, expected=expected, actual=route.path)
        for route in commands:
            expected = f"/api/v3/commands/{route.command_type}"
            if route.method != "POST" or not route.command_type or route.path != expected:
                raise _route_error("NONDETERMINISTIC_COMMAND_ROUTE", key=route.key, expected=expected, actual=route.path)

    def resolve(self, method: str, path: str) -> RouteEntry:
        normalized_method = method.upper()
        try:
            return self._by_wire[(normalized_method, path)]
        except KeyError:
            matches = [entry for candidate_method, pattern, entry in self._templates if candidate_method == normalized_method and pattern.fullmatch(path)]
            if len(matches) == 1:
                return matches[0]
            if len(matches) > 1:
                raise _route_error("AMBIGUOUS_TEMPLATE_ROUTE", method=normalized_method, path=path)
            raise ControlError(ErrorDescriptor("EW-PROTO-404-ROUTE_NOT_FOUND", "ROUTE_NOT_FOUND", "No normative route maps this request.", details={"method": normalized_method, "path": path}))

    def get(self, key: str) -> RouteEntry:
        try:
            return self._by_key[key]
        except KeyError as exc:
            raise ControlError(ErrorDescriptor("EW-PROTO-404-ROUTE_NOT_FOUND", "ROUTE_NOT_FOUND", "No normative route maps this operation.", details={"key": key})) from exc


class Router:
    def __init__(self, catalog: RouteCatalog) -> None:
        self.catalog = catalog
        self._handlers: dict[str, Callable[[Mapping[str, Any]], Any]] = {}

    def bind(self, route_key: str, handler: Callable[[Mapping[str, Any]], Any]) -> None:
        self.catalog.get(route_key)
        if route_key in self._handlers:
            raise _route_error("DUPLICATE_HANDLER", key=route_key)
        self._handlers[route_key] = handler

    def assert_complete(self) -> None:
        missing = sorted(set(entry.key for entry in self.catalog.entries) - self._handlers.keys())
        if missing:
            raise _route_error("UNBOUND_HANDLER", missing=missing)

    def dispatch(self, method: str, path: str, payload: Mapping[str, Any]) -> Any:
        route = self.catalog.resolve(method, path)
        try:
            handler = self._handlers[route.key]
        except KeyError as exc:
            raise _route_error("UNBOUND_HANDLER", key=route.key) from exc
        return handler(payload)
