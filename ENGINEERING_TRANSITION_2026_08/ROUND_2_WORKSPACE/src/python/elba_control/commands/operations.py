from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Protocol

from elba_world_runtime.canonical_json import canonical_sha256
from elba_world_runtime.identity import TypedRef

from ..contracts import require_object_ref
from ..protocol.errors import ControlError, ErrorDescriptor
from .tranche_admission import AdmissionEvidenceRegistry, SuccessorTrancheAdmissionInput, evaluate_successor_tranche_admission


class SuccessorRuntime(Protocol):
    def submit_execution(self, request: Mapping[str, Any]) -> Mapping[str, Any]: ...
    def cancel_at_safe_boundary(self, execution_ref: Mapping[str, Any]) -> Mapping[str, Any]: ...


class LegacyRuntime(Protocol):
    def request(self, command_type: str, request: Mapping[str, Any]) -> Mapping[str, Any]: ...


@dataclass(frozen=True, slots=True)
class VerifiedExecutionGateBinding:
    """Adapter-resolved operational authority; never accepted from command JSON."""

    gate_ref: TypedRef
    governed_subject_ref: TypedRef
    verification_receipt_ref: TypedRef
    permitted_commands: frozenset[str]

    def permits(self, command_type: str, subject_ref: TypedRef) -> bool:
        return (
            command_type in self.permitted_commands
            and self.governed_subject_ref == subject_ref
            and self.gate_ref.ref_type == "object"
            and self.verification_receipt_ref.ref_type == "object"
        )


class OperationsCommandGateway:
    """Successor admission and runtime gateway.  No EHS dependency is accepted."""

    def __init__(
        self,
        runtime: SuccessorRuntime | None = None,
        *,
        legacy_runtime: LegacyRuntime | None = None,
        execution_gate_binding: VerifiedExecutionGateBinding | None = None,
        admission_registry: AdmissionEvidenceRegistry | None = None,
    ) -> None:
        self.runtime = runtime
        self.legacy_runtime = legacy_runtime
        self.execution_gate_binding = execution_gate_binding
        self.admission_registry = admission_registry or AdmissionEvidenceRegistry()

    def preflight(self, inputs: SuccessorTrancheAdmissionInput) -> dict[str, Any]:
        decision = evaluate_successor_tranche_admission(inputs, self.admission_registry)
        return {
            "status": "COMPLETED",
            "outcome": "NO_OP",
            "admission": {
                "decision": decision.decision,
                "reason_keys": list(decision.reason_keys),
                "binding_sha256": decision.binding_sha256,
                "admitted_refs": list(decision.admitted_refs),
                "verification_receipt_refs": list(decision.verification_receipt_refs),
                "ignored_non_execution_inputs": list(decision.ignored_non_execution_inputs),
            },
            "changed_destinations": [],
        }

    def start(
        self,
        inputs: SuccessorTrancheAdmissionInput,
        request: Mapping[str, Any],
        *,
        target_subject_ref: Mapping[str, Any],
        dry_run: bool,
        confirmed_write_plan_hash: str | None = None,
    ) -> dict[str, Any]:
        preflight = self.preflight(inputs)
        if preflight["admission"]["decision"] != "ALLOW":
            raise ControlError(ErrorDescriptor("EW-EXEC-403-ADMISSION_DENIED", "ADMISSION_DENIED", "Successor execution admission was denied.", details={"reasons": preflight["admission"]["reason_keys"]}))
        write_plan = {
            "boundary_id": "SUCCESSOR_EXECUTION_STORE",
            "command_type": "world_execution.start",
            "target_subject_ref": dict(target_subject_ref),
            "admission_binding_sha256": preflight["admission"]["binding_sha256"],
            "request_sha256": canonical_sha256(request),
        }
        write_plan_hash = canonical_sha256(write_plan)
        if dry_run:
            return {**preflight, "write_plan": write_plan, "write_plan_hash": write_plan_hash}
        if confirmed_write_plan_hash != write_plan_hash:
            raise ControlError(ErrorDescriptor("EW-WB-409-WRITE_PLAN_CHANGED", "WRITE_PLAN_CHANGED", "Fresh successor execution plan differs from the confirmed plan."))
        if self.runtime is None:
            raise ControlError(ErrorDescriptor("EW-COMP-503-SUCCESSOR_RUNTIME_UNAVAILABLE", "SUCCESSOR_RUNTIME_UNAVAILABLE", "The successor runtime adapter is unavailable."))
        result = dict(self.runtime.submit_execution(request))
        return {"status": "ACCEPTED", "outcome": None, "execution_ref": result.get("execution_ref"), "changed_destinations": ["SUCCESSOR_EXECUTION_STORE"]}

    def cancel_safe_boundary(
        self,
        execution_ref: Mapping[str, Any],
        *,
        dry_run: bool,
        confirmed_write_plan_hash: str | None = None,
    ) -> dict[str, Any]:
        subject_ref = require_object_ref(execution_ref, field="execution_ref")
        if self.execution_gate_binding is None or not self.execution_gate_binding.permits(
            "world_execution.cancel_safe_boundary", subject_ref
        ):
            raise ControlError(ErrorDescriptor("EW-EXEC-403-ADMISSION_DENIED", "ADMISSION_DENIED", "An exact verified execution gate binding is required for cancellation."))
        write_plan = {
            "boundary_id": "SUCCESSOR_EXECUTION_STORE",
            "command_type": "world_execution.cancel_safe_boundary",
            "execution_ref": subject_ref.to_dict(),
        }
        write_plan_hash = canonical_sha256(write_plan)
        if dry_run:
            return {
                "status": "COMPLETED",
                "outcome": "NO_OP",
                "write_plan": write_plan,
                "write_plan_hash": write_plan_hash,
                "changed_destinations": [],
            }
        if confirmed_write_plan_hash != write_plan_hash:
            raise ControlError(ErrorDescriptor("EW-WB-409-WRITE_PLAN_CHANGED", "WRITE_PLAN_CHANGED", "Fresh cancellation plan differs from the confirmed plan."))
        if self.runtime is None:
            raise ControlError(ErrorDescriptor("EW-COMP-503-SUCCESSOR_RUNTIME_UNAVAILABLE", "SUCCESSOR_RUNTIME_UNAVAILABLE", "The successor runtime adapter is unavailable."))
        result = dict(self.runtime.cancel_at_safe_boundary(execution_ref))
        return {"status": "COMPLETED", "outcome": result.get("outcome", "STOPPED_SAFE_BOUNDARY"), "changed_destinations": ["SUCCESSOR_EXECUTION_STORE"]}

    def validate_legacy_package(self, package_kind: str, package: Mapping[str, Any]) -> dict[str, Any]:
        payload = package.get("payload")
        expected = package.get("payload_sha256")
        if not isinstance(payload, Mapping) or not isinstance(expected, str) or canonical_sha256(payload) != expected:
            raise ControlError(ErrorDescriptor("EW-HASH-422-CONTENT_MISMATCH", "HASH_MISMATCH", "Legacy package content does not match its exact declared digest."))
        return {
            "status": "COMPLETED",
            "outcome": "NO_OP",
            "package_kind": package_kind,
            "payload_sha256": expected,
            "historical_only": True,
            "reusable_authority": False,
            "changed_destinations": [],
        }

    def request_legacy(
        self,
        command_type: str,
        request: Mapping[str, Any],
        *,
        dry_run: bool,
        confirmed_write_plan_hash: str | None = None,
    ) -> dict[str, Any]:
        try:
            controller_ref = require_object_ref(request.get("controller_ref"), field="controller_ref")
        except (ControlError, TypeError):
            raise ControlError(ErrorDescriptor("EW-EXEC-403-ADMISSION_DENIED", "ADMISSION_DENIED", "Legacy requests require an exact controller ref and verified gate binding.")) from None
        if self.execution_gate_binding is None or not self.execution_gate_binding.permits(command_type, controller_ref):
            raise ControlError(ErrorDescriptor("EW-EXEC-403-ADMISSION_DENIED", "ADMISSION_DENIED", "Legacy request gate is not verified for the exact controller subject."))
        write_plan = {
            "boundary_id": "LEGACY_GATEWAY_OWNED_ROOT",
            "command_type": command_type,
            "controller_ref": controller_ref.to_dict(),
            "request_sha256": canonical_sha256(request),
        }
        write_plan_hash = canonical_sha256(write_plan)
        if dry_run:
            return {
                "status": "COMPLETED",
                "outcome": "NO_OP",
                "legacy_command": command_type,
                "write_plan": write_plan,
                "write_plan_hash": write_plan_hash,
                "changed_destinations": [],
            }
        if confirmed_write_plan_hash != write_plan_hash:
            raise ControlError(ErrorDescriptor("EW-WB-409-WRITE_PLAN_CHANGED", "WRITE_PLAN_CHANGED", "Fresh legacy gateway plan differs from the confirmed plan."))
        if self.legacy_runtime is None:
            raise ControlError(ErrorDescriptor("EW-CAP-503-GATEWAY_NOT_CONFIGURED", "GATEWAY_NOT_CONFIGURED", "No separately bound legacy runtime gateway is configured."))
        result = dict(self.legacy_runtime.request(command_type, request))
        return {"status": str(result.get("status", "ACCEPTED")), "outcome": result.get("outcome"), "changed_destinations": list(result.get("changed_destinations", ["LEGACY_GATEWAY_OWNED_ROOT"]))}
