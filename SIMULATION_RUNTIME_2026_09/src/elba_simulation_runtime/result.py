"""Serializable simulation output and the future interpretation seam.

The SR-0 runtime deliberately has no dependency on a historiography system.
Its only integration surface is the protocol declared in this module.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from types import MappingProxyType
from typing import Any, Final, Mapping, Protocol, runtime_checkable


NOT_CONNECTED: Final = "NOT_CONNECTED"
HANDOFF_SCHEMA: Final = "elba.simulation-runtime.historical-interpretation-handoff.v1"
HANDOFF_DIRECTION: Final = "SIMULATION_RESULT_TO_HISTORICAL_INTERPRETATION"
HANDOFF_REQUIRED_ADAPTER: Final = "COMMITTED_TRACE_SOURCE_OBSERVATION_EHS_ADMISSION"
REFERENCE_ONLY: Final = "REFERENCES_ONLY"
OBSERVATION_ONLY: Final = "CANONICAL_OBSERVATION_ONLY"
NOT_MATERIALIZED: Final = "NOT_MATERIALIZED"
_ZERO_SHA256: Final = "0" * 64

_REFERENCE_KINDS: Final = frozenset(
    {
        "simulation-result",
        "checkpoint",
        "world-trace",
        "source-artifact",
        "observation",
    }
)
_SUPPORTED_RESOLUTIONS: Final = frozenset({"daily", "weekly", "monthly", "annual"})

Numeric = int | float
NumericMap = Mapping[str, Numeric]
ActorMap = Mapping[str, NumericMap]


def _canonical_sha256(value: Mapping[str, object]) -> str:
    encoded = json.dumps(
        value,
        allow_nan=False,
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _require_exact_keys(
    value: Mapping[str, Any], expected: frozenset[str], field_name: str
) -> None:
    if not isinstance(value, Mapping):
        raise TypeError(f"{field_name} must be a mapping")
    keys = tuple(value)
    if any(not isinstance(key, str) for key in keys):
        raise TypeError(f"{field_name} keys must be strings")
    actual = frozenset(keys)
    missing = sorted(expected - actual)
    unknown = sorted(actual - expected)
    if missing or unknown:
        details: list[str] = []
        if missing:
            details.append(f"missing {missing}")
        if unknown:
            details.append(f"unknown {unknown}")
        raise ValueError(f"{field_name} has invalid fields: {', '.join(details)}")


def _freeze_numeric_map(value: Mapping[str, Numeric], field_name: str) -> NumericMap:
    if not isinstance(value, Mapping):
        raise TypeError(f"{field_name} must be a mapping")
    result: dict[str, Numeric] = {}
    for key, item in value.items():
        if not isinstance(key, str) or not key:
            raise ValueError(f"{field_name} keys must be non-empty strings")
        if isinstance(item, bool) or not isinstance(item, (int, float)):
            raise TypeError(f"{field_name}.{key} must be numeric")
        if isinstance(item, float) and not math.isfinite(item):
            raise ValueError(f"{field_name}.{key} must be finite")
        result[key] = item
    return MappingProxyType(result)


def _freeze_actors(value: Mapping[str, Mapping[str, Numeric]]) -> ActorMap:
    if not isinstance(value, Mapping):
        raise TypeError("actor_states must be a mapping")
    return MappingProxyType(
        {
            actor_id: _freeze_numeric_map(state, f"actor_states.{actor_id}")
            for actor_id, state in value.items()
            if isinstance(actor_id, str) and actor_id
        }
    )


def _require_date(value: date, field_name: str) -> None:
    if not isinstance(value, date) or isinstance(value, datetime):
        raise TypeError(f"{field_name} must be a date")


@dataclass(frozen=True, slots=True)
class ContentBoundReference:
    """Opaque identity and digest for an artifact; never the artifact payload.

    The reserved ``NOT_MATERIALIZED``/zero-digest pair records an absent future
    artifact without pretending the zero digest binds retrievable content.
    """

    kind: str
    object_id: str
    content_sha256: str

    def __post_init__(self) -> None:
        if self.kind not in _REFERENCE_KINDS:
            raise ValueError(f"unsupported historical handoff reference kind: {self.kind!r}")
        if not isinstance(self.object_id, str) or not self.object_id:
            raise ValueError("object_id must be a non-empty string")
        if not isinstance(self.content_sha256, str) or re.fullmatch(
            r"[0-9a-f]{64}", self.content_sha256
        ) is None:
            raise ValueError("content_sha256 must be a lowercase SHA-256 digest")
        pending_id = self.object_id == NOT_MATERIALIZED
        pending_digest = self.content_sha256 == _ZERO_SHA256
        if pending_id != pending_digest:
            raise ValueError(
                "NOT_MATERIALIZED references require the reserved zero digest, "
                "and the zero digest requires NOT_MATERIALIZED"
            )

    @property
    def is_materialized(self) -> bool:
        return self.object_id != NOT_MATERIALIZED

    def to_dict(self) -> dict[str, str]:
        return {
            "kind": self.kind,
            "object_id": self.object_id,
            "content_sha256": self.content_sha256,
        }

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "ContentBoundReference":
        _require_exact_keys(
            value,
            frozenset({"kind", "object_id", "content_sha256"}),
            "content-bound reference",
        )
        return cls(
            kind=value["kind"],
            object_id=value["object_id"],
            content_sha256=value["content_sha256"],
        )


@dataclass(frozen=True, slots=True)
class HistoricalInterpretationHandoff:
    """Reference-only boundary for a future historical interpretation system.

    The handoff carries provenance identities and hashes, never simulation world
    or actor payloads.  The fixed policy fields make that restriction explicit
    in serialized form as well as in the Python type.
    """

    run_id: str
    result_ref: ContentBoundReference
    checkpoint_ref: ContentBoundReference
    trace_ref: ContentBoundReference
    source_ref: ContentBoundReference
    observation_ref: ContentBoundReference
    schema: str = field(default=HANDOFF_SCHEMA, init=False)
    direction: str = field(default=HANDOFF_DIRECTION, init=False)
    required_adapter: str = field(default=HANDOFF_REQUIRED_ADAPTER, init=False)
    status: str = field(default=NOT_CONNECTED, init=False)
    official: bool = field(default=False, init=False)
    payload_policy: str = field(default=REFERENCE_ONLY, init=False)
    admission_policy: str = field(default=OBSERVATION_ONLY, init=False)
    raw_world_truth_exposed: bool = field(default=False, init=False)

    def __post_init__(self) -> None:
        if not isinstance(self.run_id, str) or not self.run_id:
            raise ValueError("run_id must be a non-empty string")
        expected_kinds = {
            "result_ref": "simulation-result",
            "checkpoint_ref": "checkpoint",
            "trace_ref": "world-trace",
            "source_ref": "source-artifact",
            "observation_ref": "observation",
        }
        for field_name, expected_kind in expected_kinds.items():
            reference = getattr(self, field_name)
            if not isinstance(reference, ContentBoundReference):
                raise TypeError(f"{field_name} must be a ContentBoundReference")
            if reference.kind != expected_kind:
                raise ValueError(f"{field_name} must have kind {expected_kind!r}")
        if not self.result_ref.is_materialized or not self.checkpoint_ref.is_materialized:
            raise ValueError("result_ref and checkpoint_ref must reference materialized artifacts")

    def _content_dict(self) -> dict[str, object]:
        return {
            "schema": self.schema,
            "run_id": self.run_id,
            "direction": self.direction,
            "required_adapter": self.required_adapter,
            "status": self.status,
            "official": self.official,
            "payload_policy": self.payload_policy,
            "admission_policy": self.admission_policy,
            "raw_world_truth_exposed": self.raw_world_truth_exposed,
            "result_ref": self.result_ref.to_dict(),
            "checkpoint_ref": self.checkpoint_ref.to_dict(),
            "trace_ref": self.trace_ref.to_dict(),
            "source_ref": self.source_ref.to_dict(),
            "observation_ref": self.observation_ref.to_dict(),
        }

    @property
    def content_sha256(self) -> str:
        return _canonical_sha256(self._content_dict())

    def to_dict(self) -> dict[str, object]:
        value = self._content_dict()
        value["content_sha256"] = self.content_sha256
        return value

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "HistoricalInterpretationHandoff":
        expected = frozenset(
            {
                "schema",
                "run_id",
                "direction",
                "required_adapter",
                "status",
                "official",
                "payload_policy",
                "admission_policy",
                "raw_world_truth_exposed",
                "result_ref",
                "checkpoint_ref",
                "trace_ref",
                "source_ref",
                "observation_ref",
                "content_sha256",
            }
        )
        _require_exact_keys(value, expected, "historical interpretation handoff")
        fixed_fields = {
            "schema": HANDOFF_SCHEMA,
            "direction": HANDOFF_DIRECTION,
            "required_adapter": HANDOFF_REQUIRED_ADAPTER,
            "status": NOT_CONNECTED,
            "official": False,
            "payload_policy": REFERENCE_ONLY,
            "admission_policy": OBSERVATION_ONLY,
            "raw_world_truth_exposed": False,
        }
        for field_name, expected_value in fixed_fields.items():
            if value[field_name] != expected_value or type(value[field_name]) is not type(
                expected_value
            ):
                raise ValueError(
                    f"historical interpretation handoff requires "
                    f"{field_name}={expected_value!r}"
                )
        recorded_sha256 = value["content_sha256"]
        if not isinstance(recorded_sha256, str) or re.fullmatch(
            r"[0-9a-f]{64}", recorded_sha256
        ) is None:
            raise ValueError("handoff content_sha256 must be a lowercase SHA-256 digest")
        body = {key: item for key, item in value.items() if key != "content_sha256"}
        if _canonical_sha256(body) != recorded_sha256:
            raise ValueError("historical interpretation handoff content hash mismatch")
        handoff = cls(
            run_id=value["run_id"],
            result_ref=ContentBoundReference.from_dict(value["result_ref"]),
            checkpoint_ref=ContentBoundReference.from_dict(value["checkpoint_ref"]),
            trace_ref=ContentBoundReference.from_dict(value["trace_ref"]),
            source_ref=ContentBoundReference.from_dict(value["source_ref"]),
            observation_ref=ContentBoundReference.from_dict(value["observation_ref"]),
        )
        if handoff.content_sha256 != recorded_sha256:
            raise ValueError("historical interpretation handoff did not round-trip canonically")
        return handoff


@dataclass(frozen=True, slots=True)
class SimulationResult:
    """Deterministic, JSON-serializable summary of a simulation run."""

    run_id: str
    scenario_name: str
    scenario_digest: str
    start_date: date
    end_date: date
    final_date: date
    resolution: str
    ticks_completed: int
    event_count: int
    world_state: NumericMap
    actor_states: ActorMap
    warnings: tuple[str, ...] = ()
    status: str = "COMPLETED"
    official: bool = False
    interpretation_status: str = NOT_CONNECTED

    def __post_init__(self) -> None:
        for field_name in ("run_id", "scenario_name", "resolution", "status"):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value:
                raise ValueError(f"{field_name} must be a non-empty string")
        if not isinstance(self.scenario_digest, str) or re.fullmatch(
            r"[0-9a-f]{64}", self.scenario_digest
        ) is None:
            raise ValueError("scenario_digest must be a lowercase SHA-256 digest")
        if self.resolution not in _SUPPORTED_RESOLUTIONS:
            raise ValueError("simulation result has an unsupported resolution")
        if self.status != "COMPLETED":
            raise ValueError("simulation result status must be COMPLETED")
        for field_name in ("start_date", "end_date", "final_date"):
            _require_date(getattr(self, field_name), field_name)
        if self.start_date > self.end_date:
            raise ValueError("start_date must not be after end_date")
        if not self.start_date <= self.final_date <= self.end_date:
            raise ValueError("final_date must lie inside the requested date range")
        for field_name in ("ticks_completed", "event_count"):
            value = getattr(self, field_name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{field_name} must be a non-negative integer")
        if not isinstance(self.official, bool) or self.official:
            raise ValueError("SR-0 results must explicitly remain nonofficial")
        if self.interpretation_status != NOT_CONNECTED:
            raise ValueError("historical interpretation must remain NOT_CONNECTED in SR-0")
        object.__setattr__(
            self, "world_state", _freeze_numeric_map(self.world_state, "world_state")
        )
        frozen_actors = _freeze_actors(self.actor_states)
        if len(frozen_actors) != len(self.actor_states):
            raise ValueError("actor state keys must be non-empty strings")
        object.__setattr__(self, "actor_states", frozen_actors)
        if isinstance(self.warnings, (str, bytes)):
            raise TypeError("warnings must be a sequence of strings")
        warnings = tuple(self.warnings)
        if any(not isinstance(warning, str) or not warning for warning in warnings):
            raise ValueError("warnings must contain non-empty strings")
        object.__setattr__(self, "warnings", warnings)

    def to_dict(self) -> dict[str, object]:
        return {
            "run_id": self.run_id,
            "scenario_name": self.scenario_name,
            "scenario_digest": self.scenario_digest,
            "start_date": self.start_date.isoformat(),
            "end_date": self.end_date.isoformat(),
            "final_date": self.final_date.isoformat(),
            "resolution": self.resolution,
            "ticks_completed": self.ticks_completed,
            "event_count": self.event_count,
            "world_state": dict(self.world_state),
            "actor_states": {
                actor_id: dict(state) for actor_id, state in self.actor_states.items()
            },
            "warnings": list(self.warnings),
            "status": self.status,
            "official": self.official,
            "interpretation_status": self.interpretation_status,
        }

    def to_json(self, *, indent: int | None = None) -> str:
        separators = None if indent is not None else (",", ":")
        return json.dumps(
            self.to_dict(),
            allow_nan=False,
            ensure_ascii=False,
            indent=indent,
            separators=separators,
            sort_keys=True,
        )

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "SimulationResult":
        _require_exact_keys(
            value,
            frozenset(
                {
                    "run_id",
                    "scenario_name",
                    "scenario_digest",
                    "start_date",
                    "end_date",
                    "final_date",
                    "resolution",
                    "ticks_completed",
                    "event_count",
                    "world_state",
                    "actor_states",
                    "warnings",
                    "status",
                    "official",
                    "interpretation_status",
                }
            ),
            "simulation result",
        )
        if not isinstance(value["warnings"], list):
            raise TypeError("warnings must be a JSON array")

        def parsed_date(name: str) -> date:
            raw = value[name]
            if not isinstance(raw, str):
                raise TypeError(f"{name} must be an ISO date string")
            parsed = date.fromisoformat(raw)
            if parsed.isoformat() != raw:
                raise ValueError(f"{name} must use YYYY-MM-DD")
            return parsed

        return cls(
            run_id=value["run_id"],
            scenario_name=value["scenario_name"],
            scenario_digest=value["scenario_digest"],
            start_date=parsed_date("start_date"),
            end_date=parsed_date("end_date"),
            final_date=parsed_date("final_date"),
            resolution=value["resolution"],
            ticks_completed=value["ticks_completed"],
            event_count=value["event_count"],
            world_state=value["world_state"],
            actor_states=value["actor_states"],
            warnings=tuple(value["warnings"]),
            status=value["status"],
            official=value["official"],
            interpretation_status=value["interpretation_status"],
        )


@runtime_checkable
class HistoricalInterpretationPipeline(Protocol):
    """Future consumer of an observation-gated, reference-only handoff."""

    @property
    def status(self) -> str: ...

    def interpret(self, handoff: HistoricalInterpretationHandoff) -> Mapping[str, object]: ...
