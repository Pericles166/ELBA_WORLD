from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from ..core import ObjectRef, require_nonempty


class FindingCategory(str, Enum):
    EVIDENCE_ERROR = "EVIDENCE_ERROR"
    UNSUPPORTED_INFERENCE = "UNSUPPORTED_INFERENCE"
    SCOPE_LEAKAGE = "SCOPE_LEAKAGE"
    CAUSAL_OVERCLAIM = "CAUSAL_OVERCLAIM"
    UNCERTAINTY_FAILURE = "UNCERTAINTY_FAILURE"
    PROVENANCE_FAILURE = "PROVENANCE_FAILURE"
    HARM_REPRESENTATION_RISK = "HARM_REPRESENTATION_RISK"
    OTHER = "OTHER"


class ReviewSeverity(str, Enum):
    BLOCKING = "BLOCKING"
    MATERIAL = "MATERIAL"
    ADVISORY = "ADVISORY"


@dataclass(frozen=True, slots=True)
class ReviewFinding:
    finding_id: str
    claim_ref: ObjectRef | None
    category: FindingCategory
    severity: ReviewSeverity
    rationale: str
    evidence_refs: tuple[ObjectRef, ...]
    dissent: str | None = None

    def __post_init__(self) -> None:
        require_nonempty(self.finding_id, "finding_id")
        require_nonempty(self.rationale, "rationale")
        if self.category is FindingCategory.OTHER and not self.rationale.strip():
            raise ValueError("OTHER finding requires documented rationale")
