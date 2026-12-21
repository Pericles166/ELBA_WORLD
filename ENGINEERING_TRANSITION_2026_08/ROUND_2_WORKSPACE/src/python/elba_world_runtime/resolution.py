"""Target-local dynamic resolution with ceilings, hysteresis, and loss ledgers."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Mapping

from .identity import HistoricalInstant

DIMENSIONS = ("temporal", "spatial", "actor", "institutional", "material", "informational", "causal", "observational")


@dataclass(frozen=True)
class ResolutionVector:
    temporal: int
    spatial: int
    actor: int
    institutional: int
    material: int
    informational: int
    causal: int
    observational: int

    def __post_init__(self):
        if any(getattr(self, name) < 0 for name in DIMENSIONS):
            raise ValueError("resolution ranks cannot be negative")

    def within(self, ceiling: "ResolutionVector") -> bool:
        return all(getattr(self, name) <= getattr(ceiling, name) for name in DIMENSIONS)

    def dominates(self, other: "ResolutionVector") -> bool:
        return all(getattr(self, name) >= getattr(other, name) for name in DIMENSIONS)

    def changed_dimensions(self, other: "ResolutionVector") -> tuple[str, ...]:
        return tuple(name for name in DIMENSIONS if getattr(self, name) != getattr(other, name))


@dataclass(frozen=True)
class ResolutionProfile:
    profile_id: str
    target_id: str
    current: ResolutionVector
    evidence_ceiling: ResolutionVector
    causal_floor: ResolutionVector
    latent_backing: Mapping[str, object]
    minimum_dwell_days: int
    promotion_threshold: float
    demotion_threshold: float
    retained_invariants: frozenset[str]
    information_loss_budget: float
    reversible: bool
    last_transition_ordinal: int

    def __post_init__(self):
        if self.demotion_threshold >= self.promotion_threshold:
            raise ValueError("hysteresis requires distinct demotion < promotion thresholds")
        if not self.current.within(self.evidence_ceiling):
            raise ValueError("EW-RES-422-EVIDENCE_CEILING")
        if not self.current.dominates(self.causal_floor):
            raise ValueError("current resolution is below causal floor")


@dataclass(frozen=True)
class InformationLossEntry:
    field: str
    treatment: str
    preserved_statistic: object
    uncertainty_change: str
    affected_claims: tuple[str, ...]
    archive_ref: str | None
    reversible: bool
    loss_weight: float


@dataclass(frozen=True)
class ResolutionTransition:
    transition_id: str
    target_id: str
    from_vector: ResolutionVector
    to_vector: ResolutionVector
    transition_type: str
    effective_time: HistoricalInstant
    loss_ledger: tuple[InformationLossEntry, ...]
    epistemic_realization: Mapping[str, object] | None
    preserved_invariants: frozenset[str]


class ResolutionEngine:
    def evaluate(self, profile: ResolutionProfile, requested: ResolutionVector, *, trigger_score: float, at: HistoricalInstant, transition_id: str, loss_ledger: tuple[InformationLossEntry, ...] = (), epistemic_realization: Mapping[str, object] | None = None) -> tuple[ResolutionProfile, ResolutionTransition]:
        if at.normalized_ordinal - profile.last_transition_ordinal < profile.minimum_dwell_days:
            raise ValueError("resolution minimum dwell not satisfied")
        promotion = requested.dominates(profile.current) and requested != profile.current
        demotion = profile.current.dominates(requested) and requested != profile.current
        if not promotion and not demotion:
            raise ValueError("mixed or empty resolution transition")
        if promotion:
            if trigger_score < profile.promotion_threshold:
                raise ValueError("promotion threshold not met")
            if not requested.within(profile.evidence_ceiling):
                raise ValueError("EW-RES-422-EVIDENCE_CEILING")
            missing = [name for name in requested.changed_dimensions(profile.current) if name not in profile.latent_backing]
            if missing and epistemic_realization is None:
                raise ValueError("promotion requires retained latent state or explicit epistemic realization")
            kind = "PROMOTE"
        else:
            if trigger_score > profile.demotion_threshold:
                raise ValueError("demotion threshold not met")
            if not requested.dominates(profile.causal_floor):
                raise ValueError("demotion would violate causal floor")
            loss = sum(entry.loss_weight for entry in loss_ledger)
            if loss > profile.information_loss_budget:
                raise ValueError("EW-RES-422-LOSS_BUDGET_EXCEEDED")
            changed = set(requested.changed_dimensions(profile.current))
            if not changed <= {entry.field for entry in loss_ledger}:
                raise ValueError("demotion loss ledger is incomplete")
            if profile.reversible and any(entry.archive_ref is None for entry in loss_ledger):
                raise ValueError("reversible demotion requires archived detail")
            kind = "DEMOTE"
        transition = ResolutionTransition(transition_id, profile.target_id, profile.current, requested, kind, at, loss_ledger, epistemic_realization, profile.retained_invariants)
        successor = replace(profile, current=requested, last_transition_ordinal=at.normalized_ordinal)
        return successor, transition
