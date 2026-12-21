from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timezone
from typing import Any, Callable, Mapping

from elba_world_runtime.canonical_json import canonical_sha256

from ..audit.receipts import AuditReceiptService
from ..contracts import typed_ref_document
from ..protocol.errors import ACCESS_DENIED, CONFLICT, SNAPSHOT_STALE, ControlError, ErrorDescriptor
from ..protocol.messages import CommandEnvelope, CommandResult, requested_action_for
from ..security.authorization import AuthorizationEvaluator
from ..security.signatures import CommandSignatureVerifier
from .idempotency import DurableIdempotencyStore
from .write_plan import (
    PLAN_PRODUCING_VALIDATORS,
    PLAN_REQUIRED_COMMANDS,
    NULL_PLAN_ZERO_WRITE_COMMANDS,
    ZERO_DOMAIN_WRITE_COMMANDS,
    command_family,
    commit_command_types,
    planned_parameters_sha256,
)


_CANONICAL_STATUSES = frozenset({"ACCEPTED", "REJECTED", "CONFLICT", "COMPLETED"})
_CANONICAL_OUTCOMES = frozenset({"COMMITTED", "STOPPED_SAFE_BOUNDARY", "NO_OP", "FAILED_ROLLED_BACK"})


def _write_plan_error(summary: str) -> ErrorDescriptor:
    return ErrorDescriptor("EW-WB-409-WRITE_PLAN_CHANGED", "WRITE_PLAN_CHANGED", summary)


class CommandProcessor:
    """One fail-closed command boundary with durable receipts/idempotency."""

    def __init__(
        self,
        *,
        authorization: AuthorizationEvaluator,
        receipts: AuditReceiptService,
        idempotency: DurableIdempotencyStore,
        snapshot_provider: Callable[[], str],
        revision_provider: Callable[[CommandEnvelope], int],
        executor_ref: Mapping[str, Any],
        signature_verifier: CommandSignatureVerifier | None,
        clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
    ) -> None:
        self.authorization = authorization
        self.receipts = receipts
        self.idempotency = idempotency
        self.snapshot_provider = snapshot_provider
        self.revision_provider = revision_provider
        self.executor_ref = dict(executor_ref)
        self.signature_verifier = signature_verifier
        self.clock = clock

    def execute(self, envelope: CommandEnvelope, handler: Callable[[CommandEnvelope], Mapping[str, Any]]) -> CommandResult:
        expected_action = requested_action_for(envelope.command_type)
        if envelope.requested_action != expected_action:
            return self._record_rejection(
                envelope,
                "REJECTED",
                ErrorDescriptor(
                    "EW-AUTH-403-ACCESS_DENIED",
                    "ACCESS_DENIED",
                    "Requested action is not the fixed capability for this command type.",
                    details={"expected_action": expected_action},
                ),
            )
        if self.signature_verifier is None:
            return self._record_rejection(
                envelope,
                "REJECTED",
                ErrorDescriptor(
                    "EW-TRUST-403-SIGNER_UNTRUSTED",
                    "SIGNER_UNTRUSTED",
                    "No command trust policy is configured.",
                ),
            )
        try:
            verified_signature = self.signature_verifier.verify(envelope)
        except ControlError as exc:
            return self._record_rejection(envelope, "REJECTED", exc.descriptor)

        previous = self.idempotency.get(envelope.idempotency_key)
        if previous is not None:
            if previous.binding_sha256 != envelope.idempotency_binding:
                return self._rejection(envelope, "CONFLICT", CONFLICT)
            return previous.result

        current_snapshot = self.snapshot_provider()
        if envelope.expected_snapshot_id != current_snapshot:
            return self._record_rejection(envelope, "CONFLICT", SNAPSHOT_STALE)
        current_revision = self.revision_provider(envelope)
        if envelope.expected_revision != current_revision:
            return self._record_rejection(
                envelope,
                "CONFLICT",
                ErrorDescriptor(
                    "EW-STATE-409-REVISION_CONFLICT",
                    "REVISION_CONFLICT",
                    "Expected revision does not match the exact command subject.",
                    details={"expected_revision": envelope.expected_revision, "current_revision": current_revision},
                ),
            )

        principal_id = str(envelope.principal_ref.get("object_id") or "")
        subject_id = str(envelope.target_subject_ref.get("object_id") or "")
        branch_id = str(envelope.branch_ref.get("object_id") or "")
        decision = self.authorization.evaluate(
            principal_id=principal_id,
            requested_action=envelope.requested_action,
            subject_id=subject_id,
            lane=envelope.target_lane,
            branch_id=branch_id,
            at=self.clock(),
        )
        decision_ref = self.receipts.append(
            "authorization.decision",
            {**asdict(decision), "verified_command_signature": asdict(verified_signature)},
            correlation_id=envelope.correlation_id,
        )
        if decision.decision != "ALLOW":
            return self._record_rejection(
                envelope,
                "REJECTED",
                ACCESS_DENIED,
                authorization_decision_ref=decision_ref,
            )

        validation_receipt_ref: Mapping[str, Any] | None = None
        validation_receipt_binding: Mapping[str, Any] | None = None
        if not envelope.dry_run and envelope.command_type not in ZERO_DOMAIN_WRITE_COMMANDS:
            if not envelope.write_plan_hash or envelope.confirmation_token != envelope.confirmation_binding:
                return self._record_rejection(
                    envelope,
                    "CONFLICT",
                    ErrorDescriptor(
                        "EW-STATE-409-CONFIRMATION_STALE",
                        "CONFIRMATION_STALE",
                        "Commit confirmation is absent or not bound to the exact principal, state and write plan.",
                    ),
                    authorization_decision_ref=decision_ref,
                )
            try:
                validation_receipt_ref, validation_receipt_binding = self._verify_validation_receipt(envelope)
            except ControlError as exc:
                return self._record_rejection(
                    envelope,
                    "CONFLICT",
                    exc.descriptor,
                    authorization_decision_ref=decision_ref,
                )

        started = self.clock().isoformat()
        try:
            outcome = dict(handler(envelope))
            raw_status = str(outcome.pop("status", "COMPLETED"))
            if raw_status == "WRITE_PLAN_READY":
                status = "COMPLETED"
                committed_outcome = "NO_OP"
            elif raw_status == "ACCEPTED":
                status = raw_status
                committed_outcome = outcome.pop("outcome", None)
            else:
                status = raw_status
                committed_outcome = outcome.pop("outcome", "NO_OP" if envelope.dry_run else "COMMITTED")
            error_code = outcome.pop("error_code", None)
            write_plan = outcome.pop("write_plan", None)
            write_plan_hash = outcome.pop("write_plan_hash", None)
            domain_validation_ref = outcome.pop("validation_receipt_ref", None)
            if domain_validation_ref is not None:
                domain_validation_ref = typed_ref_document(domain_validation_ref)
            self._validate_handler_result(
                envelope,
                status=status,
                committed_outcome=committed_outcome,
                error_code=error_code,
                write_plan=write_plan,
                write_plan_hash=write_plan_hash,
            )
        except ControlError as exc:
            return self._record_rejection(
                envelope,
                "REJECTED",
                exc.descriptor,
                authorization_decision_ref=decision_ref,
                started_at=started,
            )
        authoritative_write_plan = write_plan
        authoritative_write_plan_hash = write_plan_hash
        if write_plan is not None:
            if envelope.dry_run or envelope.command_type in PLAN_PRODUCING_VALIDATORS:
                validation_receipt_ref = self._append_validation_receipt(
                    envelope,
                    write_plan=write_plan,
                    write_plan_hash=str(write_plan_hash),
                    domain_validation_receipt_ref=domain_validation_ref,
                )
            elif envelope.write_plan_hash != write_plan_hash:
                return self._record_rejection(
                    envelope,
                    "CONFLICT",
                    _write_plan_error("Fresh commit write plan differs from the confirmed validation plan."),
                    authorization_decision_ref=decision_ref,
                    started_at=started,
                )
        elif domain_validation_ref is not None and validation_receipt_ref is None:
            validation_receipt_ref = typed_ref_document(domain_validation_ref)

        if not envelope.dry_run and envelope.command_type not in ZERO_DOMAIN_WRITE_COMMANDS:
            if validation_receipt_binding is None or validation_receipt_ref is None:
                raise AssertionError("non-zero commit reached its handler without an exact validation receipt")
            authoritative_write_plan = validation_receipt_binding.get("write_plan")
            authoritative_write_plan_hash = validation_receipt_binding.get("write_plan_hash")
            if (
                not isinstance(authoritative_write_plan, (Mapping, list, tuple))
                or not authoritative_write_plan
                or not isinstance(authoritative_write_plan_hash, str)
                or canonical_sha256(authoritative_write_plan) != authoritative_write_plan_hash
                or authoritative_write_plan_hash != envelope.write_plan_hash
            ):
                return self._record_rejection(
                    envelope,
                    "CONFLICT",
                    _write_plan_error("Resolved validation receipt does not contain the exact confirmed authoritative write plan."),
                    authorization_decision_ref=decision_ref,
                    started_at=started,
                )
            if write_plan is not None and (
                write_plan_hash != authoritative_write_plan_hash
                or canonical_sha256(write_plan) != canonical_sha256(authoritative_write_plan)
            ):
                return self._record_rejection(
                    envelope,
                    "CONFLICT",
                    _write_plan_error("Fresh commit write plan differs from the authoritative validation receipt."),
                    authorization_decision_ref=decision_ref,
                    started_at=started,
                )

        # Terminal completed results may expose the authoritative validated
        # plan even when the domain gateway correctly returns only its commit
        # refs.  Asynchronous ACCEPTED results remain plan-null on the wire;
        # their durable completion receipt retains the exact confirmed plan.
        result_write_plan = authoritative_write_plan if status == "COMPLETED" else None
        result_write_plan_hash = authoritative_write_plan_hash if status == "COMPLETED" else None

        wire_plan = (
            tuple(dict(item) for item in result_write_plan)
            if isinstance(result_write_plan, (list, tuple))
            else (None if result_write_plan is None else dict(result_write_plan))
        )
        completed = self.clock().isoformat()
        result_fields = {
            "command_id": envelope.command_id,
            "correlation_id": envelope.correlation_id,
            "status": status,
            "outcome": committed_outcome,
            "error_code": error_code,
            "write_plan": wire_plan,
            "write_plan_hash": result_write_plan_hash,
            "validation_receipt_ref": validation_receipt_ref,
            "authorization_decision_ref": decision_ref,
            "execution_ref": outcome.get("execution_ref"),
            "committed_revision_refs": tuple(outcome.get("committed_revision_refs", ())),
            "pre_state_ref": outcome.get("pre_state_ref"),
            "post_state_ref": outcome.get("post_state_ref"),
            "changed_destinations": tuple(outcome.get("changed_destinations", ())),
            "started_at": started,
            "completed_at": completed,
            "executor_ref": self.executor_ref,
        }
        # Validate the complete canonical wire object before recording a
        # success receipt or replay entry.  The authorization ref is itself a
        # valid placeholder audit ref until command.completed is appended.
        CommandResult(**result_fields, audit_receipt_ref=decision_ref).to_dict()
        receipt_ref = self.receipts.append(
            "command.completed",
            {
                "command_id": envelope.command_id,
                "command_type": envelope.command_type,
                "requested_action": envelope.requested_action,
                "idempotency_binding": envelope.idempotency_binding,
                "parameters_sha256": envelope.parameters_sha256,
                "write_plan": authoritative_write_plan,
                "write_plan_hash": authoritative_write_plan_hash,
                "confirmed_write_plan_hash": (
                    envelope.write_plan_hash
                    if not envelope.dry_run and envelope.command_type not in ZERO_DOMAIN_WRITE_COMMANDS
                    else None
                ),
                "validation_receipt_ref": (
                    dict(validation_receipt_ref)
                    if not envelope.dry_run and envelope.command_type not in ZERO_DOMAIN_WRITE_COMMANDS
                    else None
                ),
                "domain_validation_receipt_ref": domain_validation_ref,
                "expected_snapshot_id": envelope.expected_snapshot_id,
                "expected_revision": envelope.expected_revision,
                "authority_refs": list(envelope.authority_refs),
                "qualification_refs": list(envelope.qualification_refs),
                "input_refs": list(envelope.input_refs),
                "status": status,
                "outcome": committed_outcome,
                "details": outcome,
            },
            correlation_id=envelope.correlation_id,
        )
        result = CommandResult(**result_fields, audit_receipt_ref=receipt_ref)
        # Canonical validation occurs before durable replay state is written.
        result.to_dict()
        self.idempotency.put(envelope.idempotency_key, envelope.idempotency_binding, result)
        return result

    def _validate_handler_result(
        self,
        envelope: CommandEnvelope,
        *,
        status: str,
        committed_outcome: Any,
        error_code: Any,
        write_plan: Any,
        write_plan_hash: Any,
    ) -> None:
        if status not in _CANONICAL_STATUSES or status in {"REJECTED", "CONFLICT"}:
            raise ControlError(
                ErrorDescriptor(
                    "EW-PROTO-422-RESPONSE_INVALID",
                    "RESPONSE_INVALID",
                    "Typed command gateway returned a noncanonical success status.",
                )
            )
        if status == "COMPLETED" and committed_outcome not in _CANONICAL_OUTCOMES:
            raise ControlError(ErrorDescriptor("EW-PROTO-422-RESPONSE_INVALID", "RESPONSE_INVALID", "Completed command has a noncanonical outcome."))
        if status == "ACCEPTED" and committed_outcome is not None:
            raise ControlError(ErrorDescriptor("EW-PROTO-422-RESPONSE_INVALID", "RESPONSE_INVALID", "Accepted command must not assert a terminal outcome."))
        if error_code is not None:
            raise ControlError(ErrorDescriptor("EW-PROTO-422-RESPONSE_INVALID", "RESPONSE_INVALID", "Successful command result cannot carry an error code."))
        if (write_plan is None) != (write_plan_hash is None):
            raise ControlError(_write_plan_error("Typed gateway returned an incomplete write plan binding."))
        if write_plan is not None:
            if not isinstance(write_plan, (Mapping, list, tuple)) or not write_plan:
                raise ControlError(_write_plan_error("Typed gateway returned an empty or noncanonical write plan."))
            if not isinstance(write_plan_hash, str) or canonical_sha256(write_plan) != write_plan_hash:
                raise ControlError(_write_plan_error("Typed gateway write plan hash is not its exact canonical digest."))
        required = (
            envelope.command_type in PLAN_PRODUCING_VALIDATORS
            or envelope.dry_run and envelope.command_type in PLAN_REQUIRED_COMMANDS
        )
        if required and write_plan is None:
            raise ControlError(_write_plan_error("This mutating route did not produce its required authoritative dry-run write plan."))
        if envelope.command_type in NULL_PLAN_ZERO_WRITE_COMMANDS and write_plan is not None:
            raise ControlError(_write_plan_error("A zero-domain-write validator cannot publish a mutation plan."))

    def _append_validation_receipt(
        self,
        envelope: CommandEnvelope,
        *,
        write_plan: Any,
        write_plan_hash: str,
        domain_validation_receipt_ref: Mapping[str, Any] | None,
    ) -> dict[str, Any]:
        source_input_refs = [dict(item) for item in envelope.input_refs]
        binding = {
            "binding_version": "1.0.0",
            "command_family": command_family(envelope.command_type),
            "validation_command_type": envelope.command_type,
            "commit_command_types": list(commit_command_types(envelope.command_type)),
            "requested_action": envelope.requested_action,
            "target_subject_ref": dict(envelope.target_subject_ref),
            "target_lane": envelope.target_lane,
            "branch_ref": dict(envelope.branch_ref),
            "realization_ref": dict(envelope.realization_ref),
            "principal_ref": dict(envelope.principal_ref),
            "session_ref": dict(envelope.session_ref),
            "permission_context_ref": dict(envelope.permission_context_ref),
            "expected_snapshot_id": envelope.expected_snapshot_id,
            "expected_revision": envelope.expected_revision,
            "authority_refs": [dict(item) for item in envelope.authority_refs],
            "qualification_refs": [dict(item) for item in envelope.qualification_refs],
            "source_input_refs": source_input_refs,
            "planned_parameters_sha256": planned_parameters_sha256(envelope.command_type, envelope.parameters),
            "validation_parameters_sha256": envelope.parameters_sha256,
            "write_plan": write_plan,
            "write_plan_hash": write_plan_hash,
            "valid_until": envelope.not_after,
        }
        payload: dict[str, Any] = {
            "binding": binding,
            "binding_sha256": canonical_sha256(binding),
        }
        if domain_validation_receipt_ref is not None:
            payload["domain_validation_receipt_ref"] = typed_ref_document(domain_validation_receipt_ref)
        return self.receipts.append("control.write-plan.validated", payload, correlation_id=envelope.correlation_id)

    def _verify_validation_receipt(self, envelope: CommandEnvelope) -> tuple[dict[str, Any], dict[str, Any]]:
        matches: list[tuple[dict[str, Any], dict[str, Any]]] = []
        for item in envelope.input_refs:
            reference = dict(item)
            if not str(reference.get("object_id") or "").startswith("urn:elba:audit-receipt:"):
                continue
            try:
                record = self.receipts.resolve(reference)
            except ControlError:
                raise
            if record.get("kind") == "control.write-plan.validated":
                payload = record.get("payload")
                binding = payload.get("binding") if isinstance(payload, Mapping) else None
                if (
                    isinstance(binding, Mapping)
                    and binding.get("command_family") == command_family(envelope.command_type)
                    and envelope.command_type in (binding.get("commit_command_types") or ())
                    and binding.get("write_plan_hash") == envelope.write_plan_hash
                ):
                    matches.append((reference, record))
        if len(matches) != 1:
            raise ControlError(_write_plan_error("Commit requires exactly one exact durable control.write-plan.validated receipt in input_refs."))
        reference, record = matches[0]
        payload = record.get("payload")
        if not isinstance(payload, Mapping) or not isinstance(payload.get("binding"), Mapping):
            raise ControlError(_write_plan_error("Validation receipt payload is malformed."))
        binding = dict(payload["binding"])
        if payload.get("binding_sha256") != canonical_sha256(binding):
            raise ControlError(_write_plan_error("Validation receipt binding digest is invalid."))
        try:
            valid_until = datetime.fromisoformat(str(binding["valid_until"]).replace("Z", "+00:00"))
        except (KeyError, ValueError) as exc:
            raise ControlError(_write_plan_error("Validation receipt expiry is malformed.")) from exc
        residual_input_refs = [dict(item) for item in envelope.input_refs if dict(item) != reference]
        expected = {
            "command_family": command_family(envelope.command_type),
            "commit_command": envelope.command_type,
            "target_subject_ref": dict(envelope.target_subject_ref),
            "target_lane": envelope.target_lane,
            "branch_ref": dict(envelope.branch_ref),
            "realization_ref": dict(envelope.realization_ref),
            "principal_ref": dict(envelope.principal_ref),
            "session_ref": dict(envelope.session_ref),
            "permission_context_ref": dict(envelope.permission_context_ref),
            "expected_snapshot_id": envelope.expected_snapshot_id,
            "expected_revision": envelope.expected_revision,
            "authority_refs": [dict(item) for item in envelope.authority_refs],
            "qualification_refs": [dict(item) for item in envelope.qualification_refs],
            "source_input_refs": residual_input_refs,
            "planned_parameters_sha256": planned_parameters_sha256(envelope.command_type, envelope.parameters),
            "write_plan_hash": envelope.write_plan_hash,
        }
        actual = {
            "command_family": binding.get("command_family"),
            "commit_command": envelope.command_type if envelope.command_type in binding.get("commit_command_types", []) else None,
            "target_subject_ref": binding.get("target_subject_ref"),
            "target_lane": binding.get("target_lane"),
            "branch_ref": binding.get("branch_ref"),
            "realization_ref": binding.get("realization_ref"),
            "principal_ref": binding.get("principal_ref"),
            "session_ref": binding.get("session_ref"),
            "permission_context_ref": binding.get("permission_context_ref"),
            "expected_snapshot_id": binding.get("expected_snapshot_id"),
            "expected_revision": binding.get("expected_revision"),
            "authority_refs": binding.get("authority_refs"),
            "qualification_refs": binding.get("qualification_refs"),
            "source_input_refs": binding.get("source_input_refs"),
            "planned_parameters_sha256": binding.get("planned_parameters_sha256"),
            "write_plan_hash": binding.get("write_plan_hash"),
        }
        if actual != expected or valid_until <= self.clock():
            raise ControlError(_write_plan_error("Validation receipt is stale or differs from the exact commit subject, state, parameters or plan."))
        write_plan = binding.get("write_plan")
        write_plan_hash = binding.get("write_plan_hash")
        if (
            not isinstance(write_plan, (Mapping, list, tuple))
            or not write_plan
            or not isinstance(write_plan_hash, str)
            or canonical_sha256(write_plan) != write_plan_hash
        ):
            raise ControlError(_write_plan_error("Validation receipt authoritative write plan is malformed or hash-inconsistent."))
        return typed_ref_document(reference), binding

    def _record_rejection(
        self,
        envelope: CommandEnvelope,
        status: str,
        descriptor: ErrorDescriptor,
        *,
        authorization_decision_ref: Mapping[str, Any] | None = None,
        started_at: str | None = None,
    ) -> CommandResult:
        result = self._rejection(
            envelope,
            status,
            descriptor,
            authorization_decision_ref=authorization_decision_ref,
            started_at=started_at,
        )
        if self.idempotency.get(envelope.idempotency_key) is None:
            self.idempotency.put(envelope.idempotency_key, envelope.idempotency_binding, result)
        return result

    def _rejection(
        self,
        envelope: CommandEnvelope,
        status: str,
        descriptor: ErrorDescriptor,
        *,
        authorization_decision_ref: Mapping[str, Any] | None = None,
        started_at: str | None = None,
    ) -> CommandResult:
        completed = self.clock().isoformat()
        receipt_ref = self.receipts.append(
            "command.rejected",
            {
                "command_id": envelope.command_id,
                "command_type": envelope.command_type,
                "requested_action": envelope.requested_action,
                "error": descriptor.to_dict(),
                "zero_domain_writes": True,
            },
            correlation_id=envelope.correlation_id,
        )
        result = CommandResult(
            command_id=envelope.command_id,
            correlation_id=envelope.correlation_id,
            status=status,
            outcome=None,
            error_code=descriptor.code,
            write_plan=None,
            write_plan_hash=None,
            validation_receipt_ref=None,
            authorization_decision_ref=authorization_decision_ref,
            execution_ref=None,
            audit_receipt_ref=receipt_ref,
            changed_destinations=(),
            started_at=started_at or completed,
            completed_at=completed,
            executor_ref=self.executor_ref,
        )
        result.to_dict()
        return result
