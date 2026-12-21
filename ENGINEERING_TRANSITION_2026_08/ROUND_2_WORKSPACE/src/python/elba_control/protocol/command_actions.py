"""Closed command-to-capability bindings for the normative V3 control surface.

Unknown command names never acquire a capability by string interpolation.
The route loader verifies this table against the exact tracked catalog.
"""

from __future__ import annotations

from types import MappingProxyType


NORMATIVE_COMMAND_TYPES: tuple[str, ...] = (
    "status_evidence.export",
    "world_execution.preflight",
    "world_execution.start",
    "world_execution.cancel_safe_boundary",
    "legacy_run_package.validate",
    "legacy_tranche_package.validate",
    "legacy_hws_run.request",
    "legacy_tranche.request",
    "legacy_hws_stop_safe_boundary.request",
    "review_bundle.export",
    "branch_comparison.export",
    "canon_delivery.validate",
    "canon_delivery.commit",
    "resolution_proposal.create",
    "resolution_proposal.revise",
    "entity_change_proposal.create",
    "entity_change_proposal.revise",
    "observation.create",
    "observation.revise",
    "evidence_admission.validate",
    "evidence_admission.commit",
    "research_charter.create_draft",
    "research_charter.revise",
    "research_question.create_draft",
    "research_question.revise",
    "research_question.decompose",
    "research_question.transition",
    "activity_plan.create_draft",
    "activity_plan.revise",
    "activity_plan.validate",
    "agent_activity.submit",
    "citation.create_draft",
    "citation.revise",
    "citation.validate_binding",
    "hypothesis.create_draft",
    "hypothesis.revise",
    "claim.create_draft",
    "claim.revise",
    "claim_evidence_link.create",
    "claim_evidence_link.revise",
    "causal_explanation.create_draft",
    "causal_explanation.revise",
    "counterfactual_comparison.create_draft",
    "counterfactual_comparison.revise",
    "review_submission.seal",
    "review_submission.reseal_after_revision",
    "independence_assessment.request",
    "review_assignment.evaluate",
    "review_assignment.commit",
    "review_report.submit",
    "adjudication.record",
    "synthesis.create_draft",
    "synthesis.revise",
    "revision.create_draft",
    "revision.validate",
    "dependency_impact.preview",
    "dependency_impact.record",
    "product.create_revision",
    "product.request_publication",
    "product.publish",
    "product.suspend",
    "branch_proposal.create",
    "branch_proposal.revise",
    "governance_package.validate",
    "governance_package.commit",
    "authority_evidence.export",
    "provenance_graph.export",
    "audit_bundle.export",
    "diagnostics_bundle.export",
)

COMMAND_ACTIONS = MappingProxyType(
    {command_type: f"CONTROL_COMMAND::{command_type}" for command_type in NORMATIVE_COMMAND_TYPES}
)

if len(NORMATIVE_COMMAND_TYPES) != 69 or len(COMMAND_ACTIONS) != 69:
    raise RuntimeError("the normative V3 command/action map must contain exactly 69 unique commands")
