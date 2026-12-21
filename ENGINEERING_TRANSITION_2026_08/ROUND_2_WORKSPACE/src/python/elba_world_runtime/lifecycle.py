"""Atomic entity lifecycle transitions and continuity allocation."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Mapping

from .entity_store import EntityRecord, EntityStore
from .identity import HistoricalInstant, TypedRef, system_instant
from .lineage import ContinuityItem, LineageAllocation, LineageEdge, LineageGraph
from .state import ValidInterval

LIFECYCLE_TYPES = frozenset({"FORM", "ACTIVATE", "TRANSFORM", "SPLIT", "MERGE", "ANNEX", "DISSOLVE", "SECEDE", "SUCCEED", "TRANSFER_TERRITORY", "GAIN_AGENCY", "LOSE_AGENCY", "CHANGE_REPRESENTATION"})


@dataclass(frozen=True)
class LifecycleEvent:
    lifecycle_event_id: str
    event_type: str
    effective_time: HistoricalInstant
    recorded_time: str
    source_entity_ids: tuple[str, ...]
    target_entity_ids: tuple[str, ...]
    continuity_items: tuple[ContinuityItem, ...]
    allocations: tuple[LineageAllocation, ...]
    causal_process_refs: tuple[TypedRef, ...] = ()
    evidence_refs: tuple[TypedRef, ...] = ()
    provenance_refs: tuple[TypedRef, ...] = ()

    def __post_init__(self) -> None:
        if self.event_type not in LIFECYCLE_TYPES:
            raise ValueError("unsupported lifecycle type")
        if not self.provenance_refs:
            raise ValueError("lifecycle events require provenance")
        if not self.lifecycle_event_id:
            raise ValueError("lifecycle event identity is required")
        if len(set(self.source_entity_ids)) != len(self.source_entity_ids):
            raise ValueError("lifecycle source identities must be unique")
        if len(set(self.target_entity_ids)) != len(self.target_entity_ids):
            raise ValueError("lifecycle target identities must be unique")
        system_instant(self.recorded_time)


@dataclass(frozen=True)
class LifecycleResult:
    store: EntityStore
    lineage: LineageGraph
    event: LifecycleEvent


class LifecycleEngine:
    """Validates a complete transition before constructing any successor state."""

    def apply(self, store: EntityStore, lineage: LineageGraph, event: LifecycleEvent, targets: Mapping[str, EntityRecord] | None = None) -> LifecycleResult:
        targets = dict(targets or {})
        source_ids, target_ids = set(event.source_entity_ids), set(event.target_entity_ids)
        if source_ids - set(store.entities):
            raise ValueError("lifecycle source does not exist")
        if set(targets) - target_ids:
            raise ValueError("supplied target record is not declared by the event")
        if any(target_id not in store.entities and target_id not in targets for target_id in target_ids):
            raise ValueError("all new target records must be supplied")
        self._validate_shape(event, source_ids, target_ids)
        for source_id in source_ids:
            if not store.entities[source_id].valid_interval.contains(event.effective_time):
                raise ValueError("lifecycle source is not active at effective time")
        allocation_by_item = {item.item_id: item for item in event.allocations}
        if len(allocation_by_item) != len(event.allocations) or set(allocation_by_item) != {item.item_id for item in event.continuity_items}:
            raise ValueError("EW-LIFE-422-INCOMPLETE_ALLOCATION")
        for item in event.continuity_items:
            if item.source_entity_id not in source_ids:
                raise ValueError("continuity item belongs to an undeclared source")
            allocation_by_item[item.item_id].validate(item, target_ids)

        # Work on detached dictionaries; no observable object changes until all checks pass.
        entities = dict(store.entities)
        relations = dict(store.relations)
        for target_id, target in targets.items():
            if target.entity_id != target_id:
                raise ValueError("target record identity mismatch")
            if target_id in entities:
                if event.event_type not in {"TRANSFORM", "GAIN_AGENCY", "LOSE_AGENCY", "CHANGE_REPRESENTATION"}:
                    raise ValueError("target entity ID already exists")
                if not target.valid_interval.contains(event.effective_time):
                    raise ValueError("revised target is not valid at effective time")
            elif target.valid_interval.start != event.effective_time:
                raise ValueError("new entity must begin exactly at formation time")
            entities[target_id] = target

        terminal = event.event_type in {"SPLIT", "MERGE", "ANNEX", "DISSOLVE", "SUCCEED"} or (
            event.event_type == "TRANSFORM" and source_ids != target_ids
        )
        if terminal:
            for source_id in source_ids:
                prior = entities[source_id]
                status = "DISSOLVED" if event.event_type == "DISSOLVE" else "ABSORBED"
                entities[source_id] = replace(prior, valid_interval=ValidInterval(prior.valid_interval.start, event.effective_time), lifecycle_status=status, successor_ids=tuple(sorted(set(prior.successor_ids) | target_ids)))
            for relation_id, relation_record in tuple(relations.items()):
                if (
                    (relation_record.source_id in source_ids or relation_record.target_id in source_ids)
                    and relation_record.valid_interval.contains(event.effective_time)
                ):
                    relations[relation_id] = replace(
                        relation_record,
                        valid_interval=ValidInterval(
                            relation_record.valid_interval.start,
                            event.effective_time,
                        ),
                    )
        elif event.event_type == "ACTIVATE":
            for target_id in target_ids or source_ids:
                entities[target_id] = replace(entities[target_id], lifecycle_status="ACTIVE")
        elif event.event_type == "TRANSFORM":
            for target_id in target_ids:
                entities[target_id] = replace(entities[target_id], lifecycle_status="ACTIVE")

        if event.event_type == "GAIN_AGENCY":
            for entity_id in target_ids:
                if len(entities[entity_id].agency_episode_ids) <= len(store.entities[entity_id].agency_episode_ids):
                    raise ValueError("GAIN_AGENCY requires an added agency episode binding")
        elif event.event_type == "LOSE_AGENCY":
            for entity_id in target_ids:
                if len(entities[entity_id].agency_episode_ids) >= len(store.entities[entity_id].agency_episode_ids):
                    raise ValueError("LOSE_AGENCY requires a removed agency episode binding")
        elif event.event_type == "CHANGE_REPRESENTATION":
            for entity_id in target_ids:
                if entities[entity_id].representation_ids == store.entities[entity_id].representation_ids:
                    raise ValueError("CHANGE_REPRESENTATION requires a revised representation binding")

        new_lineage = lineage
        if event.event_type in {"TRANSFORM", "SPLIT", "MERGE", "ANNEX", "SECEDE", "SUCCEED"}:
            relation = event.event_type.lower()
            for source_id in sorted(source_ids):
                for target_id in sorted(target_ids):
                    new_lineage = new_lineage.append(LineageEdge(source_id, target_id, event.lifecycle_event_id, relation, event.effective_time.normalized_ordinal))
                    target = entities[target_id]
                    if source_id != target_id:
                        entities[target_id] = replace(target, predecessor_ids=tuple(sorted(set(target.predecessor_ids) | {source_id})))
        return LifecycleResult(EntityStore(store.kind_registry, entities, relations), new_lineage, event)

    @staticmethod
    def _validate_shape(event: LifecycleEvent, source_ids: set[str], target_ids: set[str]) -> None:
        if event.event_type == "FORM" and (source_ids or not target_ids):
            raise ValueError("FORM requires new targets and no sources")
        if event.event_type == "SPLIT" and (len(source_ids) != 1 or len(target_ids) < 2):
            raise ValueError("SPLIT requires one source and at least two targets")
        if event.event_type == "MERGE" and (len(source_ids) < 2 or len(target_ids) != 1):
            raise ValueError("MERGE requires at least two sources and one target")
        if event.event_type == "DISSOLVE" and (not source_ids or target_ids):
            raise ValueError("DISSOLVE requires sources and no targets")
        if event.event_type in {"ANNEX", "SECEDE", "SUCCEED", "TRANSFORM"} and (not source_ids or not target_ids):
            raise ValueError(f"{event.event_type} requires source and target identities")
        if event.event_type in {"ACTIVATE", "TRANSFER_TERRITORY"} and not (source_ids or target_ids):
            raise ValueError(f"{event.event_type} requires affected entities")
        if event.event_type in {"GAIN_AGENCY", "LOSE_AGENCY", "CHANGE_REPRESENTATION"}:
            if not source_ids or source_ids != target_ids:
                raise ValueError(f"{event.event_type} requires identity-preserving source/target bindings")
