from __future__ import annotations

from dataclasses import replace
import unittest

from elba_ehs.claims.claims import Claim, ClaimLevel, ClaimStatus, ClaimType
from elba_ehs.policy.claim_policy import (
    ClaimPolicy,
    ClaimPolicyContext,
    ClaimPolicyEngine,
    ClaimPolicyRule,
    ClaimPolicyStatus,
    EvidenceGrade,
    PolicyOutcome,
)

from .fixtures import ref


def make_claim(level: ClaimLevel) -> Claim:
    return Claim(
        "claim-1",
        1,
        ref("research-question", "question-1"),
        "The mechanism contributed to the outcome.",
        ClaimType.CAUSAL,
        level,
        "HISTORIOGRAPHY",
        "France",
        "1890",
        "1891-01",
        "principal-researcher",
        (ref("claim-evidence-link", "support"),) if level is not ClaimLevel.EXPLORATORY else (),
        (),
        (),
        "material uncertainty remains",
        "QUALITATIVE",
        "triangulated evidence",
        "scoped causal contribution",
        "historical analysis",
        (),
        (),
        ("survival bias",),
        ClaimStatus.DRAFT,
    )


def context(**overrides) -> ClaimPolicyContext:
    values = dict(
        evidence_grade=EvidenceGrade.STRONG,
        admitted_support_count=1,
        opposition_assessed=True,
        uncertainty_complete=True,
        agent_provenance_complete=True,
        qualification_compatible=True,
        independent_review_passed=True,
        citation_integrity_passed=True,
        publication_decision_present=True,
        harm_review_required=False,
        harm_review_passed=True,
    )
    values.update(overrides)
    return ClaimPolicyContext(**values)


def engine(level: ClaimLevel) -> ClaimPolicyEngine:
    policy = ClaimPolicy(
        claim_policy_id=f"policy-{level.value.casefold()}",
        revision=1,
        target_level=level,
        rules=(ClaimPolicyRule("RULE-1", "governed context", PolicyOutcome.ALLOW, "POLICY_BOUND"),),
        evidence_ceiling_rules=(("NONE", "ABSTAIN"),),
        uncertainty_language_rules=((level.value, "scoped"),),
        downgrade_rules=(("CONTROLS_INCOMPLETE", "EXPLORATORY"),),
        abstention_rules=(("NO_ADMITTED_SUPPORT", "ABSTAIN"),),
        override_policy_ref=ref("claim-policy-override", "no-override"),
        status=ClaimPolicyStatus.ACTIVE,
        authority_ref=ref("authority", "claim-policy"),
    )
    return ClaimPolicyEngine(policy, policy.ref)


class ClaimPolicyTests(unittest.TestCase):
    def test_insufficient_evidence_forces_abstention(self) -> None:
        decision = engine(ClaimLevel.EXPLORATORY)._evaluate_context(
            make_claim(ClaimLevel.EXPLORATORY), context(evidence_grade=EvidenceGrade.NONE, admitted_support_count=0)
        )
        self.assertEqual(PolicyOutcome.ABSTAIN, decision.outcome)
        self.assertIsNone(decision.permitted_level)

    def test_limited_evidence_downgrades_official_claim(self) -> None:
        decision = engine(ClaimLevel.OFFICIAL_NONPUBLIC)._evaluate_context(
            make_claim(ClaimLevel.OFFICIAL_NONPUBLIC), context(evidence_grade=EvidenceGrade.LIMITED)
        )
        self.assertEqual(PolicyOutcome.DOWNGRADE, decision.outcome)
        self.assertEqual(ClaimLevel.EXPLORATORY, decision.permitted_level)

    def test_uncalibrated_probability_is_narrowed_and_labeled(self) -> None:
        decision = engine(ClaimLevel.EXPLORATORY)._evaluate_context(
            make_claim(ClaimLevel.EXPLORATORY),
            context(calibrated_probability_claim=True, calibration_ref_present=False),
        )
        self.assertEqual(PolicyOutcome.NARROW, decision.outcome)
        self.assertIn("not calibrated real-world probability", decision.required_language[0])
