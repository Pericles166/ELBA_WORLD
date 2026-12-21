"""Strict loaders for SR-7 nonofficial full-world initialization artifacts.

SR-7 deliberately separates a provenance-rich historical/model state from the
plain numeric projection accepted by the established tick engine.  None of the
types in this module can grant Actual, Canon, or Publication authority.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
from dataclasses import dataclass
from importlib.resources import files
from pathlib import Path
from types import MappingProxyType
from typing import Any, Final, Mapping

from .actor_model import CalibratedActorModel
from .initial_state import EXPECTED_RUNTIME_FIELDS, EXPECTED_WORLD_FIELDS


WORLD_STATE_SCHEMA: Final = "ELBA-SR7-WORLD-STATE-1"
RECONCILIATION_SCHEMA: Final = "ELBA-SR7-ENTITY-RECONCILIATION-1"
RUNTIME_PROJECTION_SCHEMA: Final = "ELBA-SR7-RUNTIME-PROJECTION/1"
WORLD_STATE_VERSION: Final = "1.0.0"
RECONCILIATION_VERSION: Final = "1.0.0"

BUILT_IN_WORLD_STATE: Final = "europe-1890-12-31-full-candidate"
BUILT_IN_RECONCILIATION: Final = "europe-1890-entity-reconciliation-candidate"

WORLD_STATE_CLASSIFICATION: Final = "DERIVED_NONOFFICIAL_HWS35_MODEL_CANDIDATE"
RECONCILIATION_CLASSIFICATION: Final = "NONOFFICIAL_CONVERSION_ARTIFACT"

EXPECTED_COUNTRY_DOMAINS: Final = frozenset(
    {
        "agriculture",
        "culture",
        "demography",
        "diplomacy",
        "economy",
        "education",
        "finance",
        "fiscal",
        "health",
        "industry",
        "infrastructure",
        "labor",
        "military",
        "peace",
        "politics",
        "social",
        "technology",
        "trade",
    }
)

UNKNOWN_STATUSES: Final = frozenset(
    {
        "KNOWN_MODEL_VALUE",
        "DERIVED_MODEL_VALUE",
        "EXPLICIT_ZERO_MODEL_VALUE",
        "EXPLICIT_FALSE_MODEL_VALUE",
        "EXPLICIT_EMPTY",
        "EXPLICIT_NULL",
        "DECLARED_UNKNOWN",
        "OPEN_EVIDENCE",
        "PENDING_VALIDATION",
        "NOT_APPLICABLE_BY_POLICY",
        "RETAINED_BY_HASH_NOT_EXECUTED",
        "INITIALIZATION_SENTINEL_NOT_OBSERVATION",
    }
)

EXPECTED_NODE_COUNTS: Final = {
    "CANON_ACTOR": 22,
    "ONTOLOGY_ACTOR": 68,
    "RUNTIME_COUNTRY": 64,
    "RUNTIME_ACTOR": 233,
    "IDENTITY": 248,
    "ONTOLOGY_INSTITUTION": 45,
    "RUNTIME_INSTITUTION": 193,
}

EXPECTED_NODE_LAYERS: Final = {
    "CANON_ACTOR": ("BOUNDARY", "canon-boundary"),
    "ONTOLOGY_ACTOR": ("ONTOLOGY_REGISTRY", "ontology-actors"),
    "RUNTIME_COUNTRY": ("DAY0_STATE", "day0-realization"),
    "RUNTIME_ACTOR": ("DAY0_STATE", "day0-realization"),
    "IDENTITY": ("IDENTITY_REGISTRY", "identity-registry"),
    "ONTOLOGY_INSTITUTION": (
        "ONTOLOGY_REGISTRY",
        "ontology-institutions",
    ),
    "RUNTIME_INSTITUTION": ("DAY0_AGENCY", "day0-realization"),
}

EXPECTED_DISPOSITION_COUNTS: Final = {
    "EXCLUDED_BY_EXPLICIT_POLICY": 2,
    "MATERIALIZED": 64,
    "MATERIALIZED_RUNTIME_EXECUTABLE": 64,
    "PRESERVED_EVIDENCE_ONLY": 336,
    "PRESERVED_NONEXECUTABLE": 407,
}

EXPECTED_SOURCE_IDS: Final = frozenset(
    {
        "actor-identity-mapping",
        "baseline-acceptance",
        "baseline-corrective-addendum",
        "canon-boundary",
        "capability-acceptance",
        "capability-archive",
        "capability-inventory",
        "composite-country-policy",
        "composite-runtime-binding",
        "day0-realization",
        "hws35-release",
        "identity-registry",
        "initialization-requirements",
        "launch-authority",
        "launch-config",
        "launch-governance-review",
        "launch-package",
        "launch-package-inventory",
        "ontology-actors",
        "ontology-appointments",
        "ontology-authority-edges",
        "ontology-factions",
        "ontology-institutions",
        "ontology-membership-edges",
        "ontology-offices",
        "ontology-organizations",
        "ontology-persons",
        "ontology-procedures",
        "ontology-succession-rules",
        "ontology-vote-weight-schedules",
        "realization-classification",
        "realization-policy",
        "technical-actors-runtime",
        "v3-legacy-id-map",
    }
)

EXPECTED_TRANSFORM_IDS: Final = frozenset(
    {
        "ARITHMETIC_MEAN_SORTED_COUNTRY_UNIVERSE_V1",
        "ELBA_SR2_SCHEMA_VERSION_1_0",
        "EMPTY_MEMORY_SENTINEL_ZERO_V1",
        "EXPLICIT_V3_LEGACY_ID_MAP_V1",
        "FISCAL_STABILITY_COMPATIBILITY_ALIAS_V1",
        "IDENTITY_ALIAS_V1",
        "IDENTITY_COPY_V1",
        "ONE_MINUS_FINANCE_STRESS_PROXY_V1",
        "ONE_MINUS_RISK_TOLERANCE_PROXY_V1",
        "ONE_MINUS_V1",
        "OPAQUE_SUBTREE_CONTENT_BINDING_V1",
        "SECURITY_MINUS_PEACE_ORIENTATION_PROXY_V1",
        "STATE_CAPACITY_PROXY_V1",
    }
)

EXPECTED_RUNTIME_TRANSFORM_IDS: Final = EXPECTED_TRANSFORM_IDS - {
    "EXPLICIT_V3_LEGACY_ID_MAP_V1",
    "IDENTITY_COPY_V1",
    "OPAQUE_SUBTREE_CONTENT_BINDING_V1",
}

EXPECTED_LINK_COUNTS: Final = {
    "ADMINISTRATIVE_HOST_ONLY": 2,
    "BYTE_EXACT_INSTITUTION_ID_CORRESPONDENCE": 22,
    "BYTE_EXACT_RUNTIME_ONTOLOGY_INSTITUTION_CORRESPONDENCE": 9,
    "COMPOSITE_PROCEDURE_AGENT_FOR": 38,
    "EXPLICIT_BOUNDARY_TO_ONTOLOGY_ID_CORRESPONDENCE": 22,
    "EXPLICIT_IDENTITY_MAPPING": 68,
    "MATERIALIZES_AS_STRUCTURAL_COUNTRY": 64,
    "NOT_SAME_AS": 128,
    "PROHIBITED_TEMPLATE_FOR": 34,
    "RUNTIME_ACTOR_USES_INSTITUTION": 233,
    "RUNTIME_AGENT_OF_COUNTRY": 233,
    "SUPERSEDES_REFERENCE": 1,
}

EXPECTED_LINK_TRANSFORMS: Final = {
    "ADMINISTRATIVE_HOST_ONLY": "SR7_COMPOSITE_ADMINISTRATIVE_HOST_LINK_V1",
    "BYTE_EXACT_INSTITUTION_ID_CORRESPONDENCE": (
        "SR7_INSTITUTION_EXACT_ID_REFERENCE_V1"
    ),
    "BYTE_EXACT_RUNTIME_ONTOLOGY_INSTITUTION_CORRESPONDENCE": (
        "SR7_RUNTIME_ONTOLOGY_INSTITUTION_REFERENCE_V1"
    ),
    "COMPOSITE_PROCEDURE_AGENT_FOR": "SR7_COMPOSITE_PROCEDURE_AGENT_LINK_V1",
    "EXPLICIT_BOUNDARY_TO_ONTOLOGY_ID_CORRESPONDENCE": (
        "SR7_CANON_ONTOLOGY_EXACT_ID_LINK_V1"
    ),
    "EXPLICIT_IDENTITY_MAPPING": "SR7_EXPLICIT_ACTOR_IDENTITY_LINK_V1",
    "MATERIALIZES_AS_STRUCTURAL_COUNTRY": (
        "SR7_STRUCTURAL_COUNTRY_ADMISSION_V1"
    ),
    "NOT_SAME_AS": "SR7_NEGATIVE_IDENTITY_CONSTRAINT_V1",
    "PROHIBITED_TEMPLATE_FOR": "SR7_PROHIBITED_TEMPLATE_CONSTRAINT_V1",
    "RUNTIME_ACTOR_USES_INSTITUTION": (
        "SR7_RUNTIME_ACTOR_INSTITUTION_REFERENCE_V1"
    ),
    "RUNTIME_AGENT_OF_COUNTRY": "SR7_RUNTIME_ACTOR_COUNTRY_REFERENCE_V1",
    "SUPERSEDES_REFERENCE": "SR7_IDENTITY_SUPERSESSION_REFERENCE_V1",
}

MANY_TO_ONE_LINK_RELATIONS: Final = frozenset(
    {
        "COMPOSITE_PROCEDURE_AGENT_FOR",
        "PROHIBITED_TEMPLATE_FOR",
        "RUNTIME_ACTOR_USES_INSTITUTION",
    }
)

EXPECTED_LINK_NAMESPACE_PAIRS: Final = {
    "ADMINISTRATIVE_HOST_ONLY": ("ONTOLOGY_ACTOR", "RUNTIME_COUNTRY"),
    "BYTE_EXACT_INSTITUTION_ID_CORRESPONDENCE": (
        "ONTOLOGY_INSTITUTION",
        "IDENTITY",
    ),
    "BYTE_EXACT_RUNTIME_ONTOLOGY_INSTITUTION_CORRESPONDENCE": (
        "RUNTIME_INSTITUTION",
        "ONTOLOGY_INSTITUTION",
    ),
    "COMPOSITE_PROCEDURE_AGENT_FOR": ("RUNTIME_ACTOR", "ONTOLOGY_ACTOR"),
    "EXPLICIT_BOUNDARY_TO_ONTOLOGY_ID_CORRESPONDENCE": (
        "CANON_ACTOR",
        "ONTOLOGY_ACTOR",
    ),
    "EXPLICIT_IDENTITY_MAPPING": ("ONTOLOGY_ACTOR", "IDENTITY"),
    "MATERIALIZES_AS_STRUCTURAL_COUNTRY": (
        "ONTOLOGY_ACTOR",
        "RUNTIME_COUNTRY",
    ),
    "NOT_SAME_AS": ("IDENTITY", "IDENTITY"),
    "PROHIBITED_TEMPLATE_FOR": ("ONTOLOGY_ACTOR", "IDENTITY"),
    "RUNTIME_ACTOR_USES_INSTITUTION": (
        "RUNTIME_ACTOR",
        "RUNTIME_INSTITUTION",
    ),
    "RUNTIME_AGENT_OF_COUNTRY": ("RUNTIME_ACTOR", "RUNTIME_COUNTRY"),
    "SUPERSEDES_REFERENCE": ("IDENTITY", "IDENTITY"),
}

EXPECTED_FIELD_DISPOSITIONS: Final = {
    "/actors/*/(except perceptions and day0_epistemic_binding)": "MAPPED",
    "/actors/*/day0_epistemic_binding": "EXPLICITLY_DEFERRED_BY_HASH",
    "/actors/*/perceptions": "EXPLICITLY_DEFERRED_BY_HASH",
    "/agency/*": "MAPPED",
    "/structural/countries/*": "MAPPED",
    "/structural/world": "MAPPED",
    "capability!/registries/entities/entity_identity_registry.json": (
        "PRESERVED_EXTENSION"
    ),
    "capability!/registries/ontology/*": "PRESERVED_EXTENSION",
    "realization-classification!/records": "EXPLICITLY_DEFERRED_BY_HASH",
}

# ELBA-SR7-WORLD-STATE-1 is deliberately a source-locked conversion profile,
# not a generic historical-data interchange format.  These commitments bind
# the validator to the one audited Day-0 input set and to the deterministic
# converter output.  Any future source revision must use a new schema/profile
# version instead of silently drifting this candidate.
EXPECTED_SOURCE_MANIFEST_SHA256: Final = (
    "7fc7c93340ac3bfaf1d497ffa9d51998056672191a9dab507718d12abdeed919"
)
EXPECTED_RUNTIME_PROJECTION_SHA256: Final = (
    "9994dc7752ccd5260014701df96e72c24f09dcad44bc3ad22665d7396bdf472c"
)
EXPECTED_RECONCILIATION_SHA256: Final = (
    "20bc50afb679a140373170c7ce51e8d8b44feafeaaf1f7d688a78b8bce607380"
)
EXPECTED_WORLD_STATE_SHA256: Final = (
    "63cb5488d99c5a1704d88a8692dcb96ef5e274b137a834eeadfa0cca87baabd2"
)
EXPECTED_NODE_UNIVERSE_SHA256: Final = (
    "b894680425af339678fe74959b672e41892a83f5f829ba3d6e9fc8d514b38cf7"
)
EXPECTED_LINK_ENDPOINTS_SHA256: Final = (
    "20f6b768606fd1fc76f5bf6f2400f6b9f04d4a4aa99bc657b5c74ec21be65e72"
)
EXPECTED_WORLD_COLLECTION_ID_SHA256: Final = {
    "countries": "cb9a7251d10b811f5527078dd6033044644b4c0405f19346556ac64a25df6e33",
    "actors": "c9b616166ca7470492dd6608520c1367e33e4a0abbf68ca548082286867be06e",
    "institutions": "36b400002641b18e00dea649502dd693824f9f6948eff89c61f197b1aad9a1b3",
    "ontology_actors": "fec011f40095735b61157b5c80782ccd05c8c6699dca0fa46af882c15e1d11f9",
    "identities": "3caa8e90aead9d03aab79993bea55f9087da4b85d0ac36ebc43f5dbf94690520",
}
EXPECTED_ACTOR_OPAQUE_BINDINGS_SHA256: Final = (
    "99518a8c5b0f16e23a2dc4e4f9ff10f2ecc8e1eeb16f340353c538138b86d01f"
)
EXPECTED_RECONCILIATION_INVARIANTS: Final = frozenset(
    {
        "SOURCE_NAMESPACES_REMAIN_DISTINCT",
        "NO_SILENT_ENTITY_MERGE",
        "NO_SILENT_ENTITY_DROP",
        "NO_UNKNOWN_TO_ZERO",
        "GER_CONF_AND_ITA_CONF_HAVE_NO_STRUCTURAL_COUNTRY_STATE",
        "HUN_KINGDOM_REMAINS_A_DISJOINT_OPERATIONAL_PARTITION",
        "DISPLAY_NAMES_NEVER_ESTABLISH_IDENTITY",
    }
)


def canonical_json_bytes(value: object) -> bytes:
    """Encode a JSON-compatible value with the SR-7 identity profile."""

    return json.dumps(
        thaw_json(value),
        allow_nan=False,
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")


def freeze_json(value: Any) -> Any:
    """Recursively freeze a JSON value without changing its logical content."""

    if isinstance(value, Mapping):
        return MappingProxyType({key: freeze_json(item) for key, item in value.items()})
    if isinstance(value, list):
        return tuple(freeze_json(item) for item in value)
    if isinstance(value, tuple):
        return tuple(freeze_json(item) for item in value)
    return value


def thaw_json(value: Any) -> Any:
    """Return mutable plain JSON containers from a recursively frozen value."""

    if isinstance(value, Mapping):
        return {key: thaw_json(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [thaw_json(item) for item in value]
    return value


def canonical_sha256(value: object) -> str:
    return hashlib.sha256(canonical_json_bytes(value)).hexdigest()


def _object_without_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key!r}")
        result[key] = value
    return result


def _reject_nonfinite_json(value: str) -> None:
    raise ValueError(f"non-finite JSON number is not permitted: {value}")


def parse_json_bytes(raw: bytes, source_label: str) -> Mapping[str, Any]:
    """Parse strict UTF-8 JSON without duplicate keys or non-finite numbers."""

    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(f"SR-7 JSON is not UTF-8: {source_label}") from exc
    try:
        value = json.loads(
            text,
            object_pairs_hook=_object_without_duplicates,
            parse_constant=_reject_nonfinite_json,
        )
    except json.JSONDecodeError as exc:
        raise ValueError(f"SR-7 JSON is invalid: {source_label}") from exc
    if not isinstance(value, dict):
        raise TypeError(f"SR-7 document must be an object: {source_label}")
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


def _sha256(value: object, label: str) -> str:
    digest = _text(value, label)
    if len(digest) != 64 or any(character not in "0123456789abcdef" for character in digest):
        raise ValueError(f"{label} must be a lowercase SHA-256 digest")
    return digest


def _array(value: object, label: str) -> list[Any]:
    if not isinstance(value, list):
        raise TypeError(f"{label} must be an array")
    return value


def _validate_authority(value: object, label: str) -> None:
    item = _exact_fields(
        value,
        {"actual", "canon", "publication", "grants"},
        label,
    )
    for field in ("actual", "canon", "publication"):
        if not isinstance(item[field], bool) or item[field]:
            raise ValueError(f"{label} cannot grant {field} authority")
    if _array(item["grants"], f"{label}.grants"):
        raise ValueError(f"{label} authority grants must be empty")


def _validate_sources(value: object) -> set[str]:
    sources = _array(value, "source_assets")
    ids: list[str] = []
    for index, source in enumerate(sources):
        item = _exact_fields(
            source,
            {
                "source_id",
                "source_kind",
                "logical_path",
                "artifact_sha256",
                "member_path",
                "member_sha256",
                "schema_id",
                "authority_classification",
            },
            f"source_assets[{index}]",
        )
        source_id = _text(item["source_id"], "source_id")
        ids.append(source_id)
        _text(item["source_kind"], "source_kind")
        logical_path = _text(item["logical_path"], "logical_path")
        if "\\" in logical_path or logical_path.startswith("/") or ":" in logical_path:
            raise ValueError("source logical_path must be host-independent and relative")
        if any(part in {"", ".", ".."} for part in logical_path.split("/")):
            raise ValueError("source logical_path contains an unsafe component")
        _sha256(item["artifact_sha256"], "source artifact_sha256")
        if item["member_path"] is None:
            if item["member_sha256"] is not None:
                raise ValueError("non-member source cannot declare member_sha256")
        else:
            member = _text(item["member_path"], "source member_path")
            if "\\" in member or member.startswith("/") or ":" in member:
                raise ValueError("source member_path must be canonical and relative")
            if any(part in {"", ".", ".."} for part in member.split("/")):
                raise ValueError("source member_path contains an unsafe component")
            _sha256(item["member_sha256"], "source member_sha256")
        _text(item["schema_id"], "source schema_id")
        _text(item["authority_classification"], "source authority_classification")
    if ids != sorted(ids) or len(ids) != len(set(ids)):
        raise ValueError("source assets must be uniquely sorted by source_id")
    if canonical_sha256(sources) != EXPECTED_SOURCE_MANIFEST_SHA256:
        raise ValueError("source assets differ from the audited SR-7 source manifest")
    return set(ids)


def _validate_pointer(value: object, source_ids: set[str], label: str) -> None:
    item = _exact_fields(value, {"source_id", "json_pointer"}, label)
    if item["source_id"] not in source_ids:
        raise ValueError(f"{label} references an unbound source")
    pointer = item["json_pointer"]
    if not isinstance(pointer, str) or (pointer and not pointer.startswith("/")):
        raise ValueError(f"{label}.json_pointer must be an RFC 6901 pointer")
    if pointer:
        for token in pointer[1:].split("/"):
            index = 0
            while index < len(token):
                if token[index] != "~":
                    index += 1
                    continue
                if index + 1 >= len(token) or token[index + 1] not in {"0", "1"}:
                    raise ValueError(
                        f"{label}.json_pointer contains an invalid RFC 6901 escape"
                    )
                index += 2


def _pointer_escape_token(value: str) -> str:
    return value.replace("~", "~0").replace("/", "~1")


def _validate_cell(value: object, source_ids: set[str], label: str) -> Mapping[str, Any]:
    item = _exact_fields(
        value,
        {
            "path",
            "value",
            "source_pointers",
            "transform_id",
            "classification",
            "unknown_status",
        },
        label,
    )
    path = _text(item["path"], f"{label}.path")
    if not path.startswith("/"):
        raise ValueError(f"{label}.path must begin with /")
    pointers = _array(item["source_pointers"], f"{label}.source_pointers")
    if not pointers:
        raise ValueError(f"{label} must contain at least one source pointer")
    for index, pointer in enumerate(pointers):
        _validate_pointer(pointer, source_ids, f"{label}.source_pointers[{index}]")
    transform_id = _text(item["transform_id"], f"{label}.transform_id")
    if transform_id not in EXPECTED_TRANSFORM_IDS:
        raise ValueError(f"{label} uses an unregistered transform")
    _text(item["classification"], f"{label}.classification")
    if item["unknown_status"] not in UNKNOWN_STATUSES:
        raise ValueError(f"unsupported {label}.unknown_status")
    status = item["unknown_status"]
    raw_value = item["value"]
    if status == "EXPLICIT_NULL" and raw_value is not None:
        raise ValueError(f"{label} explicit-null status requires JSON null")
    if status == "EXPLICIT_ZERO_MODEL_VALUE" and (isinstance(raw_value, bool) or raw_value != 0):
        raise ValueError(f"{label} zero status requires numeric zero")
    if status == "EXPLICIT_FALSE_MODEL_VALUE" and raw_value is not False:
        raise ValueError(f"{label} false status requires boolean false")
    if status == "EXPLICIT_EMPTY" and raw_value not in ({}, []):
        raise ValueError(f"{label} explicit-empty status requires an empty container")
    if status in {"DECLARED_UNKNOWN", "OPEN_EVIDENCE", "PENDING_VALIDATION"} and (
        isinstance(raw_value, (int, float))
        and not isinstance(raw_value, bool)
        and raw_value == 0
    ):
        raise ValueError(f"{label} cannot convert an unresolved value to numeric zero")
    if status == "INITIALIZATION_SENTINEL_NOT_OBSERVATION" and (
        isinstance(raw_value, bool)
        or not isinstance(raw_value, (int, float))
        or raw_value != 0
    ):
        raise ValueError(f"{label} initialization sentinel must be numeric zero")
    if raw_value is None and status != "EXPLICIT_NULL":
        raise ValueError(f"{label} JSON null must retain explicit-null status")
    if raw_value is False and status != "EXPLICIT_FALSE_MODEL_VALUE":
        raise ValueError(f"{label} boolean false must retain explicit-false status")
    if raw_value in ({}, []) and status != "EXPLICIT_EMPTY":
        raise ValueError(f"{label} empty container must retain explicit-empty status")
    if (
        isinstance(raw_value, (int, float))
        and not isinstance(raw_value, bool)
        and raw_value == 0
        and status
        not in {
            "EXPLICIT_ZERO_MODEL_VALUE",
            "INITIALIZATION_SENTINEL_NOT_OBSERVATION",
            "DERIVED_MODEL_VALUE",
        }
    ):
        raise ValueError(f"{label} numeric zero has an incompatible unknown status")
    if isinstance(raw_value, str):
        upper_value = raw_value.upper()
        intrinsic_status = None
        if "OPEN_EVIDENCE" in upper_value:
            intrinsic_status = "OPEN_EVIDENCE"
        elif "UNKNOWN" in upper_value or "INACCESSIBLE" in upper_value:
            intrinsic_status = "DECLARED_UNKNOWN"
        elif "PENDING" in upper_value or "PROVISIONAL" in upper_value:
            intrinsic_status = "PENDING_VALIDATION"
        if intrinsic_status is not None and status != intrinsic_status:
            raise ValueError(
                f"{label} declared evidence token must retain {intrinsic_status} status"
            )
    return item


def _validate_fields(value: object, source_ids: set[str], label: str) -> list[Mapping[str, Any]]:
    fields = _array(value, f"{label}.fields")
    if not fields:
        raise ValueError(f"{label}.fields must not be empty")
    paths: list[str] = []
    result: list[Mapping[str, Any]] = []
    for index, field in enumerate(fields):
        item = _validate_cell(field, source_ids, f"{label}.fields[{index}]")
        paths.append(item["path"])
        result.append(item)
    if paths != sorted(paths) or len(paths) != len(set(paths)):
        raise ValueError(f"{label}.fields must have unique sorted paths")
    return result


def _validate_records(
    value: object,
    source_ids: set[str],
    label: str,
    *,
    extra_fields: set[str] | None = None,
) -> list[Mapping[str, Any]]:
    records = _array(value, label)
    identifiers: list[str] = []
    expected = {"record_id", "layer", "fields"} | (extra_fields or set())
    result: list[Mapping[str, Any]] = []
    for index, record in enumerate(records):
        item = _exact_fields(record, expected, f"{label}[{index}]")
        identifiers.append(_text(item["record_id"], f"{label}.record_id"))
        _text(item["layer"], f"{label}.layer")
        _validate_fields(item["fields"], source_ids, f"{label}[{index}]")
        result.append(item)
    if identifiers != sorted(identifiers) or len(identifiers) != len(set(identifiers)):
        raise ValueError(f"{label} must have unique sorted record_id values")
    return result


def _numeric_cell_map(
    fields_value: object,
    source_ids: set[str],
    label: str,
) -> dict[str, int | float]:
    result: dict[str, int | float] = {}
    for cell in _validate_fields(fields_value, source_ids, label):
        field_name = cell["path"].removeprefix("/")
        if not field_name or "/" in field_name:
            raise ValueError(f"{label} runtime field path must have one segment")
        value = cell["value"]
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise TypeError(f"{label}.{field_name} must be numeric")
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError(f"{label}.{field_name} must be finite")
        result[field_name] = value
    return result


def _validate_runtime_projection(
    value: object,
    source_ids: set[str],
    actor_ids: set[str],
) -> tuple[dict[str, int | float], dict[str, dict[str, int | float]], str]:
    item = _exact_fields(
        value,
        {
            "schema",
            "classification",
            "world",
            "actors",
            "excluded_actors",
            "transform_registry",
            "digest",
        },
        "runtime_projection",
    )
    if item["schema"] != RUNTIME_PROJECTION_SCHEMA:
        raise ValueError("unsupported SR-7 runtime projection schema")
    if item["classification"] != "DERIVED_NONOFFICIAL_MODEL_ENCODING":
        raise ValueError("runtime projection must remain a nonofficial model encoding")
    world = _numeric_cell_map(item["world"], source_ids, "runtime_projection.world")
    if set(world) != EXPECTED_WORLD_FIELDS:
        raise ValueError("SR-7 runtime world projection has an incomplete field set")

    actor_values = _array(item["actors"], "runtime_projection.actors")
    actors: dict[str, dict[str, int | float]] = {}
    actor_order: list[str] = []
    for index, actor in enumerate(actor_values):
        actor_item = _exact_fields(
            actor,
            {"actor_id", "fields"},
            f"runtime_projection.actors[{index}]",
        )
        actor_id = _text(actor_item["actor_id"], "runtime projection actor_id")
        actor_order.append(actor_id)
        values = _numeric_cell_map(
            actor_item["fields"], source_ids, f"runtime_projection.actors[{index}]"
        )
        missing_base = EXPECTED_RUNTIME_FIELDS - set(values)
        if missing_base:
            raise ValueError(f"runtime actor {actor_id} is missing base fields: {sorted(missing_base)}")
        CalibratedActorModel.from_numeric_state(actor_id, values)
        actors[actor_id] = values
    if actor_order != sorted(actor_order) or len(actor_order) != len(set(actor_order)):
        raise ValueError("runtime projection actors must be unique and sorted")
    if len(actors) != 64 or any(not actor_id.endswith("::government") for actor_id in actors):
        raise ValueError("SR-7 admits exactly 64 COUNTRY::government actors")

    excluded_values = _array(item["excluded_actors"], "runtime_projection.excluded_actors")
    excluded: list[str] = []
    for index, entry in enumerate(excluded_values):
        excluded_item = _exact_fields(
            entry,
            {"actor_id", "reason"},
            f"runtime_projection.excluded_actors[{index}]",
        )
        excluded.append(_text(excluded_item["actor_id"], "excluded actor_id"))
        _text(excluded_item["reason"], "excluded actor reason")
    if excluded != sorted(excluded) or len(excluded) != len(set(excluded)):
        raise ValueError("excluded actors must be unique and sorted")
    if len(excluded) != 169 or set(actors) & set(excluded):
        raise ValueError("SR-7 execution admission must partition 64/169 actors")
    if set(actors) | set(excluded) != actor_ids:
        raise ValueError("runtime projection does not account for every Day-0 actor")

    transforms = _array(item["transform_registry"], "runtime_projection.transform_registry")
    transform_ids: list[str] = []
    for index, transform in enumerate(transforms):
        transform_item = _exact_fields(
            transform,
            {"transform_id", "operation", "authority_effect", "unknown_policy"},
            f"runtime_projection.transform_registry[{index}]",
        )
        transform_ids.append(_text(transform_item["transform_id"], "transform_id"))
        _text(transform_item["operation"], "transform operation")
        if transform_item["authority_effect"] != "NONE":
            raise ValueError("SR-7 transforms cannot alter authority")
        if transform_item["unknown_policy"] != "FAIL_CLOSED_NO_UNKNOWN_TO_ZERO":
            raise ValueError("SR-7 transform unknown policy must fail closed")
    if transform_ids != sorted(transform_ids) or len(transform_ids) != len(set(transform_ids)):
        raise ValueError("transform registry must be unique and sorted")
    runtime_transform_ids = {
        cell["transform_id"] for cell in item["world"]
    } | {
        cell["transform_id"]
        for actor in actor_values
        for cell in actor["fields"]
    }
    if (
        set(transform_ids) != EXPECTED_RUNTIME_TRANSFORM_IDS
        or runtime_transform_ids != EXPECTED_RUNTIME_TRANSFORM_IDS
    ):
        raise ValueError("runtime transform registry is incomplete or contains unused entries")

    digest = _sha256(item["digest"], "runtime projection digest")
    if canonical_sha256({key: raw for key, raw in item.items() if key != "digest"}) != digest:
        raise ValueError("runtime projection digest does not match canonical content")
    if digest != EXPECTED_RUNTIME_PROJECTION_SHA256:
        raise ValueError("runtime projection differs from the source-locked SR-7 conversion")
    return world, actors, digest


@dataclass(frozen=True, slots=True)
class SR7WorldState:
    """Validated immutable view of the full SR-7 candidate world state."""

    document: Mapping[str, Any]
    runtime_world: Mapping[str, int | float]
    runtime_actors: Mapping[str, Mapping[str, int | float]]
    content_sha256: str
    runtime_projection_sha256: str

    @property
    def digest(self) -> str:
        return self.content_sha256

    @property
    def world_state_id(self) -> str:
        return str(self.document["world_state_id"])

    @property
    def provenance_closed(self) -> bool:
        return True

    def to_dict(self) -> dict[str, Any]:
        return thaw_json(self.document)

    @classmethod
    def from_mapping(cls, value: Mapping[str, Any]) -> "SR7WorldState":
        item = _exact_fields(
            value,
            {
                "schema",
                "schema_version",
                "world_state_id",
                "title",
                "valid_time",
                "next_runtime_date",
                "classification",
                "official",
                "authority",
                "source_assets",
                "temporal_guard",
                "country_domains",
                "countries",
                "actors",
                "institutions",
                "ontology_actors",
                "identities",
                "structural_world",
                "agency",
                "source_metadata",
                "runtime_projection",
                "reconciliation_sha256",
                "field_dispositions",
                "coverage",
                "warnings",
                "digest",
            },
            "SR-7 world state",
        )
        if item["schema"] != WORLD_STATE_SCHEMA or item["schema_version"] != WORLD_STATE_VERSION:
            raise ValueError("unsupported SR-7 world-state schema")
        _text(item["world_state_id"], "world_state_id")
        _text(item["title"], "world-state title")
        if item["valid_time"] != "1890-12-31T23:59:59" or item["next_runtime_date"] != "1891-01-01":
            raise ValueError("SR-7 world state must preserve the Day-0/1891 boundary")
        if item["classification"] != WORLD_STATE_CLASSIFICATION:
            raise ValueError("SR-7 world state has an unsafe classification")
        if not isinstance(item["official"], bool) or item["official"]:
            raise ValueError("SR-7 world state must explicitly remain nonofficial")
        _validate_authority(item["authority"], "world-state authority")
        source_ids = _validate_sources(item["source_assets"])
        if source_ids != EXPECTED_SOURCE_IDS:
            raise ValueError("SR-7 world state source manifest is incomplete or substituted")

        guard = _exact_fields(
            item["temporal_guard"],
            {
                "source_cutoff",
                "boundary_lift_only",
                "post_day0_outcomes_consulted",
                "later_canon_used_as_initial_state",
            },
            "temporal_guard",
        )
        if guard != {
            "source_cutoff": "1890-12-31T23:59:59",
            "boundary_lift_only": True,
            "post_day0_outcomes_consulted": False,
            "later_canon_used_as_initial_state": False,
        }:
            raise ValueError("SR-7 temporal guard is not exact")

        domains = _array(item["country_domains"], "country_domains")
        if domains != sorted(domains) or set(domains) != EXPECTED_COUNTRY_DOMAINS:
            raise ValueError("SR-7 country-domain coverage must contain the exact 18-domain set")
        countries = _validate_records(item["countries"], source_ids, "countries")
        if len(countries) != 64:
            raise ValueError("SR-7 world state requires exactly 64 structural countries")
        if canonical_sha256([record["record_id"] for record in countries]) != (
            EXPECTED_WORLD_COLLECTION_ID_SHA256["countries"]
        ):
            raise ValueError("SR-7 structural-country universe was substituted")
        country_ids = {record["record_id"] for record in countries}
        expected_country_roots = EXPECTED_COUNTRY_DOMAINS | {"v3_entity_id"}
        for record in countries:
            if record["layer"] != "DAY0_STRUCTURAL_COUNTRY":
                raise ValueError("SR-7 countries must remain in the Day-0 structural layer")
            roots = {
                str(field["path"]).removeprefix("/").split("/", 1)[0]
                for field in record["fields"]
            }
            if roots != expected_country_roots:
                raise ValueError(
                    "every SR-7 country must retain all 18 domains and its V3 identity binding"
                )
        actors = _validate_records(
            item["actors"],
            source_ids,
            "actors",
            extra_fields={"country_id", "role", "execution_disposition", "opaque_subtrees"},
        )
        if len(actors) != 233:
            raise ValueError("SR-7 world state requires exactly 233 Day-0 runtime actors")
        if canonical_sha256([record["record_id"] for record in actors]) != (
            EXPECTED_WORLD_COLLECTION_ID_SHA256["actors"]
        ):
            raise ValueError("SR-7 runtime-actor universe was substituted")
        actor_ids = {record["record_id"] for record in actors}
        opaque_deferred_leaf_count = 0
        for record in actors:
            if record["layer"] != "DAY0_RUNTIME_ACTOR":
                raise ValueError("SR-7 runtime actors must remain in the Day-0 actor layer")
            actor_id = str(record["record_id"])
            country_id = _text(record["country_id"], "actor country_id")
            if country_id not in country_ids:
                raise ValueError("SR-7 runtime actor references an absent structural country")
            role = _text(record["role"], "actor role")
            execution_disposition = _text(
                record["execution_disposition"], "actor execution_disposition"
            )
            if execution_disposition not in {
                "EXECUTABLE_SR2_CALIBRATED_V1",
                "RETAINED_NON_EXECUTABLE_COMPOSITE_PROCEDURE_AGENT",
                "RETAINED_NON_EXECUTABLE_MISSING_SR2_CALIBRATION",
                "RETAINED_NON_EXECUTABLE_UNSUPPORTED_ROLE",
            }:
                raise ValueError("SR-7 actor execution disposition is unsupported")
            fields_by_path = {str(field["path"]): field for field in record["fields"]}
            if not {
                "/actor_id",
                "/country",
                "/role",
                "/v3_actor_id",
                "/v3_entity_id",
                "/day0_epistemic_binding",
                "/perceptions",
            } <= set(fields_by_path):
                raise ValueError("SR-7 actor lost a required identity or opaque binding")
            if (
                fields_by_path["/actor_id"]["value"] != actor_id
                or fields_by_path["/country"]["value"] != country_id
                or fields_by_path["/role"]["value"] != role
            ):
                raise ValueError("SR-7 actor metadata differs from its source-bound fields")
            opaque_values = _array(record["opaque_subtrees"], "actor opaque_subtrees")
            opaque_by_path: dict[str, Mapping[str, Any]] = {}
            for opaque in opaque_values:
                opaque_item = _exact_fields(
                    opaque,
                    {
                        "path",
                        "source_pointer",
                        "content_sha256",
                        "leaf_count",
                        "classification",
                        "unknown_status",
                    },
                    "actor opaque subtree",
                )
                opaque_path = _text(opaque_item["path"], "opaque subtree path")
                if opaque_path in opaque_by_path:
                    raise ValueError("actor opaque subtree paths must be unique")
                opaque_by_path[opaque_path] = opaque_item
                _validate_pointer(opaque_item["source_pointer"], source_ids, "opaque source_pointer")
                _sha256(opaque_item["content_sha256"], "opaque subtree content_sha256")
                if isinstance(opaque_item["leaf_count"], bool) or not isinstance(opaque_item["leaf_count"], int) or opaque_item["leaf_count"] < 0:
                    raise ValueError("opaque subtree leaf_count must be a non-negative integer")
                opaque_deferred_leaf_count += opaque_item["leaf_count"]
                _text(opaque_item["classification"], "opaque subtree classification")
                if opaque_item["unknown_status"] != "RETAINED_BY_HASH_NOT_EXECUTED":
                    raise ValueError("opaque subtree must remain hash-retained and non-executed")
            if set(opaque_by_path) != {"/day0_epistemic_binding", "/perceptions"}:
                raise ValueError("every SR-7 actor requires both explicit opaque subtrees")
            for opaque_path, opaque_item in opaque_by_path.items():
                binding = fields_by_path[opaque_path]
                expected_pointer = f"/actors/{_pointer_escape_token(actor_id)}{opaque_path}"
                expected_source_pointer = {
                    "source_id": "day0-realization",
                    "json_pointer": expected_pointer,
                }
                if (
                    binding["transform_id"] != "OPAQUE_SUBTREE_CONTENT_BINDING_V1"
                    or binding["unknown_status"] != "RETAINED_BY_HASH_NOT_EXECUTED"
                    or binding["value"]
                    != {
                        "content_sha256": opaque_item["content_sha256"],
                        "leaf_count": opaque_item["leaf_count"],
                    }
                    or opaque_item["source_pointer"] != expected_source_pointer
                    or binding["source_pointers"] != [expected_source_pointer]
                ):
                    raise ValueError("actor opaque subtree and hash-binding cell differ")
        if canonical_sha256(
            [[record["record_id"], record["opaque_subtrees"]] for record in actors]
        ) != EXPECTED_ACTOR_OPAQUE_BINDINGS_SHA256:
            raise ValueError("actor opaque subtree bindings differ from verified Day-0 content")

        institutions = _validate_records(
            item["institutions"], source_ids, "institutions", extra_fields={"institution_kind"}
        )
        if len(institutions) != 262:
            raise ValueError("SR-7 requires 45 ontology, 24 identity, and 193 runtime institutions")
        if canonical_sha256([record["record_id"] for record in institutions]) != (
            EXPECTED_WORLD_COLLECTION_ID_SHA256["institutions"]
        ):
            raise ValueError("SR-7 institution universe was substituted")
        institution_layers: dict[str, int] = {}
        institution_contracts = {
            "ONTOLOGY_INSTITUTION_REGISTRY": (
                "ONTOLOGY_INSTITUTION",
                "ontology::",
            ),
            "IDENTITY_INSTITUTION_REGISTRY": (
                "IDENTITY_INSTITUTION",
                "identity::",
            ),
            "DAY0_AGENCY_INSTITUTION": (
                "RUNTIME_INSTITUTION",
                "runtime::",
            ),
        }
        for record in institutions:
            layer = _text(record["layer"], "institution layer")
            institution_layers[layer] = institution_layers.get(layer, 0) + 1
            contract = institution_contracts.get(layer)
            if contract is None or (
                record["institution_kind"] != contract[0]
                or not str(record["record_id"]).startswith(contract[1])
            ):
                raise ValueError("SR-7 institution layer/kind/identity binding changed")
        if institution_layers != {
            "ONTOLOGY_INSTITUTION_REGISTRY": 45,
            "IDENTITY_INSTITUTION_REGISTRY": 24,
            "DAY0_AGENCY_INSTITUTION": 193,
        }:
            raise ValueError("SR-7 institution layers must remain exactly separated")
        ontology_actors = _validate_records(
            item["ontology_actors"], source_ids, "ontology_actors"
        )
        if len(ontology_actors) != 68:
            raise ValueError("SR-7 must retain all 68 ontology actors")
        if canonical_sha256([record["record_id"] for record in ontology_actors]) != (
            EXPECTED_WORLD_COLLECTION_ID_SHA256["ontology_actors"]
        ):
            raise ValueError("SR-7 ontology-actor universe was substituted")
        if any(record["layer"] != "ONTOLOGY_ACTOR_REGISTRY" for record in ontology_actors):
            raise ValueError("SR-7 ontology actors must remain in their registry layer")
        identities = _validate_records(item["identities"], source_ids, "identities")
        if len(identities) != 248:
            raise ValueError("SR-7 must retain all 248 identity records")
        if canonical_sha256([record["record_id"] for record in identities]) != (
            EXPECTED_WORLD_COLLECTION_ID_SHA256["identities"]
        ):
            raise ValueError("SR-7 identity universe was substituted")
        if any(record["layer"] != "IDENTITY_REGISTRY" for record in identities):
            raise ValueError("SR-7 identities must remain in their registry layer")
        singleton_layers = {
            "structural_world": "DAY0_STRUCTURAL_WORLD",
            "agency": "DAY0_AGENCY_PLUS_QUALIFIED_ONTOLOGY",
            "source_metadata": "VERIFIED_SOURCE_CONTROL",
        }
        singleton_records: dict[str, Mapping[str, Any]] = {}
        for singleton, expected_layer in singleton_layers.items():
            record = _exact_fields(item[singleton], {"record_id", "layer", "fields"}, singleton)
            _text(record["record_id"], f"{singleton}.record_id")
            if record["layer"] != expected_layer:
                raise ValueError(f"{singleton}.layer changed")
            _validate_fields(record["fields"], source_ids, singleton)
            singleton_records[singleton] = record

        classification_bindings = [
            field
            for field in singleton_records["source_metadata"]["fields"]
            if field["path"]
            == "/authority_chain/realization-classification/records"
        ]
        if len(classification_bindings) != 1:
            raise ValueError("realization classification ledger binding is missing")
        classification_binding = classification_bindings[0]
        classification_summary = _exact_fields(
            classification_binding["value"],
            {"content_sha256", "leaf_count", "record_count"},
            "realization classification ledger binding",
        )
        _sha256(
            classification_summary["content_sha256"],
            "realization classification content_sha256",
        )
        classification_leaf_count = classification_summary["leaf_count"]
        if (
            classification_binding["transform_id"]
            != "OPAQUE_SUBTREE_CONTENT_BINDING_V1"
            or classification_binding["unknown_status"]
            != "RETAINED_BY_HASH_NOT_EXECUTED"
            or isinstance(classification_leaf_count, bool)
            or not isinstance(classification_leaf_count, int)
            or classification_leaf_count < 0
            or classification_summary["record_count"] != 15_879
        ):
            raise ValueError("realization classification ledger binding changed")

        world, runtime_actors, projection_digest = _validate_runtime_projection(
            item["runtime_projection"], source_ids, actor_ids
        )
        executable_actor_ids = {
            str(record["record_id"])
            for record in actors
            if record["execution_disposition"] == "EXECUTABLE_SR2_CALIBRATED_V1"
        }
        if executable_actor_ids != set(runtime_actors):
            raise ValueError("rich actor dispositions differ from runtime admission")
        _sha256(item["reconciliation_sha256"], "reconciliation_sha256")
        dispositions = _array(item["field_dispositions"], "field_dispositions")
        if not dispositions:
            raise ValueError("SR-7 requires an explicit field-disposition ledger")
        disposition_ids: list[str] = []
        for index, disposition in enumerate(dispositions):
            disposition_item = _exact_fields(
                disposition,
                {"source_path", "disposition", "target", "reason"},
                f"field_dispositions[{index}]",
            )
            disposition_ids.append(_text(disposition_item["source_path"], "source_path"))
            if disposition_item["disposition"] not in {
                "MAPPED",
                "PRESERVED_EXTENSION",
                "EXPLICITLY_DEFERRED_BY_HASH",
            }:
                raise ValueError("silent field drop is prohibited")
            _text(disposition_item["target"], "field disposition target")
            _text(disposition_item["reason"], "field disposition reason")
        if disposition_ids != sorted(disposition_ids) or len(disposition_ids) != len(set(disposition_ids)):
            raise ValueError("field dispositions must be uniquely sorted")
        actual_dispositions = {
            disposition["source_path"]: disposition["disposition"]
            for disposition in dispositions
        }
        if actual_dispositions != EXPECTED_FIELD_DISPOSITIONS:
            raise ValueError("SR-7 field-disposition ledger is incomplete or changed")

        coverage = _exact_fields(
            item["coverage"],
            {
                "structural_countries_represented",
                "runtime_actors_represented",
                "runtime_actors_executable",
                "runtime_actors_non_executable",
                "ontology_actors_represented",
                "identity_records_represented",
                "institutions_represented",
                "country_domains_represented",
                "source_leaf_cells_mapped",
                "source_leaf_cells_deferred_by_hash",
            },
            "coverage",
        )
        expected_counts = {
            "structural_countries_represented": 64,
            "runtime_actors_represented": 233,
            "runtime_actors_executable": 64,
            "runtime_actors_non_executable": 169,
            "ontology_actors_represented": 68,
            "identity_records_represented": 248,
            "institutions_represented": 262,
            "country_domains_represented": 18,
        }
        for name, expected in expected_counts.items():
            if coverage[name] != expected:
                raise ValueError(f"incorrect SR-7 coverage count: {name}")
        mapped_cell_count = sum(
            len(record["fields"])
            for collection in (
                countries,
                actors,
                institutions,
                ontology_actors,
                identities,
            )
            for record in collection
        ) + sum(len(record["fields"]) for record in singleton_records.values())
        deferred_leaf_count = opaque_deferred_leaf_count + classification_leaf_count
        if coverage["source_leaf_cells_mapped"] != mapped_cell_count:
            raise ValueError("SR-7 mapped-cell coverage does not match materialized content")
        if coverage["source_leaf_cells_deferred_by_hash"] != deferred_leaf_count:
            raise ValueError("SR-7 deferred-leaf coverage does not match opaque bindings")
        warnings = _array(item["warnings"], "warnings")
        if not warnings:
            raise ValueError("SR-7 nonofficial state requires warnings")
        for warning in warnings:
            _text(warning, "warning")

        digest = _sha256(item["digest"], "world-state digest")
        if canonical_sha256({key: raw for key, raw in item.items() if key != "digest"}) != digest:
            raise ValueError("world-state digest does not match canonical content")
        if digest != EXPECTED_WORLD_STATE_SHA256:
            raise ValueError("world state differs from the source-locked SR-7 conversion")
        frozen_actors = MappingProxyType(
            {actor_id: MappingProxyType(dict(values)) for actor_id, values in runtime_actors.items()}
        )
        return cls(
            document=freeze_json(value),
            runtime_world=MappingProxyType(world),
            runtime_actors=frozen_actors,
            content_sha256=digest,
            runtime_projection_sha256=projection_digest,
        )


@dataclass(frozen=True, slots=True)
class EntityReconciliation:
    """Validated immutable entity-accountability registry."""

    document: Mapping[str, Any]
    content_sha256: str

    @property
    def digest(self) -> str:
        return self.content_sha256

    @property
    def registry_id(self) -> str:
        return str(self.document["registry_id"])

    def to_dict(self) -> dict[str, Any]:
        return thaw_json(self.document)

    @classmethod
    def from_mapping(cls, value: Mapping[str, Any]) -> "EntityReconciliation":
        item = _exact_fields(
            value,
            {
                "schema",
                "schema_version",
                "registry_id",
                "classification",
                "official",
                "authority",
                "source_assets",
                "namespaces",
                "nodes",
                "links",
                "dispositions",
                "coverage",
                "unresolved",
                "invariants",
                "warnings",
                "digest",
            },
            "entity reconciliation",
        )
        if item["schema"] != RECONCILIATION_SCHEMA or item["schema_version"] != RECONCILIATION_VERSION:
            raise ValueError("unsupported SR-7 reconciliation schema")
        _text(item["registry_id"], "registry_id")
        if item["classification"] != RECONCILIATION_CLASSIFICATION:
            raise ValueError("entity reconciliation must remain nonofficial")
        if not isinstance(item["official"], bool) or item["official"]:
            raise ValueError("entity reconciliation must explicitly remain nonofficial")
        _validate_authority(item["authority"], "reconciliation authority")
        source_ids = _validate_sources(item["source_assets"])
        if source_ids != EXPECTED_SOURCE_IDS:
            raise ValueError("reconciliation source manifest is incomplete or substituted")
        namespaces = _array(item["namespaces"], "namespaces")
        if namespaces != sorted(EXPECTED_NODE_COUNTS):
            raise ValueError("reconciliation namespace set is incomplete")

        nodes = _array(item["nodes"], "nodes")
        node_ids: list[str] = []
        node_counts = {name: 0 for name in EXPECTED_NODE_COUNTS}
        for index, node in enumerate(nodes):
            node_item = _exact_fields(
                node,
                {
                    "node_id",
                    "namespace",
                    "layer",
                    "source_identifier",
                    "source_pointer",
                    "role_classification",
                    "authority_classification",
                    "unknown_status",
                },
                f"nodes[{index}]",
            )
            node_id = _text(node_item["node_id"], "node_id")
            node_ids.append(node_id)
            namespace = node_item["namespace"]
            if namespace not in EXPECTED_NODE_COUNTS:
                raise ValueError("unknown reconciliation namespace")
            node_counts[namespace] += 1
            layer = _text(node_item["layer"], "node layer")
            source_identifier = _text(
                node_item["source_identifier"], "node source_identifier"
            )
            _validate_pointer(node_item["source_pointer"], source_ids, "node source_pointer")
            expected_layer, expected_source = EXPECTED_NODE_LAYERS[namespace]
            if (
                layer != expected_layer
                or node_item["source_pointer"]["source_id"] != expected_source
                or node_id != f"{namespace}/{layer}/{source_identifier}"
            ):
                raise ValueError("reconciliation node namespace/layer/source binding changed")
            _text(node_item["role_classification"], "node role_classification")
            _text(node_item["authority_classification"], "node authority_classification")
            if node_item["unknown_status"] not in UNKNOWN_STATUSES:
                raise ValueError("unsupported node unknown_status")
        if node_ids != sorted(node_ids) or len(node_ids) != len(set(node_ids)):
            raise ValueError("reconciliation nodes must be unique and sorted")
        if node_counts != EXPECTED_NODE_COUNTS or len(nodes) != 873:
            raise ValueError("reconciliation does not account for all 873 source nodes")
        node_universe_signature = [
            [node["namespace"], node["source_identifier"], node["source_pointer"]]
            for node in nodes
        ]
        if canonical_sha256(node_universe_signature) != EXPECTED_NODE_UNIVERSE_SHA256:
            raise ValueError("reconciliation source-node universe was substituted")
        node_set = set(node_ids)
        node_namespaces = {
            node["node_id"]: node["namespace"] for node in nodes
        }
        nodes_by_id = {node["node_id"]: node for node in nodes}

        links = _array(item["links"], "links")
        link_ids: list[str] = []
        link_counts = {relation: 0 for relation in EXPECTED_LINK_COUNTS}
        for index, link in enumerate(links):
            link_item = _exact_fields(
                link,
                {
                    "link_id",
                    "from_node",
                    "to_node",
                    "relation",
                    "mapping_basis",
                    "cardinality",
                    "source_pointers",
                    "transform_id",
                    "classification",
                    "unknown_status",
                },
                f"links[{index}]",
            )
            link_ids.append(_text(link_item["link_id"], "link_id"))
            if link_item["from_node"] not in node_set or link_item["to_node"] not in node_set:
                raise ValueError("reconciliation link is dangling")
            relation = _text(link_item["relation"], "link relation")
            folded_relation = relation.casefold()
            if folded_relation == "merge" or "silent" in folded_relation:
                raise ValueError("silent entity merge is prohibited")
            if relation not in EXPECTED_LINK_COUNTS:
                raise ValueError("unsupported reconciliation relation")
            link_counts[relation] += 1
            expected_pair = EXPECTED_LINK_NAMESPACE_PAIRS[relation]
            if (
                node_namespaces[link_item["from_node"]],
                node_namespaces[link_item["to_node"]],
            ) != expected_pair:
                raise ValueError("reconciliation relation connects wrong namespaces")
            _text(link_item["mapping_basis"], "mapping_basis")
            cardinality = _text(link_item["cardinality"], "cardinality")
            expected_cardinality = (
                "MANY_TO_ONE"
                if relation in MANY_TO_ONE_LINK_RELATIONS
                else "ONE_TO_ONE"
            )
            if cardinality != expected_cardinality:
                raise ValueError("reconciliation link cardinality changed")
            pointers = _array(link_item["source_pointers"], "link source_pointers")
            if not pointers:
                raise ValueError("reconciliation links require source provenance")
            for pointer in pointers:
                _validate_pointer(pointer, source_ids, "link source pointer")
            transform_id = _text(link_item["transform_id"], "link transform_id")
            if transform_id != EXPECTED_LINK_TRANSFORMS[relation]:
                raise ValueError("reconciliation link transform changed")
            _text(link_item["classification"], "link classification")
            if link_item["unknown_status"] not in UNKNOWN_STATUSES:
                raise ValueError("unsupported link unknown_status")
        if link_ids != sorted(link_ids) or len(link_ids) != len(set(link_ids)):
            raise ValueError("reconciliation links must be unique and sorted")
        if link_counts != EXPECTED_LINK_COUNTS or len(links) != sum(
            EXPECTED_LINK_COUNTS.values()
        ):
            raise ValueError("reconciliation link coverage is incomplete")
        link_endpoint_signature = [
            [link["relation"], link["from_node"], link["to_node"]]
            for link in links
        ]
        if canonical_sha256(link_endpoint_signature) != EXPECTED_LINK_ENDPOINTS_SHA256:
            raise ValueError("reconciliation relation endpoints differ from verified sources")

        dispositions = _array(item["dispositions"], "dispositions")
        disposition_ids: list[str] = []
        disposition_counts = {name: 0 for name in EXPECTED_DISPOSITION_COUNTS}
        allowed_dispositions = {
            "MATERIALIZED",
            "MATERIALIZED_RUNTIME_EXECUTABLE",
            "PRESERVED_NONEXECUTABLE",
            "PRESERVED_EVIDENCE_ONLY",
            "EXCLUDED_BY_EXPLICIT_POLICY",
            "SUPERSEDED_REFERENCE_ONLY",
        }
        for index, disposition in enumerate(dispositions):
            disposition_item = _exact_fields(
                disposition,
                {"node_id", "disposition", "reason"},
                f"dispositions[{index}]",
            )
            disposition_ids.append(disposition_item["node_id"])
            if disposition_item["disposition"] not in allowed_dispositions:
                raise ValueError("unknown or blocking entity disposition")
            node = nodes_by_id.get(disposition_item["node_id"])
            if node is None:
                raise ValueError("entity disposition references an absent node")
            disposition = disposition_item["disposition"]
            namespace = node["namespace"]
            identifier = node["source_identifier"]
            if namespace == "RUNTIME_COUNTRY":
                expected_disposition = "MATERIALIZED"
            elif namespace == "RUNTIME_ACTOR":
                expected_disposition = (
                    "MATERIALIZED_RUNTIME_EXECUTABLE"
                    if str(identifier).endswith("::government")
                    else "PRESERVED_NONEXECUTABLE"
                )
            elif namespace in {"RUNTIME_INSTITUTION", "ONTOLOGY_INSTITUTION"}:
                expected_disposition = "PRESERVED_NONEXECUTABLE"
            elif "INVALID_TEMPLATE" in str(node["authority_classification"]):
                expected_disposition = "EXCLUDED_BY_EXPLICIT_POLICY"
            else:
                expected_disposition = "PRESERVED_EVIDENCE_ONLY"
            if disposition != expected_disposition:
                raise ValueError("entity disposition conflicts with its source-layer role")
            disposition_counts[disposition] = disposition_counts.get(disposition, 0) + 1
            _text(disposition_item["reason"], "disposition reason")
        if disposition_ids != sorted(disposition_ids) or disposition_ids != node_ids:
            raise ValueError("each reconciliation node must have exactly one sorted disposition")
        if disposition_counts != EXPECTED_DISPOSITION_COUNTS:
            raise ValueError("entity disposition coverage changed")

        coverage = _exact_fields(
            item["coverage"],
            {
                "node_count",
                "disposition_count",
                "canon_to_ontology",
                "canon_to_structural_country",
                "ontology_to_identity",
                "ontology_to_structural_country",
                "runtime_actor_reference_closure",
                "runtime_actor_to_institution",
                "composite_procedure_actor_to_ontology",
                "composite_administrative_host",
                "ontology_prohibited_template_constraints",
                "ontology_institution_to_identity_exact",
                "runtime_institution_to_ontology_exact",
                "unresolved_blocking_count",
            },
            "reconciliation coverage",
        )
        expected_coverage = {
            "node_count": 873,
            "disposition_count": 873,
            "canon_to_ontology": 22,
            "canon_to_structural_country": 19,
            "ontology_to_identity": 68,
            "ontology_to_structural_country": 64,
            "runtime_actor_reference_closure": 233,
            "runtime_actor_to_institution": 233,
            "composite_procedure_actor_to_ontology": 38,
            "composite_administrative_host": 2,
            "ontology_prohibited_template_constraints": 34,
            "ontology_institution_to_identity_exact": 22,
            "runtime_institution_to_ontology_exact": 9,
            "unresolved_blocking_count": 0,
        }
        if dict(coverage) != expected_coverage:
            raise ValueError("reconciliation coverage metrics do not match the verified universes")
        if _array(item["unresolved"], "unresolved"):
            raise ValueError("blocking reconciliation items remain unresolved")
        invariants = _array(item["invariants"], "invariants")
        if (
            len(invariants) != len(set(invariants))
            or set(invariants) != EXPECTED_RECONCILIATION_INVARIANTS
        ):
            raise ValueError("reconciliation invariant set is incomplete or changed")
        if not _array(item["warnings"], "warnings"):
            raise ValueError("reconciliation warnings are required")

        digest = _sha256(item["digest"], "reconciliation digest")
        if canonical_sha256({key: raw for key, raw in item.items() if key != "digest"}) != digest:
            raise ValueError("reconciliation digest does not match canonical content")
        if digest != EXPECTED_RECONCILIATION_SHA256:
            raise ValueError("reconciliation differs from the source-locked SR-7 conversion")
        return cls(document=freeze_json(value), content_sha256=digest)


def _load_resource_or_path(
    source: str | os.PathLike[str],
    *,
    built_in_id: str,
    resource_directory: str,
) -> Mapping[str, Any]:
    if isinstance(source, str) and source == built_in_id:
        resource = files("elba_simulation_runtime").joinpath(
            "resources", resource_directory, f"{built_in_id}.json"
        )
        raw = resource.read_bytes()
        label = f"built-in:{built_in_id}"
    else:
        path = Path(source).expanduser()
        raw = path.read_bytes()
        label = str(path)
    return parse_json_bytes(raw, label)


def load_sr7_world_state(
    source: str | os.PathLike[str] = BUILT_IN_WORLD_STATE,
) -> SR7WorldState:
    return SR7WorldState.from_mapping(
        _load_resource_or_path(
            source,
            built_in_id=BUILT_IN_WORLD_STATE,
            resource_directory="world_states",
        )
    )


def load_entity_reconciliation(
    source: str | os.PathLike[str] = BUILT_IN_RECONCILIATION,
) -> EntityReconciliation:
    return EntityReconciliation.from_mapping(
        _load_resource_or_path(
            source,
            built_in_id=BUILT_IN_RECONCILIATION,
            resource_directory="reconciliation",
        )
    )


__all__ = [
    "BUILT_IN_RECONCILIATION",
    "BUILT_IN_WORLD_STATE",
    "EntityReconciliation",
    "RECONCILIATION_SCHEMA",
    "RUNTIME_PROJECTION_SCHEMA",
    "SR7WorldState",
    "WORLD_STATE_SCHEMA",
    "canonical_json_bytes",
    "canonical_sha256",
    "freeze_json",
    "load_entity_reconciliation",
    "load_sr7_world_state",
    "parse_json_bytes",
    "thaw_json",
]
