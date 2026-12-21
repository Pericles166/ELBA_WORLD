"""Pure SR-4 contracts between committed traces and historical writing.

This module deliberately imports neither the simulation engine/state nor EHS.
It carries only content-bound references and a small, sanitized projection of
committed event fields.  Source records remain explicit placeholders in SR-4.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Final, Mapping


NOT_CONNECTED: Final = "NOT_CONNECTED"
NOT_MATERIALIZED: Final = "NOT_MATERIALIZED"
PACKAGE_SCHEMA: Final = "elba.simulation-runtime.committed-observation-package.v1"
BATCH_SCHEMA: Final = "elba.simulation-runtime.writing-observation-batch.v1"
VIEW_SCHEMA: Final = "elba.simulation-runtime.writing-observation.v1"

_PACKAGE_LIMITATIONS: Final = (
    "SIMULATION_DERIVED_DIAGNOSTIC",
    "NONOFFICIAL",
    "SOURCES_NOT_MATERIALIZED",
    "NOT_ADMITTED_TO_EHS",
    "NO_MATERIALIZED_V3_SOURCE_ACCESS_OR_OBSERVATION",
    "NO_HISTORICAL_SOURCE_OR_EVIDENCE_ADMISSION",
    "SANITIZED_COMMITTED_EVENT_FIELDS_ONLY",
)
_BATCH_LIMITATIONS: Final = (
    "SIMULATION_DERIVED_DIAGNOSTIC",
    "NONOFFICIAL",
    "NOT_ADMITTED_TO_EHS",
    "NO_MATERIALIZED_V3_SOURCE_ACCESS_OR_OBSERVATION",
    "NO_HISTORICAL_SOURCE_OR_EVIDENCE_ADMISSION",
    "SANITIZED_DIAGNOSTIC_OBSERVATION_SUMMARIES_ONLY",
)
_REFERENCE_KINDS: Final = frozenset(
    {"diagnostic-observation", "observation-package", "writing-observation-batch"}
)
_DIAGNOSTIC_TRACE_VISIBILITY: Final = "OMNISCIENT_DIAGNOSTIC"
_DIAGNOSTIC_TRACE_CONVERSIONS: Final = ("DIAGNOSTIC_SOURCE",)
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_IDENTIFIER = re.compile(r"^[A-Za-z0-9][A-Za-z0-9:._/-]{0,255}$")
_EVENT_TYPE = re.compile(r"^[A-Z][A-Z0-9_]{0,63}$")


def canonical_bytes(value: object) -> bytes:
    """Encode the contract's finite JSON domain deterministically."""

    try:
        return json.dumps(
            value,
            allow_nan=False,
            ensure_ascii=False,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("utf-8")
    except (TypeError, ValueError) as error:
        raise ValueError("value is outside the canonical JSON domain") from error


def canonical_sha256(value: object) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def strict_json_loads(payload: str | bytes | bytearray) -> object:
    """Decode JSON while rejecting duplicate keys and non-finite numbers."""

    def pairs_hook(pairs: list[tuple[str, object]]) -> dict[str, object]:
        value: dict[str, object] = {}
        for key, item in pairs:
            if key in value:
                raise ValueError(f"duplicate JSON field: {key!r}")
            value[key] = item
        return value

    def reject_constant(value: str) -> None:
        raise ValueError(f"non-finite JSON value is forbidden: {value}")

    try:
        return json.loads(
            payload,
            object_pairs_hook=pairs_hook,
            parse_constant=reject_constant,
        )
    except json.JSONDecodeError as error:
        raise ValueError("invalid JSON") from error


def _require_mapping(value: object, field_name: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise TypeError(f"{field_name} must be an object")
    if any(not isinstance(key, str) for key in value):
        raise TypeError(f"{field_name} keys must be strings")
    return value


def _require_exact_fields(
    value: object, expected: frozenset[str], field_name: str
) -> Mapping[str, Any]:
    mapping = _require_mapping(value, field_name)
    actual = frozenset(mapping)
    if actual != expected:
        missing = sorted(expected - actual)
        unknown = sorted(actual - expected)
        raise ValueError(
            f"{field_name} fields are incomplete or unknown "
            f"(missing={missing}, unknown={unknown})"
        )
    return mapping


def _require_identifier(value: object, field_name: str) -> str:
    if not isinstance(value, str) or _IDENTIFIER.fullmatch(value) is None:
        raise ValueError(f"{field_name} must be a safe non-empty identifier")
    return value


def _require_sha256(value: object, field_name: str) -> str:
    if not isinstance(value, str) or _SHA256.fullmatch(value) is None:
        raise ValueError(f"{field_name} must be a lowercase SHA-256 digest")
    return value


def _require_string(value: object, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")
    return value


def _parse_date(value: object, field_name: str) -> date:
    if not isinstance(value, str) or re.fullmatch(r"\d{4}-\d{2}-\d{2}", value) is None:
        raise TypeError(f"{field_name} must be an ISO YYYY-MM-DD string")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as error:
        raise ValueError(f"{field_name} is not a valid date") from error
    if parsed.isoformat() != value:
        raise ValueError(f"{field_name} is not canonical")
    return parsed


def _require_date(value: object, field_name: str) -> date:
    if type(value) is not date:
        raise TypeError(f"{field_name} must be a date")
    return value


def _string_tuple(value: object, field_name: str, *, allow_empty: bool) -> tuple[str, ...]:
    if not isinstance(value, (list, tuple)) or isinstance(value, (str, bytes)):
        raise TypeError(f"{field_name} must be an array of strings")
    result = tuple(value)
    if (not allow_empty and not result) or any(
        not isinstance(item, str) or not item.strip() for item in result
    ):
        raise ValueError(f"{field_name} contains invalid strings")
    if len(result) != len(set(result)):
        raise ValueError(f"{field_name} contains duplicates")
    return tuple(sorted(result))


def _fixed(value: object, expected: object, field_name: str) -> None:
    if type(value) is not type(expected) or value != expected:
        raise ValueError(f"{field_name} must be fixed to {expected!r}")


@dataclass(frozen=True, slots=True, order=True)
class ContentReference:
    """A payload-free reference bound to exact canonical content."""

    kind: str
    object_id: str
    content_sha256: str

    def __post_init__(self) -> None:
        if self.kind not in _REFERENCE_KINDS:
            raise ValueError(f"unsupported reference kind: {self.kind!r}")
        _require_identifier(self.object_id, "object_id")
        _require_sha256(self.content_sha256, "content_sha256")

    def to_dict(self) -> dict[str, str]:
        return {
            "kind": self.kind,
            "object_id": self.object_id,
            "content_sha256": self.content_sha256,
        }

    @classmethod
    def from_dict(cls, value: object) -> "ContentReference":
        fields = _require_exact_fields(
            value,
            frozenset({"kind", "object_id", "content_sha256"}),
            "content reference",
        )
        return cls(fields["kind"], fields["object_id"], fields["content_sha256"])


@dataclass(frozen=True, slots=True)
class CommittedTraceReference:
    """Commit proof for a nonofficial diagnostic WorldTrace, without its payload."""

    trace_id: str
    trace_sha256: str
    emitted_content_sha256: str
    checkpoint_id: str
    checkpoint_sha256: str
    branch_id: str
    commit_receipt_sha256: str
    visibility_class: str
    permitted_conversions: tuple[str, ...]

    def __post_init__(self) -> None:
        for name in ("trace_id", "checkpoint_id", "branch_id"):
            _require_identifier(getattr(self, name), name)
        for name in (
            "trace_sha256",
            "emitted_content_sha256",
            "checkpoint_sha256",
            "commit_receipt_sha256",
        ):
            _require_sha256(getattr(self, name), name)
        if self.visibility_class != _DIAGNOSTIC_TRACE_VISIBILITY:
            raise ValueError("SR-4 accepts only OMNISCIENT_DIAGNOSTIC traces")
        conversions = _string_tuple(
            self.permitted_conversions, "permitted_conversions", allow_empty=False
        )
        if conversions != _DIAGNOSTIC_TRACE_CONVERSIONS:
            raise ValueError("SR-4 diagnostic trace conversion must be exactly DIAGNOSTIC_SOURCE")
        object.__setattr__(self, "permitted_conversions", conversions)

    def to_dict(self) -> dict[str, object]:
        return {
            "trace_id": self.trace_id,
            "trace_sha256": self.trace_sha256,
            "emitted_content_sha256": self.emitted_content_sha256,
            "checkpoint_id": self.checkpoint_id,
            "checkpoint_sha256": self.checkpoint_sha256,
            "branch_id": self.branch_id,
            "commit_receipt_sha256": self.commit_receipt_sha256,
            "visibility_class": self.visibility_class,
            "permitted_conversions": list(self.permitted_conversions),
        }

    @classmethod
    def from_dict(cls, value: object) -> "CommittedTraceReference":
        fields = _require_exact_fields(
            value,
            frozenset(
                {
                    "trace_id",
                    "trace_sha256",
                    "emitted_content_sha256",
                    "checkpoint_id",
                    "checkpoint_sha256",
                    "branch_id",
                    "commit_receipt_sha256",
                    "visibility_class",
                    "permitted_conversions",
                }
            ),
            "committed trace reference",
        )
        return cls(
            trace_id=fields["trace_id"],
            trace_sha256=fields["trace_sha256"],
            emitted_content_sha256=fields["emitted_content_sha256"],
            checkpoint_id=fields["checkpoint_id"],
            checkpoint_sha256=fields["checkpoint_sha256"],
            branch_id=fields["branch_id"],
            commit_receipt_sha256=fields["commit_receipt_sha256"],
            visibility_class=fields["visibility_class"],
            permitted_conversions=_string_tuple(
                fields["permitted_conversions"],
                "permitted_conversions",
                allow_empty=False,
            ),
        )


@dataclass(frozen=True, slots=True)
class SourcePlaceholder:
    """An explicit promise of a future source, never a fabricated source ref."""

    slot_id: str
    source_id: str
    trace_id: str
    expected_content_sha256: str
    source_class: str = field(default="RUNTIME_DIAGNOSTIC", init=False)
    materialization_status: str = field(default=NOT_MATERIALIZED, init=False)
    source_ref: None = field(default=None, init=False)

    def __post_init__(self) -> None:
        for name in ("slot_id", "source_id", "trace_id"):
            _require_identifier(getattr(self, name), name)
        _require_sha256(self.expected_content_sha256, "expected_content_sha256")

    def to_dict(self) -> dict[str, object]:
        return {
            "slot_id": self.slot_id,
            "source_id": self.source_id,
            "trace_id": self.trace_id,
            "expected_content_sha256": self.expected_content_sha256,
            "source_class": self.source_class,
            "materialization_status": self.materialization_status,
            "source_ref": self.source_ref,
        }

    @classmethod
    def from_dict(cls, value: object) -> "SourcePlaceholder":
        fields = _require_exact_fields(
            value,
            frozenset(
                {
                    "slot_id",
                    "source_id",
                    "trace_id",
                    "expected_content_sha256",
                    "source_class",
                    "materialization_status",
                    "source_ref",
                }
            ),
            "source placeholder",
        )
        _fixed(fields["source_class"], "RUNTIME_DIAGNOSTIC", "source_class")
        _fixed(fields["materialization_status"], NOT_MATERIALIZED, "materialization_status")
        _fixed(fields["source_ref"], None, "source_ref")
        return cls(
            slot_id=fields["slot_id"],
            source_id=fields["source_id"],
            trace_id=fields["trace_id"],
            expected_content_sha256=fields["expected_content_sha256"],
        )


@dataclass(frozen=True, slots=True)
class ObservationMetadata:
    """Sanitized diagnostic projection of date/type/participant event fields."""

    observation_id: str
    trace_id: str
    historical_date: date
    information_cutoff: date
    event_type: str
    participant_ids: tuple[str, ...]
    observer_id: str
    method_id: str
    uncertainty_notes: tuple[str, ...] = ()
    projection_method: str = field(
        default="COMMITTED_DIAGNOSTIC_EVENT_FIELDS_V1", init=False
    )

    def __post_init__(self) -> None:
        for name in ("observation_id", "trace_id", "observer_id", "method_id"):
            _require_identifier(getattr(self, name), name)
        _require_date(self.historical_date, "historical_date")
        _require_date(self.information_cutoff, "information_cutoff")
        if self.information_cutoff < self.historical_date:
            raise ValueError("information_cutoff cannot predate the observed event")
        if not isinstance(self.event_type, str) or _EVENT_TYPE.fullmatch(self.event_type) is None:
            raise ValueError("event_type must be a normalized uppercase identifier")
        participants = _string_tuple(
            self.participant_ids, "participant_ids", allow_empty=True
        )
        for participant in participants:
            _require_identifier(participant, "participant_id")
        object.__setattr__(self, "participant_ids", participants)
        notes = _string_tuple(
            self.uncertainty_notes, "uncertainty_notes", allow_empty=True
        )
        object.__setattr__(self, "uncertainty_notes", notes)

    @property
    def summary(self) -> str:
        participants = ", ".join(self.participant_ids) if self.participant_ids else "none"
        return (
            f"{self.historical_date.isoformat()}: {self.event_type}; "
            f"participants: {participants}."
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "observation_id": self.observation_id,
            "trace_id": self.trace_id,
            "historical_date": self.historical_date.isoformat(),
            "information_cutoff": self.information_cutoff.isoformat(),
            "event_type": self.event_type,
            "participant_ids": list(self.participant_ids),
            "observer_id": self.observer_id,
            "method_id": self.method_id,
            "uncertainty_notes": list(self.uncertainty_notes),
            "projection_method": self.projection_method,
            "summary": self.summary,
        }

    @classmethod
    def from_dict(cls, value: object) -> "ObservationMetadata":
        fields = _require_exact_fields(
            value,
            frozenset(
                {
                    "observation_id",
                    "trace_id",
                    "historical_date",
                    "information_cutoff",
                    "event_type",
                    "participant_ids",
                    "observer_id",
                    "method_id",
                    "uncertainty_notes",
                    "projection_method",
                    "summary",
                }
            ),
            "observation metadata",
        )
        _fixed(
            fields["projection_method"],
            "COMMITTED_DIAGNOSTIC_EVENT_FIELDS_V1",
            "projection_method",
        )
        result = cls(
            observation_id=fields["observation_id"],
            trace_id=fields["trace_id"],
            historical_date=_parse_date(fields["historical_date"], "historical_date"),
            information_cutoff=_parse_date(
                fields["information_cutoff"], "information_cutoff"
            ),
            event_type=fields["event_type"],
            participant_ids=_string_tuple(
                fields["participant_ids"], "participant_ids", allow_empty=True
            ),
            observer_id=fields["observer_id"],
            method_id=fields["method_id"],
            uncertainty_notes=_string_tuple(
                fields["uncertainty_notes"], "uncertainty_notes", allow_empty=True
            ),
        )
        if fields["summary"] != result.summary:
            raise ValueError("summary is not the deterministic sanitized event projection")
        return result


@dataclass(frozen=True, slots=True)
class WritingObservation:
    """Capability-minimal diagnostic observation view safe for draft writers."""

    observation_id: str
    historical_date: date
    information_cutoff: date
    event_type: str
    participant_ids: tuple[str, ...]
    summary: str
    uncertainty_notes: tuple[str, ...]
    schema: str = field(default=VIEW_SCHEMA, init=False)

    def __post_init__(self) -> None:
        _require_identifier(self.observation_id, "observation_id")
        _require_date(self.historical_date, "historical_date")
        _require_date(self.information_cutoff, "information_cutoff")
        if self.information_cutoff < self.historical_date:
            raise ValueError("information_cutoff cannot predate the observed event")
        if not isinstance(self.event_type, str) or _EVENT_TYPE.fullmatch(self.event_type) is None:
            raise ValueError("event_type must be a normalized uppercase identifier")
        participants = _string_tuple(
            self.participant_ids, "participant_ids", allow_empty=True
        )
        for participant in participants:
            _require_identifier(participant, "participant_id")
        object.__setattr__(self, "participant_ids", participants)
        object.__setattr__(
            self,
            "uncertainty_notes",
            _string_tuple(self.uncertainty_notes, "uncertainty_notes", allow_empty=True),
        )
        expected_summary = ObservationMetadata(
            observation_id=self.observation_id,
            trace_id="redacted-trace",
            historical_date=self.historical_date,
            information_cutoff=self.information_cutoff,
            event_type=self.event_type,
            participant_ids=self.participant_ids,
            observer_id="redacted-observer",
            method_id="redacted-method",
            uncertainty_notes=self.uncertainty_notes,
        ).summary
        if self.summary != expected_summary:
            raise ValueError("writing summary is not the sanitized event projection")

    def _content_dict(self) -> dict[str, object]:
        return {
            "schema": self.schema,
            "observation_id": self.observation_id,
            "historical_date": self.historical_date.isoformat(),
            "information_cutoff": self.information_cutoff.isoformat(),
            "event_type": self.event_type,
            "participant_ids": list(self.participant_ids),
            "summary": self.summary,
            "uncertainty_notes": list(self.uncertainty_notes),
        }

    @property
    def observation_ref(self) -> ContentReference:
        return ContentReference(
            "diagnostic-observation",
            self.observation_id,
            canonical_sha256(self._content_dict()),
        )

    def to_dict(self) -> dict[str, object]:
        result = self._content_dict()
        result["observation_ref"] = self.observation_ref.to_dict()
        return result

    @classmethod
    def from_metadata(cls, value: ObservationMetadata) -> "WritingObservation":
        if type(value) is not ObservationMetadata:
            raise TypeError("writing views require exact ObservationMetadata")
        return cls(
            observation_id=value.observation_id,
            historical_date=value.historical_date,
            information_cutoff=value.information_cutoff,
            event_type=value.event_type,
            participant_ids=value.participant_ids,
            summary=value.summary,
            uncertainty_notes=value.uncertainty_notes,
        )

    @classmethod
    def from_dict(cls, value: object) -> "WritingObservation":
        fields = _require_exact_fields(
            value,
            frozenset(
                {
                    "schema",
                    "observation_id",
                    "historical_date",
                    "information_cutoff",
                    "event_type",
                    "participant_ids",
                    "summary",
                    "uncertainty_notes",
                    "observation_ref",
                }
            ),
            "writing observation",
        )
        _fixed(fields["schema"], VIEW_SCHEMA, "schema")
        supplied_ref = ContentReference.from_dict(fields["observation_ref"])
        result = cls(
            observation_id=fields["observation_id"],
            historical_date=_parse_date(fields["historical_date"], "historical_date"),
            information_cutoff=_parse_date(
                fields["information_cutoff"], "information_cutoff"
            ),
            event_type=fields["event_type"],
            participant_ids=_string_tuple(
                fields["participant_ids"], "participant_ids", allow_empty=True
            ),
            summary=fields["summary"],
            uncertainty_notes=_string_tuple(
                fields["uncertainty_notes"], "uncertainty_notes", allow_empty=True
            ),
        )
        if supplied_ref != result.observation_ref:
            raise ValueError("writing observation reference/content mismatch")
        return result


@dataclass(frozen=True, slots=True)
class CommittedObservationPackage:
    """Content-hashed SR-4 package with committed traces and source promises."""

    package_id: str
    run_id: str
    trace_refs: tuple[CommittedTraceReference, ...]
    source_placeholders: tuple[SourcePlaceholder, ...]
    observations: tuple[ObservationMetadata, ...]
    schema: str = field(default=PACKAGE_SCHEMA, init=False)
    status: str = field(default="COMMITTED", init=False)
    classification: str = field(default="SIMULATION_DERIVED_DIAGNOSTIC", init=False)
    official: bool = field(default=False, init=False)
    raw_world_truth_exposed: bool = field(default=False, init=False)
    ehs_status: str = field(default=NOT_CONNECTED, init=False)
    limitations: tuple[str, ...] = field(default=_PACKAGE_LIMITATIONS, init=False)

    def __post_init__(self) -> None:
        _require_identifier(self.package_id, "package_id")
        _require_identifier(self.run_id, "run_id")
        traces = tuple(self.trace_refs)
        placeholders = tuple(self.source_placeholders)
        observations = tuple(self.observations)
        if not traces or not placeholders or not observations:
            raise ValueError("package requires traces, source placeholders, and observations")
        if any(type(item) is not CommittedTraceReference for item in traces):
            raise TypeError("trace_refs require exact CommittedTraceReference values")
        if any(type(item) is not SourcePlaceholder for item in placeholders):
            raise TypeError("source_placeholders require exact SourcePlaceholder values")
        if any(type(item) is not ObservationMetadata for item in observations):
            raise TypeError("observations require exact ObservationMetadata values")
        for values, identity, label in (
            (traces, lambda item: item.trace_id, "trace identity"),
            (placeholders, lambda item: item.slot_id, "source slot identity"),
            (placeholders, lambda item: item.source_id, "source identity"),
            (observations, lambda item: item.observation_id, "observation identity"),
        ):
            identities = [identity(item) for item in values]
            if len(identities) != len(set(identities)):
                raise ValueError(f"duplicate {label}")
        trace_by_id = {item.trace_id: item for item in traces}
        for placeholder in placeholders:
            trace = trace_by_id.get(placeholder.trace_id)
            if trace is None:
                raise ValueError("source placeholder references an unknown committed trace")
            if placeholder.expected_content_sha256 != trace.emitted_content_sha256:
                raise ValueError("source placeholder does not bind emitted trace content")
        observed_trace_ids = {item.trace_id for item in observations}
        placeholder_trace_ids = {item.trace_id for item in placeholders}
        if observed_trace_ids != set(trace_by_id) or placeholder_trace_ids != set(trace_by_id):
            raise ValueError("each committed trace requires observation metadata and a source slot")
        object.__setattr__(
            self, "trace_refs", tuple(sorted(traces, key=lambda item: item.trace_id))
        )
        object.__setattr__(
            self,
            "source_placeholders",
            tuple(sorted(placeholders, key=lambda item: item.slot_id)),
        )
        object.__setattr__(
            self,
            "observations",
            tuple(
                sorted(
                    observations,
                    key=lambda item: (item.historical_date, item.observation_id),
                )
            ),
        )

    def _content_dict(self) -> dict[str, object]:
        return {
            "schema": self.schema,
            "package_id": self.package_id,
            "run_id": self.run_id,
            "status": self.status,
            "classification": self.classification,
            "official": self.official,
            "raw_world_truth_exposed": self.raw_world_truth_exposed,
            "ehs_status": self.ehs_status,
            "limitations": list(self.limitations),
            "trace_refs": [item.to_dict() for item in self.trace_refs],
            "source_placeholders": [
                item.to_dict() for item in self.source_placeholders
            ],
            "observations": [item.to_dict() for item in self.observations],
        }

    @property
    def content_sha256(self) -> str:
        return canonical_sha256(self._content_dict())

    @property
    def package_ref(self) -> ContentReference:
        return ContentReference("observation-package", self.package_id, self.content_sha256)

    def to_dict(self) -> dict[str, object]:
        result = self._content_dict()
        result["content_sha256"] = self.content_sha256
        return result

    def to_json(self, *, indent: int | None = None) -> str:
        return json.dumps(
            self.to_dict(),
            allow_nan=False,
            ensure_ascii=False,
            indent=indent,
            separators=None if indent is not None else (",", ":"),
            sort_keys=True,
        )

    @classmethod
    def from_dict(cls, value: object) -> "CommittedObservationPackage":
        fields = _require_exact_fields(
            value,
            frozenset(
                {
                    "schema",
                    "package_id",
                    "run_id",
                    "status",
                    "classification",
                    "official",
                    "raw_world_truth_exposed",
                    "ehs_status",
                    "limitations",
                    "trace_refs",
                    "source_placeholders",
                    "observations",
                    "content_sha256",
                }
            ),
            "committed observation package",
        )
        for name, expected in (
            ("schema", PACKAGE_SCHEMA),
            ("status", "COMMITTED"),
            ("classification", "SIMULATION_DERIVED_DIAGNOSTIC"),
            ("official", False),
            ("raw_world_truth_exposed", False),
            ("ehs_status", NOT_CONNECTED),
        ):
            _fixed(fields[name], expected, name)
        if fields["limitations"] != list(_PACKAGE_LIMITATIONS):
            raise ValueError("package limitations are fixed and cannot be weakened")
        supplied_sha256 = _require_sha256(fields["content_sha256"], "content_sha256")
        body = {key: item for key, item in fields.items() if key != "content_sha256"}
        if canonical_sha256(body) != supplied_sha256:
            raise ValueError("committed observation package content hash mismatch")
        for name in ("trace_refs", "source_placeholders", "observations"):
            if not isinstance(fields[name], list):
                raise TypeError(f"{name} must be a JSON array")
        result = cls(
            package_id=fields["package_id"],
            run_id=fields["run_id"],
            trace_refs=tuple(
                CommittedTraceReference.from_dict(item) for item in fields["trace_refs"]
            ),
            source_placeholders=tuple(
                SourcePlaceholder.from_dict(item)
                for item in fields["source_placeholders"]
            ),
            observations=tuple(
                ObservationMetadata.from_dict(item) for item in fields["observations"]
            ),
        )
        if result.content_sha256 != supplied_sha256:
            raise ValueError("committed observation package is not canonically ordered")
        return result

    @classmethod
    def from_json(cls, payload: str | bytes | bytearray) -> "CommittedObservationPackage":
        return cls.from_dict(strict_json_loads(payload))


@dataclass(frozen=True, slots=True)
class WritingObservationBatch:
    """Only capability granted to SR-5 writers: immutable sanitized observations."""

    batch_id: str
    package_refs: tuple[ContentReference, ...]
    observations: tuple[WritingObservation, ...]
    schema: str = field(default=BATCH_SCHEMA, init=False)
    status: str = field(default="COMMITTED_DIAGNOSTIC_OBSERVATIONS_ONLY", init=False)
    official: bool = field(default=False, init=False)
    raw_world_truth_exposed: bool = field(default=False, init=False)
    ehs_status: str = field(default=NOT_CONNECTED, init=False)
    limitations: tuple[str, ...] = field(default=_BATCH_LIMITATIONS, init=False)

    def __post_init__(self) -> None:
        _require_identifier(self.batch_id, "batch_id")
        refs = tuple(self.package_refs)
        observations = tuple(self.observations)
        if not refs or not observations:
            raise ValueError("writing batch requires package refs and observations")
        if any(type(item) is not ContentReference for item in refs):
            raise TypeError("package_refs require exact ContentReference values")
        if any(item.kind != "observation-package" for item in refs):
            raise ValueError("writing batch accepts only observation-package refs")
        if any(type(item) is not WritingObservation for item in observations):
            raise TypeError("observations require exact WritingObservation values")
        if len(refs) != len(set(refs)):
            raise ValueError("duplicate observation package reference")
        identities = [item.observation_id for item in observations]
        if len(identities) != len(set(identities)):
            raise ValueError("duplicate writing observation identity")
        object.__setattr__(self, "package_refs", tuple(sorted(refs)))
        object.__setattr__(
            self,
            "observations",
            tuple(
                sorted(
                    observations,
                    key=lambda item: (item.historical_date, item.observation_id),
                )
            ),
        )

    def _content_dict(self) -> dict[str, object]:
        return {
            "schema": self.schema,
            "batch_id": self.batch_id,
            "status": self.status,
            "official": self.official,
            "raw_world_truth_exposed": self.raw_world_truth_exposed,
            "ehs_status": self.ehs_status,
            "limitations": list(self.limitations),
            "package_refs": [item.to_dict() for item in self.package_refs],
            "observations": [item.to_dict() for item in self.observations],
        }

    @property
    def content_sha256(self) -> str:
        return canonical_sha256(self._content_dict())

    @property
    def batch_ref(self) -> ContentReference:
        return ContentReference("writing-observation-batch", self.batch_id, self.content_sha256)

    def to_dict(self) -> dict[str, object]:
        result = self._content_dict()
        result["content_sha256"] = self.content_sha256
        return result

    def to_json(self, *, indent: int | None = None) -> str:
        return json.dumps(
            self.to_dict(),
            allow_nan=False,
            ensure_ascii=False,
            indent=indent,
            separators=None if indent is not None else (",", ":"),
            sort_keys=True,
        )

    @classmethod
    def from_packages(
        cls,
        batch_id: str,
        packages: tuple[CommittedObservationPackage, ...],
    ) -> "WritingObservationBatch":
        if not isinstance(packages, tuple) or not packages:
            raise TypeError("packages must be a non-empty tuple")
        if any(type(item) is not CommittedObservationPackage for item in packages):
            raise TypeError("writing batches require exact CommittedObservationPackage values")
        observations: list[WritingObservation] = []
        for package in packages:
            observations.extend(
                WritingObservation.from_metadata(item) for item in package.observations
            )
        return cls(
            batch_id=batch_id,
            package_refs=tuple(item.package_ref for item in packages),
            observations=tuple(observations),
        )

    @classmethod
    def from_dict(cls, value: object) -> "WritingObservationBatch":
        fields = _require_exact_fields(
            value,
            frozenset(
                {
                    "schema",
                    "batch_id",
                    "status",
                    "official",
                    "raw_world_truth_exposed",
                    "ehs_status",
                    "limitations",
                    "package_refs",
                    "observations",
                    "content_sha256",
                }
            ),
            "writing observation batch",
        )
        for name, expected in (
            ("schema", BATCH_SCHEMA),
            ("status", "COMMITTED_DIAGNOSTIC_OBSERVATIONS_ONLY"),
            ("official", False),
            ("raw_world_truth_exposed", False),
            ("ehs_status", NOT_CONNECTED),
        ):
            _fixed(fields[name], expected, name)
        if fields["limitations"] != list(_BATCH_LIMITATIONS):
            raise ValueError("writing batch limitations are fixed and cannot be weakened")
        supplied_sha256 = _require_sha256(fields["content_sha256"], "content_sha256")
        body = {key: item for key, item in fields.items() if key != "content_sha256"}
        if canonical_sha256(body) != supplied_sha256:
            raise ValueError("writing observation batch content hash mismatch")
        if not isinstance(fields["package_refs"], list) or not isinstance(
            fields["observations"], list
        ):
            raise TypeError("package_refs and observations must be JSON arrays")
        result = cls(
            batch_id=fields["batch_id"],
            package_refs=tuple(
                ContentReference.from_dict(item) for item in fields["package_refs"]
            ),
            observations=tuple(
                WritingObservation.from_dict(item) for item in fields["observations"]
            ),
        )
        if result.content_sha256 != supplied_sha256:
            raise ValueError("writing observation batch is not canonically ordered")
        return result

    @classmethod
    def from_json(cls, payload: str | bytes | bytearray) -> "WritingObservationBatch":
        return cls.from_dict(strict_json_loads(payload))
