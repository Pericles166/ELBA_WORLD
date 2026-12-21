from __future__ import annotations

import unittest
from dataclasses import replace
from datetime import timedelta

from elba_ehs.api.workflow import EHSWorkflow
from elba_ehs.catalog.citations import Citation, CitationMode
from elba_ehs.catalog.store import EHSObjectStore
from elba_ehs.claims.claims import Claim, ClaimLevel, ClaimStatus, ClaimType
from elba_ehs.claims.links import ClaimEvidenceLink, EvidenceRelation
from elba_ehs.products.product import HistoriographicalProduct, ProductStatus
from elba_ehs.core import EHSConflictError, ObjectRef, content_sha256, object_ref_for
from elba_ehs.permissions.capabilities import Capability
from elba_ehs.policy.claim_policy import (
    ClaimPolicy,
    ClaimPolicyRule,
    ClaimPolicyStatus,
    PolicyOutcome,
)
from elba_ehs.research.questions import QuestionStatus
from elba_ehs.review.assignment import assign_reviewer, seal_submission
from elba_ehs.review.disposition import (
    Adjudication,
    FindingDecision,
    ReviewRecord,
    ReviewRecordStatus,
    ReviewReport,
)
from elba_ehs.review.independence import IndependenceInputs, IndependenceProfile, assess_independence
from elba_ehs.synthesis.synthesis import Synthesis, SynthesisStatus

from .fixtures import NOW, admitted_evidence, charter, question, ref, snapshot


class CompleteWorkflowTests(unittest.TestCase):
    def test_research_to_product_candidate_has_content_bound_chain(self) -> None:
        store = EHSObjectStore()
        external: dict[ObjectRef, object] = {}
        charter_value = charter()
        charter_ref = store.append(kind="research-charter", object_id="charter-1", revision=1, value=charter_value).ref
        question_value = replace(question(charter_ref), status=QuestionStatus.ACTIVE)
        question_ref = store.append(kind="research-question", object_id="question-1", revision=1, value=question_value).ref
        source_ref, _, admission, _, evidence, _ = admitted_evidence(charter_ref)
        admission_ref = store.append(kind="evidence-admission", object_id="admission-1", revision=1, value=admission).ref
        self.assertEqual(admission_ref, evidence.admission_ref)
        evidence_ref = store.append(kind="evidence-item", object_id="evidence-1", revision=1, value=evidence).ref

        claim = Claim(
            "claim-1",
            1,
            question_ref,
            "The admitted record is consistent with a constrained causal interpretation.",
            ClaimType.CAUSAL,
            ClaimLevel.EXPLORATORY,
            "HISTORIOGRAPHY",
            "France and connected flows",
            "1890",
            "1891-01",
            "author",
            (),
            (),
            (),
            "material uncertainty remains",
            "QUALITATIVE",
            "single admitted source; alternatives retained",
            "exploratory",
            "research",
            (),
            (evidence_ref,),
            ("not an official conclusion",),
            ClaimStatus.READY_FOR_REVIEW,
        )
        claim_v1_ref = store.append(kind="claim", object_id="claim-1", revision=1, value=claim).ref
        link = ClaimEvidenceLink(
            link_id="claim-link-1",
            revision=1,
            claim_ref=claim_v1_ref,
            evidence_ref=evidence_ref,
            evidence_span=evidence.selector,
            relation=EvidenceRelation.SUPPORTS,
            inference_method="source-critical comparison",
            strength_basis="one admitted dated record",
            scope=claim.scope,
            author_principal_id="author",
            uncertainty=claim.uncertainty_statement,
        )
        link_ref = store.append(
            kind="claim-evidence-link", object_id=link.link_id, revision=1, value=link
        ).ref
        claim = replace(
            claim,
            revision=2,
            support_link_refs=(link_ref,),
            dependency_refs=(evidence_ref, link_ref),
        )
        claim_ref = store.append(
            kind="claim",
            object_id="claim-1",
            revision=2,
            value=claim,
            predecessor_ref=claim_v1_ref,
        ).ref
        product_content = {"paragraph": "content-bound rendered product"}
        product_content_ref = ObjectRef(
            "agent-output", "content-1", 1, content_sha256(product_content)
        )
        store.append_activity_output(expected_ref=product_content_ref, value=product_content)
        citation = Citation(
            "citation-1",
            1,
            product_content_ref,
            evidence.selector,
            evidence_ref,
            source_ref,
            evidence.source_content_sha256,
            "Archive A, folio 3",
            evidence.selector,
            CitationMode.PARAPHRASED,
            ("normalized whitespace",),
            "Chicago notes",
        )
        citation_ref = store.append(kind="citation", object_id="citation-1", revision=1, value=citation).ref
        synthesis = Synthesis(
            "synthesis-1",
            1,
            charter_ref,
            (question_ref,),
            (claim_ref,),
            (),
            (evidence_ref,),
            "explicit rival comparison",
            ("archive survival remains unequal",),
            ("single record",),
            "author",
            None,
            (evidence_ref,),
            (),
            SynthesisStatus.READY_FOR_REVIEW,
        )
        synthesis_ref = store.append(kind="synthesis", object_id="synthesis-1", revision=1, value=synthesis).ref
        profile = IndependenceProfile("strict", 1)
        profile_ref = object_ref_for("independence-profile", profile.profile_id, profile.revision, profile)
        external[profile_ref] = profile
        override_policy_ref = ref("claim-policy-override", "no-override")
        claim_policy = ClaimPolicy(
            claim_policy_id="exploratory-policy",
            revision=1,
            target_level=ClaimLevel.EXPLORATORY,
            rules=(
                ClaimPolicyRule(
                    "EHS-CLAIM-010-EXPLORATORY",
                    "bound evidence and explicit uncertainty",
                    PolicyOutcome.ALLOW,
                    "EXPLORATORY_CONTROLS_SATISFIED",
                ),
            ),
            evidence_ceiling_rules=(("NONE", "ABSTAIN"), ("LIMITED", "EXPLORATORY")),
            uncertainty_language_rules=(("EXPLORATORY", "tentative"),),
            downgrade_rules=(("OFFICIAL_INCOMPLETE", "EXPLORATORY"),),
            abstention_rules=(("NO_ADMITTED_SUPPORT", "ABSTAIN"),),
            override_policy_ref=override_policy_ref,
            status=ClaimPolicyStatus.ACTIVE,
            authority_ref=ref("authority", "claim-policy"),
        )
        claim_policy_ref = store.append(
            kind="claim-policy",
            object_id=claim_policy.claim_policy_id,
            revision=claim_policy.revision,
            value=claim_policy,
        ).ref
        submission = seal_submission(
            submission_id="submission-1",
            revision=1,
            charter_ref=charter_ref,
            claim_refs=(claim_ref,),
            synthesis_candidate_ref=synthesis_ref,
            citation_refs=(citation_ref,),
            dependency_refs=(evidence_ref, claim_policy_ref),
            author_principal_id="author",
            author_agent_ref=None,
            author_session_id="author-session",
            disclosure=("human-authored",),
            requested_profile_ref=profile_ref,
            sealed_at=NOW,
        )
        submission_ref = store.append(kind="review-submission", object_id="submission-1", revision=1, value=submission).ref
        independence_inputs = IndependenceInputs(
            submission_ref=submission_ref,
            frozen_packet_sha256=content_sha256(submission.bundle_refs),
            submitter_principal_id="author",
            submitter_agent_instance_id=None,
            submitter_session_id="author-session",
            submitter_provider_id=None,
            submitter_model_id=None,
            reviewer_principal_id="reviewer",
            reviewer_agent_instance_id=None,
            reviewer_session_id="reviewer-session",
            reviewer_provider_id=None,
            reviewer_model_id=None,
            shared_mutable_conversation=False,
            shared_hidden_scratch_state=False,
            shared_mutable_memory=False,
            reviewer_permission_snapshot_ref=ref("permission-snapshot", "reviewer"),
            reviewer_execution_ref=ref("review-execution", "human-reviewer"),
            conflict_declarations=(("personnel", "none"), ("organization", "none"), ("provider", "not applicable"), ("model", "not applicable"), ("tooling", "none")),
            frozen_packet_refs=submission.bundle_refs,
            supplemental_evidence_refs=(),
            supplemental_access_log_refs=(),
        )
        assessment = assess_independence(
            assessment_id="assessment-1",
            profile=profile,
            profile_ref=profile_ref,
            inputs=independence_inputs,
            assessed_by="independence-service",
            profile_resolver=lambda candidate: profile if candidate == profile_ref else (_ for _ in ()).throw(KeyError(candidate)),
            assessed_at=NOW,
        )
        assessment_ref = store.append(
            kind="independence-assessment", object_id="assessment-1", revision=1, value=assessment
        ).ref
        assignment = assign_reviewer(
            assignment_id="assignment-1",
            submission=submission,
            submission_ref=submission_ref,
            reviewer_principal_id="reviewer",
            reviewer_agent_ref=None,
            reviewer_session_id="reviewer-session",
            assessment=assessment,
            assessment_ref=assessment_ref,
            review_scope="all submitted claims",
            assigned_at=NOW,
            deadline=NOW + timedelta(days=7),
            assigning_authority_ref=ref("authority", "review-assignment"),
            permission_snapshot_ref=ref("permission-snapshot", "assigner"),
            signature_ref=ref("signature", "assignment"),
        )
        assignment_ref = store.append(kind="review-assignment", object_id="assignment-1", revision=1, value=assignment).ref
        report = ReviewReport(
            "report-1",
            assignment_ref,
            submission_ref,
            submission_ref.sha256,
            "reviewer",
            None,
            (),
            (),
            (),
            NOW,
            ref("signature", "reviewer"),
        )
        report_ref = store.append(kind="review-report", object_id="report-1", revision=1, value=report).ref
        adjudication_permission = snapshot(
            Capability.ADJUDICATE.value,
            principal="adjudicator",
            session="adjudicator-session",
        )
        adjudication_permission_ref = adjudication_permission.ref()
        external[adjudication_permission_ref] = adjudication_permission
        adjudication = Adjudication(
            "adjudication-1",
            submission_ref,
            (report_ref,),
            (("submission", FindingDecision.ACCEPT),),
            "adjudicator",
            adjudication_permission.source_refs[0],
            adjudication_permission_ref,
            (),
            (),
            NOW,
        )
        adjudication_ref = store.append(kind="adjudication", object_id="adjudication-1", revision=1, value=adjudication).ref
        review_record = ReviewRecord(
            review_record_id="review-record-1",
            revision=1,
            submission_ref=submission_ref,
            assignment_ref=assignment_ref,
            report_ref=report_ref,
            adjudication_ref=adjudication_ref,
            status=ReviewRecordStatus.CLOSED,
            provenance_refs=(assignment_ref, report_ref, adjudication_ref),
        )
        review_record_ref = store.append(
            kind="review-record",
            object_id=review_record.review_record_id,
            revision=review_record.revision,
            value=review_record,
        ).ref
        product = HistoriographicalProduct(
            "product-1",
            1,
            charter_ref,
            (question_ref,),
            (claim_ref,),
            synthesis_ref,
            (citation_ref,),
            (ref("principal", "author"),),
            (ref("principal", "editor"),),
            (),
            "causal analysis with explicit source criticism",
            "internal researchers",
            "exploratory research",
            "EXPLORATORY",
            "material uncertainty",
            ("not publication approved",),
            submission_ref,
            (report_ref,),
            adjudication_ref,
            (),
            (),
            (evidence_ref, claim_policy_ref, review_record_ref),
            (product_content_ref,),
            ProductStatus.COMPLETED,
            None,
            None,
        )
        external[product.author_refs[0]] = {"principal_id": "author"}
        external[product.editor_refs[0]] = {"principal_id": "editor"}
        product_ref = store.append(kind="historiographical-product", object_id="product-1", revision=1, value=product).ref
        def resolve(value_ref: ObjectRef):
            if value_ref in external:
                return external[value_ref]
            return store.resolve(value_ref)

        result = EHSWorkflow(store, resolver=resolve).verify_product_candidate(product_ref)
        self.assertTrue(result.complete, result.reason_codes)
        self.assertEqual(("COMPLETE_CONTENT_BOUND_CHAIN",), result.reason_codes)

        wrong_comparison_submission = seal_submission(
            submission_id="submission-wrong-comparison",
            revision=1,
            charter_ref=charter_ref,
            claim_refs=(claim_ref,),
            comparison_refs=(evidence_ref,),
            synthesis_candidate_ref=synthesis_ref,
            citation_refs=(citation_ref,),
            dependency_refs=(evidence_ref, claim_policy_ref),
            author_principal_id="author",
            author_agent_ref=None,
            author_session_id="author-session",
            disclosure=("negative contract fixture",),
            requested_profile_ref=profile_ref,
            sealed_at=NOW,
        )
        wrong_comparison_submission_ref = store.append(
            kind="review-submission",
            object_id=wrong_comparison_submission.submission_id,
            revision=1,
            value=wrong_comparison_submission,
        ).ref
        wrong_comparison_product = replace(
            product,
            product_id="product-wrong-comparison",
            review_submission_ref=wrong_comparison_submission_ref,
        )
        wrong_comparison_product_ref = store.append(
            kind="historiographical-product",
            object_id=wrong_comparison_product.product_id,
            revision=1,
            value=wrong_comparison_product,
        ).ref
        wrong_comparison_result = EHSWorkflow(store, resolver=resolve).verify_product_candidate(
            wrong_comparison_product_ref
        )
        self.assertIn(
            "COUNTERFACTUAL_COMPARISON_MISSING_OR_WRONG_KIND",
            wrong_comparison_result.reason_codes,
        )

        harm_policy_ref = ref("harm-policy", "public-sensitive-material")
        harm_charter = replace(
            charter_value,
            revision=2,
            harm_policy_ref=harm_policy_ref,
            publication_permitted=True,
        )
        harm_charter_ref = store.append(
            kind="research-charter",
            object_id=harm_charter.charter_id,
            revision=2,
            value=harm_charter,
            predecessor_ref=charter_ref,
        ).ref
        harm_product = replace(
            product,
            product_id="product-missing-required-harm",
            charter_ref=harm_charter_ref,
            status=ProductStatus.PUBLICATION_CANDIDATE,
        )
        harm_product_ref = store.append(
            kind="historiographical-product",
            object_id=harm_product.product_id,
            revision=1,
            value=harm_product,
        ).ref

        class _ExternalAuthorityVerifier:
            def verify(self, decision, decision_ref) -> bool:
                return False

        harm_result = EHSWorkflow(store, resolver=resolve).verify_publication_gate(
            harm_product_ref,
            decision_ref=ref("publication-decision", "missing"),
            authority_verifier=_ExternalAuthorityVerifier(),
        )
        self.assertIn("HARM_REPRESENTATION_REQUIRED", harm_result.reason_codes)
