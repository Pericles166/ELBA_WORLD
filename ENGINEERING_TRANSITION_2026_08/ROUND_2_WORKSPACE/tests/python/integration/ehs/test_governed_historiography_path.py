from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta, timezone
import hashlib
from pathlib import Path

import pytest

import elba_ehs
from elba_ehs.api import CommandContext, EHSCommandService, EHSWorkflow
from elba_ehs.api.commands import COMMAND_CAPABILITIES
from elba_ehs.catalog import (
    AdmissionDecision,
    Citation,
    CitationMode,
    ContentSelector,
    EHSObjectStore,
    EvidenceAdmission,
    EvidenceItem,
)
from elba_ehs.catalog.evidence import SelectorKind
from elba_ehs.claims import (
    CausalExplanation,
    Claim,
    ClaimEvidenceLink,
    ClaimLevel,
    ClaimStatus,
    ClaimType,
    CounterfactualComparison,
    EvidenceRelation,
)
from elba_ehs.core import EHSValidationError, ObjectRef, content_sha256, object_ref_for
from elba_ehs.identity import AgentIdentity, ProviderIdentity, ProviderStatus
from elba_ehs.orchestration import (
    ActivityNode,
    ActivityPlan,
    ActivityType,
    AgentExecutor,
    ProviderRegistry,
    ResourceBudget,
    RetryPolicy,
)
from elba_ehs.orchestration.persistence import AppendOnlyAgentRunPersistence
from elba_ehs.orchestration.providers.deterministic_test import DeterministicTestProvider
from elba_ehs.orchestration.tool_policy import ToolPolicy, ToolRegistry
from elba_ehs.permissions import Authorizer, Capability, CapabilityGrant, PermissionSnapshot
from elba_ehs.policy.claim_policy import (
    ClaimPolicy,
    ClaimPolicyEngine,
    ClaimPolicyEvaluationInputs,
    ClaimPolicyRule,
    ClaimPolicyStatus,
    PolicyOutcome,
)
from elba_ehs.products import HistoriographicalProduct, ProductStatus
from elba_ehs.research import (
    ClaimCeiling,
    Hypothesis,
    HypothesisStatus,
    QuestionStatus,
    ResearchCharter,
    ResearchQuestion,
)
from elba_ehs.review import (
    Adjudication,
    FindingCategory,
    FindingDecision,
    IndependenceInputs,
    IndependenceProfile,
    IndependenceResult,
    ReviewFinding,
    ReviewRecord,
    ReviewRecordStatus,
    ReviewReport,
    ReviewSeverity,
    assign_reviewer,
    assess_independence,
    seal_submission,
)
from elba_ehs.synthesis import (
    DependencyEdge,
    DependencyGraph,
    DependencyRelation,
    Materiality,
    StalePolicy,
    Synthesis,
    SynthesisStatus,
    create_revision,
)
from elba_ehs.validation import assert_no_controller_dependencies
from elba_world_runtime.identity import HistoricalInstant, TypedRef
from elba_world_runtime.observation import Observation


pytestmark = pytest.mark.integration

NOW = datetime(2026, 8, 25, 12, 0, tzinfo=timezone.utc)


def sha(seed: str) -> str:
    return hashlib.sha256(seed.encode("utf-8")).hexdigest()


def external_ref(kind: str, object_id: str, revision: int = 1) -> ObjectRef:
    return ObjectRef(kind, object_id, revision, sha(f"{kind}:{object_id}:{revision}"))


def runtime_ref(kind: str, object_id: str) -> TypedRef:
    return TypedRef(
        "object",
        sha(f"{kind}:{object_id}"),
        object_id,
        "1",
        artifact_path_hint=f"integration://{kind}/{object_id}",
    )


def permission_snapshot(principal: str, session: str, *capabilities: Capability) -> PermissionSnapshot:
    authority_ref = external_ref("authority", f"authority-{principal}")
    grants = tuple(
        CapabilityGrant(
            grant_id=f"grant-{principal}-{index}",
            principal_id=principal,
            capability=capability.value,
            scope=("*",),
            valid_from=NOW - timedelta(days=1),
            valid_until=NOW + timedelta(days=1),
            authority_ref=authority_ref,
        )
        for index, capability in enumerate(capabilities)
    )
    return PermissionSnapshot(
        snapshot_id=f"snapshot-{principal}",
        principal_id=principal,
        session_id=session,
        captured_at=NOW,
        grants=grants,
        source_refs=(authority_ref,),
    )


def command_context(snapshot: PermissionSnapshot, command_id: str) -> CommandContext:
    return CommandContext(
        command_id=command_id,
        idempotency_key=f"idempotency-{command_id}",
        principal_id=snapshot.principal_id,
        session_id=snapshot.session_id,
        permission_snapshot=snapshot,
        permission_snapshot_ref=object_ref_for(
            "permission-snapshot", snapshot.snapshot_id, 1, snapshot
        ),
        authority_ref=snapshot.source_refs[0],
        requested_at=NOW,
        correlation_id="integration-ehs-chain",
    )


def append(
    service: EHSCommandService,
    *,
    command_type: str,
    kind: str,
    object_id: str,
    value: object,
    snapshot: PermissionSnapshot,
    revision: int = 1,
    predecessor_ref: ObjectRef | None = None,
) -> ObjectRef:
    receipt = service.append(
        command_type=command_type,
        kind=kind,
        object_id=object_id,
        revision=revision,
        value=value,
        context=command_context(snapshot, f"{command_type}-{object_id}-{revision}"),
        predecessor_ref=predecessor_ref,
    )
    assert receipt.status == "COMPLETED"
    assert receipt.outcome == "COMMITTED"
    return receipt.object_ref


def independently_review(
    service: EHSCommandService,
    *,
    label: str,
    submission,
    submission_ref: ObjectRef,
    coordinator_snapshot: PermissionSnapshot,
    reviewer_snapshot: PermissionSnapshot,
    adjudicator_snapshot: PermissionSnapshot,
) -> tuple[ObjectRef, ObjectRef, ObjectRef]:
    profile = IndependenceProfile("strict-independent-review", 1)
    profile_ref = submission.requested_profile_ref
    inputs = IndependenceInputs(
        submission_ref=submission_ref,
        frozen_packet_sha256=content_sha256(submission.bundle_refs),
        submitter_principal_id=submission.author_principal_id,
        submitter_agent_instance_id=None,
        submitter_session_id=submission.author_session_id,
        submitter_provider_id=None,
        submitter_model_id=None,
        reviewer_principal_id=reviewer_snapshot.principal_id,
        reviewer_agent_instance_id=None,
        reviewer_session_id=reviewer_snapshot.session_id,
        reviewer_provider_id=None,
        reviewer_model_id=None,
        shared_mutable_conversation=False,
        shared_hidden_scratch_state=False,
        shared_mutable_memory=False,
        reviewer_permission_snapshot_ref=object_ref_for(
            "permission-snapshot", reviewer_snapshot.snapshot_id, 1, reviewer_snapshot
        ),
        reviewer_execution_ref=external_ref("review-execution", f"execution-{label}"),
        conflict_declarations=(
            ("personnel", "none"),
            ("organization", "none"),
            ("provider", "not applicable"),
            ("model", "not applicable"),
            ("tooling", "none"),
        ),
        frozen_packet_refs=submission.bundle_refs,
        supplemental_evidence_refs=(),
        supplemental_access_log_refs=(),
    )
    assessment = assess_independence(
        assessment_id=f"assessment-{label}",
        profile=profile,
        profile_ref=profile_ref,
        inputs=inputs,
        assessed_by="independence-policy-service",
        profile_resolver=lambda candidate: (
            profile
            if candidate == profile_ref
            else (_ for _ in ()).throw(KeyError(candidate))
        ),
        assessed_at=NOW,
    )
    assert assessment.result is IndependenceResult.PASS
    assessment_ref = append(
        service,
        command_type="reviewer_assignment.evaluate",
        kind="independence-assessment",
        object_id=assessment.assessment_id,
        value=assessment,
        snapshot=coordinator_snapshot,
    )
    assignment = assign_reviewer(
        assignment_id=f"assignment-{label}",
        submission=submission,
        submission_ref=submission_ref,
        reviewer_principal_id=reviewer_snapshot.principal_id,
        reviewer_agent_ref=None,
        reviewer_session_id=reviewer_snapshot.session_id,
        assessment=assessment,
        assessment_ref=assessment_ref,
        review_scope="all sealed claims, explanations, evidence, and dependencies",
        assigned_at=NOW,
        deadline=NOW + timedelta(days=7),
        assigning_authority_ref=coordinator_snapshot.source_refs[0],
        permission_snapshot_ref=object_ref_for(
            "permission-snapshot", coordinator_snapshot.snapshot_id, 1, coordinator_snapshot
        ),
        signature_ref=external_ref("signature", f"assignment-{label}"),
    )
    assignment_ref = append(
        service,
        command_type="reviewer_assignment.assign",
        kind="review-assignment",
        object_id=assignment.assignment_id,
        value=assignment,
        snapshot=coordinator_snapshot,
    )
    finding = ReviewFinding(
        finding_id=f"finding-{label}",
        claim_ref=submission.claim_refs[0],
        category=FindingCategory.UNCERTAINTY_FAILURE,
        severity=ReviewSeverity.ADVISORY,
        rationale="Retain the named source-survival limitation in every rendering.",
        evidence_refs=submission.dependency_refs[:1],
    )
    report = ReviewReport(
        report_id=f"report-{label}",
        assignment_ref=assignment_ref,
        submission_ref=submission_ref,
        submission_sha256=submission_ref.sha256,
        reviewer_principal_id=reviewer_snapshot.principal_id,
        reviewer_agent_ref=None,
        findings=(finding,),
        supplemental_evidence_refs=(),
        supplemental_access_log_refs=(),
        submitted_at=NOW + timedelta(hours=1),
        signature_ref=external_ref("signature", f"reviewer-{label}"),
    )
    report.validate_assignment(assignment, assignment_ref)
    report_ref = append(
        service,
        command_type="review_report.submit",
        kind="review-report",
        object_id=report.report_id,
        value=report,
        snapshot=reviewer_snapshot,
    )
    adjudication = Adjudication(
        adjudication_id=f"adjudication-{label}",
        submission_ref=submission_ref,
        report_refs=(report_ref,),
        decisions=((finding.finding_id, FindingDecision.ACCEPT),),
        adjudicator_principal_id=adjudicator_snapshot.principal_id,
        authority_ref=adjudicator_snapshot.source_refs[0],
        permission_snapshot_ref=object_ref_for(
            "permission-snapshot", adjudicator_snapshot.snapshot_id, 1, adjudicator_snapshot
        ),
        required_revisions=(),
        preserved_dissent=(),
        recorded_at=NOW + timedelta(hours=2),
    )
    adjudication_ref = append(
        service,
        command_type="adjudication.record",
        kind="adjudication",
        object_id=adjudication.adjudication_id,
        value=adjudication,
        snapshot=adjudicator_snapshot,
    )
    adjudication.validate_closure(
        submission=submission,
        report_refs=(report_ref,),
        reports=(report,),
        permission_snapshot=adjudicator_snapshot,
        permission_snapshot_ref=object_ref_for(
            "permission-snapshot", adjudicator_snapshot.snapshot_id, 1, adjudicator_snapshot
        ),
    )
    review_record = ReviewRecord(
        review_record_id=f"review-record-{label}",
        revision=1,
        submission_ref=submission_ref,
        assignment_ref=assignment_ref,
        report_ref=report_ref,
        adjudication_ref=adjudication_ref,
        status=ReviewRecordStatus.CLOSED,
        provenance_refs=(assignment_ref, report_ref, adjudication_ref),
    )
    review_record_ref = append(
        service,
        command_type="review_record.close",
        kind="review-record",
        object_id=review_record.review_record_id,
        value=review_record,
        snapshot=adjudicator_snapshot,
    )
    return report_ref, adjudication_ref, review_record_ref


def test_complete_governed_historiography_path_is_content_bound_and_fail_closed() -> None:
    store = EHSObjectStore()
    service = EHSCommandService(store)
    author = permission_snapshot(
        "author",
        "session-author",
        Capability.CHARTER_DRAFT,
        Capability.QUESTION_DRAFT,
        Capability.QUESTION_TRANSITION,
        Capability.OBSERVATION_CREATE,
        Capability.EVIDENCE_BIND,
        Capability.CITATION_DRAFT,
        Capability.CLAIM_DRAFT,
        Capability.CLAIM_POLICY_ACTIVATE,
        Capability.CLAIM_LINK,
        Capability.ACTIVITY_PLAN_DRAFT,
        Capability.AGENT_ACTIVITY_SUBMIT,
        Capability.EXPLANATION_DRAFT,
        Capability.REVIEW_SEAL,
        Capability.SYNTHESIS_DRAFT,
        Capability.REVISION_DRAFT,
        Capability.IMPACT_RECORD,
        Capability.PRODUCT_DRAFT,
    )
    admitter = permission_snapshot("admitter", "session-admitter", Capability.EVIDENCE_ADMIT)
    coordinator = permission_snapshot("coordinator", "session-coordinator", Capability.REVIEW_ASSIGN)
    reviewer = permission_snapshot("reviewer", "session-reviewer", Capability.REVIEW_SUBMIT)
    adjudicator = permission_snapshot("adjudicator", "session-adjudicator", Capability.ADJUDICATE)
    review_profile = IndependenceProfile("strict-independent-review", 1)
    review_profile_ref = object_ref_for(
        "independence-profile",
        review_profile.profile_id,
        review_profile.revision,
        review_profile,
    )

    charter = ResearchCharter(
        charter_id="charter-integration",
        revision=1,
        subject="A deterministic historical causal question",
        lane="HISTORIOGRAPHY",
        temporal_scope="1889/1892",
        spatial_scope="Europe with explicit global boundary inputs",
        entity_refs=(external_ref("entity", "france"),),
        canonical_anchor_ref=None,
        world_cutoff=NOW,
        evidence_cutoff=NOW,
        allowed_evidence_classes=("WORLD_GENERATED_SOURCE", "ARCHIVAL_SOURCE"),
        excluded_source_refs=(),
        privileged_source_refs=(),
        question_types=("CAUSAL",),
        claim_ceiling=ClaimCeiling.EXPLORATORY,
        uncertainty_semantics="qualitative uncertainty with explicit source silence",
        intended_use="internal governed research",
        permitted_language=("is consistent with", "may have contributed"),
        harm_policy_ref=None,
        sensitivity_policy="retain affected populations and contested attribution",
        resource_budget=1000,
        review_profile_ref=review_profile_ref,
        publication_permitted=False,
        authority_ref=author.source_refs[0],
        dependency_refs=(),
        expires_at=NOW + timedelta(days=365),
    )
    charter_ref = append(
        service,
        command_type="charter.create",
        kind="research-charter",
        object_id=charter.charter_id,
        value=charter,
        snapshot=author,
    )
    question = ResearchQuestion(
        question_id="question-integration",
        revision=1,
        charter_ref=charter_ref,
        wording="Which constrained mechanism is supported by the admitted trace-derived record?",
        parent_question_ref=None,
        decomposition_refs=(),
        scope="named actors, institutions, and external causal boundary",
        horizon="1889/1892",
        vocabulary_refs=(external_ref("semantic-vocabulary", "v3"),),
        required_evidence=("admitted content-bound observation",),
        evaluation_criteria=("preserve opposition and source limitations",),
        comparison_requirements=("compare rival mechanism",),
        falsification_conditions=("dated counter-evidence reverses temporal order",),
        claim_language_ceiling="EXPLORATORY",
        status=QuestionStatus.DRAFT,
        dependency_refs=(),
        creator_principal_id=author.principal_id,
        provenance_refs=(),
    )
    question_draft_ref = append(
        service,
        command_type="question.create_draft",
        kind="research-question",
        object_id=question.question_id,
        value=question,
        snapshot=author,
    )
    question = replace(question, revision=2, status=QuestionStatus.ACTIVE)
    question_ref = append(
        service,
        command_type="question.transition_status",
        kind="research-question",
        object_id=question.question_id,
        revision=2,
        predecessor_ref=question_draft_ref,
        value=question,
        snapshot=author,
    )

    trace_typed_ref = runtime_ref("world-trace", "trace-1890-001")
    source_typed_ref = runtime_ref("generated-source", "source-1890-001")
    access_typed_ref = runtime_ref("access-event", "access-001")
    source_ref = ObjectRef("generated-source", "source-1890-001", 1, source_typed_ref.sha256)
    access_ref = ObjectRef("access-event", "access-001", 1, access_typed_ref.sha256)
    trace_ref = ObjectRef("world-trace", "trace-1890-001", 1, trace_typed_ref.sha256)
    observation = Observation(
        observation_id="observation-binding-001",
        observer_ref=runtime_ref("principal", author.principal_id),
        observation_time=HistoricalInstant.parse("1891-01-01T00:00:00"),
        world_valid_time_scope=HistoricalInstant.parse("1890-01-01T00:00:00"),
        information_cutoff=HistoricalInstant.parse("1891-01-01T00:00:00"),
        source_refs=(source_typed_ref,),
        access_event_refs=(access_typed_ref,),
        method_ref=runtime_ref("method", "deterministic-structured-extraction"),
        extraction_output_sha256=sha("exact observed content"),
        uncertainty_refs=(runtime_ref("uncertainty", "source-survival"),),
        provenance_refs=(trace_typed_ref,),
    )
    observation_binding_ref = append(
        service,
        command_type="observation.create",
        kind="observation-binding",
        object_id=observation.observation_id,
        value=observation,
        snapshot=author,
    )
    assert observation.provenance_refs == (trace_typed_ref,)

    admission = EvidenceAdmission(
        admission_id="admission-integration",
        revision=1,
        observation_refs=(observation_binding_ref,),
        source_refs=(source_ref,),
        charter_ref=charter_ref,
        research_scope=question.question_id,
        admissibility_rule_ids=("EVIDENCE-CONTENT-BOUND-001",),
        decision=AdmissionDecision.LIMITED,
        reason_codes=("TRACE_AND_SOURCE_BOUND", "SURVIVAL_LIMIT_RETAINED"),
        evidence_ceiling="EXPLORATORY",
        limitations=("source survival is incomplete",),
        deciding_principal_id=admitter.principal_id,
        authority_ref=admitter.source_refs[0],
        permission_snapshot_ref=object_ref_for(
            "permission-snapshot", admitter.snapshot_id, 1, admitter
        ),
        effective_at=NOW,
        signed_receipt_ref=external_ref("signature", "admission-signature"),
    )
    admission_ref = append(
        service,
        command_type="evidence_admission.commit",
        kind="evidence-admission",
        object_id=admission.admission_id,
        value=admission,
        snapshot=admitter,
    )
    selector = ContentSelector(SelectorKind.TEXT_SPAN, "chars:0-30")
    evidence = EvidenceItem(
        evidence_id="evidence-integration",
        revision=1,
        admission_ref=admission_ref,
        observation_ref=observation_binding_ref,
        source_ref=source_ref,
        source_content_sha256=sha("generated source content"),
        selector=selector,
        transformation_trail=("deterministic extraction",),
        relevance_assertion="directly records the named institutional response",
        reliability_assessment="content bound; perspective and survival limits retained",
        limitations=admission.limitations,
        applicable_time="1890-01",
        applicable_scope="France with external causal boundary",
        uncertainty="source survival and author perspective remain material",
        custody_refs=(access_ref, observation_binding_ref),
    )
    evidence.validate_against(admission, admission_ref)
    evidence_ref = append(
        service,
        command_type="evidence_item.create",
        kind="evidence-item",
        object_id=evidence.evidence_id,
        value=evidence,
        snapshot=author,
    )

    instruction_payload = {
        "rules": ["retain uncertainty", "bind exact evidence", "do not imply publication approval"]
    }
    instruction_ref = object_ref_for(
        "instruction-bundle", "integration-instructions", 1, instruction_payload
    )
    tools = ToolRegistry("integration-tool-registry", 1)
    tool_policy = ToolPolicy("integration-tool-policy", 1, ())
    provider_model_registry = {
        "provider_id": "deterministic-test",
        "models": (("deterministic-model", "deterministic-model-v1"),),
    }
    provider_model_registry_ref = object_ref_for(
        "provider-model-registry",
        "deterministic-test",
        1,
        provider_model_registry,
    )
    provider_data_policy = {
        "provider_id": "deterministic-test",
        "retention": "none",
        "training_use": False,
    }
    provider_data_policy_ref = object_ref_for(
        "provider-data-policy",
        "deterministic-test",
        1,
        provider_data_policy,
    )
    provider_adapter = DeterministicTestProvider(
        transform=lambda request: {
            "paragraph": "The admitted record is consistent with a constrained institutional mechanism.",
            "system_prompt": request.system_prompt,
            "instruction_bundle": request.instruction_bundle_payloads[0],
        }
    )
    provider_adapter_identity = {
        "provider_id": provider_adapter.provider_id,
        "adapter_type": type(provider_adapter).__qualname__,
        "implementation": "deterministic-test-v1",
    }
    adapter_ref = object_ref_for(
        "provider-adapter",
        "deterministic-test",
        1,
        provider_adapter_identity,
    )
    provider_identity = ProviderIdentity(
        provider_id=provider_adapter.provider_id,
        revision=1,
        provider_name="Deterministic integration provider",
        service_class="LOCAL_TEST",
        model_registry_ref=provider_model_registry_ref,
        data_policy_ref=provider_data_policy_ref,
        status=ProviderStatus.ACTIVE,
        adapter_ref=adapter_ref,
        provenance_refs=(adapter_ref,),
    )
    provider_ref = store.append(
        kind="ai-provider-identity",
        object_id=provider_identity.provider_id,
        revision=provider_identity.revision,
        value=provider_identity,
    ).ref
    agent_identity = AgentIdentity(
        agent_id="writer-agent-integration",
        revision=1,
        owner_principal_id=author.principal_id,
        role="WRITER",
        provider_ref=provider_ref,
        model_id="deterministic-model",
        model_revision_or_digest="deterministic-model-v1",
        system_configuration_sha256=sha("integration-agent-configuration"),
        tool_registry_ref=tools.ref,
        tool_policy_ref=tool_policy.ref,
        retrieval_index_refs=(),
        allowed_capabilities=(Capability.AGENT_ACTIVITY_SUBMIT.value,),
        valid_from=NOW - timedelta(days=1),
        valid_until=NOW + timedelta(days=1),
    )
    agent_ref = store.append(
        kind="agent-identity",
        object_id=agent_identity.agent_id,
        revision=agent_identity.revision,
        value=agent_identity,
    ).ref
    activity_node = ActivityNode(
        node_id="write-content",
        activity_type=ActivityType.WRITE,
        input_refs=(evidence_ref,),
        output_kinds=("historiographical-rendering",),
        tool_refs=(),
        required_capabilities=(Capability.AGENT_ACTIVITY_SUBMIT.value,),
        budget=ResourceBudget(10, 10, 0, 60),
        retry_policy=RetryPolicy(2, ("PROVIDER_FAILURE",)),
        review_required=True,
    )
    activity_plan = ActivityPlan(
        plan_id="activity-plan-integration",
        revision=1,
        charter_ref=charter_ref,
        question_refs=(question_ref,),
        nodes=(activity_node,),
        edges=(),
        responsible_principal_id=author.principal_id,
        permission_snapshot_ref=object_ref_for(
            "permission-snapshot", author.snapshot_id, 1, author
        ),
        review_profile_ref=review_profile_ref,
        instruction_bundle_refs=(instruction_ref,),
    )
    activity_plan_ref = append(
        service,
        command_type="activity_plan.create",
        kind="activity-plan",
        object_id=activity_plan.plan_id,
        value=activity_plan,
        snapshot=author,
    )
    providers = ProviderRegistry()
    providers.register(provider_adapter, identity=provider_identity, identity_ref=provider_ref)
    executor = AgentExecutor(
        providers,
        tools,
        tool_policy,
        tools.ref,
        tool_policy_ref=tool_policy.ref,
        persistence=AppendOnlyAgentRunPersistence(store),
        clock=lambda: NOW + timedelta(minutes=5),
        monotonic_clock=lambda: 1.0,
    )
    execution_environment = {
        "runtime": "elba-ehs-v3",
        "provider": "deterministic-test",
        "isolation": "integration-test",
    }
    execution_environment_ref = object_ref_for(
        "execution-environment", "integration", 1, execution_environment
    )
    agent_result = executor.execute(
        run_id="agent-run-integration",
        attempt_id="agent-attempt-integration",
        previous_run_ref=None,
        plan=activity_plan,
        plan_ref=activity_plan_ref,
        node_id=activity_node.node_id,
        principal_id=author.principal_id,
        agent=agent_identity,
        agent_ref=agent_ref,
        agent_instance_id="writer-agent-instance-integration",
        agent_role="WRITER",
        provider_id=provider_adapter.provider_id,
        permission_snapshot=author,
        permission_snapshot_ref=activity_plan.permission_snapshot_ref,
        input_payloads=(evidence,),
        system_prompt="Write a scoped, source-critical paragraph.",
        system_prompt_sha256=sha("Write a scoped, source-critical paragraph."),
        instruction_bundle_payloads=(instruction_payload,),
        environment_ref=execution_environment_ref,
    )
    assert agent_result.authoritative
    agent_run_ref = append(
        service,
        command_type="agent_activity.submit",
        kind="agent-run",
        object_id=agent_result.run.run_id,
        value=agent_result.run,
        snapshot=author,
    )
    assert agent_run_ref == agent_result.persisted.run_ref

    claim_v1 = Claim(
        claim_id="claim-integration",
        revision=1,
        question_ref=question_ref,
        claim_text="The admitted record is consistent with an institutional constraint mechanism.",
        claim_type=ClaimType.CAUSAL,
        claim_level=ClaimLevel.EXPLORATORY,
        lane="HISTORIOGRAPHY",
        scope="France and connected external conditions",
        historical_horizon="1890",
        knowledge_cutoff="1891-01",
        asserted_by=author.principal_id,
        support_link_refs=(),
        opposition_link_refs=(),
        rival_claim_refs=(),
        uncertainty_statement="The record is limited and does not establish exclusivity.",
        uncertainty_kind="QUALITATIVE",
        confidence_basis="one admitted trace-derived record",
        language_ceiling="is consistent with",
        intended_use="internal research",
        qualification_refs=(),
        dependency_refs=(evidence_ref,),
        limitations=admission.limitations,
        status=ClaimStatus.READY_FOR_REVIEW,
    )
    claim_v1_ref = append(
        service,
        command_type="claim.create_draft",
        kind="claim",
        object_id=claim_v1.claim_id,
        value=claim_v1,
        snapshot=author,
    )
    link = ClaimEvidenceLink(
        link_id="claim-evidence-link-integration",
        revision=1,
        claim_ref=claim_v1_ref,
        evidence_ref=evidence_ref,
        evidence_span=selector,
        relation=EvidenceRelation.SUPPORTS,
        inference_method="source-critical causal inference",
        strength_basis="direct dated record with retained limitations",
        scope=claim_v1.scope,
        author_principal_id=author.principal_id,
        uncertainty=claim_v1.uncertainty_statement,
    )
    link_ref = append(
        service,
        command_type="claim_evidence_link.create",
        kind="claim-evidence-link",
        object_id=link.link_id,
        value=link,
        snapshot=author,
    )
    explanation_v1 = CausalExplanation(
        explanation_id="explanation-integration",
        revision=1,
        claim_refs=(claim_v1_ref,),
        cause_refs=(external_ref("causal-event", "constraint-event"),),
        mechanism="institutional constraint shaped the available response",
        context="domestic institutions interacted with external flows",
        mediator_refs=(external_ref("institution", "cabinet"),),
        temporal_ordering=(
            external_ref("causal-event", "constraint-event"),
            external_ref("causal-event", "response-event"),
        ),
        counter_evidence_refs=(),
        rival_explanation_refs=(external_ref("causal-explanation", "rival-explanation"),),
        causal_model_refs=(external_ref("causal-model", "v3-model"),),
        trace_refs=(trace_ref,),
        sensitivity="mechanism remains exploratory under the named evidence ceiling",
        limitations=admission.limitations,
        claim_ceiling="EXPLORATORY",
    )
    explanation_v1_ref = append(
        service,
        command_type="causal_explanation.create_draft",
        kind="causal-explanation",
        object_id=explanation_v1.explanation_id,
        value=explanation_v1,
        snapshot=author,
    )
    product_content = agent_result.outputs[0]
    product_content_ref = agent_result.persisted.output_refs[0]
    assert store.resolve_activity_output(product_content_ref) == product_content
    citation = Citation(
        citation_id="citation-integration",
        revision=1,
        product_ref=product_content_ref,
        product_span=ContentSelector(SelectorKind.TEXT_SPAN, "paragraph:1"),
        evidence_ref=evidence_ref,
        source_ref=source_ref,
        source_content_sha256=evidence.source_content_sha256,
        source_locator="generated source 1890-001, chars 0-30",
        evidence_selector=selector,
        mode=CitationMode.PARAPHRASED,
        transformation_trail=evidence.transformation_trail,
        rendering_style="machine-bound-note",
    )
    citation_ref = append(
        service,
        command_type="citation.create_draft",
        kind="citation",
        object_id=citation.citation_id,
        value=citation,
        snapshot=author,
    )

    submission_v1 = seal_submission(
        submission_id="submission-integration-v1",
        revision=1,
        charter_ref=charter_ref,
        claim_refs=(claim_v1_ref,),
        explanation_refs=(explanation_v1_ref,),
        citation_refs=(citation_ref,),
        agent_run_refs=(agent_run_ref,),
        dependency_refs=(evidence_ref, link_ref),
        author_principal_id=author.principal_id,
        author_agent_ref=None,
        author_session_id=author.session_id,
        disclosure=("deterministic human-authored integration fixture",),
        requested_profile_ref=charter.review_profile_ref,
        sealed_at=NOW,
    )
    submission_v1_ref = append(
        service,
        command_type="submission.seal",
        kind="review-submission",
        object_id=submission_v1.submission_id,
        value=submission_v1,
        snapshot=author,
    )
    _, adjudication_v1_ref, review_record_v1_ref = independently_review(
        service,
        label="v1",
        submission=submission_v1,
        submission_ref=submission_v1_ref,
        coordinator_snapshot=coordinator,
        reviewer_snapshot=reviewer,
        adjudicator_snapshot=adjudicator,
    )

    dependencies = DependencyGraph()
    dependencies.register(claim_v1_ref, classification="EXPLORATORY_CLAIM", status="CURRENT")
    dependencies.add_edge(
        DependencyEdge(
            dependency_ref=evidence_ref,
            dependent_ref=claim_v1_ref,
            relation=DependencyRelation.EVIDENCE,
            materiality=Materiality.MATERIAL,
            stale_policy=StalePolicy.MARK_STALE,
            rationale="adjudication requires explicit survival limitation",
        )
    )
    impact = dependencies.propagate_change(
        evidence_ref, reason_code="DEPENDENCY_REASSESSMENT_REQUIRED"
    )[0]
    impact_ref = append(
        service,
        command_type="dependency_impact.record",
        kind="revision-impact",
        object_id=impact.impact_id,
        value=impact,
        snapshot=author,
    )
    claim_v2 = Claim(
        claim_id=claim_v1.claim_id,
        revision=2,
        question_ref=question_ref,
        claim_text=(
            "Within the surviving admitted record, the evidence is consistent with an institutional "
            "constraint mechanism; source survival prevents an exclusive conclusion."
        ),
        claim_type=claim_v1.claim_type,
        claim_level=claim_v1.claim_level,
        lane=claim_v1.lane,
        scope=claim_v1.scope,
        historical_horizon=claim_v1.historical_horizon,
        knowledge_cutoff=claim_v1.knowledge_cutoff,
        asserted_by=author.principal_id,
        support_link_refs=(link_ref,),
        opposition_link_refs=(),
        rival_claim_refs=claim_v1.rival_claim_refs,
        uncertainty_statement=claim_v1.uncertainty_statement,
        uncertainty_kind=claim_v1.uncertainty_kind,
        confidence_basis=claim_v1.confidence_basis,
        language_ceiling=claim_v1.language_ceiling,
        intended_use=claim_v1.intended_use,
        qualification_refs=(),
        dependency_refs=(evidence_ref, impact_ref, adjudication_v1_ref),
        limitations=("source survival is incomplete and unequally distributed",),
        status=ClaimStatus.READY_FOR_REVIEW,
    )
    claim_v2_ref = append(
        service,
        command_type="claim.revise",
        kind="claim",
        object_id=claim_v2.claim_id,
        revision=2,
        value=claim_v2,
        snapshot=author,
        predecessor_ref=claim_v1_ref,
    )
    revision = create_revision(
        revision_id="revision-integration-v2",
        predecessor_ref=claim_v1_ref,
        changed_fields=("claim_text", "support_link_refs", "limitations", "dependency_refs"),
        change_reason="adjudicated dependency impact requires explicit source-survival language",
        author_principal_id=author.principal_id,
        agent_run_ref=None,
        dependency_refs=(evidence_ref, impact_ref, adjudication_v1_ref),
        impact_preview_ref=impact_ref,
        supersedes_refs=(claim_v1_ref,),
        created_at=NOW + timedelta(hours=3),
        successor_ref=claim_v2_ref,
        successor_value=claim_v2,
    )
    assert revision.successor_content_sha256 == claim_v2_ref.sha256
    revision_ref = append(
        service,
        command_type="revision.create",
        kind="revision",
        object_id=revision.revision_id,
        value=revision,
        snapshot=author,
    )
    explanation_v2 = CausalExplanation(
        explanation_id=explanation_v1.explanation_id,
        revision=2,
        claim_refs=(claim_v2_ref,),
        cause_refs=explanation_v1.cause_refs,
        mechanism=explanation_v1.mechanism,
        context=explanation_v1.context,
        mediator_refs=explanation_v1.mediator_refs,
        temporal_ordering=explanation_v1.temporal_ordering,
        counter_evidence_refs=explanation_v1.counter_evidence_refs,
        rival_explanation_refs=explanation_v1.rival_explanation_refs,
        causal_model_refs=explanation_v1.causal_model_refs,
        trace_refs=explanation_v1.trace_refs,
        sensitivity="source-survival limitation is now an explicit scope condition",
        limitations=claim_v2.limitations,
        claim_ceiling="EXPLORATORY",
    )
    explanation_v2_ref = append(
        service,
        command_type="causal_explanation.revise",
        kind="causal-explanation",
        object_id=explanation_v2.explanation_id,
        revision=2,
        value=explanation_v2,
        snapshot=author,
        predecessor_ref=explanation_v1_ref,
    )
    alternative_hypothesis = {
        "proposition": "A rival mechanism explains the same observed response.",
        "status": "EXTERNAL_COMPARISON_INPUT",
    }
    alternative_hypothesis_ref = object_ref_for(
        "external-hypothesis", "alternative-mechanism", 1, alternative_hypothesis
    )
    hypothesis = Hypothesis(
        hypothesis_id="hypothesis-integration",
        revision=1,
        charter_ref=charter_ref,
        question_ref=question_ref,
        proposition="Institutional constraint contributed to the observed response.",
        alternative_refs=(alternative_hypothesis_ref,),
        discriminating_observations=("dated evidence of available unconstrained alternatives",),
        falsifiers=("a prior unconstrained decision with the same institutional configuration",),
        justified_prior=None,
        update_refs=(review_record_v1_ref, impact_ref),
        unresolved_evidence_refs=(),
        supporting_refs=(evidence_ref, link_ref, claim_v2_ref),
        opposing_refs=(),
        uncertainty="one admitted source cannot establish exclusivity",
        status=HypothesisStatus.DRAFT,
    )
    hypothesis_ref = append(
        service,
        command_type="hypothesis.create_draft",
        kind="hypothesis",
        object_id=hypothesis.hypothesis_id,
        value=hypothesis,
        snapshot=author,
    )
    factual_branch = {"branch_id": "factual-1890", "kind": "FACTUAL"}
    factual_branch_ref = object_ref_for("branch", "factual-1890", 1, factual_branch)
    factual_anchor = {"checkpoint_id": "factual-anchor-1890", "month": "1890-01"}
    factual_anchor_ref = object_ref_for(
        "checkpoint", "factual-anchor-1890", 1, factual_anchor
    )
    intervention_branch = {"branch_id": "counterfactual-1890", "kind": "COUNTERFACTUAL"}
    intervention_branch_ref = object_ref_for(
        "branch", "counterfactual-1890", 1, intervention_branch
    )
    intervention = {
        "intervention_id": "minimal-institutional-change",
        "changed_factors": ("institutional-constraint",),
    }
    intervention_ref = object_ref_for(
        "branch-intervention", "minimal-institutional-change", 1, intervention
    )
    counterfactual_model = {
        "model_id": "v3-counterfactual-model",
        "revision": "v1",
    }
    counterfactual_model_ref = object_ref_for(
        "causal-model", "v3-counterfactual-model", 1, counterfactual_model
    )
    sensitivity = {
        "ensemble_id": "counterfactual-sensitivity",
        "variants": ("baseline", "weak-effect", "strong-effect"),
    }
    sensitivity_ref = object_ref_for(
        "sensitivity-ensemble", "counterfactual-sensitivity", 1, sensitivity
    )
    comparison = CounterfactualComparison(
        comparison_id="counterfactual-comparison-integration",
        revision=1,
        factual_branch_ref=factual_branch_ref,
        factual_anchor_ref=factual_anchor_ref,
        intervention_branch_ref=intervention_branch_ref,
        minimal_intervention_ref=intervention_ref,
        comparability_checks=("same starting checkpoint", "one named intervention"),
        model_refs=(counterfactual_model_ref,),
        outcome_contrast="The constrained and intervention branches diverge only within the named scope.",
        sensitivity_ensemble_refs=(sensitivity_ref,),
        scope="exploratory mechanism comparison",
        claim_restrictions=("not a real-world probability", "not Canon or Actual"),
        limitations=("model-bound comparison", "single minimal intervention"),
    )
    comparison_ref = append(
        service,
        command_type="counterfactual_comparison.create_draft",
        kind="counterfactual-comparison",
        object_id=comparison.comparison_id,
        value=comparison,
        snapshot=author,
    )
    synthesis = Synthesis(
        synthesis_id="synthesis-integration",
        revision=1,
        charter_ref=charter_ref,
        question_refs=(question_ref,),
        accepted_claim_refs=(claim_v2_ref,),
        contested_claim_refs=(),
        evidence_refs=(evidence_ref,),
        method="adjudicated source-critical synthesis",
        unresolved_disagreements=("rival mechanism remains possible",),
        limitations=claim_v2.limitations,
        producing_principal_id=author.principal_id,
        producing_agent_run_ref=None,
        dependency_refs=(
            revision_ref,
            impact_ref,
            evidence_ref,
            hypothesis_ref,
            comparison_ref,
            agent_run_ref,
        ),
        review_disposition_refs=(adjudication_v1_ref,),
        status=SynthesisStatus.READY_FOR_REVIEW,
    )
    synthesis_ref = append(
        service,
        command_type="synthesis.create",
        kind="synthesis",
        object_id=synthesis.synthesis_id,
        value=synthesis,
        snapshot=author,
    )
    submission_v2 = seal_submission(
        submission_id="submission-integration-v2",
        revision=1,
        charter_ref=charter_ref,
        claim_refs=(claim_v2_ref,),
        explanation_refs=(explanation_v2_ref,),
        comparison_refs=(comparison_ref,),
        synthesis_candidate_ref=synthesis_ref,
        citation_refs=(citation_ref,),
        agent_run_refs=(agent_run_ref,),
        dependency_refs=(
            evidence_ref,
            link_ref,
            impact_ref,
            revision_ref,
            adjudication_v1_ref,
            hypothesis_ref,
            comparison_ref,
            agent_run_ref,
        ),
        author_principal_id=author.principal_id,
        author_agent_ref=None,
        author_session_id=author.session_id,
        disclosure=("revision follows immutable adjudication v1",),
        requested_profile_ref=charter.review_profile_ref,
        sealed_at=NOW + timedelta(hours=4),
    )
    submission_v2_ref = append(
        service,
        command_type="submission.reseal_after_revision",
        kind="review-submission",
        object_id=submission_v2.submission_id,
        value=submission_v2,
        snapshot=author,
    )
    report_v2_ref, adjudication_v2_ref, review_record_v2_ref = independently_review(
        service,
        label="v2",
        submission=submission_v2,
        submission_ref=submission_v2_ref,
        coordinator_snapshot=coordinator,
        reviewer_snapshot=reviewer,
        adjudicator_snapshot=adjudicator,
    )
    claim_policy = ClaimPolicy(
        claim_policy_id="claim-policy-exploratory-integration",
        revision=1,
        target_level=ClaimLevel.EXPLORATORY,
        rules=(
            ClaimPolicyRule(
                "EHS-CLAIM-010-EXPLORATORY",
                "admitted support and explicit uncertainty",
                PolicyOutcome.ALLOW,
                "EXPLORATORY_CONTROLS_SATISFIED",
            ),
        ),
        evidence_ceiling_rules=(("NONE", "ABSTAIN"), ("LIMITED", "EXPLORATORY")),
        uncertainty_language_rules=(("EXPLORATORY", "tentative"),),
        downgrade_rules=(("OFFICIAL_INCOMPLETE", "EXPLORATORY"),),
        abstention_rules=(("NO_ADMITTED_SUPPORT", "ABSTAIN"),),
        override_policy_ref=external_ref("claim-policy-override", "no-override"),
        status=ClaimPolicyStatus.ACTIVE,
        authority_ref=author.source_refs[0],
    )
    claim_policy_ref = append(
        service,
        command_type="claim_policy.activate",
        kind="claim-policy",
        object_id=claim_policy.claim_policy_id,
        value=claim_policy,
        snapshot=author,
    )
    claim_decision = ClaimPolicyEngine(
        claim_policy,
        claim_policy_ref,
        resolver=store.resolve,
    ).evaluate_persisted(
        ClaimPolicyEvaluationInputs(
            claim_ref=claim_v2_ref,
            review_record_refs=(review_record_v2_ref,),
            citation_refs=(citation_ref,),
        )
    )
    assert claim_decision.outcome in {PolicyOutcome.ALLOW, PolicyOutcome.NARROW}
    product = HistoriographicalProduct(
        product_id="product-integration",
        revision=1,
        charter_ref=charter_ref,
        question_refs=(question_ref,),
        claim_refs=(claim_v2_ref,),
        synthesis_ref=synthesis_ref,
        citation_refs=(citation_ref,),
        author_refs=(external_ref("principal", author.principal_id),),
        editor_refs=(external_ref("principal", "editor"),),
        agent_run_refs=(agent_run_ref,),
        historiographical_approach="source-critical causal analysis",
        intended_audience="internal governed researchers",
        intended_use="exploratory research",
        language_tier="EXPLORATORY",
        uncertainty=claim_v2.uncertainty_statement,
        limitations=claim_v2.limitations,
        review_submission_ref=submission_v2_ref,
        review_report_refs=(report_v2_ref,),
        adjudication_ref=adjudication_v2_ref,
        harm_representation_refs=(),
        harm_review_refs=(),
        dependency_refs=(
            evidence_ref,
            impact_ref,
            revision_ref,
            claim_policy_ref,
            review_record_v2_ref,
            hypothesis_ref,
            comparison_ref,
            agent_run_ref,
        ),
        rendering_artifact_refs=(product_content_ref,),
        status=ProductStatus.COMPLETED,
        publication_decision_ref=None,
        canon_relation_ref=None,
    )
    product_ref = append(
        service,
        command_type="product.create_revision",
        kind="historiographical-product",
        object_id=product.product_id,
        value=product,
        snapshot=author,
    )
    external_objects = {
        review_profile_ref: review_profile,
        object_ref_for(
            "permission-snapshot", adjudicator.snapshot_id, 1, adjudicator
        ): adjudicator,
        product.author_refs[0]: {"principal_id": author.principal_id},
        product.editor_refs[0]: {"principal_id": "editor"},
        activity_plan.permission_snapshot_ref: author,
        instruction_ref: instruction_payload,
        tools.ref: tools,
        tool_policy.ref: tool_policy,
        provider_model_registry_ref: provider_model_registry,
        provider_data_policy_ref: provider_data_policy,
        adapter_ref: provider_adapter_identity,
        execution_environment_ref: execution_environment,
        alternative_hypothesis_ref: alternative_hypothesis,
        factual_branch_ref: factual_branch,
        factual_anchor_ref: factual_anchor,
        intervention_branch_ref: intervention_branch,
        intervention_ref: intervention,
        counterfactual_model_ref: counterfactual_model,
        sensitivity_ref: sensitivity,
    }

    def resolve(value_ref: ObjectRef):
        if value_ref in external_objects:
            return external_objects[value_ref]
        return store.resolve(value_ref)

    verification = EHSWorkflow(store, resolver=resolve).verify_product_candidate(product_ref)
    assert verification.complete, verification.reason_codes
    assert verification.reason_codes == ("COMPLETE_CONTENT_BOUND_CHAIN",)
    assert impact.path == (evidence_ref, claim_v1_ref)
    assert store.resolve(claim_v1_ref) == claim_v1
    assert store.resolve(claim_v2_ref) == claim_v2

    no_publication_authority = permission_snapshot("author", "session-author")
    count_before_denied_request = len(store.records())
    with pytest.raises(EHSValidationError, match="EHS_PERMISSION_DENIED"):
        service.append(
            command_type="product.request_publication",
            kind="publication-request",
            object_id="publication-request-denied",
            revision=1,
            value={"product_ref": product_ref},
            context=command_context(no_publication_authority, "publication-request-denied"),
        )
    assert len(store.records()) == count_before_denied_request
    assert "product.publish" not in COMMAND_CAPABILITIES
    publication_authority_ref = external_ref("authority", "publication-authority")
    publication_sign = PermissionSnapshot(
        snapshot_id="snapshot-publisher",
        principal_id="publisher",
        session_id="session-publisher",
        captured_at=NOW,
        grants=(
            CapabilityGrant(
                grant_id="external-publication-sign-grant",
                principal_id="publisher",
                capability="PUBLICATION_SIGN",
                scope=("*",),
                valid_from=NOW - timedelta(days=1),
                valid_until=NOW + timedelta(days=1),
                authority_ref=publication_authority_ref,
            ),
        ),
        source_refs=(publication_authority_ref,),
    )
    publication_sign_decision = Authorizer().evaluate(
        publication_sign, "PUBLICATION_SIGN", product.product_id, at=NOW
    )
    assert not publication_sign_decision.allowed
    assert publication_sign_decision.reason_code == "EHS_BOUNDARY_FORBIDS_CAPABILITY"

    assert trace_typed_ref in observation.provenance_refs
    assert all(record.ref.kind != "world-trace" for record in store.records())
    assert_no_controller_dependencies(Path(elba_ehs.__file__).resolve().parent)
