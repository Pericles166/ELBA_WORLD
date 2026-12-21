from __future__ import annotations

import base64
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from elba_control.audit.receipts import AuditReceiptService
from elba_control.commands.base import CommandProcessor
from elba_control.commands.canon_delivery import CanonDeliveryGateway
from elba_control.commands.governance_package import GovernancePackageGateway
from elba_control.commands.idempotency import DurableIdempotencyStore
from elba_control.composition import _ConfiguredCommandDispatcher
from elba_control.integrity.canon_binding import CanonAdmission
from elba_control.protocol.messages import CommandEnvelope, requested_action_for, sha256_json
from elba_control.protocol.errors import ControlError
from elba_control.security.authorization import AuthorizationEvaluator, CapabilityGrant
from elba_control.security.signatures import CommandSignatureVerifier, signing_message, trust_policy_sha256
from elba_control.security.write_boundary import WriteBoundaryPolicy
from elba_world_runtime.authority import TrustKey, TrustPolicy, ed25519_public_from_seed, ed25519_sign
from elba_world_runtime.canonical_json import canonical_sha256
from elba_world_runtime.identity import TypedRef

from .test_authority_bound_gateway_routing import _authority, _verifier


SEED = bytes.fromhex("101112131415161718191a1b1c1d1e1f202122232425262728292a2b2c2d2e2f")
ZERO = "0" * 64


def _ref(object_id: str, sha256: str = ZERO, revision: str = "1") -> dict:
    return TypedRef("object", sha256, object_id, revision).to_dict()


def _command_policy(actions: str | tuple[str, ...], now: datetime) -> TrustPolicy:
    permitted_actions = (actions,) if isinstance(actions, str) else actions
    key = TrustKey(
        "canon-command-key",
        ed25519_public_from_seed(SEED),
        "urn:elba:principal:canon-operator",
        frozenset({"SIGN"}),
        (now - timedelta(hours=1)).isoformat(),
        (now + timedelta(hours=1)).isoformat(),
        permitted_subject_prefixes=("urn:elba:principal:",),
        permitted_actions=frozenset(permitted_actions),
    )
    return TrustPolicy("urn:elba:trust:canon-command", "1", {key.key_id: key}, frozenset({key.key_id}))


def _sign(value: dict, policy: TrustPolicy, now: datetime) -> dict:
    unsigned = {key: item for key, item in value.items() if key != "signature"}
    signature = ed25519_sign(SEED, signing_message(unsigned))
    return {
        **unsigned,
        "signature": {
            "profile": "ED25519/JCS-SHA256/v1",
            "key_id": "canon-command-key",
            "signer_subject": "urn:elba:principal:canon-operator",
            "signature_base64url": base64.urlsafe_b64encode(signature).decode("ascii").rstrip("="),
            "signed_at": now.isoformat(),
            "trust_policy_ref": _ref(policy.policy_id, trust_policy_sha256(policy), policy.revision_id),
        },
    }


def test_authorized_canon_commit_serializes_canonical_refs_and_replays_durably(tmp_path):
    now = datetime.now(timezone.utc)
    content = {"frontier": "1891-03", "decision": "candidate"}
    package = {"members": [{
        "kind": "CANON_BOUNDARY_ADVANCEMENT",
        "relative_path": "1891-03/decision.json",
        "content": content,
        "sha256": canonical_sha256(content),
    }]}
    candidate = {
        "decision_sha256": "a" * 64, "branch_sha256": "b" * 64,
        "realization_sha256": "c" * 64, "run_sha256": "d" * 64,
        "input_checkpoint_sha256": "e" * 64, "output_checkpoint_sha256": "f" * 64,
        "target_frontier": "1891-03",
    }
    gateway = CanonDeliveryGateway(
        WriteBoundaryPolicy({"CANON_STORE": tmp_path / "canon"}),
        authority_verifier=_verifier(),
    )
    validation = gateway.validate(package, current_frontier="1891-02")
    authority = _authority(package, action="CANON_DELIVERY_COMMIT", subject="urn:elba:canon:delivery-1", subject_type="CANON_DELIVERY")
    admission = CanonAdmission(**candidate, status="ACTIVE")
    validate_action = requested_action_for("canon_delivery.validate")
    commit_action = requested_action_for("canon_delivery.commit")
    policy = _command_policy((validate_action, commit_action), now)
    parameters = {
        "package": package,
        "expected_package_sha256": validation["package_sha256"],
        "authority_envelope": authority,
    }
    target = _ref("urn:elba:canon:delivery-1")
    branch = _ref("urn:elba:branch:actual")
    value = {
        "command_id": "urn:elba:command:canon:validate", "command_type": "canon_delivery.validate",
        "idempotency_key": "urn:elba:idempotency:canon:validate", "requested_action": validate_action,
        "target_subject_ref": target, "target_lane": "CANON", "branch_ref": branch,
        "realization_ref": _ref("urn:elba:realization:actual"), "expected_snapshot_id": "snapshot-1",
        "expected_revision": 0, "principal_ref": _ref("urn:elba:principal:canon-operator"),
        "session_ref": _ref("urn:elba:session:canon"), "permission_context_ref": _ref("urn:elba:permission:canon"),
        "authority_refs": [_ref("urn:elba:authority:canon")], "qualification_refs": [],
        "input_refs": [_ref("urn:elba:checkpoint:canon")], "parameters": parameters,
        "parameters_sha256": sha256_json(parameters), "requested_at": now.isoformat(),
        "not_after": (now + timedelta(minutes=5)).isoformat(), "nonce": "canon-validate-nonce", "dry_run": True,
        "write_plan_hash": None, "confirmation_token": None,
        "correlation_id": "canon-correlation", "signature": {
            "profile": "ED25519/JCS-SHA256/v1", "key_id": "canon-command-key",
            "signer_subject": "urn:elba:principal:canon-operator", "signature_base64url": "placeholder",
            "signed_at": now.isoformat(), "trust_policy_ref": _ref(policy.policy_id, trust_policy_sha256(policy), policy.revision_id),
        },
    }
    grant = CapabilityGrant(
        "grant:canon", "urn:elba:principal:canon-operator", (validate_action, commit_action), ("urn:elba:canon:delivery-1",),
        ("CANON",), ("urn:elba:branch:actual",), now - timedelta(minutes=1), now + timedelta(minutes=10),
        TypedRef("object", "1" * 64, "urn:elba:verification:canon-grant", "1"),
    )

    def processor() -> CommandProcessor:
        return CommandProcessor(
            authorization=AuthorizationEvaluator((grant,)), receipts=AuditReceiptService(tmp_path / "audit.jsonl"),
            idempotency=DurableIdempotencyStore(tmp_path / "idempotency.jsonl"), snapshot_provider=lambda: "snapshot-1",
            revision_provider=lambda _: 0, executor_ref=_ref("urn:elba:component:control", "2" * 64),
            signature_verifier=CommandSignatureVerifier(policy), clock=lambda: now,
        )

    dispatch = _ConfiguredCommandDispatcher(
        SimpleNamespace(profile="NONOFFICIAL"),
        SimpleNamespace(
            canon=gateway,
            canon_admission=admission,
            canon_candidate_binding=candidate,
            canon_frontier="1891-02",
        ),
    ).dispatch

    other_content = {"frontier": "1891-03", "decision": "other"}
    other_package = {"members": [{
        "kind": "CANON_BOUNDARY_ADVANCEMENT",
        "relative_path": "1891-03/other.json",
        "content": other_content,
        "sha256": canonical_sha256(other_content),
    }]}
    invalid_parameters = (
        {**parameters, "expected_package_sha256": "9" * 64},
        {**parameters, "authority_envelope": _authority(
            other_package,
            action="CANON_DELIVERY_COMMIT",
            subject="urn:elba:canon:delivery-1",
            subject_type="CANON_DELIVERY",
        )},
    )
    for index, invalid in enumerate(invalid_parameters, start=1):
        probe = {
            **value,
            "command_id": f"urn:elba:command:canon:invalid:{index}",
            "idempotency_key": f"urn:elba:idempotency:canon:invalid:{index}",
            "parameters": invalid,
            "parameters_sha256": sha256_json(invalid),
            "nonce": f"canon-invalid-{index}",
        }
        rejected = processor().execute(CommandEnvelope.from_dict(_sign(probe, policy, now)), dispatch)
        assert rejected.status == "REJECTED"

    stale_validation = {**validation, "write_plan_hash": "8" * 64}
    with pytest.raises(ControlError):
        gateway.commit(
            package,
            stale_validation,
            confirmation_write_plan_hash=str(validation["write_plan_hash"]),
            expected_package_sha256=str(validation["package_sha256"]),
            authority_envelope=authority,
            admission=admission,
            candidate_binding=candidate,
            canon_frontier="1891-02",
            dry_run=True,
        )
    assert not (tmp_path / "canon").exists()
    assert all(
        item["kind"] != "control.write-plan.validated"
        for item in AuditReceiptService(tmp_path / "audit.jsonl").query({})["items"]
    )

    dry_result = processor().execute(CommandEnvelope.from_dict(_sign(value, policy, now)), dispatch)
    assert dry_result.status == "COMPLETED"
    assert dry_result.write_plan_hash == canonical_sha256(dry_result.write_plan)
    assert dry_result.validation_receipt_ref is not None

    commit_value = {
        **value,
        "command_id": "urn:elba:command:canon:commit",
        "command_type": "canon_delivery.commit",
        "idempotency_key": "urn:elba:idempotency:canon:commit",
        "requested_action": commit_action,
        "input_refs": [value["input_refs"][0], dict(dry_result.validation_receipt_ref)],
        "nonce": "canon-commit-nonce",
        "dry_run": False,
        "write_plan_hash": dry_result.write_plan_hash,
        "confirmation_token": None,
    }
    commit_value["confirmation_token"] = CommandEnvelope.from_dict(commit_value).confirmation_binding
    envelope = CommandEnvelope.from_dict(_sign(commit_value, policy, now))
    first = processor().execute(envelope, dispatch)
    wire = first.to_dict()
    assert wire["status"] == "COMPLETED"
    assert wire["write_plan"] == [dict(item) for item in dry_result.write_plan]
    assert wire["write_plan_hash"] == dry_result.write_plan_hash
    assert wire["committed_revision_refs"][0]["ref_type"] == "object"
    assert wire["committed_revision_refs"][0]["artifact_path_hint"] == "1891-03/decision.json"
    completed = AuditReceiptService(tmp_path / "audit.jsonl").resolve(first.audit_receipt_ref, expected_kind="command.completed")
    assert completed["payload"]["confirmed_write_plan_hash"] == dry_result.write_plan_hash
    assert completed["payload"]["validation_receipt_ref"] == dry_result.validation_receipt_ref
    assert completed["payload"]["write_plan"] == [dict(item) for item in dry_result.write_plan]
    replay = processor().execute(envelope, lambda _: (_ for _ in ()).throw(AssertionError("replayed commit")))
    assert replay.to_dict() == wire
    assert (tmp_path / "audit.jsonl").is_file()
    assert (tmp_path / "idempotency.jsonl").is_file()


def test_governance_validate_status_normalizes_and_exact_receipt_gates_commit(tmp_path):
    now = datetime.now(timezone.utc)
    records = [{"record_type": "GOVERNANCE_DECISION", "record_id": "decision-1", "value": "approved"}]
    authority_payload = {"records": records}
    package = {
        "records": records,
        "authority_envelope": _authority(
            authority_payload,
            action="GOVERNANCE_PACKAGE_IMPORT",
            subject="urn:elba:governance:package-1",
            subject_type="GOVERNANCE_PACKAGE",
        ),
    }
    gateway = GovernancePackageGateway(
        WriteBoundaryPolicy({"GOVERNANCE_STORE": tmp_path / "governance"}),
        authority_verifier=_verifier(),
    )
    action = requested_action_for("governance_package.commit")
    policy = _command_policy(action, now)
    target = _ref("urn:elba:governance:package-1")
    checkpoint = _ref("urn:elba:checkpoint:governance")
    parameters = {"package": package}
    value = {
        "command_id": "urn:elba:command:governance:validate",
        "command_type": "governance_package.commit",
        "idempotency_key": "urn:elba:idempotency:governance:validate",
        "requested_action": action,
        "target_subject_ref": target,
        "target_lane": "GOVERNANCE",
        "branch_ref": _ref("urn:elba:branch:governance"),
        "realization_ref": _ref("urn:elba:realization:governance"),
        "expected_snapshot_id": "snapshot-1",
        "expected_revision": 0,
        "principal_ref": _ref("urn:elba:principal:canon-operator"),
        "session_ref": _ref("urn:elba:session:governance"),
        "permission_context_ref": _ref("urn:elba:permission:governance"),
        "authority_refs": [_ref("urn:elba:authority:governance")],
        "qualification_refs": [],
        "input_refs": [checkpoint],
        "parameters": parameters,
        "parameters_sha256": sha256_json(parameters),
        "requested_at": now.isoformat(),
        "not_after": (now + timedelta(minutes=5)).isoformat(),
        "nonce": "governance-validate",
        "dry_run": True,
        "write_plan_hash": None,
        "confirmation_token": None,
        "correlation_id": "governance-correlation",
        "signature": {
            "profile": "ED25519/JCS-SHA256/v1", "key_id": "canon-command-key",
            "signer_subject": "urn:elba:principal:canon-operator", "signature_base64url": "placeholder",
            "signed_at": now.isoformat(),
            "trust_policy_ref": _ref(policy.policy_id, trust_policy_sha256(policy), policy.revision_id),
        },
    }
    grant = CapabilityGrant(
        "grant:governance", "urn:elba:principal:canon-operator", (action,), (target["object_id"],),
        ("GOVERNANCE",), ("urn:elba:branch:governance",), now - timedelta(minutes=1), now + timedelta(minutes=10),
        TypedRef("object", "1" * 64, "urn:elba:verification:governance-grant", "1"),
    )

    def processor() -> CommandProcessor:
        return CommandProcessor(
            authorization=AuthorizationEvaluator((grant,)), receipts=AuditReceiptService(tmp_path / "governance-audit.jsonl"),
            idempotency=DurableIdempotencyStore(tmp_path / "governance-idempotency.jsonl"), snapshot_provider=lambda: "snapshot-1",
            revision_provider=lambda _: 0, executor_ref=_ref("urn:elba:component:control", "2" * 64),
            signature_verifier=CommandSignatureVerifier(policy), clock=lambda: now,
        )

    def handler(envelope: CommandEnvelope):
        return gateway.commit(
            package,
            write_plan_hash=str(envelope.write_plan_hash or ""),
            dry_run=envelope.dry_run,
        )

    dry = processor().execute(CommandEnvelope.from_dict(_sign(value, policy, now)), handler)
    assert (dry.status, dry.outcome) == ("COMPLETED", "NO_OP")
    assert dry.write_plan_hash == canonical_sha256(dry.write_plan)
    commit = {
        **value,
        "command_id": "urn:elba:command:governance:commit",
        "idempotency_key": "urn:elba:idempotency:governance:commit",
        "input_refs": [checkpoint, dict(dry.validation_receipt_ref)],
        "nonce": "governance-commit",
        "dry_run": False,
        "write_plan_hash": dry.write_plan_hash,
        "confirmation_token": None,
    }
    commit["confirmation_token"] = CommandEnvelope.from_dict(commit).confirmation_binding
    result = processor().execute(CommandEnvelope.from_dict(_sign(commit, policy, now)), handler)
    assert (result.status, result.outcome) == ("COMPLETED", "COMMITTED")
    completed = AuditReceiptService(tmp_path / "governance-audit.jsonl").resolve(result.audit_receipt_ref, expected_kind="command.completed")
    assert completed["payload"]["confirmed_write_plan_hash"] == dry.write_plan_hash
    assert completed["payload"]["validation_receipt_ref"] == dry.validation_receipt_ref
    assert completed["payload"]["write_plan"] == [dict(item) for item in dry.write_plan]
    assert len(list((tmp_path / "governance").rglob("*.json"))) == 1
