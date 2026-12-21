from __future__ import annotations

import hashlib
import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping

from elba_world_runtime.canonical_json import canonical_sha256

from ..contracts import CLIENT_HELLO_SCHEMA, SERVER_HELLO_SCHEMA, require_object_ref, validate_document
from . import PROTOCOL_VERSION
from .errors import ControlError, ErrorDescriptor, HANDSHAKE_INCOMPATIBLE


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def module_origin_identity(package_root: str | Path) -> str:
    root = Path(package_root).resolve(strict=True)
    digest = hashlib.sha256()
    for item in sorted(root.rglob("*.py"), key=lambda path: path.relative_to(root).as_posix()):
        relative = item.relative_to(root).as_posix().encode("utf-8")
        digest.update(len(relative).to_bytes(4, "big"))
        digest.update(relative)
        digest.update(bytes.fromhex(sha256_file(item)))
    return digest.hexdigest()


@dataclass(frozen=True, slots=True)
class ServerHello:
    protocol_version: str
    contract_version: str
    schema_catalog_sha256: str
    route_catalog_sha256: str
    component_id: str
    component_version: str
    process_id: int
    executable_path: str
    executable_sha256: str
    module_origin: str
    module_origin_sha256: str
    capabilities: tuple[str, ...]
    configuration_binding_sha256: str | None = None

    @property
    def component_identity_ref(self) -> dict[str, Any]:
        identity = {
            "component_id": self.component_id,
            "component_version": self.component_version,
            "process_id": self.process_id,
            "executable_sha256": self.executable_sha256,
            "module_origin_sha256": self.module_origin_sha256,
            "route_catalog_sha256": self.route_catalog_sha256,
            "schema_catalog_sha256": self.schema_catalog_sha256,
            "configuration_binding_sha256": self.configuration_binding_sha256,
        }
        return {
            "ref_type": "object",
            "object_id": self.component_id,
            "revision_id": self.component_version,
            "sha256": canonical_sha256(identity),
            "schema_sha256": None,
            "artifact_path_hint": None,
            "valid_time": None,
            "selector": None,
        }

    def to_wire(
        self,
        *,
        accepted_capabilities: Iterable[str],
        nonce: str,
        client_hello_sha256: str,
    ) -> dict[str, Any]:
        accepted = tuple(sorted(set(accepted_capabilities)))
        session_id = canonical_sha256(
            {
                "client_nonce": nonce,
                "client_hello_sha256": client_hello_sha256,
                "component_identity_ref": self.component_identity_ref,
                "process_id": self.process_id,
                "accepted_capabilities": accepted,
            }
        )
        value = {
            "protocol_version": self.protocol_version,
            "component_identity_ref": self.component_identity_ref,
            "executable_sha256": self.executable_sha256,
            "schema_catalog_sha256": self.schema_catalog_sha256,
            "accepted_capabilities": list(accepted),
            "session_id": session_id,
            "nonce": nonce,
            "status": "ACCEPTED",
        }
        validate_document(SERVER_HELLO_SCHEMA, value)
        return value


def build_server_hello(
    *,
    schema_catalog_path: str | Path,
    route_catalog_path: str | Path,
    capabilities: Iterable[str],
    component_version: str = "3.0.0",
    configuration_binding_sha256: str | None = None,
) -> ServerHello:
    schema_path = Path(schema_catalog_path).resolve(strict=True)
    route_path = Path(route_catalog_path).resolve(strict=True)
    package_root = Path(__file__).parents[1]
    executable = Path(sys.executable).resolve(strict=True)
    try:
        json.loads(schema_path.read_text(encoding="utf-8"))
        route_doc = json.loads(route_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeError) as exc:
        raise ControlError(ErrorDescriptor("EW-INTEGRITY-422-SCHEMA_CATALOG_INVALID", "SCHEMA_CATALOG_INVALID", "Schema catalog cannot be identified.")) from exc
    return ServerHello(
        protocol_version=PROTOCOL_VERSION,
        contract_version=str(route_doc.get("contract_version", "UNKNOWN")),
        schema_catalog_sha256=sha256_file(schema_path),
        route_catalog_sha256=sha256_file(route_path),
        component_id="urn:elba:component:elba-control-plane",
        component_version=component_version,
        process_id=os.getpid(),
        executable_path=str(executable),
        executable_sha256=sha256_file(executable),
        module_origin=str(package_root),
        module_origin_sha256=module_origin_identity(package_root),
        capabilities=tuple(sorted(set(capabilities))),
        configuration_binding_sha256=configuration_binding_sha256,
    )


def negotiate(client: Mapping[str, Any], server: ServerHello) -> dict[str, Any]:
    document = dict(client)
    validate_document(
        CLIENT_HELLO_SCHEMA,
        document,
        code="EW-PROTO-409-HANDSHAKE_INCOMPATIBLE",
        reason_key="HANDSHAKE_INCOMPATIBLE",
        summary="Client hello does not conform to the canonical WP01 contract.",
    )
    require_object_ref(document["component_identity_ref"], field="component_identity_ref")
    mismatches = {}
    if document["protocol_version"] != server.protocol_version:
        mismatches["protocol_version"] = {"client": document["protocol_version"], "server": server.protocol_version}
    if document["schema_catalog_sha256"] != server.schema_catalog_sha256:
        mismatches["schema_catalog_sha256"] = {"client": document["schema_catalog_sha256"], "server": server.schema_catalog_sha256}
    client_capabilities = set(document["supported_capabilities"])
    accepted = client_capabilities & set(server.capabilities)
    if mismatches:
        raise ControlError(
            ErrorDescriptor(
                HANDSHAKE_INCOMPATIBLE.code,
                HANDSHAKE_INCOMPATIBLE.reason_key,
                HANDSHAKE_INCOMPATIBLE.summary,
                details={"mismatches": mismatches},
            )
        )
    return server.to_wire(
        accepted_capabilities=accepted,
        nonce=str(document["nonce"]),
        client_hello_sha256=canonical_sha256(document),
    )
