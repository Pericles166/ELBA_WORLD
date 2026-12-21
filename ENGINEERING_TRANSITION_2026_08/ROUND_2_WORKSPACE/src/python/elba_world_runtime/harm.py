"""Accountable, non-gamified harm processes and responsibility assertions."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from .identity import TypedRef
from .state import ValidInterval

RESPONSIBILITY_TYPES = frozenset({"DIRECT", "ORDERED", "ENABLED", "PARTICIPATED", "BENEFITED", "FAILED_DUTY", "CONTESTED", "UNKNOWN"})


@dataclass(frozen=True)
class ResponsibilityAssertion:
    assertion_id: str
    entity_ref: TypedRef
    responsibility_type: str
    perspective_ref: TypedRef
    valid_interval: ValidInterval
    confidence: float
    evidence_refs: tuple[TypedRef, ...]
    opposition_refs: tuple[TypedRef, ...] = ()

    def __post_init__(self):
        if self.responsibility_type not in RESPONSIBILITY_TYPES:
            raise ValueError("invalid responsibility type")
        if not 0 <= self.confidence <= 1:
            raise ValueError("confidence outside [0,1]")


@dataclass(frozen=True)
class HarmProcess:
    harm_process_id: str
    harm_type: str
    event_or_process_refs: tuple[TypedRef, ...]
    affected_population_refs: tuple[TypedRef, ...]
    responsible_assertions: tuple[ResponsibilityAssertion, ...]
    valid_interval: ValidInterval
    dimensions: Mapping[str, object]
    uncertainty_refs: tuple[TypedRef, ...]
    source_refs: tuple[TypedRef, ...]
    source_silence_or_suppression_refs: tuple[TypedRef, ...]
    memory_and_aftereffect_refs: tuple[TypedRef, ...]
    claim_restrictions: tuple[str, ...]
    accountable_owner_ref: TypedRef
    review_profile_ref: TypedRef

    def __post_init__(self):
        if not self.affected_population_refs:
            raise ValueError("harm process must preserve affected persons/populations")


def aggregate_harm(processes: tuple[HarmProcess, ...]) -> dict[str, object]:
    affected = {(ref.object_id, ref.revision_id, ref.sha256) for process in processes for ref in process.affected_population_refs}
    contested = tuple(sorted(a.assertion_id for p in processes for a in p.responsible_assertions if a.responsibility_type in {"CONTESTED", "UNKNOWN"}))
    return {"process_count": len(processes), "affected_population_bindings": tuple(sorted(affected)), "contested_responsibility_assertions": contested, "scoring_or_reward": None}
