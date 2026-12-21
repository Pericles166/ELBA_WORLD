"""Persistent processes and delayed transition queues."""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import Mapping

from .canonical_json import canonical_sha256
from .identity import HistoricalInstant, TypedRef


@dataclass(frozen=True)
class ScheduledTransition:
    due_ordinal: int
    transition_id: str
    process_id: str
    component_id: str
    payload: Mapping[str, object]
    due_subday_fraction: float = 0.0

    def __post_init__(self) -> None:
        if self.due_ordinal <= 0 or not math.isfinite(self.due_subday_fraction) or not 0 <= self.due_subday_fraction < 1:
            raise ValueError("scheduled transition requires a valid exact due time")
        if not all((self.transition_id, self.process_id, self.component_id)):
            raise ValueError("scheduled transition identities are required")
        canonical_sha256(self.payload)

    @property
    def sort_key(self) -> tuple[int, float, str, str, str]:
        return (self.due_ordinal, self.due_subday_fraction, self.transition_id, self.process_id, self.component_id)


@dataclass(frozen=True)
class CausalProcess:
    process_id: str
    process_type: str
    owner_ids: tuple[str, ...]
    participant_ids: tuple[str, ...]
    target_ids: tuple[str, ...]
    start_time: HistoricalInstant
    state: Mapping[str, object]
    scheduled_transitions: tuple[ScheduledTransition, ...]
    termination_conditions: tuple[Mapping[str, object], ...] = ()
    feedback_ids: tuple[str, ...] = ()
    resource_account_ids: tuple[str, ...] = ()
    responsibility_refs: tuple[TypedRef, ...] = ()
    uncertainty_refs: tuple[TypedRef, ...] = ()
    active: bool = True

    def __post_init__(self) -> None:
        if not self.process_id or not self.process_type:
            raise ValueError("causal process identity and type are required")
        identity_groups = (self.owner_ids, self.participant_ids, self.target_ids, self.feedback_ids, self.resource_account_ids)
        if any(any(not identity for identity in group) or len(group) != len(set(group)) for group in identity_groups):
            raise ValueError("causal process identity sets must be nonempty-valued and unique")
        transition_ids = [item.transition_id for item in self.scheduled_transitions]
        if len(transition_ids) != len(set(transition_ids)):
            raise ValueError("duplicate scheduled transition identity")
        start_key = (self.start_time.normalized_ordinal, self.start_time.subday_fraction)
        for transition in self.scheduled_transitions:
            if transition.process_id != self.process_id:
                raise ValueError("scheduled transition process binding mismatch")
            if (transition.due_ordinal, transition.due_subday_fraction) < start_key:
                raise ValueError("scheduled transition predates its process")
        canonical_sha256(self.state)
        for condition in self.termination_conditions:
            canonical_sha256(condition)

    def due(self, at: HistoricalInstant) -> tuple[ScheduledTransition, ...]:
        cutoff = (at.normalized_ordinal, at.subday_fraction)
        return tuple(sorted(
            (item for item in self.scheduled_transitions if (item.due_ordinal, item.due_subday_fraction) <= cutoff),
            key=lambda item: item.sort_key,
        ))

    def acknowledge(self, transition_ids: set[str]) -> "CausalProcess":
        known = {item.transition_id for item in self.scheduled_transitions}
        if transition_ids - known:
            raise ValueError("cannot acknowledge an unknown scheduled transition")
        return replace(self, scheduled_transitions=tuple(item for item in self.scheduled_transitions if item.transition_id not in transition_ids))


@dataclass(frozen=True)
class ProcessQueue:
    processes: tuple[CausalProcess, ...] = ()

    def __post_init__(self) -> None:
        process_ids = [process.process_id for process in self.processes]
        transition_ids = [item.transition_id for process in self.processes for item in process.scheduled_transitions]
        if len(process_ids) != len(set(process_ids)):
            raise ValueError("duplicate process identity")
        if len(transition_ids) != len(set(transition_ids)):
            raise ValueError("duplicate transition identity across process queue")

    def due(self, at: HistoricalInstant) -> tuple[ScheduledTransition, ...]:
        return tuple(sorted(
            (item for process in self.processes if process.active for item in process.due(at)),
            key=lambda item: item.sort_key,
        ))

    def content(self) -> list[dict[str, object]]:
        return [
            {"process_id": p.process_id, "active": p.active, "state": dict(p.state), "scheduled": [dict(due_ordinal=t.due_ordinal, due_subday_fraction=t.due_subday_fraction, transition_id=t.transition_id, process_id=t.process_id, component_id=t.component_id, payload=dict(t.payload)) for t in sorted(p.scheduled_transitions, key=lambda item: item.sort_key)]}
            for p in sorted(self.processes, key=lambda item: item.process_id)
        ]
