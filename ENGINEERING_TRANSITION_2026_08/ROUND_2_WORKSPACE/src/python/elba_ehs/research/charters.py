from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from ..core import EHSValidationError, ObjectRef, require_nonempty


class ClaimCeiling(str, Enum):
    EXPLORATORY = "EXPLORATORY"
    OFFICIAL_NONPUBLIC = "OFFICIAL_NONPUBLIC"
    OFFICIAL_PUBLIC = "OFFICIAL_PUBLIC"


@dataclass(frozen=True, slots=True)
class ResearchCharter:
    charter_id: str
    revision: int
    subject: str
    lane: str
    temporal_scope: str
    spatial_scope: str
    entity_refs: tuple[ObjectRef, ...]
    canonical_anchor_ref: ObjectRef | None
    world_cutoff: datetime
    evidence_cutoff: datetime
    allowed_evidence_classes: tuple[str, ...]
    excluded_source_refs: tuple[ObjectRef, ...]
    privileged_source_refs: tuple[ObjectRef, ...]
    question_types: tuple[str, ...]
    claim_ceiling: ClaimCeiling
    uncertainty_semantics: str
    intended_use: str
    permitted_language: tuple[str, ...]
    harm_policy_ref: ObjectRef | None
    sensitivity_policy: str
    resource_budget: int
    review_profile_ref: ObjectRef
    publication_permitted: bool
    authority_ref: ObjectRef
    dependency_refs: tuple[ObjectRef, ...]
    expires_at: datetime

    def __post_init__(self) -> None:
        for name in (
            "charter_id",
            "subject",
            "lane",
            "temporal_scope",
            "spatial_scope",
            "uncertainty_semantics",
            "intended_use",
            "sensitivity_policy",
        ):
            require_nonempty(getattr(self, name), name)
        if self.revision < 1:
            raise EHSValidationError("EHS_INVALID_REVISION", "charter revision must be >= 1")
        if self.world_cutoff.tzinfo is None or self.evidence_cutoff.tzinfo is None or self.expires_at.tzinfo is None:
            raise EHSValidationError("EHS_NAIVE_TIME", "charter clocks must be timezone-aware")
        if self.resource_budget <= 0:
            raise EHSValidationError("EHS_INVALID_BUDGET", "resource budget must be positive")
        if self.claim_ceiling is ClaimCeiling.OFFICIAL_PUBLIC and not self.publication_permitted:
            raise EHSValidationError(
                "EHS_CHARTER_CEILING_CONFLICT", "public claim ceiling requires publication permission in charter"
            )
