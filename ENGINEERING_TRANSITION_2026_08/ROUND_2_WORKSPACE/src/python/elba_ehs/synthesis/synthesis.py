from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from ..core import EHSValidationError, ObjectRef, require_nonempty


class SynthesisStatus(str, Enum):
    DRAFT = "DRAFT"
    READY_FOR_REVIEW = "READY_FOR_REVIEW"
    ACCEPTED = "ACCEPTED"
    REVISION_REQUIRED = "REVISION_REQUIRED"
    STALE_PENDING_REVIEW = "STALE_PENDING_REVIEW"
    SUPERSEDED = "SUPERSEDED"


@dataclass(frozen=True, slots=True)
class Synthesis:
    synthesis_id: str
    revision: int
    charter_ref: ObjectRef
    question_refs: tuple[ObjectRef, ...]
    accepted_claim_refs: tuple[ObjectRef, ...]
    contested_claim_refs: tuple[ObjectRef, ...]
    evidence_refs: tuple[ObjectRef, ...]
    method: str
    unresolved_disagreements: tuple[str, ...]
    limitations: tuple[str, ...]
    producing_principal_id: str
    producing_agent_run_ref: ObjectRef | None
    dependency_refs: tuple[ObjectRef, ...]
    review_disposition_refs: tuple[ObjectRef, ...]
    status: SynthesisStatus

    def __post_init__(self) -> None:
        for name in ("synthesis_id", "method", "producing_principal_id"):
            require_nonempty(getattr(self, name), name)
        if self.revision < 1:
            raise EHSValidationError("EHS_INVALID_REVISION", "synthesis revision must be >= 1")
        if not self.accepted_claim_refs and not self.contested_claim_refs:
            raise EHSValidationError("EHS_EMPTY_SYNTHESIS", "synthesis requires accepted or contested claims")
        contested_ids = set(self.accepted_claim_refs) & set(self.contested_claim_refs)
        if contested_ids:
            raise EHSValidationError("EHS_SYNTHESIS_CLAIM_CONFLICT", "claim cannot be accepted and contested")
