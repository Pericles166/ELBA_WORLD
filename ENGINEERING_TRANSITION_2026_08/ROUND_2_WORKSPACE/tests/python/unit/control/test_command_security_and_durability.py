from __future__ import annotations

import base64
from datetime import datetime, timedelta, timezone
from pathlib import Path

from elba_control.audit.receipts import AuditReceiptService
from elba_control.commands.base import CommandProcessor
from elba_control.commands.idempotency import DurableIdempotencyStore
from elba_control.protocol.messages import CommandEnvelope, requested_action_for, sha256_json
from elba_control.security.authorization import AuthorizationEvaluator, CapabilityGrant
from elba_control.security.signatures import CommandSignatureVerifier, signing_message, trust_policy_sha256
from elba_world_runtime.authority import TrustKey, TrustPolicy, ed25519_public_from_seed, ed25519_sign
from elba_world_runtime.identity import TypedRef


SEED = bytes.fromhex("000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f")
ZERO = "0" * 64


def _b64(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")


def _ref(identity: str, digest: str = ZERO) -> dict:
    return TypedRef("object", digest, identity, "1").to_dict()


def _policy(action: str, now: datetime) -> TrustPolicy:
    key = TrustKey(
        "command-key",
        ed25519_public_from_seed(SEED),
        "urn:elba:principal:operator",
        frozenset({"SIGN"}),
        (now - timedelta(hours=1)).isoformat(),
        (now + timedelta(hours=1)).isoformat(),
        permitted_subject_prefixes=("urn:elba:principal:",),
        permitted_actions=frozenset({action}),
    )
    return TrustPolicy("urn:elba:trust:commands", "1", {key.key_id: key}, frozenset({key.key_id}))


def _signed_document(command_type: str, now: datetime, policy: TrustPolicy, *, parameters=None, dry_run=True, write_plan_hash=None, confirmation_token=None) -> dict:
    action = requested_action_for(command_type)
    parameters = parameters or {"diagnostic": True}
    target = _ref("urn:elba:subject:test")
    principal = _ref("urn:elba:principal:operator")
    branch = _ref("urn:elba:branch:test")
    unsigned = {
        "command_id": "urn:elba:command:1",
        "command_type": command_type,
        "idempotency_key": "urn:elba:idempotency:1",
        "requested_action": action,
        "target_subject_ref": target,
        "target_lane": "INTERVENTION",
        "branch_ref": branch,
        "realization_ref": _ref("urn:elba:realization:test"),
        "expected_snapshot_id": "snapshot-1",
        "expected_revision": 0,
        "principal_ref": principal,
        "session_ref": _ref("urn:elba:session:test"),
        "permission_context_ref": _ref("urn:elba:permission:test"),
        "authority_refs": [],
        "qualification_refs": [],
        "input_refs": [],
        "parameters": parameters,
        "parameters_sha256": sha256_json(parameters),
        "requested_at": now.isoformat(),
        "not_after": (now + timedelta(minutes=5)).isoformat(),
        "nonce": "nonce-1",
        "dry_run": dry_run,
        "write_plan_hash": write_plan_hash,
        "confirmation_token": confirmation_token,
        "correlation_id": "correlation-1",
    }
    signature = ed25519_sign(SEED, signing_message(unsigned))
    return {
        **unsigned,
        "signature": {
            "profile": "ED25519/JCS-SHA256/v1",
            "key_id": "command-key",
            "signer_subject": "urn:elba:principal:operator",
            "signature_base64url": _b64(signature),
            "signed_at": now.isoformat(),
            "trust_policy_ref": _ref(policy.policy_id, trust_policy_sha256(policy)),
        },
    }


def _plan_response() -> dict:
    plan = {"boundary_id": "USER_SELECTED_EXPORT", "target": "diagnostic.json"}
    return {"status": "COMPLETED", "outcome": "NO_OP", "write_plan": plan, "write_plan_hash": sha256_json(plan)}


def _resign(document: dict, policy: TrustPolicy, now: datetime) -> dict:
    unsigned = {name: value for name, value in document.items() if name != "signature"}
    return {
        **unsigned,
        "signature": {
            **document["signature"],
            "signature_base64url": _b64(ed25519_sign(SEED, signing_message(unsigned))),
            "trust_policy_ref": _ref(policy.policy_id, trust_policy_sha256(policy)),
            "signed_at": now.isoformat(),
        },
    }


def _processor(
    root: Path,
    now: datetime,
    policy: TrustPolicy,
    *,
    revision=0,
    command_type: str = "diagnostics_bundle.export",
) -> CommandProcessor:
    action = requested_action_for(command_type)
    verified = TypedRef("object", "1" * 64, "urn:elba:verification:grant", "1")
    grant = CapabilityGrant(
        grant_id="grant-1",
        principal_id="urn:elba:principal:operator",
        capabilities=(action,),
        subject_ids=("urn:elba:subject:test",),
        lanes=("DIAGNOSTIC", "INTERVENTION"),
        branches=("urn:elba:branch:test",),
        valid_from=now - timedelta(minutes=1),
        valid_until=now + timedelta(minutes=10),
        verification_receipt_ref=verified,
    )
    return CommandProcessor(
        authorization=AuthorizationEvaluator((grant,)),
        receipts=AuditReceiptService(root / "receipts.jsonl"),
        idempotency=DurableIdempotencyStore(root / "idempotency.jsonl"),
        snapshot_provider=lambda: "snapshot-1",
        revision_provider=lambda _: revision,
        executor_ref=_ref("urn:elba:component:control", "2" * 64),
        signature_verifier=CommandSignatureVerifier(policy),
        clock=lambda: now,
    )


def test_signed_action_binding_and_signature_tamper_fail_closed(tmp_path):
    now = datetime.now(timezone.utc)
    policy = _policy(requested_action_for("diagnostics_bundle.export"), now)
    valid = _signed_document("diagnostics_bundle.export", now, policy)
    result = _processor(tmp_path, now, policy).execute(CommandEnvelope.from_dict(valid), lambda _: _plan_response())
    assert result.status == "COMPLETED"
    assert result.write_plan_hash == sha256_json(result.write_plan)
    assert result.validation_receipt_ref is not None

    spoof = {**valid, "idempotency_key": "spoof-key", "requested_action": "CONTROL_COMMAND::world_execution.start"}
    spoof_result = _processor(tmp_path / "spoof", now, policy).execute(CommandEnvelope.from_dict(spoof), lambda _: {})
    assert (spoof_result.status, spoof_result.error_code) == ("REJECTED", "EW-AUTH-403-ACCESS_DENIED")

    altered_parameters = {"diagnostic": False}
    tampered = {**valid, "idempotency_key": "tampered-key", "parameters": altered_parameters, "parameters_sha256": sha256_json(altered_parameters)}
    tampered_result = _processor(tmp_path / "tampered", now, policy).execute(CommandEnvelope.from_dict(tampered), lambda _: {})
    assert (tampered_result.status, tampered_result.error_code) == ("REJECTED", "EW-TRUST-422-SIGNATURE_INVALID")


def test_domain_write_plan_ready_status_is_normalized_before_wire_serialization(tmp_path):
    now = datetime.now(timezone.utc)
    policy = _policy(requested_action_for("diagnostics_bundle.export"), now)
    plan = {"boundary_id": "USER_SELECTED_EXPORT", "target": "normalized.json"}
    result = _processor(tmp_path, now, policy).execute(
        CommandEnvelope.from_dict(_signed_document("diagnostics_bundle.export", now, policy)),
        lambda _: {"status": "WRITE_PLAN_READY", "write_plan": plan, "write_plan_hash": sha256_json(plan)},
    )
    assert (result.status, result.outcome) == ("COMPLETED", "NO_OP")
    assert result.to_dict()["write_plan_hash"] == sha256_json(plan)


def test_idempotency_survives_process_recomposition_and_revision_is_checked(tmp_path):
    now = datetime.now(timezone.utc)
    policy = _policy(requested_action_for("diagnostics_bundle.export"), now)
    envelope = CommandEnvelope.from_dict(_signed_document("diagnostics_bundle.export", now, policy))
    first = _processor(tmp_path, now, policy).execute(envelope, lambda _: _plan_response())
    replay = _processor(tmp_path, now, policy).execute(envelope, lambda _: (_ for _ in ()).throw(AssertionError("replayed handler")))
    assert replay.to_dict() == first.to_dict()

    changed = {**envelope.to_dict(), "idempotency_key": "revision-key", "expected_revision": 1}
    changed_unsigned = {name: value for name, value in changed.items() if name != "signature"}
    changed["signature"] = {**changed["signature"], "signature_base64url": _b64(ed25519_sign(SEED, signing_message(changed_unsigned)))}
    conflict = _processor(tmp_path / "revision", now, policy).execute(CommandEnvelope.from_dict(changed), lambda _: {})
    assert (conflict.status, conflict.error_code) == ("CONFLICT", "EW-STATE-409-REVISION_CONFLICT")


def test_commit_confirmation_is_bound_to_exact_state_and_write_plan(tmp_path):
    now = datetime.now(timezone.utc)
    action = requested_action_for("diagnostics_bundle.export")
    policy = _policy(action, now)
    dry_document = _signed_document("diagnostics_bundle.export", now, policy)
    dry_result = _processor(tmp_path, now, policy).execute(
        CommandEnvelope.from_dict(dry_document), lambda _: _plan_response()
    )
    draft = _signed_document(
        "diagnostics_bundle.export",
        now,
        policy,
        dry_run=False,
        write_plan_hash=dry_result.write_plan_hash,
    )
    draft.update({
        "command_id": "urn:elba:command:2",
        "idempotency_key": "urn:elba:idempotency:2",
        "input_refs": [dict(dry_result.validation_receipt_ref)],
        "nonce": "nonce-2",
    })
    draft["confirmation_token"] = CommandEnvelope.from_dict(draft).confirmation_binding
    confirmed = _resign(draft, policy, now)
    result = _processor(tmp_path, now, policy).execute(
        CommandEnvelope.from_dict(confirmed), lambda _: {"status": "COMPLETED", "outcome": "COMMITTED"}
    )
    assert result.outcome == "COMMITTED"
    assert result.validation_receipt_ref == dry_result.validation_receipt_ref

    stale = {**confirmed, "command_id": "urn:elba:command:3", "idempotency_key": "stale-confirmation", "write_plan_hash": "b" * 64, "confirmation_token": None}
    stale["confirmation_token"] = CommandEnvelope.from_dict(stale).confirmation_binding
    stale = _resign(stale, policy, now)
    denied = _processor(tmp_path / "stale", now, policy).execute(CommandEnvelope.from_dict(stale), lambda _: {})
    assert (denied.status, denied.error_code) == ("CONFLICT", "EW-INTEGRITY-422-REFERENCE_BROKEN")


def test_ehs_and_async_start_completion_receipts_retain_confirmed_plan_identity(tmp_path):
    now = datetime.now(timezone.utc)
    cases = (
        (
            "claim.create_draft",
            {"boundary_id": "EHS_STORE", "object_kind": "claim", "object_id": "claim-1", "revision": 1},
            {"status": "COMPLETED", "outcome": "COMMITTED", "committed_revision_refs": [_ref("urn:elba:claim:claim-1", "3" * 64)]},
        ),
        (
            "world_execution.start",
            {"boundary_id": "SUCCESSOR_EXECUTION_STORE", "target_subject_ref": _ref("urn:elba:subject:test")},
            {"status": "ACCEPTED", "execution_ref": _ref("urn:elba:execution:async-1", "4" * 64)},
        ),
    )
    for index, (command_type, plan, committed_outcome) in enumerate(cases, start=1):
        policy = _policy(requested_action_for(command_type), now)
        root = tmp_path / str(index)
        parameters = {"case": command_type, "immutable": True}
        dry_document = _signed_document(command_type, now, policy, parameters=parameters)
        dry = _processor(root, now, policy, command_type=command_type).execute(
            CommandEnvelope.from_dict(dry_document),
            lambda _: {
                "status": "COMPLETED",
                "outcome": "NO_OP",
                "write_plan": plan,
                "write_plan_hash": sha256_json(plan),
            },
        )
        commit_document = _signed_document(
            command_type,
            now,
            policy,
            parameters=parameters,
            dry_run=False,
            write_plan_hash=dry.write_plan_hash,
        )
        commit_document.update({
            "command_id": f"urn:elba:command:completion-receipt:{index}",
            "idempotency_key": f"urn:elba:idempotency:completion-receipt:{index}",
            "input_refs": [dict(dry.validation_receipt_ref)],
            "nonce": f"completion-receipt-{index}",
        })
        commit_document["confirmation_token"] = CommandEnvelope.from_dict(commit_document).confirmation_binding
        result = _processor(root, now, policy, command_type=command_type).execute(
            CommandEnvelope.from_dict(_resign(commit_document, policy, now)),
            lambda _: committed_outcome,
        )
        completed = AuditReceiptService(root / "receipts.jsonl").resolve(
            result.audit_receipt_ref, expected_kind="command.completed"
        )
        assert completed["payload"]["confirmed_write_plan_hash"] == dry.write_plan_hash
        assert completed["payload"]["validation_receipt_ref"] == dry.validation_receipt_ref
        assert completed["payload"]["write_plan"] == plan
        assert completed["payload"]["write_plan_hash"] == dry.write_plan_hash
        if command_type == "world_execution.start":
            assert result.status == "ACCEPTED"
            assert result.write_plan is None and result.write_plan_hash is None
        else:
            assert result.status == "COMPLETED"
            assert result.write_plan == plan and result.write_plan_hash == dry.write_plan_hash


def test_missing_tampered_and_expired_validation_receipts_fail_before_handler(tmp_path):
    now = datetime.now(timezone.utc)
    policy = _policy(requested_action_for("diagnostics_bundle.export"), now)
    dry = _processor(tmp_path, now, policy).execute(
        CommandEnvelope.from_dict(_signed_document("diagnostics_bundle.export", now, policy)),
        lambda _: _plan_response(),
    )
    exact_ref = dict(dry.validation_receipt_ref)
    durable = AuditReceiptService(tmp_path / "receipts.jsonl").resolve(
        exact_ref, expected_kind="control.write-plan.validated"
    )
    binding = durable["payload"]["binding"]
    assert binding["binding_version"] == "1.0.0"
    assert binding["command_family"] == "diagnostics_bundle.export"
    assert binding["commit_command_types"] == ["diagnostics_bundle.export"]
    assert binding["target_subject_ref"]["object_id"] == "urn:elba:subject:test"
    assert binding["target_lane"] == "INTERVENTION"
    assert binding["branch_ref"]["object_id"] == "urn:elba:branch:test"
    assert binding["realization_ref"]["object_id"] == "urn:elba:realization:test"
    assert binding["principal_ref"]["object_id"] == "urn:elba:principal:operator"
    assert binding["session_ref"]["object_id"] == "urn:elba:session:test"
    assert binding["permission_context_ref"]["object_id"] == "urn:elba:permission:test"
    assert binding["authority_refs"] == []
    assert binding["qualification_refs"] == []
    assert binding["expected_snapshot_id"] == "snapshot-1"
    assert binding["expected_revision"] == 0
    assert binding["source_input_refs"] == []
    assert binding["planned_parameters_sha256"] == sha256_json({"diagnostic": True})
    assert binding["write_plan_hash"] == dry.write_plan_hash
    assert binding["valid_until"] == (now + timedelta(minutes=5)).isoformat()

    def commit_document(sequence: int, input_refs: list[dict], *, not_after=None) -> dict:
        value = _signed_document(
            "diagnostics_bundle.export", now, policy, dry_run=False, write_plan_hash=dry.write_plan_hash
        )
        value.update({
            "command_id": f"urn:elba:command:receipt-negative:{sequence}",
            "idempotency_key": f"urn:elba:idempotency:receipt-negative:{sequence}",
            "input_refs": input_refs,
            "nonce": f"receipt-negative-{sequence}",
        })
        if not_after is not None:
            value["not_after"] = not_after
        value["confirmation_token"] = CommandEnvelope.from_dict(value).confirmation_binding
        return _resign(value, policy, now)

    called = False

    def forbidden_handler(_: CommandEnvelope):
        nonlocal called
        called = True
        raise AssertionError("commit handler must not run")

    missing = _processor(tmp_path, now, policy).execute(
        CommandEnvelope.from_dict(commit_document(1, [])), forbidden_handler
    )
    tampered_ref = {**exact_ref, "sha256": "f" * 64}
    tampered = _processor(tmp_path, now, policy).execute(
        CommandEnvelope.from_dict(commit_document(2, [tampered_ref])), forbidden_handler
    )
    expired = _processor(tmp_path, now + timedelta(minutes=6), policy).execute(
        CommandEnvelope.from_dict(
            commit_document(3, [exact_ref], not_after=(now + timedelta(minutes=15)).isoformat())
        ),
        forbidden_handler,
    )
    malformed_binding = {**binding, "write_plan": []}
    malformed_ref = AuditReceiptService(tmp_path / "receipts.jsonl").append(
        "control.write-plan.validated",
        {"binding": malformed_binding, "binding_sha256": sha256_json(malformed_binding)},
        correlation_id="correlation-malformed",
    )
    malformed = _processor(tmp_path, now, policy).execute(
        CommandEnvelope.from_dict(commit_document(4, [malformed_ref])), forbidden_handler
    )
    old_kind_ref = AuditReceiptService(tmp_path / "receipts.jsonl").append(
        "command.validation",
        {"binding": binding, "binding_sha256": sha256_json(binding)},
        correlation_id="correlation-old-kind",
    )
    old_kind = _processor(tmp_path, now, policy).execute(
        CommandEnvelope.from_dict(commit_document(5, [old_kind_ref])), forbidden_handler
    )
    assert called is False
    assert (missing.status, missing.error_code) == ("CONFLICT", "EW-WB-409-WRITE_PLAN_CHANGED")
    assert (tampered.status, tampered.error_code) == ("CONFLICT", "EW-INTEGRITY-422-REFERENCE_BROKEN")
    assert (expired.status, expired.error_code) == ("CONFLICT", "EW-WB-409-WRITE_PLAN_CHANGED")
    assert (malformed.status, malformed.error_code) == ("CONFLICT", "EW-WB-409-WRITE_PLAN_CHANGED")
    assert (old_kind.status, old_kind.error_code) == ("CONFLICT", "EW-WB-409-WRITE_PLAN_CHANGED")


def test_confirmation_digest_changes_for_every_authority_and_execution_binding():
    now = datetime.now(timezone.utc)
    policy = _policy(requested_action_for("diagnostics_bundle.export"), now)
    source = _signed_document(
        "diagnostics_bundle.export",
        now,
        policy,
        dry_run=False,
        write_plan_hash="a" * 64,
    )
    original = CommandEnvelope.from_dict(source).confirmation_binding
    mutations = (
        {"command_type": "status_evidence.export", "requested_action": requested_action_for("status_evidence.export")},
        {"target_lane": "GOVERNANCE"},
        {"branch_ref": _ref("urn:elba:branch:other")},
        {"realization_ref": _ref("urn:elba:realization:other")},
        {"authority_refs": [_ref("urn:elba:authority:other")]},
        {"qualification_refs": [_ref("urn:elba:qualification:other")]},
        {"input_refs": [_ref("urn:elba:checkpoint:other")]},
    )
    for mutation in mutations:
        changed = {**source, **mutation}
        assert CommandEnvelope.from_dict(changed).confirmation_binding != original
