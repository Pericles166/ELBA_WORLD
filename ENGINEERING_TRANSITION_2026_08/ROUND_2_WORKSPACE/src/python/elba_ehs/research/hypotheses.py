from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from ..core import EHSValidationError, ObjectRef, require_nonempty


class HypothesisStatus(str, Enum):
    DRAFT = "DRAFT"
    ACTIVE = "ACTIVE"
    WEAKENED = "WEAKENED"
    SUPPORTED = "SUPPORTED"
    FALSIFIED = "FALSIFIED"
    UNRESOLVED = "UNRESOLVED"


@dataclass(frozen=True, slots=True)
class Hypothesis:
    hypothesis_id: str
    revision: int
    charter_ref: ObjectRef
    question_ref: ObjectRef
    proposition: str
    alternative_refs: tuple[ObjectRef, ...]
    discriminating_observations: tuple[str, ...]
    falsifiers: tuple[str, ...]
    justified_prior: str | None
    update_refs: tuple[ObjectRef, ...]
    unresolved_evidence_refs: tuple[ObjectRef, ...]
    supporting_refs: tuple[ObjectRef, ...]
    opposing_refs: tuple[ObjectRef, ...]
    uncertainty: str
    status: HypothesisStatus

    def __post_init__(self) -> None:
        require_nonempty(self.hypothesis_id, "hypothesis_id")
        require_nonempty(self.proposition, "proposition")
        require_nonempty(self.uncertainty, "uncertainty")
        if self.revision < 1:
            raise EHSValidationError("EHS_INVALID_REVISION", "hypothesis revision must be >= 1")
        if not self.falsifiers:
            raise EHSValidationError("EHS_HYPOTHESIS_FALSIFIER_REQUIRED", "hypothesis requires falsifiers")
