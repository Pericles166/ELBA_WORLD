from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from ..core import EHSValidationError, ObjectRef, require_nonempty


class ClaimType(str, Enum):
    DESCRIPTIVE = "DESCRIPTIVE"
    CAUSAL = "CAUSAL"
    COMPARATIVE = "COMPARATIVE"
    INTERPRETIVE = "INTERPRETIVE"
    COUNTERFACTUAL = "COUNTERFACTUAL"
    METHODOLOGICAL = "METHODOLOGICAL"


class ClaimLevel(str, Enum):
    EXPLORATORY = "EXPLORATORY"
    OFFICIAL_NONPUBLIC = "OFFICIAL_NONPUBLIC"
    OFFICIAL_PUBLIC = "OFFICIAL_PUBLIC"


class ClaimStatus(str, Enum):
    DRAFT = "DRAFT"
    READY_FOR_REVIEW = "READY_FOR_REVIEW"
    UNDER_REVIEW = "UNDER_REVIEW"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    ABSTAINED = "ABSTAINED"
    STALE_PENDING_REVIEW = "STALE_PENDING_REVIEW"
    SUPERSEDED = "SUPERSEDED"


@dataclass(frozen=True, slots=True)
class Claim:
    claim_id: str
    revision: int
    question_ref: ObjectRef
    claim_text: str
    claim_type: ClaimType
    claim_level: ClaimLevel
    lane: str
    scope: str
    historical_horizon: str
    knowledge_cutoff: str
    asserted_by: str
    support_link_refs: tuple[ObjectRef, ...]
    opposition_link_refs: tuple[ObjectRef, ...]
    rival_claim_refs: tuple[ObjectRef, ...]
    uncertainty_statement: str
    uncertainty_kind: str
    confidence_basis: str
    language_ceiling: str
    intended_use: str
    qualification_refs: tuple[ObjectRef, ...]
    dependency_refs: tuple[ObjectRef, ...]
    limitations: tuple[str, ...]
    status: ClaimStatus
    submission_ref: ObjectRef | None = None
    review_disposition_refs: tuple[ObjectRef, ...] = ()
    agent_run_ref: ObjectRef | None = None

    def __post_init__(self) -> None:
        for name in (
            "claim_id",
            "claim_text",
            "lane",
            "scope",
            "historical_horizon",
            "knowledge_cutoff",
            "asserted_by",
            "uncertainty_statement",
            "uncertainty_kind",
            "confidence_basis",
            "language_ceiling",
            "intended_use",
        ):
            require_nonempty(getattr(self, name), name)
        if self.revision < 1:
            raise EHSValidationError("EHS_INVALID_REVISION", "claim revision must be >= 1")
        if self.claim_level is not ClaimLevel.EXPLORATORY and not self.support_link_refs:
            raise EHSValidationError("EHS_OFFICIAL_CLAIM_NO_SUPPORT", "official claim requires content-bound support")
