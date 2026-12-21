from __future__ import annotations

from dataclasses import FrozenInstanceError, replace
import unittest

from elba_ehs.core import EHSValidationError, object_ref_for
from elba_ehs.review.assignment import seal_submission
from elba_ehs.review.disposition import ReviewReport

from .fixtures import NOW, ref, sha


class ImmutableSubmissionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.submission = seal_submission(
            submission_id="submission-1",
            revision=1,
            charter_ref=ref("research-charter", "charter-1"),
            claim_refs=(ref("claim", "claim-1"),),
            citation_refs=(ref("citation", "citation-1"),),
            author_principal_id="author",
            author_agent_ref=ref("agent", "author-agent"),
            author_session_id="author-session",
            disclosure=("provider:model",),
            requested_profile_ref=ref("review-profile", "strict"),
            sealed_at=NOW,
        )

    def test_submission_is_frozen_and_hash_bound(self) -> None:
        with self.assertRaises(FrozenInstanceError):
            self.submission.author_principal_id = "other"  # type: ignore[misc]
        with self.assertRaisesRegex(EHSValidationError, "EHS_SUBMISSION_HASH_MISMATCH"):
            replace(self.submission, claim_refs=(ref("claim", "different"),))

    def test_review_rejects_changed_submission_hash(self) -> None:
        submission_ref = object_ref_for("review-submission", "submission-1", 1, self.submission)
        report = ReviewReport(
            "report-1",
            ref("review-assignment", "assignment-1"),
            submission_ref,
            self.submission.submission_sha256,
            "reviewer",
            None,
            (),
            (),
            (),
            NOW,
            ref("signature", "reviewer"),
        )
        with self.assertRaisesRegex(EHSValidationError, "SUBMISSION_CHANGED"):
            report.validate_submission_hash(sha("changed"))
