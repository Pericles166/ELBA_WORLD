from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from ..core import EHSValidationError, ObjectRef, require_nonempty, require_sha256
from .evidence import ContentSelector, EvidenceItem


class CitationMode(str, Enum):
    QUOTED = "QUOTED"
    PARAPHRASED = "PARAPHRASED"
    STRUCTURED_VALUE = "STRUCTURED_VALUE"


@dataclass(frozen=True, slots=True)
class Citation:
    citation_id: str
    revision: int
    product_ref: ObjectRef
    product_span: ContentSelector
    evidence_ref: ObjectRef
    source_ref: ObjectRef
    source_content_sha256: str
    source_locator: str
    evidence_selector: ContentSelector
    mode: CitationMode
    transformation_trail: tuple[str, ...]
    rendering_style: str

    def __post_init__(self) -> None:
        require_nonempty(self.citation_id, "citation_id")
        require_sha256(self.source_content_sha256, "source_content_sha256")
        require_nonempty(self.source_locator, "source_locator")
        require_nonempty(self.rendering_style, "rendering_style")
        if self.revision < 1:
            raise EHSValidationError("EHS_INVALID_REVISION", "citation revision must be >= 1")


def validate_citation_binding(citation: Citation, evidence: EvidenceItem, evidence_ref: ObjectRef) -> None:
    if citation.evidence_ref != evidence_ref:
        raise EHSValidationError("EHS_CITATION_EVIDENCE_MISMATCH", "citation binds another EvidenceItem")
    if citation.source_ref != evidence.source_ref:
        raise EHSValidationError("EHS_CITATION_SOURCE_MISMATCH", "citation source is not evidence source")
    if citation.source_content_sha256 != evidence.source_content_sha256:
        raise EHSValidationError("EHS_CITATION_HASH_MISMATCH", "citation does not bind exact source content")
    if citation.evidence_selector != evidence.selector:
        raise EHSValidationError("EHS_CITATION_SELECTOR_MISMATCH", "citation selector was silently retargeted")
