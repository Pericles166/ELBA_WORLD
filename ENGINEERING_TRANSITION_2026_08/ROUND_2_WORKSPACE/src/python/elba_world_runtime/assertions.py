"""Time-valid, perspective-aware semantic and predicate assertions."""

from __future__ import annotations

from dataclasses import dataclass

from .identity import TypedRef
from .state import ValidInterval


@dataclass(frozen=True)
class SemanticAssertion:
    assertion_id: str
    term_id: str
    vocabulary_id: str
    vocabulary_revision: str
    asserting_perspective_id: str
    actor_self_description: bool
    valid_interval: ValidInterval
    transaction_time: str
    confidence: float
    uncertainty_refs: tuple[TypedRef, ...] = ()
    contested_by_refs: tuple[TypedRef, ...] = ()
    evidence_refs: tuple[TypedRef, ...] = ()
    provenance_refs: tuple[TypedRef, ...] = ()

    def __post_init__(self) -> None:
        if not 0 <= self.confidence <= 1:
            raise ValueError("confidence must be in [0, 1]")
        if not self.provenance_refs:
            raise ValueError("semantic assertions require provenance")


@dataclass(frozen=True)
class PredicateAssertion:
    predicate: str
    expected_value: object
    subject_id: str
    valid_interval: ValidInterval
    perspective_id: str | None = None
