"""First-class events, effects, structures, and causal dependency graphs."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Mapping

from .canonical_json import canonical_sha256
from .identity import HistoricalInstant, TypedRef
from .state import ValidInterval


def _validate_identifiers(values: tuple[str, ...], label: str) -> None:
    if any(not value for value in values) or len(values) != len(set(values)):
        raise ValueError(f"{label} identities must be nonempty and unique")


def _validate_numeric_or_mapping(value: float | Mapping[str, object], label: str) -> None:
    if isinstance(value, bool):
        raise ValueError(f"{label} cannot be boolean")
    if isinstance(value, (int, float)):
        if not math.isfinite(float(value)):
            raise ValueError(f"{label} must be finite")
        return
    canonical_sha256(value)


@dataclass(frozen=True)
class CausalEffect:
    effect_id: str
    source_id: str
    target_selector: str
    mechanism_id: str
    domain: str
    effective_interval: ValidInterval
    direction: str
    magnitude: float | Mapping[str, object]
    lag_days: float = 0.0
    scale: str = "LOCAL"
    precondition_ids: tuple[str, ...] = ()
    mediator_ids: tuple[str, ...] = ()
    conservation_account_id: str | None = None
    unmodeled_residual: float | None = None
    uncertainty_refs: tuple[TypedRef, ...] = ()
    observation_consequence_ids: tuple[str, ...] = ()
    provenance_refs: tuple[TypedRef, ...] = ()

    def __post_init__(self):
        if not all((self.effect_id, self.source_id, self.target_selector, self.mechanism_id, self.domain, self.direction, self.scale)):
            raise ValueError("causal effect identity and semantics are required")
        if not math.isfinite(self.lag_days) or self.lag_days < 0:
            raise ValueError("causal lag cannot be negative")
        _validate_numeric_or_mapping(self.magnitude, "causal magnitude")
        for identifiers, label in (
            (self.precondition_ids, "precondition"),
            (self.mediator_ids, "mediator"),
            (self.observation_consequence_ids, "observation consequence"),
        ):
            _validate_identifiers(identifiers, label)
        if self.unmodeled_residual is not None and not math.isfinite(self.unmodeled_residual):
            raise ValueError("unmodeled residual must be finite")
        if self.unmodeled_residual is not None and not self.uncertainty_refs:
            raise ValueError("unmodeled residual requires explicit uncertainty")


@dataclass(frozen=True)
class CausalEvent:
    event_id: str
    event_type: str
    occurrence: ValidInterval
    participant_ids: tuple[str, ...]
    effects: tuple[CausalEffect, ...]
    process_ids: tuple[str, ...] = ()
    uncertainty_refs: tuple[TypedRef, ...] = ()
    provenance_refs: tuple[TypedRef, ...] = ()

    def __post_init__(self) -> None:
        if not self.event_id or not self.event_type:
            raise ValueError("causal event identity and type are required")
        _validate_identifiers(self.participant_ids, "participant")
        _validate_identifiers(self.process_ids, "process")
        effect_ids = tuple(effect.effect_id for effect in self.effects)
        _validate_identifiers(effect_ids, "effect")


@dataclass(frozen=True)
class Structure:
    structure_id: str
    constraint_selectors: tuple[str, ...]
    capacity_selectors: tuple[str, ...]
    topology_refs: tuple[TypedRef, ...]
    distribution_refs: tuple[TypedRef, ...]
    valid_interval: ValidInterval

    def __post_init__(self) -> None:
        if not self.structure_id:
            raise ValueError("structure identity is required")
        _validate_identifiers(self.constraint_selectors, "constraint selector")
        _validate_identifiers(self.capacity_selectors, "capacity selector")


@dataclass(frozen=True)
class CausalEdge:
    edge_id: str
    source_id: str
    target_id: str
    mechanism_id: str
    lag_days: float
    strength: float | Mapping[str, object]
    uncertainty_refs: tuple[TypedRef, ...] = ()

    def __post_init__(self) -> None:
        if not all((self.edge_id, self.source_id, self.target_id, self.mechanism_id)):
            raise ValueError("causal edge identity and endpoints are required")
        if not math.isfinite(self.lag_days) or self.lag_days < 0:
            raise ValueError("causal edge lag must be finite and nonnegative")
        _validate_numeric_or_mapping(self.strength, "causal strength")


@dataclass(frozen=True)
class CausalGraph:
    edges: tuple[CausalEdge, ...] = ()

    def __post_init__(self) -> None:
        edge_ids = tuple(edge.edge_id for edge in self.edges)
        _validate_identifiers(edge_ids, "causal edge")

    def causes_of(self, target_id: str) -> tuple[CausalEdge, ...]:
        return tuple(sorted((edge for edge in self.edges if edge.target_id == target_id), key=lambda edge: edge.edge_id))

    def effects_of(self, source_id: str) -> tuple[CausalEdge, ...]:
        return tuple(sorted((edge for edge in self.edges if edge.source_id == source_id), key=lambda edge: edge.edge_id))
