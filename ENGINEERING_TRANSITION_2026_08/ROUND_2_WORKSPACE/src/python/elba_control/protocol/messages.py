from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from types import MappingProxyType
from typing import Any, Mapping

from elba_world_runtime.canonical_json import canonical_bytes, canonical_sha256

from ..contracts import (
    COMMAND_ENVELOPE_SCHEMA,
    COMMAND_RESULT_SCHEMA,
    require_object_ref,
    typed_ref_document,
    validate_document,
)
from .command_actions import COMMAND_ACTIONS
from .errors import ControlError, ErrorDescriptor, MALFORMED_FRAME

sha256_json = canonical_sha256


def requested_action_for(command_type: str) -> str:
    """Return the closed capability name bound to one route command."""

    try:
        return COMMAND_ACTIONS[command_type]
    except (KeyError, TypeError) as exc:
        raise ControlError(
            ErrorDescriptor(
                "EW-PROTO-404-ROUTE_NOT_FOUND",
                "ROUTE_NOT_FOUND",
                "Unknown commands have no authorization capability binding.",
                details={"command_type": str(command_type)},
            )
        ) from exc


@dataclass(frozen=True, slots=True)
class CommandEnvelope:
    command_id: str
    command_type: str
    idempotency_key: str
    requested_action: str
    target_subject_ref: Mapping[str, Any]
    target_lane: str
    branch_ref: Mapping[str, Any]
    realization_ref: Mapping[str, Any]
    expected_snapshot_id: str
    expected_revision: int
    principal_ref: Mapping[str, Any]
    session_ref: Mapping[str, Any]
    permission_context_ref: Mapping[str, Any]
    authority_refs: tuple[Mapping[str, Any], ...]
    qualification_refs: tuple[Mapping[str, Any], ...]
    input_refs: tuple[Mapping[str, Any], ...]
    parameters: Mapping[str, Any]
    parameters_sha256: str
    requested_at: str
    not_after: str
    nonce: str
    dry_run: bool
    write_plan_hash: str | None
    confirmation_token: str | None
    correlation_id: str
    signature: Mapping[str, Any]

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "CommandEnvelope":
        if not isinstance(value, Mapping):
            raise ControlError(MALFORMED_FRAME)
        document = dict(value)
        validate_document(
            COMMAND_ENVELOPE_SCHEMA,
            document,
            summary="Command envelope does not conform to the canonical WP01 contract.",
        )
        for field_name in (
            "target_subject_ref",
            "branch_ref",
            "realization_ref",
            "principal_ref",
            "session_ref",
            "permission_context_ref",
        ):
            require_object_ref(document[field_name], field=field_name)
        for collection_name in ("authority_refs", "qualification_refs", "input_refs"):
            for index, item in enumerate(document[collection_name]):
                require_object_ref(item, field=f"{collection_name}[{index}]")
        if canonical_sha256(document["parameters"]) != document["parameters_sha256"]:
            raise ControlError(
                ErrorDescriptor(
                    "EW-INTEGRITY-422-PARAMETERS_HASH_MISMATCH",
                    "PARAMETERS_HASH_MISMATCH",
                    "Command parameter hash does not match canonical parameters.",
                )
            )
        try:
            requested = datetime.fromisoformat(str(document["requested_at"]).replace("Z", "+00:00"))
            expiry = datetime.fromisoformat(str(document["not_after"]).replace("Z", "+00:00"))
        except ValueError as exc:
            raise ControlError(MALFORMED_FRAME) from exc
        if requested.tzinfo is None or expiry.tzinfo is None or expiry < requested:
            raise ControlError(MALFORMED_FRAME)
        if expiry <= datetime.now(timezone.utc):
            raise ControlError(
                ErrorDescriptor(
                    "EW-AUTH-403-COMMAND_EXPIRED",
                    "COMMAND_EXPIRED",
                    "Command deadline has expired.",
                )
            )
        return cls(
            command_id=str(document["command_id"]),
            command_type=str(document["command_type"]),
            idempotency_key=str(document["idempotency_key"]),
            requested_action=str(document["requested_action"]),
            target_subject_ref=MappingProxyType(dict(document["target_subject_ref"])),
            target_lane=str(document["target_lane"]),
            branch_ref=MappingProxyType(dict(document["branch_ref"])),
            realization_ref=MappingProxyType(dict(document["realization_ref"])),
            expected_snapshot_id=str(document["expected_snapshot_id"]),
            expected_revision=int(document["expected_revision"]),
            principal_ref=MappingProxyType(dict(document["principal_ref"])),
            session_ref=MappingProxyType(dict(document["session_ref"])),
            permission_context_ref=MappingProxyType(dict(document["permission_context_ref"])),
            authority_refs=tuple(MappingProxyType(dict(item)) for item in document["authority_refs"]),
            qualification_refs=tuple(MappingProxyType(dict(item)) for item in document["qualification_refs"]),
            input_refs=tuple(MappingProxyType(dict(item)) for item in document["input_refs"]),
            parameters=MappingProxyType(dict(document["parameters"])),
            parameters_sha256=str(document["parameters_sha256"]),
            requested_at=str(document["requested_at"]),
            not_after=str(document["not_after"]),
            nonce=str(document["nonce"]),
            dry_run=bool(document["dry_run"]),
            write_plan_hash=document["write_plan_hash"],
            confirmation_token=document["confirmation_token"],
            correlation_id=str(document["correlation_id"]),
            signature=MappingProxyType(dict(document["signature"])),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "command_id": self.command_id,
            "command_type": self.command_type,
            "idempotency_key": self.idempotency_key,
            "requested_action": self.requested_action,
            "target_subject_ref": dict(self.target_subject_ref),
            "target_lane": self.target_lane,
            "branch_ref": dict(self.branch_ref),
            "realization_ref": dict(self.realization_ref),
            "expected_snapshot_id": self.expected_snapshot_id,
            "expected_revision": self.expected_revision,
            "principal_ref": dict(self.principal_ref),
            "session_ref": dict(self.session_ref),
            "permission_context_ref": dict(self.permission_context_ref),
            "authority_refs": [dict(item) for item in self.authority_refs],
            "qualification_refs": [dict(item) for item in self.qualification_refs],
            "input_refs": [dict(item) for item in self.input_refs],
            "parameters": dict(self.parameters),
            "parameters_sha256": self.parameters_sha256,
            "requested_at": self.requested_at,
            "not_after": self.not_after,
            "nonce": self.nonce,
            "dry_run": self.dry_run,
            "write_plan_hash": self.write_plan_hash,
            "confirmation_token": self.confirmation_token,
            "correlation_id": self.correlation_id,
            "signature": dict(self.signature),
        }

    @property
    def unsigned_document(self) -> dict[str, Any]:
        document = self.to_dict()
        document.pop("signature")
        return document

    @property
    def idempotency_binding(self) -> str:
        return canonical_sha256(
            {
                "command_type": self.command_type,
                "requested_action": self.requested_action,
                "target_subject_ref": self.target_subject_ref,
                "target_lane": self.target_lane,
                "branch_ref": self.branch_ref,
                "realization_ref": self.realization_ref,
                "principal_ref": self.principal_ref,
                "session_ref": self.session_ref,
                "permission_context_ref": self.permission_context_ref,
                "expected_snapshot_id": self.expected_snapshot_id,
                "expected_revision": self.expected_revision,
                "authority_refs": self.authority_refs,
                "qualification_refs": self.qualification_refs,
                "input_refs": self.input_refs,
                "parameters_sha256": self.parameters_sha256,
                "write_plan_hash": self.write_plan_hash,
                "confirmation_token": self.confirmation_token,
            }
        )

    @property
    def confirmation_binding(self) -> str:
        material = self.unsigned_document
        # The token is the digest being computed; every other signed command
        # field is material, including lane, branch, realization, checkpoint
        # refs, authority/qualification refs, action, nonce and deadline.
        material.pop("confirmation_token")
        return canonical_sha256(material)


@dataclass(frozen=True, slots=True)
class CommandResult:
    command_id: str
    correlation_id: str
    status: str
    outcome: str | None
    error_code: str | None
    validation_receipt_ref: Mapping[str, Any] | None
    authorization_decision_ref: Mapping[str, Any] | None
    execution_ref: Mapping[str, Any] | None
    committed_revision_refs: tuple[Mapping[str, Any], ...] = field(default_factory=tuple)
    audit_receipt_ref: Mapping[str, Any] | None = None
    pre_state_ref: Mapping[str, Any] | None = None
    post_state_ref: Mapping[str, Any] | None = None
    changed_destinations: tuple[str, ...] = field(default_factory=tuple)
    started_at: str = "1970-01-01T00:00:00Z"
    completed_at: str = "1970-01-01T00:00:00Z"
    executor_ref: Mapping[str, Any] | None = None
    write_plan: Mapping[str, Any] | tuple[Mapping[str, Any], ...] | None = None
    write_plan_hash: str | None = None

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "CommandResult":
        document = dict(value)
        validate_document(COMMAND_RESULT_SCHEMA, document)
        result = cls(
            command_id=str(document["command_id"]),
            correlation_id=str(document["correlation_id"]),
            status=str(document["status"]),
            outcome=document["outcome"],
            error_code=document["error_code"],
            write_plan=(
                tuple(dict(item) for item in document["write_plan"])
                if isinstance(document["write_plan"], list)
                else (None if document["write_plan"] is None else dict(document["write_plan"]))
            ),
            write_plan_hash=document["write_plan_hash"],
            validation_receipt_ref=document["validation_receipt_ref"],
            authorization_decision_ref=document["authorization_decision_ref"],
            execution_ref=document["execution_ref"],
            committed_revision_refs=tuple(document["committed_revision_refs"]),
            audit_receipt_ref=document["audit_receipt_ref"],
            pre_state_ref=document["pre_state_ref"],
            post_state_ref=document["post_state_ref"],
            changed_destinations=tuple(document["changed_destinations"]),
            started_at=str(document["started_at"]),
            completed_at=str(document["completed_at"]),
            executor_ref=document["executor_ref"],
        )
        # Keep the runtime boundary fail-closed even when a reduced schema
        # engine does not implement every conditional JSON Schema keyword.
        result.to_dict()
        return result

    def to_dict(self) -> dict[str, Any]:
        if self.audit_receipt_ref is None or self.executor_ref is None:
            raise ValueError("command result requires exact audit receipt and executor refs")
        if self.write_plan is None:
            write_plan: Any = None
        elif isinstance(self.write_plan, tuple):
            write_plan = [dict(item) for item in self.write_plan]
        else:
            write_plan = dict(self.write_plan)
        if (write_plan is None) != (self.write_plan_hash is None):
            raise ValueError("write plan and write plan hash must be both present or both null")
        if write_plan is not None and canonical_sha256(write_plan) != self.write_plan_hash:
            raise ValueError("command result write plan hash is not the exact canonical plan digest")
        if self.status in {"ACCEPTED", "REJECTED", "CONFLICT"} and write_plan is not None:
            raise ValueError(f"{self.status} command result cannot carry a write plan")
        value = {
            "command_id": self.command_id,
            "correlation_id": self.correlation_id,
            "status": self.status,
            "outcome": self.outcome,
            "error_code": self.error_code,
            "write_plan": write_plan,
            "write_plan_hash": self.write_plan_hash,
            "validation_receipt_ref": None if self.validation_receipt_ref is None else typed_ref_document(self.validation_receipt_ref),
            "authorization_decision_ref": None if self.authorization_decision_ref is None else typed_ref_document(self.authorization_decision_ref),
            "execution_ref": None if self.execution_ref is None else typed_ref_document(self.execution_ref),
            "committed_revision_refs": [typed_ref_document(item) for item in self.committed_revision_refs],
            "audit_receipt_ref": typed_ref_document(self.audit_receipt_ref),
            "pre_state_ref": None if self.pre_state_ref is None else typed_ref_document(self.pre_state_ref),
            "post_state_ref": None if self.post_state_ref is None else typed_ref_document(self.post_state_ref),
            "changed_destinations": list(self.changed_destinations),
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "executor_ref": typed_ref_document(self.executor_ref),
        }
        validate_document(COMMAND_RESULT_SCHEMA, value)
        return value
