"""Materialize committed SR-3 events as nonofficial diagnostic traces.

The only emitted event content retained here is the sanitized projection
``historical_date``, ``event_type``, and ``participant_ids``.  Checkpoint,
event, provenance, and trace identities remain content-bound V3 references;
neither simulation state nor EHS objects cross this boundary.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Final, Mapping

from .baseline import FrozenBaseline
from .checkpoint import CheckpointRecord, RuntimeCheckpointStore
from .evolution import EvolutionFrame
from .observation import (
    CommittedObservationPackage,
    CommittedTraceReference,
    NOT_CONNECTED,
    ObservationMetadata,
    SourcePlaceholder,
    canonical_sha256,
    strict_json_loads,
)
from .session import SessionStore
from .state import ZERO_SHA256


WORLD_TRACE_BUNDLE_SCHEMA: Final = "elba.simulation-runtime.world-trace-bundle.v1"
_TRACE_VISIBILITY: Final = "OMNISCIENT_DIAGNOSTIC"
_TRACE_CONVERSIONS: Final = ("DIAGNOSTIC_SOURCE",)
_BUNDLE_LIMITATIONS: Final = (
    "SIMULATION_DERIVED_DIAGNOSTIC",
    "NONOFFICIAL",
    "NOT_PUBLISHED",
    "NOT_ADMITTED_TO_EHS",
    "NO_MATERIALIZED_V3_SOURCE_ACCESS_OR_OBSERVATION",
    "SANITIZED_COMMITTED_EVENT_FIELDS_ONLY",
    "NO_WORLD_ACTOR_CAUSAL_OR_RNG_PAYLOAD",
)
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_IDENTIFIER = re.compile(r"^[A-Za-z0-9][A-Za-z0-9:._/-]{0,255}$")
_EVENT_TYPE = re.compile(r"^[A-Z][A-Z0-9_]{0,63}$")
_TYPED_REF_FIELDS = frozenset(
    {
        "ref_type",
        "object_id",
        "revision_id",
        "sha256",
        "schema_sha256",
        "artifact_path_hint",
        "valid_time",
        "selector",
    }
)
_TRACE_FIELDS = frozenset(
    {
        "trace_id",
        "checkpoint_ref",
        "event_or_process_ref",
        "visibility_class",
        "emitted_content_sha256",
        "trace_time",
        "permitted_conversions",
        "provenance_refs",
    }
)
_INSTANT_FIELDS = frozenset(
    {
        "calendar_id",
        "original_label",
        "normalized_ordinal",
        "subday_fraction",
        "precision",
        "boundary_convention",
        "uncertainty",
    }
)


def _mapping(value: object, label: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise TypeError(f"{label} must be an object")
    if any(not isinstance(key, str) for key in value):
        raise TypeError(f"{label} keys must be strings")
    return value


def _exact(value: object, expected: frozenset[str], label: str) -> Mapping[str, Any]:
    result = _mapping(value, label)
    actual = frozenset(result)
    if actual != expected:
        raise ValueError(
            f"{label} fields are incomplete or unknown "
            f"(missing={sorted(expected - actual)}, unknown={sorted(actual - expected)})"
        )
    return result


def _identifier(value: object, label: str) -> str:
    if not isinstance(value, str) or _IDENTIFIER.fullmatch(value) is None:
        raise ValueError(f"{label} must be a safe non-empty identifier")
    return value


def _digest(value: object, label: str) -> str:
    if not isinstance(value, str) or _SHA256.fullmatch(value) is None:
        raise ValueError(f"{label} must be a lowercase SHA-256")
    return value


def _fixed(value: object, expected: object, label: str) -> None:
    if type(value) is not type(expected) or value != expected:
        raise ValueError(f"{label} must be fixed to {expected!r}")


def _typed_ref_document(value: object, label: str) -> dict[str, object]:
    method = getattr(value, "to_dict", None)
    if not callable(method):
        raise TypeError(f"{label} must be a V3 TypedRef")
    document = dict(_exact(method(), _TYPED_REF_FIELDS, label))
    if document["ref_type"] != "object":
        raise ValueError(f"{label} must be an object TypedRef")
    _identifier(document["object_id"], f"{label} object_id")
    revision_id = document["revision_id"]
    if not isinstance(revision_id, str) or not revision_id:
        raise ValueError(f"{label} revision_id must be non-empty")
    _digest(document["sha256"], f"{label} sha256")
    for optional in (
        "schema_sha256",
        "artifact_path_hint",
        "valid_time",
        "selector",
    ):
        if document[optional] is not None:
            raise ValueError(f"{label} {optional} must be null at this boundary")
    return document


def _typed_ref_from_dict(
    baseline: FrozenBaseline, value: object, label: str
) -> object:
    fields = _exact(value, _TYPED_REF_FIELDS, label)
    reference = baseline.identity.TypedRef(
        fields["ref_type"],
        fields["sha256"],
        fields["object_id"],
        fields["revision_id"],
        fields["schema_sha256"],
        fields["artifact_path_hint"],
        fields["valid_time"],
        fields["selector"],
    )
    if _typed_ref_document(reference, label) != dict(fields):
        raise ValueError(f"{label} did not round-trip as an exact V3 TypedRef")
    return reference


def _instant_from_dict(baseline: FrozenBaseline, value: object) -> object:
    fields = _exact(value, _INSTANT_FIELDS, "trace time")
    label = fields["original_label"]
    if not isinstance(label, str):
        raise TypeError("trace time original_label must be a string")
    instant = baseline.identity.HistoricalInstant.parse(label)
    expected = instant.to_dict()
    if expected["uncertainty"] is None:
        expected["uncertainty"] = {}
    if expected != dict(fields):
        raise ValueError("trace time must be the canonical V3 historical instant")
    return instant


def _trace_document(value: object) -> dict[str, object]:
    method = getattr(value, "to_dict", None)
    if not callable(method):
        raise TypeError("world_trace must be a baseline WorldTrace")
    document = dict(_exact(method(), _TRACE_FIELDS, "world trace"))
    _identifier(document["trace_id"], "trace_id")
    _fixed(document["visibility_class"], _TRACE_VISIBILITY, "visibility_class")
    _fixed(
        document["permitted_conversions"],
        list(_TRACE_CONVERSIONS),
        "permitted_conversions",
    )
    _digest(document["emitted_content_sha256"], "emitted_content_sha256")
    _exact(document["checkpoint_ref"], _TYPED_REF_FIELDS, "checkpoint_ref")
    _exact(document["event_or_process_ref"], _TYPED_REF_FIELDS, "event ref")
    _exact(document["trace_time"], _INSTANT_FIELDS, "trace time")
    provenance = document["provenance_refs"]
    if not isinstance(provenance, list) or len(provenance) != 1:
        raise ValueError("world trace requires exactly one evolution-frame provenance ref")
    _exact(provenance[0], _TYPED_REF_FIELDS, "provenance ref")
    return document


def _world_trace_from_dict(
    baseline: FrozenBaseline, value: object
) -> object:
    fields = _exact(value, _TRACE_FIELDS, "world trace")
    conversions = fields["permitted_conversions"]
    provenance = fields["provenance_refs"]
    if not isinstance(conversions, list):
        raise TypeError("world trace permitted_conversions must be an array")
    if not isinstance(provenance, list):
        raise TypeError("world trace provenance_refs must be an array")
    trace = baseline.traces.WorldTrace(
        fields["trace_id"],
        _typed_ref_from_dict(baseline, fields["checkpoint_ref"], "checkpoint_ref"),
        _typed_ref_from_dict(
            baseline, fields["event_or_process_ref"], "event_or_process_ref"
        ),
        fields["visibility_class"],
        fields["emitted_content_sha256"],
        _instant_from_dict(baseline, fields["trace_time"]),
        tuple(conversions),
        tuple(
            _typed_ref_from_dict(baseline, item, "provenance_ref")
            for item in provenance
        ),
    )
    if _trace_document(trace) != dict(fields):
        raise ValueError("world trace did not round-trip canonically")
    return trace


@dataclass(frozen=True, slots=True)
class SanitizedEventContent:
    """The complete and exclusive content emitted across the trace boundary."""

    historical_date: str
    event_type: str
    participant_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.historical_date, str):
            raise TypeError("historical_date must be an ISO date string")
        try:
            parsed = date.fromisoformat(self.historical_date)
        except ValueError as error:
            raise ValueError("historical_date must use YYYY-MM-DD") from error
        if parsed.isoformat() != self.historical_date:
            raise ValueError("historical_date must use YYYY-MM-DD")
        if not isinstance(self.event_type, str) or _EVENT_TYPE.fullmatch(
            self.event_type
        ) is None:
            raise ValueError("event_type must be a normalized uppercase identifier")
        participants = tuple(self.participant_ids)
        if not participants:
            raise ValueError("participant_ids cannot be empty")
        for participant in participants:
            _identifier(participant, "participant_id")
        if len(participants) != len(set(participants)):
            raise ValueError("participant_ids cannot contain duplicates")
        object.__setattr__(self, "participant_ids", tuple(sorted(participants)))

    @property
    def content_sha256(self) -> str:
        return canonical_sha256(self.to_dict())

    def to_dict(self) -> dict[str, object]:
        return {
            "historical_date": self.historical_date,
            "event_type": self.event_type,
            "participant_ids": list(self.participant_ids),
        }

    @classmethod
    def from_dict(cls, value: object) -> "SanitizedEventContent":
        fields = _exact(
            value,
            frozenset({"historical_date", "event_type", "participant_ids"}),
            "sanitized emitted content",
        )
        participants = fields["participant_ids"]
        if not isinstance(participants, list):
            raise TypeError("participant_ids must be an array")
        return cls(
            historical_date=fields["historical_date"],
            event_type=fields["event_type"],
            participant_ids=tuple(participants),
        )


@dataclass(frozen=True, slots=True)
class CommittedTraceBundleEntry:
    """One admitted V3 trace plus its deliberately narrow emitted content."""

    world_trace: object
    emitted_content: SanitizedEventContent
    commit_receipt_sha256: str

    def __post_init__(self) -> None:
        trace = _trace_document(self.world_trace)
        if type(self.emitted_content) is not SanitizedEventContent:
            raise TypeError("emitted_content requires exact SanitizedEventContent")
        _digest(self.commit_receipt_sha256, "commit_receipt_sha256")
        if trace["emitted_content_sha256"] != self.emitted_content.content_sha256:
            raise ValueError("world trace does not bind its sanitized emitted content")
        object_ref = getattr(self.world_trace, "object_ref", None)
        _typed_ref_document(object_ref, "trace object_ref")

    @property
    def trace_id(self) -> str:
        return str(getattr(self.world_trace, "trace_id"))

    @property
    def trace_sha256(self) -> str:
        return str(getattr(self.world_trace, "object_ref").sha256)

    def to_dict(self) -> dict[str, object]:
        return {
            "world_trace": _trace_document(self.world_trace),
            "trace_sha256": self.trace_sha256,
            "commit_receipt_sha256": self.commit_receipt_sha256,
            "emitted_content": self.emitted_content.to_dict(),
        }

    @classmethod
    def from_dict(
        cls, value: object, *, baseline: FrozenBaseline
    ) -> "CommittedTraceBundleEntry":
        fields = _exact(
            value,
            frozenset(
                {
                    "world_trace",
                    "trace_sha256",
                    "commit_receipt_sha256",
                    "emitted_content",
                }
            ),
            "committed trace bundle entry",
        )
        supplied_trace_sha256 = _digest(fields["trace_sha256"], "trace_sha256")
        result = cls(
            world_trace=_world_trace_from_dict(baseline, fields["world_trace"]),
            emitted_content=SanitizedEventContent.from_dict(fields["emitted_content"]),
            commit_receipt_sha256=fields["commit_receipt_sha256"],
        )
        if result.trace_sha256 != supplied_trace_sha256:
            raise ValueError("trace_sha256 does not bind the exact WorldTrace")
        return result


def _receipt_sha256(run_id: str, checkpoint_ref: object, world_trace: object) -> str:
    return canonical_sha256(
        {
            "schema": "elba.simulation-runtime.trace-commit-receipt.v1",
            "operation": "TraceLedger.append_committed",
            "branch_id": run_id,
            "checkpoint_ref": _typed_ref_document(checkpoint_ref, "checkpoint_ref"),
            "trace_ref": _typed_ref_document(
                getattr(world_trace, "object_ref", None), "trace_ref"
            ),
        }
    )


def _bundle_id(checkpoint_ref: object, traces: tuple[CommittedTraceBundleEntry, ...]) -> str:
    digest = canonical_sha256(
        {
            "checkpoint_ref": _typed_ref_document(checkpoint_ref, "checkpoint_ref"),
            "trace_refs": [
                _typed_ref_document(item.world_trace.object_ref, "trace_ref")
                for item in traces
            ],
        }
    )
    return f"world-trace-bundle:{digest}"


@dataclass(frozen=True, slots=True)
class WorldTraceBundle:
    """Strict, content-hashed bundle of committed nonofficial diagnostics."""

    bundle_id: str
    run_id: str
    checkpoint_ref: object
    traces: tuple[CommittedTraceBundleEntry, ...]
    schema: str = field(default=WORLD_TRACE_BUNDLE_SCHEMA, init=False)
    status: str = field(default="COMMITTED", init=False)
    lane: str = field(default="NONOFFICIAL_DEVELOPMENT", init=False)
    classification: str = field(default="SIMULATION_DERIVED_DIAGNOSTIC", init=False)
    official: bool = field(default=False, init=False)
    publication_status: str = field(default="NOT_PUBLISHED", init=False)
    raw_world_truth_exposed: bool = field(default=False, init=False)
    ehs_status: str = field(default=NOT_CONNECTED, init=False)
    authority_grants: tuple[()] = field(default=(), init=False)
    limitations: tuple[str, ...] = field(default=_BUNDLE_LIMITATIONS, init=False)

    def __post_init__(self) -> None:
        _identifier(self.bundle_id, "bundle_id")
        _identifier(self.run_id, "run_id")
        checkpoint_document = _typed_ref_document(
            self.checkpoint_ref, "bundle checkpoint_ref"
        )
        traces = tuple(self.traces)
        if not traces or any(type(item) is not CommittedTraceBundleEntry for item in traces):
            raise ValueError("bundle requires exact committed trace entries")
        traces = tuple(sorted(traces, key=lambda item: item.trace_id))
        identities = tuple(item.trace_id for item in traces)
        if len(identities) != len(set(identities)):
            raise ValueError("bundle contains duplicate trace identities")
        for item in traces:
            trace_checkpoint = _trace_document(item.world_trace)["checkpoint_ref"]
            if trace_checkpoint != checkpoint_document:
                raise ValueError("bundle trace binds a different checkpoint")
            expected_receipt = _receipt_sha256(
                self.run_id, self.checkpoint_ref, item.world_trace
            )
            if item.commit_receipt_sha256 != expected_receipt:
                raise ValueError("trace commit receipt binding mismatch")
        object.__setattr__(self, "traces", traces)
        if self.bundle_id != _bundle_id(self.checkpoint_ref, traces):
            raise ValueError("bundle_id does not bind the exact checkpoint and traces")

    def _content_dict(self) -> dict[str, object]:
        return {
            "schema": self.schema,
            "bundle_id": self.bundle_id,
            "run_id": self.run_id,
            "checkpoint_ref": _typed_ref_document(
                self.checkpoint_ref, "bundle checkpoint_ref"
            ),
            "status": self.status,
            "lane": self.lane,
            "classification": self.classification,
            "official": self.official,
            "publication_status": self.publication_status,
            "raw_world_truth_exposed": self.raw_world_truth_exposed,
            "ehs_status": self.ehs_status,
            "authority_grants": list(self.authority_grants),
            "limitations": list(self.limitations),
            "traces": [item.to_dict() for item in self.traces],
        }

    @property
    def content_sha256(self) -> str:
        return canonical_sha256(self._content_dict())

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
    def from_dict(
        cls, value: object, *, baseline: FrozenBaseline
    ) -> "WorldTraceBundle":
        fields = _exact(
            value,
            frozenset(
                {
                    "schema",
                    "bundle_id",
                    "run_id",
                    "checkpoint_ref",
                    "status",
                    "lane",
                    "classification",
                    "official",
                    "publication_status",
                    "raw_world_truth_exposed",
                    "ehs_status",
                    "authority_grants",
                    "limitations",
                    "traces",
                    "content_sha256",
                }
            ),
            "world trace bundle",
        )
        for name, expected in (
            ("schema", WORLD_TRACE_BUNDLE_SCHEMA),
            ("status", "COMMITTED"),
            ("lane", "NONOFFICIAL_DEVELOPMENT"),
            ("classification", "SIMULATION_DERIVED_DIAGNOSTIC"),
            ("official", False),
            ("publication_status", "NOT_PUBLISHED"),
            ("raw_world_truth_exposed", False),
            ("ehs_status", NOT_CONNECTED),
            ("authority_grants", []),
            ("limitations", list(_BUNDLE_LIMITATIONS)),
        ):
            _fixed(fields[name], expected, name)
        supplied_sha256 = _digest(fields["content_sha256"], "content_sha256")
        body = {key: item for key, item in fields.items() if key != "content_sha256"}
        if canonical_sha256(body) != supplied_sha256:
            raise ValueError("world trace bundle content hash mismatch")
        serialized_traces = fields["traces"]
        if not isinstance(serialized_traces, list):
            raise TypeError("traces must be a JSON array")
        result = cls(
            bundle_id=fields["bundle_id"],
            run_id=fields["run_id"],
            checkpoint_ref=_typed_ref_from_dict(
                baseline, fields["checkpoint_ref"], "bundle checkpoint_ref"
            ),
            traces=tuple(
                CommittedTraceBundleEntry.from_dict(item, baseline=baseline)
                for item in serialized_traces
            ),
        )
        if result.content_sha256 != supplied_sha256:
            raise ValueError("world trace bundle is not canonically ordered")
        return result

    @classmethod
    def from_json(
        cls, payload: str | bytes | bytearray, *, baseline: FrozenBaseline
    ) -> "WorldTraceBundle":
        return cls.from_dict(strict_json_loads(payload), baseline=baseline)


def observation_package_from_bundle(
    bundle: WorldTraceBundle,
) -> CommittedObservationPackage:
    """Derive the one exact sanitized observation package for ``bundle``.

    This is also the writing-boundary authenticator: a self-consistent package
    is insufficient unless it is byte-for-byte equal to this projection of a
    strict, committed WorldTrace bundle.
    """

    if type(bundle) is not WorldTraceBundle:
        raise TypeError("bundle requires an exact WorldTraceBundle")
    checkpoint_id = str(getattr(bundle.checkpoint_ref, "object_id"))
    checkpoint_sha256 = str(getattr(bundle.checkpoint_ref, "sha256"))
    trace_refs: list[CommittedTraceReference] = []
    placeholders: list[SourcePlaceholder] = []
    observations: list[ObservationMetadata] = []
    for entry in bundle.traces:
        trace = entry.world_trace
        emitted = entry.emitted_content
        trace_sha256 = str(trace.object_ref.sha256)
        event_sha256 = str(trace.event_or_process_ref.sha256)
        trace_refs.append(
            CommittedTraceReference(
                trace_id=trace.trace_id,
                trace_sha256=trace_sha256,
                emitted_content_sha256=trace.emitted_content_sha256,
                checkpoint_id=checkpoint_id,
                checkpoint_sha256=checkpoint_sha256,
                branch_id=bundle.run_id,
                commit_receipt_sha256=entry.commit_receipt_sha256,
                visibility_class=trace.visibility_class,
                permitted_conversions=trace.permitted_conversions,
            )
        )
        placeholders.append(
            SourcePlaceholder(
                slot_id=f"source-slot:{trace_sha256}",
                source_id=f"runtime-diagnostic-source:{trace_sha256}",
                trace_id=trace.trace_id,
                expected_content_sha256=trace.emitted_content_sha256,
            )
        )
        observed_date = date.fromisoformat(emitted.historical_date)
        observations.append(
            ObservationMetadata(
                observation_id=f"diagnostic-observation:{event_sha256}",
                trace_id=trace.trace_id,
                historical_date=observed_date,
                information_cutoff=observed_date,
                event_type=emitted.event_type,
                participant_ids=emitted.participant_ids,
                observer_id="runtime:diagnostic-observer",
                method_id="method:sanitized-committed-event-fields-v1",
                uncertainty_notes=(
                    "Nonofficial runtime diagnostic; no V3 source, access, "
                    "ordinary observation, or EHS admission is materialized.",
                ),
            )
        )
    package_seed = canonical_sha256(
        {
            "checkpoint_ref": _typed_ref_document(
                bundle.checkpoint_ref, "checkpoint_ref"
            ),
            "trace_refs": [
                _typed_ref_document(item.world_trace.object_ref, "trace_ref")
                for item in bundle.traces
            ],
        }
    )
    return CommittedObservationPackage(
        package_id=f"observation-package:{package_seed}",
        run_id=bundle.run_id,
        trace_refs=tuple(trace_refs),
        source_placeholders=tuple(placeholders),
        observations=tuple(observations),
    )


def _validate_materialization_inputs(
    baseline: FrozenBaseline,
    session: SessionStore,
    checkpoint: CheckpointRecord,
    frames: tuple[EvolutionFrame, ...],
) -> tuple[EvolutionFrame, ...]:
    if type(baseline) is not FrozenBaseline:
        raise TypeError("baseline requires exact FrozenBaseline")
    if type(session) is not SessionStore:
        raise TypeError("session requires exact SessionStore")
    if type(checkpoint) is not CheckpointRecord:
        raise TypeError("checkpoint requires exact CheckpointRecord")
    if type(frames) is not tuple or not frames:
        raise ValueError("frames must be a non-empty tuple covering the checkpoint")
    if any(type(frame) is not EvolutionFrame for frame in frames):
        raise TypeError("frames require exact EvolutionFrame values")
    if not session.execution_lease_held:
        raise RuntimeError("trace materialization requires the session execution lease")

    committed = RuntimeCheckpointStore(baseline, session).load_current()
    if (
        committed.checkpoint_id != checkpoint.checkpoint_id
        or committed.checkpoint_sha256 != checkpoint.checkpoint_sha256
        or committed.state.to_dict() != checkpoint.state.to_dict()
    ):
        raise ValueError("checkpoint is not the authoritative committed CURRENT")
    operator = committed.operator_state
    if operator.get("runtime_profile") != "SR1_INTEGRATED":
        raise ValueError("trace materialization requires an integrated checkpoint")
    if committed.state.tick != len(frames):
        raise ValueError("evolution frames do not cover the committed checkpoint tick")
    if committed.state.event_count != sum(len(frame.events) for frame in frames):
        raise ValueError("evolution events do not cover the committed event frontier")

    head = ZERO_SHA256
    prior_resulting: str | None = None
    event_ids: set[str] = set()
    for index, frame in enumerate(frames):
        if frame.tick_index != index:
            raise ValueError("evolution frame tick sequence is not contiguous")
        if prior_resulting is not None and frame.parent_state_sha256 != prior_resulting:
            raise ValueError("evolution frame state-hash chain is broken")
        for event in frame.events:
            if event.event_id in event_ids:
                raise ValueError("evolution frames contain a duplicate event identity")
            event_ids.add(event.event_id)
        wrapper = {"previous_sha256": head, "frame": frame.to_dict()}
        head = baseline.canonical_sha256(wrapper)
        prior_resulting = frame.resulting_state_sha256
    expected_state_sha256 = baseline.canonical_sha256(
        committed.state.reproducibility_dict()
    )
    if prior_resulting != expected_state_sha256:
        raise ValueError("evolution frames do not bind the checkpoint simulation state")
    if frames[-1].historical_date != committed.state.current_date:
        raise ValueError("evolution frame date differs from the checkpoint frontier")
    if (
        operator.get("evolution_log_records") != len(frames)
        or operator.get("evolution_chain_head") != head
    ):
        raise ValueError("evolution frames do not bind the committed journal frontier")
    return frames


def load_evolution_frames(
    baseline: FrozenBaseline, session: SessionStore
) -> tuple[EvolutionFrame, ...]:
    """Strictly decode the evolution journal for independent boundary checks."""

    if type(baseline) is not FrozenBaseline or type(session) is not SessionStore:
        raise TypeError("exact baseline and session values are required")
    raw = session.evolution_path.read_bytes()
    if not raw or not raw.endswith(b"\n"):
        raise ValueError("committed evolution journal is empty or partial")
    frames: list[EvolutionFrame] = []
    previous = ZERO_SHA256
    for line_number, line in enumerate(raw.splitlines(), start=1):
        record = _exact(
            strict_json_loads(line),
            frozenset({"previous_sha256", "frame", "chain_sha256"}),
            f"evolution journal line {line_number}",
        )
        if record["previous_sha256"] != previous:
            raise ValueError("evolution journal chain is discontinuous")
        expected = baseline.canonical_sha256(
            {
                "previous_sha256": record["previous_sha256"],
                "frame": record["frame"],
            }
        )
        if record["chain_sha256"] != expected:
            raise ValueError("evolution journal chain hash mismatch")
        frames.append(EvolutionFrame.from_dict(record["frame"]))
        previous = expected
    return tuple(frames)


def derive_committed_observation(
    baseline: FrozenBaseline,
    session: SessionStore,
    checkpoint: CheckpointRecord,
    frames: tuple[EvolutionFrame, ...],
) -> tuple[WorldTraceBundle, CommittedObservationPackage]:
    """Derive exact artifacts from a committed checkpoint without publishing.

    The caller must already hold ``session.execution_lock()``.  Parsed frames
    are required explicitly so this function does not create a second journal
    parser or weaken the checkpoint store's verified evolution frontier.
    """

    frames = _validate_materialization_inputs(baseline, session, checkpoint, frames)
    checkpoint_ref = baseline.identity.TypedRef(
        "object",
        checkpoint.checkpoint_sha256,
        checkpoint.checkpoint_id,
        f"{checkpoint.checkpoint_id}:{checkpoint.checkpoint_sha256}",
    )
    repository = baseline.checkpoint.CheckpointRepository(session.run_root)
    ledger = baseline.traces.TraceLedger(repository, session.run_id)
    entries: list[CommittedTraceBundleEntry] = []

    for frame in frames:
        frame_id = f"evolution-frame:{frame.tick_index}"
        provenance_ref = baseline.identity.TypedRef(
            "object",
            frame.content_sha256,
            frame_id,
            f"{frame_id}:{frame.content_sha256}",
        )
        for event in frame.events:
            emitted = SanitizedEventContent(
                historical_date=event.historical_date,
                event_type=event.event_type,
                participant_ids=event.participant_ids,
            )
            event_ref = baseline.identity.TypedRef(
                "object",
                event.content_sha256,
                event.event_id,
                f"{event.event_id}:{event.content_sha256}",
            )
            trace_id = f"trace:{event.content_sha256}"
            trace = baseline.traces.WorldTrace(
                trace_id,
                checkpoint_ref,
                event_ref,
                _TRACE_VISIBILITY,
                emitted.content_sha256,
                baseline.identity.HistoricalInstant.parse(event.historical_date),
                _TRACE_CONVERSIONS,
                (provenance_ref,),
            )
            if type(trace) is not baseline.traces.WorldTrace:
                raise TypeError("baseline did not construct an exact WorldTrace")
            ledger.append_committed(trace)
            if not ledger.contains_exact(trace):
                raise RuntimeError("TraceLedger did not retain the admitted WorldTrace")
            receipt_sha256 = _receipt_sha256(session.run_id, checkpoint_ref, trace)
            entries.append(
                CommittedTraceBundleEntry(trace, emitted, receipt_sha256)
            )

    ordered_entries = tuple(sorted(entries, key=lambda item: item.trace_id))
    bundle = WorldTraceBundle(
        bundle_id=_bundle_id(checkpoint_ref, ordered_entries),
        run_id=session.run_id,
        checkpoint_ref=checkpoint_ref,
        traces=ordered_entries,
    )
    package = observation_package_from_bundle(bundle)
    return bundle, package


def materialize_committed_observation(
    baseline: FrozenBaseline,
    session: SessionStore,
    checkpoint: CheckpointRecord,
    frames: tuple[EvolutionFrame, ...],
) -> tuple[WorldTraceBundle, CommittedObservationPackage]:
    """Derive and atomically replace each committed boundary artifact."""

    bundle, package = derive_committed_observation(
        baseline, session, checkpoint, frames
    )
    session.write_world_trace(bundle.to_dict())
    session.write_observation_package(package.to_dict())
    return bundle, package
