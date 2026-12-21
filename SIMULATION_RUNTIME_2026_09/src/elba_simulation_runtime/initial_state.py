"""SR-1 provenance-bound, nonofficial historical initial-state projection.

This module deliberately does not read or copy Canon.  It loads a compact
workspace-owned projection whose every runtime number is bound to an exact
source hash, JSON Pointer, and deterministic transform.  The source artifacts
remain external and read-only.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
from dataclasses import dataclass
from datetime import date, datetime
from importlib.resources import files
from pathlib import Path
from types import MappingProxyType
from typing import Any, Mapping


BUILT_IN_INITIAL_STATE = "europe-1890-12-31"
INITIAL_STATE_SCHEMA = "ELBA-SR1-INITIAL-STATE-1"
INITIAL_STATE_VERSION = "1.0.0"
INITIAL_STATE_DATE = date(1890, 12, 31)
INITIAL_STATE_TIME = "1890-12-31T23:59:59"
NEXT_RUNTIME_DATE = date(1891, 1, 1)
NONOFFICIAL_LANE = "DERIVED_NONOFFICIAL"
NONOFFICIAL_CLASSIFICATION = "NONOFFICIAL_DEVELOPMENT"

LEGACY_VALUE_CLASSIFICATION = "LEGACY_HWS35_MODEL_VALUE"
DERIVED_PROJECTION_CLASSIFICATION = "DERIVED_NONOFFICIAL"
DERIVED_FEATURE_CLASSIFICATION = "DERIVED_MODEL_FEATURE"

EXPECTED_ACTORS = frozenset(
    {
        "AUT::government",
        "GBR::government",
        "OTT::government",
        "PRU::government",
        "RUS::government",
    }
)
EXPECTED_WORLD_FIELDS = frozenset(
    {
        "economic_activity",
        "external_pressure",
        "institutional_capacity",
        "last_event_count",
        "resource_pressure",
        "social_tension",
        "stability",
        "tension",
        "trade_connectivity",
    }
)
EXPECTED_RUNTIME_FIELDS = frozenset(
    {"influence", "readiness", "resources", "risk_tolerance", "sensitivity"}
)
EXPECTED_GOAL_FIELDS = frozenset(
    {"fiscal_stability", "growth", "legitimacy", "peace", "security"}
)
EXPECTED_CONSTRAINT_FIELDS = frozenset({"finance_stress", "state_capacity"})
EXPECTED_MILITARY_FIELDS = frozenset(
    {"mobilization", "personnel", "readiness", "threat", "war_exhaustion"}
)
EXPECTED_DIPLOMACY_FIELDS = frozenset({"threat_mean", "trust_mean"})

_HASHES = {
    "canon-boundary": {
        "artifact_sha256": "f0ac5c258612ae2cdbb14ef8febcd6e33649f7eb557250836ffe7aa9bdd0880d",
        "member_sha256": "f1f8c840843ca1e25ae7531ae6e59b4b0f188d749d258ebe74e8f2ba961144e1",
    },
    "day0-realization": {
        "artifact_sha256": "7516a2079050c2e5044c00bf2afc9209f162bea9cf28e07233d2632de5340ecd",
        "member_sha256": None,
    },
    "v3-legacy-id-map": {
        "artifact_sha256": "bf1d9114b954c8c29b9e5decf21e4896a21c949c5c8a5f34d67e9264b81e5a1d",
        "member_sha256": None,
    },
}
_CANON_MEMBER = "docs/authority/FOUNDATIONAL_CANON_1890_BOUNDARY_STATE_v1.0.json"
_BASELINE_REVISION = "ebc08c17dcf4f94f445909148367f34edd586de2"
_IDENTITY_SEMANTICS = (
    "HWS35_GENERIC_TECHNICAL_POLICY_AGENT; NOT_A_HISTORICAL_PERSON; "
    "NOT_INDEPENDENT_HISTORICAL_EVIDENCE"
)

Numeric = int | float


def canonical_json_bytes(value: object) -> bytes:
    """Return the stable UTF-8 encoding used for InitialState identity."""

    return json.dumps(
        value,
        allow_nan=False,
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")


def canonical_sha256(value: object) -> str:
    return hashlib.sha256(canonical_json_bytes(value)).hexdigest()


def _object_without_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    value: dict[str, Any] = {}
    for key, item in pairs:
        if key in value:
            raise ValueError(f"duplicate JSON key: {key!r}")
        value[key] = item
    return value


def _reject_nonfinite_json(value: str) -> None:
    raise ValueError(f"non-finite JSON number is not permitted: {value}")


def _parse_document(raw: str, source_label: str) -> Mapping[str, Any]:
    try:
        value = json.loads(
            raw,
            object_pairs_hook=_object_without_duplicates,
            parse_constant=_reject_nonfinite_json,
        )
    except (json.JSONDecodeError, UnicodeError) as exc:
        raise ValueError(f"InitialState JSON is invalid: {source_label}") from exc
    if not isinstance(value, dict):
        raise TypeError("InitialState document must be a JSON object")
    return value


def _exact_fields(value: object, expected: set[str], label: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise TypeError(f"{label} must be an object")
    missing = expected - set(value)
    unknown = set(value) - expected
    if missing:
        raise ValueError(f"{label} fields are missing: {sorted(missing)}")
    if unknown:
        raise ValueError(f"unknown {label} fields: {sorted(unknown)}")
    return value


def _text(value: object, label: str) -> str:
    if not isinstance(value, str) or not value or value != value.strip():
        raise ValueError(f"{label} must be a non-empty trimmed string")
    return value


def _optional_text(value: object, label: str) -> str | None:
    if value is None:
        return None
    return _text(value, label)


def _hash(value: object, label: str) -> str:
    text = _text(value, label)
    if len(text) != 64 or any(character not in "0123456789abcdef" for character in text):
        raise ValueError(f"{label} must be a lowercase SHA-256 digest")
    return text


def _numeric(value: object, label: str) -> Numeric:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{label} must be numeric (boolean is not numeric)")
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError(f"{label} must be finite")
    return value


def _iso_date(value: object, label: str) -> date:
    text = _text(value, label)
    try:
        parsed = date.fromisoformat(text)
    except ValueError as exc:
        raise ValueError(f"{label} must use YYYY-MM-DD") from exc
    if parsed.isoformat() != text:
        raise ValueError(f"{label} must use YYYY-MM-DD")
    return parsed


def _logical_path(value: object, label: str) -> str:
    text = _text(value, label)
    normalized = text.replace("\\", "/")
    if normalized.startswith("/") or ":" in normalized.split("/", 1)[0]:
        raise ValueError(f"{label} must be a logical relative path hint")
    if any(part in {"", ".", ".."} for part in normalized.split("/")):
        raise ValueError(f"{label} contains an unsafe path component")
    return normalized


def _json_pointer(value: object, label: str) -> str:
    pointer = _text(value, label)
    if not pointer.startswith("/") or "//" in pointer:
        raise ValueError(f"{label} must be an absolute JSON Pointer")
    return pointer


@dataclass(frozen=True, slots=True)
class SourceReference:
    source_id: str
    source_kind: str
    artifact_sha256: str
    artifact_path_hint: str
    revision_id: str | None
    schema_id: str
    classification: str
    valid_time: str | None
    member_path: str | None
    member_sha256: str | None

    def __post_init__(self) -> None:
        _text(self.source_id, "source_id")
        if self.source_kind not in {"ARCHIVE_MEMBER", "JSON_ARTIFACT"}:
            raise ValueError("unsupported source_kind")
        _hash(self.artifact_sha256, f"{self.source_id}.artifact_sha256")
        object.__setattr__(
            self,
            "artifact_path_hint",
            _logical_path(self.artifact_path_hint, f"{self.source_id}.artifact_path_hint"),
        )
        _optional_text(self.revision_id, f"{self.source_id}.revision_id")
        _text(self.schema_id, f"{self.source_id}.schema_id")
        _text(self.classification, f"{self.source_id}.classification")
        if self.valid_time is not None and self.valid_time != INITIAL_STATE_TIME:
            raise ValueError("initial-state source valid_time exceeds or differs from the Day-0 cutoff")
        if self.source_kind == "ARCHIVE_MEMBER":
            object.__setattr__(
                self,
                "member_path",
                _logical_path(self.member_path, f"{self.source_id}.member_path"),
            )
            _hash(self.member_sha256, f"{self.source_id}.member_sha256")
        elif self.member_path is not None or self.member_sha256 is not None:
            raise ValueError("non-archive source cannot declare archive-member fields")

    @classmethod
    def from_mapping(cls, value: object) -> "SourceReference":
        item = _exact_fields(
            value,
            {
                "source_id",
                "source_kind",
                "artifact_sha256",
                "artifact_path_hint",
                "revision_id",
                "schema_id",
                "classification",
                "valid_time",
                "member_path",
                "member_sha256",
            },
            "source reference",
        )
        return cls(**item)

    def to_dict(self) -> dict[str, object]:
        return {
            "source_id": self.source_id,
            "source_kind": self.source_kind,
            "artifact_sha256": self.artifact_sha256,
            "artifact_path_hint": self.artifact_path_hint,
            "revision_id": self.revision_id,
            "schema_id": self.schema_id,
            "classification": self.classification,
            "valid_time": self.valid_time,
            "member_path": self.member_path,
            "member_sha256": self.member_sha256,
        }


@dataclass(frozen=True, slots=True)
class ProvenanceBinding:
    source_id: str
    selector: str

    def __post_init__(self) -> None:
        _text(self.source_id, "provenance source_id")
        _json_pointer(self.selector, "provenance selector")

    @classmethod
    def from_mapping(cls, value: object) -> "ProvenanceBinding":
        item = _exact_fields(value, {"source_id", "selector"}, "provenance binding")
        return cls(source_id=item["source_id"], selector=item["selector"])

    def to_dict(self) -> dict[str, str]:
        return {"source_id": self.source_id, "selector": self.selector}


@dataclass(frozen=True, slots=True)
class NumericSourceInput:
    value: Numeric
    source_id: str
    selector: str

    def __post_init__(self) -> None:
        _numeric(self.value, "numeric source input value")
        _text(self.source_id, "numeric source input source_id")
        _json_pointer(self.selector, "numeric source input selector")

    @classmethod
    def from_mapping(cls, value: object) -> "NumericSourceInput":
        item = _exact_fields(value, {"value", "source_id", "selector"}, "numeric source input")
        return cls(value=item["value"], source_id=item["source_id"], selector=item["selector"])

    def to_dict(self) -> dict[str, object]:
        return {"value": self.value, "source_id": self.source_id, "selector": self.selector}


@dataclass(frozen=True, slots=True)
class NumericProjection:
    value: Numeric
    value_classification: str
    projection_classification: str
    transform_id: str
    inputs: tuple[NumericSourceInput, ...]

    def __post_init__(self) -> None:
        _numeric(self.value, "numeric projection value")
        if self.value_classification != LEGACY_VALUE_CLASSIFICATION:
            raise ValueError("runtime numbers must retain LEGACY_HWS35_MODEL_VALUE classification")
        if self.projection_classification != DERIVED_PROJECTION_CLASSIFICATION:
            raise ValueError("runtime numbers must be explicitly DERIVED_NONOFFICIAL")
        if not self.inputs:
            raise ValueError("numeric projection requires at least one provenance input")
        if self.transform_id == "IDENTITY_V1":
            if len(self.inputs) != 1 or self.value != self.inputs[0].value:
                raise ValueError("IDENTITY_V1 output must exactly equal its sole input")
        elif self.transform_id == "ONE_MINUS_V1":
            if len(self.inputs) != 1 or self.value != 1.0 - self.inputs[0].value:
                raise ValueError("ONE_MINUS_V1 output does not match its input")
        elif self.transform_id == "ARITHMETIC_MEAN_V1":
            expected = math.fsum(float(item.value) for item in self.inputs) / len(self.inputs)
            if self.value != expected:
                raise ValueError("ARITHMETIC_MEAN_V1 output does not match its inputs")
        else:
            raise ValueError(f"unsupported numeric transform: {self.transform_id!r}")

    @classmethod
    def from_mapping(cls, value: object) -> "NumericProjection":
        item = _exact_fields(
            value,
            {
                "value",
                "value_classification",
                "projection_classification",
                "transform_id",
                "inputs",
            },
            "numeric projection",
        )
        if not isinstance(item["inputs"], list):
            raise TypeError("numeric projection inputs must be an array")
        return cls(
            value=item["value"],
            value_classification=item["value_classification"],
            projection_classification=item["projection_classification"],
            transform_id=item["transform_id"],
            inputs=tuple(NumericSourceInput.from_mapping(entry) for entry in item["inputs"]),
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "value": self.value,
            "value_classification": self.value_classification,
            "projection_classification": self.projection_classification,
            "transform_id": self.transform_id,
            "inputs": [item.to_dict() for item in self.inputs],
        }


def _projection_map(
    value: object,
    label: str,
    expected_fields: frozenset[str],
) -> Mapping[str, NumericProjection]:
    if not isinstance(value, Mapping):
        raise TypeError(f"{label} must be an object")
    if set(value) != expected_fields:
        raise ValueError(f"{label} fields must be exactly {sorted(expected_fields)}")
    parsed = {
        _text(key, f"{label} key"): NumericProjection.from_mapping(item)
        for key, item in value.items()
    }
    return MappingProxyType(parsed)


@dataclass(frozen=True, slots=True)
class ActorMetadata:
    country_id: str
    role: str
    legacy_actor_id: str
    v3_actor_id: str
    v3_entity_id: str
    qualification_class: str
    historical_person_claimed: bool
    identity_semantics: str
    source_bindings: tuple[ProvenanceBinding, ...]

    def __post_init__(self) -> None:
        country = _text(self.country_id, "actor country_id")
        if self.role != "government" or self.legacy_actor_id != f"{country}::government":
            raise ValueError("SR-1 actor metadata must describe the source government slot")
        expected_actor = f"urn:elba:v3:actor:europe1890:{country.casefold()}-government"
        expected_entity = f"urn:elba:v3:entity:europe1890:{country.casefold()}"
        if self.v3_actor_id != expected_actor or self.v3_entity_id != expected_entity:
            raise ValueError("actor V3 identities do not match the reversible Europe-1890 mapping")
        if self.qualification_class != "EXPLICIT_HWS_CORE_TECHNICAL_PRIOR":
            raise ValueError("actor qualification class was altered")
        if self.historical_person_claimed is not False:
            raise ValueError("generic technical actor must not claim a historical person")
        if self.identity_semantics != _IDENTITY_SEMANTICS:
            raise ValueError("generic technical actor identity ceiling was altered")
        if {binding.source_id for binding in self.source_bindings} != {
            "day0-realization",
            "v3-legacy-id-map",
        }:
            raise ValueError("actor identity must bind both source state and V3 identity map")

    @classmethod
    def from_mapping(cls, value: object) -> "ActorMetadata":
        item = _exact_fields(
            value,
            {
                "country_id",
                "role",
                "legacy_actor_id",
                "v3_actor_id",
                "v3_entity_id",
                "qualification_class",
                "historical_person_claimed",
                "identity_semantics",
                "source_bindings",
            },
            "actor metadata",
        )
        if not isinstance(item["historical_person_claimed"], bool):
            raise TypeError("historical_person_claimed must be boolean")
        if not isinstance(item["source_bindings"], list):
            raise TypeError("actor metadata source_bindings must be an array")
        return cls(
            country_id=item["country_id"],
            role=item["role"],
            legacy_actor_id=item["legacy_actor_id"],
            v3_actor_id=item["v3_actor_id"],
            v3_entity_id=item["v3_entity_id"],
            qualification_class=item["qualification_class"],
            historical_person_claimed=item["historical_person_claimed"],
            identity_semantics=item["identity_semantics"],
            source_bindings=tuple(
                ProvenanceBinding.from_mapping(binding) for binding in item["source_bindings"]
            ),
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "country_id": self.country_id,
            "role": self.role,
            "legacy_actor_id": self.legacy_actor_id,
            "v3_actor_id": self.v3_actor_id,
            "v3_entity_id": self.v3_entity_id,
            "qualification_class": self.qualification_class,
            "historical_person_claimed": self.historical_person_claimed,
            "identity_semantics": self.identity_semantics,
            "source_bindings": [binding.to_dict() for binding in self.source_bindings],
        }


@dataclass(frozen=True, slots=True)
class DerivedFeature:
    value: str
    classification: str
    projection_classification: str
    transform_id: str
    source_bindings: tuple[ProvenanceBinding, ...]

    def __post_init__(self) -> None:
        _text(self.value, "derived feature value")
        if self.classification != DERIVED_FEATURE_CLASSIFICATION:
            raise ValueError("political tendency must be marked DERIVED_MODEL_FEATURE")
        if self.projection_classification != DERIVED_PROJECTION_CLASSIFICATION:
            raise ValueError("derived feature must remain DERIVED_NONOFFICIAL")
        if self.transform_id != "ARGMAX_GOAL_LEXICAL_TIEBREAK_V1":
            raise ValueError("unsupported political tendency transform")
        if len(self.source_bindings) != len(EXPECTED_GOAL_FIELDS):
            raise ValueError("political tendency must bind every calibrated goal")

    @classmethod
    def from_mapping(cls, value: object) -> "DerivedFeature":
        item = _exact_fields(
            value,
            {
                "value",
                "classification",
                "projection_classification",
                "transform_id",
                "source_bindings",
            },
            "derived feature",
        )
        if not isinstance(item["source_bindings"], list):
            raise TypeError("derived feature source_bindings must be an array")
        return cls(
            value=item["value"],
            classification=item["classification"],
            projection_classification=item["projection_classification"],
            transform_id=item["transform_id"],
            source_bindings=tuple(
                ProvenanceBinding.from_mapping(binding) for binding in item["source_bindings"]
            ),
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "value": self.value,
            "classification": self.classification,
            "projection_classification": self.projection_classification,
            "transform_id": self.transform_id,
            "source_bindings": [binding.to_dict() for binding in self.source_bindings],
        }


@dataclass(frozen=True, slots=True)
class DiplomaticMemory:
    entries: tuple[str, ...]
    value_classification: str
    projection_classification: str
    transform_id: str
    source_bindings: tuple[ProvenanceBinding, ...]

    def __post_init__(self) -> None:
        if self.entries:
            raise ValueError("Day-0 diplomatic memory must remain the exact empty source mapping")
        if self.value_classification != LEGACY_VALUE_CLASSIFICATION:
            raise ValueError("diplomatic memory source classification was altered")
        if self.projection_classification != DERIVED_PROJECTION_CLASSIFICATION:
            raise ValueError("diplomatic memory must remain DERIVED_NONOFFICIAL")
        if self.transform_id != "IDENTITY_EMPTY_MAPPING_V1":
            raise ValueError("unsupported diplomatic memory transform")
        if len(self.source_bindings) != 1:
            raise ValueError("diplomatic memory requires one exact source binding")

    @classmethod
    def from_mapping(cls, value: object) -> "DiplomaticMemory":
        item = _exact_fields(
            value,
            {
                "entries",
                "value_classification",
                "projection_classification",
                "transform_id",
                "source_bindings",
            },
            "diplomatic memory",
        )
        if not isinstance(item["entries"], list) or not isinstance(item["source_bindings"], list):
            raise TypeError("diplomatic memory entries and source_bindings must be arrays")
        return cls(
            entries=tuple(_text(entry, "diplomatic memory entry") for entry in item["entries"]),
            value_classification=item["value_classification"],
            projection_classification=item["projection_classification"],
            transform_id=item["transform_id"],
            source_bindings=tuple(
                ProvenanceBinding.from_mapping(binding) for binding in item["source_bindings"]
            ),
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "entries": list(self.entries),
            "value_classification": self.value_classification,
            "projection_classification": self.projection_classification,
            "transform_id": self.transform_id,
            "source_bindings": [binding.to_dict() for binding in self.source_bindings],
        }


@dataclass(frozen=True, slots=True)
class ActorInitialState:
    metadata: ActorMetadata
    runtime_values: Mapping[str, NumericProjection]
    goals: Mapping[str, NumericProjection]
    constraints: Mapping[str, NumericProjection]
    military_posture: Mapping[str, NumericProjection]
    diplomacy: Mapping[str, NumericProjection]
    political_tendency: DerivedFeature
    diplomatic_memory: DiplomaticMemory

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "runtime_values",
            MappingProxyType(dict(self.runtime_values)),
        )
        object.__setattr__(self, "goals", MappingProxyType(dict(self.goals)))
        object.__setattr__(self, "constraints", MappingProxyType(dict(self.constraints)))
        object.__setattr__(
            self,
            "military_posture",
            MappingProxyType(dict(self.military_posture)),
        )
        object.__setattr__(self, "diplomacy", MappingProxyType(dict(self.diplomacy)))
        if self.runtime_values["readiness"] != self.military_posture["readiness"]:
            raise ValueError("runtime readiness and military posture readiness must be identical")
        ordered_goals = sorted(self.goals)
        winning_goal = max(ordered_goals, key=lambda key: self.goals[key].value)
        expected_tendency = f"{winning_goal.upper()}_ORIENTED"
        if self.political_tendency.value != expected_tendency:
            raise ValueError("political tendency does not match the declared goal transform")
        expected_bindings = tuple(
            ProvenanceBinding(item.inputs[0].source_id, item.inputs[0].selector)
            for _, item in sorted(self.goals.items())
        )
        if self.political_tendency.source_bindings != expected_bindings:
            raise ValueError("political tendency bindings do not exactly cover its goal inputs")

    @classmethod
    def from_mapping(cls, value: object) -> "ActorInitialState":
        item = _exact_fields(
            value,
            {
                "metadata",
                "runtime_values",
                "goals",
                "constraints",
                "military_posture",
                "diplomacy",
                "political_tendency",
                "diplomatic_memory",
            },
            "actor initial state",
        )
        return cls(
            metadata=ActorMetadata.from_mapping(item["metadata"]),
            runtime_values=_projection_map(
                item["runtime_values"], "actor runtime values", EXPECTED_RUNTIME_FIELDS
            ),
            goals=_projection_map(item["goals"], "actor goals", EXPECTED_GOAL_FIELDS),
            constraints=_projection_map(
                item["constraints"], "actor constraints", EXPECTED_CONSTRAINT_FIELDS
            ),
            military_posture=_projection_map(
                item["military_posture"], "actor military posture", EXPECTED_MILITARY_FIELDS
            ),
            diplomacy=_projection_map(
                item["diplomacy"], "actor diplomacy", EXPECTED_DIPLOMACY_FIELDS
            ),
            political_tendency=DerivedFeature.from_mapping(item["political_tendency"]),
            diplomatic_memory=DiplomaticMemory.from_mapping(item["diplomatic_memory"]),
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "metadata": self.metadata.to_dict(),
            "runtime_values": {key: value.to_dict() for key, value in self.runtime_values.items()},
            "goals": {key: value.to_dict() for key, value in self.goals.items()},
            "constraints": {key: value.to_dict() for key, value in self.constraints.items()},
            "military_posture": {
                key: value.to_dict() for key, value in self.military_posture.items()
            },
            "diplomacy": {key: value.to_dict() for key, value in self.diplomacy.items()},
            "political_tendency": self.political_tendency.to_dict(),
            "diplomatic_memory": self.diplomatic_memory.to_dict(),
        }


@dataclass(frozen=True, slots=True)
class CanonBoundary:
    snapshot_id: str
    source_id: str
    selector: str

    def __post_init__(self) -> None:
        if self.snapshot_id != "ELBA_WORLD_DAY0_1890_12_31_V1":
            raise ValueError("unexpected Canon boundary snapshot identity")
        if self.source_id != "canon-boundary" or self.selector != "/snapshot/id":
            raise ValueError("Canon boundary must use the exact archive-member snapshot selector")

    @classmethod
    def from_mapping(cls, value: object) -> "CanonBoundary":
        item = _exact_fields(value, {"snapshot_id", "source_id", "selector"}, "Canon boundary")
        return cls(**item)

    def to_dict(self) -> dict[str, str]:
        return {
            "snapshot_id": self.snapshot_id,
            "source_id": self.source_id,
            "selector": self.selector,
        }


@dataclass(frozen=True, slots=True)
class UnknownEvidenceItem:
    item_id: str
    status: str
    note: str
    source_binding: ProvenanceBinding

    def __post_init__(self) -> None:
        _text(self.item_id, "unknown evidence item_id")
        if self.status not in {
            "OPEN_EVIDENCE",
            "NOT_QUALIFIED",
            "REALITY_INHERITANCE_PENDING_VALIDATION",
        }:
            raise ValueError("unknown-evidence status must retain its source ceiling")
        _text(self.note, "unknown evidence note")
        if self.source_binding.source_id != "canon-boundary":
            raise ValueError("unknown-evidence items must bind the frozen boundary member")

    @classmethod
    def from_mapping(cls, value: object) -> "UnknownEvidenceItem":
        item = _exact_fields(
            value,
            {"item_id", "status", "note", "source_binding"},
            "unknown evidence item",
        )
        return cls(
            item_id=item["item_id"],
            status=item["status"],
            note=item["note"],
            source_binding=ProvenanceBinding.from_mapping(item["source_binding"]),
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "item_id": self.item_id,
            "status": self.status,
            "note": self.note,
            "source_binding": self.source_binding.to_dict(),
        }


@dataclass(frozen=True, slots=True)
class TemporalGuard:
    source_cutoff: str
    post_cutoff_sources_allowed: bool
    post_day0_outcomes_consulted: bool
    later_canon_used_as_initial_state: bool

    def __post_init__(self) -> None:
        if self.source_cutoff != INITIAL_STATE_TIME:
            raise ValueError("InitialState source cutoff must remain the Day-0 boundary")
        for name in (
            "post_cutoff_sources_allowed",
            "post_day0_outcomes_consulted",
            "later_canon_used_as_initial_state",
        ):
            value = getattr(self, name)
            if not isinstance(value, bool) or value:
                raise ValueError(f"{name} must be explicitly false")

    @classmethod
    def from_mapping(cls, value: object) -> "TemporalGuard":
        item = _exact_fields(
            value,
            {
                "source_cutoff",
                "post_cutoff_sources_allowed",
                "post_day0_outcomes_consulted",
                "later_canon_used_as_initial_state",
            },
            "temporal guard",
        )
        return cls(**item)

    def to_dict(self) -> dict[str, object]:
        return {
            "source_cutoff": self.source_cutoff,
            "post_cutoff_sources_allowed": self.post_cutoff_sources_allowed,
            "post_day0_outcomes_consulted": self.post_day0_outcomes_consulted,
            "later_canon_used_as_initial_state": self.later_canon_used_as_initial_state,
        }


@dataclass(frozen=True, slots=True)
class InitialState:
    schema: str
    schema_version: str
    initial_state_id: str
    title: str
    valid_date: date
    source_time: str
    next_runtime_date: date
    official: bool
    lane: str
    classification: str
    authority_grants: tuple[str, ...]
    actual_authority: bool
    canon_authority: bool
    publication_authority: bool
    source_refs: tuple[SourceReference, ...]
    canon_boundary: CanonBoundary
    world_projections: Mapping[str, NumericProjection]
    actors: Mapping[str, ActorInitialState]
    unknown_evidence: tuple[UnknownEvidenceItem, ...]
    temporal_guard: TemporalGuard
    warnings: tuple[str, ...]
    content_sha256: str

    def __post_init__(self) -> None:
        if self.schema != INITIAL_STATE_SCHEMA or self.schema_version != INITIAL_STATE_VERSION:
            raise ValueError("unsupported InitialState schema")
        _text(self.initial_state_id, "initial_state_id")
        _text(self.title, "InitialState title")
        if self.valid_date != INITIAL_STATE_DATE or self.source_time != INITIAL_STATE_TIME:
            raise ValueError("InitialState must represent exactly 1890-12-31 Day 0")
        if self.next_runtime_date != NEXT_RUNTIME_DATE:
            raise ValueError("InitialState next_runtime_date must be 1891-01-01")
        if not isinstance(self.official, bool) or self.official:
            raise ValueError("InitialState must explicitly remain nonofficial")
        if self.lane != NONOFFICIAL_LANE or self.classification != NONOFFICIAL_CLASSIFICATION:
            raise ValueError("InitialState must remain in the nonofficial development lane")
        if self.authority_grants:
            raise ValueError("InitialState cannot contain authority grants")
        for name in ("actual_authority", "canon_authority", "publication_authority"):
            value = getattr(self, name)
            if not isinstance(value, bool) or value:
                raise ValueError(f"InitialState cannot grant {name}")

        source_ids = tuple(reference.source_id for reference in self.source_refs)
        if source_ids != tuple(sorted(_HASHES)) or len(set(source_ids)) != len(source_ids):
            raise ValueError("InitialState must bind the exact, uniquely ordered SR-1 sources")
        source_map = {reference.source_id: reference for reference in self.source_refs}
        self._validate_exact_source_identities(source_map)

        object.__setattr__(
            self,
            "world_projections",
            MappingProxyType(dict(self.world_projections)),
        )
        object.__setattr__(self, "actors", MappingProxyType(dict(self.actors)))
        if set(self.world_projections) != EXPECTED_WORLD_FIELDS:
            raise ValueError("InitialState runtime world field set is incomplete")
        if set(self.actors) != EXPECTED_ACTORS:
            raise ValueError("InitialState must contain exactly the five SR-1 calibrated actors")
        for actor_id, actor in self.actors.items():
            if actor.metadata.legacy_actor_id != actor_id:
                raise ValueError("actor mapping key does not match actor metadata")
        if not self.unknown_evidence:
            raise ValueError("InitialState must preserve an unknown/open-evidence ledger")
        unknown_ids = [item.item_id for item in self.unknown_evidence]
        if unknown_ids != sorted(unknown_ids) or len(set(unknown_ids)) != len(unknown_ids):
            raise ValueError("unknown-evidence items must be unique and deterministically ordered")
        if not self.warnings:
            raise ValueError("nonofficial InitialState requires explicit warnings")
        for warning in self.warnings:
            _text(warning, "InitialState warning")

        self._validate_provenance_closure(source_map)
        _hash(self.content_sha256, "InitialState digest")
        computed = canonical_sha256(self.to_dict(include_digest=False))
        if computed != self.content_sha256:
            raise ValueError("InitialState digest does not match its canonical content")

    @staticmethod
    def _validate_exact_source_identities(source_map: Mapping[str, SourceReference]) -> None:
        for source_id, expected in _HASHES.items():
            source = source_map[source_id]
            if source.artifact_sha256 != expected["artifact_sha256"]:
                raise ValueError(f"exact source artifact hash mismatch: {source_id}")
            if source.member_sha256 != expected["member_sha256"]:
                raise ValueError(f"exact source member hash mismatch: {source_id}")
        canon = source_map["canon-boundary"]
        if (
            canon.source_kind != "ARCHIVE_MEMBER"
            or canon.member_path != _CANON_MEMBER
            or canon.classification != "FIXED_FOUNDATIONAL_CANON"
            or canon.valid_time != INITIAL_STATE_TIME
        ):
            raise ValueError("Canon boundary source binding is not exact")
        day0 = source_map["day0-realization"]
        if (
            day0.source_kind != "JSON_ARTIFACT"
            or day0.classification != "LEGACY_ACTUAL_MODEL_STATE_NOT_CANON"
            or day0.valid_time != INITIAL_STATE_TIME
        ):
            raise ValueError("Day-0 model-state source binding is not exact")
        identity_map = source_map["v3-legacy-id-map"]
        if (
            identity_map.source_kind != "JSON_ARTIFACT"
            or identity_map.revision_id != _BASELINE_REVISION
            or identity_map.classification != "MECHANICAL_IMPORT_BINDING_NOT_HISTORICAL_ASSERTION"
        ):
            raise ValueError("V3 identity-map source binding is not exact")

    def _validate_provenance_closure(
        self,
        source_map: Mapping[str, SourceReference],
    ) -> None:
        if self.canon_boundary.source_id not in source_map:
            raise ValueError("Canon boundary source is unresolved")

        def check_binding(binding: ProvenanceBinding) -> None:
            if binding.source_id not in source_map:
                raise ValueError(f"unresolved provenance source: {binding.source_id}")

        def check_projection(projection: NumericProjection) -> None:
            for item in projection.inputs:
                if item.source_id != "day0-realization" or item.source_id not in source_map:
                    raise ValueError("runtime numeric inputs may only use the bound Day-0 model state")

        for projection in self.world_projections.values():
            check_projection(projection)
        for actor_id, actor in self.actors.items():
            country_id = actor.metadata.country_id
            allowed_prefixes = (
                f"/actors/{actor_id}/",
                f"/structural/countries/{country_id}/",
            )
            for binding in actor.metadata.source_bindings:
                check_binding(binding)
            for group in (
                actor.runtime_values,
                actor.goals,
                actor.constraints,
                actor.military_posture,
                actor.diplomacy,
            ):
                for projection in group.values():
                    check_projection(projection)
                    for source_input in projection.inputs:
                        if not source_input.selector.startswith(allowed_prefixes):
                            raise ValueError("actor numeric selector escaped its source actor/country")
            for binding in actor.political_tendency.source_bindings:
                check_binding(binding)
            for binding in actor.diplomatic_memory.source_bindings:
                check_binding(binding)
                if binding.selector != f"/actors/{actor_id}/memory":
                    raise ValueError("diplomatic memory must bind the actor's exact Day-0 memory")
        for item in self.unknown_evidence:
            check_binding(item.source_binding)

    @classmethod
    def from_mapping(cls, value: Mapping[str, Any]) -> "InitialState":
        item = _exact_fields(
            value,
            {
                "schema",
                "schema_version",
                "initial_state_id",
                "title",
                "valid_date",
                "source_time",
                "next_runtime_date",
                "official",
                "lane",
                "classification",
                "authority_grants",
                "actual_authority",
                "canon_authority",
                "publication_authority",
                "source_refs",
                "canon_boundary",
                "world_projections",
                "actors",
                "unknown_evidence",
                "temporal_guard",
                "warnings",
                "digest",
            },
            "InitialState",
        )
        for array_name in ("authority_grants", "source_refs", "unknown_evidence", "warnings"):
            if not isinstance(item[array_name], list):
                raise TypeError(f"InitialState {array_name} must be an array")
        if not isinstance(item["actors"], Mapping):
            raise TypeError("InitialState actors must be an object")
        if not all(isinstance(item[name], bool) for name in (
            "official",
            "actual_authority",
            "canon_authority",
            "publication_authority",
        )):
            raise TypeError("InitialState authority flags must be boolean")
        return cls(
            schema=item["schema"],
            schema_version=item["schema_version"],
            initial_state_id=item["initial_state_id"],
            title=item["title"],
            valid_date=_iso_date(item["valid_date"], "InitialState valid_date"),
            source_time=item["source_time"],
            next_runtime_date=_iso_date(
                item["next_runtime_date"], "InitialState next_runtime_date"
            ),
            official=item["official"],
            lane=item["lane"],
            classification=item["classification"],
            authority_grants=tuple(
                _text(grant, "authority grant") for grant in item["authority_grants"]
            ),
            actual_authority=item["actual_authority"],
            canon_authority=item["canon_authority"],
            publication_authority=item["publication_authority"],
            source_refs=tuple(SourceReference.from_mapping(ref) for ref in item["source_refs"]),
            canon_boundary=CanonBoundary.from_mapping(item["canon_boundary"]),
            world_projections=_projection_map(
                item["world_projections"], "world projections", EXPECTED_WORLD_FIELDS
            ),
            actors=MappingProxyType(
                {
                    _text(actor_id, "actor id"): ActorInitialState.from_mapping(actor)
                    for actor_id, actor in item["actors"].items()
                }
            ),
            unknown_evidence=tuple(
                UnknownEvidenceItem.from_mapping(entry) for entry in item["unknown_evidence"]
            ),
            temporal_guard=TemporalGuard.from_mapping(item["temporal_guard"]),
            warnings=tuple(_text(warning, "warning") for warning in item["warnings"]),
            content_sha256=item["digest"],
        )

    @property
    def digest(self) -> str:
        return self.content_sha256

    @property
    def source_references(self) -> Mapping[str, SourceReference]:
        return MappingProxyType({reference.source_id: reference for reference in self.source_refs})

    @property
    def runtime_world_values(self) -> Mapping[str, Numeric]:
        return MappingProxyType(
            {field: projection.value for field, projection in self.world_projections.items()}
        )

    @property
    def runtime_actor_states(self) -> Mapping[str, Mapping[str, Numeric]]:
        return MappingProxyType(
            {
                actor_id: MappingProxyType(
                    {
                        field: projection.value
                        for field, projection in actor.runtime_values.items()
                    }
                )
                for actor_id, actor in self.actors.items()
            }
        )

    @property
    def static_actor_metadata(self) -> Mapping[str, Mapping[str, object]]:
        return MappingProxyType(
            {
                actor_id: MappingProxyType(
                    {
                        "country_id": actor.metadata.country_id,
                        "role": actor.metadata.role,
                        "legacy_actor_id": actor.metadata.legacy_actor_id,
                        "v3_actor_id": actor.metadata.v3_actor_id,
                        "v3_entity_id": actor.metadata.v3_entity_id,
                        "qualification_class": actor.metadata.qualification_class,
                        "historical_person_claimed": actor.metadata.historical_person_claimed,
                        "identity_semantics": actor.metadata.identity_semantics,
                        "political_tendency": actor.political_tendency.value,
                        "diplomatic_memory": actor.diplomatic_memory.entries,
                    }
                )
                for actor_id, actor in self.actors.items()
            }
        )

    @property
    def provenance_closed(self) -> bool:
        return True

    def to_dict(self, *, include_digest: bool = True) -> dict[str, object]:
        value: dict[str, object] = {
            "schema": self.schema,
            "schema_version": self.schema_version,
            "initial_state_id": self.initial_state_id,
            "title": self.title,
            "valid_date": self.valid_date.isoformat(),
            "source_time": self.source_time,
            "next_runtime_date": self.next_runtime_date.isoformat(),
            "official": self.official,
            "lane": self.lane,
            "classification": self.classification,
            "authority_grants": list(self.authority_grants),
            "actual_authority": self.actual_authority,
            "canon_authority": self.canon_authority,
            "publication_authority": self.publication_authority,
            "source_refs": [reference.to_dict() for reference in self.source_refs],
            "canon_boundary": self.canon_boundary.to_dict(),
            "world_projections": {
                key: projection.to_dict() for key, projection in self.world_projections.items()
            },
            "actors": {actor_id: actor.to_dict() for actor_id, actor in self.actors.items()},
            "unknown_evidence": [item.to_dict() for item in self.unknown_evidence],
            "temporal_guard": self.temporal_guard.to_dict(),
            "warnings": list(self.warnings),
        }
        if include_digest:
            value["digest"] = self.content_sha256
        return value


def load_initial_state(
    source: str | os.PathLike[str] = BUILT_IN_INITIAL_STATE,
) -> InitialState:
    """Load the built-in SR-1 InitialState or an explicit JSON document."""

    if isinstance(source, str) and source == BUILT_IN_INITIAL_STATE:
        resource = files("elba_simulation_runtime").joinpath(
            "resources", "initial_states", f"{BUILT_IN_INITIAL_STATE}.json"
        )
        raw = resource.read_text(encoding="utf-8")
        source_label = f"built-in:{BUILT_IN_INITIAL_STATE}"
    else:
        path = Path(source).expanduser()
        raw = path.read_text(encoding="utf-8")
        source_label = str(path)
    return InitialState.from_mapping(_parse_document(raw, source_label))


__all__ = [
    "ActorInitialState",
    "ActorMetadata",
    "BUILT_IN_INITIAL_STATE",
    "CanonBoundary",
    "DerivedFeature",
    "DiplomaticMemory",
    "InitialState",
    "NumericProjection",
    "NumericSourceInput",
    "ProvenanceBinding",
    "SourceReference",
    "TemporalGuard",
    "UnknownEvidenceItem",
    "canonical_sha256",
    "load_initial_state",
]
