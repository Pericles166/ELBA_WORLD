from __future__ import annotations

from dataclasses import dataclass

from ..lifecycle import LifecycleEngine, LifecycleEvent, LifecycleResult
from ..lineage import LineageGraph
from ..entity_store import EntityRecord, EntityStore


@dataclass(frozen=True)
class EntityLifecycleFederate:
    component_id: str = "v3.entity-lifecycle"

    def transition(self, store: EntityStore, lineage: LineageGraph, event: LifecycleEvent, targets: dict[str, EntityRecord]) -> LifecycleResult:
        return LifecycleEngine().apply(store, lineage, event, targets)
