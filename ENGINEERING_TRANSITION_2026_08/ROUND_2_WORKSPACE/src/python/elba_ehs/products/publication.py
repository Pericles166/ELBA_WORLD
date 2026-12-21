from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from ..core import EHSValidationError, ObjectRef, require_nonempty
from ..policy.claim_policy import ClaimPolicyDecision, PolicyOutcome
from ..review.independence import IndependenceAssessment, IndependenceResult
from .product import HistoriographicalProduct, ProductStatus


@dataclass(frozen=True, slots=True)
class PublicationDecision:
    decision_id: str
    product_ref: ObjectRef
    publication_profile_ref: ObjectRef
    authority_ref: ObjectRef
    permission_snapshot_ref: ObjectRef
    authorized_principal_id: str
    approved: bool
    decided_at: datetime
    signature_ref: ObjectRef
    limitations: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        require_nonempty(self.decision_id, "decision_id")
        require_nonempty(self.authorized_principal_id, "authorized_principal_id")
        if self.decided_at.tzinfo is None:
            raise EHSValidationError("EHS_NAIVE_TIME", "decided_at must be timezone-aware")


class PublicationValidator:
    """Validate an external publication decision; never create or sign one."""

    def validate(
        self,
        *,
        product: HistoriographicalProduct,
        product_ref: ObjectRef,
        decision: PublicationDecision,
        claim_decisions: tuple[ClaimPolicyDecision, ...],
        independence: IndependenceAssessment,
        citation_integrity: bool,
        harm_gate_passed: bool,
    ) -> None:
        if product.status not in {ProductStatus.COMPLETED, ProductStatus.PUBLICATION_CANDIDATE}:
            raise EHSValidationError("EHS_PRODUCT_NOT_PUBLICATION_READY", product.status.value)
        if decision.product_ref != product_ref or not decision.approved:
            raise EHSValidationError("EHS_PUBLICATION_DECISION_INVALID", "decision does not approve exact product")
        if independence.result is not IndependenceResult.PASS:
            raise EHSValidationError("EHS_INDEPENDENT_REVIEW_REQUIRED", independence.result.value)
        if not citation_integrity:
            raise EHSValidationError("EHS_CITATION_INTEGRITY_FAILED", "broken citation prevents release")
        if not harm_gate_passed:
            raise EHSValidationError("HARM_REVIEW_REQUIRED", "harm gate has not passed")
        if any(item.outcome in {PolicyOutcome.ABSTAIN, PolicyOutcome.DENY, PolicyOutcome.DOWNGRADE} for item in claim_decisions):
            raise EHSValidationError("EHS_CLAIM_POLICY_BLOCKS_PUBLICATION", "claim decision is not public-admissible")
