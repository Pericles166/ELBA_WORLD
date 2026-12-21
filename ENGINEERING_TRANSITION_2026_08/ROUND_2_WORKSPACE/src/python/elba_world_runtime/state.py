"""Immutable world facts and referentially closed world snapshots."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import datetime
from enum import Enum
from types import MappingProxyType
from typing import Any, Iterable, Mapping

from .canonical_json import canonical_sha256
from .identity import HistoricalInstant, TypedRef


class FactStatus(str, Enum):
    ASSERTED = "ASSERTED"
    DERIVED = "DERIVED"
    INHERITED = "INHERITED"
    LATENT = "LATENT"
    CONTESTED = "CONTESTED"
    UNKNOWN = "UNKNOWN"


class SpecialValue(str, Enum):
    ABSENT = "ABSENT"
    UNKNOWN = "UNKNOWN"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    NOT_OBSERVED = "NOT_OBSERVED"
    OMITTED_UNRESOLVED = "OMITTED_UNRESOLVED"


@dataclass(frozen=True)
class ValidInterval:
    start: HistoricalInstant
    end: HistoricalInstant | None = None

    def __post_init__(self) -> None:
        if self.end is not None and self.end < self.start:
            raise ValueError("interval end precedes start")

    def contains(self, instant: HistoricalInstant) -> bool:
        return self.start <= instant and (self.end is None or instant < self.end)

    def overlaps(self, other: "ValidInterval") -> bool:
        return (self.end is None or other.start < self.end) and (other.end is None or self.start < other.end)


@dataclass(frozen=True)
class StateFact:
    fact_id: str
    subject_id: str
    predicate: str
    value: Any
    valid_interval: ValidInterval
    transaction_start: str
    transaction_end: str | None = None
    status: FactStatus = FactStatus.ASSERTED
    perspective_id: str | None = None
    uncertainty_refs: tuple[TypedRef, ...] = ()
    evidence_refs: tuple[TypedRef, ...] = ()
    derivation_ref: TypedRef | None = None
    resolution_profile_id: str = "urn:elba:resolution:default"
    provenance_refs: tuple[TypedRef, ...] = ()

    def __post_init__(self) -> None:
        if self.value is None:
            raise ValueError("missing JSON is not a world value; use an explicit SpecialValue")
        if self.status is FactStatus.UNKNOWN and self.value != SpecialValue.UNKNOWN:
            raise ValueError("UNKNOWN facts carry the explicit UNKNOWN value")
        transaction_start = _transaction_instant(self.transaction_start, "transaction_start")
        if self.transaction_end is not None:
            transaction_end = _transaction_instant(self.transaction_end, "transaction_end")
            if transaction_end < transaction_start:
                raise ValueError("transaction interval end precedes start")


def _transaction_instant(value: str, field_name: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a timezone-aware ISO-8601 instant")
    normalized = value.strip()
    if normalized.endswith("Z"):
        normalized = normalized[:-1] + "+00:00"
    try:
        instant = datetime.fromisoformat(normalized)
    except ValueError as exc:
        raise ValueError(f"{field_name} must be a timezone-aware ISO-8601 instant") from exc
    if instant.tzinfo is None or instant.utcoffset() is None:
        raise ValueError(f"{field_name} must be a timezone-aware ISO-8601 instant")
    return instant


@dataclass(frozen=True)
class WorldState:
    world_id: str
    schema_version: str
    baseline_id: str
    branch_id: str
    lane: str
    valid_time: HistoricalInstant
    transaction_time: str
    foundational_canon_anchor_ref: TypedRef
    entity_ids: frozenset[str] = field(default_factory=frozenset)
    facts: tuple[StateFact, ...] = ()
    relations: tuple[Any, ...] = ()
    processes: tuple[Any, ...] = ()
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))
        if self.lane == "CANON" or self.lane == "EHS":
            raise ValueError("world runtime lane cannot be CANON or EHS")
        self.validate_referential_closure()

    def validate_referential_closure(self) -> None:
        for fact in self.facts:
            if fact.subject_id not in self.entity_ids:
                raise ValueError(f"unresolved fact subject: {fact.subject_id}")
        for relation in self.relations:
            for endpoint in (relation.source_id, relation.target_id):
                if endpoint not in self.entity_ids:
                    raise ValueError(f"unresolved relation endpoint: {endpoint}")

    def facts_for(self, subject_id: str, predicate: str, at: HistoricalInstant) -> tuple[StateFact, ...]:
        return tuple(f for f in self.facts if f.subject_id == subject_id and f.predicate == predicate and f.valid_interval.contains(at))

    def append_fact(self, fact: StateFact, *, allow_contested: bool = False) -> "WorldState":
        if fact.subject_id not in self.entity_ids:
            raise ValueError("fact subject is outside entity registry")
        conflicts = [f for f in self.facts if f.subject_id == fact.subject_id and f.predicate == fact.predicate and f.valid_interval.overlaps(fact.valid_interval) and f.value != fact.value]
        if conflicts and not allow_contested and fact.status is not FactStatus.CONTESTED:
            raise ValueError("overlapping incompatible fact interval")
        return replace(self, facts=self.facts + (fact,))

    def with_entities(self, entity_ids: Iterable[str]) -> "WorldState":
        return replace(self, entity_ids=frozenset(entity_ids))

    @property
    def content_hash(self) -> str:
        return canonical_sha256({
            "world_id": self.world_id,
            "schema_version": self.schema_version,
            "baseline_id": self.baseline_id,
            "branch_id": self.branch_id,
            "lane": self.lane,
            "valid_time": self.valid_time.to_dict(),
            "transaction_time": self.transaction_time,
            "foundational_canon_anchor_ref": self.foundational_canon_anchor_ref.to_dict(),
            "entity_ids": sorted(self.entity_ids),
            "facts": self.facts,
            "relations": self.relations,
            "processes": self.processes,
            "metadata": dict(self.metadata),
        })
