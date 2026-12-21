from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable

from ..claims.claims import Claim, ClaimLevel
from ..core import EHSValidationError, ObjectRef, require_nonempty


class EvidenceGrade(str, Enum):
    NONE = "NONE"
    LIMITED = "LIMITED"
    MODERATE = "MODERATE"
    STRONG = "STRONG"


class PolicyOutcome(str, Enum):
    ALLOW = "ALLOW"
    DOWNGRADE = "DOWNGRADE"
    NARROW = "NARROW"
    ABSTAIN = "ABSTAIN"
    DENY = "DENY"


class ClaimPolicyStatus(str, Enum):
    CANDIDATE = "CANDIDATE"
    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"
    SUPERSEDED = "SUPERSEDED"


@dataclass(frozen=True, slots=True)
class ClaimPolicyRule:
    rule_id: str
    condition: str
    outcome: PolicyOutcome
    reason_code: str

    def __post_init__(self) -> None:
        for name in ("rule_id", "condition", "reason_code"):
            require_nonempty(getattr(self, name), name)


@dataclass(frozen=True, slots=True)
class ClaimPolicy:
    """Immutable authority-bound policy consumed by claim and publication gates."""

    claim_policy_id: str
    revision: int
    target_level: ClaimLevel
    rules: tuple[ClaimPolicyRule, ...]
    evidence_ceiling_rules: tuple[tuple[str, str], ...]
    uncertainty_language_rules: tuple[tuple[str, str], ...]
    downgrade_rules: tuple[tuple[str, str], ...]
    abstention_rules: tuple[tuple[str, str], ...]
    override_policy_ref: ObjectRef
    status: ClaimPolicyStatus
    authority_ref: ObjectRef

    def __post_init__(self) -> None:
        require_nonempty(self.claim_policy_id, "claim_policy_id")
        if self.revision < 1:
            raise EHSValidationError("EHS_INVALID_REVISION", "claim policy revision must be >= 1")
        if not self.rules:
            raise EHSValidationError("EHS_CLAIM_POLICY_RULES_REQUIRED", self.claim_policy_id)
        rule_ids = [rule.rule_id for rule in self.rules]
        if len(rule_ids) != len(set(rule_ids)):
            raise EHSValidationError("EHS_CLAIM_POLICY_RULE_DUPLICATE", self.claim_policy_id)
        for name in (
            "evidence_ceiling_rules",
            "uncertainty_language_rules",
            "downgrade_rules",
            "abstention_rules",
        ):
            entries = getattr(self, name)
            keys = [key for key, _ in entries]
            if not entries or len(keys) != len(set(keys)):
                raise EHSValidationError("EHS_CLAIM_POLICY_MAP_INVALID", name)

    @property
    def ref(self) -> ObjectRef:
        from ..validation.schemas import canonical_object_ref_for

        return canonical_object_ref_for(
            "claim-policy", self.claim_policy_id, self.revision, self
        )


@dataclass(frozen=True, slots=True)
class ClaimPolicyContext:
    evidence_grade: EvidenceGrade
    admitted_support_count: int
    opposition_assessed: bool
    uncertainty_complete: bool
    agent_provenance_complete: bool
    qualification_compatible: bool
    independent_review_passed: bool
    citation_integrity_passed: bool
    publication_decision_present: bool
    harm_review_required: bool
    harm_review_passed: bool
    calibrated_probability_claim: bool = False
    calibration_ref_present: bool = False


@dataclass(frozen=True, slots=True)
class ClaimPolicyEvaluationInputs:
    """Exact persisted inputs from which policy facts are derived.

    There are intentionally no caller-supplied pass/fail booleans on this
    boundary.  The engine resolves every fact from immutable objects.
    """

    claim_ref: ObjectRef
    review_record_refs: tuple[ObjectRef, ...] = ()
    citation_refs: tuple[ObjectRef, ...] = ()
    publication_decision_ref: ObjectRef | None = None
    harm_review_refs: tuple[ObjectRef, ...] = ()
    calibration_ref: ObjectRef | None = None


@dataclass(frozen=True, slots=True)
class ClaimPolicyDecision:
    outcome: PolicyOutcome
    permitted_level: ClaimLevel | None
    rule_ids: tuple[str, ...]
    required_language: tuple[str, ...]
    reasons: tuple[str, ...]
    policy_ref: ObjectRef | None = None


class ClaimPolicyEngine:
    """Executable evidence/language ceilings for all claim levels."""

    def __init__(
        self,
        policy: ClaimPolicy | None = None,
        policy_ref: ObjectRef | None = None,
        *,
        resolver: Callable[[ObjectRef], Any] | None = None,
    ) -> None:
        if (policy is None) != (policy_ref is None):
            raise EHSValidationError(
                "EHS_CLAIM_POLICY_BINDING_INCOMPLETE", "policy and exact ref are required together"
            )
        if policy is not None:
            if policy.status is not ClaimPolicyStatus.ACTIVE:
                raise EHSValidationError("EHS_CLAIM_POLICY_NOT_ACTIVE", policy.claim_policy_id)
            if policy_ref != policy.ref:
                raise EHSValidationError("EHS_CLAIM_POLICY_HASH_MISMATCH", policy.claim_policy_id)
        self.policy = policy
        self.policy_ref = policy_ref
        self._resolver = resolver

    def evaluate_persisted(self, inputs: ClaimPolicyEvaluationInputs) -> ClaimPolicyDecision:
        if self.policy is None or self.policy_ref is None or self._resolver is None:
            raise EHSValidationError(
                "EHS_CLAIM_POLICY_PERSISTED_BINDING_REQUIRED",
                "persisted evaluation requires exact active policy and resolver",
            )
        try:
            claim = self._resolver(inputs.claim_ref)
        except KeyError as exc:
            raise EHSValidationError("EHS_CLAIM_POLICY_CLAIM_UNRESOLVED", inputs.claim_ref.object_id) from exc
        if not isinstance(claim, Claim):
            raise EHSValidationError("EHS_CLAIM_POLICY_CLAIM_TYPE_INVALID", inputs.claim_ref.kind)
        from ..validation.schemas import canonical_object_ref_for

        if inputs.claim_ref != canonical_object_ref_for(
            "claim", claim.claim_id, claim.revision, claim
        ):
            raise EHSValidationError("EHS_CLAIM_POLICY_CLAIM_HASH_MISMATCH", claim.claim_id)

        from ..catalog.citations import Citation, validate_citation_binding
        from ..catalog.evidence import EvidenceItem
        from ..catalog.observations import AdmissionDecision, EvidenceAdmission
        from ..claims.links import ClaimEvidenceLink, EvidenceRelation
        from ..orchestration.agent_executor import AgentRun
        from ..products.publication import PublicationDecision
        from ..review.assignment import ReviewAssignment, ReviewSubmission
        from ..review.disposition import Adjudication, ReviewRecord, ReviewRecordStatus, ReviewReport
        from ..review.independence import IndependenceAssessment, IndependenceResult
        from .harm import HarmReview, HarmReviewResult

        grades: list[EvidenceGrade] = []
        for link_ref in claim.support_link_refs:
            link = self._resolver(link_ref)
            if not isinstance(link, ClaimEvidenceLink) or link.relation is not EvidenceRelation.SUPPORTS:
                raise EHSValidationError("EHS_CLAIM_POLICY_SUPPORT_LINK_INVALID", link_ref.object_id)
            evidence = self._resolver(link.evidence_ref)
            if not isinstance(evidence, EvidenceItem):
                raise EHSValidationError("EHS_CLAIM_POLICY_EVIDENCE_INVALID", link.evidence_ref.object_id)
            admission = self._resolver(evidence.admission_ref)
            if not isinstance(admission, EvidenceAdmission) or admission.decision is AdmissionDecision.REJECT:
                raise EHSValidationError("EHS_CLAIM_POLICY_EVIDENCE_NOT_ADMITTED", evidence.evidence_id)
            ceiling = admission.evidence_ceiling.upper()
            grades.append(
                EvidenceGrade.STRONG
                if "PUBLIC" in ceiling and "NONPUBLIC" not in ceiling
                else EvidenceGrade.MODERATE
                if "NONPUBLIC" in ceiling
                else EvidenceGrade.LIMITED
            )

        closed_reviews = 0
        for record_ref in inputs.review_record_refs:
            record = self._resolver(record_ref)
            if not isinstance(record, ReviewRecord) or record.status is not ReviewRecordStatus.CLOSED:
                raise EHSValidationError("EHS_CLAIM_POLICY_REVIEW_NOT_CLOSED", record_ref.object_id)
            submission = self._resolver(record.submission_ref) if record.submission_ref is not None else None
            assignment = self._resolver(record.assignment_ref)
            report = self._resolver(record.report_ref)
            adjudication = self._resolver(record.adjudication_ref)
            if not (
                isinstance(submission, ReviewSubmission)
                and isinstance(assignment, ReviewAssignment)
                and isinstance(report, ReviewReport)
                and isinstance(adjudication, Adjudication)
            ):
                raise EHSValidationError("EHS_CLAIM_POLICY_REVIEW_CHAIN_INVALID", record.review_record_id)
            record.validate_exact_chain(
                submission=submission,
                assignment=assignment,
                report=report,
                adjudication=adjudication,
            )
            assessment = self._resolver(assignment.independence_assessment_ref)
            if not isinstance(assessment, IndependenceAssessment) or assessment.result is not IndependenceResult.PASS:
                raise EHSValidationError("EHS_CLAIM_POLICY_REVIEW_NOT_INDEPENDENT", record.review_record_id)
            if inputs.claim_ref not in submission.claim_refs:
                raise EHSValidationError("EHS_CLAIM_POLICY_REVIEW_CLAIM_MISMATCH", claim.claim_id)
            closed_reviews += 1

        citation_integrity = True
        for citation_ref in inputs.citation_refs:
            citation = self._resolver(citation_ref)
            if not isinstance(citation, Citation):
                citation_integrity = False
                continue
            evidence = self._resolver(citation.evidence_ref)
            if not isinstance(evidence, EvidenceItem):
                citation_integrity = False
                continue
            try:
                validate_citation_binding(citation, evidence, citation.evidence_ref)
            except EHSValidationError:
                citation_integrity = False

        agent_provenance_complete = True
        if claim.agent_run_ref is not None:
            run = self._resolver(claim.agent_run_ref)
            agent_provenance_complete = isinstance(run, AgentRun) and run.official_provenance_complete

        qualification_compatible = claim.claim_level is ClaimLevel.EXPLORATORY
        if claim.qualification_refs:
            qualification_compatible = all(self._resolver(ref) is not None for ref in claim.qualification_refs)

        publication_decision_present = False
        if inputs.publication_decision_ref is not None:
            publication_decision_present = isinstance(
                self._resolver(inputs.publication_decision_ref), PublicationDecision
            )

        harm_review_passed = True
        for review_ref in inputs.harm_review_refs:
            review = self._resolver(review_ref)
            harm_review_passed = harm_review_passed and isinstance(review, HarmReview) and review.result is HarmReviewResult.PASS

        grade = min(grades, key=list(EvidenceGrade).index) if grades else EvidenceGrade.NONE
        context = ClaimPolicyContext(
            evidence_grade=grade,
            admitted_support_count=len(grades),
            opposition_assessed=bool(claim.opposition_link_refs) or closed_reviews > 0,
            uncertainty_complete=bool(claim.uncertainty_statement and claim.uncertainty_kind),
            agent_provenance_complete=agent_provenance_complete,
            qualification_compatible=qualification_compatible,
            independent_review_passed=closed_reviews > 0,
            citation_integrity_passed=citation_integrity and bool(inputs.citation_refs),
            publication_decision_present=publication_decision_present,
            harm_review_required=bool(inputs.harm_review_refs),
            harm_review_passed=harm_review_passed,
            calibrated_probability_claim="PROBABILITY" in claim.uncertainty_kind.upper(),
            calibration_ref_present=(
                inputs.calibration_ref is not None
                and self._resolver(inputs.calibration_ref) is not None
            ),
        )
        return self._evaluate_context(claim, context)

    def _evaluate_context(self, claim: Claim, context: ClaimPolicyContext) -> ClaimPolicyDecision:
        if self.policy is not None and self.policy.target_level is not claim.claim_level:
            raise EHSValidationError("EHS_CLAIM_POLICY_LEVEL_MISMATCH", claim.claim_id)
        if claim.claim_level is not ClaimLevel.EXPLORATORY and self.policy is None:
            raise EHSValidationError(
                "EHS_CLAIM_POLICY_REQUIRED", "official claims require an exact active policy"
            )
        rules: list[str] = []
        reasons: list[str] = []
        language: list[str] = []
        if context.admitted_support_count <= 0 or context.evidence_grade is EvidenceGrade.NONE:
            return ClaimPolicyDecision(
                PolicyOutcome.ABSTAIN,
                None,
                ("EHS-CLAIM-001-INSUFFICIENT-EVIDENCE",),
                ("Evidence is insufficient to make this claim.",),
                ("NO_ADMITTED_SUPPORT",),
                self.policy_ref,
            )
        if not context.uncertainty_complete:
            return ClaimPolicyDecision(
                PolicyOutcome.ABSTAIN,
                None,
                ("EHS-CLAIM-002-UNCERTAINTY-REQUIRED",),
                ("Uncertainty could not be characterized.",),
                ("UNCERTAINTY_INCOMPLETE",),
                self.policy_ref,
            )
        if context.calibrated_probability_claim and not context.calibration_ref_present:
            rules.append("EHS-CLAIM-003-NO-UNCALIBRATED-PROBABILITY")
            reasons.append("CALIBRATION_NOT_ESTABLISHED")
            language.append("Frequency under the named model and sample design; not calibrated real-world probability.")

        if claim.claim_level is ClaimLevel.EXPLORATORY:
            language.append("Exploratory; not an official or public conclusion.")
            return ClaimPolicyDecision(
                PolicyOutcome.NARROW if rules else PolicyOutcome.ALLOW,
                ClaimLevel.EXPLORATORY,
                tuple(rules or ["EHS-CLAIM-010-EXPLORATORY"]),
                tuple(language),
                tuple(reasons or ["EXPLORATORY_CONTROLS_SATISFIED"]),
                self.policy_ref,
            )

        downgrade_reasons: list[str] = []
        if context.evidence_grade is EvidenceGrade.LIMITED:
            downgrade_reasons.append("EVIDENCE_CEILING_LIMITED")
        if not context.opposition_assessed:
            downgrade_reasons.append("OPPOSITION_NOT_ASSESSED")
        if not context.agent_provenance_complete:
            downgrade_reasons.append("AGENT_PROVENANCE_INCOMPLETE")
        if not context.qualification_compatible:
            downgrade_reasons.append("QUALIFICATION_INCOMPATIBLE")
        if not context.independent_review_passed:
            downgrade_reasons.append("INDEPENDENT_REVIEW_NOT_PASSED")
        if downgrade_reasons:
            return ClaimPolicyDecision(
                PolicyOutcome.DOWNGRADE,
                ClaimLevel.EXPLORATORY,
                ("EHS-CLAIM-020-OFFICIAL-CONTROLS",),
                ("Exploratory; official admission controls are incomplete.",),
                tuple(downgrade_reasons),
                self.policy_ref,
            )

        if claim.claim_level is ClaimLevel.OFFICIAL_NONPUBLIC:
            return ClaimPolicyDecision(
                PolicyOutcome.NARROW if rules else PolicyOutcome.ALLOW,
                ClaimLevel.OFFICIAL_NONPUBLIC,
                tuple(rules or ["EHS-CLAIM-030-NONPUBLIC-CONTROLS"]),
                tuple(language),
                tuple(reasons or ["NONPUBLIC_CONTROLS_SATISFIED"]),
                self.policy_ref,
            )

        public_failures: list[str] = []
        if not context.citation_integrity_passed:
            public_failures.append("CITATION_INTEGRITY_FAILED")
        if not context.publication_decision_present:
            public_failures.append("PUBLICATION_DECISION_MISSING")
        if context.harm_review_required and not context.harm_review_passed:
            public_failures.append("HARM_REVIEW_REQUIRED")
        if public_failures:
            return ClaimPolicyDecision(
                PolicyOutcome.DENY,
                None,
                ("EHS-CLAIM-040-PUBLIC-CONTROLS",),
                (),
                tuple(public_failures),
                self.policy_ref,
            )
        return ClaimPolicyDecision(
            PolicyOutcome.NARROW if rules else PolicyOutcome.ALLOW,
            ClaimLevel.OFFICIAL_PUBLIC,
            tuple(rules or ["EHS-CLAIM-050-PUBLIC-CONTROLS"]),
            tuple(language),
            tuple(reasons or ["PUBLIC_CONTROLS_SATISFIED"]),
            self.policy_ref,
        )
