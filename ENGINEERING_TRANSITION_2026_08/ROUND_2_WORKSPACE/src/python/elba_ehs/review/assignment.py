from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from ..core import EHSValidationError, ObjectRef, bundle_sha256, content_sha256, object_ref_for, require_nonempty, require_sha256
from .independence import IndependenceAssessment, IndependenceResult


@dataclass(frozen=True, slots=True)
class ReviewSubmission:
    submission_id: str
    revision: int
    charter_ref: ObjectRef
    claim_refs: tuple[ObjectRef, ...]
    explanation_refs: tuple[ObjectRef, ...]
    comparison_refs: tuple[ObjectRef, ...]
    synthesis_candidate_ref: ObjectRef | None
    citation_refs: tuple[ObjectRef, ...]
    agent_run_refs: tuple[ObjectRef, ...]
    dependency_refs: tuple[ObjectRef, ...]
    author_principal_id: str
    author_agent_ref: ObjectRef | None
    author_session_id: str
    disclosure: tuple[str, ...]
    requested_profile_ref: ObjectRef
    sealed_at: datetime
    frozen_bundle_sha256: str

    def __post_init__(self) -> None:
        for name in ("submission_id", "author_principal_id", "author_session_id"):
            require_nonempty(getattr(self, name), name)
        if self.revision < 1:
            raise EHSValidationError("EHS_INVALID_REVISION", "submission revision must be >= 1")
        if not self.claim_refs:
            raise EHSValidationError("EHS_EMPTY_SUBMISSION", "review submission requires at least one claim")
        if self.sealed_at.tzinfo is None:
            raise EHSValidationError("EHS_NAIVE_TIME", "sealed_at must be timezone-aware")
        expected = bundle_sha256(self.bundle_refs)
        if self.frozen_bundle_sha256 != expected:
            raise EHSValidationError("EHS_SUBMISSION_HASH_MISMATCH", "submission does not bind the exact frozen bundle")

    @property
    def bundle_refs(self) -> tuple[ObjectRef, ...]:
        optional = () if self.synthesis_candidate_ref is None else (self.synthesis_candidate_ref,)
        return (
            (self.charter_ref, self.requested_profile_ref)
            + self.claim_refs
            + self.explanation_refs
            + self.comparison_refs
            + optional
            + self.citation_refs
            + self.agent_run_refs
            + self.dependency_refs
        )

    @property
    def submission_sha256(self) -> str:
        return content_sha256(self)


def seal_submission(
    *,
    submission_id: str,
    revision: int,
    charter_ref: ObjectRef,
    claim_refs: tuple[ObjectRef, ...],
    explanation_refs: tuple[ObjectRef, ...] = (),
    comparison_refs: tuple[ObjectRef, ...] = (),
    synthesis_candidate_ref: ObjectRef | None = None,
    citation_refs: tuple[ObjectRef, ...] = (),
    agent_run_refs: tuple[ObjectRef, ...] = (),
    dependency_refs: tuple[ObjectRef, ...] = (),
    author_principal_id: str,
    author_agent_ref: ObjectRef | None,
    author_session_id: str,
    disclosure: tuple[str, ...],
    requested_profile_ref: ObjectRef,
    sealed_at: datetime,
) -> ReviewSubmission:
    optional = () if synthesis_candidate_ref is None else (synthesis_candidate_ref,)
    refs = (
        (charter_ref, requested_profile_ref)
        + claim_refs
        + explanation_refs
        + comparison_refs
        + optional
        + citation_refs
        + agent_run_refs
        + dependency_refs
    )
    return ReviewSubmission(
        submission_id,
        revision,
        charter_ref,
        claim_refs,
        explanation_refs,
        comparison_refs,
        synthesis_candidate_ref,
        citation_refs,
        agent_run_refs,
        dependency_refs,
        author_principal_id,
        author_agent_ref,
        author_session_id,
        disclosure,
        requested_profile_ref,
        sealed_at,
        bundle_sha256(refs),
    )


@dataclass(frozen=True, slots=True)
class ReviewAssignment:
    assignment_id: str
    submission_ref: ObjectRef
    submission_sha256: str
    reviewer_principal_id: str
    reviewer_agent_ref: ObjectRef | None
    reviewer_session_id: str
    independence_profile_ref: ObjectRef
    independence_assessment_ref: ObjectRef
    review_scope: str
    assigned_at: datetime
    deadline: datetime
    assigning_authority_ref: ObjectRef
    permission_snapshot_ref: ObjectRef
    signature_ref: ObjectRef

    def __post_init__(self) -> None:
        for name in ("assignment_id", "reviewer_principal_id", "reviewer_session_id", "review_scope"):
            require_nonempty(getattr(self, name), name)
        if self.assigned_at.tzinfo is None or self.deadline.tzinfo is None:
            raise EHSValidationError("EHS_NAIVE_TIME", "review clocks must be timezone-aware")
        if self.deadline <= self.assigned_at:
            raise EHSValidationError("EHS_REVIEW_DEADLINE_INVALID", "deadline must follow assignment")
        require_sha256(self.submission_sha256, "submission_sha256")


def assign_reviewer(
    *,
    assignment_id: str,
    submission: ReviewSubmission,
    submission_ref: ObjectRef,
    reviewer_principal_id: str,
    reviewer_agent_ref: ObjectRef | None,
    reviewer_session_id: str,
    assessment: IndependenceAssessment,
    assessment_ref: ObjectRef,
    review_scope: str,
    assigned_at: datetime,
    deadline: datetime,
    assigning_authority_ref: ObjectRef,
    permission_snapshot_ref: ObjectRef,
    signature_ref: ObjectRef,
) -> ReviewAssignment:
    from ..validation.schemas import canonical_object_ref_for

    exact_submission_ref = canonical_object_ref_for(
        "review-submission", submission.submission_id, submission.revision, submission
    )
    if submission_ref != exact_submission_ref:
        raise EHSValidationError("SUBMISSION_CHANGED", "assignment does not bind exact sealed submission")
    if assessment.submission_ref != submission_ref or assessment.result is not IndependenceResult.PASS:
        raise EHSValidationError("EHS_INDEPENDENT_REVIEW_REQUIRED", "assignment requires a passing exact assessment")
    exact_assessment_ref = canonical_object_ref_for(
        "independence-assessment", assessment.assessment_id, 1, assessment, at=assessment.assessed_at
    )
    if assessment_ref != exact_assessment_ref:
        raise EHSValidationError("EHS_INDEPENDENCE_ASSESSMENT_HASH_MISMATCH", "assessment ref is not exact")
    if assessment.profile_ref != submission.requested_profile_ref:
        raise EHSValidationError("EHS_REVIEW_PROFILE_MISMATCH", "assessment used another independence profile")
    if assessment.inputs.reviewer_principal_id != reviewer_principal_id:
        raise EHSValidationError("EHS_REVIEWER_ASSESSMENT_MISMATCH", "reviewer differs from assessed identity")
    if assessment.inputs.reviewer_session_id != reviewer_session_id:
        raise EHSValidationError("EHS_REVIEWER_SESSION_MISMATCH", "review session differs from assessed session")
    if reviewer_agent_ref is not None and assessment.inputs.reviewer_agent_instance_id is None:
        raise EHSValidationError("EHS_REVIEWER_AGENT_UNASSESSED", "reviewer agent was not assessed")
    return ReviewAssignment(
        assignment_id,
        submission_ref,
        submission_ref.sha256,
        reviewer_principal_id,
        reviewer_agent_ref,
        reviewer_session_id,
        submission.requested_profile_ref,
        assessment_ref,
        review_scope,
        assigned_at,
        deadline,
        assigning_authority_ref,
        permission_snapshot_ref,
        signature_ref,
    )
