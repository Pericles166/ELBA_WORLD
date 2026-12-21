from __future__ import annotations

import pytest

from elba_world_runtime.entity_store import EntityKindRegistry, EntityRecord, EntityStore
from elba_world_runtime.identity import HistoricalInstant, TypedRef
from elba_world_runtime.lifecycle import LifecycleEngine, LifecycleEvent
from elba_world_runtime.lineage import AllocationDisposition, ContinuityItem, LineageAllocation, LineageGraph
from elba_world_runtime.state import ValidInterval


pytestmark = pytest.mark.long_horizon


def _ref(name: str) -> TypedRef:
    return TypedRef("object", "0" * 64, f"urn:test:{name}", f"urn:test:{name}:rev1")


def _entity(entity_id: str, start: str) -> EntityRecord:
    return EntityRecord(
        entity_id,
        "state",
        "v3",
        ValidInterval(HistoricalInstant.parse(start)),
        "ACTIVE",
        provenance_refs=(_ref("provenance"),),
    )


def test_century_entity_ecology_retains_identity_and_balanced_lineage():
    engine = LifecycleEngine()
    store = EntityStore(EntityKindRegistry(), {"root": _entity("root", "1800-01-01T00:00:00")}, {})
    lineage = LineageGraph()

    split_time = HistoricalInstant.parse("1850-01-01T00:00:00")
    split_item = ContinuityItem("root-population", "population", "root", 100.0, "share")
    split = LifecycleEvent(
        "event-split-1850",
        "SPLIT",
        split_time,
        "2026-08-25T00:00:00Z",
        ("root",),
        ("east", "west"),
        (split_item,),
        (LineageAllocation("root-population", AllocationDisposition.DIVIDED, {"east": 45.0, "west": 55.0}),),
        provenance_refs=(_ref("split-provenance"),),
    )
    result = engine.apply(
        store,
        lineage,
        split,
        {
            "east": _entity("east", "1850-01-01T00:00:00"),
            "west": _entity("west", "1850-01-01T00:00:00"),
        },
    )

    merge_time = HistoricalInstant.parse("1900-01-01T00:00:00")
    merge_items = (
        ContinuityItem("east-rights", "rights", "east", 1.0, "share"),
        ContinuityItem("west-rights", "rights", "west", 1.0, "share"),
    )
    merge = LifecycleEvent(
        "event-merge-1900",
        "MERGE",
        merge_time,
        "2026-08-25T00:00:00Z",
        ("east", "west"),
        ("successor",),
        merge_items,
        (
            LineageAllocation("east-rights", AllocationDisposition.INHERITED, {"successor": 1.0}),
            LineageAllocation("west-rights", AllocationDisposition.INHERITED, {"successor": 1.0}),
        ),
        provenance_refs=(_ref("merge-provenance"),),
    )
    result = engine.apply(
        result.store,
        result.lineage,
        merge,
        {"successor": _entity("successor", "1900-01-01T00:00:00")},
    )

    assert set(result.store.entities) == {"root", "east", "west", "successor"}
    assert result.store.entities["root"].valid_interval.end == split_time
    assert result.store.entities["east"].valid_interval.end == merge_time
    assert result.store.entities["west"].valid_interval.end == merge_time
    assert result.lineage.predecessors("successor") == ("east", "west")
    assert result.store.active_entities(merge_time)[0].entity_id == "successor"
    result.lineage.validate_acyclic()
