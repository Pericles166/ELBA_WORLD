"""Content-bound SR-7 full historical world package loader."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from importlib.resources import files
from pathlib import Path
from types import MappingProxyType
from typing import Any, Final, Mapping

from .sr7_converter import CONVERTER_ID, CONVERTER_VERSION
from .sr7_world_state import (
    BUILT_IN_RECONCILIATION,
    BUILT_IN_WORLD_STATE,
    RECONCILIATION_SCHEMA,
    RUNTIME_PROJECTION_SCHEMA,
    WORLD_STATE_SCHEMA,
    EntityReconciliation,
    SR7WorldState,
    canonical_json_bytes,
    canonical_sha256,
    freeze_json,
    load_entity_reconciliation,
    load_sr7_world_state,
    parse_json_bytes,
    thaw_json,
)


FULL_WORLD_PACKAGE_SCHEMA: Final = "ELBA-SR7-FULL-WORLD-PACKAGE/1"
FULL_WORLD_PACKAGE_VERSION: Final = "1.0.0"
FULL_WORLD_PACKAGE_CLASSIFICATION: Final = (
    "FULL_HISTORICAL_WORLD_PACKAGE_CANDIDATE_NONOFFICIAL"
)
INITIALIZATION_ROOT_SCHEMA: Final = "ELBA-SR7-INITIALIZATION-ROOT/1"
SR7_ACTOR_ADAPTER_SCHEMA: Final = "ELBA-SR7-ACTOR-ADAPTER-MANIFEST/1"
BUILT_IN_SR7_WORLD_PACKAGE: Final = "europe-1891-01-01-full-candidate"
EXPECTED_INITIALIZATION_ROOT_SHA256: Final = (
    "d4bf8f54621188b9f7b4460a6af39ea1f29470b61ce640b5818442b2994cda70"
)
EXPECTED_FULL_WORLD_PACKAGE_SHA256: Final = (
    "ca7da5a2ec5bb4a2ecd18b9ac35274aacdd4f8cc4ca59a4c7dc06b1223ae2403"
)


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


def _authority(value: object) -> None:
    item = _exact_fields(
        value, {"actual", "canon", "publication", "grants"}, "package authority"
    )
    for field in ("actual", "canon", "publication"):
        if not isinstance(item[field], bool) or item[field]:
            raise ValueError(f"SR-7 package cannot grant {field} authority")
    if not isinstance(item["grants"], list) or item["grants"]:
        raise ValueError("SR-7 package authority grants must be empty")


def initialization_root_document(
    world_state: SR7WorldState,
    reconciliation: EntityReconciliation,
) -> dict[str, str]:
    """Return the non-circular initialization-root preimage."""

    return {
        "schema": INITIALIZATION_ROOT_SCHEMA,
        "world_state_sha256": world_state.digest,
        "reconciliation_sha256": reconciliation.digest,
        "runtime_projection_sha256": world_state.runtime_projection_sha256,
        "transform_registry_sha256": canonical_sha256(
            world_state.document["runtime_projection"]["transform_registry"]
        ),
        "source_manifest_sha256": canonical_sha256(
            world_state.document["source_assets"]
        ),
    }


@dataclass(frozen=True, slots=True)
class SR7HistoricalWorldPackage:
    """Validated package manifest with immutable, separately hashed components."""

    document: Mapping[str, Any]
    world_state: SR7WorldState
    reconciliation: EntityReconciliation
    content_sha256: str
    initialization_root_sha256: str

    @property
    def digest(self) -> str:
        return self.content_sha256

    @property
    def package_id(self) -> str:
        return str(self.document["package_id"])

    @property
    def effective_date(self) -> str:
        return str(self.document["effective_date"])

    @property
    def initialization_id(self) -> str:
        return f"urn:elba:sr7:initialization-root:{self.initialization_root_sha256}"

    @property
    def runtime_world(self) -> Mapping[str, int | float]:
        return self.world_state.runtime_world

    @property
    def runtime_actors(self) -> Mapping[str, Mapping[str, int | float]]:
        return self.world_state.runtime_actors

    @property
    def provenance_closed(self) -> bool:
        return True

    def to_dict(self) -> dict[str, Any]:
        return thaw_json(self.document)

    @classmethod
    def from_mapping(
        cls,
        value: Mapping[str, Any],
        *,
        world_state: SR7WorldState,
        reconciliation: EntityReconciliation,
    ) -> "SR7HistoricalWorldPackage":
        item = _exact_fields(
            value,
            {
                "schema",
                "schema_version",
                "package_id",
                "title",
                "effective_date",
                "source_cutoff",
                "classification",
                "official",
                "authority",
                "deterministic",
                "provenance_closed",
                "components",
                "initialization_root",
                "initialization_root_sha256",
                "conversion",
                "warnings",
                "digest",
            },
            "SR-7 full-world package",
        )
        if (
            item["schema"] != FULL_WORLD_PACKAGE_SCHEMA
            or item["schema_version"] != FULL_WORLD_PACKAGE_VERSION
        ):
            raise ValueError("unsupported SR-7 full-world package schema")
        _text(item["package_id"], "package_id")
        _text(item["title"], "package title")
        if item["effective_date"] != "1891-01-01" or item["source_cutoff"] != "1890-12-31T23:59:59":
            raise ValueError("SR-7 package must preserve the Day-0/1891 boundary")
        if item["classification"] != FULL_WORLD_PACKAGE_CLASSIFICATION:
            raise ValueError("SR-7 package must remain a nonofficial candidate")
        if not isinstance(item["official"], bool) or item["official"]:
            raise ValueError("SR-7 package must explicitly remain nonofficial")
        _authority(item["authority"])
        if item["deterministic"] is not True or item["provenance_closed"] is not True:
            raise ValueError("SR-7 package must be deterministic and provenance closed")

        components = _exact_fields(
            item["components"], {"world_state", "reconciliation"}, "package components"
        )
        state_binding = _exact_fields(
            components["world_state"],
            {"resource_id", "schema", "content_sha256"},
            "world-state component",
        )
        reconciliation_binding = _exact_fields(
            components["reconciliation"],
            {"resource_id", "schema", "content_sha256"},
            "reconciliation component",
        )
        if (
            state_binding["resource_id"] != BUILT_IN_WORLD_STATE
            or state_binding["schema"] != WORLD_STATE_SCHEMA
            or state_binding["content_sha256"] != world_state.digest
        ):
            raise ValueError("SR-7 package world-state component binding mismatch")
        if (
            reconciliation_binding["resource_id"] != BUILT_IN_RECONCILIATION
            or reconciliation_binding["schema"] != RECONCILIATION_SCHEMA
            or reconciliation_binding["content_sha256"] != reconciliation.digest
        ):
            raise ValueError("SR-7 package reconciliation component binding mismatch")
        if world_state.document["reconciliation_sha256"] != reconciliation.digest:
            raise ValueError("world state does not bind the selected reconciliation registry")
        if world_state.document["source_assets"] != reconciliation.document["source_assets"]:
            raise ValueError("SR-7 components do not share the same audited source manifest")

        reconciliation_nodes = reconciliation.document["nodes"]
        identifiers_by_namespace: dict[str, set[str]] = {}
        for node in reconciliation_nodes:
            identifiers_by_namespace.setdefault(str(node["namespace"]), set()).add(
                str(node["source_identifier"])
            )
        world_document = world_state.document
        world_collections = {
            "RUNTIME_COUNTRY": {
                str(record["record_id"]) for record in world_document["countries"]
            },
            "RUNTIME_ACTOR": {
                str(record["record_id"]) for record in world_document["actors"]
            },
            "ONTOLOGY_ACTOR": {
                str(record["record_id"])
                for record in world_document["ontology_actors"]
            },
            "IDENTITY": {
                str(record["record_id"]) for record in world_document["identities"]
            },
            "ONTOLOGY_INSTITUTION": {
                str(record["record_id"]).removeprefix("ontology::")
                for record in world_document["institutions"]
                if record["layer"] == "ONTOLOGY_INSTITUTION_REGISTRY"
            },
            "RUNTIME_INSTITUTION": {
                str(record["record_id"]).removeprefix("runtime::")
                for record in world_document["institutions"]
                if record["layer"] == "DAY0_AGENCY_INSTITUTION"
            },
        }
        for namespace, expected_identifiers in world_collections.items():
            if identifiers_by_namespace.get(namespace, set()) != expected_identifiers:
                raise ValueError(
                    f"world-state collection differs from reconciliation namespace {namespace}"
                )

        expected_root = initialization_root_document(world_state, reconciliation)
        root_value = _exact_fields(
            item["initialization_root"], set(expected_root), "initialization_root"
        )
        if dict(root_value) != expected_root:
            raise ValueError("SR-7 initialization-root preimage mismatch")
        root_digest = _sha256(
            item["initialization_root_sha256"], "initialization_root_sha256"
        )
        if canonical_sha256(expected_root) != root_digest:
            raise ValueError("SR-7 initialization-root digest mismatch")
        if root_digest != EXPECTED_INITIALIZATION_ROOT_SHA256:
            raise ValueError("SR-7 initialization root differs from the source-locked candidate")

        conversion = _exact_fields(
            item["conversion"],
            {
                "converter_id",
                "converter_version",
                "input_schema",
                "output_schema",
                "runtime_projection_schema",
                "unknown_policy",
                "authority_effect",
            },
            "package conversion",
        )
        expected_conversion = {
            "converter_id": CONVERTER_ID,
            "converter_version": CONVERTER_VERSION,
            "input_schema": "HWS-STATE-3.5",
            "output_schema": WORLD_STATE_SCHEMA,
            "runtime_projection_schema": RUNTIME_PROJECTION_SCHEMA,
            "unknown_policy": "PRESERVE_EXPLICIT_STATUS_NEVER_ZERO_FILL",
            "authority_effect": "NONE",
        }
        if dict(conversion) != expected_conversion:
            raise ValueError("unsupported SR-7 conversion contract")
        warnings = item["warnings"]
        if not isinstance(warnings, list) or not warnings:
            raise ValueError("SR-7 package requires explicit warnings")
        for warning in warnings:
            _text(warning, "package warning")
        digest = _sha256(item["digest"], "package digest")
        if canonical_sha256({key: raw for key, raw in item.items() if key != "digest"}) != digest:
            raise ValueError("SR-7 package digest does not match canonical content")
        if digest != EXPECTED_FULL_WORLD_PACKAGE_SHA256:
            raise ValueError("SR-7 package differs from the source-locked candidate")
        return cls(
            document=freeze_json(value),
            world_state=world_state,
            reconciliation=reconciliation,
            content_sha256=digest,
            initialization_root_sha256=root_digest,
        )


def actor_adapter_manifest_from_binding(
    initialization_root_sha256: str,
    runtime_projection_sha256: str,
) -> dict[str, Any]:
    """Create the stable adapter manifest from content-addressed bindings."""

    _sha256(initialization_root_sha256, "adapter initialization root")
    _sha256(runtime_projection_sha256, "adapter runtime projection")
    transform_ids = [
        "ARITHMETIC_MEAN_SORTED_COUNTRY_UNIVERSE_V1",
        "ELBA_SR2_SCHEMA_VERSION_1_0",
        "EMPTY_MEMORY_SENTINEL_ZERO_V1",
        "FISCAL_STABILITY_COMPATIBILITY_ALIAS_V1",
        "IDENTITY_ALIAS_V1",
        "ONE_MINUS_FINANCE_STRESS_PROXY_V1",
        "ONE_MINUS_RISK_TOLERANCE_PROXY_V1",
        "ONE_MINUS_V1",
        "SECURITY_MINUS_PEACE_ORIENTATION_PROXY_V1",
        "STATE_CAPACITY_PROXY_V1",
    ]
    return {
        "schema": SR7_ACTOR_ADAPTER_SCHEMA,
        "classification": "DERIVED_NONOFFICIAL_MODEL_ENCODING",
        "official": False,
        "initialization_root_sha256": initialization_root_sha256,
        "runtime_projection_sha256": runtime_projection_sha256,
        "actor_count": 64,
        "rules": {
            "base_runtime_values": {
                "fields": [
                    "influence",
                    "readiness",
                    "resources",
                    "risk_tolerance",
                    "sensitivity",
                ],
                "source": "/runtime_projection/actors/*/fields",
            },
            "sr2_calibration": {
                "schema": "ELBA-SR2-CALIBRATED-ACTOR/1",
                "source": "/runtime_projection/actors/*/fields",
            },
        },
        "transform_ids": transform_ids,
        "limitations": [
            "Only exact COUNTRY::government actors are executable.",
            "Empty-memory zeros are initialization sentinels, not observations.",
            "The adapter grants no Actual, Canon, or Publication authority.",
        ],
    }


def actor_adapter_manifest(package: SR7HistoricalWorldPackage) -> dict[str, Any]:
    """Describe the SR-7 projection that supplies existing SR-2 actor fields."""

    return actor_adapter_manifest_from_binding(
        package.initialization_root_sha256,
        package.world_state.runtime_projection_sha256,
    )


def build_sr7_world_package(
    world_state: SR7WorldState,
    reconciliation: EntityReconciliation,
) -> dict[str, Any]:
    """Create and validate the deterministic built-in package manifest."""

    root = initialization_root_document(world_state, reconciliation)
    document: dict[str, Any] = {
        "schema": FULL_WORLD_PACKAGE_SCHEMA,
        "schema_version": FULL_WORLD_PACKAGE_VERSION,
        "package_id": (
            "urn:elba:sr7:world-package:europe-1891-01-01-full-candidate"
        ),
        "title": (
            "ELBA WORLD 1891-01-01 Full Historical World Package Candidate "
            "(Nonofficial)"
        ),
        "effective_date": "1891-01-01",
        "source_cutoff": "1890-12-31T23:59:59",
        "classification": FULL_WORLD_PACKAGE_CLASSIFICATION,
        "official": False,
        "authority": {
            "actual": False,
            "canon": False,
            "publication": False,
            "grants": [],
        },
        "deterministic": True,
        "provenance_closed": True,
        "components": {
            "world_state": {
                "resource_id": BUILT_IN_WORLD_STATE,
                "schema": WORLD_STATE_SCHEMA,
                "content_sha256": world_state.digest,
            },
            "reconciliation": {
                "resource_id": BUILT_IN_RECONCILIATION,
                "schema": RECONCILIATION_SCHEMA,
                "content_sha256": reconciliation.digest,
            },
        },
        "initialization_root": root,
        "initialization_root_sha256": canonical_sha256(root),
        "conversion": {
            "converter_id": CONVERTER_ID,
            "converter_version": CONVERTER_VERSION,
            "input_schema": "HWS-STATE-3.5",
            "output_schema": WORLD_STATE_SCHEMA,
            "runtime_projection_schema": RUNTIME_PROJECTION_SCHEMA,
            "unknown_policy": "PRESERVE_EXPLICIT_STATUS_NEVER_ZERO_FILL",
            "authority_effect": "NONE",
        },
        "warnings": [
            (
                "This package is a deterministic nonofficial initialization "
                "candidate, not an official simulation or Canon publication."
            ),
            (
                "The package preserves source classifications and never "
                "promotes unknown evidence to numeric certainty."
            ),
        ],
    }
    document["digest"] = canonical_sha256(document)
    SR7HistoricalWorldPackage.from_mapping(
        document,
        world_state=world_state,
        reconciliation=reconciliation,
    )
    return document


def load_sr7_world_package(
    source: str | os.PathLike[str] = BUILT_IN_SR7_WORLD_PACKAGE,
) -> SR7HistoricalWorldPackage:
    """Load the built-in content-bound SR-7 package manifest."""

    if isinstance(source, str) and source == BUILT_IN_SR7_WORLD_PACKAGE:
        resource = files("elba_simulation_runtime").joinpath(
            "resources", "world_packages", f"{BUILT_IN_SR7_WORLD_PACKAGE}.json"
        )
        raw = resource.read_bytes()
        label = f"built-in:{BUILT_IN_SR7_WORLD_PACKAGE}"
    else:
        path = Path(source).expanduser()
        manifest = path / "manifest.json" if path.is_dir() else path
        raw = manifest.read_bytes()
        label = str(manifest)
    document = parse_json_bytes(raw, label)
    # Components are immutable allowlisted runtime resources. External manifests
    # cannot redirect the loader into Canon/HWS/protected filesystem paths.
    world_state = load_sr7_world_state()
    reconciliation = load_entity_reconciliation()
    return SR7HistoricalWorldPackage.from_mapping(
        document,
        world_state=world_state,
        reconciliation=reconciliation,
    )


__all__ = [
    "BUILT_IN_SR7_WORLD_PACKAGE",
    "FULL_WORLD_PACKAGE_CLASSIFICATION",
    "FULL_WORLD_PACKAGE_SCHEMA",
    "INITIALIZATION_ROOT_SCHEMA",
    "SR7HistoricalWorldPackage",
    "actor_adapter_manifest",
    "actor_adapter_manifest_from_binding",
    "build_sr7_world_package",
    "initialization_root_document",
    "load_sr7_world_package",
]
