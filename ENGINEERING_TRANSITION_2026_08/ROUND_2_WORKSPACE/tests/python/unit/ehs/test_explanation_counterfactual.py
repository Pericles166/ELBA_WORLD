from __future__ import annotations

from dataclasses import FrozenInstanceError
import unittest

from elba_ehs.claims.counterfactuals import CounterfactualComparison
from elba_ehs.claims.explanations import CausalExplanation
from elba_ehs.core import EHSValidationError
from elba_ehs.research.hypotheses import Hypothesis, HypothesisStatus

from .fixtures import ref


class ExplanationCounterfactualTests(unittest.TestCase):
    def test_hypothesis_retains_alternatives_falsifiers_and_unresolved_evidence(self) -> None:
        value = Hypothesis(
            "hypothesis-1",
            1,
            ref("research-charter", "charter-1"),
            ref("research-question", "question-1"),
            "Institutional constraint altered the policy response.",
            (ref("hypothesis", "alternative-1"),),
            ("newly dated cabinet record",),
            ("policy predates institutional constraint",),
            None,
            (),
            (ref("evidence-item", "missing-expected"),),
            (ref("evidence-item", "support"),),
            (ref("evidence-item", "opposition"),),
            "prior not quantified",
            HypothesisStatus.ACTIVE,
        )
        self.assertTrue(value.alternative_refs)
        self.assertTrue(value.falsifiers)
        self.assertTrue(value.unresolved_evidence_refs)

    def test_explanation_and_comparison_preserve_rivals_models_and_branches(self) -> None:
        explanation = CausalExplanation(
            "explanation-1",
            1,
            (ref("claim", "claim-1"),),
            (ref("causal-event", "cause-1"),),
            "institutional mediation",
            "international and domestic constraint",
            (ref("institution", "mediator"),),
            (ref("causal-event", "cause-1"), ref("causal-event", "effect-1")),
            (ref("evidence-item", "counter"),),
            (ref("causal-explanation", "rival"),),
            (ref("causal-model", "model-v3"),),
            (ref("world-trace", "trace-1"),),
            "robust only under named parameter range",
            ("model evidence is not automatic historical truth",),
            "EXPLORATORY",
        )
        comparison = CounterfactualComparison(
            "comparison-1",
            1,
            ref("branch", "factual"),
            ref("checkpoint", "anchor"),
            ref("branch", "intervention"),
            ref("intervention", "minimal"),
            ("same baseline", "same exogenous inputs"),
            (ref("model", "model-v3"),),
            "named outcome differs within sensitivity interval",
            (ref("ensemble", "sensitivity"),),
            "1890 Europe with global boundary inputs",
            ("not a real-world probability",),
            ("model comparison only",),
        )
        self.assertTrue(explanation.rival_explanation_refs)
        self.assertNotEqual(comparison.factual_branch_ref, comparison.intervention_branch_ref)
        with self.assertRaises(FrozenInstanceError):
            comparison.outcome_contrast = "overwrite"  # type: ignore[misc]

    def test_comparison_cannot_overwrite_factual_branch(self) -> None:
        branch = ref("branch", "same")
        with self.assertRaisesRegex(EHSValidationError, "EHS_COUNTERFACTUAL_BRANCH_COLLISION"):
            CounterfactualComparison(
                "comparison-bad",
                1,
                branch,
                ref("checkpoint", "anchor"),
                branch,
                ref("intervention", "minimal"),
                ("same baseline",),
                (ref("model", "model-v3"),),
                "contrast",
                (),
                "scope",
                (),
                (),
            )
