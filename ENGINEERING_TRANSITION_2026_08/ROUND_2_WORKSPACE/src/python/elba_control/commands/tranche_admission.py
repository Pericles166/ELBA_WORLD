"""Exact successor-tranche admission; legacy research inputs are excluded."""

from __future__ import annotations

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Iterable, Mapping

from elba_world_runtime.canonical_json import canonical_sha256
from elba_world_runtime.identity import TypedRef

from ..contracts import typed_ref, typed_ref_document


REQUIRED_BINDINGS = (
    "execution_authority",
    "controller_runtime",
    "simulation_qualification",
    "branch",
    "run_profile",
    "input_checkpoint",
)

_VALID_STATUS = {
    "execution_authority": frozenset({"ACTIVE"}),
    "controller_runtime": frozenset({"EXACT_BOUND", "QUALIFIED"}),
    "simulation_qualification": frozenset({"PASS", "ACTIVE"}),
    "branch": frozenset({"ACTIVE"}),
    "run_profile": frozenset({"ACTIVE"}),
    "input_checkpoint": frozenset({"AVAILABLE", "ACTIVE"}),
}


@dataclass(frozen=True, slots=True)
class AdmissionEvidence:
    evidence_id: str
    revision_id: str
    binding_kind: str
    subject_ref: TypedRef
    status: str
    admission_set_sha256: str
    verification_receipt_ref: TypedRef
    action: str | None = None
    profile: str | None = None
    provenance_refs: tuple[TypedRef, ...] = ()

    def __post_init__(self) -> None:
        if self.binding_kind not in REQUIRED_BINDINGS:
            raise ValueError("unknown admission binding kind")
        if not self.evidence_id or not self.revision_id:
            raise ValueError("admission evidence identity is required")

    def to_dict(self) -> dict[str, Any]:
        return {
            "evidence_id": self.evidence_id,
            "revision_id": self.revision_id,
            "binding_kind": self.binding_kind,
            "subject_ref": self.subject_ref.to_dict(),
            "status": self.status,
            "admission_set_sha256": self.admission_set_sha256,
            "verification_receipt_ref": self.verification_receipt_ref.to_dict(),
            "action": self.action,
            "profile": self.profile,
            "provenance_refs": [item.to_dict() for item in self.provenance_refs],
        }

    @property
    def ref(self) -> TypedRef:
        return TypedRef(
            ref_type="object",
            object_id=self.evidence_id,
            revision_id=self.revision_id,
            sha256=canonical_sha256(self.to_dict()),
        )


class AdmissionEvidenceRegistry:
    """Read-only set populated by verified authority/runtime adapters.

    Command payloads contain only refs into this registry.  They cannot submit
    a ``valid`` boolean, a replacement record or an EHS readiness assertion.
    """

    def __init__(self, records: Iterable[AdmissionEvidence] = ()) -> None:
        index: dict[tuple[str, str, str], AdmissionEvidence] = {}
        for record in records:
            key = (record.binding_kind, record.evidence_id, record.revision_id)
            if key in index:
                raise ValueError("duplicate admission evidence identity")
            index[key] = record
        self._records = MappingProxyType(index)

    def resolve(self, binding_kind: str, reference: TypedRef) -> AdmissionEvidence | None:
        record = self._records.get((binding_kind, str(reference.object_id), str(reference.revision_id)))
        if record is None or record.ref != reference:
            return None
        return record


@dataclass(frozen=True, slots=True)
class SuccessorTrancheAdmissionInput:
    execution_authority_ref: TypedRef
    controller_runtime_ref: TypedRef
    simulation_qualification_ref: TypedRef
    branch_ref: TypedRef
    run_profile_ref: TypedRef
    input_checkpoint_ref: TypedRef
    # Observability only; never part of the decision material.
    non_execution_observations: Mapping[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "SuccessorTrancheAdmissionInput":
        unknown = set(value) - {*(f"{name}_ref" for name in REQUIRED_BINDINGS), "non_execution_observations"}
        if unknown:
            raise ValueError(f"unsupported admission input fields: {sorted(unknown)}")
        references = {
            f"{name}_ref": typed_ref(value[f"{name}_ref"], field=f"admission.{name}_ref")
            for name in REQUIRED_BINDINGS
        }
        observations = value.get("non_execution_observations", {})
        if not isinstance(observations, Mapping):
            raise ValueError("non_execution_observations must be an object")
        return cls(**references, non_execution_observations=MappingProxyType(dict(observations)))

    def references(self) -> dict[str, TypedRef]:
        return {name: getattr(self, f"{name}_ref") for name in REQUIRED_BINDINGS}


@dataclass(frozen=True, slots=True)
class SuccessorTrancheAdmissionDecision:
    decision: str
    reason_keys: tuple[str, ...]
    binding_sha256: str
    admitted_refs: tuple[dict[str, Any], ...]
    verification_receipt_refs: tuple[dict[str, Any], ...]
    ignored_non_execution_inputs: tuple[str, ...]


def _admission_set_sha256(records: Mapping[str, AdmissionEvidence]) -> str:
    return canonical_sha256({name: records[name].subject_ref.to_dict() for name in REQUIRED_BINDINGS})


def bind_verified_admission_evidence(
    subject_refs: Mapping[str, TypedRef],
    *,
    verification_receipt_ref: TypedRef,
    statuses: Mapping[str, str] | None = None,
) -> tuple[AdmissionEvidenceRegistry, SuccessorTrancheAdmissionInput]:
    """Bind adapter-verified subjects into one immutable admission set.

    This helper belongs to the trusted adapter/composition side.  It is never
    called with command parameters; the wire input carries only returned refs.
    """

    if set(subject_refs) != set(REQUIRED_BINDINGS):
        raise ValueError("all and only required admission subjects must be bound")
    default_status = {
        "execution_authority": "ACTIVE",
        "controller_runtime": "QUALIFIED",
        "simulation_qualification": "PASS",
        "branch": "ACTIVE",
        "run_profile": "ACTIVE",
        "input_checkpoint": "AVAILABLE",
    }
    selected_status = {**default_status, **dict(statuses or {})}
    admission_set = canonical_sha256({name: subject_refs[name].to_dict() for name in REQUIRED_BINDINGS})
    records = tuple(
        AdmissionEvidence(
            evidence_id=f"urn:elba:successor-admission:{name}:{subject_refs[name].sha256}",
            revision_id="1",
            binding_kind=name,
            subject_ref=subject_refs[name],
            status=selected_status[name],
            admission_set_sha256=admission_set,
            verification_receipt_ref=verification_receipt_ref,
            action="WORLD_EXECUTION_START" if name == "execution_authority" else None,
            profile="SIMULATION_QUALIFICATION" if name == "simulation_qualification" else None,
            provenance_refs=(verification_receipt_ref,),
        )
        for name in REQUIRED_BINDINGS
    )
    by_kind = {record.binding_kind: record for record in records}
    return AdmissionEvidenceRegistry(records), SuccessorTrancheAdmissionInput(
        execution_authority_ref=by_kind["execution_authority"].ref,
        controller_runtime_ref=by_kind["controller_runtime"].ref,
        simulation_qualification_ref=by_kind["simulation_qualification"].ref,
        branch_ref=by_kind["branch"].ref,
        run_profile_ref=by_kind["run_profile"].ref,
        input_checkpoint_ref=by_kind["input_checkpoint"].ref,
    )


def evaluate_successor_tranche_admission(
    value: SuccessorTrancheAdmissionInput,
    registry: AdmissionEvidenceRegistry,
) -> SuccessorTrancheAdmissionDecision:
    records: dict[str, AdmissionEvidence] = {}
    reasons: list[str] = []
    for name, reference in value.references().items():
        record = registry.resolve(name, reference)
        if record is None:
            reasons.append(f"{name.upper()}_EVIDENCE_UNRESOLVED")
            continue
        records[name] = record
        if record.status not in _VALID_STATUS[name]:
            reasons.append(f"{name.upper()}_STATUS_{record.status}")
    if "execution_authority" in records and records["execution_authority"].action != "WORLD_EXECUTION_START":
        reasons.append("EXECUTION_AUTHORITY_ACTION_MISMATCH")
    if "simulation_qualification" in records and records["simulation_qualification"].profile != "SIMULATION_QUALIFICATION":
        reasons.append("SIMULATION_QUALIFICATION_PROFILE_MISMATCH")
    if len(records) == len(REQUIRED_BINDINGS):
        expected_set = _admission_set_sha256(records)
        for name, record in records.items():
            if record.admission_set_sha256 != expected_set:
                reasons.append(f"{name.upper()}_ADMISSION_SET_MISMATCH")
    else:
        expected_set = canonical_sha256({name: reference.to_dict() for name, reference in value.references().items()})
    reasons = sorted(set(reasons))
    decision_material = {
        "required_refs": {name: item.to_dict() for name, item in value.references().items()},
        "resolved_subject_refs": {name: item.subject_ref.to_dict() for name, item in sorted(records.items())},
        "admission_set_sha256": expected_set,
        "reason_keys": reasons,
    }
    return SuccessorTrancheAdmissionDecision(
        decision="ALLOW" if not reasons else "DENY",
        reason_keys=tuple(reasons),
        binding_sha256=canonical_sha256(decision_material),
        admitted_refs=tuple(typed_ref_document(value.references()[name]) for name in REQUIRED_BINDINGS),
        verification_receipt_refs=tuple(
            record.verification_receipt_ref.to_dict() for _, record in sorted(records.items())
        ),
        ignored_non_execution_inputs=tuple(sorted(value.non_execution_observations)),
    )


def qualification_gate(
    *,
    simulation_qualification_ref: TypedRef,
    registry: AdmissionEvidenceRegistry,
    non_execution_profiles: Mapping[str, str],
) -> tuple[bool, tuple[str, ...]]:
    """Only an exact resolved Simulation Qualification can gate progression."""

    record = registry.resolve("simulation_qualification", simulation_qualification_ref)
    allowed = bool(
        record
        and record.status in _VALID_STATUS["simulation_qualification"]
        and record.profile == "SIMULATION_QUALIFICATION"
    )
    reasons = [] if allowed else ["SIMULATION_QUALIFICATION_UNRESOLVED_OR_INVALID"]
    reasons.extend(
        f"NON_EXECUTION_PROFILE_INFORMATIONAL:{name}:{status}"
        for name, status in sorted(non_execution_profiles.items())
    )
    return allowed, tuple(reasons)
