from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from ..catalog.evidence import ContentSelector
from ..core import EHSValidationError, ObjectRef, require_nonempty


class EvidenceRelation(str, Enum):
    SUPPORTS = "SUPPORTS"
    OPPOSES = "OPPOSES"
    CONTEXTUALIZES = "CONTEXTUALIZES"
    LIMITS = "LIMITS"
    MISSING_EXPECTED_EVIDENCE = "MISSING_EXPECTED_EVIDENCE"


@dataclass(frozen=True, slots=True)
class ClaimEvidenceLink:
    link_id: str
    revision: int
    claim_ref: ObjectRef
    evidence_ref: ObjectRef
    evidence_span: ContentSelector
    relation: EvidenceRelation
    inference_method: str
    strength_basis: str
    scope: str
    author_principal_id: str
    uncertainty: str

    def __post_init__(self) -> None:
        for name in ("link_id", "inference_method", "strength_basis", "scope", "author_principal_id", "uncertainty"):
            require_nonempty(getattr(self, name), name)
        if self.revision < 1:
            raise EHSValidationError("EHS_INVALID_REVISION", "claim-evidence link revision must be >= 1")


def validate_claim_evidence_link(
    link: ClaimEvidenceLink,
    *,
    claim_ref: ObjectRef,
    evidence_ref: ObjectRef,
    evidence_span: ContentSelector,
) -> None:
    if link.claim_ref != claim_ref:
        raise EHSValidationError("EHS_CLAIM_LINK_CLAIM_MISMATCH", "link binds another claim revision")
    if link.evidence_ref != evidence_ref:
        raise EHSValidationError("EHS_CLAIM_LINK_EVIDENCE_MISMATCH", "link binds another evidence revision")
    if link.evidence_span != evidence_span:
        raise EHSValidationError("EHS_CLAIM_LINK_SPAN_MISMATCH", "link evidence span was silently retargeted")
