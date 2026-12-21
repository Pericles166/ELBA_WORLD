from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib

from elba_ehs.catalog.evidence import ContentSelector, EvidenceItem, SelectorKind
from elba_ehs.catalog.observations import AdmissionDecision, EvidenceAdmission
from elba_ehs.core import ObjectRef, object_ref_for
from elba_ehs.permissions.policy import CapabilityGrant, PermissionSnapshot
from elba_ehs.research.charters import ClaimCeiling, ResearchCharter
from elba_ehs.research.questions import QuestionStatus, ResearchQuestion


NOW = datetime(2026, 8, 25, 12, 0, tzinfo=timezone.utc)


def sha(seed: str) -> str:
    return hashlib.sha256(seed.encode("utf-8")).hexdigest()


def ref(kind: str, object_id: str, revision: int = 1, seed: str | None = None) -> ObjectRef:
    return ObjectRef(kind, object_id, revision, sha(seed or f"{kind}:{object_id}:{revision}"))


def snapshot(*capabilities: str, principal: str = "principal-researcher", session: str = "session-a") -> PermissionSnapshot:
    authority = ref("authority", "research-authority")
    grants = tuple(
        CapabilityGrant(
            grant_id=f"grant-{index}",
            principal_id=principal,
            capability=capability,
            scope=("*",),
            valid_from=NOW - timedelta(days=1),
            valid_until=NOW + timedelta(days=1),
            authority_ref=authority,
        )
        for index, capability in enumerate(capabilities)
    )
    return PermissionSnapshot("snapshot-a", principal, session, NOW, grants, (authority,))


def charter() -> ResearchCharter:
    return ResearchCharter(
        charter_id="charter-1",
        revision=1,
        subject="European political economy",
        lane="HISTORIOGRAPHY",
        temporal_scope="1889/1892",
        spatial_scope="global causal boundary",
        entity_refs=(ref("entity", "france"),),
        canonical_anchor_ref=None,
        world_cutoff=NOW,
        evidence_cutoff=NOW,
        allowed_evidence_classes=("PRIMARY", "SECONDARY"),
        excluded_source_refs=(),
        privileged_source_refs=(),
        question_types=("CAUSAL",),
        claim_ceiling=ClaimCeiling.EXPLORATORY,
        uncertainty_semantics="qualitative and interval",
        intended_use="governed research",
        permitted_language=("suggests", "is consistent with"),
        harm_policy_ref=None,
        sensitivity_policy="preserve contested attribution",
        resource_budget=100,
        review_profile_ref=ref("review-profile", "independent"),
        publication_permitted=False,
        authority_ref=ref("authority", "research-authority"),
        dependency_refs=(),
        expires_at=NOW + timedelta(days=365),
    )


def question(charter_ref: ObjectRef) -> ResearchQuestion:
    return ResearchQuestion(
        question_id="question-1",
        revision=1,
        charter_ref=charter_ref,
        wording="What causal mechanisms changed the observed outcome?",
        parent_question_ref=None,
        decomposition_refs=(),
        scope="named entities and connected external flows",
        horizon="1889/1892",
        vocabulary_refs=(ref("vocabulary", "v1"),),
        required_evidence=("admitted primary or secondary evidence",),
        evaluation_criteria=("compare rival explanation",),
        comparison_requirements=("factual and counterfactual",),
        falsification_conditions=("contradictory dated evidence",),
        claim_language_ceiling="exploratory",
        status=QuestionStatus.DRAFT,
        dependency_refs=(),
        creator_principal_id="principal-researcher",
        provenance_refs=(),
    )


def admitted_evidence(charter_ref: ObjectRef):
    source_ref = ref("source-instance", "source-1")
    observation_ref = ref("observation", "observation-1")
    admission = EvidenceAdmission(
        admission_id="admission-1",
        revision=1,
        observation_refs=(observation_ref,),
        source_refs=(source_ref,),
        charter_ref=charter_ref,
        research_scope="question-1",
        admissibility_rule_ids=("RULE-PRIMARY-001",),
        decision=AdmissionDecision.ADMIT,
        reason_codes=("AUTHENTICITY_ACCEPTABLE",),
        evidence_ceiling="OFFICIAL_NONPUBLIC",
        limitations=("partial survival",),
        deciding_principal_id="principal-admitter",
        authority_ref=ref("authority", "admission-authority"),
        permission_snapshot_ref=ref("permission-snapshot", "admitter"),
        effective_at=NOW,
        signed_receipt_ref=ref("signature", "admission-signature"),
    )
    admission_ref = object_ref_for("evidence-admission", admission.admission_id, 1, admission)
    evidence = EvidenceItem(
        evidence_id="evidence-1",
        revision=1,
        admission_ref=admission_ref,
        observation_ref=observation_ref,
        source_ref=source_ref,
        source_content_sha256=sha("source-content"),
        selector=ContentSelector(SelectorKind.TEXT_SPAN, "chars:10-80"),
        transformation_trail=("verbatim extraction",),
        relevance_assertion="directly describes the event",
        reliability_assessment="contemporary record with survival bias",
        limitations=("author perspective",),
        applicable_time="1890-01",
        applicable_scope="France",
        uncertainty="authorship verified; completeness limited",
        custody_refs=(ref("custody", "archive"),),
    )
    evidence_ref = object_ref_for("evidence-item", evidence.evidence_id, 1, evidence)
    return source_ref, observation_ref, admission, admission_ref, evidence, evidence_ref
