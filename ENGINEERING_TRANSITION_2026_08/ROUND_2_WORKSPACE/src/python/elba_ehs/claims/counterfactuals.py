from __future__ import annotations

from dataclasses import dataclass

from ..core import EHSValidationError, ObjectRef, require_nonempty


@dataclass(frozen=True, slots=True)
class CounterfactualComparison:
    comparison_id: str
    revision: int
    factual_branch_ref: ObjectRef
    factual_anchor_ref: ObjectRef
    intervention_branch_ref: ObjectRef
    minimal_intervention_ref: ObjectRef
    comparability_checks: tuple[str, ...]
    model_refs: tuple[ObjectRef, ...]
    outcome_contrast: str
    sensitivity_ensemble_refs: tuple[ObjectRef, ...]
    scope: str
    claim_restrictions: tuple[str, ...]
    limitations: tuple[str, ...]

    def __post_init__(self) -> None:
        for name in ("comparison_id", "outcome_contrast", "scope"):
            require_nonempty(getattr(self, name), name)
        if self.revision < 1:
            raise EHSValidationError("EHS_INVALID_REVISION", "comparison revision must be >= 1")
        if self.factual_branch_ref == self.intervention_branch_ref:
            raise EHSValidationError("EHS_COUNTERFACTUAL_BRANCH_COLLISION", "factual and intervention branches must differ")
        if not self.comparability_checks or not self.model_refs:
            raise EHSValidationError("EHS_COUNTERFACTUAL_BINDING_REQUIRED", "comparison checks and model identities required")
