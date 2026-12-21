from __future__ import annotations

from typing import Any, Mapping

from elba_world_runtime.canonical_json import canonical_sha256

from ..adapters.ehs import EhsCommandPort, EhsControlCommand
from ..contracts import require_object_ref
from ..protocol.errors import ControlError, ErrorDescriptor

_ZERO_WRITE = frozenset(
    {
        "evidence_admission.validate",
        "activity_plan.validate",
        "citation.validate_binding",
        "review_assignment.evaluate",
        "revision.validate",
        "dependency_impact.preview",
    }
)

_COMMAND_KIND = {
    "observation.create": "observation-binding",
    "observation.revise": "observation-binding",
    "evidence_admission.validate": "evidence-admission",
    "evidence_admission.commit": "evidence-admission",
    "research_charter.create_draft": "research-charter",
    "research_charter.revise": "research-charter",
    "research_question.create_draft": "research-question",
    "research_question.revise": "research-question",
    "research_question.decompose": "research-question",
    "research_question.transition": "research-question",
    "activity_plan.create_draft": "activity-plan",
    "activity_plan.revise": "activity-plan",
    "activity_plan.validate": "activity-plan",
    "agent_activity.submit": "agent-run",
    "citation.create_draft": "citation",
    "citation.revise": "citation",
    "citation.validate_binding": "citation",
    "hypothesis.create_draft": "hypothesis",
    "hypothesis.revise": "hypothesis",
    "claim.create_draft": "claim",
    "claim.revise": "claim",
    "claim_evidence_link.create": "claim-evidence-link",
    "claim_evidence_link.revise": "claim-evidence-link",
    "causal_explanation.create_draft": "causal-explanation",
    "causal_explanation.revise": "causal-explanation",
    "counterfactual_comparison.create_draft": "counterfactual-comparison",
    "counterfactual_comparison.revise": "counterfactual-comparison",
    "review_submission.seal": "review-submission",
    "review_submission.reseal_after_revision": "review-submission",
    "independence_assessment.request": "independence-assessment",
    "review_assignment.evaluate": "independence-assessment",
    "review_assignment.commit": "review-assignment",
    "review_report.submit": "review-report",
    "adjudication.record": "adjudication",
    "synthesis.create_draft": "synthesis",
    "synthesis.revise": "synthesis",
    "revision.create_draft": "revision",
    "revision.validate": "revision",
    "dependency_impact.preview": "revision-impact",
    "dependency_impact.record": "revision-impact",
    "product.create_revision": "historiographical-product",
    "product.request_publication": "historiographical-product",
    "product.publish": "historiographical-product",
    "product.suspend": "historiographical-product",
}

_REQUIRED_KEYS = frozenset(
    {
        "object_kind",
        "object_id",
        "revision",
        "canonical_object",
        "canonical_object_sha256",
        "predecessor_ref",
        "permission_snapshot_ref",
        "authority_ref",
    }
)


class EhsCommandGateway:
    """Typed WP14 command port; never writes JSON or exposes HWS itself."""

    def __init__(self, port: EhsCommandPort | None) -> None:
        self.port = port

    def dispatch(
        self,
        command_type: str,
        value: Mapping[str, Any],
        *,
        dry_run: bool = False,
        confirmed_write_plan_hash: str | None = None,
        correlation_id: str,
        permission_context_ref: Mapping[str, Any],
    ) -> dict[str, Any]:
        expected_kind = _COMMAND_KIND.get(command_type)
        if expected_kind is None:
            raise ControlError(
                ErrorDescriptor(
                    "EW-CAP-403-EHS_COMMAND_PROHIBITED",
                    "EHS_COMMAND_PROHIBITED",
                    "The EHS gateway does not expose this capability.",
                )
            )
        if set(value) != _REQUIRED_KEYS:
            raise ControlError(
                ErrorDescriptor(
                    "EW-SCHEMA-422-EHS_OBJECT_INVALID",
                    "EHS_OBJECT_INVALID",
                    "EHS control request must use the exact typed port shape.",
                    details={"missing": sorted(_REQUIRED_KEYS - set(value)), "unknown": sorted(set(value) - _REQUIRED_KEYS)},
                )
            )
        if value["object_kind"] != expected_kind:
            raise ControlError(
                ErrorDescriptor(
                    "EW-SCHEMA-422-EHS_OBJECT_INVALID",
                    "EHS_OBJECT_INVALID",
                    "EHS command type and canonical object kind differ.",
                )
            )
        object_id = value["object_id"]
        revision = value["revision"]
        canonical_object = value["canonical_object"]
        if (
            not isinstance(object_id, str)
            or not object_id
            or not isinstance(revision, int)
            or revision < 1
            or not isinstance(canonical_object, Mapping)
            or canonical_sha256(canonical_object) != value["canonical_object_sha256"]
        ):
            raise ControlError(
                ErrorDescriptor(
                    "EW-SCHEMA-422-EHS_OBJECT_INVALID",
                    "EHS_OBJECT_INVALID",
                    "EHS object identity, revision or canonical digest is invalid.",
                )
            )
        permission_ref = require_object_ref(value["permission_snapshot_ref"], field="permission_snapshot_ref")
        authority_ref = require_object_ref(value["authority_ref"], field="authority_ref")
        if permission_ref.to_dict() != dict(permission_context_ref):
            raise ControlError(
                ErrorDescriptor(
                    "EW-AUTH-403-ACCESS_DENIED",
                    "ACCESS_DENIED",
                    "EHS permission snapshot differs from the command permission context.",
                )
            )
        predecessor = value["predecessor_ref"]
        if predecessor is not None:
            require_object_ref(predecessor, field="predecessor_ref")
        command = EhsControlCommand(
            command_type=command_type,
            object_kind=expected_kind,
            object_id=object_id,
            revision=revision,
            canonical_object=dict(canonical_object),
            predecessor_ref=None if predecessor is None else dict(predecessor),
            permission_snapshot_ref=permission_ref.to_dict(),
            authority_ref=authority_ref.to_dict(),
            correlation_id=correlation_id,
        )
        if self.port is None:
            raise ControlError(
                ErrorDescriptor(
                    "EW-CAP-503-GATEWAY_NOT_CONFIGURED",
                    "GATEWAY_NOT_CONFIGURED",
                    "No governed WP14 EHS command port is configured.",
                )
            )
        validation = dict(self.port.validate(command))
        write_plan = {
            "boundary_id": "EHS_STORE",
            "object_kind": expected_kind,
            "object_id": object_id,
            "revision": revision,
            "canonical_object_sha256": str(value["canonical_object_sha256"]),
        }
        write_plan_hash = canonical_sha256(write_plan)
        if dry_run or command_type in _ZERO_WRITE:
            response = {
                "status": "COMPLETED",
                "outcome": "NO_OP",
                "validation_receipt_ref": validation.get("validation_receipt_ref"),
                "changed_destinations": [],
            }
            if command_type not in _ZERO_WRITE:
                response.update({"write_plan": write_plan, "write_plan_hash": write_plan_hash})
            return response
        if confirmed_write_plan_hash != write_plan_hash:
            raise ControlError(
                ErrorDescriptor(
                    "EW-WB-409-WRITE_PLAN_CHANGED",
                    "WRITE_PLAN_CHANGED",
                    "Fresh EHS store write plan differs from the confirmed plan.",
                )
            )
        result = dict(self.port.submit(command))
        return {
            "status": str(result.get("status", "COMPLETED")),
            "outcome": str(result.get("outcome", "COMMITTED")),
            "validation_receipt_ref": validation.get("validation_receipt_ref"),
            "committed_revision_refs": list(result.get("committed_revision_refs", ())),
            "changed_destinations": ["EHS_STORE"],
        }

    def current_revision(self, object_kind: str, object_id: str) -> int:
        return 0 if self.port is None else self.port.current_revision(object_kind, object_id)
