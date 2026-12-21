"""Canonical trace/source/access/observation/evidence admission boundary."""

from __future__ import annotations

import re
from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping

from .canonical_json import canonical_sha256
from .identity import HistoricalInstant, TypedRef
from .sources import AccessEvent, SourceArchive, SourceArtifact
from .traces import TraceLedger, WorldTrace

_SHA256 = re.compile(r"^[0-9a-f]{64}$")


def _instant_dict(value: HistoricalInstant) -> dict[str, object]:
    result = value.to_dict()
    if result["uncertainty"] is None:
        result["uncertainty"] = {}
    return result


def _ref_list(values: tuple[TypedRef, ...]) -> list[dict[str, object]]:
    return [value.to_dict() for value in values]


def _unique_refs(values: tuple[TypedRef, ...], label: str) -> None:
    identities = [canonical_sha256(value.to_dict()) for value in values]
    if len(identities) != len(set(identities)):
        raise ValueError(f"duplicate {label} reference")


@dataclass(frozen=True)
class Observation:
    observation_id: str
    observer_ref: TypedRef
    observation_time: HistoricalInstant
    world_valid_time_scope: HistoricalInstant
    information_cutoff: HistoricalInstant
    source_refs: tuple[TypedRef, ...]
    access_event_refs: tuple[TypedRef, ...]
    method_ref: TypedRef
    extraction_output_sha256: str
    uncertainty_refs: tuple[TypedRef, ...]
    provenance_refs: tuple[TypedRef, ...]

    def __post_init__(self) -> None:
        if not self.observation_id or not self.source_refs or not self.access_event_refs:
            raise ValueError("observation identity and source/access bindings are required")
        if len(self.source_refs) != len(self.access_event_refs):
            raise ValueError("observation source/access cardinality mismatch")
        if _SHA256.fullmatch(self.extraction_output_sha256) is None:
            raise ValueError("observation extraction must be SHA-256 bound")
        for values, label in (
            (self.source_refs, "source"),
            (self.access_event_refs, "access event"),
            (self.uncertainty_refs, "uncertainty"),
            (self.provenance_refs, "provenance"),
        ):
            _unique_refs(values, label)

    def to_dict(self) -> dict[str, object]:
        return {
            "observation_id": self.observation_id,
            "observer_ref": self.observer_ref.to_dict(),
            "observation_time": _instant_dict(self.observation_time),
            "world_valid_time_scope": _instant_dict(self.world_valid_time_scope),
            "information_cutoff": _instant_dict(self.information_cutoff),
            "source_refs": _ref_list(self.source_refs),
            "access_event_refs": _ref_list(self.access_event_refs),
            "method_ref": self.method_ref.to_dict(),
            "extraction_output_sha256": self.extraction_output_sha256,
            "uncertainty_refs": _ref_list(self.uncertainty_refs),
            "provenance_refs": _ref_list(self.provenance_refs),
        }

    @property
    def object_ref(self) -> TypedRef:
        digest = canonical_sha256(self.to_dict())
        return TypedRef("object", digest, self.observation_id, f"{self.observation_id}:{digest}")


@dataclass(frozen=True)
class DiagnosticObservation:
    """Explicitly non-historiographical diagnostic output."""

    observation_id: str
    trace_ref: TypedRef
    source_ref: TypedRef
    result_sha256: str
    classification: str = "OMNISCIENT_DIAGNOSTIC"

    def __post_init__(self) -> None:
        if not self.observation_id or _SHA256.fullmatch(self.result_sha256) is None:
            raise ValueError("invalid diagnostic observation")


class ObservationBoundary:
    """The port owns no WorldState and exports only policy-checked records."""

    def __init__(self, trace_ledger: TraceLedger, source_archive: SourceArchive):
        self._trace_ledger = trace_ledger
        self._source_archive = source_archive
        self._materialized_trace_refs: dict[str, TypedRef] = {}
        self._observations: dict[str, Observation] = {}

    def _materialize(self, trace_id: str, source: SourceArtifact, *, diagnostic: bool) -> SourceArtifact:
        trace = self._trace_ledger.get(trace_id)
        if not self._trace_ledger.contains_exact(trace):
            raise ValueError("trace is not present in the committed trace ledger")
        if trace.visibility_class == "NONOBSERVABLE":
            raise PermissionError("non-observable trace")
        if diagnostic:
            if trace.visibility_class != "OMNISCIENT_DIAGNOSTIC" or source.source_class != "RUNTIME_DIAGNOSTIC":
                raise ValueError("diagnostic source classification mismatch")
            required_conversion = "DIAGNOSTIC_SOURCE"
        else:
            if trace.visibility_class == "OMNISCIENT_DIAGNOSTIC" or source.source_class != "HISTORICAL_WORLD_SOURCE":
                raise ValueError("diagnostic truth cannot be emitted as historical source")
            required_conversion = "HISTORICAL_SOURCE"
        if required_conversion not in trace.permitted_conversions:
            raise PermissionError("trace conversion is not permitted")
        if source.content_sha256 != trace.emitted_content_sha256:
            raise ValueError("source content does not bind exact emitted trace content")
        if trace.object_ref not in source.provenance_refs:
            raise ValueError("source provenance does not bind exact committed trace revision")
        if source.production_time < trace.trace_time:
            raise ValueError("source production predates its generating trace")
        source_ref = self._source_archive.add(source)
        self._materialized_trace_refs[source_ref.sha256] = trace.object_ref
        return source

    def materialize_source(self, trace_id: str, source: SourceArtifact) -> SourceArtifact:
        return self._materialize(trace_id, source, diagnostic=False)

    def materialize_diagnostic_source(self, trace_id: str, source: SourceArtifact) -> SourceArtifact:
        return self._materialize(trace_id, source, diagnostic=True)

    def observe(
        self,
        *,
        observation_id: str,
        source_ref: TypedRef,
        access_event_id: str,
        observer_ref: TypedRef,
        observation_time: HistoricalInstant,
        world_valid_time_scope: HistoricalInstant,
        information_cutoff: HistoricalInstant,
        method_ref: TypedRef,
        extraction_output_sha256: str,
        uncertainty_refs: tuple[TypedRef, ...] = (),
    ) -> Observation:
        if observation_id in self._observations:
            raise ValueError("observation identity is immutable")
        source = self._source_archive.get(source_ref)
        access_event = self._source_archive.access_event(access_event_id)
        if source.source_class == "RUNTIME_DIAGNOSTIC":
            raise PermissionError("omniscient diagnostic cannot enter the ordinary observation reader")
        if access_event.source_ref != source_ref or access_event.observer_ref != observer_ref:
            raise ValueError("source/access/observer chain mismatch")
        trace_ref = self._materialized_trace_refs.get(source_ref.sha256)
        if trace_ref is None or trace_ref not in source.provenance_refs:
            raise ValueError("source revision lacks an admitted committed trace")
        trace = self._trace_ledger.get(trace_ref.object_id or "")
        if trace.object_ref != trace_ref:
            raise ValueError("trace provenance revision mismatch")
        cutoff_key = (information_cutoff.normalized_ordinal, information_cutoff.subday_fraction)
        bounded_times = {
            "trace": trace.trace_time,
            "source production": source.production_time,
            "source access": access_event.access_time,
            "observation": observation_time,
            "world-valid scope": world_valid_time_scope,
        }
        for label, value in bounded_times.items():
            if (value.normalized_ordinal, value.subday_fraction) > cutoff_key:
                raise ValueError(f"{label} exceeds observation information cutoff")
        if observation_time < access_event.access_time:
            raise ValueError("observation predates the access event")
        observation = Observation(
            observation_id,
            observer_ref,
            observation_time,
            world_valid_time_scope,
            information_cutoff,
            (source_ref,),
            (access_event.object_ref,),
            method_ref,
            extraction_output_sha256,
            uncertainty_refs,
            (trace_ref,),
        )
        self._observations[observation_id] = observation
        return observation

    def get_observation(self, observation_id: str) -> Observation:
        return self._observations[observation_id]

    def ehs_reader(self) -> "EhsObservationReader":
        return EhsObservationReader(tuple(self._observations.values()))


class EhsObservationReader:
    """Capability-minimal ordinary-observation reader with no truth/archive handles."""

    __slots__ = ("__observations",)

    def __init__(self, observations: tuple[Observation, ...]):
        if any(type(item) is not Observation for item in observations):
            raise PermissionError("only ordinary canonical observations may enter EHS")
        values = {item.observation_id: item for item in observations}
        if len(values) != len(observations):
            raise ValueError("observation reader received duplicate identities")
        self.__observations = MappingProxyType(values)

    def get(self, observation_id: str) -> Observation:
        return self.__observations[observation_id]

    def list(self) -> tuple[Observation, ...]:
        return tuple(self.__observations[key] for key in sorted(self.__observations))


@dataclass(frozen=True)
class EvidenceAdmission:
    evidence_admission_id: str
    revision_id: str | None
    proposed_observation_ref: TypedRef
    proposed_source_ref: TypedRef
    research_scope: Mapping[str, object]
    admissibility_rule_ref: TypedRef
    decision: str
    deciding_identity_ref: TypedRef
    conflicts: tuple[TypedRef, ...]
    limitations: tuple[str, ...]
    effective_time: HistoricalInstant
    receipt_ref: TypedRef
    status: str
    provenance_refs: tuple[TypedRef, ...]

    def __post_init__(self) -> None:
        if not self.evidence_admission_id or not self.decision or not self.research_scope:
            raise ValueError("evidence admission identity, decision, and scope are required")
        if self.status not in {"DRAFT", "ADMITTED", "LIMITED", "REJECTED", "SUPERSEDED"}:
            raise ValueError("invalid evidence admission status")
        expected = {"ADMITTED": "ADMIT", "LIMITED": "LIMIT", "REJECTED": "REJECT"}
        if self.status in expected and self.decision != expected[self.status]:
            raise ValueError("evidence admission decision/status mismatch")
        if self.status == "LIMITED" and not self.limitations:
            raise ValueError("limited evidence admission requires limitations")
        if any(not item for item in self.limitations) or len(self.limitations) != len(set(self.limitations)):
            raise ValueError("evidence admission limitations must be nonempty and unique")
        canonical_sha256(self.research_scope)
        _unique_refs(self.conflicts, "conflict")
        _unique_refs(self.provenance_refs, "provenance")

    def to_dict(self) -> dict[str, object]:
        return {
            "evidence_admission_id": self.evidence_admission_id,
            "revision_id": self.revision_id,
            "proposed_observation_ref": self.proposed_observation_ref.to_dict(),
            "proposed_source_ref": self.proposed_source_ref.to_dict(),
            "research_scope": dict(self.research_scope),
            "admissibility_rule_ref": self.admissibility_rule_ref.to_dict(),
            "decision": self.decision,
            "deciding_identity_ref": self.deciding_identity_ref.to_dict(),
            "conflicts": _ref_list(self.conflicts),
            "limitations": list(self.limitations),
            "effective_time": _instant_dict(self.effective_time),
            "receipt_ref": self.receipt_ref.to_dict(),
            "status": self.status,
            "provenance_refs": _ref_list(self.provenance_refs),
        }

    @property
    def object_ref(self) -> TypedRef:
        digest = canonical_sha256(self.to_dict())
        return TypedRef("object", digest, self.evidence_admission_id, f"{self.evidence_admission_id}:{digest}")


@dataclass(frozen=True)
class EvidenceItem:
    evidence_item_id: str
    revision_id: str | None
    admission_ref: TypedRef
    observation_ref: TypedRef
    source_ref: TypedRef
    selector: str
    transformation: str
    relevance: str
    reliability: str
    limitations: tuple[str, ...]
    applicable_scope: Mapping[str, object]
    uncertainty_refs: tuple[TypedRef, ...]
    custody_refs: tuple[TypedRef, ...]
    status: str

    def __post_init__(self) -> None:
        if not all((self.evidence_item_id, self.selector, self.transformation, self.relevance, self.reliability)):
            raise ValueError("evidence identity, selector, transformation, relevance, and reliability are required")
        if self.status not in {"DRAFT", "ACTIVE", "WITHDRAWN", "SUPERSEDED"}:
            raise ValueError("invalid evidence item status")
        if any(not item for item in self.limitations) or len(self.limitations) != len(set(self.limitations)):
            raise ValueError("evidence limitations must be nonempty and unique")
        canonical_sha256(self.applicable_scope)
        _unique_refs(self.uncertainty_refs, "uncertainty")
        _unique_refs(self.custody_refs, "custody")

    def to_dict(self) -> dict[str, object]:
        return {
            "evidence_item_id": self.evidence_item_id,
            "revision_id": self.revision_id,
            "admission_ref": self.admission_ref.to_dict(),
            "observation_ref": self.observation_ref.to_dict(),
            "source_ref": self.source_ref.to_dict(),
            "selector": self.selector,
            "transformation": self.transformation,
            "relevance": self.relevance,
            "reliability": self.reliability,
            "limitations": list(self.limitations),
            "applicable_scope": dict(self.applicable_scope),
            "uncertainty_refs": _ref_list(self.uncertainty_refs),
            "custody_refs": _ref_list(self.custody_refs),
            "status": self.status,
        }

    @property
    def object_ref(self) -> TypedRef:
        digest = canonical_sha256(self.to_dict())
        return TypedRef("object", digest, self.evidence_item_id, f"{self.evidence_item_id}:{digest}")


class EvidenceBoundary:
    """Admission does not grant truth, Canon, publication, or simulation authority."""

    def __init__(self, observation_boundary: ObservationBoundary, source_archive: SourceArchive):
        self._observation_boundary = observation_boundary
        self._source_archive = source_archive
        self._admissions: dict[str, EvidenceAdmission] = {}
        self._evidence: dict[str, EvidenceItem] = {}

    def append_admission(self, admission: EvidenceAdmission) -> TypedRef:
        if admission.evidence_admission_id in self._admissions:
            raise ValueError("evidence admission identity is immutable")
        observation = self._observation_boundary.get_observation(admission.proposed_observation_ref.object_id or "")
        if observation.object_ref != admission.proposed_observation_ref:
            raise ValueError("evidence admission observation hash mismatch")
        if admission.proposed_source_ref not in observation.source_refs:
            raise ValueError("evidence admission source is outside the observation")
        self._source_archive.get(admission.proposed_source_ref)
        self._admissions[admission.evidence_admission_id] = admission
        return admission.object_ref

    def append_evidence(self, item: EvidenceItem) -> TypedRef:
        if item.evidence_item_id in self._evidence:
            raise ValueError("evidence item identity is immutable")
        admission = self._admissions.get(item.admission_ref.object_id or "")
        if admission is None or admission.object_ref != item.admission_ref:
            raise ValueError("evidence item admission is unresolved or hash-mismatched")
        if admission.status not in {"ADMITTED", "LIMITED"}:
            raise PermissionError("non-admitted material cannot become active evidence")
        if item.observation_ref != admission.proposed_observation_ref or item.source_ref != admission.proposed_source_ref:
            raise ValueError("evidence item does not bind the admitted observation/source")
        self._evidence[item.evidence_item_id] = item
        return item.object_ref
