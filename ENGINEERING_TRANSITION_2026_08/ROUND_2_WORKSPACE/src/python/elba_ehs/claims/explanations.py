from __future__ import annotations

from dataclasses import dataclass

from ..core import EHSValidationError, ObjectRef, require_nonempty


@dataclass(frozen=True, slots=True)
class CausalExplanation:
    explanation_id: str
    revision: int
    claim_refs: tuple[ObjectRef, ...]
    cause_refs: tuple[ObjectRef, ...]
    mechanism: str
    context: str
    mediator_refs: tuple[ObjectRef, ...]
    temporal_ordering: tuple[ObjectRef, ...]
    counter_evidence_refs: tuple[ObjectRef, ...]
    rival_explanation_refs: tuple[ObjectRef, ...]
    causal_model_refs: tuple[ObjectRef, ...]
    trace_refs: tuple[ObjectRef, ...]
    sensitivity: str
    limitations: tuple[str, ...]
    claim_ceiling: str

    def __post_init__(self) -> None:
        for name in ("explanation_id", "mechanism", "context", "sensitivity", "claim_ceiling"):
            require_nonempty(getattr(self, name), name)
        if self.revision < 1:
            raise EHSValidationError("EHS_INVALID_REVISION", "explanation revision must be >= 1")
        if not self.claim_refs or not self.cause_refs:
            raise EHSValidationError("EHS_EXPLANATION_BINDING_REQUIRED", "explanation requires claims and causes")
        if not self.temporal_ordering:
            raise EHSValidationError("EHS_CAUSAL_ORDER_REQUIRED", "causal explanation requires temporal ordering")
