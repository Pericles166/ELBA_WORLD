from __future__ import annotations

import unittest

from elba_ehs.synthesis.dependency_invalidation import (
    ClaimDependency,
    ClaimDependencyStatus,
    DependencyEdge,
    DependencyGraph,
    DependencyRelation,
    ImpactDecision,
    Materiality,
    StalePolicy,
)

from .fixtures import NOW, ref


class DependencyStalenessTests(unittest.TestCase):
    def test_changed_evidence_marks_claim_stale_and_product_suspended_transitively(self) -> None:
        evidence = ref("evidence-item", "evidence-1")
        claim = ref("claim", "claim-1")
        product = ref("historiographical-product", "product-1")
        graph = DependencyGraph()
        graph.register(claim, classification="OFFICIAL_CLAIM", status="CURRENT")
        graph.register(product, classification="PUBLIC_PRODUCT", status="RELEASED")
        graph.add_edge(
            DependencyEdge(evidence, claim, DependencyRelation.EVIDENCE, Materiality.MATERIAL, StalePolicy.MARK_STALE, "support changed")
        )
        graph.add_edge(
            DependencyEdge(claim, product, DependencyRelation.UPSTREAM_CLAIM, Materiality.MATERIAL, StalePolicy.SUSPEND_IF_OFFICIAL, "published claim")
        )
        impacts = graph.propagate_change(evidence, reason_code="SOURCE_SUPERSEDED")
        self.assertEqual(2, len(impacts))
        self.assertEqual(ImpactDecision.STALE_PENDING_EVALUATION, impacts[0].decision)
        self.assertEqual(ImpactDecision.SUSPENDED, impacts[1].decision)
        self.assertEqual((evidence, claim, product), impacts[1].path)

    def test_nonmaterial_decision_does_not_propagate(self) -> None:
        source = ref("source", "source")
        claim = ref("claim", "claim")
        product = ref("product", "product")
        graph = DependencyGraph()
        graph.register(claim, classification="CLAIM", status="CURRENT")
        graph.register(product, classification="PUBLIC_PRODUCT", status="RELEASED")
        graph.add_edge(DependencyEdge(source, claim, DependencyRelation.EVIDENCE, Materiality.NONMATERIAL, StalePolicy.REQUIRE_MATERIALITY_DECISION, "format only"))
        graph.add_edge(DependencyEdge(claim, product, DependencyRelation.UPSTREAM_CLAIM, Materiality.MATERIAL, StalePolicy.SUSPEND_IF_OFFICIAL, "claim"))
        impacts = graph.propagate_change(source, reason_code="FORMAT_CHANGE")
        self.assertEqual(1, len(impacts))
        self.assertEqual(ImpactDecision.UNAFFECTED_WITH_MATERIALITY_DECISION, impacts[0].decision)

    def test_governed_claim_dependency_drives_the_exact_graph_edge(self) -> None:
        evidence = ref("evidence-item", "evidence-governed")
        claim = ref("claim", "claim-governed")
        declaration = ClaimDependency(
            claim_dependency_id="claim-dependency-governed",
            revision=1,
            claim_ref=claim,
            dependency_ref=evidence,
            dependency_kind=DependencyRelation.EVIDENCE,
            materiality=Materiality.MATERIAL,
            status=ClaimDependencyStatus.ACTIVE,
            provenance_refs=(ref("authority", "dependency-authority"),),
        )
        graph = DependencyGraph()
        graph.register(claim, classification="OFFICIAL_CLAIM", status="CURRENT")
        graph.add_claim_dependency(declaration)

        edge = graph.forward_edges(evidence)
        self.assertEqual(1, len(edge))
        self.assertEqual(claim, edge[0].dependent_ref)
        self.assertEqual(DependencyRelation.EVIDENCE, edge[0].relation)
        impact = graph.propagate_change(
            evidence,
            reason_code="SOURCE_SUPERSEDED",
            recorded_at=NOW,
        )[0]
        self.assertEqual((evidence, claim), impact.path)
        self.assertEqual(NOW, impact.recorded_at)

    def test_fixed_change_time_produces_identical_impact_evidence(self) -> None:
        evidence = ref("evidence-item", "evidence-deterministic")
        claim = ref("claim", "claim-deterministic")
        product = ref("historiographical-product", "product-deterministic")
        change_ref = ref("dependency-change", "change-deterministic")

        def build_graph() -> DependencyGraph:
            graph = DependencyGraph()
            graph.register(claim, classification="OFFICIAL_CLAIM", status="CURRENT")
            graph.register(product, classification="PUBLIC_PRODUCT", status="RELEASED")
            graph.add_edge(
                DependencyEdge(
                    evidence,
                    claim,
                    DependencyRelation.EVIDENCE,
                    Materiality.MATERIAL,
                    StalePolicy.MARK_STALE,
                    "exact evidence dependency",
                )
            )
            graph.add_edge(
                DependencyEdge(
                    claim,
                    product,
                    DependencyRelation.UPSTREAM_CLAIM,
                    Materiality.MATERIAL,
                    StalePolicy.SUSPEND_IF_OFFICIAL,
                    "exact upstream claim dependency",
                )
            )
            return graph

        first = build_graph().propagate_change(
            evidence,
            reason_code="SOURCE_SUPERSEDED",
            change_ref=change_ref,
            recorded_at=NOW,
        )
        second = build_graph().propagate_change(
            evidence,
            reason_code="SOURCE_SUPERSEDED",
            change_ref=change_ref,
            recorded_at=NOW,
        )
        self.assertEqual(first, second)
        self.assertEqual(tuple(item.ref for item in first), tuple(item.ref for item in second))
        self.assertEqual({NOW}, {item.recorded_at for item in first})
