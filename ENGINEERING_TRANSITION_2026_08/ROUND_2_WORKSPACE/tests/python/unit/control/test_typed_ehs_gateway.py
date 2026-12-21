from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from elba_control.adapters.ehs import EhsStoreQueryPort
from elba_control.commands.ehs_gateway import EhsCommandGateway
from elba_control.protocol.errors import ControlError
from elba_world_runtime.canonical_json import canonical_sha256
from elba_world_runtime.identity import TypedRef


def _ref(identity: str, digest: str = "0" * 64) -> dict:
    return TypedRef("object", digest, identity, "1").to_dict()


class _CanonicalStore:
    def __init__(self):
        self.record = SimpleNamespace(
            value={"claim_id": "claim-1", "revision": 1, "status": "DRAFT"},
            ref=SimpleNamespace(object_id="claim-1", revision=1, sha256="a" * 64),
            committed_at=datetime(2026, 8, 25, tzinfo=timezone.utc),
        )

    def canonical_records(self, *, kind=None):
        return (self.record,) if kind == "claim" else ()


class _CommandPort:
    def __init__(self):
        self.validated = []
        self.submitted = []

    def validate(self, command):
        self.validated.append(command)
        return {"validation_receipt_ref": _ref("urn:elba:receipt:validation", "b" * 64)}

    def submit(self, command):
        self.submitted.append(command)
        return {"status": "COMPLETED", "outcome": "COMMITTED", "committed_revision_refs": [_ref(command.object_id, "c" * 64)]}

    def current_revision(self, object_kind, object_id):
        return 0


def _command_parameters():
    document = {"claim_id": "claim-1", "revision": 1, "status": "DRAFT"}
    permission = _ref("urn:elba:permission:1")
    return {
        "object_kind": "claim",
        "object_id": "claim-1",
        "revision": 1,
        "canonical_object": document,
        "canonical_object_sha256": canonical_sha256(document),
        "predecessor_ref": None,
        "permission_snapshot_ref": permission,
        "authority_ref": _ref("urn:elba:authority:1"),
    }, permission


def test_query_reads_wp14_canonical_ledger_not_contract_fixture():
    result = EhsStoreQueryPort(_CanonicalStore()).query("query-claims", {"page": {"limit": 10}})
    assert result["items"] == [{"claim_id": "claim-1", "revision": 1, "status": "DRAFT"}]
    assert result["integrity_summary"] == "WP14_CANONICAL_EHS_LEDGER"
    assert result["source_refs"][0]["ref_type"] == "object"


def test_ehs_gateway_has_no_json_fallback_or_hws_capability():
    parameters, permission = _command_parameters()
    with pytest.raises(ControlError) as unavailable:
        EhsCommandGateway(None).dispatch(
            "claim.create_draft", parameters, dry_run=False,
            correlation_id="correlation-1", permission_context_ref=permission,
        )
    assert unavailable.value.descriptor.reason_key == "GATEWAY_NOT_CONFIGURED"
    with pytest.raises(ControlError) as prohibited:
        EhsCommandGateway(None).dispatch(
            "world_execution.start", parameters, dry_run=False,
            correlation_id="correlation-1", permission_context_ref=permission,
        )
    assert prohibited.value.descriptor.reason_key == "EHS_COMMAND_PROHIBITED"


def test_ehs_gateway_forwards_exact_typed_command_to_governed_port():
    parameters, permission = _command_parameters()
    port = _CommandPort()
    gateway = EhsCommandGateway(port)
    validation = gateway.dispatch(
        "claim.create_draft", parameters, dry_run=True,
        correlation_id="correlation-1", permission_context_ref=permission,
    )
    assert validation["write_plan"]["boundary_id"] == "EHS_STORE"
    assert validation["write_plan_hash"] == canonical_sha256(validation["write_plan"])
    result = gateway.dispatch(
        "claim.create_draft", parameters, dry_run=False,
        confirmed_write_plan_hash=validation["write_plan_hash"],
        correlation_id="correlation-1", permission_context_ref=permission,
    )
    assert len(port.validated) == 2
    assert len(port.submitted) == 1
    assert port.submitted[0].object_kind == "claim"
    assert result["changed_destinations"] == ["EHS_STORE"]
