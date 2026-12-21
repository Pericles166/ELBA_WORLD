from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

import pytest

from elba_ehs.claims.claims import ClaimLevel
from elba_ehs.catalog.store import EHSObjectStore, SQLiteEHSObjectStore
from elba_ehs.core import (
    EHSValidationError,
    ToolInvocationRecord,
    content_sha256,
    object_ref_for,
)
from elba_ehs.identity.agents import AgentIdentity
from elba_ehs.identity.providers import ProviderIdentity, ProviderStatus
from elba_ehs.policy.claim_policy import (
    ClaimPolicy,
    ClaimPolicyRule,
    ClaimPolicyStatus,
    PolicyOutcome,
)
from elba_ehs.policy.harm import (
    HarmAggregationRules,
    HarmRepresentation,
    HarmRepresentationStatus,
)
from elba_ehs.review.disposition import ReviewRecord, ReviewRecordStatus
from elba_ehs.synthesis.dependency_invalidation import (
    ClaimDependency,
    ClaimDependencyStatus,
    DependencyRelation,
    ImpactDecision,
    Materiality,
    RevisionImpact,
)
from elba_ehs.validation.schemas import validate_domain_object

from .fixtures import NOW, charter, ref, sha


def test_core_ref_and_both_stores_use_one_canonical_hash(tmp_path) -> None:
    value = charter()
    expected = object_ref_for("research-charter", value.charter_id, 1, value)
    binding = validate_domain_object("research-charter", value, operation="append", at=NOW)
    assert expected.sha256 == binding.payload_sha256

    memory = EHSObjectStore()
    memory_receipt = memory.append(
        kind="research-charter", object_id=value.charter_id, revision=1, value=value
    )
    assert memory_receipt.ref == expected

    database = tmp_path / "ehs.sqlite3"
    with SQLiteEHSObjectStore(database) as durable:
        durable_receipt = durable.append(
            kind="research-charter", object_id=value.charter_id, revision=1, value=value
        )
        assert durable_receipt.ref == expected
        assert durable.resolve_canonical(expected) == binding.payload_dict()
    with SQLiteEHSObjectStore(database) as reopened:
        assert reopened.resolve(expected) == value
        reopened.verify()


def test_governed_store_rejects_raw_dict_and_unknown_kind_without_writes() -> None:
    store = EHSObjectStore()
    with pytest.raises(EHSValidationError, match="EHS_SCHEMA_TYPE_MISMATCH"):
        store.append(
            kind="claim",
            object_id="claim-raw",
            revision=1,
            value={"claim_text": "not a typed canonical claim"},
        )
    with pytest.raises(EHSValidationError, match="EHS_SCHEMA_KIND_UNKNOWN"):
        store.append(
            kind="invented-authoritative-kind",
            object_id="invented",
            revision=1,
            value={"status": "APPROVED"},
        )
    assert store.records() == ()


def test_append_canonical_recomputes_projection_from_the_same_typed_value() -> None:
    store = EHSObjectStore()
    value_a = charter()
    value_b = replace(value_a, subject="Different research subject")
    binding_b = validate_domain_object(
        "research-charter", value_b, operation="create", at=NOW
    )
    with pytest.raises(EHSValidationError, match="EHS_CANONICAL_DOMAIN_BINDING_MISMATCH"):
        store.append_canonical(
            kind="research-charter",
            object_id=value_a.charter_id,
            revision=1,
            value=value_a,
            canonical_binding=binding_b,
            operation="create",
            at=NOW,
        )
    assert store.records() == ()


def test_activity_output_has_an_explicit_non_object_cas_path() -> None:
    store = EHSObjectStore()
    output = {"answer": "bounded provider output"}
    expected = object_ref_for("agent-output", "run-1:0", 1, output)
    receipt = store.append_activity_output(expected_ref=expected, value=output)
    assert receipt.ref == expected
    assert store.resolve_activity_output(expected) == output
    with pytest.raises(EHSValidationError, match="EHS_ACTIVITY_OUTPUT_NOT_OBJECT"):
        store.resolve_canonical(expected)
    store.verify()


def test_real_dependency_policy_harm_and_review_models_use_canonical_contracts() -> None:
    dependency = ClaimDependency(
        claim_dependency_id="claim-dependency-1",
        revision=1,
        claim_ref=ref("claim", "claim-1"),
        dependency_ref=ref("evidence-item", "evidence-1"),
        dependency_kind=DependencyRelation.EVIDENCE,
        materiality=Materiality.MATERIAL,
        status=ClaimDependencyStatus.ACTIVE,
        provenance_refs=(ref("authority", "dependency-authority"),),
    )
    policy = ClaimPolicy(
        claim_policy_id="claim-policy-1",
        revision=1,
        target_level=ClaimLevel.OFFICIAL_NONPUBLIC,
        rules=(
            ClaimPolicyRule(
                "rule-1",
                "admitted support required",
                PolicyOutcome.ABSTAIN,
                "INSUFFICIENT_ADMITTED_SUPPORT",
            ),
        ),
        evidence_ceiling_rules=(("LIMITED", "EXPLORATORY"),),
        uncertainty_language_rules=(("EXPLORATORY", "suggests"),),
        downgrade_rules=(("OFFICIAL_NONPUBLIC", "EXPLORATORY"),),
        abstention_rules=(("NONE", "ABSTAIN"),),
        override_policy_ref=ref("override-policy", "claim-policy-override"),
        status=ClaimPolicyStatus.ACTIVE,
        authority_ref=ref("authority", "claim-policy-authority"),
    )
    harm = HarmRepresentation(
        representation_id="harm-representation-1",
        revision=1,
        harm_process_refs=(ref("harm-process", "harm-process-1"),),
        affected_population_refs=(ref("population", "population-1"),),
        responsibility_assertion_refs=(
            ref("responsibility-assertion", "responsibility-1"),
        ),
        aggregation_rules=HarmAggregationRules(
            method="preserve disaggregated situated effects",
            risk_tier="HIGH",
            accountable_owner_ref=ref("principal", "harm-owner"),
            review_profile_ref=ref("review-profile", "harm-review-profile"),
            audience_safeguards=("retain affected-population context",),
            prohibited_framing=(
                "leaderboard",
                "reward",
                "points",
                "achievement",
                "optimization score",
            ),
        ),
        source_condition_refs=(ref("source-condition", "source-condition-1"),),
        access_policy_ref=ref("access-policy", "harm-access-policy"),
        claim_restrictions=("no unsupported aggregation",),
        status=HarmRepresentationStatus.REVIEW_REQUIRED,
        provenance_refs=(ref("evidence-item", "harm-evidence-1"),),
    )
    submission_ref = ref("review-submission", "submission-1")
    assignment_ref = ref("review-assignment", "assignment-1")
    report_ref = ref("review-report", "report-1")
    adjudication_ref = ref("adjudication", "adjudication-1")
    review_record = ReviewRecord(
        review_record_id="review-record-1",
        revision=1,
        submission_ref=submission_ref,
        assignment_ref=assignment_ref,
        report_ref=report_ref,
        adjudication_ref=adjudication_ref,
        status=ReviewRecordStatus.CLOSED,
        provenance_refs=(assignment_ref, report_ref, adjudication_ref),
    )
    store = EHSObjectStore()
    values = (
        ("claim-dependency", dependency.claim_dependency_id, dependency.revision, dependency),
        ("claim-policy", policy.claim_policy_id, policy.revision, policy),
        ("harm-representation", harm.representation_id, harm.revision, harm),
        ("review-record", review_record.review_record_id, review_record.revision, review_record),
    )
    receipts = {}
    for kind, object_id, revision, value in values:
        receipt = store.append(
            kind=kind,
            object_id=object_id,
            revision=revision,
            value=value,
        )
        receipts[kind] = receipt
        assert value.ref == receipt.ref
    assert store.resolve_canonical(receipts["claim-dependency"].ref)["dependency_kind"] == "EVIDENCE"
    assert store.resolve_canonical(receipts["claim-policy"].ref)["status"] == "ACTIVE"
    store.verify()


def test_agent_provider_tool_and_review_record_kinds_are_schema_bound() -> None:
    adapter_ref = ref("provider-adapter", "provider-adapter-1")
    provider = ProviderIdentity(
        provider_id="provider-1",
        revision=1,
        provider_name="Bound provider",
        service_class="MODEL_INFERENCE",
        model_registry_ref=ref("model-registry", "models-1"),
        data_policy_ref=ref("data-policy", "provider-data-policy"),
        status=ProviderStatus.ACTIVE,
        adapter_ref=adapter_ref,
        provenance_refs=(adapter_ref,),
    )
    agent = AgentIdentity(
        agent_id="agent-1",
        revision=1,
        owner_principal_id="principal-1",
        role="RESEARCHER",
        provider_ref=provider.ref(),
        model_id="model-1",
        model_revision_or_digest="model-revision-1",
        system_configuration_sha256=sha("agent-system-configuration"),
        tool_registry_ref=ref("tool-registry", "tools-1"),
        tool_policy_ref=ref("tool-policy", "tool-policy-1"),
        retrieval_index_refs=(ref("retrieval-index", "index-1"),),
        allowed_capabilities=("EHS_QUESTION_DRAFT",),
        valid_from=NOW,
        valid_until=NOW + timedelta(days=30),
    )
    invocation = ToolInvocationRecord(
        invocation_id="tool-invocation-1",
        revision=1,
        agent_run_ref=ref("agent-run", "run-1"),
        tool_ref=ref("tool-identity", "tool-1"),
        input_sha256=sha("tool-input"),
        output_sha256=sha("tool-output"),
        started_at=NOW,
        ended_at=NOW + timedelta(seconds=1),
        permission_snapshot_ref=ref("permission-snapshot", "snapshot-1"),
        status="COMPLETED",
        provenance_refs=(ref("tool-call-receipt", "receipt-1"),),
    )

    store = EHSObjectStore()
    values = (
        ("ai-provider-identity", provider.provider_id, provider.revision, provider),
        ("agent-identity", agent.agent_id, agent.revision, agent),
        ("tool-invocation", invocation.invocation_id, invocation.revision, invocation),
    )
    for kind, object_id, revision, value in values:
        receipt = store.append(
            kind=kind,
            object_id=object_id,
            revision=revision,
            value=value,
        )
        assert receipt.ref.sha256 == store.contract_binding(receipt.ref).payload_sha256
    store.verify()


def test_revision_impact_canonical_binding_retains_change_replacement_and_path() -> None:
    change_ref = ref("dependency-change", "change-1")
    changed_ref = ref("evidence-item", "evidence-old")
    replacement_ref = ref("evidence-item", "evidence-new")
    dependent_ref = ref("claim", "claim-dependent")
    path = (changed_ref, dependent_ref)
    relation_path = (DependencyRelation.EVIDENCE,)
    unsigned = (
        change_ref,
        changed_ref,
        replacement_ref,
        dependent_ref,
        path,
        relation_path,
        ImpactDecision.STALE_PENDING_REVIEW,
        "DEPENDENCY_SUPERSEDED",
        "ACTIVE",
        "STALE_PENDING_REVIEW",
        NOW,
    )
    impact = RevisionImpact(
        impact_id="impact-1",
        change_ref=change_ref,
        changed_ref=changed_ref,
        replacement_ref=replacement_ref,
        dependent_ref=dependent_ref,
        path=path,
        relation_path=relation_path,
        decision=ImpactDecision.STALE_PENDING_REVIEW,
        reason_code="DEPENDENCY_SUPERSEDED",
        prior_projection_status="ACTIVE",
        resulting_projection_status="STALE_PENDING_REVIEW",
        recorded_at=NOW,
        impact_sha256=content_sha256(unsigned),
    )
    binding = validate_domain_object("revision-impact", impact)
    provenance_ids = {
        item["object_id"] for item in binding.payload_dict()["provenance_refs"]
    }
    assert provenance_ids == {
        change_ref.object_id,
        replacement_ref.object_id,
        changed_ref.object_id,
        dependent_ref.object_id,
    }
    receipt = EHSObjectStore().append(
        kind="revision-impact",
        object_id=impact.impact_id,
        revision=1,
        value=impact,
    )
    assert receipt.ref == impact.ref
