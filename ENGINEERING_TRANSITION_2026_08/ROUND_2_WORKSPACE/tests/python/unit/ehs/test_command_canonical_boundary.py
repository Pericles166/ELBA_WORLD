from __future__ import annotations

from dataclasses import replace

import pytest

from elba_ehs.api.commands import CommandContext, EHSCommandService
from elba_ehs.catalog.store import EHSObjectStore
from elba_ehs.core import EHSValidationError, object_ref_for
from elba_ehs.permissions.capabilities import Capability
from elba_ehs.policy.claim_policy import (
    ClaimPolicy,
    ClaimPolicyRule,
    ClaimPolicyStatus,
    PolicyOutcome,
)
from elba_ehs.claims.claims import ClaimLevel
from elba_ehs.review.disposition import ReviewRecord, ReviewRecordStatus

from .fixtures import NOW, charter, ref, snapshot


def _context(permission, key: str) -> CommandContext:
    return CommandContext(
        command_id=f"command-{key}",
        idempotency_key=key,
        principal_id=permission.principal_id,
        session_id=permission.session_id,
        permission_snapshot=permission,
        permission_snapshot_ref=object_ref_for(
            "permission-snapshot", permission.snapshot_id, 1, permission
        ),
        authority_ref=permission.source_refs[0],
        requested_at=NOW,
        correlation_id=f"correlation-{key}",
    )


def test_command_persists_the_schema_validated_payload_as_authoritative_hash() -> None:
    store = EHSObjectStore()
    service = EHSCommandService(store)
    value = charter()
    permission = snapshot(Capability.CHARTER_DRAFT.value)

    receipt = service.append(
        command_type="charter.create",
        kind="research-charter",
        object_id=value.charter_id,
        revision=value.revision,
        value=value,
        context=_context(permission, "canonical-charter"),
    )

    binding = store.contract_binding(receipt.object_ref)
    assert receipt.object_ref.sha256 == binding.payload_sha256
    assert receipt.canonical_payload_sha256 == binding.payload_sha256
    assert receipt.canonical_schema_id.endswith("/ehs/research-charter.schema.json")
    assert store.resolve_canonical(receipt.object_ref)["lane"] == "EHS"
    assert store.resolve(receipt.object_ref) == value
    store.verify()


@pytest.mark.parametrize(
    ("command_type", "kind", "value", "capability", "revision", "predecessor_ref", "error"),
    (
        (
            "charter.create",
            "claim",
            charter(),
            Capability.CHARTER_DRAFT,
            1,
            None,
            "EHS_COMMAND_KIND_MISMATCH",
        ),
        (
            "charter.create",
            "research-charter",
            {"charter_id": "forged"},
            Capability.CHARTER_DRAFT,
            1,
            None,
            "EHS_SCHEMA_TYPE_MISMATCH",
        ),
        (
            "product.request_publication",
            "publication-request",
            {"product_ref": "forged"},
            Capability.PUBLICATION_REQUEST,
            1,
            None,
            "EHS_COMMAND_KIND_MISMATCH",
        ),
        (
            "product.request_publication",
            "historiographical-product",
            {"product_status": "PUBLISHED"},
            Capability.PUBLICATION_REQUEST,
            2,
            ref("historiographical-product", "forged"),
            "EHS_SCHEMA_TYPE_MISMATCH",
        ),
    ),
)
def test_kind_type_and_publication_spoofs_fail_with_zero_writes(
    command_type, kind, value, capability, revision, predecessor_ref, error
) -> None:
    store = EHSObjectStore()
    permission = snapshot(capability.value)
    with pytest.raises(EHSValidationError, match=error):
        EHSCommandService(store).append(
            command_type=command_type,
            kind=kind,
            object_id="forged",
            revision=revision,
            value=value,
            context=_context(permission, f"deny-{command_type}-{kind}"),
            predecessor_ref=predecessor_ref,
        )
    assert store.records() == ()


def test_value_identity_and_revision_are_closed_before_write() -> None:
    store = EHSObjectStore()
    value = charter()
    permission = snapshot(Capability.CHARTER_DRAFT.value)
    with pytest.raises(EHSValidationError, match="EHS_OBJECT_ID_MISMATCH"):
        EHSCommandService(store).append(
            command_type="charter.create",
            kind="research-charter",
            object_id="another-charter",
            revision=1,
            value=value,
            context=_context(permission, "identity-mismatch"),
        )
    with pytest.raises(EHSValidationError, match="EHS_COMMAND_CREATE_REVISION_INVALID"):
        EHSCommandService(store).append(
            command_type="charter.create",
            kind="research-charter",
            object_id=value.charter_id,
            revision=2,
            value=replace(value, revision=2),
            context=_context(permission, "revision-mismatch"),
            predecessor_ref=ref("research-charter", value.charter_id),
        )
    assert store.records() == ()


def test_idempotent_replay_still_requires_current_authorization() -> None:
    store = EHSObjectStore()
    value = charter()
    permitted = snapshot(Capability.CHARTER_DRAFT.value)
    context = _context(permitted, "idempotent-auth")
    service = EHSCommandService(store)
    first = service.append(
        command_type="charter.create",
        kind="research-charter",
        object_id=value.charter_id,
        revision=1,
        value=value,
        context=context,
    )
    assert service.append(
        command_type="charter.create",
        kind="research-charter",
        object_id=value.charter_id,
        revision=1,
        value=value,
        context=context,
    ) == first
    assert len(store.records()) == 1


def test_policy_activation_and_review_closure_fail_closed_before_write() -> None:
    policy_store = EHSObjectStore()
    policy = ClaimPolicy(
        claim_policy_id="policy-1",
        revision=1,
        target_level=ClaimLevel.EXPLORATORY,
        rules=(ClaimPolicyRule("rule-1", "bound inputs", PolicyOutcome.ALLOW, "BOUND"),),
        evidence_ceiling_rules=(("NONE", "ABSTAIN"),),
        uncertainty_language_rules=(("EXPLORATORY", "tentative"),),
        downgrade_rules=(("INCOMPLETE", "EXPLORATORY"),),
        abstention_rules=(("NO_SUPPORT", "ABSTAIN"),),
        override_policy_ref=ref("claim-policy-override", "none"),
        status=ClaimPolicyStatus.ACTIVE,
        authority_ref=ref("authority", "another-authority"),
    )
    policy_permission = snapshot(Capability.CLAIM_POLICY_ACTIVATE.value)
    with pytest.raises(EHSValidationError, match="EHS_CLAIM_POLICY_AUTHORITY_MISMATCH"):
        EHSCommandService(policy_store).append(
            command_type="claim_policy.activate",
            kind="claim-policy",
            object_id=policy.claim_policy_id,
            revision=policy.revision,
            value=policy,
            context=_context(policy_permission, "policy-authority-mismatch"),
        )
    assert policy_store.records() == ()

    review_store = EHSObjectStore()
    assignment_ref = ref("review-assignment", "missing")
    report_ref = ref("review-report", "missing")
    adjudication_ref = ref("adjudication", "missing")
    record = ReviewRecord(
        review_record_id="review-record-unresolved",
        revision=1,
        submission_ref=ref("review-submission", "missing"),
        assignment_ref=assignment_ref,
        report_ref=report_ref,
        adjudication_ref=adjudication_ref,
        status=ReviewRecordStatus.CLOSED,
        provenance_refs=(assignment_ref, report_ref, adjudication_ref),
    )
    review_permission = snapshot(Capability.ADJUDICATE.value)
    with pytest.raises(EHSValidationError, match="EHS_REVIEW_RECORD_CHAIN_UNRESOLVED"):
        EHSCommandService(review_store).append(
            command_type="review_record.close",
            kind="review-record",
            object_id=record.review_record_id,
            revision=record.revision,
            value=record,
            context=_context(review_permission, "review-chain-unresolved"),
        )
    assert review_store.records() == ()
