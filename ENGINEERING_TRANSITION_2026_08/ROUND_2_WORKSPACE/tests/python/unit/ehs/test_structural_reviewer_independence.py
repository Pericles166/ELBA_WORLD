from __future__ import annotations

from dataclasses import replace
import unittest

from elba_ehs.core import content_sha256, object_ref_for
from elba_ehs.review.independence import (
    IndependenceInputs,
    IndependenceProfile,
    IndependenceResult,
    assess_independence,
)

from .fixtures import ref
from .fixtures import NOW


def inputs(**overrides) -> IndependenceInputs:
    packet = (ref("claim", "claim-1"),)
    values = dict(
        submission_ref=ref("review-submission", "submission-1"),
        frozen_packet_sha256=content_sha256(packet),
        submitter_principal_id="author",
        submitter_agent_instance_id="agent-author",
        submitter_session_id="session-author",
        submitter_provider_id="provider-a",
        submitter_model_id="model-a",
        reviewer_principal_id="reviewer",
        reviewer_agent_instance_id="agent-reviewer",
        reviewer_session_id="session-reviewer",
        reviewer_provider_id="provider-b",
        reviewer_model_id="model-b",
        shared_mutable_conversation=False,
        shared_hidden_scratch_state=False,
        shared_mutable_memory=False,
        reviewer_permission_snapshot_ref=ref("permission-snapshot", "reviewer"),
        reviewer_execution_ref=ref("agent-run", "reviewer"),
        conflict_declarations=(("personnel", "none"), ("organization", "none"), ("provider", "none"), ("model", "none"), ("tooling", "none")),
        frozen_packet_refs=packet,
        supplemental_evidence_refs=(),
        supplemental_access_log_refs=(),
    )
    values.update(overrides)
    return IndependenceInputs(**values)


class StructuralIndependenceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.profile = IndependenceProfile("strict", 1, require_distinct_provider=True, require_distinct_model=True)
        self.profile_ref = object_ref_for("independence-profile", "strict", 1, self.profile)

    def assess(self, value: IndependenceInputs):
        return assess_independence(
            assessment_id="assessment-1",
            profile=self.profile,
            profile_ref=self.profile_ref,
            inputs=value,
            assessed_by="independence-service",
            profile_resolver=lambda candidate: self.profile if candidate == self.profile_ref else (_ for _ in ()).throw(KeyError(candidate)),
            assessed_at=NOW,
        )

    def test_distinct_frozen_context_passes(self) -> None:
        self.assertEqual(IndependenceResult.PASS, self.assess(inputs()).result)

    def test_persona_switch_with_same_session_and_memory_fails(self) -> None:
        assessment = self.assess(
            inputs(
                reviewer_principal_id="author",
                reviewer_agent_instance_id="agent-author",
                reviewer_session_id="session-author",
                shared_mutable_memory=True,
            )
        )
        self.assertEqual(IndependenceResult.FAIL, assessment.result)
        self.assertIn("SAME_AGENT_INSTANCE", assessment.reason_codes)
        self.assertIn("SHARED_MUTABLE_MEMORY", assessment.reason_codes)

    def test_missing_separation_evidence_is_unresolved(self) -> None:
        assessment = self.assess(inputs(reviewer_execution_ref=None))
        self.assertEqual(IndependenceResult.UNRESOLVED, assessment.result)
