from __future__ import annotations

from dataclasses import replace
import unittest

from elba_ehs.catalog.citations import Citation, CitationMode, validate_citation_binding
from elba_ehs.claims.links import ClaimEvidenceLink, EvidenceRelation, validate_claim_evidence_link
from elba_ehs.core import EHSValidationError, object_ref_for

from .fixtures import admitted_evidence, charter, ref, sha


class ClaimContentBindingTests(unittest.TestCase):
    def test_citation_binds_evidence_selector_and_source_content_hash(self) -> None:
        charter_ref = object_ref_for("research-charter", "charter-1", 1, charter())
        source_ref, _, _, _, evidence, evidence_ref = admitted_evidence(charter_ref)
        citation = Citation(
            citation_id="citation-1",
            revision=1,
            product_ref=ref("product-content", "draft-1"),
            product_span=evidence.selector,
            evidence_ref=evidence_ref,
            source_ref=source_ref,
            source_content_sha256=evidence.source_content_sha256,
            source_locator="Archive A, folio 3",
            evidence_selector=evidence.selector,
            mode=CitationMode.PARAPHRASED,
            transformation_trail=("normalized whitespace",),
            rendering_style="Chicago notes",
        )
        validate_citation_binding(citation, evidence, evidence_ref)
        with self.assertRaisesRegex(EHSValidationError, "EHS_CITATION_HASH_MISMATCH"):
            validate_citation_binding(replace(citation, source_content_sha256=sha("wrong")), evidence, evidence_ref)

    def test_claim_evidence_link_cannot_be_silently_retargeted(self) -> None:
        charter_ref = object_ref_for("research-charter", "charter-1", 1, charter())
        _, _, _, _, evidence, evidence_ref = admitted_evidence(charter_ref)
        claim_ref = ref("claim", "claim-1")
        link = ClaimEvidenceLink(
            "link-1",
            1,
            claim_ref,
            evidence_ref,
            evidence.selector,
            EvidenceRelation.SUPPORTS,
            "source-critical inference",
            "direct dated description; not support count",
            "1890 France",
            "author",
            "material limitation remains",
        )
        validate_claim_evidence_link(link, claim_ref=claim_ref, evidence_ref=evidence_ref, evidence_span=evidence.selector)
        with self.assertRaisesRegex(EHSValidationError, "EHS_CLAIM_LINK_CLAIM_MISMATCH"):
            validate_claim_evidence_link(
                link,
                claim_ref=ref("claim", "claim-2"),
                evidence_ref=evidence_ref,
                evidence_span=evidence.selector,
            )
