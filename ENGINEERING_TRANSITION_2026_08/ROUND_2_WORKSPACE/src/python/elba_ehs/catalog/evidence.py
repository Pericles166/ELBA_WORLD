from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from ..core import EHSValidationError, ObjectRef, require_nonempty, require_sha256
from .observations import AdmissionDecision, EvidenceAdmission


class SelectorKind(str, Enum):
    TEXT_SPAN = "TEXT_SPAN"
    PAGE_RANGE = "PAGE_RANGE"
    JSON_POINTER = "JSON_POINTER"
    TIME_RANGE = "TIME_RANGE"
    MEDIA_REGION = "MEDIA_REGION"


@dataclass(frozen=True, slots=True)
class ContentSelector:
    kind: SelectorKind
    value: str

    def __post_init__(self) -> None:
        require_nonempty(self.value, "selector.value")


@dataclass(frozen=True, slots=True)
class EvidenceItem:
    evidence_id: str
    revision: int
    admission_ref: ObjectRef
    observation_ref: ObjectRef | None
    source_ref: ObjectRef
    source_content_sha256: str
    selector: ContentSelector
    transformation_trail: tuple[str, ...]
    relevance_assertion: str
    reliability_assessment: str
    limitations: tuple[str, ...]
    applicable_time: str
    applicable_scope: str
    uncertainty: str
    custody_refs: tuple[ObjectRef, ...]

    def __post_init__(self) -> None:
        require_nonempty(self.evidence_id, "evidence_id")
        require_sha256(self.source_content_sha256, "source_content_sha256")
        for name in (
            "relevance_assertion",
            "reliability_assessment",
            "applicable_time",
            "applicable_scope",
            "uncertainty",
        ):
            require_nonempty(getattr(self, name), name)
        if self.revision < 1:
            raise EHSValidationError("EHS_INVALID_REVISION", "evidence revision must be >= 1")

    def validate_against(self, admission: EvidenceAdmission, admission_ref: ObjectRef) -> None:
        if self.admission_ref != admission_ref:
            raise EHSValidationError("EHS_ADMISSION_REF_MISMATCH", "evidence does not bind supplied admission")
        if admission.decision is AdmissionDecision.REJECT:
            raise EHSValidationError("EHS_EVIDENCE_REJECTED", "rejected material cannot become EvidenceItem")
        if self.source_ref not in admission.source_refs:
            raise EHSValidationError("EHS_SOURCE_OUTSIDE_ADMISSION", "source is not in admission")
        if self.observation_ref is not None and self.observation_ref not in admission.observation_refs:
            raise EHSValidationError("EHS_OBSERVATION_OUTSIDE_ADMISSION", "observation is not in admission")
