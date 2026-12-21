from __future__ import annotations

import json
import hashlib
from datetime import datetime, timezone

import pytest

from elba_ehs.synthesis.dependency_invalidation import (
    DependencyEdge,
    DependencyGraph,
    DependencyRelation,
    ImpactDecision,
    Materiality,
    StalePolicy,
)
from elba_ehs.core import ObjectRef
from elba_world_runtime.agency import AgencyEpisode, BeliefState, office_succession
from elba_world_runtime.assertions import SemanticAssertion
from elba_world_runtime.canonical_json import canonical_bytes
from elba_world_runtime.identity import HistoricalInstant, TypedRef
from elba_world_runtime.lifecycle import LifecycleEngine, LifecycleEvent
from elba_world_runtime.lineage import LineageGraph
from elba_world_runtime.memory import MemoryState
from elba_world_runtime.processes import CausalProcess, ProcessQueue, ScheduledTransition
from elba_world_runtime.resolution import (
    InformationLossEntry,
    ResolutionEngine,
    ResolutionProfile,
    ResolutionVector,
)
from elba_world_runtime.semantics import SemanticMapping, SemanticVocabulary, VocabularyTerm
from elba_world_runtime.state import ValidInterval
from elba_world_runtime.storage.object_store import ContentAddressedStore
from tests.python.unit.world.helpers import entity, store


def _instant(value: str) -> HistoricalInstant:
    return HistoricalInstant.parse(value)


def _ref(name: str) -> TypedRef:
    return TypedRef("object", "0" * 64, f"urn:test:{name}", f"urn:test:{name}:rev1")


def _ehs_ref(kind: str, name: str) -> ObjectRef:
    return ObjectRef(kind, name, 1, hashlib.sha256(f"{kind}:{name}".encode("utf-8")).hexdigest())


def test_formation_succession_and_stale_product_at_10_50_101_year_horizons() -> None:
    observed_horizons = []
    for year in (1810, 1850, 1901):
        at = _instant(f"{year:04d}-01-01T00:00:00")
        entity_id = f"formed-{year}"
        formation = LifecycleEvent(
            f"formation-{year}",
            "FORM",
            at,
            "2026-08-30T00:00:00Z",
            (),
            (entity_id,),
            (),
            (),
            provenance_refs=(_ref(f"formation-provenance-{year}"),),
        )
        formed = LifecycleEngine().apply(
            store(),
            LineageGraph(),
            formation,
            {entity_id: entity(entity_id, status="FORMING", start=f"{year:04d}-01-01T00:00:00")},
        )
        assert formed.store.entities[entity_id].lifecycle_status == "FORMING"

        predecessor = AgencyEpisode(
            f"predecessor-{year}",
            f"holder-before-{year}",
            f"holder-before-{year}",
            ValidInterval(_instant("1800-01-01T00:00:00")),
            frozenset({"decide"}),
            {},
            BeliefState(f"belief-before-{year}", 1, {}),
            MemoryState(f"memory-before-{year}", f"holder-before-{year}", 1),
            {},
            ("wait",),
            "policy",
            "office:head",
        )
        successor = AgencyEpisode(
            f"successor-{year}",
            f"holder-after-{year}",
            f"holder-after-{year}",
            ValidInterval(at),
            frozenset({"decide"}),
            {},
            BeliefState(f"belief-after-{year}", 1, {}),
            MemoryState(f"memory-after-{year}", f"holder-after-{year}", 1),
            {},
            ("wait",),
            "policy",
            "office:head",
        )
        episodes = office_succession(
            {predecessor.agency_episode_id: predecessor},
            office_id="office:head",
            predecessor_episode_id=predecessor.agency_episode_id,
            successor=successor,
            at=at,
        )
        assert episodes[predecessor.agency_episode_id].valid_interval.end == at
        assert episodes[successor.agency_episode_id].active is True

        evidence = _ehs_ref("evidence-item", f"evidence-{year}")
        claim = _ehs_ref("claim", f"claim-{year}")
        product = _ehs_ref("historiographical-product", f"product-{year}")
        graph = DependencyGraph()
        graph.register(claim, classification="OFFICIAL_CLAIM", status="CURRENT")
        graph.register(product, classification="PUBLIC_PRODUCT", status="RELEASED")
        graph.add_edge(DependencyEdge(
            evidence, claim, DependencyRelation.EVIDENCE,
            Materiality.MATERIAL, StalePolicy.MARK_STALE, "horizon evidence changed",
        ))
        graph.add_edge(DependencyEdge(
            claim, product, DependencyRelation.UPSTREAM_CLAIM,
            Materiality.MATERIAL, StalePolicy.SUSPEND_IF_OFFICIAL, "horizon claim changed",
        ))
        impacts = graph.propagate_change(
            evidence,
            reason_code=f"SOURCE_SUPERSEDED_AT_{year}",
            recorded_at=datetime(year, 1, 1, tzinfo=timezone.utc),
        )
        assert impacts[-1].decision is ImpactDecision.SUSPENDED
        assert impacts[-1].path == (evidence, claim, product)
        observed_horizons.append(year - 1800)

    assert observed_horizons == [10, 50, 101]


def test_semantic_revisions_at_10_50_100_years_preserve_mapping_and_perspective() -> None:
    revision_1800 = SemanticVocabulary(
        "urn:test:vocabulary:social-order",
        "1800-v1",
        {"estate": VocabularyTerm("estate", "Estate", "A period-specific juridical order", True)},
    )
    revision_1850 = SemanticVocabulary(
        revision_1800.vocabulary_id,
        "1850-v2",
        {"class-category": VocabularyTerm("class-category", "Class category", "A model-side analytic category", False)},
        replaces_revision_id=revision_1800.revision_id,
    )
    revision_1900 = SemanticVocabulary(
        revision_1800.vocabulary_id,
        "1900-v3",
        {"social-position": VocabularyTerm("social-position", "Social position", "A revised analytic category", False)},
        replaces_revision_id=revision_1850.revision_id,
    )
    mapping_1850 = SemanticMapping(
        "mapping-1850",
        revision_1800.revision_id,
        revision_1850.revision_id,
        {"estate": ("class-category",)},
        "CONTESTED_PARTIAL",
        ("The actor self-description is not replaced by the later analyst category.",),
    )
    mapping_1900 = SemanticMapping(
        "mapping-1900",
        revision_1850.revision_id,
        revision_1900.revision_id,
        {"class-category": ("social-position",)},
        "COMPATIBLE_WITH_LIMITATIONS",
        ("Historical category boundaries remain time- and perspective-bound.",),
    )

    actor_assertion = SemanticAssertion(
        "assertion-at-10-years",
        "estate",
        revision_1800.vocabulary_id,
        revision_1800.revision_id,
        "urn:test:perspective:historical-actor",
        True,
        ValidInterval(_instant("1800-01-01T00:00:00"), _instant("1850-01-01T00:00:00")),
        "2026-08-25T00:00:00Z",
        0.8,
        provenance_refs=(_ref("actor-assertion"),),
    )
    model_assertion = SemanticAssertion(
        "assertion-at-50-years",
        "class-category",
        revision_1850.vocabulary_id,
        revision_1850.revision_id,
        "urn:test:perspective:model",
        False,
        ValidInterval(_instant("1850-01-01T00:00:00"), _instant("1900-01-01T00:00:00")),
        "2026-08-25T00:00:01Z",
        0.6,
        contested_by_refs=(_ref("opposition"),),
        provenance_refs=(_ref("model-assertion"),),
    )

    assert actor_assertion.valid_interval.contains(_instant("1810-01-01T00:00:00"))
    assert model_assertion.valid_interval.contains(_instant("1850-01-01T00:00:00"))
    assert mapping_1850.map_term("estate") == ("class-category",)
    assert mapping_1900.map_term(mapping_1850.map_term("estate")[0]) == ("social-position",)
    assert revision_1900.replaces_revision_id == revision_1850.revision_id
    assert revision_1850.replaces_revision_id == revision_1800.revision_id
    assert actor_assertion.actor_self_description is True
    assert model_assertion.actor_self_description is False
    assert model_assertion.contested_by_refs
    with pytest.raises(KeyError, match="unmapped semantic term"):
        mapping_1900.map_term("estate")


def test_process_persistence_at_10_50_100_years_preserves_delayed_transition_identity() -> None:
    start = _instant("1800-01-01T00:00:00")
    horizons = (1810, 1850, 1900)
    process = CausalProcess(
        "century-process",
        "institutional-path-dependence",
        ("institution",),
        ("population",),
        ("polity",),
        start,
        {"stage": "active", "origin_year": 1800},
        tuple(
            ScheduledTransition(
                _instant(f"{year:04d}-01-01T00:00:00").normalized_ordinal,
                f"transition-{year}",
                "century-process",
                "institutional-owner",
                {"horizon_year": year},
            )
            for year in horizons
        ),
    )
    queue = ProcessQueue((process,))
    observed = []
    for year in horizons:
        checkpoint_before = queue.content()
        assert json.loads(canonical_bytes(checkpoint_before)) == checkpoint_before
        due = queue.due(_instant(f"{year:04d}-01-01T00:00:00"))
        assert tuple(item.transition_id for item in due) == (f"transition-{year}",)
        observed.extend(item.transition_id for item in due)
        queue = ProcessQueue((queue.processes[0].acknowledge({due[0].transition_id}),))
    assert observed == ["transition-1810", "transition-1850", "transition-1900"]
    assert queue.due(_instant("1901-01-01T00:00:00")) == ()


def test_resolution_transitions_at_10_50_100_years_preserve_floor_ceiling_and_loss_debt() -> None:
    def vector(actor: int) -> ResolutionVector:
        return ResolutionVector(1, 1, actor, 1, 1, 1, 1, 1)

    profile = ResolutionProfile(
        "century-resolution",
        "urn:test:entity:region",
        vector(2),
        vector(2),
        vector(0),
        {"actor": {"archive_ref": "archive:actor-detail"}},
        365,
        0.75,
        0.25,
        frozenset({"identity", "lineage", "conservation"}),
        10.0,
        True,
        _instant("1800-01-01T00:00:00").normalized_ordinal,
    )
    loss = (
        InformationLossEntry(
            "actor",
            "aggregate",
            "actor-count",
            "uncertainty-widened",
            ("claim:actor-detail",),
            "archive:actor-detail",
            True,
            1.0,
        ),
    )
    engine = ResolutionEngine()
    transitions = []
    for year, target_actor in ((1810, 1), (1850, 2), (1900, 1)):
        profile, transition = engine.evaluate(
            profile,
            vector(target_actor),
            trigger_score=0.0 if target_actor == 1 else 1.0,
            at=_instant(f"{year:04d}-01-01T00:00:00"),
            transition_id=f"resolution-{year}",
            loss_ledger=loss if target_actor == 1 else (),
        )
        transitions.append(transition)
    assert [item.transition_id for item in transitions] == ["resolution-1810", "resolution-1850", "resolution-1900"]
    assert [item.transition_type for item in transitions] == ["DEMOTE", "PROMOTE", "DEMOTE"]
    assert all(item.preserved_invariants == profile.retained_invariants for item in transitions)
    assert profile.current.within(profile.evidence_ceiling)
    assert profile.current.dominates(profile.causal_floor)
    assert sum(entry.loss_weight for item in transitions for entry in item.loss_ledger) == 2.0


def test_archived_schema_objects_at_10_50_100_years_remain_readable_and_rollback_selects_parent(tmp_path) -> None:
    store = ContentAddressedStore(tmp_path / "archive")
    at_10 = {
        "archive_year": 1810,
        "schema_version": "1.0.0",
        "entity_ids": ["root"],
        "migration_lineage": [],
        "loss_debt": [],
    }
    digest_10 = store.put_json(at_10)
    explicit_loss_debt = [{
        "archive_ref": digest_10,
        "disposition": "AGGREGATED_WITH_SOURCE_RETAINED",
        "field": "actor_detail",
    }]
    at_50 = {
        "archive_year": 1850,
        "schema_version": "2.0.0",
        "entity_ids": ["east", "west"],
        "migration_lineage": [{"parent_sha256": digest_10, "rule": "v1-to-v2", "information_loss": explicit_loss_debt}],
        "loss_debt": explicit_loss_debt,
    }
    digest_50 = store.put_json(at_50)
    at_100 = {
        "archive_year": 1900,
        "schema_version": "3.0.0",
        "entity_ids": ["successor"],
        "migration_lineage": [{"parent_sha256": digest_50, "rule": "v2-to-v3", "information_loss": []}],
        "loss_debt": explicit_loss_debt,
    }
    digest_100 = store.put_json(at_100)

    decoded = {
        digest: json.loads(store.get_json_bytes(digest))
        for digest in (digest_10, digest_50, digest_100)
    }
    assert [decoded[digest]["archive_year"] for digest in (digest_10, digest_50, digest_100)] == [1810, 1850, 1900]
    assert decoded[digest_50]["migration_lineage"][0]["parent_sha256"] == digest_10
    assert decoded[digest_100]["migration_lineage"][0]["parent_sha256"] == digest_50
    assert decoded[digest_10]["loss_debt"] == []
    assert decoded[digest_50]["loss_debt"] == explicit_loss_debt
    assert decoded[digest_100]["loss_debt"] == explicit_loss_debt

    # Rollback selects an immutable predecessor identity.  It never performs a
    # reverse write and never replaces the current or historical object.
    rollback_selection = digest_50
    assert json.loads(store.get_json_bytes(rollback_selection))["schema_version"] == "2.0.0"
    assert store.put_json(at_50) == digest_50
    assert len(list((tmp_path / "archive" / "objects" / "sha256").rglob("*.json"))) == 3
