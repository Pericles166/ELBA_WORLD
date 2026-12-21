from __future__ import annotations

import pytest

from elba_world_runtime.baseline import BaselineBinding
from elba_world_runtime.entity_store import EntityKindRegistry, EntityRecord, EntityStore
from elba_world_runtime.identity import HistoricalInstant, TypedRef
from elba_world_runtime.lifecycle import LifecycleEngine, LifecycleEvent
from elba_world_runtime.lineage import (
    AllocationDisposition,
    ContinuityItem,
    LineageAllocation,
    LineageGraph,
)
from elba_world_runtime.state import FactStatus, StateFact, ValidInterval, WorldState


ZERO = "0" * 64


def _ref(name: str, digest: str = ZERO) -> TypedRef:
    return TypedRef("object", digest, f"urn:test:{name}", f"urn:test:{name}:rev1")


def _instant(value: str) -> HistoricalInstant:
    return HistoricalInstant.parse(value)


def _entity(entity_id: str, start: str) -> EntityRecord:
    return EntityRecord(
        entity_id,
        "state",
        "v3",
        ValidInterval(_instant(start)),
        "ACTIVE",
        provenance_refs=(_ref("provenance"),),
    )


def test_baseline_hash_binding() -> None:
    first = _ref("runtime", "1" * 64)
    second = _ref("schemas", "2" * 64)
    binding = BaselineBinding.bind(
        "urn:elba:v3:baseline:test",
        "3.0.0",
        "CANDIDATE",
        (first, second),
        permitted_uses=("NONOFFICIAL_CONFORMANCE",),
        prohibited_claims=("OFFICIAL", "CANON"),
    )

    binding.verify((second, first))
    assert len(binding.identity_hash) == 64
    changed = _ref("schemas", "3" * 64)
    with pytest.raises(ValueError, match="EW-HASH-422-CONTENT_MISMATCH"):
        binding.verify((first, changed))
    assert binding.identity_hash != BaselineBinding.bind(
        binding.baseline_id,
        binding.baseline_version,
        binding.status,
        (first, changed),
    ).identity_hash
    with pytest.raises(ValueError, match="duplicate baseline artifact binding"):
        BaselineBinding.bind("duplicate", "3.0.0", "CANDIDATE", (first, first))


def test_temporal_and_transaction_interval_conflicts() -> None:
    start = _instant("1891-01-01T00:00:00")
    middle = _instant("1891-02-01T00:00:00")
    end = _instant("1891-03-01T00:00:00")
    with pytest.raises(ValueError, match="interval end precedes start"):
        ValidInterval(end, start)

    first = StateFact(
        "fact-1",
        "entity-1",
        "population",
        100,
        ValidInterval(start, end),
        "2026-08-25T00:00:00Z",
    )
    conflicting = StateFact(
        "fact-2",
        "entity-1",
        "population",
        200,
        ValidInterval(middle),
        "2026-08-25T00:00:01+00:00",
    )
    world = WorldState(
        "world",
        "3.0.0",
        "baseline",
        "branch",
        "NONOFFICIAL",
        start,
        "2026-08-25T00:00:00Z",
        _ref("canon-anchor"),
        frozenset({"entity-1"}),
        (first,),
    )
    with pytest.raises(ValueError, match="overlapping incompatible fact interval"):
        world.append_fact(conflicting)

    contested = StateFact(
        "fact-3",
        "entity-1",
        "population",
        200,
        ValidInterval(middle),
        "2026-08-25T00:00:02Z",
        status=FactStatus.CONTESTED,
    )
    assert world.append_fact(contested).facts[-1].status is FactStatus.CONTESTED

    with pytest.raises(ValueError, match="timezone-aware"):
        StateFact("fact-4", "entity-1", "population", 1, ValidInterval(start), "2026-08-25")
    with pytest.raises(ValueError, match="timezone-aware"):
        StateFact(
            "fact-5",
            "entity-1",
            "population",
            1,
            ValidInterval(start),
            "2026-08-25T00:00:00Z",
            transaction_end="2026-08-26",
        )
    with pytest.raises(ValueError, match="transaction interval end precedes start"):
        StateFact(
            "fact-6",
            "entity-1",
            "population",
            1,
            ValidInterval(start),
            "2026-08-25T00:00:01Z",
            transaction_end="2026-08-25T00:00:00Z",
        )


def test_long_horizon_entity_ecology_10y_50y_100y() -> None:
    engine = LifecycleEngine()
    store = EntityStore(EntityKindRegistry(), {"root": _entity("root", "1800-01-01T00:00:00")}, {})
    lineage = LineageGraph()

    split_item = ContinuityItem("population-root", "population", "root", 100.0, "share")
    split = LifecycleEvent(
        "split-at-10-years",
        "SPLIT",
        _instant("1810-01-01T00:00:00"),
        "2026-08-25T00:00:00Z",
        ("root",),
        ("east", "west"),
        (split_item,),
        (LineageAllocation("population-root", AllocationDisposition.DIVIDED, {"east": 40.0, "west": 60.0}),),
        provenance_refs=(_ref("split"),),
    )
    result = engine.apply(
        store,
        lineage,
        split,
        {
            "east": _entity("east", "1810-01-01T00:00:00"),
            "west": _entity("west", "1810-01-01T00:00:00"),
        },
    )
    assert {item.entity_id for item in result.store.active_entities(_instant("1810-01-01T00:00:00"))} == {"east", "west"}

    merge_items = (
        ContinuityItem("east-rights", "rights", "east", 1.0, "share"),
        ContinuityItem("west-rights", "rights", "west", 1.0, "share"),
    )
    merge = LifecycleEvent(
        "merge-at-50-years",
        "MERGE",
        _instant("1850-01-01T00:00:00"),
        "2026-08-25T00:00:00Z",
        ("east", "west"),
        ("mid-century",),
        merge_items,
        (
            LineageAllocation("east-rights", AllocationDisposition.INHERITED, {"mid-century": 1.0}),
            LineageAllocation("west-rights", AllocationDisposition.INHERITED, {"mid-century": 1.0}),
        ),
        provenance_refs=(_ref("merge"),),
    )
    result = engine.apply(
        result.store,
        result.lineage,
        merge,
        {"mid-century": _entity("mid-century", "1850-01-01T00:00:00")},
    )
    assert tuple(item.entity_id for item in result.store.active_entities(_instant("1850-01-01T00:00:00"))) == ("mid-century",)

    dissolution_item = ContinuityItem("mid-century-office", "office", "mid-century", 1.0, "count")
    dissolution = LifecycleEvent(
        "dissolve-at-100-years",
        "DISSOLVE",
        _instant("1900-01-01T00:00:00"),
        "2026-08-25T00:00:00Z",
        ("mid-century",),
        (),
        (dissolution_item,),
        (LineageAllocation("mid-century-office", AllocationDisposition.TERMINATED, {}),),
        provenance_refs=(_ref("dissolution"),),
    )
    result = engine.apply(result.store, result.lineage, dissolution)
    assert result.store.active_entities(_instant("1900-01-01T00:00:00")) == ()
    assert set(result.store.entities) == {"root", "east", "west", "mid-century"}
    assert result.store.entities["root"].valid_interval.end == _instant("1810-01-01T00:00:00")
    assert result.store.entities["east"].valid_interval.end == _instant("1850-01-01T00:00:00")
    assert result.store.entities["mid-century"].valid_interval.end == _instant("1900-01-01T00:00:00")
    assert result.lineage.predecessors("mid-century") == ("east", "west")
    result.lineage.validate_acyclic()
