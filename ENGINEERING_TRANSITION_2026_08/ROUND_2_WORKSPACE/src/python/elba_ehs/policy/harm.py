from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from ..claims.claims import ClaimLevel
from ..core import EHSValidationError, ObjectRef, require_nonempty
from ..review.independence import IndependenceAssessment, IndependenceResult


@dataclass(frozen=True, slots=True)
class HarmRepresentation:
    representation_id: str
    revision: int
    harm_process_refs: tuple[ObjectRef, ...]
    affected_population_refs: tuple[ObjectRef, ...]
    responsibility_assertion_refs: tuple[ObjectRef, ...]
    aggregation_rules: "HarmAggregationRules"
    source_condition_refs: tuple[ObjectRef, ...]
    access_policy_ref: ObjectRef
    claim_restrictions: tuple[str, ...]
    status: "HarmRepresentationStatus"
    provenance_refs: tuple[ObjectRef, ...]

    def __post_init__(self) -> None:
        require_nonempty(self.representation_id, "representation_id")
        if self.revision < 1:
            raise EHSValidationError("EHS_INVALID_REVISION", "harm representation revision must be >= 1")
        if not self.harm_process_refs or not self.affected_population_refs:
            raise EHSValidationError(
                "EHS_HARM_POPULATION_BINDING_REQUIRED", "harm must retain process and affected-population refs"
            )
        if not self.responsibility_assertion_refs or not self.source_condition_refs:
            raise EHSValidationError(
                "EHS_HARM_CONTEXT_BINDING_REQUIRED",
                "harm requires responsibility assertions and source-condition refs",
            )
        if not self.claim_restrictions or not self.provenance_refs:
            raise EHSValidationError(
                "EHS_HARM_GOVERNANCE_BINDING_REQUIRED",
                "harm requires claim restrictions and provenance",
            )

    @property
    def ref(self) -> ObjectRef:
        from ..validation.schemas import canonical_object_ref_for

        return canonical_object_ref_for(
            "harm-representation", self.representation_id, self.revision, self
        )


class HarmRepresentationStatus(str, Enum):
    DRAFT = "DRAFT"
    REVIEW_REQUIRED = "REVIEW_REQUIRED"
    APPROVED = "APPROVED"
    RESTRICTED = "RESTRICTED"
    SUPERSEDED = "SUPERSEDED"


@dataclass(frozen=True, slots=True)
class HarmAggregationRules:
    method: str
    risk_tier: str
    accountable_owner_ref: ObjectRef | None
    review_profile_ref: ObjectRef | None
    audience_safeguards: tuple[str, ...]
    prohibited_framing: tuple[str, ...]

    def __post_init__(self) -> None:
        require_nonempty(self.method, "method")
        require_nonempty(self.risk_tier, "risk_tier")
        if not self.audience_safeguards or not self.prohibited_framing:
            raise EHSValidationError(
                "EHS_HARM_SAFEGUARD_REQUIRED", "harm aggregation rules require safeguards"
            )


class HarmReviewResult(str, Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    REVISION_REQUIRED = "REVISION_REQUIRED"


@dataclass(frozen=True, slots=True)
class HarmReview:
    review_id: str
    representation_ref: ObjectRef
    profile_ref: ObjectRef
    reviewer_ref: ObjectRef
    accountable_owner_ref: ObjectRef
    independence_assessment_ref: ObjectRef
    result: HarmReviewResult
    reason_codes: tuple[str, ...]
    safeguard_findings: tuple[str, ...]
    signature_ref: ObjectRef

    def __post_init__(self) -> None:
        require_nonempty(self.review_id, "review_id")
        if not self.reason_codes or not self.safeguard_findings:
            raise EHSValidationError("HARM_REVIEW_FINDINGS_REQUIRED", "harm review requires reasons and safeguards")


def enforce_harm_gate(
    representation: HarmRepresentation,
    *,
    claim_level: ClaimLevel,
    review: HarmReview | None,
    representation_ref: ObjectRef | None = None,
    independence: IndependenceAssessment | None = None,
) -> None:
    exact_representation_ref = representation.ref
    if representation_ref is not None and representation_ref != exact_representation_ref:
        raise EHSValidationError("HARM_REPRESENTATION_HASH_MISMATCH", "representation ref is not exact")

    forbidden = {"leaderboard", "reward", "points", "achievement", "optimization score"}
    configured = {item.casefold() for item in representation.aggregation_rules.prohibited_framing}
    if not forbidden.issubset(configured):
        raise EHSValidationError("HARM_SAFEGUARD_INCOMPLETE", "anti-gamification framing controls are incomplete")

    if claim_level is ClaimLevel.EXPLORATORY:
        return
    if (
        representation.aggregation_rules.accountable_owner_ref is None
        or representation.aggregation_rules.review_profile_ref is None
    ):
        raise EHSValidationError(
            "HARM_POLICY_UNASSIGNED", "official harm representation requires owner and profile"
        )
    if representation.status in {HarmRepresentationStatus.DRAFT, HarmRepresentationStatus.SUPERSEDED}:
        raise EHSValidationError("HARM_REPRESENTATION_NOT_REVIEWABLE", representation.status.value)
    if claim_level is ClaimLevel.OFFICIAL_PUBLIC:
        if representation.status is not HarmRepresentationStatus.APPROVED:
            raise EHSValidationError("HARM_REPRESENTATION_NOT_APPROVED", representation.status.value)
        if review is None or review.result is not HarmReviewResult.PASS:
            raise EHSValidationError("HARM_REVIEW_REQUIRED", "public harm representation requires passing review")
        if review.representation_ref != exact_representation_ref:
            raise EHSValidationError("HARM_REVIEW_BINDING_MISMATCH", "harm review binds another representation")
        if review.profile_ref != representation.aggregation_rules.review_profile_ref:
            raise EHSValidationError("HARM_REVIEW_PROFILE_MISMATCH", "harm review used another profile")
        if review.accountable_owner_ref != representation.aggregation_rules.accountable_owner_ref:
            raise EHSValidationError("HARM_OWNER_BINDING_MISMATCH", "review owner does not match representation")
        if independence is None or independence.result is not IndependenceResult.PASS:
            raise EHSValidationError("HARM_INDEPENDENT_REVIEW_REQUIRED", "harm review is not structurally independent")
        from ..validation.schemas import canonical_object_ref_for

        exact_assessment_ref = canonical_object_ref_for(
            "independence-assessment",
            independence.assessment_id,
            1,
            independence,
            at=independence.assessed_at,
        )
        if review.independence_assessment_ref != exact_assessment_ref:
            raise EHSValidationError("HARM_INDEPENDENCE_BINDING_MISMATCH", "review binds another assessment")
        if independence.submission_ref != exact_representation_ref:
            raise EHSValidationError("HARM_INDEPENDENCE_SUBJECT_MISMATCH", "assessment covers another subject")
        if independence.inputs.reviewer_principal_id != review.reviewer_ref.object_id:
            raise EHSValidationError("HARM_REVIEWER_BINDING_MISMATCH", "reviewer differs from assessed identity")
