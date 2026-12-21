from __future__ import annotations

import base64
import io
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from elba_control.composition import ControlGatewayBindings, ControlPlaneConfiguration, compose_control_plane
from elba_control.protocol.errors import ControlError
from elba_control.protocol.framing import decode_frame, encode_frame
from elba_control.protocol.handshake import ServerHello
from elba_control.protocol.messages import CommandEnvelope, requested_action_for, sha256_json
from elba_control.protocol.routes import RouteCatalog
from elba_control.queries.base import QueryService
from elba_control.queries.registry import QueryRegistry
from elba_control.security.authorization import AuthorizationEvaluator, CapabilityGrant
from elba_control.security.signatures import CommandSignatureVerifier, signing_message, trust_policy_sha256
from elba_control.server import ControlServer, StdioSession
from elba_world_runtime.authority import TrustKey, TrustPolicy, ed25519_public_from_seed, ed25519_sign
from elba_world_runtime.canonical_json import canonical_sha256
from elba_world_runtime.identity import TypedRef


WORKSPACE = Path(__file__).resolve().parents[3]
SEED = bytes.fromhex("000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f")
ZERO = "0" * 64


def _b64(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")


def _ref(object_id: str, sha256: str = ZERO, revision: str = "1") -> dict:
    return TypedRef("object", sha256, object_id, revision).to_dict()


def _policy(action: str, now: datetime) -> TrustPolicy:
    key = TrustKey(
        "integration-command-key",
        ed25519_public_from_seed(SEED),
        "urn:elba:principal:operator",
        frozenset({"SIGN"}),
        (now - timedelta(hours=1)).isoformat(),
        (now + timedelta(hours=1)).isoformat(),
        permitted_subject_prefixes=("urn:elba:principal:",),
        permitted_actions=frozenset({action}),
    )
    return TrustPolicy("urn:elba:trust:control-integration", "1", {key.key_id: key}, frozenset({key.key_id}))


def _resign(document: dict, policy: TrustPolicy, now: datetime) -> dict:
    unsigned = {key: value for key, value in document.items() if key != "signature"}
    return {
        **unsigned,
        "signature": {
            "profile": "ED25519/JCS-SHA256/v1",
            "key_id": "integration-command-key",
            "signer_subject": "urn:elba:principal:operator",
            "signature_base64url": _b64(ed25519_sign(SEED, signing_message(unsigned))),
            "signed_at": now.isoformat(),
            "trust_policy_ref": _ref(policy.policy_id, trust_policy_sha256(policy), policy.revision_id),
        },
    }


def _proposal(snapshot_id: str, permission_ref: dict) -> dict:
    value = json.loads((WORKSPACE / "contracts/v3/fixtures/valid/proposal__proposal-envelope.json").read_text(encoding="utf-8"))
    value.update({
        "proposal_id": "urn:elba:proposal:p1",
        "creator_ref": _ref("urn:elba:principal:operator"),
        "base_snapshot_ref": _ref("urn:elba:snapshot:current", snapshot_id),
        "proposal_permission_ref": permission_ref,
    })
    value["payload_sha256"] = canonical_sha256(value["payload"])
    return value


def _command(
    *,
    parameters: dict,
    snapshot_id: str,
    permission_ref: dict,
    policy: TrustPolicy,
    now: datetime,
    write_plan_hash: str | None,
    dry_run: bool,
    validation_receipt_ref: dict | None = None,
    sequence: int = 1,
) -> dict:
    command_type = "resolution_proposal.create"
    document = {
        "command_id": f"urn:elba:command:proposal:{sequence}",
        "command_type": command_type,
        "idempotency_key": f"urn:elba:idempotency:proposal:{sequence}",
        "requested_action": requested_action_for(command_type),
        "target_subject_ref": _ref("urn:elba:proposal:p1"),
        "target_lane": "INTERVENTION",
        "branch_ref": _ref("urn:elba:branch:actual"),
        "realization_ref": _ref("urn:elba:realization:actual"),
        "expected_snapshot_id": snapshot_id,
        "expected_revision": 0,
        "principal_ref": _ref("urn:elba:principal:operator"),
        "session_ref": _ref("urn:elba:session:integration"),
        "permission_context_ref": permission_ref,
        "authority_refs": [],
        "qualification_refs": [],
        "input_refs": [] if validation_receipt_ref is None else [validation_receipt_ref],
        "parameters": parameters,
        "parameters_sha256": sha256_json(parameters),
        "requested_at": now.isoformat(),
        "not_after": (now + timedelta(minutes=5)).isoformat(),
        "nonce": f"proposal-nonce-{sequence}",
        "dry_run": dry_run,
        "write_plan_hash": write_plan_hash,
        "confirmation_token": None,
        "correlation_id": "proposal-correlation-1",
        "signature": {
            "profile": "ED25519/JCS-SHA256/v1",
            "key_id": "integration-command-key",
            "signer_subject": "urn:elba:principal:operator",
            "signature_base64url": "placeholder",
            "signed_at": now.isoformat(),
            "trust_policy_ref": _ref(policy.policy_id, trust_policy_sha256(policy), policy.revision_id),
        },
    }
    if not dry_run:
        document["confirmation_token"] = CommandEnvelope.from_dict(document).confirmation_binding
    return _resign(document, policy, now)


def _generic_command(
    command_type: str,
    *,
    parameters: dict,
    snapshot_id: str,
    policy: TrustPolicy,
    now: datetime,
    dry_run: bool,
    write_plan_hash: str | None = None,
    validation_receipt_ref: dict | None = None,
    sequence: int,
) -> dict:
    document = {
        "command_id": f"urn:elba:command:{command_type}:{sequence}",
        "command_type": command_type,
        "idempotency_key": f"urn:elba:idempotency:{command_type}:{sequence}",
        "requested_action": requested_action_for(command_type),
        "target_subject_ref": _ref(f"urn:elba:subject:{command_type}"),
        "target_lane": "DIAGNOSTIC",
        "branch_ref": _ref("urn:elba:branch:diagnostic"),
        "realization_ref": _ref("urn:elba:realization:diagnostic"),
        "expected_snapshot_id": snapshot_id,
        "expected_revision": 0,
        "principal_ref": _ref("urn:elba:principal:operator"),
        "session_ref": _ref("urn:elba:session:integration"),
        "permission_context_ref": _ref("urn:elba:permission:integration"),
        "authority_refs": [],
        "qualification_refs": [],
        "input_refs": [] if validation_receipt_ref is None else [validation_receipt_ref],
        "parameters": parameters,
        "parameters_sha256": sha256_json(parameters),
        "requested_at": now.isoformat(),
        "not_after": (now + timedelta(minutes=5)).isoformat(),
        "nonce": f"generic-{command_type}-{sequence}",
        "dry_run": dry_run,
        "write_plan_hash": write_plan_hash,
        "confirmation_token": None,
        "correlation_id": f"generic-{command_type}-{sequence}",
        "signature": {
            "profile": "ED25519/JCS-SHA256/v1", "key_id": "integration-command-key",
            "signer_subject": "urn:elba:principal:operator", "signature_base64url": "placeholder",
            "signed_at": now.isoformat(),
            "trust_policy_ref": _ref(policy.policy_id, trust_policy_sha256(policy), policy.revision_id),
        },
    }
    if not dry_run:
        document["confirmation_token"] = CommandEnvelope.from_dict(document).confirmation_binding
    return _resign(document, policy, now)


class ControlPlaneEndToEndTests(unittest.TestCase):
    def test_export_dry_run_returns_authoritative_plan_then_exact_commit(self) -> None:
        catalog = RouteCatalog.load(WORKSPACE / "contracts/v3/protocol/route-catalog.json")
        now = datetime.now(timezone.utc)
        command_type = "diagnostics_bundle.export"
        action = requested_action_for(command_type)
        policy = _policy(action, now)
        subject_id = f"urn:elba:subject:{command_type}"
        grant = CapabilityGrant(
            "grant:export", "urn:elba:principal:operator", (action,), (subject_id,),
            ("DIAGNOSTIC",), ("urn:elba:branch:diagnostic",), now - timedelta(minutes=1),
            now + timedelta(hours=1), TypedRef("object", "1" * 64, "urn:elba:verification:export", "1"),
        )
        with tempfile.TemporaryDirectory(prefix="elba-control-export-") as temporary:
            configuration = ControlPlaneConfiguration.load(
                workspace_root=WORKSPACE, state_root=temporary, allow_local_state_root=True
            )
            composition = compose_control_plane(
                catalog, configuration, authorization=AuthorizationEvaluator((grant,)),
                command_signature_verifier=CommandSignatureVerifier(policy),
            )
            hello = ServerHello("3.0", "3.0.0", "a" * 64, catalog.source_sha256, "control", "3.0.0", 11, "python", "b" * 64, "module", "c" * 64, tuple(item.key for item in catalog.entries))
            server = ControlServer(catalog, hello, queries=composition.queries, command_handlers=composition.command_handlers, audit_receipt_query=composition.audit_receipts.query)
            destination = str(Path(temporary) / "exports" / "diagnostics.json")
            payload = {"diagnostic": "successor-control-integration"}
            parameters = {"payload": payload, "payload_sha256": canonical_sha256(payload), "destination": destination}
            path = f"/api/v3/commands/{command_type}"
            dry = server.handle("POST", path, _generic_command(
                command_type, parameters=parameters, snapshot_id=composition.snapshot_id, policy=policy,
                now=now, dry_run=True, sequence=1,
            ))
            self.assertEqual(canonical_sha256(dry["write_plan"]), dry["write_plan_hash"])
            self.assertEqual("USER_SELECTED_EXPORT", dry["write_plan"]["boundary_id"])
            commit = server.handle("POST", path, _generic_command(
                command_type, parameters=parameters, snapshot_id=composition.snapshot_id, policy=policy,
                now=now, dry_run=False, write_plan_hash=dry["write_plan_hash"],
                validation_receipt_ref=dry["validation_receipt_ref"], sequence=2,
            ))
            self.assertEqual(("COMPLETED", "COMMITTED"), (commit["status"], commit["outcome"]))
            self.assertEqual(canonical_sha256(payload), canonical_sha256(json.loads(Path(destination).read_text(encoding="utf-8"))))

    def test_control_api_idempotency_and_stale_revision(self) -> None:
        catalog = RouteCatalog.load(WORKSPACE / "contracts/v3/protocol/route-catalog.json")
        now = datetime.now(timezone.utc)
        action = requested_action_for("resolution_proposal.create")
        policy = _policy(action, now)
        grant = CapabilityGrant(
            "grant:proposal", "urn:elba:principal:operator", (action,), ("urn:elba:proposal:p1",),
            ("INTERVENTION",), ("urn:elba:branch:actual",), now - timedelta(minutes=1),
            now + timedelta(hours=1), TypedRef("object", "1" * 64, "urn:elba:verification:grant", "1"),
        )
        with tempfile.TemporaryDirectory(prefix="elba-control-idempotency-") as temporary:
            configuration = ControlPlaneConfiguration.load(workspace_root=WORKSPACE, state_root=temporary, allow_local_state_root=True)
            bindings = ControlGatewayBindings.workspace_local(configuration)
            composition = compose_control_plane(
                catalog, configuration, authorization=AuthorizationEvaluator((grant,)), gateway_bindings=bindings,
                command_signature_verifier=CommandSignatureVerifier(policy),
            )
            hello = ServerHello("3.0", "3.0.0", "a" * 64, catalog.source_sha256, "control", "3.0.0", 11, "python", "b" * 64, "module", "c" * 64, tuple(item.key for item in catalog.entries))
            server = ControlServer(catalog, hello, queries=composition.queries, command_handlers=composition.command_handlers, audit_receipt_query=composition.audit_receipts.query)
            permission_ref = _ref("urn:elba:permission:proposal")
            parameters = _proposal(composition.snapshot_id, permission_ref)
            path = "/api/v3/commands/resolution_proposal.create"
            dry_envelope = _command(
                parameters=parameters, snapshot_id=composition.snapshot_id, permission_ref=permission_ref,
                policy=policy, now=now, write_plan_hash=None, dry_run=True, sequence=1,
            )
            dry_run = server.handle("POST", path, dry_envelope)
            self.assertEqual(("COMPLETED", "NO_OP"), (dry_run["status"], dry_run["outcome"]))
            self.assertEqual(canonical_sha256(dry_run["write_plan"]), dry_run["write_plan_hash"])
            self.assertIsNotNone(dry_run["validation_receipt_ref"])
            envelope = _command(
                parameters=parameters, snapshot_id=composition.snapshot_id, permission_ref=permission_ref,
                policy=policy, now=now, write_plan_hash=dry_run["write_plan_hash"], dry_run=False,
                validation_receipt_ref=dry_run["validation_receipt_ref"], sequence=2,
            )
            first = server.handle("POST", path, envelope)
            repeated = server.handle("POST", path, envelope)
            self.assertEqual("COMPLETED", first["status"])
            self.assertEqual(first["audit_receipt_ref"], repeated["audit_receipt_ref"])

            altered_parameters = {**parameters, "rationale": "different exact rationale"}
            altered = _resign({**envelope, "parameters": altered_parameters, "parameters_sha256": sha256_json(altered_parameters)}, policy, now)
            conflicted = server.handle("POST", path, altered)
            self.assertEqual(("CONFLICT", "EW-CMD-409-CONFLICT"), (conflicted["status"], conflicted["error_code"]))

            stale = _resign({**envelope, "command_id": "urn:elba:command:proposal:3", "idempotency_key": "urn:elba:idempotency:proposal:3", "expected_snapshot_id": "stale:snapshot", "nonce": "proposal-nonce-3"}, policy, now)
            stale_result = server.handle("POST", path, stale)
            self.assertEqual(("CONFLICT", "EW-STATE-409-SNAPSHOT_STALE"), (stale_result["status"], stale_result["error_code"]))
            self.assertEqual(1, len(list((Path(temporary) / "proposals" / "resolution").rglob("*.json"))))

    def test_handshake_then_normative_query_over_framed_stdio(self) -> None:
        catalog = RouteCatalog.load(WORKSPACE / "contracts/v3/protocol/route-catalog.json")
        capability = "query:project-status-aggregator:get-snapshot"
        hello = ServerHello("3.0", "3.0.0", "a" * 64, catalog.source_sha256, "control", "3.0.0", 11, "python", "b" * 64, "module", "c" * 64, (capability,))
        queries = QueryRegistry()
        queries.register("project-status-aggregator", QueryService("project-status-aggregator", {"get-snapshot": lambda request: {"execution": "1891-08", "canon": "1891-02", "ehs": "DEGRADED"}}))
        server = ControlServer(catalog, hello, queries=queries)
        handshake = {
            "protocol_version": "3.0", "component_identity_ref": _ref("urn:elba:component:test-client"),
            "executable_sha256": "d" * 64, "schema_catalog_sha256": "a" * 64,
            "supported_capabilities": [capability], "nonce": "client-nonce",
        }
        query = {
            "request_id": "request-1", "correlation_id": "correlation-1",
            "method": "GET /api/v3/query/project-status-aggregator/get-snapshot", "contract_version": "3.0.0",
            "snapshot_token": "fixture", "principal_context_ref": _ref("urn:elba:principal:reader"),
            "deadline": (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat(), "payload": {},
        }
        reader = io.BytesIO(encode_frame(handshake) + encode_frame(query))
        writer = io.BytesIO()
        self.assertEqual(0, StdioSession(server, reader, writer).run())
        writer.seek(0)
        accepted, response = decode_frame(writer), decode_frame(writer)
        self.assertEqual(("ACCEPTED", [capability]), (accepted["status"], accepted["accepted_capabilities"]))
        self.assertEqual("OK", response["status"])
        self.assertEqual("1891-08", response["payload"]["result"]["execution"])

    def test_default_nonofficial_composition_has_real_queries_and_audited_dry_run(self) -> None:
        catalog = RouteCatalog.load(WORKSPACE / "contracts/v3/protocol/route-catalog.json")
        hello = ServerHello("3.0", "3.0.0", "a" * 64, catalog.source_sha256, "control", "3.0.0", 11, "python", "b" * 64, "module", "c" * 64, tuple(item.key for item in catalog.entries))
        with tempfile.TemporaryDirectory(prefix="elba-control-") as temporary:
            configuration = ControlPlaneConfiguration.load(workspace_root=WORKSPACE, state_root=temporary, allow_local_state_root=True)
            composition = compose_control_plane(catalog, configuration)
            server = ControlServer(catalog, hello, queries=composition.queries, command_handlers=composition.command_handlers, audit_receipt_query=composition.audit_receipts.query)
            status = server.handle("GET", "/api/v3/status", {"snapshot_token": "BOOTSTRAP", "page": {"limit": 10}})
            snapshot = status["snapshot_id"]
            self.assertEqual("AVAILABLE", status["frontiers"]["CONTROL_PLANE_RUNTIME"]["status"])
            request = {"snapshot_token": snapshot, "page": {"limit": 10}}
            for path in ("/api/v3/query/world-read-service/get-world", "/api/v3/query/entity-read-service/query-entities", "/api/v3/query/governance-read-service/query-authorities"):
                response = server.handle("GET", path, request)
                self.assertEqual("NONOFFICIAL_CONTRACT_FIXTURE", response["items"][0]["projection_kind"], path)
            ehs = server.handle("GET", "/api/v3/query/ehs-query-service/query-questions", request)
            self.assertEqual(("DEGRADED", [], "NO_EHS_FIXTURE_SUBSTITUTION"), (ehs["status"], ehs["items"], ehs["integrity_summary"]))
            with self.assertRaises(ControlError) as stale:
                server.handle("GET", "/api/v3/query/world-read-service/get-world", {"snapshot_token": "stale:snapshot", "page": {"limit": 10}})
            self.assertEqual("EW-STATE-409-SNAPSHOT_STALE", stale.exception.descriptor.code)

            now = datetime.now(timezone.utc)
            parameters = {"intent": "installed_default_diagnostic_dry_run"}
            envelope = {
                "command_id": "urn:elba:diagnostic:1", "command_type": "diagnostics_bundle.export",
                "idempotency_key": "urn:elba:diagnostic:idem:1", "requested_action": requested_action_for("diagnostics_bundle.export"),
                "target_subject_ref": _ref("urn:elba:diagnostic:subject"), "target_lane": "DIAGNOSTIC",
                "branch_ref": _ref("urn:elba:branch:diagnostic"), "realization_ref": _ref("urn:elba:realization:diagnostic"),
                "expected_snapshot_id": snapshot, "expected_revision": 0,
                "principal_ref": _ref("urn:elba:principal:untrusted"), "session_ref": _ref("urn:elba:session:diagnostic"),
                "permission_context_ref": _ref("urn:elba:permission:none"), "authority_refs": [], "qualification_refs": [], "input_refs": [],
                "parameters": parameters, "parameters_sha256": sha256_json(parameters), "requested_at": now.isoformat(),
                "not_after": (now + timedelta(minutes=5)).isoformat(), "nonce": "diagnostic:nonce:1", "dry_run": True,
                "write_plan_hash": None, "confirmation_token": None, "correlation_id": "diagnostic:correlation:1",
                "signature": {"profile": "ED25519/JCS-SHA256/v1", "key_id": "untrusted", "signer_subject": "urn:elba:principal:untrusted", "signature_base64url": "untrusted", "signed_at": now.isoformat(), "trust_policy_ref": _ref("urn:elba:trust:none")},
            }
            command = server.handle("POST", "/api/v3/commands/diagnostics_bundle.export", envelope)
            self.assertEqual(("REJECTED", "EW-TRUST-403-SIGNER_UNTRUSTED", []), (command["status"], command["error_code"], command["changed_destinations"]))
            receipts = server.handle("GET", "/api/v3/audit/receipts", request)
            matching = [item for item in receipts["items"] if item["correlation_id"] == "diagnostic:correlation:1"]
            self.assertEqual(1, len(matching))


if __name__ == "__main__":
    unittest.main()
