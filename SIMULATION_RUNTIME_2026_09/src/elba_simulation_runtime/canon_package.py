"""Strict loading of nonofficial SR-6 historical world packages.

The package is a workspace-owned conversion envelope.  Canon and legacy HWS
artifacts remain external, immutable provenance inputs; loading this envelope
cannot grant Actual, Canon, or Publication authority.
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass, field
from datetime import date, datetime
from importlib.resources import files
from pathlib import Path
from typing import Any, Mapping

from .initial_state import (
    BUILT_IN_INITIAL_STATE,
    INITIAL_STATE_SCHEMA,
    INITIAL_STATE_TIME,
    InitialState,
    SourceReference,
    load_initial_state,
)


BUILT_IN_WORLD_PACKAGE = "europe-1891-01-01-canon-candidate"
WORLD_PACKAGE_SCHEMA = "ELBA-SR6-HISTORICAL-WORLD-PACKAGE/1"
WORLD_PACKAGE_VERSION = "1.0.0"
WORLD_PACKAGE_CLASSIFICATION = "CANON_INTEGRATION_CANDIDATE_NONOFFICIAL"
WORLD_PACKAGE_EFFECTIVE_DATE = date(1891, 1, 1)

RUNTIME_RESOURCE = "RUNTIME_RESOURCE"
PACKAGE_RELATIVE_FILE = "PACKAGE_RELATIVE_FILE"

COMPATIBILITY_ADAPTER = "ELBA-SR6-SR1-COMPATIBILITY/1"
COMPATIBILITY_OUTPUT_SCHEMA = "ELBA-RUNTIME-SCENARIO-NUMERIC-STATE/1"
COMPATIBILITY_MAPPING_PROFILE = "EXISTING_SR1_PROJECTION_V1"
COMPATIBILITY_UNKNOWN_POLICY = "PRESERVE_LEDGER_FAIL_CLOSED"
COMPATIBILITY_INITIAL_STATE_ID = "urn:elba:sr1:initial-state:europe-1890-12-31"
COMPATIBILITY_INITIAL_STATE_SHA256 = (
    "a12da31ea83c3ecb782d2b62a8893079bb4b997b88653a085b9c8a8c50dd6ffd"
)


def canonical_json_bytes(value: object) -> bytes:
    """Return deterministic package-identity bytes."""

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
        raise ValueError(f"historical world package JSON is invalid: {source_label}") from exc
    if not isinstance(value, dict):
        raise TypeError("historical world package document must be a JSON object")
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


def _hash(value: object, label: str) -> str:
    digest = _text(value, label)
    if len(digest) != 64 or any(character not in "0123456789abcdef" for character in digest):
        raise ValueError(f"{label} must be a lowercase SHA-256 digest")
    return digest


def _iso_date(value: object, label: str) -> date:
    text = _text(value, label)
    try:
        parsed = date.fromisoformat(text)
    except ValueError as exc:
        raise ValueError(f"{label} must use YYYY-MM-DD") from exc
    if isinstance(parsed, datetime) or parsed.isoformat() != text:
        raise ValueError(f"{label} must use YYYY-MM-DD")
    return parsed


def _relative_path(value: object, label: str) -> str:
    text = _text(value, label)
    if "\\" in text:
        raise ValueError(f"{label} must use canonical forward slashes")
    if text.startswith("/") or ":" in text:
        raise ValueError(f"{label} must be a relative package path")
    if any(part in {"", ".", ".."} for part in text.split("/")):
        raise ValueError(f"{label} contains an unsafe path component")
    return text


@dataclass(frozen=True, slots=True)
class AuthorityBoundary:
    actual: bool
    canon: bool
    publication: bool
    grants: tuple[str, ...]

    def __post_init__(self) -> None:
        for name in ("actual", "canon", "publication"):
            value = getattr(self, name)
            if not isinstance(value, bool) or value:
                raise ValueError(f"world package cannot grant {name} authority")
        if self.grants:
            raise ValueError("world package authority grants must be empty")

    @classmethod
    def from_mapping(cls, value: object) -> "AuthorityBoundary":
        item = _exact_fields(value, {"actual", "canon", "publication", "grants"}, "authority")
        grants = item["grants"]
        if not isinstance(grants, list):
            raise TypeError("authority grants must be an array")
        return cls(
            actual=item["actual"],
            canon=item["canon"],
            publication=item["publication"],
            grants=tuple(grants),
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "actual": self.actual,
            "canon": self.canon,
            "publication": self.publication,
            "grants": list(self.grants),
        }


@dataclass(frozen=True, slots=True)
class InitialStateBinding:
    kind: str
    resource_id: str | None
    relative_path: str | None
    schema: str
    initial_state_id: str
    content_sha256: str

    def __post_init__(self) -> None:
        if self.kind not in {RUNTIME_RESOURCE, PACKAGE_RELATIVE_FILE}:
            raise ValueError("unsupported initial-state binding kind")
        if self.kind == RUNTIME_RESOURCE:
            resource_id = _text(self.resource_id, "initial_state.resource_id")
            if resource_id != BUILT_IN_INITIAL_STATE:
                raise ValueError(
                    "runtime-resource binding must use the allowlisted built-in InitialState"
                )
            if self.relative_path is not None:
                raise ValueError("runtime-resource binding cannot declare relative_path")
        else:
            if self.resource_id is not None:
                raise ValueError("package-relative binding cannot declare resource_id")
            object.__setattr__(
                self,
                "relative_path",
                _relative_path(self.relative_path, "initial_state.relative_path"),
            )
        if self.schema != INITIAL_STATE_SCHEMA:
            raise ValueError("world package requires the supported InitialState schema")
        initial_state_id = _text(self.initial_state_id, "initial_state.initial_state_id")
        content_sha256 = _hash(
            self.content_sha256, "initial_state.content_sha256"
        )
        if (
            initial_state_id != COMPATIBILITY_INITIAL_STATE_ID
            or content_sha256 != COMPATIBILITY_INITIAL_STATE_SHA256
        ):
            raise ValueError(
                "existing-SR1 compatibility requires the exact allowlisted InitialState"
            )

    @classmethod
    def from_mapping(cls, value: object) -> "InitialStateBinding":
        item = _exact_fields(
            value,
            {
                "kind",
                "resource_id",
                "relative_path",
                "schema",
                "initial_state_id",
                "content_sha256",
            },
            "initial_state binding",
        )
        return cls(**item)

    def to_dict(self) -> dict[str, object]:
        return {
            "kind": self.kind,
            "resource_id": self.resource_id,
            "relative_path": self.relative_path,
            "schema": self.schema,
            "initial_state_id": self.initial_state_id,
            "content_sha256": self.content_sha256,
        }


@dataclass(frozen=True, slots=True)
class ConversionContract:
    adapter: str
    input_schema: str
    output_schema: str
    mapping_profile: str
    unknown_policy: str
    authority_effect: str

    def __post_init__(self) -> None:
        expected = {
            "adapter": COMPATIBILITY_ADAPTER,
            "input_schema": INITIAL_STATE_SCHEMA,
            "output_schema": COMPATIBILITY_OUTPUT_SCHEMA,
            "mapping_profile": COMPATIBILITY_MAPPING_PROFILE,
            "unknown_policy": COMPATIBILITY_UNKNOWN_POLICY,
            "authority_effect": "NONE",
        }
        for name, value in expected.items():
            if getattr(self, name) != value:
                raise ValueError(f"unsupported conversion contract {name}")

    @classmethod
    def from_mapping(cls, value: object) -> "ConversionContract":
        item = _exact_fields(
            value,
            {
                "adapter",
                "input_schema",
                "output_schema",
                "mapping_profile",
                "unknown_policy",
                "authority_effect",
            },
            "conversion contract",
        )
        return cls(**item)

    def to_dict(self) -> dict[str, str]:
        return {
            "adapter": self.adapter,
            "input_schema": self.input_schema,
            "output_schema": self.output_schema,
            "mapping_profile": self.mapping_profile,
            "unknown_policy": self.unknown_policy,
            "authority_effect": self.authority_effect,
        }


@dataclass(frozen=True, slots=True)
class HistoricalWorldPackage:
    schema: str
    schema_version: str
    package_id: str
    title: str
    effective_date: date
    source_cutoff: str
    classification: str
    official: bool
    authority: AuthorityBoundary
    initial_state_binding: InitialStateBinding
    conversion: ConversionContract
    source_assets: tuple[SourceReference, ...]
    warnings: tuple[str, ...]
    content_sha256: str
    initial_state: InitialState = field(repr=False, compare=False)

    def __post_init__(self) -> None:
        if self.schema != WORLD_PACKAGE_SCHEMA or self.schema_version != WORLD_PACKAGE_VERSION:
            raise ValueError("unsupported historical world package schema")
        _text(self.package_id, "package_id")
        _text(self.title, "package title")
        if self.effective_date != WORLD_PACKAGE_EFFECTIVE_DATE:
            raise ValueError("historical world package must begin on 1891-01-01")
        if self.source_cutoff != INITIAL_STATE_TIME:
            raise ValueError("historical world package source cutoff must be Day 0")
        if self.classification != WORLD_PACKAGE_CLASSIFICATION:
            raise ValueError("world package must remain a nonofficial Canon-integration candidate")
        if not isinstance(self.official, bool) or self.official:
            raise ValueError("historical world package must explicitly remain nonofficial")
        if not isinstance(self.authority, AuthorityBoundary):
            raise TypeError("authority requires an AuthorityBoundary")
        if not isinstance(self.initial_state_binding, InitialStateBinding):
            raise TypeError("initial_state requires an InitialStateBinding")
        if not isinstance(self.conversion, ConversionContract):
            raise TypeError("conversion requires a ConversionContract")
        if not isinstance(self.initial_state, InitialState):
            raise TypeError("world package payload must be a validated InitialState")

        binding = self.initial_state_binding
        if (
            binding.initial_state_id != self.initial_state.initial_state_id
            or binding.content_sha256 != self.initial_state.digest
            or binding.schema != self.initial_state.schema
        ):
            raise ValueError("world package InitialState binding does not match its payload")
        if self.initial_state.next_runtime_date != self.effective_date:
            raise ValueError("world package effective date does not follow its Day-0 payload")
        if self.initial_state.source_time != self.source_cutoff:
            raise ValueError("world package cutoff does not match its InitialState payload")

        sources = tuple(self.source_assets)
        source_ids = [source.source_id for source in sources]
        if source_ids != sorted(source_ids) or len(set(source_ids)) != len(source_ids):
            raise ValueError("world package source assets must be unique and sorted")
        if [source.to_dict() for source in sources] != [
            source.to_dict() for source in self.initial_state.source_refs
        ]:
            raise ValueError("world package source assets do not close over InitialState provenance")
        object.__setattr__(self, "source_assets", sources)

        warnings = tuple(self.warnings)
        if not warnings:
            raise ValueError("nonofficial world package requires explicit warnings")
        for warning in warnings:
            _text(warning, "world package warning")
        object.__setattr__(self, "warnings", warnings)

        _hash(self.content_sha256, "world package digest")
        if canonical_sha256(self.to_dict(include_digest=False)) != self.content_sha256:
            raise ValueError("world package digest does not match its canonical content")

    @property
    def digest(self) -> str:
        return self.content_sha256

    def to_dict(self, *, include_digest: bool = True) -> dict[str, object]:
        value: dict[str, object] = {
            "schema": self.schema,
            "schema_version": self.schema_version,
            "package_id": self.package_id,
            "title": self.title,
            "effective_date": self.effective_date.isoformat(),
            "source_cutoff": self.source_cutoff,
            "classification": self.classification,
            "official": self.official,
            "authority": self.authority.to_dict(),
            "initial_state": self.initial_state_binding.to_dict(),
            "conversion": self.conversion.to_dict(),
            "source_assets": [source.to_dict() for source in self.source_assets],
            "warnings": list(self.warnings),
        }
        if include_digest:
            value["digest"] = self.content_sha256
        return value

    @classmethod
    def from_mapping(
        cls,
        value: Mapping[str, Any],
        *,
        initial_state: InitialState,
    ) -> "HistoricalWorldPackage":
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
                "initial_state",
                "conversion",
                "source_assets",
                "warnings",
                "digest",
            },
            "historical world package",
        )
        sources = item["source_assets"]
        warnings = item["warnings"]
        if not isinstance(sources, list):
            raise TypeError("world package source_assets must be an array")
        if not isinstance(warnings, list):
            raise TypeError("world package warnings must be an array")
        return cls(
            schema=item["schema"],
            schema_version=item["schema_version"],
            package_id=item["package_id"],
            title=item["title"],
            effective_date=_iso_date(item["effective_date"], "effective_date"),
            source_cutoff=item["source_cutoff"],
            classification=item["classification"],
            official=item["official"],
            authority=AuthorityBoundary.from_mapping(item["authority"]),
            initial_state_binding=InitialStateBinding.from_mapping(item["initial_state"]),
            conversion=ConversionContract.from_mapping(item["conversion"]),
            source_assets=tuple(SourceReference.from_mapping(source) for source in sources),
            warnings=tuple(warnings),
            content_sha256=_hash(item["digest"], "world package digest"),
            initial_state=initial_state,
        )


def _load_payload(binding: InitialStateBinding, package_root: Path | None) -> InitialState:
    if binding.kind == RUNTIME_RESOURCE:
        return load_initial_state(str(binding.resource_id))
    if package_root is None:
        raise ValueError("built-in world packages cannot use a package-relative payload")
    root = package_root.resolve()
    payload = (root / Path(str(binding.relative_path))).resolve()
    try:
        payload.relative_to(root)
    except ValueError as exc:
        raise ValueError("initial-state payload escapes the world package root") from exc
    if not payload.is_file():
        raise ValueError("initial-state payload is not a regular package file")
    return load_initial_state(payload)


def load_world_package(
    source: str | os.PathLike[str] = BUILT_IN_WORLD_PACKAGE,
) -> HistoricalWorldPackage:
    """Load a built-in manifest, an explicit manifest, or a package directory."""

    package_root: Path | None
    if isinstance(source, str) and source == BUILT_IN_WORLD_PACKAGE:
        resource = files("elba_simulation_runtime").joinpath(
            "resources", "world_packages", f"{BUILT_IN_WORLD_PACKAGE}.json"
        )
        raw = resource.read_text(encoding="utf-8")
        source_label = f"built-in:{BUILT_IN_WORLD_PACKAGE}"
        package_root = None
    else:
        path = Path(source).expanduser()
        manifest = path / "manifest.json" if path.is_dir() else path
        raw = manifest.read_text(encoding="utf-8")
        source_label = str(manifest)
        package_root = manifest.parent

    document = _parse_document(raw, source_label)
    binding = InitialStateBinding.from_mapping(document.get("initial_state"))
    established_initial_state = load_initial_state(BUILT_IN_INITIAL_STATE)
    preflight_package = HistoricalWorldPackage.from_mapping(
        document,
        initial_state=established_initial_state,
    )
    if binding.kind == RUNTIME_RESOURCE:
        return preflight_package
    initial_state = _load_payload(binding, package_root)
    return HistoricalWorldPackage.from_mapping(document, initial_state=initial_state)


__all__ = [
    "BUILT_IN_WORLD_PACKAGE",
    "COMPATIBILITY_ADAPTER",
    "HistoricalWorldPackage",
    "WORLD_PACKAGE_CLASSIFICATION",
    "WORLD_PACKAGE_SCHEMA",
    "load_world_package",
]
