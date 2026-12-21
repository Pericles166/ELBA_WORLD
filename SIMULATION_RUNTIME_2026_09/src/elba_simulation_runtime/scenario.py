"""Immutable, content-bound SR-0 through SR-7 scenario loading."""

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

from .calendar import SUPPORTED_RESOLUTIONS
from .canon_package import BUILT_IN_WORLD_PACKAGE, load_world_package
from .compatibility import project_world_package
from .initial_state import BUILT_IN_INITIAL_STATE, InitialState, load_initial_state
from .sr7_package import (
    BUILT_IN_SR7_WORLD_PACKAGE,
    actor_adapter_manifest_from_binding as _sr7_actor_adapter_manifest,
    load_sr7_world_package,
)


BUILT_IN_SCENARIO = "sr0-1891"
BUILT_IN_INTEGRATED_SCENARIO = "sr1-1891"
BUILT_IN_CANON_CANDIDATE_SCENARIO = "sr1-1891-canon-candidate"
BUILT_IN_FULL_WORLD_CANDIDATE_SCENARIO = "sr7-1891-full-candidate"
BUILT_IN_SCENARIOS = frozenset(
    {
        BUILT_IN_SCENARIO,
        BUILT_IN_INTEGRATED_SCENARIO,
        BUILT_IN_CANON_CANDIDATE_SCENARIO,
        BUILT_IN_FULL_WORLD_CANDIDATE_SCENARIO,
    }
)
DIAGNOSTIC_CLASSIFICATION = "DIAGNOSTIC"
LEGACY_RUNTIME_PROFILE = "SR0_LEGACY"
INTEGRATED_RUNTIME_PROFILE = "SR1_INTEGRATED"
SR2_ACTOR_ADAPTER_SCHEMA = "ELBA-SR2-ACTOR-ADAPTER-MANIFEST/1"
CANON_CANDIDATE_SCENARIO_SCHEMA = "ELBA-SR6-CANON-CANDIDATE-SCENARIO/1"
FULL_WORLD_CANDIDATE_SCENARIO_SCHEMA = "ELBA-SR7-FULL-WORLD-SCENARIO/1"

Numeric = int | float
NumericMap = Mapping[str, Numeric]
ActorMap = Mapping[str, NumericMap]


def canonical_json_bytes(value: object) -> bytes:
    """Return deterministic UTF-8 JSON bytes for scenario identity."""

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
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key!r}")
        result[key] = value
    return result


def _reject_nonfinite_json(value: str) -> None:
    raise ValueError(f"non-finite JSON number is not permitted: {value}")


def _parse_document(raw: str, source_label: str) -> Mapping[str, Any]:
    try:
        document = json.loads(
            raw,
            object_pairs_hook=_object_without_duplicates,
            parse_constant=_reject_nonfinite_json,
        )
    except (json.JSONDecodeError, UnicodeError) as exc:
        raise ValueError(f"scenario JSON is invalid: {source_label}") from exc
    if not isinstance(document, dict):
        raise ValueError("scenario document must be a JSON object")
    return document


def _parse_date(value: object, field_name: str) -> date:
    if not isinstance(value, str):
        raise TypeError(f"scenario {field_name} must be an ISO date string")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"scenario {field_name} must use YYYY-MM-DD") from exc
    if parsed.isoformat() != value:
        raise ValueError(f"scenario {field_name} must use YYYY-MM-DD")
    return parsed


def _required_text(value: object, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise ValueError(f"scenario {field_name} must be a non-empty trimmed string")
    return value


def _numeric(value: object, field_name: str) -> Numeric:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{field_name} must be numeric (boolean is not numeric)")
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError(f"{field_name} must be finite")
    return value


def _freeze_numeric_map(value: object, field_name: str) -> NumericMap:
    if not isinstance(value, Mapping) or not value:
        raise ValueError(f"{field_name} must be a non-empty object")
    frozen: dict[str, Numeric] = {}
    folded: set[str] = set()
    for key, item in value.items():
        normalized_key = _required_text(key, f"{field_name} key")
        folded_key = normalized_key.casefold()
        if folded_key in folded:
            raise ValueError(f"{field_name} keys must be unique ignoring case: {normalized_key!r}")
        folded.add(folded_key)
        frozen[normalized_key] = _numeric(item, f"{field_name}.{normalized_key}")
    return MappingProxyType(frozen)


def _freeze_actors(value: object) -> ActorMap:
    if not isinstance(value, Mapping) or not value:
        raise ValueError("scenario actors must be a non-empty actor-to-state mapping")
    frozen: dict[str, NumericMap] = {}
    folded: set[str] = set()
    for actor_id, actor_state in value.items():
        normalized_id = _required_text(actor_id, "actor id")
        folded_id = normalized_id.casefold()
        if folded_id in folded:
            raise ValueError(f"actor ids must be unique ignoring case: {normalized_id!r}")
        folded.add(folded_id)
        frozen[normalized_id] = _freeze_numeric_map(actor_state, f"actors.{normalized_id}")
    return MappingProxyType(frozen)


@dataclass(frozen=True, slots=True)
class Scenario:
    """A synthetic, immutable, nonofficial runtime input."""

    schema_version: str
    name: str
    title: str
    description: str
    classification: str
    official: bool
    start_date: date
    end_date: date
    resolution: str
    seed: int
    world: NumericMap
    actors: ActorMap
    warnings: tuple[str, ...]
    runtime_profile: str = LEGACY_RUNTIME_PROFILE
    initial_state_id: str | None = None
    initial_state_sha256: str | None = None
    world_package_id: str | None = None
    world_package_sha256: str | None = None
    runtime_projection_sha256: str | None = None

    def __post_init__(self) -> None:
        for field_name in ("schema_version", "name", "title", "description"):
            object.__setattr__(self, field_name, _required_text(getattr(self, field_name), field_name))

        classification = _required_text(self.classification, "classification").upper()
        if classification != DIAGNOSTIC_CLASSIFICATION:
            raise ValueError("runtime scenarios must use DIAGNOSTIC classification")
        object.__setattr__(self, "classification", classification)

        if not isinstance(self.official, bool) or self.official:
            raise ValueError("runtime scenarios must explicitly set official to false")
        if not isinstance(self.start_date, date) or isinstance(self.start_date, datetime):
            raise TypeError("scenario start_date must be a date")
        if not isinstance(self.end_date, date) or isinstance(self.end_date, datetime):
            raise TypeError("scenario end_date must be a date")
        if self.start_date > self.end_date:
            raise ValueError("scenario start_date must not be after end_date")

        if not isinstance(self.resolution, str):
            raise TypeError("scenario resolution must be a string")
        resolution = self.resolution.strip().lower()
        if resolution not in SUPPORTED_RESOLUTIONS:
            raise ValueError(f"unsupported scenario resolution: {self.resolution!r}")
        object.__setattr__(self, "resolution", resolution)

        if isinstance(self.seed, bool) or not isinstance(self.seed, int) or self.seed < 0:
            raise ValueError("scenario seed must be a non-negative integer")
        object.__setattr__(self, "world", _freeze_numeric_map(self.world, "world"))
        object.__setattr__(self, "actors", _freeze_actors(self.actors))

        warnings = tuple(self.warnings)
        if not warnings:
            raise ValueError("a diagnostic scenario must contain at least one warning")
        for warning in warnings:
            _required_text(warning, "warning")
        object.__setattr__(self, "warnings", warnings)

        if self.runtime_profile not in {
            LEGACY_RUNTIME_PROFILE,
            INTEGRATED_RUNTIME_PROFILE,
        }:
            raise ValueError("unsupported scenario runtime profile")
        if self.runtime_profile == LEGACY_RUNTIME_PROFILE:
            if any(
                value is not None
                for value in (
                    self.initial_state_id,
                    self.initial_state_sha256,
                    self.world_package_id,
                    self.world_package_sha256,
                    self.runtime_projection_sha256,
                )
            ):
                raise ValueError("legacy scenario cannot claim an InitialState binding")
        else:
            _required_text(self.initial_state_id, "initial_state_id")
            digest = _required_text(self.initial_state_sha256, "initial_state_sha256")
            if len(digest) != 64 or any(character not in "0123456789abcdef" for character in digest):
                raise ValueError("initial_state_sha256 must be a lowercase SHA-256 digest")
            package_values = (self.world_package_id, self.world_package_sha256)
            if (package_values[0] is None) != (package_values[1] is None):
                raise ValueError("world package identity and digest must be declared together")
            if self.world_package_id is not None:
                _required_text(self.world_package_id, "world_package_id")
                package_digest = _required_text(
                    self.world_package_sha256, "world_package_sha256"
                )
                if len(package_digest) != 64 or any(
                    character not in "0123456789abcdef"
                    for character in package_digest
                ):
                    raise ValueError(
                        "world_package_sha256 must be a lowercase SHA-256 digest"
                    )
            if self.start_date != date(1891, 1, 1) or self.end_date.year != 1891:
                raise ValueError("integrated scenario must remain within 1891")
            if self.schema_version == FULL_WORLD_CANDIDATE_SCENARIO_SCHEMA:
                projection_digest = _required_text(
                    self.runtime_projection_sha256,
                    "runtime_projection_sha256",
                )
                if len(projection_digest) != 64 or any(
                    character not in "0123456789abcdef"
                    for character in projection_digest
                ):
                    raise ValueError(
                        "runtime_projection_sha256 must be a lowercase SHA-256 digest"
                    )
            elif self.runtime_projection_sha256 is not None:
                raise ValueError(
                    "only the SR-7 full-world scenario may bind a runtime projection"
                )

    @property
    def world_values(self) -> NumericMap:
        return self.world

    @property
    def actor_states(self) -> ActorMap:
        return self.actors

    @property
    def actor_adapter_manifest(self) -> Mapping[str, object] | None:
        if self.runtime_profile != INTEGRATED_RUNTIME_PROFILE:
            return None
        if self.schema_version == FULL_WORLD_CANDIDATE_SCENARIO_SCHEMA:
            return MappingProxyType(
                _sr7_actor_adapter_manifest(
                    str(self.initial_state_sha256),
                    str(self.runtime_projection_sha256),
                )
            )
        return MappingProxyType(
            _actor_adapter_manifest(str(self.initial_state_sha256))
        )

    @property
    def digest(self) -> str:
        return canonical_sha256(self.to_dict(include_digest=False))

    @property
    def scenario_digest(self) -> str:
        return self.digest

    def to_dict(self, *, include_digest: bool = True) -> dict[str, object]:
        """Return the materialized identity document, not a source manifest."""

        value: dict[str, object] = {
            "schema_version": self.schema_version,
            "name": self.name,
            "title": self.title,
            "description": self.description,
            "classification": self.classification,
            "official": self.official,
            "start_date": self.start_date.isoformat(),
            "end_date": self.end_date.isoformat(),
            "resolution": self.resolution,
            "seed": self.seed,
            "world": dict(self.world),
            "actors": {actor_id: dict(state) for actor_id, state in self.actors.items()},
            "warnings": list(self.warnings),
        }
        if self.runtime_profile == INTEGRATED_RUNTIME_PROFILE:
            value["runtime_profile"] = self.runtime_profile
            value["initial_state"] = {
                "initial_state_id": self.initial_state_id,
                "content_sha256": self.initial_state_sha256,
            }
            adapter = self.actor_adapter_manifest
            if adapter is None:
                raise AssertionError("integrated scenario is missing its actor adapter")
            value["actor_adapter_manifest"] = dict(adapter)
            if self.world_package_id is not None:
                value["world_package"] = {
                    "package_id": self.world_package_id,
                    "content_sha256": self.world_package_sha256,
                }
        if include_digest:
            value["digest"] = canonical_sha256(value)
        return value

    @classmethod
    def from_mapping(
        cls,
        value: Mapping[str, Any],
        *,
        world_package_base: Path | None = None,
    ) -> "Scenario":
        if value.get("schema_version") == CANON_CANDIDATE_SCENARIO_SCHEMA:
            return cls._from_world_package_mapping(
                value,
                world_package_base=world_package_base,
            )
        if value.get("schema_version") == FULL_WORLD_CANDIDATE_SCENARIO_SCHEMA:
            return cls._from_sr7_world_package_mapping(
                value,
                world_package_base=world_package_base,
            )
        if value.get("schema_version") == "ELBA-SR1-SCENARIO/1":
            return cls._from_initial_state_mapping(value)
        required = {
            "schema_version",
            "name",
            "title",
            "description",
            "classification",
            "official",
            "start_date",
            "end_date",
            "resolution",
            "seed",
            "world",
            "actors",
            "warnings",
        }
        missing = required - value.keys()
        unknown = set(value) - required - {"digest"}
        if missing:
            raise ValueError(f"scenario fields are missing: {sorted(missing)}")
        if unknown:
            raise ValueError(f"unknown scenario fields: {sorted(unknown)}")
        warnings_value = value["warnings"]
        if not isinstance(warnings_value, list):
            raise TypeError("scenario warnings must be an array")
        scenario = cls(
            schema_version=value["schema_version"],
            name=value["name"],
            title=value["title"],
            description=value["description"],
            classification=value["classification"],
            official=value["official"],
            start_date=_parse_date(value["start_date"], "start_date"),
            end_date=_parse_date(value["end_date"], "end_date"),
            resolution=value["resolution"],
            seed=value["seed"],
            world=value["world"],
            actors=value["actors"],
            warnings=tuple(warnings_value),
        )
        supplied_digest = value.get("digest")
        if supplied_digest is not None and supplied_digest != scenario.digest:
            raise ValueError("scenario digest does not match its canonical content")
        return scenario

    @classmethod
    def _from_initial_state_mapping(cls, value: Mapping[str, Any]) -> "Scenario":
        required = {
            "schema_version",
            "name",
            "title",
            "description",
            "classification",
            "official",
            "start_date",
            "end_date",
            "resolution",
            "seed",
            "initial_state",
            "warnings",
        }
        missing = required - value.keys()
        unknown = set(value) - required - {"digest"}
        if missing:
            raise ValueError(f"scenario fields are missing: {sorted(missing)}")
        if unknown:
            raise ValueError(f"unknown scenario fields: {sorted(unknown)}")
        if value["initial_state"] != BUILT_IN_INITIAL_STATE:
            raise ValueError("SR-1 built-in scenario must bind the packaged InitialState")
        warnings_value = value["warnings"]
        if not isinstance(warnings_value, list):
            raise TypeError("scenario warnings must be an array")
        initial_state = load_initial_state(value["initial_state"])
        parsed_start = _parse_date(value["start_date"], "start_date")
        parsed_end = _parse_date(value["end_date"], "end_date")
        if parsed_start != initial_state.next_runtime_date:
            raise ValueError("SR-1 scenario must begin at the first post-boundary date")
        if parsed_end.year != 1891:
            raise ValueError("ELBA-SR1-SCENARIO/1 is limited to the 1891 runtime window")
        world, actors = _runtime_projection(initial_state)
        scenario = cls(
            schema_version=value["schema_version"],
            name=value["name"],
            title=value["title"],
            description=value["description"],
            classification=value["classification"],
            official=value["official"],
            start_date=parsed_start,
            end_date=parsed_end,
            resolution=value["resolution"],
            seed=value["seed"],
            world=world,
            actors=actors,
            warnings=tuple((*initial_state.warnings, *warnings_value)),
            runtime_profile=INTEGRATED_RUNTIME_PROFILE,
            initial_state_id=initial_state.initial_state_id,
            initial_state_sha256=initial_state.digest,
        )
        supplied_digest = value.get("digest")
        if supplied_digest is None:
            raise ValueError("SR-1 scenario requires a pinned canonical digest")
        if supplied_digest != scenario.digest:
            raise ValueError("scenario digest does not match its canonical content")
        return scenario

    @classmethod
    def _from_world_package_mapping(
        cls,
        value: Mapping[str, Any],
        *,
        world_package_base: Path | None,
    ) -> "Scenario":
        required = {
            "schema_version",
            "name",
            "title",
            "description",
            "classification",
            "official",
            "start_date",
            "end_date",
            "resolution",
            "seed",
            "world_package",
            "warnings",
        }
        missing = required - value.keys()
        unknown = set(value) - required - {"digest"}
        if missing:
            raise ValueError(f"scenario fields are missing: {sorted(missing)}")
        if unknown:
            raise ValueError(f"unknown scenario fields: {sorted(unknown)}")
        package_source = _required_text(value["world_package"], "world_package")
        if package_source != BUILT_IN_WORLD_PACKAGE:
            if world_package_base is None:
                raise ValueError(
                    "built-in scenarios cannot select an external world package"
                )
            if (
                "\\" in package_source
                or ":" in package_source
                or any(part in {"", ".", ".."} for part in package_source.split("/"))
            ):
                raise ValueError(
                    "scenario world_package must be a canonical bundle-relative path"
                )
            bundle_root = world_package_base.resolve()
            resolved_package = (bundle_root / Path(package_source)).resolve()
            try:
                resolved_package.relative_to(bundle_root)
            except ValueError as exc:
                raise ValueError(
                    "scenario world_package escapes the scenario bundle"
                ) from exc
            package_source = str(resolved_package)
        package = load_world_package(package_source)
        warnings_value = value["warnings"]
        if not isinstance(warnings_value, list):
            raise TypeError("scenario warnings must be an array")
        parsed_start = _parse_date(value["start_date"], "start_date")
        parsed_end = _parse_date(value["end_date"], "end_date")
        if parsed_start != package.effective_date:
            raise ValueError("Canon-candidate scenario must begin at package effective_date")
        if parsed_end.year != 1891:
            raise ValueError("Canon-candidate scenario is limited to the 1891 runtime window")
        world, actors = project_world_package(package)
        established_initial_state = load_initial_state(BUILT_IN_INITIAL_STATE)
        established_world, established_actors = _runtime_projection(
            established_initial_state
        )
        if (
            package.initial_state.digest != established_initial_state.digest
            or package.initial_state.initial_state_id
            != established_initial_state.initial_state_id
            or world != established_world
            or actors != established_actors
        ):
            raise ValueError(
                "Canon-candidate conversion must exactly preserve the existing SR-1 projection"
            )
        scenario = cls(
            schema_version=value["schema_version"],
            name=value["name"],
            title=value["title"],
            description=value["description"],
            classification=value["classification"],
            official=value["official"],
            start_date=parsed_start,
            end_date=parsed_end,
            resolution=value["resolution"],
            seed=value["seed"],
            world=world,
            actors=actors,
            warnings=tuple(
                (*package.initial_state.warnings, *package.warnings, *warnings_value)
            ),
            runtime_profile=INTEGRATED_RUNTIME_PROFILE,
            initial_state_id=package.initial_state.initial_state_id,
            initial_state_sha256=package.initial_state.digest,
            world_package_id=package.package_id,
            world_package_sha256=package.digest,
        )
        supplied_digest = value.get("digest")
        if supplied_digest is None:
            raise ValueError("Canon-candidate scenario requires a pinned canonical digest")
        if supplied_digest != scenario.digest:
            raise ValueError("scenario digest does not match its canonical content")
        return scenario

    @classmethod
    def _from_sr7_world_package_mapping(
        cls,
        value: Mapping[str, Any],
        *,
        world_package_base: Path | None,
    ) -> "Scenario":
        required = {
            "schema_version",
            "name",
            "title",
            "description",
            "classification",
            "official",
            "start_date",
            "end_date",
            "resolution",
            "seed",
            "world_package",
            "warnings",
        }
        missing = required - value.keys()
        unknown = set(value) - required - {"digest"}
        if missing:
            raise ValueError(f"scenario fields are missing: {sorted(missing)}")
        if unknown:
            raise ValueError(f"unknown scenario fields: {sorted(unknown)}")
        package_source = _required_text(value["world_package"], "world_package")
        if package_source != BUILT_IN_SR7_WORLD_PACKAGE:
            if world_package_base is None:
                raise ValueError(
                    "built-in SR-7 scenarios cannot select an external world package"
                )
            if (
                "\\" in package_source
                or ":" in package_source
                or any(part in {"", ".", ".."} for part in package_source.split("/"))
            ):
                raise ValueError(
                    "scenario world_package must be a canonical bundle-relative path"
                )
            bundle_root = world_package_base.resolve()
            resolved_package = (bundle_root / Path(package_source)).resolve()
            try:
                resolved_package.relative_to(bundle_root)
            except ValueError as exc:
                raise ValueError(
                    "scenario world_package escapes the scenario bundle"
                ) from exc
            package_source = str(resolved_package)
        package = load_sr7_world_package(package_source)
        warnings_value = value["warnings"]
        if not isinstance(warnings_value, list):
            raise TypeError("scenario warnings must be an array")
        parsed_start = _parse_date(value["start_date"], "start_date")
        parsed_end = _parse_date(value["end_date"], "end_date")
        if parsed_start.isoformat() != package.effective_date:
            raise ValueError(
                "SR-7 full-world scenario must begin at package effective_date"
            )
        if parsed_end.year != 1891:
            raise ValueError("SR-7 full-world scenario is limited to the 1891 window")
        world_state_warnings = package.world_state.document["warnings"]
        package_warnings = package.document["warnings"]
        if not isinstance(world_state_warnings, (list, tuple)) or not isinstance(
            package_warnings, (list, tuple)
        ):
            raise TypeError("SR-7 package warnings must be arrays")
        scenario = cls(
            schema_version=value["schema_version"],
            name=value["name"],
            title=value["title"],
            description=value["description"],
            classification=value["classification"],
            official=value["official"],
            start_date=parsed_start,
            end_date=parsed_end,
            resolution=value["resolution"],
            seed=value["seed"],
            world=dict(package.runtime_world),
            actors={
                actor_id: dict(state)
                for actor_id, state in package.runtime_actors.items()
            },
            warnings=tuple(
                (*world_state_warnings, *package_warnings, *warnings_value)
            ),
            runtime_profile=INTEGRATED_RUNTIME_PROFILE,
            initial_state_id=package.initialization_id,
            initial_state_sha256=package.initialization_root_sha256,
            world_package_id=package.package_id,
            world_package_sha256=package.digest,
            runtime_projection_sha256=(
                package.world_state.runtime_projection_sha256
            ),
        )
        supplied_digest = value.get("digest")
        if supplied_digest is None:
            raise ValueError(
                "SR-7 full-world scenario requires a pinned canonical digest"
            )
        if supplied_digest != scenario.digest:
            raise ValueError("scenario digest does not match its canonical content")
        return scenario


def _actor_adapter_manifest(initial_state_sha256: str) -> dict[str, object]:
    """Describe every SR-2 checkpoint field as an InitialState transform."""

    rules = {
        "calibration_version": {
            "input": "PROTOCOL_CONSTANT",
            "transform": "ELBA_SR2_SCHEMA_VERSION_1_0",
        },
        "goal_security": {"input": "goals/security", "transform": "IDENTITY_ALIAS_V1"},
        "goal_stability": {
            "input": "goals/fiscal_stability",
            "transform": "FISCAL_STABILITY_COMPATIBILITY_ALIAS_V1",
        },
        "goal_growth": {"input": "goals/growth", "transform": "IDENTITY_ALIAS_V1"},
        "goal_legitimacy": {
            "input": "goals/legitimacy",
            "transform": "IDENTITY_ALIAS_V1",
        },
        "goal_peace": {"input": "goals/peace", "transform": "IDENTITY_ALIAS_V1"},
        "constraint_authority": {
            "input": "constraints/state_capacity",
            "transform": "STATE_CAPACITY_PROXY_V1",
        },
        "constraint_resources": {
            "input": "constraints/finance_stress",
            "transform": "ONE_MINUS_FINANCE_STRESS_PROXY_V1",
        },
        "constraint_escalation": {
            "input": "runtime_values/risk_tolerance",
            "transform": "ONE_MINUS_RISK_TOLERANCE_PROXY_V1",
        },
        "political_tendency": {
            "inputs": ["goals/security", "goals/peace"],
            "transform": "SECURITY_MINUS_PEACE_ORIENTATION_PROXY_V1",
        },
        "diplomatic_memory_threat": {
            "input": "diplomatic_memory/entries",
            "transform": "EMPTY_MEMORY_SENTINEL_ZERO_V1",
        },
        "diplomatic_memory_trust": {
            "input": "diplomatic_memory/entries",
            "transform": "EMPTY_MEMORY_SENTINEL_ZERO_V1",
        },
        "military_posture_readiness": {
            "input": "military_posture/readiness",
            "transform": "IDENTITY_ALIAS_V1",
        },
        "military_posture_mobilization": {
            "input": "military_posture/mobilization",
            "transform": "IDENTITY_ALIAS_V1",
        },
        "military_posture_threat": {
            "input": "military_posture/threat",
            "transform": "IDENTITY_ALIAS_V1",
        },
        "military_posture_war_exhaustion": {
            "input": "military_posture/war_exhaustion",
            "transform": "IDENTITY_ALIAS_V1",
        },
    }
    for rule in rules.values():
        input_value = rule.get("input")
        input_values = rule.get("inputs")
        if input_value == "PROTOCOL_CONSTANT":
            rule["source_kind"] = "PROTOCOL_CONSTANT"
            rule["source_pointers"] = []
        elif input_value == "diplomatic_memory/entries":
            rule["source_kind"] = "INITIAL_STATE_EMPTY_MEMORY"
            rule["source_pointers"] = [
                "/actors/{actor_id}/diplomatic_memory/entries"
            ]
        else:
            relative_inputs = (
                [input_value] if isinstance(input_value, str) else list(input_values)
            )
            rule["source_kind"] = "INITIAL_STATE_NUMERIC_PROJECTION"
            rule["source_pointers"] = [
                f"/actors/{{actor_id}}/{relative}/value"
                for relative in relative_inputs
            ]
    return {
        "schema": SR2_ACTOR_ADAPTER_SCHEMA,
        "classification": "DERIVED_NONOFFICIAL_MODEL_ENCODING",
        "official": False,
        "initial_state_sha256": initial_state_sha256,
        "rules": rules,
        "limitations": [
            "Aliases and proxies are runtime model encodings, not historical findings.",
            "Empty-memory zeros are initialization sentinels, not observed neutrality.",
        ],
    }


def _runtime_projection(
    initial_state: InitialState,
) -> tuple[dict[str, Numeric], dict[str, dict[str, Numeric]]]:
    """Project source-bound Day-0 values into checkpoint-native numerics.

    The zero-valued memory fields encode the source's explicitly empty memory
    mapping; they are initialization sentinels, never observed neutrality.
    """

    world = dict(initial_state.runtime_world_values)
    actors: dict[str, dict[str, Numeric]] = {}
    for actor_id, source in initial_state.actors.items():
        values = {
            key: projection.value for key, projection in source.runtime_values.items()
        }
        values.update(
            {
                "calibration_version": 1.0,
                "goal_security": source.goals["security"].value,
                "goal_stability": source.goals["fiscal_stability"].value,
                "goal_growth": source.goals["growth"].value,
                "goal_legitimacy": source.goals["legitimacy"].value,
                "goal_peace": source.goals["peace"].value,
                "constraint_authority": source.constraints["state_capacity"].value,
                "constraint_resources": 1.0 - source.constraints["finance_stress"].value,
                "constraint_escalation": 1.0 - source.runtime_values["risk_tolerance"].value,
                "political_tendency": (
                    source.goals["security"].value - source.goals["peace"].value
                ),
                "diplomatic_memory_threat": 0.0,
                "diplomatic_memory_trust": 0.0,
                "military_posture_readiness": source.military_posture["readiness"].value,
                "military_posture_mobilization": source.military_posture["mobilization"].value,
                "military_posture_threat": source.military_posture["threat"].value,
                "military_posture_war_exhaustion": source.military_posture[
                    "war_exhaustion"
                ].value,
            }
        )
        actors[actor_id] = values
    return world, actors


def load_scenario(source: str | os.PathLike[str]) -> Scenario:
    """Load the built-in ``sr0-1891`` scenario or an explicit JSON path."""

    if isinstance(source, str) and source in BUILT_IN_SCENARIOS:
        resource = files("elba_simulation_runtime").joinpath(
            "resources", "scenarios", f"{source}.json"
        )
        raw = resource.read_text(encoding="utf-8")
        source_label = f"built-in:{source}"
        world_package_base = None
    else:
        path = Path(source).expanduser()
        raw = path.read_text(encoding="utf-8")
        source_label = str(path)
        world_package_base = path.resolve().parent
    return Scenario.from_mapping(
        _parse_document(raw, source_label),
        world_package_base=world_package_base,
    )
