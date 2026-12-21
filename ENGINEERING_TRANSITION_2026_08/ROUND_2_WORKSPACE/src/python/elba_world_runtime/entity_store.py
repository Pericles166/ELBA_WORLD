"""Dynamic entity identity, kind registration, and time-valid relations."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from types import MappingProxyType
from typing import Iterable, Mapping

from .assertions import SemanticAssertion
from .identity import TypedRef
from .state import ValidInterval

BUILTIN_ENTITY_KINDS = frozenset({
    "person", "office", "institution", "organization", "faction", "movement",
    "government", "regime", "polity", "state", "empire", "dependency", "colony",
    "territory", "spatial-unit", "population-community", "ethnic-community",
    "national-community", "language-community", "religious-community", "class-estate",
    "diaspora", "treaty", "commitment", "network", "process", "infrastructure-system",
    "material-system", "aggregate-external-system", "sovereignty-claim",
})


@dataclass(frozen=True)
class EntityKindDefinition:
    kind: str
    schema_epoch: str
    definition: str
    registration_authority_ref: TypedRef


class EntityKindRegistry:
    def __init__(self, definitions: Iterable[EntityKindDefinition] = ()):
        self._definitions: dict[str, EntityKindDefinition] = {item.kind: item for item in definitions}

    def register(self, definition: EntityKindDefinition) -> None:
        prior = self._definitions.get(definition.kind)
        if prior and prior != definition:
            raise ValueError("entity kind IDs are immutable")
        self._definitions[definition.kind] = definition

    def supports(self, kind: str) -> bool:
        return kind in BUILTIN_ENTITY_KINDS or kind in self._definitions


@dataclass(frozen=True)
class EntityRecord:
    entity_id: str
    entity_kind: str
    schema_epoch: str
    valid_interval: ValidInterval
    lifecycle_status: str
    name_assertions: tuple[SemanticAssertion, ...] = ()
    category_assertions: tuple[SemanticAssertion, ...] = ()
    predecessor_ids: tuple[str, ...] = ()
    successor_ids: tuple[str, ...] = ()
    representation_ids: tuple[str, ...] = ()
    membership_ids: tuple[str, ...] = ()
    containment_ids: tuple[str, ...] = ()
    spatial_extent_ids: tuple[str, ...] = ()
    agency_episode_ids: tuple[str, ...] = ()
    memory_id: str | None = None
    resolution_profile_id: str = "urn:elba:resolution:default"
    uncertainty_refs: tuple[TypedRef, ...] = ()
    evidence_refs: tuple[TypedRef, ...] = ()
    provenance_refs: tuple[TypedRef, ...] = ()

    def __post_init__(self) -> None:
        if self.lifecycle_status not in {"LATENT", "FORMING", "ACTIVE", "TRANSFORMING", "DISSOLVED", "ABSORBED", "UNKNOWN"}:
            raise ValueError("invalid lifecycle status")
        if not self.provenance_refs:
            raise ValueError("entities require provenance")


@dataclass(frozen=True)
class RelationRecord:
    relation_id: str
    relation_type: str
    source_id: str
    target_id: str
    valid_interval: ValidInterval
    directionality: str = "DIRECTED"
    status: str = "ASSERTED"
    perspective_id: str | None = None
    uncertainty_refs: tuple[TypedRef, ...] = ()
    evidence_refs: tuple[TypedRef, ...] = ()
    provenance_refs: tuple[TypedRef, ...] = ()

    def __post_init__(self) -> None:
        if self.directionality not in {"DIRECTED", "SYMMETRIC"}:
            raise ValueError("invalid relation directionality")


@dataclass(frozen=True)
class EntityStore:
    kind_registry: EntityKindRegistry
    entities: Mapping[str, EntityRecord] = field(default_factory=dict)
    relations: Mapping[str, RelationRecord] = field(default_factory=dict)

    def __post_init__(self) -> None:
        entities, relations = dict(self.entities), dict(self.relations)
        for key, entity in entities.items():
            if key != entity.entity_id:
                raise ValueError("entity map key mismatch")
            if not self.kind_registry.supports(entity.entity_kind):
                raise ValueError(f"unregistered entity kind: {entity.entity_kind}")
        for key, relation in relations.items():
            if key != relation.relation_id:
                raise ValueError("relation map key mismatch")
            if relation.source_id not in entities or relation.target_id not in entities:
                raise ValueError("relation endpoint is unresolved")
        object.__setattr__(self, "entities", MappingProxyType(entities))
        object.__setattr__(self, "relations", MappingProxyType(relations))

    def add_entity(self, entity: EntityRecord) -> "EntityStore":
        if entity.entity_id in self.entities:
            raise ValueError("immutable entity ID already exists")
        entities = dict(self.entities); entities[entity.entity_id] = entity
        return EntityStore(self.kind_registry, entities, self.relations)

    def revise_entity(self, entity: EntityRecord) -> "EntityStore":
        if entity.entity_id not in self.entities:
            raise KeyError(entity.entity_id)
        entities = dict(self.entities); entities[entity.entity_id] = entity
        return EntityStore(self.kind_registry, entities, self.relations)

    def add_relation(self, relation: RelationRecord) -> "EntityStore":
        if relation.relation_id in self.relations:
            raise ValueError("immutable relation ID already exists")
        relations = dict(self.relations); relations[relation.relation_id] = relation
        return EntityStore(self.kind_registry, self.entities, relations)

    def active_entities(self, instant) -> tuple[EntityRecord, ...]:
        return tuple(sorted((e for e in self.entities.values() if e.valid_interval.contains(instant) and e.lifecycle_status in {"ACTIVE", "TRANSFORMING"}), key=lambda e: e.entity_id))
