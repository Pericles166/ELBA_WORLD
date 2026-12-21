"""Canonical WP01 contract validation for EHS boundaries.

EHS keeps immutable Python domain records internally.  This module is the
single compatibility projection from those records to the canonical WP01 JSON
documents.  Every projection is validated by ``SchemaRegistry`` and bound to
the exact canonical JSON persisted by the governed object stores.
"""

from __future__ import annotations

from dataclasses import dataclass, is_dataclass
from datetime import datetime, timezone
from enum import Enum
import json
from pathlib import Path
from threading import RLock
from typing import Any, Callable, Mapping

from elba_world_runtime.contracts import ContractValidationError, SchemaRegistry
from elba_world_runtime.observation import Observation

from ..catalog.citations import Citation
from ..catalog.evidence import EvidenceItem
from ..catalog.observations import EvidenceAdmission
from ..catalog.sources import SourceFamily, SourceInstance
from ..claims.claims import Claim
from ..claims.counterfactuals import CounterfactualComparison
from ..claims.explanations import CausalExplanation
from ..claims.links import ClaimEvidenceLink
from ..core import EHSValidationError, ObjectRef, ToolInvocationRecord, canonical_json, content_sha256
from ..identity.agents import AgentIdentity
from ..identity.providers import ProviderIdentity
from ..orchestration.activity_plan import ActivityPlan
from ..orchestration.agent_executor import AgentRun
from ..policy.harm import HarmRepresentation, HarmReview
from ..policy.claim_policy import ClaimPolicy
from ..products.product import HistoriographicalProduct
from ..research.charters import ResearchCharter
from ..research.hypotheses import Hypothesis
from ..research.questions import ResearchQuestion
from ..review.assignment import ReviewAssignment, ReviewSubmission
from ..review.disposition import Adjudication, ReviewRecord, ReviewReport
from ..review.independence import IndependenceAssessment
from ..synthesis.dependency_invalidation import ClaimDependency, RevisionImpact
from ..synthesis.revision import Revision
from ..synthesis.synthesis import Synthesis


_SCHEMA_BASE = "https://schemas.elba.world/v3"
_CONTRACT_ROOT = Path(__file__).resolve().parents[4] / "contracts" / "v3"
_REGISTRY: SchemaRegistry | None = None
_REGISTRY_LOCK = RLock()


@dataclass(frozen=True, slots=True)
class CanonicalContractBinding:
    """Immutable proof that one payload passed one exact canonical schema."""

    schema_id: str
    schema_sha256: str
    payload_sha256: str
    canonical_payload: str

    def __post_init__(self) -> None:
        if content_sha256(json.loads(self.canonical_payload)) != self.payload_sha256:
            raise EHSValidationError(
                "EHS_CANONICAL_BINDING_HASH_MISMATCH", "canonical payload digest is invalid"
            )

    def payload_dict(self) -> dict[str, Any]:
        value = json.loads(self.canonical_payload)
        if not isinstance(value, dict):
            raise EHSValidationError("EHS_CANONICAL_PAYLOAD_NOT_OBJECT", self.schema_id)
        return value


def schema_registry() -> SchemaRegistry:
    global _REGISTRY
    with _REGISTRY_LOCK:
        if _REGISTRY is None:
            if not _CONTRACT_ROOT.is_dir():
                raise EHSValidationError("EHS_SCHEMA_CATALOG_MISSING", str(_CONTRACT_ROOT))
            _REGISTRY = SchemaRegistry(_CONTRACT_ROOT)
        return _REGISTRY


def _schema_id(group: str, name: str) -> str:
    return f"{_SCHEMA_BASE}/{group}/{name}.schema.json"


def validate_canonical_document(
    schema_id: str, document: Mapping[str, Any]
) -> CanonicalContractBinding:
    """Validate and bind an exact WP01 JSON-shaped document."""

    if not isinstance(document, Mapping):
        raise EHSValidationError("EHS_CANONICAL_PAYLOAD_NOT_OBJECT", schema_id)
    payload = json.loads(canonical_json(document))
    if not isinstance(payload, dict):
        raise EHSValidationError("EHS_CANONICAL_PAYLOAD_NOT_OBJECT", schema_id)
    registry = schema_registry()
    try:
        schema = registry.resolve(schema_id)
        registry.validate(schema, payload)
    except KeyError as exc:
        raise EHSValidationError("EHS_SCHEMA_KIND_UNKNOWN", schema_id) from exc
    except ContractValidationError as exc:
        detail = "; ".join(
            f"{item.path}:{item.keyword}:{item.message}" for item in exc.violations[:8]
        )
        raise EHSValidationError("EHS_CANONICAL_SCHEMA_INVALID", detail) from exc
    return CanonicalContractBinding(
        schema_id=schema_id,
        schema_sha256=content_sha256(schema),
        payload_sha256=content_sha256(payload),
        canonical_payload=canonical_json(payload),
    )


def _plain(value: Any) -> Any:
    return json.loads(canonical_json(value))


def _system_time(value: datetime) -> str:
    if value.tzinfo is None or value.utcoffset() is None:
        raise EHSValidationError("EHS_NAIVE_TIME", "canonical system time requires an offset")
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _historical_instant(value: datetime) -> dict[str, Any]:
    if value.tzinfo is None or value.utcoffset() is None:
        raise EHSValidationError("EHS_NAIVE_TIME", "historical instant requires an offset")
    normalized = value.astimezone(timezone.utc)
    seconds = normalized.hour * 3600 + normalized.minute * 60 + normalized.second + normalized.microsecond / 1_000_000
    return {
        "calendar_id": "proleptic-gregorian",
        "original_label": normalized.isoformat().replace("+00:00", "Z"),
        "normalized_ordinal": normalized.date().toordinal(),
        "subday_fraction": seconds / 86400,
        "precision": "INSTANT",
        "boundary_convention": "START_INCLUSIVE",
        "uncertainty": {},
    }


def _typed_ref(value: ObjectRef) -> dict[str, Any]:
    if type(value) is not ObjectRef:
        raise EHSValidationError("EHS_REF_TYPE_MISMATCH", type(value).__name__)
    return {
        "ref_type": "object",
        "object_id": value.object_id,
        "revision_id": str(value.revision),
        "sha256": value.sha256,
        "schema_sha256": None,
        "artifact_path_hint": f"ehs-object://{value.kind}/{value.object_id}",
        "valid_time": None,
        "selector": None,
    }


def _refs(values: tuple[ObjectRef, ...]) -> list[dict[str, Any]]:
    return [_typed_ref(item) for item in values]


def _declaration_ref(kind: str, declaration: str) -> dict[str, Any]:
    if not isinstance(declaration, str) or not declaration.strip():
        raise EHSValidationError("EHS_REQUIRED_FIELD", f"{kind} declaration is required")
    digest = content_sha256({"kind": kind, "declaration": declaration})
    return {
        "ref_type": "object",
        "object_id": declaration,
        "revision_id": "1",
        "sha256": digest,
        "schema_sha256": None,
        "artifact_path_hint": None,
        "valid_time": None,
        "selector": f"DECLARATION:{kind}",
    }


def _optional_or_declared_absent(value: ObjectRef | None, *, kind: str, owner_id: str) -> dict[str, Any]:
    return _typed_ref(value) if value is not None else _declaration_ref(kind, f"{owner_id}:DECLARED_ABSENT")


def _revision_id(value: Any) -> str | None:
    revision = getattr(value, "revision", None)
    return None if revision is None else str(revision)


def _scope(expression: str, **extra: Any) -> dict[str, Any]:
    return {"expression": expression, **extra}


def _selector(value: Any) -> str:
    kind = value.kind.value if isinstance(value.kind, Enum) else value.kind
    return f"{kind}:{value.value}"


def _status(value: Any, mapping: Mapping[str, str]) -> str:
    source = value.value if isinstance(value, Enum) else str(value)
    try:
        return mapping[source]
    except KeyError as exc:
        raise EHSValidationError("EHS_CANONICAL_STATUS_UNMAPPED", source) from exc


def _project_charter(value: ResearchCharter, operation: str, at: datetime | None) -> dict[str, Any]:
    return {
        "charter_id": value.charter_id,
        "revision_id": _revision_id(value),
        "subject_ref": _declaration_ref("research-subject", value.subject),
        "lane": "EHS" if value.lane == "HISTORIOGRAPHY" else value.lane,
        "temporal_scope": _scope(value.temporal_scope, world_cutoff=_system_time(value.world_cutoff), evidence_cutoff=_system_time(value.evidence_cutoff)),
        "spatial_scope": _scope(value.spatial_scope),
        "entity_scope": {"entity_refs": _refs(value.entity_refs)},
        "canonical_anchor_ref": _optional_or_declared_absent(value.canonical_anchor_ref, kind="canonical-anchor", owner_id=value.charter_id),
        "allowed_evidence_classes": list(value.allowed_evidence_classes),
        "excluded_sources": _refs(value.excluded_source_refs),
        "privileged_source_rules": {"source_refs": _refs(value.privileged_source_refs)},
        "question_types": list(value.question_types),
        "claim_ceiling": value.claim_ceiling.value,
        "harm_policy_ref": _optional_or_declared_absent(value.harm_policy_ref, kind="harm-policy", owner_id=value.charter_id),
        "sensitivity_policy_ref": _declaration_ref("sensitivity-policy", value.sensitivity_policy),
        "resource_budget": {"max_units": value.resource_budget, "intended_use": value.intended_use, "uncertainty_semantics": value.uncertainty_semantics, "permitted_language": list(value.permitted_language)},
        "review_profile_ref": _typed_ref(value.review_profile_ref),
        "publication_policy": {"publication_permitted": value.publication_permitted},
        "authority_ref": _typed_ref(value.authority_ref),
        "expires_at": _system_time(value.expires_at),
        "status": "DRAFT",
        "provenance_refs": _refs(value.dependency_refs),
    }


def _project_question(value: ResearchQuestion, operation: str, at: datetime | None) -> dict[str, Any]:
    parents = () if value.parent_question_ref is None else (value.parent_question_ref,)
    return {
        "question_id": value.question_id,
        "revision_id": _revision_id(value),
        "charter_ref": _typed_ref(value.charter_ref),
        "wording": value.wording,
        "parent_question_refs": _refs(parents),
        "scope": _scope(value.scope, decomposition_refs=_refs(value.decomposition_refs), comparison_requirements=list(value.comparison_requirements), falsification_conditions=list(value.falsification_conditions), claim_language_ceiling=value.claim_language_ceiling),
        "horizon": value.horizon,
        "concept_refs": _refs(value.vocabulary_refs),
        "required_evidence": [{"requirement": item} for item in value.required_evidence],
        "evaluation_criteria": [{"criterion": item} for item in value.evaluation_criteria],
        "status": value.status.value,
        "dependency_refs": _refs(value.dependency_refs),
        "creator_ref": _declaration_ref("principal", value.creator_principal_id),
        "provenance_refs": _refs(value.provenance_refs),
    }


def _project_hypothesis(value: Hypothesis, operation: str, at: datetime | None) -> dict[str, Any]:
    status = _status(value.status, {"DRAFT": "DRAFT", "ACTIVE": "ACTIVE", "WEAKENED": "WEAKENED", "SUPPORTED": "SUPPORTED", "FALSIFIED": "FALSIFIED"})
    return {
        "hypothesis_id": value.hypothesis_id,
        "revision_id": _revision_id(value),
        "question_ref": _typed_ref(value.question_ref),
        "statement": value.proposition,
        "alternatives": [{"hypothesis_ref": _typed_ref(item)} for item in value.alternative_refs],
        "discriminating_observation_refs": [_declaration_ref("discriminating-observation", item) for item in value.discriminating_observations],
        "falsifiers": [{"condition": item} for item in value.falsifiers],
        "prior_basis": {"justified_prior": value.justified_prior, "uncertainty": value.uncertainty, "charter_ref": _typed_ref(value.charter_ref)},
        "update_history": [{"update_ref": _typed_ref(item)} for item in value.update_refs],
        "unresolved_evidence_refs": _refs(value.unresolved_evidence_refs),
        "status": status,
        "provenance_refs": _refs(value.supporting_refs + value.opposing_refs),
    }


def _project_evidence_admission(value: EvidenceAdmission, operation: str, at: datetime | None) -> dict[str, Any]:
    if len(value.observation_refs) != 1 or len(value.source_refs) != 1:
        raise EHSValidationError("EHS_CANONICAL_ADMISSION_CARDINALITY", "exactly one observation and source required")
    if len(value.admissibility_rule_ids) != 1:
        raise EHSValidationError("EHS_CANONICAL_ADMISSION_RULE_CARDINALITY", "exactly one rule required")
    status = "DRAFT" if operation == "validate" else {"ADMIT": "ADMITTED", "LIMITED": "LIMITED", "REJECT": "REJECTED"}[value.decision.value]
    return {
        "evidence_admission_id": value.admission_id,
        "revision_id": _revision_id(value),
        "proposed_observation_ref": _typed_ref(value.observation_refs[0]),
        "proposed_source_ref": _typed_ref(value.source_refs[0]),
        "research_scope": {"expression": value.research_scope, "charter_ref": _typed_ref(value.charter_ref), "evidence_ceiling": value.evidence_ceiling},
        "admissibility_rule_ref": _declaration_ref("admissibility-rule", value.admissibility_rule_ids[0]),
        "decision": value.decision.value,
        "deciding_identity_ref": _declaration_ref("principal", value.deciding_principal_id),
        "conflicts": [],
        "limitations": list(value.limitations + value.reason_codes),
        "effective_time": _historical_instant(value.effective_at),
        "receipt_ref": _typed_ref(value.signed_receipt_ref),
        "status": status,
        "provenance_refs": _refs((value.charter_ref, value.authority_ref, value.permission_snapshot_ref)),
    }


def _project_evidence_item(value: EvidenceItem, operation: str, at: datetime | None) -> dict[str, Any]:
    if value.observation_ref is None:
        raise EHSValidationError("EHS_CANONICAL_OBSERVATION_REF_REQUIRED", "exact observation ref required")
    return {
        "evidence_item_id": value.evidence_id,
        "revision_id": _revision_id(value),
        "admission_ref": _typed_ref(value.admission_ref),
        "observation_ref": _typed_ref(value.observation_ref),
        "source_ref": _typed_ref(value.source_ref),
        "selector": _selector(value.selector),
        "transformation": canonical_json({"trail": list(value.transformation_trail), "source_content_sha256": value.source_content_sha256}),
        "relevance": value.relevance_assertion,
        "reliability": value.reliability_assessment,
        "limitations": list(value.limitations),
        "applicable_scope": {"time": value.applicable_time, "scope": value.applicable_scope},
        "uncertainty_refs": [_declaration_ref("uncertainty", value.uncertainty)],
        "custody_refs": _refs(value.custody_refs),
        "status": "ACTIVE",
    }


def _project_source_family(value: SourceFamily, operation: str, at: datetime | None) -> dict[str, Any]:
    criticism = canonical_json(
        {
            "survival_model": value.survival_model,
            "selection_model": value.selection_model,
            "silence_model": value.silence_model,
            "limitations": list(value.limitations),
        }
    )
    return {
        "source_family_id": value.family_id,
        "revision_id": str(value.revision),
        "name": value.production_model,
        "source_class": "HISTORICAL_SOURCE_FAMILY",
        "scope": {
            "temporal_scope": value.temporal_scope,
            "actor_refs": _refs(value.actor_refs),
            "institution_refs": _refs(value.institution_refs),
            "region_refs": _refs(value.region_refs),
        },
        "access_policy_ref": _declaration_ref("source-access-policy", value.access_model),
        "criticism_profile_ref": _declaration_ref("source-criticism-profile", criticism),
        "status": "ACTIVE",
        "provenance_refs": _refs(value.actor_refs + value.institution_refs + value.region_refs),
    }


def _project_source_instance(value: SourceInstance, operation: str, at: datetime | None) -> dict[str, Any]:
    if value.produced_at is None:
        raise EHSValidationError(
            "EHS_CANONICAL_SOURCE_PRODUCTION_TIME_REQUIRED",
            "canonical SourceInstance requires produced_at",
        )
    perspective = value.source_silence_refs[0] if len(value.source_silence_refs) == 1 else None
    if len(value.source_silence_refs) > 1:
        raise EHSValidationError(
            "EHS_CANONICAL_SOURCE_PERSPECTIVE_CARDINALITY",
            "one exact perspective/source-silence ref is permitted",
        )
    return {
        "source_instance_id": value.source_id,
        "revision_id": str(value.revision),
        "source_family_ref": _typed_ref(value.family_ref),
        "content_ref": _typed_ref(
            ObjectRef("source-content", value.source_id, value.revision, value.content_sha256)
        ),
        "content_sha256": value.content_sha256,
        "producer_ref": _declaration_ref("source-producer", value.family_ref.object_id),
        "production_time": _historical_instant(value.produced_at),
        "perspective_ref": None if perspective is None else _typed_ref(perspective),
        "preservation_state": value.authenticity_state.value,
        "access_policy_ref": _declaration_ref("source-access-policy", value.access_class),
        "uncertainty_refs": [
            _declaration_ref("source-authenticity", value.authenticity_state.value)
        ],
        "provenance_refs": _refs(value.provenance_refs + value.custody_refs + value.source_silence_refs),
    }


def _project_citation(value: Citation, operation: str, at: datetime | None) -> dict[str, Any]:
    return {
        "citation_id": value.citation_id,
        "revision_id": _revision_id(value),
        "product_span": _selector(value.product_span),
        "evidence_ref": _typed_ref(value.evidence_ref),
        "source_ref": _typed_ref(value.source_ref),
        "source_content_sha256": value.source_content_sha256,
        "locator": value.source_locator,
        "mode": value.mode.value,
        "transformation_trail": canonical_json(list(value.transformation_trail)),
        "rendering_style": value.rendering_style,
        "status": "DRAFT",
        "provenance_refs": _refs((value.product_ref,)),
    }


def _project_claim(value: Claim, operation: str, at: datetime | None) -> dict[str, Any]:
    status = _status(value.status, {"DRAFT": "DRAFT", "READY_FOR_REVIEW": "SUBMITTED", "UNDER_REVIEW": "SUBMITTED", "ACCEPTED": "APPROVED", "REJECTED": "DENIED", "ABSTAINED": "ABSTAINED", "STALE_PENDING_REVIEW": "DOWNGRADED", "SUPERSEDED": "SUPERSEDED"})
    return {
        "claim_id": value.claim_id,
        "claim_revision_id": str(value.revision),
        "question_ref": _typed_ref(value.question_ref),
        "claim_text": value.claim_text,
        "claim_type": value.claim_type.value,
        "claim_level": value.claim_level.value,
        "scope": _scope(value.scope, lane=value.lane, historical_horizon=value.historical_horizon, knowledge_cutoff=value.knowledge_cutoff, language_ceiling=value.language_ceiling, intended_use=value.intended_use),
        "asserted_by_ref": _declaration_ref("principal", value.asserted_by),
        "support_links": _refs(value.support_link_refs),
        "opposition_links": _refs(value.opposition_link_refs),
        "uncertainty_statement": value.uncertainty_statement,
        "confidence_basis": {"basis": value.confidence_basis, "uncertainty_kind": value.uncertainty_kind, "rival_claim_refs": _refs(value.rival_claim_refs), "agent_run_ref": None if value.agent_run_ref is None else _typed_ref(value.agent_run_ref)},
        "qualification_refs": _refs(value.qualification_refs),
        "dependency_refs": _refs(value.dependency_refs),
        "limitations": list(value.limitations),
        "status": status,
        "submission_ref": None if value.submission_ref is None else _typed_ref(value.submission_ref),
        "review_disposition_refs": _refs(value.review_disposition_refs),
    }


def _project_claim_link(value: ClaimEvidenceLink, operation: str, at: datetime | None) -> dict[str, Any]:
    return {
        "claim_evidence_link_id": value.link_id,
        "revision_id": _revision_id(value),
        "claim_ref": _typed_ref(value.claim_ref),
        "evidence_ref": _typed_ref(value.evidence_ref),
        "evidence_selector": _selector(value.evidence_span),
        "relation": value.relation.value,
        "inference_method": value.inference_method,
        "strength_basis": {"basis": value.strength_basis},
        "scope": _scope(value.scope),
        "author_ref": _declaration_ref("principal", value.author_principal_id),
        "uncertainty_refs": [_declaration_ref("uncertainty", value.uncertainty)],
        "status": "ACTIVE",
        "provenance_refs": [],
    }


def _project_claim_dependency(
    value: ClaimDependency, operation: str, at: datetime | None
) -> dict[str, Any]:
    return {
        "claim_dependency_id": value.claim_dependency_id,
        "claim_ref": _typed_ref(value.claim_ref),
        "dependency_ref": _typed_ref(value.dependency_ref),
        "dependency_kind": value.dependency_kind.value,
        "materiality": value.materiality.value,
        "status": value.status.value,
        "provenance_refs": _refs(value.provenance_refs),
    }


def _project_claim_policy(
    value: ClaimPolicy, operation: str, at: datetime | None
) -> dict[str, Any]:
    return {
        "claim_policy_id": value.claim_policy_id,
        "revision_id": str(value.revision),
        "target_level": value.target_level.value,
        "rules": [
            {
                "rule_id": rule.rule_id,
                "condition": rule.condition,
                "outcome": rule.outcome.value,
                "reason_code": rule.reason_code,
            }
            for rule in value.rules
        ],
        "evidence_ceiling_rules": dict(value.evidence_ceiling_rules),
        "uncertainty_language_rules": dict(value.uncertainty_language_rules),
        "downgrade_rules": dict(value.downgrade_rules),
        "abstention_rules": dict(value.abstention_rules),
        "override_policy_ref": _typed_ref(value.override_policy_ref),
        "status": value.status.value,
        "authority_ref": _typed_ref(value.authority_ref),
    }


def _project_explanation(value: CausalExplanation, operation: str, at: datetime | None) -> dict[str, Any]:
    return {
        "explanation_id": value.explanation_id,
        "revision_id": _revision_id(value),
        "question_ref": _declaration_ref("question-binding", content_sha256(_refs(value.claim_refs))),
        "claim_refs": _refs(value.claim_refs),
        "cause_refs": _refs(value.cause_refs),
        "mechanism_refs": [_declaration_ref("mechanism", value.mechanism)],
        "context_refs": [_declaration_ref("context", value.context)],
        "mediator_refs": _refs(value.mediator_refs),
        "temporal_ordering": canonical_json(_refs(value.temporal_ordering)),
        "counter_evidence_refs": _refs(value.counter_evidence_refs),
        "rival_explanations": _refs(value.rival_explanation_refs),
        "causal_model_refs": _refs(value.causal_model_refs),
        "trace_refs": _refs(value.trace_refs),
        "sensitivity_refs": [_declaration_ref("sensitivity", value.sensitivity)],
        "limitations": list(value.limitations),
        "claim_ceiling": value.claim_ceiling,
        "status": "DRAFT",
        "provenance_refs": [],
    }


def _project_counterfactual(value: CounterfactualComparison, operation: str, at: datetime | None) -> dict[str, Any]:
    if len(value.sensitivity_ensemble_refs) != 1:
        raise EHSValidationError("EHS_CANONICAL_SENSITIVITY_CARDINALITY", "exactly one sensitivity ensemble required")
    return {
        "comparison_id": value.comparison_id,
        "revision_id": _revision_id(value),
        "factual_branch_ref": _typed_ref(value.factual_branch_ref),
        "intervention_branch_ref": _typed_ref(value.intervention_branch_ref),
        "minimal_intervention_ref": _typed_ref(value.minimal_intervention_ref),
        "comparability_checks": [{"check": item} for item in value.comparability_checks],
        "model_refs": _refs(value.model_refs),
        "outcome_contrast": {"statement": value.outcome_contrast},
        "sensitivity_ensemble_ref": _typed_ref(value.sensitivity_ensemble_refs[0]),
        "scope": _scope(value.scope, factual_anchor_ref=_typed_ref(value.factual_anchor_ref)),
        "claim_restrictions": list(value.claim_restrictions + value.limitations),
        "status": "DRAFT",
        "provenance_refs": [_typed_ref(value.factual_anchor_ref)],
    }


def _project_activity_plan(value: ActivityPlan, operation: str, at: datetime | None) -> dict[str, Any]:
    inputs = (value.charter_ref,) + value.question_refs + tuple(ref for node in value.nodes for ref in node.input_refs)
    tools = tuple(ref for node in value.nodes for ref in node.tool_refs)
    outputs = tuple(kind for node in value.nodes for kind in node.output_kinds)
    return {
        "activity_plan_id": value.plan_id,
        "revision_id": _revision_id(value),
        "activity_type": "DAG",
        "principal_ref": _declaration_ref("principal", value.responsible_principal_id),
        "agent_ref": _declaration_ref("agent", f"{value.plan_id}:orchestrator"),
        "input_refs": _refs(inputs),
        "output_schema_refs": [_declaration_ref("output-schema", kind) for kind in outputs],
        "tool_refs": _refs(tools),
        "permission_snapshot_ref": _typed_ref(value.permission_snapshot_ref),
        "budget": canonical_json([_plain(node.budget) for node in value.nodes]),
        "retry_policy": {"nodes": [_plain(node.retry_policy) for node in value.nodes], "edges": [list(edge) for edge in value.edges]},
        "review_requirement": "REQUIRED" if any(node.review_required for node in value.nodes) else "NOT_REQUIRED",
        "status": "VALIDATED" if operation == "validate" else "DRAFT",
        "provenance_refs": _refs(value.question_refs + value.instruction_bundle_refs + (value.charter_ref, value.review_profile_ref)),
    }


def _project_agent_run(value: AgentRun, operation: str, at: datetime | None) -> dict[str, Any]:
    return {
        "agent_run_id": value.run_id,
        "activity_ref": _typed_ref(value.plan_ref),
        "activity_type": value.activity_type,
        "principal_id": value.principal_id,
        "agent_instance_id": value.agent_instance_id,
        "agent_role": value.agent_role,
        "model_provider": value.provider_id,
        "model_id": value.model_id,
        "model_revision_or_digest": value.model_revision_or_digest,
        "inference_configuration": dict(value.inference_configuration),
        "system_prompt_sha256": value.system_prompt_sha256,
        "instruction_bundle_refs": _refs(value.instruction_bundle_refs),
        "tool_registry_ref": _typed_ref(value.tool_registry_ref),
        "tool_call_records": [{"tool_call_ref": _typed_ref(item)} for item in value.tool_call_refs],
        "permission_snapshot_ref": _typed_ref(value.permission_snapshot_ref),
        "input_refs": _refs(value.input_refs),
        "input_bundle_sha256": value.input_bundle_sha256,
        "output_refs": _refs(value.output_refs),
        "output_bundle_sha256": value.output_bundle_sha256,
        "environment_ref": _typed_ref(value.environment_ref),
        "started_at": _system_time(value.started_at),
        "ended_at": _system_time(value.ended_at),
        "nondeterminism_disclosure": dict(value.nondeterminism_disclosure),
        "human_intervention_refs": _refs(value.human_intervention_refs),
        "failure_or_limitations": list(value.failure_or_limitations),
        "status": value.status.value,
    }


def _project_agent_identity(value: AgentIdentity, operation: str, at: datetime | None) -> dict[str, Any]:
    model_binding = canonical_json(
        {
            "model_id": value.model_id,
            "model_revision_or_digest": value.model_revision_or_digest,
            "system_configuration_sha256": value.system_configuration_sha256,
        }
    )
    return {
        "agent_id": value.agent_id,
        "revision_id": str(value.revision),
        "principal_ref": _declaration_ref("principal", value.owner_principal_id),
        "role": value.role,
        "provider_ref": _typed_ref(value.provider_ref),
        "model_ref": _declaration_ref("model-identity", model_binding),
        "tool_registry_ref": _typed_ref(value.tool_registry_ref),
        "capability_refs": [_declaration_ref("capability", item) for item in value.allowed_capabilities],
        "status": "ACTIVE",
        "provenance_refs": _refs(value.retrieval_index_refs),
    }


def _project_provider_identity(value: ProviderIdentity, operation: str, at: datetime | None) -> dict[str, Any]:
    return {
        "provider_id": value.provider_id,
        "revision_id": str(value.revision),
        "provider_name": value.provider_name,
        "service_class": value.service_class,
        "model_registry_ref": _typed_ref(value.model_registry_ref),
        "data_policy_ref": _typed_ref(value.data_policy_ref),
        "status": value.status.value,
        "provenance_refs": _refs(value.provenance_refs),
    }


def _project_tool_invocation(value: ToolInvocationRecord, operation: str, at: datetime | None) -> dict[str, Any]:
    return {
        "tool_invocation_id": value.invocation_id,
        "revision_id": str(value.revision),
        "agent_run_ref": _typed_ref(value.agent_run_ref),
        "tool_ref": _typed_ref(value.tool_ref),
        "input_sha256": value.input_sha256,
        "output_sha256": value.output_sha256,
        "started_at": _system_time(value.started_at),
        "ended_at": _system_time(value.ended_at),
        "permission_snapshot_ref": _typed_ref(value.permission_snapshot_ref),
        "status": value.status,
        "limitations": list(value.limitations),
        "provenance_refs": _refs(value.provenance_refs),
    }


def _project_submission(value: ReviewSubmission, operation: str, at: datetime | None) -> dict[str, Any]:
    return {
        "submission_id": value.submission_id,
        "revision_id": _revision_id(value),
        "submitted_object_refs": _refs(value.bundle_refs),
        "input_bundle_sha256": value.frozen_bundle_sha256,
        "submitter_ref": _declaration_ref("principal", value.author_principal_id),
        "sealed_at": _system_time(value.sealed_at),
        "status": "SEALED",
        "provenance_refs": _refs((value.charter_ref, value.requested_profile_ref) + value.agent_run_refs),
    }


def _project_independence(value: IndependenceAssessment, operation: str, at: datetime | None) -> dict[str, Any]:
    provenance = tuple(item for item in (value.inputs.reviewer_permission_snapshot_ref, value.inputs.reviewer_execution_ref) if item is not None)
    return {
        "independence_assessment_id": value.assessment_id,
        "revision_id": None,
        "submission_ref": _typed_ref(value.submission_ref),
        "submitter_ref": _declaration_ref("principal", value.inputs.submitter_principal_id),
        "reviewer_ref": _declaration_ref("principal", value.inputs.reviewer_principal_id),
        "profile_ref": _typed_ref(value.profile_ref),
        "conflict_attributes": [f"{key}={item}" for key, item in value.inputs.conflict_declarations],
        "result": value.result.value,
        "reason_codes": list(value.reason_codes),
        "assessed_at": _system_time(value.assessed_at),
        "provenance_refs": _refs(provenance),
    }


def _project_assignment(value: ReviewAssignment, operation: str, at: datetime | None) -> dict[str, Any]:
    return {
        "assignment_id": value.assignment_id,
        "revision_id": None,
        "submission_ref": _typed_ref(value.submission_ref),
        "reviewer_principal_ref": _declaration_ref("principal", value.reviewer_principal_id),
        "reviewer_agent_ref": _optional_or_declared_absent(value.reviewer_agent_ref, kind="reviewer-agent", owner_id=value.assignment_id),
        "review_profile_ref": _typed_ref(value.independence_profile_ref),
        "independence_assessment_ref": _typed_ref(value.independence_assessment_ref),
        "assigned_at": _system_time(value.assigned_at),
        "status": "ASSIGNED",
        "authority_ref": _typed_ref(value.assigning_authority_ref),
    }


def _project_review_report(value: ReviewReport, operation: str, at: datetime | None) -> dict[str, Any]:
    findings = [_plain(item) for item in value.findings]
    return {
        "review_report_id": value.report_id,
        "revision_id": None,
        "assignment_ref": _typed_ref(value.assignment_ref),
        "submission_ref": _typed_ref(value.submission_ref),
        "reviewer_ref": _declaration_ref("principal", value.reviewer_principal_id),
        "findings": findings,
        "disposition": "FINDINGS_RECORDED",
        "recommendation": "REVIEW_FINDINGS_REQUIRE_ADJUDICATION",
        "input_bundle_sha256": value.submission_sha256,
        "output_sha256": content_sha256(findings),
        "submitted_at": _system_time(value.submitted_at),
        "status": "SUBMITTED",
        "provenance_refs": _refs(value.supplemental_evidence_refs + value.supplemental_access_log_refs + (value.signature_ref,)),
    }


def _project_adjudication(value: Adjudication, operation: str, at: datetime | None) -> dict[str, Any]:
    return {
        "adjudication_id": value.adjudication_id,
        "revision_id": None,
        "submission_ref": _typed_ref(value.submission_ref),
        "review_report_refs": _refs(value.report_refs),
        "decision": canonical_json([[item_id, decision.value] for item_id, decision in value.decisions]),
        "deciding_identity_ref": _declaration_ref("principal", value.adjudicator_principal_id),
        "rationale": canonical_json({"required_revisions": list(value.required_revisions), "preserved_dissent": list(value.preserved_dissent)}),
        "effective_time": _historical_instant(value.recorded_at),
        "authority_ref": _typed_ref(value.authority_ref),
        "status": "RECORDED",
    }


def _project_synthesis(value: Synthesis, operation: str, at: datetime | None) -> dict[str, Any]:
    status = _status(value.status, {"DRAFT": "DRAFT", "READY_FOR_REVIEW": "SUBMITTED", "ACCEPTED": "APPROVED", "REVISION_REQUIRED": "REJECTED", "STALE_PENDING_REVIEW": "REJECTED", "SUPERSEDED": "SUPERSEDED"})
    producing = () if value.producing_agent_run_ref is None else (value.producing_agent_run_ref,)
    return {
        "synthesis_id": value.synthesis_id,
        "revision_id": _revision_id(value),
        "charter_ref": _typed_ref(value.charter_ref),
        "question_refs": _refs(value.question_refs),
        "claim_refs": _refs(value.accepted_claim_refs),
        "explanation_refs": [],
        "opposition_refs": _refs(value.contested_claim_refs),
        "uncertainty_statement": canonical_json({"method": value.method, "unresolved_disagreements": list(value.unresolved_disagreements), "evidence_refs": _refs(value.evidence_refs)}),
        "limitations": list(value.limitations),
        "dependency_refs": _refs(value.dependency_refs),
        "status": status,
        "provenance_refs": _refs(value.review_disposition_refs + producing),
    }


def _project_revision(value: Revision, operation: str, at: datetime | None) -> dict[str, Any]:
    agent = () if value.agent_run_ref is None else (value.agent_run_ref,)
    return {
        "revision_id": value.revision_id,
        "revision_number": value.predecessor_ref.revision + 1,
        "subject_ref": _typed_ref(value.subject_ref),
        "predecessor_ref": _typed_ref(value.predecessor_ref),
        "change_summary": canonical_json({"changed_fields": list(value.changed_fields), "reason": value.change_reason, "author_principal_id": value.author_principal_id, "successor_content_sha256": value.successor_content_sha256}),
        "dependency_refs": _refs(value.dependency_refs),
        "validation_status": "VALID" if operation == "validate" else "NOT_VALIDATED",
        "status": "VALIDATED" if operation == "validate" else "DRAFT",
        "provenance_refs": _refs((value.impact_preview_ref,) + value.supersedes_refs + agent),
    }


def _project_revision_impact(value: RevisionImpact, operation: str, at: datetime | None) -> dict[str, Any]:
    materiality = "NONMATERIAL" if value.decision.value == "UNAFFECTED_WITH_MATERIALITY_DECISION" else "MATERIAL"
    exact_provenance: list[ObjectRef] = []
    for item in (
        (value.change_ref,)
        + (() if value.replacement_ref is None else (value.replacement_ref,))
        + value.path
    ):
        if item not in exact_provenance:
            exact_provenance.append(item)
    return {
        "revision_impact_id": value.impact_id,
        "revision_id": None,
        "changed_dependency_ref": _typed_ref(value.changed_ref),
        "affected_refs": _refs((value.dependent_ref,)),
        "impact": canonical_json({"decision": value.decision.value, "reason_code": value.reason_code, "prior_projection_status": value.prior_projection_status, "resulting_projection_status": value.resulting_projection_status, "path": _refs(value.path), "relation_path": [item.value for item in value.relation_path], "impact_sha256": value.impact_sha256}),
        "materiality": materiality,
        "required_actions": [value.resulting_projection_status],
        "status": "RECORDED",
        "assessed_at": _system_time(value.recorded_at),
        "provenance_refs": _refs(tuple(exact_provenance)),
    }


def _project_product(value: HistoriographicalProduct, operation: str, at: datetime | None) -> dict[str, Any]:
    status = _status(value.status, {"DRAFT": "DRAFT", "REVIEW_READY": "SEALED_FOR_REVIEW", "COMPLETED": "APPROVED_NONPUBLIC", "PUBLICATION_CANDIDATE": "PUBLICATION_REQUESTED", "RELEASED": "PUBLISHED", "SUSPENDED": "SUSPENDED", "SUPERSEDED": "SUPERSEDED", "STALE_PENDING_REVIEW": "SUSPENDED"})
    if len(value.harm_review_refs) > 1:
        raise EHSValidationError("EHS_CANONICAL_HARM_REVIEW_CARDINALITY", "one harm review permitted")
    harm_review = value.harm_review_refs[0] if value.harm_review_refs else None
    return {
        "product_id": value.product_id,
        "revision_id": _revision_id(value),
        "charter_ref": _typed_ref(value.charter_ref),
        "question_refs": _refs(value.question_refs),
        "claim_refs": _refs(value.claim_refs),
        "synthesis_ref": _typed_ref(value.synthesis_ref),
        "citation_refs": _refs(value.citation_refs),
        "author_editor_agent_refs": _refs(value.author_refs + value.editor_refs + value.agent_run_refs),
        "historiographical_approach": value.historiographical_approach,
        "intended_audience": value.intended_audience,
        "uncertainty": {"statement": value.uncertainty, "language_tier": value.language_tier, "intended_use": value.intended_use},
        "limitations": list(value.limitations),
        "review_packet_ref": _typed_ref(value.review_submission_ref),
        "harm_review_ref": _optional_or_declared_absent(harm_review, kind="harm-review", owner_id=value.product_id),
        "rendering_artifact_refs": _refs(value.rendering_artifact_refs),
        "product_status": status,
        "publication_decision_ref": None if value.publication_decision_ref is None else _typed_ref(value.publication_decision_ref),
        "canon_relation_ref": None if value.canon_relation_ref is None else _typed_ref(value.canon_relation_ref),
        "provenance_refs": _refs(value.review_report_refs + (value.adjudication_ref,) + value.harm_representation_refs + value.dependency_refs),
    }


def _project_harm_representation(
    value: HarmRepresentation, operation: str, at: datetime | None
) -> dict[str, Any]:
    return {
        "harm_representation_id": value.representation_id,
        "revision_id": str(value.revision),
        "harm_process_refs": _refs(value.harm_process_refs),
        "affected_population_refs": _refs(value.affected_population_refs),
        "responsibility_assertion_refs": _refs(value.responsibility_assertion_refs),
        "aggregation_rules": {
            "method": value.aggregation_rules.method,
            "risk_tier": value.aggregation_rules.risk_tier,
            "accountable_owner_ref": (
                None
                if value.aggregation_rules.accountable_owner_ref is None
                else _typed_ref(value.aggregation_rules.accountable_owner_ref)
            ),
            "review_profile_ref": (
                None
                if value.aggregation_rules.review_profile_ref is None
                else _typed_ref(value.aggregation_rules.review_profile_ref)
            ),
            "audience_safeguards": list(value.aggregation_rules.audience_safeguards),
            "prohibited_framing": list(value.aggregation_rules.prohibited_framing),
        },
        "source_condition_refs": _refs(value.source_condition_refs),
        "access_policy_ref": _typed_ref(value.access_policy_ref),
        "claim_restrictions": list(value.claim_restrictions),
        "status": value.status.value,
        "provenance_refs": _refs(value.provenance_refs),
    }


def _project_harm_review(value: HarmReview, operation: str, at: datetime | None) -> dict[str, Any]:
    status = {"PASS": "APPROVED", "FAIL": "REJECTED", "REVISION_REQUIRED": "IN_REVIEW"}[value.result.value]
    independence_assessment_ref = getattr(value, "independence_assessment_ref", None)
    if independence_assessment_ref is None:
        raise EHSValidationError(
            "EHS_CANONICAL_HARM_INDEPENDENCE_REQUIRED",
            "HarmReview must bind an exact independence_assessment_ref",
        )
    return {
        "harm_review_id": value.review_id,
        "revision_id": None,
        "subject_ref": _typed_ref(value.representation_ref),
        "harm_process_refs": [],
        "affected_population_refs": [],
        "reviewer_ref": _typed_ref(value.reviewer_ref),
        "independence_assessment_ref": _typed_ref(independence_assessment_ref),
        "findings": [{"reason_code": item} for item in value.reason_codes + value.safeguard_findings],
        "decision": value.result.value,
        "limitations": [],
        "status": status,
        "provenance_refs": _refs((value.accountable_owner_ref, value.signature_ref)),
    }


def _project_review_record(
    value: ReviewRecord, operation: str, at: datetime | None
) -> dict[str, Any]:
    return {
        "review_record_id": value.review_record_id,
        "revision_id": str(value.revision),
        "submission_ref": (
            None if value.submission_ref is None else _typed_ref(value.submission_ref)
        ),
        "assignment_ref": _typed_ref(value.assignment_ref),
        "report_ref": _typed_ref(value.report_ref),
        "adjudication_ref": _typed_ref(value.adjudication_ref),
        "status": value.status.value,
        "provenance_refs": _refs(value.provenance_refs),
    }


Projector = Callable[[Any, str, datetime | None], dict[str, Any]]

DOMAIN_TYPES: dict[str, type[Any]] = {
    "activity-plan": ActivityPlan,
    "adjudication": Adjudication,
    "agent-identity": AgentIdentity,
    "agent-run": AgentRun,
    "ai-provider-identity": ProviderIdentity,
    "causal-explanation": CausalExplanation,
    "citation": Citation,
    "claim": Claim,
    "claim-dependency": ClaimDependency,
    "claim-evidence-link": ClaimEvidenceLink,
    "claim-policy": ClaimPolicy,
    "counterfactual-comparison": CounterfactualComparison,
    "evidence-admission": EvidenceAdmission,
    "evidence-item": EvidenceItem,
    "harm-representation": HarmRepresentation,
    "harm-review": HarmReview,
    "historiographical-product": HistoriographicalProduct,
    "hypothesis": Hypothesis,
    "independence-assessment": IndependenceAssessment,
    "observation-binding": Observation,
    "research-charter": ResearchCharter,
    "research-question": ResearchQuestion,
    "review-assignment": ReviewAssignment,
    "review-report": ReviewReport,
    "review-record": ReviewRecord,
    "review-submission": ReviewSubmission,
    "revision": Revision,
    "revision-impact": RevisionImpact,
    "source-family": SourceFamily,
    "source-instance": SourceInstance,
    "synthesis": Synthesis,
    "tool-invocation": ToolInvocationRecord,
}

_PROJECTORS: dict[str, Projector] = {
    "activity-plan": _project_activity_plan,
    "adjudication": _project_adjudication,
    "agent-identity": _project_agent_identity,
    "agent-run": _project_agent_run,
    "ai-provider-identity": _project_provider_identity,
    "causal-explanation": _project_explanation,
    "citation": _project_citation,
    "claim": _project_claim,
    "claim-dependency": _project_claim_dependency,
    "claim-evidence-link": _project_claim_link,
    "claim-policy": _project_claim_policy,
    "counterfactual-comparison": _project_counterfactual,
    "evidence-admission": _project_evidence_admission,
    "evidence-item": _project_evidence_item,
    "harm-representation": _project_harm_representation,
    "harm-review": _project_harm_review,
    "historiographical-product": _project_product,
    "hypothesis": _project_hypothesis,
    "independence-assessment": _project_independence,
    "research-charter": _project_charter,
    "research-question": _project_question,
    "review-assignment": _project_assignment,
    "review-report": _project_review_report,
    "review-record": _project_review_record,
    "review-submission": _project_submission,
    "revision": _project_revision,
    "revision-impact": _project_revision_impact,
    "source-family": _project_source_family,
    "source-instance": _project_source_instance,
    "synthesis": _project_synthesis,
    "tool-invocation": _project_tool_invocation,
}

_SCHEMA_IDS: dict[str, str] = {
    kind: _schema_id("ehs", "product" if kind == "historiographical-product" else kind)
    for kind in _PROJECTORS
}
_SCHEMA_IDS["observation-binding"] = _schema_id("world", "observation")

_IDENTITY_FIELDS: dict[str, tuple[str, str | None]] = {
    "activity-plan": ("plan_id", "revision"),
    "adjudication": ("adjudication_id", None),
    "agent-identity": ("agent_id", "revision"),
    "agent-run": ("run_id", None),
    "ai-provider-identity": ("provider_id", "revision"),
    "causal-explanation": ("explanation_id", "revision"),
    "citation": ("citation_id", "revision"),
    "claim": ("claim_id", "revision"),
    "claim-dependency": ("claim_dependency_id", "revision"),
    "claim-evidence-link": ("link_id", "revision"),
    "claim-policy": ("claim_policy_id", "revision"),
    "counterfactual-comparison": ("comparison_id", "revision"),
    "evidence-admission": ("admission_id", "revision"),
    "evidence-item": ("evidence_id", "revision"),
    "harm-representation": ("representation_id", "revision"),
    "harm-review": ("review_id", None),
    "historiographical-product": ("product_id", "revision"),
    "hypothesis": ("hypothesis_id", "revision"),
    "independence-assessment": ("assessment_id", None),
    "observation-binding": ("observation_id", None),
    "research-charter": ("charter_id", "revision"),
    "research-question": ("question_id", "revision"),
    "review-assignment": ("assignment_id", None),
    "review-report": ("report_id", None),
    "review-record": ("review_record_id", "revision"),
    "review-submission": ("submission_id", "revision"),
    "revision": ("revision_id", None),
    "revision-impact": ("impact_id", None),
    "source-family": ("family_id", "revision"),
    "source-instance": ("source_id", "revision"),
    "synthesis": ("synthesis_id", "revision"),
    "tool-invocation": ("invocation_id", "revision"),
}


def validate_canonical_observation(value: Any) -> CanonicalContractBinding:
    """Accept only the exact WP13 ordinary Observation implementation."""

    if type(value) is not Observation:
        raise EHSValidationError("EHS_CANONICAL_OBSERVATION_REQUIRED", "exact WP13 Observation required")
    binding = validate_canonical_document(_SCHEMA_IDS["observation-binding"], value.to_dict())
    if value.object_ref.sha256 != binding.payload_sha256:
        raise EHSValidationError("EHS_OBSERVATION_HASH_MISMATCH", "object_ref is not canonical")
    return binding


def validate_domain_object(
    kind: str,
    value: Any,
    *,
    operation: str = "append",
    at: datetime | None = None,
) -> CanonicalContractBinding:
    """Project one exact typed domain value and validate its WP01 schema."""

    expected = DOMAIN_TYPES.get(kind)
    if expected is None:
        raise EHSValidationError("EHS_SCHEMA_KIND_UNKNOWN", kind)
    if kind == "observation-binding":
        return validate_canonical_observation(value)
    if type(value) is not expected or not is_dataclass(value):
        raise EHSValidationError("EHS_SCHEMA_TYPE_MISMATCH", f"{kind} requires exact {expected.__name__}")
    return validate_canonical_document(_SCHEMA_IDS[kind], _PROJECTORS[kind](value, operation, at))


def validate_domain_identity(
    kind: str, value: Any, *, object_id: str, revision: int
) -> None:
    """Close store identity/revision parameters over the typed value itself."""

    expected = DOMAIN_TYPES.get(kind)
    if expected is None:
        raise EHSValidationError("EHS_SCHEMA_KIND_UNKNOWN", kind)
    if type(value) is not expected:
        raise EHSValidationError(
            "EHS_SCHEMA_TYPE_MISMATCH", f"{kind} requires exact {expected.__name__}"
        )
    identity_field, revision_field = _IDENTITY_FIELDS[kind]
    document = getattr(value, "document", None)

    def field_value(name: str) -> Any:
        if hasattr(value, name):
            return getattr(value, name)
        if isinstance(document, Mapping) and name in document:
            return document[name]
        raise EHSValidationError(
            "EHS_VALUE_IDENTITY_FIELD_MISSING", f"{kind}.{name}"
        )

    if field_value(identity_field) != object_id:
        raise EHSValidationError(
            "EHS_OBJECT_ID_MISMATCH",
            f"{kind}.{identity_field} does not match command/store object_id",
        )
    if revision_field is None:
        if revision != 1:
            raise EHSValidationError(
                "EHS_VALUE_REVISION_MISMATCH",
                f"{kind} is a single-revision record and requires revision 1",
            )
    else:
        declared_revision = field_value(revision_field)
        if isinstance(declared_revision, int):
            matches = declared_revision == revision
        elif declared_revision is None:
            matches = revision == 1
        else:
            matches = str(declared_revision) in {str(revision), f"revision-{revision}"}
        if not matches:
            raise EHSValidationError(
                "EHS_VALUE_REVISION_MISMATCH",
                f"{kind}.{revision_field} does not match command/store revision",
            )


def canonical_schema_id(kind: str) -> str:
    try:
        return _SCHEMA_IDS[kind]
    except KeyError as exc:
        raise EHSValidationError("EHS_SCHEMA_KIND_UNKNOWN", kind) from exc


def canonical_object_ref_for(
    kind: str,
    object_id: str,
    revision: int,
    value: Any,
    *,
    operation: str = "append",
    at: datetime | None = None,
) -> ObjectRef:
    """Compute the one authoritative ref that governed append will emit."""

    validate_domain_identity(kind, value, object_id=object_id, revision=revision)
    binding = validate_domain_object(kind, value, operation=operation, at=at)
    return ObjectRef(kind, object_id, revision, binding.payload_sha256)
