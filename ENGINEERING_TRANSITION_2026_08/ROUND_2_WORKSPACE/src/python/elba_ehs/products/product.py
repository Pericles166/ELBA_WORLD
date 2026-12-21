from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from ..core import EHSValidationError, ObjectRef, require_nonempty


class ProductStatus(str, Enum):
    DRAFT = "DRAFT"
    REVIEW_READY = "REVIEW_READY"
    COMPLETED = "COMPLETED"
    PUBLICATION_CANDIDATE = "PUBLICATION_CANDIDATE"
    RELEASED = "RELEASED"
    SUSPENDED = "SUSPENDED"
    SUPERSEDED = "SUPERSEDED"
    STALE_PENDING_REVIEW = "STALE_PENDING_REVIEW"


@dataclass(frozen=True, slots=True)
class HistoriographicalProduct:
    product_id: str
    revision: int
    charter_ref: ObjectRef
    question_refs: tuple[ObjectRef, ...]
    claim_refs: tuple[ObjectRef, ...]
    synthesis_ref: ObjectRef
    citation_refs: tuple[ObjectRef, ...]
    author_refs: tuple[ObjectRef, ...]
    editor_refs: tuple[ObjectRef, ...]
    agent_run_refs: tuple[ObjectRef, ...]
    historiographical_approach: str
    intended_audience: str
    intended_use: str
    language_tier: str
    uncertainty: str
    limitations: tuple[str, ...]
    review_submission_ref: ObjectRef
    review_report_refs: tuple[ObjectRef, ...]
    adjudication_ref: ObjectRef
    harm_representation_refs: tuple[ObjectRef, ...]
    harm_review_refs: tuple[ObjectRef, ...]
    dependency_refs: tuple[ObjectRef, ...]
    rendering_artifact_refs: tuple[ObjectRef, ...]
    status: ProductStatus
    publication_decision_ref: ObjectRef | None
    canon_relation_ref: ObjectRef | None

    def __post_init__(self) -> None:
        for name in (
            "product_id",
            "historiographical_approach",
            "intended_audience",
            "intended_use",
            "language_tier",
            "uncertainty",
        ):
            require_nonempty(getattr(self, name), name)
        if self.revision < 1:
            raise EHSValidationError("EHS_INVALID_REVISION", "product revision must be >= 1")
        if not self.claim_refs or not self.citation_refs:
            raise EHSValidationError("EHS_PRODUCT_BINDING_REQUIRED", "product requires claims and citations")
        if self.status is ProductStatus.RELEASED and self.publication_decision_ref is None:
            raise EHSValidationError("EHS_PUBLICATION_DECISION_REQUIRED", "released product requires external decision")
