"""Bindings to canonical world Observation objects and EHS admission records.

Observation is owned by the world/source boundary.  EHS stores only this
content-bound view and an independent admission decision; it does not redefine
or mutate the canonical Observation.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from ..core import EHSValidationError, ObjectRef, require_nonempty, require_sha256


@dataclass(frozen=True, slots=True)
class ObservationBinding:
    observation_ref: ObjectRef
    source_ref: ObjectRef
    access_event_ref: ObjectRef
    observer_id: str
    observation_time: datetime
    world_valid_time_scope: str
    information_cutoff: datetime
    method: str
    extraction_output_sha256: str
    uncertainty: str
    provenance_refs: tuple[ObjectRef, ...]

    def __post_init__(self) -> None:
        require_nonempty(self.observer_id, "observer_id")
        require_nonempty(self.world_valid_time_scope, "world_valid_time_scope")
        require_nonempty(self.method, "method")
        require_nonempty(self.uncertainty, "uncertainty")
        require_sha256(self.extraction_output_sha256, "extraction_output_sha256")
        if self.observation_time.tzinfo is None or self.information_cutoff.tzinfo is None:
            raise EHSValidationError("EHS_NAIVE_TIME", "observation clocks must be timezone-aware")


class AdmissionDecision(str, Enum):
    ADMIT = "ADMIT"
    REJECT = "REJECT"
    LIMITED = "LIMITED"


@dataclass(frozen=True, slots=True)
class EvidenceAdmission:
    admission_id: str
    revision: int
    observation_refs: tuple[ObjectRef, ...]
    source_refs: tuple[ObjectRef, ...]
    charter_ref: ObjectRef
    research_scope: str
    admissibility_rule_ids: tuple[str, ...]
    decision: AdmissionDecision
    reason_codes: tuple[str, ...]
    evidence_ceiling: str
    limitations: tuple[str, ...]
    deciding_principal_id: str
    authority_ref: ObjectRef
    permission_snapshot_ref: ObjectRef
    effective_at: datetime
    signed_receipt_ref: ObjectRef

    def __post_init__(self) -> None:
        require_nonempty(self.admission_id, "admission_id")
        require_nonempty(self.research_scope, "research_scope")
        require_nonempty(self.evidence_ceiling, "evidence_ceiling")
        require_nonempty(self.deciding_principal_id, "deciding_principal_id")
        if self.revision < 1:
            raise EHSValidationError("EHS_INVALID_REVISION", "admission revision must be >= 1")
        if not self.observation_refs and not self.source_refs:
            raise EHSValidationError("EHS_ADMISSION_INPUT_REQUIRED", "admission requires observation or source")
        if not self.admissibility_rule_ids:
            raise EHSValidationError("EHS_ADMISSION_RULE_REQUIRED", "admission requires a named rule")
        if not self.reason_codes:
            raise EHSValidationError("EHS_ADMISSION_REASON_REQUIRED", "admission requires machine reasons")
        if self.decision is AdmissionDecision.LIMITED and not self.limitations:
            raise EHSValidationError("EHS_ADMISSION_LIMIT_REQUIRED", "limited admission requires limitations")
        if self.effective_at.tzinfo is None:
            raise EHSValidationError("EHS_NAIVE_TIME", "effective_at must be timezone-aware")
