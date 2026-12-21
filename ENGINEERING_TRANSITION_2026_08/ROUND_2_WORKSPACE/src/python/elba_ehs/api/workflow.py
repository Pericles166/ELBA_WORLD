from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Protocol

from ..catalog.citations import Citation, validate_citation_binding
from ..catalog.evidence import EvidenceItem
from ..catalog.observations import AdmissionDecision, EvidenceAdmission
from ..catalog.store import EHSObjectStore
from ..claims.claims import Claim, ClaimLevel, ClaimStatus
from ..claims.counterfactuals import CounterfactualComparison
from ..claims.explanations import CausalExplanation
from ..core import ObjectRef, ToolInvocationRecord, bundle_sha256, content_sha256, object_ref_for
from ..identity.agents import AgentIdentity
from ..identity.providers import ProviderIdentity
from ..identity.tools import ToolReceipt
from ..orchestration.activity_plan import ActivityPlan
from ..orchestration.agent_executor import AgentRun
from ..orchestration.provider_registry import payload_matches_ref
from ..orchestration.tool_policy import ToolPolicy, ToolRegistry
from ..permissions.policy import PermissionSnapshot
from ..policy.claim_policy import (
    ClaimPolicy,
    ClaimPolicyEngine,
    ClaimPolicyEvaluationInputs,
    ClaimPolicyStatus,
    PolicyOutcome,
)
from ..policy.harm import HarmRepresentation, HarmReview, enforce_harm_gate
from ..products.product import HistoriographicalProduct, ProductStatus
from ..products.publication import PublicationDecision
from ..research.charters import ResearchCharter
from ..research.hypotheses import Hypothesis
from ..research.questions import QuestionStatus, ResearchQuestion
from ..review.assignment import ReviewAssignment, ReviewSubmission
from ..review.disposition import Adjudication, ReviewRecord, ReviewRecordStatus, ReviewReport
from ..review.independence import IndependenceAssessment, IndependenceResult
from ..synthesis.dependency_invalidation import DependencyGraph
from ..synthesis.synthesis import Synthesis, SynthesisStatus


@dataclass(frozen=True, slots=True)
class ChainVerification:
    complete: bool
    checked_refs: tuple[ObjectRef, ...]
    missing_refs: tuple[ObjectRef, ...]
    reason_codes: tuple[str, ...]


class PublicationAuthorityVerifier(Protocol):
    """External verifier: EHS can validate a decision but can never issue it."""

    def verify(self, decision: PublicationDecision, decision_ref: ObjectRef) -> bool: ...


class EHSWorkflow:
    """Verify exact research, review, adjudication and publication boundaries."""

    def __init__(
        self,
        store: EHSObjectStore,
        *,
        dependency_graph: DependencyGraph | None = None,
        resolver: Callable[[ObjectRef], Any] | None = None,
    ) -> None:
        self.store = store
        self.dependency_graph = dependency_graph
        self._resolver = resolver or store.resolve

    def verify_product_candidate(self, product_ref: ObjectRef) -> ChainVerification:
        checked: list[ObjectRef] = []
        missing: list[ObjectRef] = []
        reasons: list[str] = []

        def resolve(ref: ObjectRef):
            try:
                value = self._resolver(ref)
                checked.append(ref)
                return value
            except KeyError:
                missing.append(ref)
                return None

        product = resolve(product_ref)
        if not isinstance(product, HistoriographicalProduct):
            return ChainVerification(False, tuple(checked), tuple(missing), ("PRODUCT_NOT_FOUND_OR_WRONG_KIND",))
        from ..validation.schemas import canonical_object_ref_for

        if product_ref != canonical_object_ref_for(
            "historiographical-product", product.product_id, product.revision, product
        ):
            reasons.append("PRODUCT_REF_NOT_EXACT")
        if product.status not in {ProductStatus.COMPLETED, ProductStatus.PUBLICATION_CANDIDATE}:
            reasons.append("PRODUCT_NOT_CANDIDATE_COMPLETE")
        if product.status is ProductStatus.COMPLETED and product.publication_decision_ref is not None:
            reasons.append("PRODUCT_COMPLETION_PUBLICATION_COLLAPSED")

        verified_agent_runs: dict[ObjectRef, AgentRun | None] = {}

        def resolve_content_bound(ref: ObjectRef, reason_code: str) -> Any:
            value = resolve(ref)
            if value is not None and not payload_matches_ref(ref, value):
                reasons.append(reason_code)
            return value

        def verify_agent_run(run_ref: ObjectRef) -> AgentRun | None:
            if run_ref in verified_agent_runs:
                return verified_agent_runs[run_ref]
            run = resolve(run_ref)
            if not isinstance(run, AgentRun):
                reasons.append("AGENT_RUN_MISSING_OR_WRONG_KIND")
                verified_agent_runs[run_ref] = None
                return None
            verified_agent_runs[run_ref] = run
            if run_ref != canonical_object_ref_for("agent-run", run.run_id, 1, run, at=run.ended_at):
                reasons.append("AGENT_RUN_REF_NOT_EXACT")

            plan = resolve(run.plan_ref)
            if not isinstance(plan, ActivityPlan):
                reasons.append("AGENT_PLAN_MISSING_OR_WRONG_KIND")
            else:
                if run.plan_ref != canonical_object_ref_for(
                    "activity-plan", plan.plan_id, plan.revision, plan
                ):
                    reasons.append("AGENT_PLAN_REF_NOT_EXACT")
                if run.permission_snapshot_ref != plan.permission_snapshot_ref:
                    reasons.append("AGENT_PLAN_PERMISSION_MISMATCH")
                if run.instruction_bundle_refs != plan.instruction_bundle_refs:
                    reasons.append("AGENT_PLAN_INSTRUCTION_MISMATCH")
                node = next((item for item in plan.nodes if item.node_id == run.node_id), None)
                if node is None:
                    reasons.append("AGENT_PLAN_NODE_MISSING")
                else:
                    if run.input_refs != node.input_refs:
                        reasons.append("AGENT_PLAN_INPUT_MISMATCH")
                    if set(receipt.tool_ref for receipt in (
                        value
                        for value in (resolve(ref) for ref in run.tool_call_refs)
                        if isinstance(value, ToolReceipt)
                    )) - set(node.tool_refs):
                        reasons.append("AGENT_PLAN_TOOL_MISMATCH")

            agent = resolve(run.agent_ref)
            if not isinstance(agent, AgentIdentity):
                reasons.append("AGENT_IDENTITY_MISSING_OR_WRONG_KIND")
            else:
                if run.agent_ref != agent.ref:
                    reasons.append("AGENT_IDENTITY_REF_NOT_EXACT")
                if (
                    run.principal_id != agent.owner_principal_id
                    or run.agent_role != agent.role
                    or run.provider_ref != agent.provider_ref
                    or run.model_id != agent.model_id
                    or run.model_revision_or_digest != agent.model_revision_or_digest
                    or run.tool_registry_ref != agent.tool_registry_ref
                    or run.tool_policy_ref != agent.tool_policy_ref
                ):
                    reasons.append("AGENT_RUN_IDENTITY_BINDING_MISMATCH")

            provider = resolve(run.provider_ref)
            if not isinstance(provider, ProviderIdentity):
                reasons.append("AGENT_PROVIDER_MISSING_OR_WRONG_KIND")
            else:
                if run.provider_ref != provider.ref():
                    reasons.append("AGENT_PROVIDER_REF_NOT_EXACT")
                if run.provider_id != provider.provider_id:
                    reasons.append("AGENT_PROVIDER_BINDING_MISMATCH")
                for provider_dependency in (
                    provider.model_registry_ref,
                    provider.data_policy_ref,
                    provider.adapter_ref,
                    *provider.provenance_refs,
                ):
                    resolve_content_bound(
                        provider_dependency,
                        "AGENT_PROVIDER_DEPENDENCY_NOT_CONTENT_BOUND",
                    )

            permission = resolve(run.permission_snapshot_ref)
            if not isinstance(permission, PermissionSnapshot):
                reasons.append("AGENT_PERMISSION_SNAPSHOT_MISSING_OR_WRONG_KIND")
            elif run.permission_snapshot_ref != permission.ref(revision=run.permission_snapshot_ref.revision):
                reasons.append("AGENT_PERMISSION_SNAPSHOT_REF_NOT_EXACT")

            registry = resolve(run.tool_registry_ref)
            if not isinstance(registry, ToolRegistry) or registry.ref != run.tool_registry_ref:
                reasons.append("AGENT_TOOL_REGISTRY_MISSING_OR_UNBOUND")
            policy = resolve(run.tool_policy_ref)
            if not isinstance(policy, ToolPolicy) or policy.ref != run.tool_policy_ref:
                reasons.append("AGENT_TOOL_POLICY_MISSING_OR_UNBOUND")
            for instruction_ref in run.instruction_bundle_refs:
                resolve_content_bound(instruction_ref, "AGENT_INSTRUCTION_NOT_CONTENT_BOUND")
            for input_ref in run.input_refs:
                if resolve(input_ref) is None:
                    reasons.append("AGENT_INPUT_MISSING")
            for output_ref in run.output_refs:
                if resolve_content_bound(output_ref, "AGENT_OUTPUT_NOT_CONTENT_BOUND") is None:
                    reasons.append("AGENT_OUTPUT_MISSING")
            if run.input_bundle_sha256 != bundle_sha256(run.input_refs):
                reasons.append("AGENT_INPUT_BUNDLE_HASH_MISMATCH")
            if run.output_bundle_sha256 != bundle_sha256(run.output_refs):
                reasons.append("AGENT_OUTPUT_BUNDLE_HASH_MISMATCH")
            resolve_content_bound(run.environment_ref, "AGENT_ENVIRONMENT_NOT_CONTENT_BOUND")

            for receipt_ref in run.tool_call_refs:
                receipt = resolve(receipt_ref)
                if not isinstance(receipt, ToolReceipt):
                    reasons.append("AGENT_TOOL_RECEIPT_MISSING_OR_WRONG_KIND")
                elif (
                    receipt.ref != receipt_ref
                    or receipt.attempt_id != run.attempt_id
                    or receipt.permission_snapshot_ref != run.permission_snapshot_ref
                ):
                    reasons.append("AGENT_TOOL_RECEIPT_BINDING_MISMATCH")

            invocation_records = tuple(
                record
                for record in self.store.records(kind="tool-invocation")
                if isinstance(record.value, ToolInvocationRecord)
                and record.value.agent_run_ref == run_ref
            )
            if len(invocation_records) != len(run.tool_call_refs):
                reasons.append("AGENT_TOOL_INVOCATION_SET_INCOMPLETE")
            else:
                invocation_receipts = {
                    invocation.value.provenance_refs[0]
                    for invocation in invocation_records
                    if len(invocation.value.provenance_refs) == 1
                }
                if invocation_receipts != set(run.tool_call_refs):
                    reasons.append("AGENT_TOOL_INVOCATION_RECEIPT_SET_MISMATCH")
                for invocation in invocation_records:
                    if invocation.ref != canonical_object_ref_for(
                        "tool-invocation",
                        invocation.value.invocation_id,
                        invocation.value.revision,
                        invocation.value,
                    ):
                        reasons.append("AGENT_TOOL_INVOCATION_REF_NOT_EXACT")
            return run

        charter = resolve(product.charter_ref)
        if not isinstance(charter, ResearchCharter):
            reasons.append("CHARTER_MISSING_OR_WRONG_KIND")
        synthesis = resolve(product.synthesis_ref)
        if not isinstance(synthesis, Synthesis):
            reasons.append("SYNTHESIS_MISSING_OR_WRONG_KIND")
        elif synthesis.status not in {SynthesisStatus.READY_FOR_REVIEW, SynthesisStatus.ACCEPTED}:
            reasons.append("SYNTHESIS_NOT_REVIEWABLE")
        submission = resolve(product.review_submission_ref)
        if not isinstance(submission, ReviewSubmission):
            reasons.append("SUBMISSION_MISSING_OR_WRONG_KIND")
        adjudication = resolve(product.adjudication_ref)
        if not isinstance(adjudication, Adjudication):
            reasons.append("ADJUDICATION_MISSING_OR_WRONG_KIND")

        questions: dict[ObjectRef, ResearchQuestion] = {}
        for question_ref in product.question_refs:
            question = resolve(question_ref)
            if not isinstance(question, ResearchQuestion):
                reasons.append("QUESTION_MISSING_OR_WRONG_KIND")
                continue
            questions[question_ref] = question
            if question.charter_ref != product.charter_ref:
                reasons.append("QUESTION_CHARTER_MISMATCH")
            if question.status not in {
                QuestionStatus.ACTIVE,
                QuestionStatus.ANSWERED,
                QuestionStatus.CLOSED,
            }:
                reasons.append("QUESTION_NOT_ACCEPTED_FOR_WORKFLOW")

        claims: dict[ObjectRef, Claim] = {}
        for claim_ref in product.claim_refs:
            claim = resolve(claim_ref)
            if not isinstance(claim, Claim):
                reasons.append("CLAIM_MISSING_OR_WRONG_KIND")
                continue
            claims[claim_ref] = claim
            if claim.question_ref not in questions:
                reasons.append("CLAIM_QUESTION_NOT_IN_PRODUCT")
            if claim.status in {ClaimStatus.DRAFT, ClaimStatus.REJECTED, ClaimStatus.STALE_PENDING_REVIEW, ClaimStatus.SUPERSEDED}:
                reasons.append("CLAIM_STATUS_NOT_PRODUCT_READY")
            for link_ref in claim.support_link_refs + claim.opposition_link_refs:
                if resolve(link_ref) is None:
                    reasons.append("CLAIM_EVIDENCE_LINK_MISSING")

        active_policies: dict[ClaimLevel, tuple[ObjectRef, ClaimPolicy]] = {}
        review_records: dict[ObjectRef, tuple[ObjectRef, ReviewRecord]] = {}
        hypotheses: dict[ObjectRef, Hypothesis] = {}
        for dependency_ref in product.dependency_refs:
            dependency = resolve(dependency_ref)
            if isinstance(dependency, ClaimPolicy):
                if dependency_ref != dependency.ref:
                    reasons.append("CLAIM_POLICY_REF_NOT_EXACT")
                if dependency.status is not ClaimPolicyStatus.ACTIVE:
                    reasons.append("CLAIM_POLICY_NOT_ACTIVE")
                prior = active_policies.get(dependency.target_level)
                if prior is not None and prior[0] != dependency_ref:
                    reasons.append("CLAIM_POLICY_AMBIGUOUS")
                active_policies[dependency.target_level] = (dependency_ref, dependency)
            elif isinstance(dependency, ReviewRecord):
                if dependency_ref != dependency.ref:
                    reasons.append("REVIEW_RECORD_REF_NOT_EXACT")
                if dependency.status is not ReviewRecordStatus.CLOSED:
                    reasons.append("REVIEW_RECORD_NOT_CLOSED")
                review_records[dependency.report_ref] = (dependency_ref, dependency)
            elif isinstance(dependency, Hypothesis):
                hypotheses[dependency_ref] = dependency
                if dependency_ref != canonical_object_ref_for(
                    "hypothesis", dependency.hypothesis_id, dependency.revision, dependency
                ):
                    reasons.append("HYPOTHESIS_REF_NOT_EXACT")
                if dependency.charter_ref != product.charter_ref:
                    reasons.append("HYPOTHESIS_CHARTER_MISMATCH")
                if dependency.question_ref not in product.question_refs:
                    reasons.append("HYPOTHESIS_QUESTION_NOT_IN_PRODUCT")
                for hypothesis_dependency in (
                    dependency.alternative_refs
                    + dependency.update_refs
                    + dependency.unresolved_evidence_refs
                    + dependency.supporting_refs
                    + dependency.opposing_refs
                ):
                    if resolve(hypothesis_dependency) is None:
                        reasons.append("HYPOTHESIS_DEPENDENCY_MISSING")

        for claim in claims.values():
            if claim.claim_level not in active_policies:
                reasons.append(f"ACTIVE_CLAIM_POLICY_MISSING:{claim.claim_level.value}")

        for citation_ref in product.citation_refs:
            citation = resolve(citation_ref)
            if not isinstance(citation, Citation):
                reasons.append("CITATION_MISSING_OR_WRONG_KIND")
                continue
            if citation.product_ref not in product.rendering_artifact_refs:
                reasons.append("CITATION_PRODUCT_SPAN_UNBOUND")
            evidence = resolve(citation.evidence_ref)
            if not isinstance(evidence, EvidenceItem):
                reasons.append("CITATION_EVIDENCE_MISSING")
            else:
                try:
                    validate_citation_binding(citation, evidence, citation.evidence_ref)
                except Exception:
                    reasons.append("CITATION_BINDING_INVALID")
                admission = resolve(evidence.admission_ref)
                if not isinstance(admission, EvidenceAdmission) or admission.decision is AdmissionDecision.REJECT:
                    reasons.append("EVIDENCE_ADMISSION_MISSING_OR_REJECTED")
                elif admission.charter_ref != product.charter_ref:
                    reasons.append("EVIDENCE_ADMISSION_CHARTER_MISMATCH")

        reports: list[ReviewReport] = []
        report_refs: list[ObjectRef] = []
        if isinstance(submission, ReviewSubmission):
            if submission.charter_ref != product.charter_ref:
                reasons.append("SUBMISSION_CHARTER_MISMATCH")
            if not set(product.claim_refs).issubset(set(submission.claim_refs)):
                reasons.append("PRODUCT_CLAIM_NOT_IN_SEALED_SUBMISSION")
            if not set(product.citation_refs).issubset(set(submission.citation_refs)):
                reasons.append("PRODUCT_CITATION_NOT_IN_SEALED_SUBMISSION")
            if submission.synthesis_candidate_ref != product.synthesis_ref:
                reasons.append("PRODUCT_SYNTHESIS_NOT_IN_SEALED_SUBMISSION")
            for explanation_ref in submission.explanation_refs:
                explanation = resolve(explanation_ref)
                if not isinstance(explanation, CausalExplanation):
                    reasons.append("EXPLANATION_MISSING_OR_WRONG_KIND")
                elif not set(explanation.claim_refs).issubset(set(submission.claim_refs)):
                    reasons.append("EXPLANATION_CLAIM_NOT_IN_SEALED_SUBMISSION")
            comparison_refs: list[ObjectRef] = []
            for comparison_ref in submission.comparison_refs:
                comparison = resolve(comparison_ref)
                if not isinstance(comparison, CounterfactualComparison):
                    reasons.append("COUNTERFACTUAL_COMPARISON_MISSING_OR_WRONG_KIND")
                    continue
                comparison_refs.append(comparison_ref)
                if comparison_ref != canonical_object_ref_for(
                    "counterfactual-comparison",
                    comparison.comparison_id,
                    comparison.revision,
                    comparison,
                ):
                    reasons.append("COUNTERFACTUAL_COMPARISON_REF_NOT_EXACT")
                for comparison_dependency in (
                    comparison.factual_branch_ref,
                    comparison.factual_anchor_ref,
                    comparison.intervention_branch_ref,
                    comparison.minimal_intervention_ref,
                    *comparison.model_refs,
                    *comparison.sensitivity_ensemble_refs,
                ):
                    resolve_content_bound(
                        comparison_dependency,
                        "COUNTERFACTUAL_COMPARISON_DEPENDENCY_NOT_CONTENT_BOUND",
                    )
                if comparison_ref not in product.dependency_refs:
                    reasons.append("COUNTERFACTUAL_COMPARISON_NOT_PRODUCT_DEPENDENCY")
            for ref in submission.dependency_refs:
                if resolve(ref) is None:
                    reasons.append("SEALED_PACKET_REF_MISSING")
            for hypothesis_ref in hypotheses:
                if hypothesis_ref not in submission.dependency_refs:
                    reasons.append("HYPOTHESIS_NOT_IN_SEALED_PACKET")
            for agent_run_ref in submission.agent_run_refs:
                run = verify_agent_run(agent_run_ref)
                if isinstance(run, AgentRun) and not run.official_provenance_complete and any(
                    claim.claim_level is not ClaimLevel.EXPLORATORY for claim in claims.values()
                ):
                    reasons.append("OFFICIAL_AGENT_PROVENANCE_INCOMPLETE")
                if agent_run_ref not in product.agent_run_refs or agent_run_ref not in product.dependency_refs:
                    reasons.append("AGENT_RUN_NOT_PRODUCT_BOUND")

        if isinstance(synthesis, Synthesis):
            if synthesis.charter_ref != product.charter_ref:
                reasons.append("SYNTHESIS_CHARTER_MISMATCH")
            if not set(product.claim_refs).issubset(set(synthesis.accepted_claim_refs + synthesis.contested_claim_refs)):
                reasons.append("PRODUCT_CLAIM_NOT_IN_SYNTHESIS")
            if isinstance(submission, ReviewSubmission):
                required_synthesis_dependencies = (
                    tuple(hypotheses)
                    + submission.comparison_refs
                    + submission.agent_run_refs
                )
                if not set(required_synthesis_dependencies).issubset(set(synthesis.dependency_refs)):
                    reasons.append("SYNTHESIS_RESEARCH_OR_AGENT_DEPENDENCY_MISSING")

        for agent_run_ref in product.agent_run_refs:
            verify_agent_run(agent_run_ref)

        for report_ref in product.review_report_refs:
            report = resolve(report_ref)
            if not isinstance(report, ReviewReport):
                reasons.append("REVIEW_REPORT_MISSING_OR_WRONG_KIND")
                continue
            reports.append(report)
            report_refs.append(report_ref)
            if isinstance(submission, ReviewSubmission):
                try:
                    report.validate_submission_hash(product.review_submission_ref.sha256)
                except Exception:
                    reasons.append("REVIEW_SUBMISSION_CHANGED")
            assignment = resolve(report.assignment_ref)
            if not isinstance(assignment, ReviewAssignment):
                reasons.append("REVIEW_ASSIGNMENT_MISSING")
                continue
            try:
                report.validate_assignment(assignment, report.assignment_ref)
            except Exception:
                reasons.append("REVIEW_ASSIGNMENT_INVALID")
            assessment = resolve(assignment.independence_assessment_ref)
            if not isinstance(assessment, IndependenceAssessment) or assessment.result is not IndependenceResult.PASS:
                reasons.append("STRUCTURAL_INDEPENDENCE_NOT_PASSED")
            else:
                if assessment.submission_ref != product.review_submission_ref:
                    reasons.append("INDEPENDENCE_SUBMISSION_MISMATCH")
                if isinstance(submission, ReviewSubmission):
                    if assessment.inputs.frozen_packet_refs != submission.bundle_refs:
                        reasons.append("INDEPENDENCE_PACKET_MISMATCH")
                    if assessment.inputs.frozen_packet_sha256 != content_sha256(submission.bundle_refs):
                        reasons.append("INDEPENDENCE_PACKET_HASH_MISMATCH")
                if assessment.inputs.reviewer_principal_id != report.reviewer_principal_id:
                    reasons.append("INDEPENDENCE_REVIEWER_MISMATCH")
            record_entry = review_records.get(report_ref)
            if record_entry is None:
                reasons.append("CLOSED_REVIEW_RECORD_MISSING")
            elif isinstance(submission, ReviewSubmission) and isinstance(adjudication, Adjudication):
                _, review_record = record_entry
                try:
                    review_record.validate_exact_chain(
                        submission=submission,
                        assignment=assignment,
                        report=report,
                        adjudication=adjudication,
                    )
                except Exception:
                    reasons.append("REVIEW_RECORD_CHAIN_INVALID")

        if isinstance(adjudication, Adjudication) and isinstance(submission, ReviewSubmission):
            if adjudication.submission_ref != product.review_submission_ref:
                reasons.append("ADJUDICATION_SUBMISSION_MISMATCH")
            if tuple(product.review_report_refs) != adjudication.report_refs:
                reasons.append("PRODUCT_REPORT_NOT_ADJUDICATED")
            permission = resolve(adjudication.permission_snapshot_ref)
            if not isinstance(permission, PermissionSnapshot):
                reasons.append("ADJUDICATION_PERMISSION_SNAPSHOT_MISSING")
            else:
                try:
                    adjudication.validate_closure(
                        submission=submission,
                        report_refs=tuple(report_refs),
                        reports=tuple(reports),
                        permission_snapshot=permission,
                        permission_snapshot_ref=adjudication.permission_snapshot_ref,
                    )
                except Exception:
                    reasons.append("ADJUDICATION_NOT_CLOSED")
            if not adjudication.accepts_submission:
                reasons.append("ADJUDICATION_DOES_NOT_ACCEPT_SUBMISSION")

        closed_review_refs = tuple(item[0] for item in review_records.values())
        for claim_ref, claim in claims.items():
            policy_entry = active_policies.get(claim.claim_level)
            if policy_entry is None:
                continue
            policy_ref, policy = policy_entry
            try:
                decision = ClaimPolicyEngine(
                    policy,
                    policy_ref,
                    resolver=self._resolver,
                ).evaluate_persisted(
                    ClaimPolicyEvaluationInputs(
                        claim_ref=claim_ref,
                        review_record_refs=closed_review_refs,
                        citation_refs=product.citation_refs,
                        harm_review_refs=product.harm_review_refs,
                    )
                )
            except Exception:
                reasons.append("CLAIM_POLICY_INPUT_CHAIN_INVALID")
                continue
            if decision.policy_ref != policy_ref:
                reasons.append("CLAIM_POLICY_DECISION_UNBOUND")
            if decision.outcome in {
                PolicyOutcome.ABSTAIN,
                PolicyOutcome.DENY,
                PolicyOutcome.DOWNGRADE,
            }:
                reasons.append("CLAIM_POLICY_BLOCKS_PRODUCT")

        for ref in (
            product.author_refs
            + product.editor_refs
            + product.agent_run_refs
            + product.dependency_refs
            + product.rendering_artifact_refs
        ):
            if resolve(ref) is None:
                reasons.append("AUTHOR_EDITOR_PROVENANCE_DEPENDENCY_OR_RENDERING_MISSING")
        if self.dependency_graph is not None:
            for ref in product.claim_refs + product.dependency_refs + (product_ref,):
                status = self.dependency_graph.projection_status(ref)
                if status in {"STALE_PENDING_REVIEW", "SUSPENDED"}:
                    reasons.append("DEPENDENCY_STALE_OR_SUSPENDED")

        return ChainVerification(
            complete=not missing and not reasons,
            checked_refs=tuple(dict.fromkeys(checked)),
            missing_refs=tuple(dict.fromkeys(missing)),
            reason_codes=tuple(dict.fromkeys(reasons)) or ("COMPLETE_CONTENT_BOUND_CHAIN",),
        )

    def verify_publication_gate(
        self,
        product_ref: ObjectRef,
        *,
        decision_ref: ObjectRef,
        authority_verifier: PublicationAuthorityVerifier,
    ) -> ChainVerification:
        base = self.verify_product_candidate(product_ref)
        checked = list(base.checked_refs)
        missing = list(base.missing_refs)
        reasons = [] if base.complete else list(base.reason_codes)

        try:
            product = self._resolver(product_ref)
        except KeyError:
            return base
        if not isinstance(product, HistoriographicalProduct):
            return base
        try:
            charter = self._resolver(product.charter_ref)
        except KeyError:
            charter = None
        if product.status is not ProductStatus.PUBLICATION_CANDIDATE:
            reasons.append("PRODUCT_NOT_PUBLICATION_CANDIDATE")
        if product.publication_decision_ref is not None:
            reasons.append("PUBLICATION_CANDIDATE_ALREADY_COLLAPSES_DECISION")
        try:
            decision = self._resolver(decision_ref)
            checked.append(decision_ref)
        except KeyError:
            decision = None
            missing.append(decision_ref)
        if not isinstance(decision, PublicationDecision):
            reasons.append("PUBLICATION_DECISION_MISSING_OR_WRONG_KIND")
        else:
            if decision.product_ref != product_ref or not decision.approved:
                reasons.append("PUBLICATION_DECISION_EXACT_BINDING_FAILED")
            if not authority_verifier.verify(decision, decision_ref):
                reasons.append("EXTERNAL_PUBLICATION_AUTHORITY_UNVERIFIED")

        for claim_ref in product.claim_refs:
            try:
                claim = self._resolver(claim_ref)
            except KeyError:
                continue
            if not isinstance(claim, Claim) or claim.claim_level is not ClaimLevel.OFFICIAL_PUBLIC:
                reasons.append("NONPUBLIC_CLAIM_IN_PUBLICATION_CANDIDATE")
            elif claim.status is not ClaimStatus.ACCEPTED:
                reasons.append("PUBLIC_CLAIM_NOT_ACCEPTED")

        if (
            isinstance(charter, ResearchCharter)
            and charter.harm_policy_ref is not None
            and not product.harm_representation_refs
        ):
            reasons.append("HARM_REPRESENTATION_REQUIRED")
        if len(set(product.harm_representation_refs)) != len(product.harm_representation_refs):
            reasons.append("HARM_REPRESENTATION_SET_DUPLICATE")
        if len(set(product.harm_review_refs)) != len(product.harm_review_refs):
            reasons.append("HARM_REVIEW_SET_DUPLICATE")
        harm_cardinality_exact = len(product.harm_representation_refs) == len(product.harm_review_refs)
        if not harm_cardinality_exact:
            reasons.append("HARM_REVIEW_SET_NOT_EXACT")
        harm_pairs = (
            zip(product.harm_representation_refs, product.harm_review_refs, strict=True)
            if harm_cardinality_exact
            else ()
        )
        from ..validation.schemas import canonical_object_ref_for

        for representation_ref, review_ref in harm_pairs:
            try:
                representation = self._resolver(representation_ref)
                review = self._resolver(review_ref)
                checked.extend((representation_ref, review_ref))
            except KeyError as exc:
                missing.append(exc.args[0])
                reasons.append("HARM_REVIEW_ARTIFACT_MISSING")
                continue
            if not isinstance(representation, HarmRepresentation) or not isinstance(review, HarmReview):
                reasons.append("HARM_REVIEW_ARTIFACT_WRONG_KIND")
                continue
            if representation_ref != representation.ref:
                reasons.append("HARM_REPRESENTATION_REF_NOT_EXACT")
            if review_ref != canonical_object_ref_for(
                "harm-review", review.review_id, 1, review
            ):
                reasons.append("HARM_REVIEW_REF_NOT_EXACT")
            try:
                independence = self._resolver(review.independence_assessment_ref)
                checked.append(review.independence_assessment_ref)
            except KeyError:
                independence = None
                missing.append(review.independence_assessment_ref)
            try:
                enforce_harm_gate(
                    representation,
                    claim_level=ClaimLevel.OFFICIAL_PUBLIC,
                    review=review,
                    representation_ref=representation_ref,
                    independence=independence if isinstance(independence, IndependenceAssessment) else None,
                )
            except Exception:
                reasons.append("HARM_GATE_NOT_SATISFIED")

        return ChainVerification(
            complete=not missing and not reasons,
            checked_refs=tuple(dict.fromkeys(checked)),
            missing_refs=tuple(dict.fromkeys(missing)),
            reason_codes=tuple(dict.fromkeys(reasons)) or ("PUBLICATION_GATE_SATISFIED",),
        )
