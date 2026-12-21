from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from ..core import EHSValidationError, ObjectRef, require_nonempty, require_sha256
from ..permissions.authorization import Authorizer
from ..permissions.capabilities import Capability
from ..permissions.policy import PermissionSnapshot
from .red_team import ReviewFinding
from .assignment import ReviewAssignment


@dataclass(frozen=True, slots=True)
class ReviewReport:
    report_id: str
    assignment_ref: ObjectRef
    submission_ref: ObjectRef
    submission_sha256: str
    reviewer_principal_id: str
    reviewer_agent_ref: ObjectRef | None
    findings: tuple[ReviewFinding, ...]
    supplemental_evidence_refs: tuple[ObjectRef, ...]
    supplemental_access_log_refs: tuple[ObjectRef, ...]
    submitted_at: datetime
    signature_ref: ObjectRef

    def __post_init__(self) -> None:
        require_nonempty(self.report_id, "report_id")
        require_nonempty(self.reviewer_principal_id, "reviewer_principal_id")
        require_sha256(self.submission_sha256, "submission_sha256")
        if self.submitted_at.tzinfo is None:
            raise EHSValidationError("EHS_NAIVE_TIME", "submitted_at must be timezone-aware")
        if len(self.supplemental_evidence_refs) != len(self.supplemental_access_log_refs):
            raise EHSValidationError("EHS_UNLOGGED_SUPPLEMENTAL_EVIDENCE", "every supplemental item requires an access log")

    def validate_submission_hash(self, expected_sha256: str) -> None:
        if self.submission_sha256 != expected_sha256:
            raise EHSValidationError("SUBMISSION_CHANGED", "review binds a different sealed submission")

    def validate_assignment(self, assignment: ReviewAssignment, assignment_ref: ObjectRef) -> None:
        if self.assignment_ref != assignment_ref:
            raise EHSValidationError("EHS_REVIEW_ASSIGNMENT_MISMATCH", "report binds another assignment")
        if self.submission_ref != assignment.submission_ref or self.submission_sha256 != assignment.submission_sha256:
            raise EHSValidationError("SUBMISSION_CHANGED", "report and assignment bind different submissions")
        if self.reviewer_principal_id != assignment.reviewer_principal_id:
            raise EHSValidationError("EHS_REVIEWER_ASSIGNMENT_MISMATCH", "report author is not assigned reviewer")
        if self.reviewer_agent_ref != assignment.reviewer_agent_ref:
            raise EHSValidationError("EHS_REVIEWER_AGENT_MISMATCH", "report uses another reviewer agent")
        if self.submitted_at < assignment.assigned_at:
            raise EHSValidationError("EHS_REVIEW_PRECEDES_ASSIGNMENT", "review output predates signed assignment")
        if self.submitted_at > assignment.deadline:
            raise EHSValidationError("EHS_REVIEW_DEADLINE_EXPIRED", "review output follows assignment deadline")


class FindingDecision(str, Enum):
    ACCEPT = "ACCEPT"
    REJECT = "REJECT"
    REVISION_REQUIRED = "REVISION_REQUIRED"
    DEFER = "DEFER"


class ReviewRecordStatus(str, Enum):
    OPEN = "OPEN"
    REPORT_SUBMITTED = "REPORT_SUBMITTED"
    ADJUDICATED = "ADJUDICATED"
    CLOSED = "CLOSED"
    SUPERSEDED = "SUPERSEDED"


@dataclass(frozen=True, slots=True)
class Adjudication:
    adjudication_id: str
    submission_ref: ObjectRef
    report_refs: tuple[ObjectRef, ...]
    decisions: tuple[tuple[str, FindingDecision], ...]
    adjudicator_principal_id: str
    authority_ref: ObjectRef
    permission_snapshot_ref: ObjectRef
    required_revisions: tuple[str, ...]
    preserved_dissent: tuple[str, ...]
    recorded_at: datetime

    def __post_init__(self) -> None:
        require_nonempty(self.adjudication_id, "adjudication_id")
        require_nonempty(self.adjudicator_principal_id, "adjudicator_principal_id")
        if not self.report_refs or not self.decisions:
            raise EHSValidationError("EHS_ADJUDICATION_INPUT_REQUIRED", "adjudication requires reports and decisions")
        if self.recorded_at.tzinfo is None:
            raise EHSValidationError("EHS_NAIVE_TIME", "recorded_at must be timezone-aware")
        if len(self.report_refs) != len(set(self.report_refs)):
            raise EHSValidationError("EHS_ADJUDICATION_REPORT_DUPLICATE", "report refs must be unique")
        keys = [finding_id for finding_id, _ in self.decisions]
        if len(keys) != len(set(keys)):
            raise EHSValidationError("EHS_ADJUDICATION_DECISION_DUPLICATE", "finding decisions must be unique")

    @property
    def accepts_submission(self) -> bool:
        return (
            all(decision is FindingDecision.ACCEPT for _, decision in self.decisions)
            and not self.required_revisions
        )

    def validate_closure(
        self,
        *,
        submission: "ReviewSubmission",
        report_refs: tuple[ObjectRef, ...],
        reports: tuple[ReviewReport, ...],
        permission_snapshot: PermissionSnapshot,
        permission_snapshot_ref: ObjectRef,
        authorizer: Authorizer | None = None,
    ) -> None:
        from .assignment import ReviewSubmission

        from ..validation.schemas import canonical_object_ref_for

        exact_submission_ref = canonical_object_ref_for(
            "review-submission", submission.submission_id, submission.revision, submission
        )
        if not isinstance(submission, ReviewSubmission) or self.submission_ref != exact_submission_ref:
            raise EHSValidationError("SUBMISSION_CHANGED", "adjudication does not bind exact submission")
        if tuple(report_refs) != self.report_refs or len(reports) != len(report_refs):
            raise EHSValidationError("EHS_ADJUDICATION_REPORT_MISMATCH", "adjudication report set is not exact")
        for report, report_ref in zip(reports, report_refs, strict=True):
            if report.submission_ref != self.submission_ref:
                raise EHSValidationError("EHS_ADJUDICATION_SUBMISSION_MISMATCH", report.report_id)
            if report_ref.object_id != report.report_id:
                raise EHSValidationError("EHS_ADJUDICATION_REPORT_MISMATCH", report.report_id)
        finding_ids = {finding.finding_id for report in reports for finding in report.findings}
        decision_ids = {finding_id for finding_id, _ in self.decisions}
        expected = finding_ids or {"submission"}
        if decision_ids != expected:
            raise EHSValidationError("EHS_ADJUDICATION_INCOMPLETE", "every finding requires exactly one decision")
        reviewers = {report.reviewer_principal_id for report in reports}
        if self.adjudicator_principal_id == submission.author_principal_id or self.adjudicator_principal_id in reviewers:
            raise EHSValidationError("EHS_ADJUDICATOR_SEPARATION_FAILED", "author/reviewer cannot self-adjudicate")
        if permission_snapshot_ref != self.permission_snapshot_ref or permission_snapshot_ref != permission_snapshot.ref(
            revision=permission_snapshot_ref.revision
        ):
            raise EHSValidationError("EHS_ADJUDICATION_PERMISSION_MISMATCH", "permission snapshot is not exact")
        (authorizer or Authorizer()).require(
            permission_snapshot,
            Capability.ADJUDICATE,
            self.submission_ref.object_id,
            at=self.recorded_at,
        )
        if self.authority_ref not in permission_snapshot.source_refs:
            raise EHSValidationError("EHS_ADJUDICATION_AUTHORITY_UNBOUND", "authority is absent from permission snapshot")
        dissent = {finding.dissent for report in reports for finding in report.findings if finding.dissent}
        if not dissent.issubset(set(self.preserved_dissent)):
            raise EHSValidationError("EHS_ADJUDICATION_DISSENT_LOST", "review dissent must be preserved")


@dataclass(frozen=True, slots=True)
class ReviewRecord:
    """Immutable closure record for one exact submission/review/adjudication chain."""

    review_record_id: str
    revision: int
    submission_ref: ObjectRef | None
    assignment_ref: ObjectRef
    report_ref: ObjectRef
    adjudication_ref: ObjectRef
    status: ReviewRecordStatus
    provenance_refs: tuple[ObjectRef, ...]

    def __post_init__(self) -> None:
        require_nonempty(self.review_record_id, "review_record_id")
        if self.revision < 1:
            raise EHSValidationError("EHS_INVALID_REVISION", "review record revision must be >= 1")
        if self.assignment_ref.kind != "review-assignment":
            raise EHSValidationError("EHS_REVIEW_RECORD_ASSIGNMENT_REF_INVALID", self.assignment_ref.kind)
        if self.report_ref.kind != "review-report":
            raise EHSValidationError("EHS_REVIEW_RECORD_REPORT_REF_INVALID", self.report_ref.kind)
        if self.adjudication_ref.kind != "adjudication":
            raise EHSValidationError("EHS_REVIEW_RECORD_ADJUDICATION_REF_INVALID", self.adjudication_ref.kind)
        if self.status in {ReviewRecordStatus.ADJUDICATED, ReviewRecordStatus.CLOSED} and self.submission_ref is None:
            raise EHSValidationError("EHS_REVIEW_RECORD_SUBMISSION_REQUIRED", self.review_record_id)
        required_provenance = {self.assignment_ref, self.report_ref, self.adjudication_ref}
        if not required_provenance.issubset(set(self.provenance_refs)):
            raise EHSValidationError(
                "EHS_REVIEW_RECORD_PROVENANCE_INCOMPLETE",
                "assignment, report and adjudication must be retained",
            )

    @property
    def ref(self) -> ObjectRef:
        from ..validation.schemas import canonical_object_ref_for

        return canonical_object_ref_for(
            "review-record", self.review_record_id, self.revision, self
        )

    def validate_exact_chain(
        self,
        *,
        submission: "ReviewSubmission",
        assignment: ReviewAssignment,
        report: ReviewReport,
        adjudication: Adjudication,
    ) -> None:
        from .assignment import ReviewSubmission
        from ..validation.schemas import canonical_object_ref_for

        if self.status is not ReviewRecordStatus.CLOSED:
            raise EHSValidationError("EHS_REVIEW_RECORD_NOT_CLOSED", self.review_record_id)
        exact_submission_ref = canonical_object_ref_for(
            "review-submission", submission.submission_id, submission.revision, submission
        )
        exact_assignment_ref = canonical_object_ref_for(
            "review-assignment", assignment.assignment_id, 1, assignment, at=assignment.assigned_at
        )
        exact_report_ref = canonical_object_ref_for(
            "review-report", report.report_id, 1, report, at=report.submitted_at
        )
        exact_adjudication_ref = canonical_object_ref_for(
            "adjudication", adjudication.adjudication_id, 1, adjudication, at=adjudication.recorded_at
        )
        if (
            self.submission_ref != exact_submission_ref
            or self.assignment_ref != exact_assignment_ref
            or self.report_ref != exact_report_ref
            or self.adjudication_ref != exact_adjudication_ref
        ):
            raise EHSValidationError("EHS_REVIEW_RECORD_CHAIN_MISMATCH", self.review_record_id)
        if (
            assignment.submission_ref != exact_submission_ref
            or report.assignment_ref != exact_assignment_ref
            or report.submission_ref != exact_submission_ref
            or adjudication.submission_ref != exact_submission_ref
            or exact_report_ref not in adjudication.report_refs
        ):
            raise EHSValidationError("EHS_REVIEW_RECORD_CHAIN_MISMATCH", self.review_record_id)
        if not adjudication.accepts_submission:
            raise EHSValidationError(
                "EHS_REVIEW_RECORD_ADJUDICATION_OPEN", self.review_record_id
            )
