"""Default-deny, canonical EHS command admission boundary."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from threading import RLock
from typing import Any

from ..catalog.store import EHSObjectStore
from ..core import AppendReceipt, EHSValidationError, ObjectRef, content_sha256, require_nonempty, utc_now
from ..permissions.authorization import Authorizer
from ..permissions.capabilities import Capability
from ..permissions.policy import PermissionSnapshot
from ..validation.schemas import (
    CanonicalContractBinding,
    validate_domain_identity,
    validate_domain_object,
)


@dataclass(frozen=True, slots=True)
class CommandContract:
    command_type: str
    capability: Capability
    kind: str
    operation: str
    revision_mode: str
    status_field: str | None = "status"
    allowed_statuses: frozenset[str] = frozenset()


def _contract(
    command_type: str,
    capability: Capability,
    kind: str,
    operation: str,
    revision_mode: str,
    *statuses: str,
    status_field: str | None = "status",
) -> CommandContract:
    return CommandContract(
        command_type,
        capability,
        kind,
        operation,
        revision_mode,
        status_field,
        frozenset(statuses),
    )


COMMAND_CONTRACTS: dict[str, CommandContract] = {
    item.command_type: item
    for item in (
        _contract("charter.create", Capability.CHARTER_DRAFT, "research-charter", "create", "CREATE", "DRAFT"),
        _contract("charter.revise", Capability.CHARTER_REVISE, "research-charter", "revise", "REVISE", "DRAFT"),
        _contract("question.create_draft", Capability.QUESTION_DRAFT, "research-question", "create", "CREATE", "DRAFT"),
        _contract("question.revise", Capability.QUESTION_DRAFT, "research-question", "revise", "REVISE", "DRAFT", "APPROVED_FOR_RESEARCH", "ACTIVE", "SUSPENDED", "ANSWERED", "CLOSED"),
        _contract("question.decompose", Capability.QUESTION_DRAFT, "research-question", "decompose", "REVISE", "DRAFT", "APPROVED_FOR_RESEARCH", "ACTIVE"),
        _contract("question.transition_status", Capability.QUESTION_TRANSITION, "research-question", "transition", "REVISE", "APPROVED_FOR_RESEARCH", "ACTIVE", "SUSPENDED", "ANSWERED", "CLOSED"),
        _contract("activity_plan.create", Capability.ACTIVITY_PLAN_DRAFT, "activity-plan", "create", "CREATE", "DRAFT"),
        _contract("activity_plan.revise", Capability.ACTIVITY_PLAN_DRAFT, "activity-plan", "revise", "REVISE", "DRAFT"),
        _contract("activity_plan.validate", Capability.ACTIVITY_PLAN_VALIDATE, "activity-plan", "validate", "REVISE", "VALIDATED"),
        _contract("agent_activity.submit", Capability.AGENT_ACTIVITY_SUBMIT, "agent-run", "submit", "CREATE", "COMPLETED", "FAILED"),
        _contract("observation.create", Capability.OBSERVATION_CREATE, "observation-binding", "import_exact", "CREATE", status_field=None),
        _contract("evidence_admission.validate", Capability.EVIDENCE_ADMIT, "evidence-admission", "validate", "CREATE_OR_REVISE", "DRAFT"),
        _contract("evidence_admission.commit", Capability.EVIDENCE_ADMIT, "evidence-admission", "commit", "CREATE_OR_REVISE", "ADMITTED", "LIMITED", "REJECTED"),
        _contract("evidence_item.create", Capability.EVIDENCE_BIND, "evidence-item", "create", "CREATE", "ACTIVE"),
        _contract("citation.create_draft", Capability.CITATION_DRAFT, "citation", "create", "CREATE", "DRAFT"),
        _contract("citation.revise", Capability.CITATION_DRAFT, "citation", "revise", "REVISE", "DRAFT"),
        _contract("claim.create_draft", Capability.CLAIM_DRAFT, "claim", "create", "CREATE", "DRAFT", "SUBMITTED"),
        _contract("claim.revise", Capability.CLAIM_DRAFT, "claim", "revise", "REVISE", "DRAFT", "SUBMITTED", "DOWNGRADED", "NARROWED", "ABSTAINED", "DENIED", "SUPERSEDED"),
        _contract("claim_evidence_link.create", Capability.CLAIM_LINK, "claim-evidence-link", "create", "CREATE", "ACTIVE"),
        _contract("claim_evidence_link.revise", Capability.CLAIM_LINK, "claim-evidence-link", "revise", "REVISE", "ACTIVE"),
        _contract("claim_policy.activate", Capability.CLAIM_POLICY_ACTIVATE, "claim-policy", "activate", "CREATE_OR_REVISE", "ACTIVE"),
        _contract("causal_explanation.create_draft", Capability.EXPLANATION_DRAFT, "causal-explanation", "create", "CREATE", "DRAFT"),
        _contract("causal_explanation.revise", Capability.EXPLANATION_DRAFT, "causal-explanation", "revise", "REVISE", "DRAFT"),
        _contract("counterfactual_comparison.create_draft", Capability.EXPLANATION_DRAFT, "counterfactual-comparison", "create", "CREATE", "DRAFT"),
        _contract("counterfactual_comparison.revise", Capability.EXPLANATION_DRAFT, "counterfactual-comparison", "revise", "REVISE", "DRAFT"),
        _contract("hypothesis.create_draft", Capability.CLAIM_DRAFT, "hypothesis", "create", "CREATE", "DRAFT"),
        _contract("hypothesis.revise", Capability.CLAIM_DRAFT, "hypothesis", "revise", "REVISE", "DRAFT", "ACTIVE", "SUPPORTED", "WEAKENED", "FALSIFIED", "CLOSED", "SUPERSEDED"),
        _contract("submission.seal", Capability.REVIEW_SEAL, "review-submission", "seal", "CREATE", "SEALED"),
        _contract("submission.reseal_after_revision", Capability.REVIEW_SEAL, "review-submission", "reseal", "CREATE", "SEALED"),
        _contract("reviewer_assignment.evaluate", Capability.REVIEW_ASSIGN, "independence-assessment", "evaluate", "CREATE", status_field=None),
        _contract("reviewer_assignment.assign", Capability.REVIEW_ASSIGN, "review-assignment", "assign", "CREATE", "ASSIGNED"),
        _contract("review_report.submit", Capability.REVIEW_SUBMIT, "review-report", "submit", "CREATE", "SUBMITTED"),
        _contract("adjudication.record", Capability.ADJUDICATE, "adjudication", "record", "CREATE", "RECORDED"),
        _contract("review_record.close", Capability.ADJUDICATE, "review-record", "close", "CREATE", "CLOSED"),
        _contract("synthesis.create", Capability.SYNTHESIS_DRAFT, "synthesis", "create", "CREATE", "DRAFT", "SUBMITTED"),
        _contract("synthesis.revise", Capability.SYNTHESIS_DRAFT, "synthesis", "revise", "REVISE", "DRAFT", "SUBMITTED", "APPROVED", "REJECTED", "SUPERSEDED"),
        _contract("revision.create", Capability.REVISION_DRAFT, "revision", "create", "CREATE", "DRAFT"),
        _contract("revision.validate", Capability.REVISION_DRAFT, "revision", "validate", "CREATE", "VALIDATED"),
        _contract("dependency_impact.record", Capability.IMPACT_RECORD, "revision-impact", "record", "CREATE", "RECORDED"),
        _contract("product.create_revision", Capability.PRODUCT_DRAFT, "historiographical-product", "create_revision", "CREATE_OR_REVISE", "DRAFT", "SEALED_FOR_REVIEW", "APPROVED_NONPUBLIC", "SUSPENDED", "SUPERSEDED", status_field="product_status"),
        _contract("product.request_publication", Capability.PUBLICATION_REQUEST, "historiographical-product", "request_publication", "REVISE", "PUBLICATION_REQUESTED", status_field="product_status"),
        _contract("harm_representation.create_draft", Capability.HARM_REPRESENTATION_DRAFT, "harm-representation", "create", "CREATE", "DRAFT", "REVIEW_REQUIRED"),
        _contract("harm_representation.revise", Capability.HARM_REPRESENTATION_DRAFT, "harm-representation", "revise", "REVISE", "DRAFT", "REVIEW_REQUIRED", "RESTRICTED", "SUPERSEDED"),
        _contract("harm_review.record", Capability.HARM_REVIEW, "harm-review", "record", "CREATE", "IN_REVIEW", "APPROVED", "REJECTED"),
    )
}

COMMAND_CAPABILITIES: dict[str, Capability] = {
    command_type: contract.capability
    for command_type, contract in COMMAND_CONTRACTS.items()
}


@dataclass(frozen=True, slots=True)
class CommandContext:
    command_id: str
    idempotency_key: str
    principal_id: str
    session_id: str
    permission_snapshot: PermissionSnapshot
    permission_snapshot_ref: ObjectRef
    authority_ref: ObjectRef
    requested_at: datetime
    correlation_id: str

    def __post_init__(self) -> None:
        for name in ("command_id", "idempotency_key", "principal_id", "session_id", "correlation_id"):
            require_nonempty(getattr(self, name), name)
        if self.requested_at.tzinfo is None or self.requested_at.utcoffset() is None:
            raise EHSValidationError("EHS_NAIVE_TIME", "requested_at must be timezone-aware")
        if self.principal_id != self.permission_snapshot.principal_id or self.session_id != self.permission_snapshot.session_id:
            raise EHSValidationError("EHS_COMMAND_PRINCIPAL_MISMATCH", "command and permission snapshot differ")
        if (
            self.permission_snapshot_ref.kind != "permission-snapshot"
            or self.permission_snapshot_ref.object_id != self.permission_snapshot.snapshot_id
            or self.permission_snapshot_ref.revision != 1
            or self.permission_snapshot_ref.sha256 != content_sha256(self.permission_snapshot)
        ):
            raise EHSValidationError("EHS_PERMISSION_SNAPSHOT_REF_MISMATCH", "snapshot ref is not exact")
        if self.authority_ref not in self.permission_snapshot.source_refs:
            raise EHSValidationError("EHS_COMMAND_AUTHORITY_MISMATCH", "authority is outside permission snapshot")


@dataclass(frozen=True, slots=True)
class CommandReceipt:
    receipt_id: str
    command_id: str
    command_type: str
    operation: str
    capability: str
    status: str
    outcome: str
    object_ref: ObjectRef
    permission_snapshot_ref: ObjectRef
    authority_ref: ObjectRef
    recorded_at: datetime
    correlation_id: str
    parameters_sha256: str
    canonical_schema_id: str
    canonical_schema_sha256: str
    canonical_payload_sha256: str


def _validate_revision_mode(
    contract: CommandContract,
    *,
    kind: str,
    object_id: str,
    revision: int,
    predecessor_ref: ObjectRef | None,
) -> None:
    if revision < 1:
        raise EHSValidationError("EHS_INVALID_REVISION", "revision must be >= 1")
    if revision == 1:
        if predecessor_ref is not None:
            raise EHSValidationError("EHS_INVALID_PREDECESSOR", "revision 1 has no predecessor")
        if contract.revision_mode == "REVISE":
            raise EHSValidationError("EHS_COMMAND_REVISION_REQUIRED", contract.command_type)
        return
    if contract.revision_mode == "CREATE":
        raise EHSValidationError("EHS_COMMAND_CREATE_REVISION_INVALID", contract.command_type)
    if (
        predecessor_ref is None
        or predecessor_ref.kind != kind
        or predecessor_ref.object_id != object_id
        or predecessor_ref.revision != revision - 1
    ):
        raise EHSValidationError(
            "EHS_COMMAND_PREDECESSOR_MISMATCH",
            "revision requires the same kind/identity and immediately prior revision",
        )


def _validate_status(contract: CommandContract, binding: CanonicalContractBinding) -> None:
    if contract.status_field is None:
        return
    payload = binding.payload_dict()
    status = payload.get(contract.status_field)
    if status not in contract.allowed_statuses:
        raise EHSValidationError(
            "EHS_COMMAND_STATUS_MISMATCH",
            f"{contract.command_type} cannot write {contract.status_field}={status!r}",
        )


class EHSCommandService:
    """One governed command boundary; all writes persist canonical payloads."""

    def __init__(self, store: EHSObjectStore, authorizer: Authorizer | None = None) -> None:
        self.store = store
        self.authorizer = authorizer or Authorizer()
        self._idempotency: dict[str, tuple[str, str, CommandReceipt]] = {}
        self._lock = RLock()

    def append(
        self,
        *,
        command_type: str,
        kind: str,
        object_id: str,
        revision: int,
        value: Any,
        context: CommandContext,
        predecessor_ref: ObjectRef | None = None,
    ) -> CommandReceipt:
        contract = COMMAND_CONTRACTS.get(command_type)
        if contract is None:
            raise EHSValidationError("EHS_COMMAND_NOT_SUPPORTED", command_type)

        # Authorization precedes payload diagnostics and is still required for
        # idempotent replay; possession of a prior key is not authority.
        self.authorizer.require(
            context.permission_snapshot,
            contract.capability,
            object_id,
            at=context.requested_at,
        )
        if kind != contract.kind:
            raise EHSValidationError(
                "EHS_COMMAND_KIND_MISMATCH",
                f"{command_type} requires {contract.kind}, got {kind}",
            )
        _validate_revision_mode(
            contract,
            kind=kind,
            object_id=object_id,
            revision=revision,
            predecessor_ref=predecessor_ref,
        )
        validate_domain_identity(kind, value, object_id=object_id, revision=revision)
        binding = validate_domain_object(
            kind,
            value,
            operation=contract.operation,
            at=context.requested_at,
        )
        _validate_status(contract, binding)
        self._validate_resolved_invariants(kind=kind, value=value, context=context)

        parameters_digest = content_sha256(
            {
                "command_type": command_type,
                "operation": contract.operation,
                "capability": contract.capability.value,
                "kind": kind,
                "object_id": object_id,
                "revision": revision,
                "typed_value_sha256": content_sha256(value),
                "canonical_payload_sha256": binding.payload_sha256,
                "canonical_schema_sha256": binding.schema_sha256,
                "predecessor_ref": predecessor_ref,
                "principal_id": context.principal_id,
                "session_id": context.session_id,
                "permission_snapshot_ref": context.permission_snapshot_ref,
                "authority_ref": context.authority_ref,
            }
        )
        with self._lock:
            prior = self._idempotency.get(context.idempotency_key)
            if prior is not None:
                prior_command, prior_digest, receipt = prior
                if prior_command != command_type or prior_digest != parameters_digest:
                    raise EHSValidationError("EHS_IDEMPOTENCY_CONFLICT", context.idempotency_key)
                return receipt
            append_receipt: AppendReceipt = self.store.append_canonical(
                kind=kind,
                object_id=object_id,
                revision=revision,
                value=value,
                canonical_binding=binding,
                operation=contract.operation,
                at=context.requested_at,
                predecessor_ref=predecessor_ref,
            )
            recorded = utc_now()
            receipt = CommandReceipt(
                receipt_id=f"ehs-receipt-{content_sha256((context.command_id, append_receipt.ref, binding.payload_sha256))[:24]}",
                command_id=context.command_id,
                command_type=command_type,
                operation=contract.operation,
                capability=contract.capability.value,
                status="COMPLETED",
                outcome="COMMITTED",
                object_ref=append_receipt.ref,
                permission_snapshot_ref=context.permission_snapshot_ref,
                authority_ref=context.authority_ref,
                recorded_at=recorded,
                correlation_id=context.correlation_id,
                parameters_sha256=parameters_digest,
                canonical_schema_id=binding.schema_id,
                canonical_schema_sha256=binding.schema_sha256,
                canonical_payload_sha256=binding.payload_sha256,
            )
            self._idempotency[context.idempotency_key] = (command_type, parameters_digest, receipt)
            return receipt

    def _validate_resolved_invariants(
        self, *, kind: str, value: Any, context: CommandContext
    ) -> None:
        """Enforce cross-object rules before any authoritative append."""

        if kind == "claim-policy":
            from ..policy.claim_policy import ClaimPolicy

            if not isinstance(value, ClaimPolicy) or value.authority_ref != context.authority_ref:
                raise EHSValidationError(
                    "EHS_CLAIM_POLICY_AUTHORITY_MISMATCH",
                    "active claim policy must bind the command authority",
                )
        if kind == "review-record":
            from ..review.assignment import ReviewAssignment, ReviewSubmission
            from ..review.disposition import Adjudication, ReviewRecord, ReviewReport

            if not isinstance(value, ReviewRecord) or value.submission_ref is None:
                raise EHSValidationError(
                    "EHS_REVIEW_RECORD_CHAIN_INCOMPLETE",
                    "closed review record requires an exact submission",
                )
            try:
                submission = self.store.resolve(value.submission_ref)
                assignment = self.store.resolve(value.assignment_ref)
                report = self.store.resolve(value.report_ref)
                adjudication = self.store.resolve(value.adjudication_ref)
            except KeyError as exc:
                raise EHSValidationError(
                    "EHS_REVIEW_RECORD_CHAIN_UNRESOLVED", value.review_record_id
                ) from exc
            if not (
                isinstance(submission, ReviewSubmission)
                and isinstance(assignment, ReviewAssignment)
                and isinstance(report, ReviewReport)
                and isinstance(adjudication, Adjudication)
            ):
                raise EHSValidationError(
                    "EHS_REVIEW_RECORD_CHAIN_TYPE_INVALID", value.review_record_id
                )
            value.validate_exact_chain(
                submission=submission,
                assignment=assignment,
                report=report,
                adjudication=adjudication,
            )
