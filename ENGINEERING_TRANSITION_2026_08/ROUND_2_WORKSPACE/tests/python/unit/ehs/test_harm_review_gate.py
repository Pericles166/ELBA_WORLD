from __future__ import annotations

import unittest

from elba_ehs.claims.claims import ClaimLevel
from elba_ehs.core import EHSValidationError, content_sha256, object_ref_for
from elba_ehs.policy.harm import (
    HarmAggregationRules,
    HarmRepresentation,
    HarmRepresentationStatus,
    HarmReview,
    HarmReviewResult,
    enforce_harm_gate,
)
from elba_ehs.validation.schemas import canonical_object_ref_for
from elba_ehs.review.independence import IndependenceInputs, IndependenceProfile, assess_independence

from .fixtures import NOW, ref


def representation(*, owner=True, profile=True) -> HarmRepresentation:
    return HarmRepresentation(
        "harm-representation-1",
        1,
        (ref("harm-process", "process-1"),),
        (ref("population", "affected-1"),),
        (ref("responsibility-assertion", "contested"),),
        HarmAggregationRules(
            method="non-ranking disaggregated narrative",
            risk_tier="MATERIAL",
            accountable_owner_ref=ref("principal", "accountable-owner") if owner else None,
            review_profile_ref=ref("harm-review-profile", "strict") if profile else None,
            audience_safeguards=("least privilege detail", "retain uncertainty", "foreground affected people"),
            prohibited_framing=("leaderboard", "reward", "points", "achievement", "optimization score"),
        ),
        (ref("source-silence", "silence-1"),),
        ref("harm-access-policy", "restricted"),
        ("source silence may understate effects", "no entertainment framing"),
        HarmRepresentationStatus.APPROVED,
        (ref("harm-aftereffect", "long-tail"),),
    )


class HarmReviewGateTests(unittest.TestCase):
    def test_official_harm_action_fails_closed_without_owner(self) -> None:
        with self.assertRaisesRegex(EHSValidationError, "HARM_POLICY_UNASSIGNED"):
            enforce_harm_gate(representation(owner=False), claim_level=ClaimLevel.OFFICIAL_PUBLIC, review=None)

    def test_public_harm_action_requires_exact_passing_review(self) -> None:
        value = representation()
        value_ref = value.ref
        profile = IndependenceProfile("harm-independent", 1)
        profile_ref = object_ref_for("independence-profile", profile.profile_id, profile.revision, profile)
        packet = (value_ref,)
        independence = assess_independence(
            assessment_id="harm-assessment-1",
            profile=profile,
            profile_ref=profile_ref,
            inputs=IndependenceInputs(
                submission_ref=value_ref,
                frozen_packet_sha256=content_sha256(packet),
                submitter_principal_id="author",
                submitter_agent_instance_id="author-agent",
                submitter_session_id="author-session",
                submitter_provider_id="provider-a",
                submitter_model_id="model-a",
                reviewer_principal_id="harm-reviewer",
                reviewer_agent_instance_id="harm-agent",
                reviewer_session_id="harm-session",
                reviewer_provider_id="provider-b",
                reviewer_model_id="model-b",
                shared_mutable_conversation=False,
                shared_hidden_scratch_state=False,
                shared_mutable_memory=False,
                reviewer_permission_snapshot_ref=ref("permission-snapshot", "harm-reviewer"),
                reviewer_execution_ref=ref("agent-run", "harm-reviewer"),
                conflict_declarations=(("personnel", "none"), ("organization", "none"), ("provider", "none"), ("model", "none"), ("tooling", "none")),
                frozen_packet_refs=packet,
                supplemental_evidence_refs=(),
                supplemental_access_log_refs=(),
            ),
            assessed_by="independence-service",
            profile_resolver=lambda candidate: profile if candidate == profile_ref else (_ for _ in ()).throw(KeyError(candidate)),
            assessed_at=NOW,
        )
        independence_ref = canonical_object_ref_for(
            "independence-assessment",
            independence.assessment_id,
            1,
            independence,
            at=independence.assessed_at,
        )
        review = HarmReview(
            "harm-review-1",
            value_ref,
            value.aggregation_rules.review_profile_ref,
            ref("principal", "harm-reviewer"),
            value.aggregation_rules.accountable_owner_ref,
            independence_ref,
            HarmReviewResult.PASS,
            ("SAFEGUARDS_PRESENT",),
            ("affected populations retained",),
            ref("signature", "harm-review"),
        )
        enforce_harm_gate(
            value,
            claim_level=ClaimLevel.OFFICIAL_PUBLIC,
            review=review,
            representation_ref=value_ref,
            independence=independence,
        )

    def test_no_numeric_score_or_affected_population_loss_exists_in_contract(self) -> None:
        value = representation()
        self.assertTrue(value.affected_population_refs)
        self.assertNotIn("score", value.__dataclass_fields__)
        self.assertNotIn("severity_points", value.__dataclass_fields__)
