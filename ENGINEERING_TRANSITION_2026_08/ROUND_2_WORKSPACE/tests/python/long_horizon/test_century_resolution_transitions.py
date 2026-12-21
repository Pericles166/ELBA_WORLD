from __future__ import annotations

import pytest

from elba_world_runtime.identity import HistoricalInstant
from elba_world_runtime.resolution import (
    InformationLossEntry,
    ResolutionEngine,
    ResolutionProfile,
    ResolutionVector,
)


pytestmark = pytest.mark.long_horizon


def _vector(actor: int) -> ResolutionVector:
    return ResolutionVector(1, 1, actor, 1, 1, 1, 1, 1)


def test_century_resolution_transitions_preserve_floor_ceiling_and_loss_history():
    start = HistoricalInstant.parse("1800-01-01T00:00:00")
    profile = ResolutionProfile(
        "profile",
        "urn:elba:entity:region",
        _vector(2),
        _vector(2),
        _vector(0),
        {"actor": {"archive_ref": "archive:actor-detail"}},
        365,
        0.75,
        0.25,
        frozenset({"identity", "lineage", "conservation"}),
        10.0,
        True,
        start.normalized_ordinal,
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
    for index, year in enumerate((1820, 1840, 1860, 1880, 1900), start=1):
        target = _vector(1 if profile.current.actor == 2 else 2)
        at = HistoricalInstant.parse(f"{year:04d}-01-01T00:00:00")
        profile, transition = engine.evaluate(
            profile,
            target,
            trigger_score=0.0 if target.actor == 1 else 1.0,
            at=at,
            transition_id=f"resolution-{index}",
            loss_ledger=loss if target.actor == 1 else (),
        )
        transitions.append(transition)

    assert [item.transition_type for item in transitions] == ["DEMOTE", "PROMOTE", "DEMOTE", "PROMOTE", "DEMOTE"]
    assert all(item.preserved_invariants == profile.retained_invariants for item in transitions)
    assert profile.current.within(profile.evidence_ceiling)
    assert profile.current.dominates(profile.causal_floor)
    assert sum(entry.loss_weight for item in transitions for entry in item.loss_ledger) == 3.0
