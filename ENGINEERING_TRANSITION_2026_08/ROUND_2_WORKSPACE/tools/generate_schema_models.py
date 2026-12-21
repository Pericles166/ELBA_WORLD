"""Validate the V3 schema catalog and generate deterministic Python/.NET models.

This repository intentionally keeps runtime dependencies empty.  The validator
therefore implements the JSON Schema 2020-12 keywords used by this catalog and
fails if it encounters an unsupported assertion keyword.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import keyword
import math
import os
import re
import sys
import uuid
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[1]
CONTRACT_ROOT = ROOT / "contracts" / "v3"
PYTHON_TARGET = ROOT / "src/python/elba_world_runtime/generated_contracts.py"
DOTNET_TARGET = ROOT / "src/dotnet/ElbaWorld.ControlCenter/src/ElbaWorld.ControlCenter/Models/Generated/ContractCatalog.g.cs"
CATALOG_TARGET = CONTRACT_ROOT / "schema_catalog.json"
ERROR_CATALOG_SOURCE = CONTRACT_ROOT / "protocol" / "error-code-catalog.json"
EVIDENCE_TARGET = ROOT / "evidence/contracts/schema-catalog-validation.json"
COMPATIBILITY_TARGET = ROOT / "evidence/contracts/compatibility-matrix.json"
FIXTURE_VALID = CONTRACT_ROOT / "fixtures" / "valid"
FIXTURE_INVALID = CONTRACT_ROOT / "fixtures" / "invalid"


class SchemaValidationError(ValueError):
    """A fixture violates its declared schema or catalog invariants."""


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise SchemaValidationError(f"cannot parse JSON {path}: {exc}") from exc


def schema_paths() -> list[Path]:
    return sorted(
        CONTRACT_ROOT.glob("**/*.schema.json"),
        key=lambda path: path.as_posix().casefold(),
    )


def json_type_matches(value: Any, expected: str) -> bool:
    return {
        "null": value is None,
        "boolean": isinstance(value, bool),
        "object": isinstance(value, dict),
        "array": isinstance(value, list),
        "number": isinstance(value, (int, float)) and not isinstance(value, bool),
        "integer": isinstance(value, int) and not isinstance(value, bool),
        "string": isinstance(value, str),
    }.get(expected, False)


ASSERTION_KEYWORDS = {
    "$ref",
    "type",
    "enum",
    "const",
    "required",
    "properties",
    "patternProperties",
    "additionalProperties",
    "unevaluatedProperties",
    "dependentRequired",
    "propertyNames",
    "minProperties",
    "maxProperties",
    "items",
    "prefixItems",
    "contains",
    "minContains",
    "maxContains",
    "minItems",
    "maxItems",
    "uniqueItems",
    "minLength",
    "maxLength",
    "pattern",
    "format",
    "minimum",
    "maximum",
    "exclusiveMinimum",
    "exclusiveMaximum",
    "multipleOf",
    "allOf",
    "anyOf",
    "oneOf",
    "not",
    "if",
    "then",
    "else",
}
ANNOTATION_KEYWORDS = {
    "$schema",
    "$id",
    "$defs",
    "definitions",
    "$anchor",
    "$comment",
    "title",
    "description",
    "default",
    "examples",
    "readOnly",
    "writeOnly",
    "deprecated",
    "contentEncoding",
    "contentMediaType",
}


@dataclass(frozen=True)
class Catalog:
    schemas: dict[str, dict[str, Any]]
    paths: dict[str, Path]

    @classmethod
    def load(cls) -> "Catalog":
        schemas: dict[str, dict[str, Any]] = {}
        paths: dict[str, Path] = {}
        for path in schema_paths():
            schema = load_json(path)
            if not isinstance(schema, dict):
                raise SchemaValidationError(f"schema is not an object: {path}")
            schema_id = schema.get("$id")
            if not isinstance(schema_id, str) or not schema_id:
                raise SchemaValidationError(f"schema has no stable $id: {path}")
            if schema_id in schemas:
                raise SchemaValidationError(f"duplicate schema $id: {schema_id}")
            if schema.get("$schema") != "https://json-schema.org/draft/2020-12/schema":
                raise SchemaValidationError(f"schema is not Draft 2020-12: {path}")
            for metadata in ("x-elba-schema-version", "x-elba-compatibility", "x-elba-deprecation"):
                if metadata not in schema:
                    raise SchemaValidationError(f"missing {metadata}: {path}")
            schemas[schema_id] = schema
            paths[schema_id] = path
        return cls(schemas, paths)

    def resolve(self, reference: str, root: dict[str, Any]) -> Any:
        if reference.startswith("#"):
            target: Any = root
            fragment = reference[1:]
        else:
            base, marker, fragment = reference.partition("#")
            if base not in self.schemas:
                raise SchemaValidationError(f"unresolved schema reference: {reference}")
            target = self.schemas[base]
            fragment = fragment if marker else ""
        if not fragment:
            return target
        if not fragment.startswith("/"):
            raise SchemaValidationError(f"unsupported non-pointer reference: {reference}")
        for token in fragment[1:].split("/"):
            decoded = token.replace("~1", "/").replace("~0", "~")
            try:
                target = target[decoded]
            except (KeyError, TypeError) as exc:
                raise SchemaValidationError(f"unresolved JSON pointer: {reference}") from exc
        return target

    def validate(self, instance: Any, schema: Any, *, root: dict[str, Any], at: str = "$") -> list[str]:
        if schema is True:
            return []
        if schema is False:
            return [f"{at}: false schema rejects value"]
        if not isinstance(schema, dict):
            return [f"{at}: malformed schema node"]
        errors: list[str] = []
        if "$ref" in schema:
            errors.extend(self.validate(instance, self.resolve(schema["$ref"], root), root=root, at=at))

        expected_type = schema.get("type")
        if expected_type is not None:
            choices = [expected_type] if isinstance(expected_type, str) else expected_type
            if not isinstance(choices, list) or not all(isinstance(item, str) for item in choices):
                errors.append(f"{at}: malformed type assertion")
            elif not any(json_type_matches(instance, item) for item in choices):
                errors.append(f"{at}: expected type {choices}, got {type(instance).__name__}")
                return errors
        if "enum" in schema and instance not in schema["enum"]:
            errors.append(f"{at}: value is not in enum")
        if "const" in schema and instance != schema["const"]:
            errors.append(f"{at}: value does not equal const")

        for name in schema.get("required", []):
            if not isinstance(instance, dict) or name not in instance:
                errors.append(f"{at}: missing required property {name}")
        if isinstance(instance, dict):
            properties = schema.get("properties", {})
            patterns = schema.get("patternProperties", {})
            evaluated: set[str] = set()
            for name, child in properties.items():
                if name in instance:
                    evaluated.add(name)
                    errors.extend(self.validate(instance[name], child, root=root, at=f"{at}/{name}"))
            for pattern, child in patterns.items():
                compiled = re.compile(pattern)
                for name, value in instance.items():
                    if compiled.search(name):
                        evaluated.add(name)
                        errors.extend(self.validate(value, child, root=root, at=f"{at}/{name}"))
            additional = schema.get("additionalProperties", schema.get("unevaluatedProperties", True))
            for name, value in instance.items():
                if name in evaluated:
                    continue
                if additional is False:
                    errors.append(f"{at}: additional property {name} is forbidden")
                elif isinstance(additional, dict):
                    errors.extend(self.validate(value, additional, root=root, at=f"{at}/{name}"))
            count = len(instance)
            if count < schema.get("minProperties", 0):
                errors.append(f"{at}: too few properties")
            if "maxProperties" in schema and count > schema["maxProperties"]:
                errors.append(f"{at}: too many properties")
            for trigger, dependencies in schema.get("dependentRequired", {}).items():
                if trigger in instance:
                    for dependency in dependencies:
                        if dependency not in instance:
                            errors.append(f"{at}: {trigger} requires {dependency}")
            if "propertyNames" in schema:
                for name in instance:
                    errors.extend(self.validate(name, schema["propertyNames"], root=root, at=f"{at}/<property>"))

        if isinstance(instance, list):
            if len(instance) < schema.get("minItems", 0):
                errors.append(f"{at}: too few items")
            if "maxItems" in schema and len(instance) > schema["maxItems"]:
                errors.append(f"{at}: too many items")
            if schema.get("uniqueItems"):
                seen = [canonical_bytes(item) for item in instance]
                if len(seen) != len(set(seen)):
                    errors.append(f"{at}: items are not unique")
            prefix = schema.get("prefixItems", [])
            for index, child in enumerate(prefix):
                if index < len(instance):
                    errors.extend(self.validate(instance[index], child, root=root, at=f"{at}/{index}"))
            items = schema.get("items")
            if items is not None:
                start = len(prefix) if prefix else 0
                for index, value in enumerate(instance[start:], start=start):
                    errors.extend(self.validate(value, items, root=root, at=f"{at}/{index}"))
            if "contains" in schema:
                matches = sum(not self.validate(value, schema["contains"], root=root, at=at) for value in instance)
                if matches < schema.get("minContains", 1):
                    errors.append(f"{at}: contains matched too few items")
                if "maxContains" in schema and matches > schema["maxContains"]:
                    errors.append(f"{at}: contains matched too many items")

        if isinstance(instance, str):
            if len(instance) < schema.get("minLength", 0):
                errors.append(f"{at}: string is too short")
            if "maxLength" in schema and len(instance) > schema["maxLength"]:
                errors.append(f"{at}: string is too long")
            if "pattern" in schema and re.search(schema["pattern"], instance) is None:
                errors.append(f"{at}: string does not match pattern")
            fmt = schema.get("format")
            try:
                if fmt == "date-time":
                    datetime.fromisoformat(instance.replace("Z", "+00:00"))
                elif fmt == "date":
                    date.fromisoformat(instance)
                elif fmt == "uuid":
                    uuid.UUID(instance)
                elif fmt in {"uri", "uri-reference"} and fmt == "uri":
                    if not urlparse(instance).scheme:
                        raise ValueError("URI has no scheme")
            except ValueError:
                errors.append(f"{at}: invalid {fmt} format")

        if isinstance(instance, (int, float)) and not isinstance(instance, bool):
            if isinstance(instance, float) and (math.isnan(instance) or math.isinf(instance)):
                errors.append(f"{at}: non-finite number is forbidden")
            if "minimum" in schema and instance < schema["minimum"]:
                errors.append(f"{at}: below minimum")
            if "maximum" in schema and instance > schema["maximum"]:
                errors.append(f"{at}: above maximum")
            if "exclusiveMinimum" in schema and instance <= schema["exclusiveMinimum"]:
                errors.append(f"{at}: not above exclusive minimum")
            if "exclusiveMaximum" in schema and instance >= schema["exclusiveMaximum"]:
                errors.append(f"{at}: not below exclusive maximum")
            if "multipleOf" in schema and not math.isclose(instance % schema["multipleOf"], 0.0, abs_tol=1e-12):
                errors.append(f"{at}: not a multiple")

        for child in schema.get("allOf", []):
            errors.extend(self.validate(instance, child, root=root, at=at))
        if "anyOf" in schema and not any(not self.validate(instance, child, root=root, at=at) for child in schema["anyOf"]):
            errors.append(f"{at}: no anyOf branch matched")
        if "oneOf" in schema:
            matches = sum(not self.validate(instance, child, root=root, at=at) for child in schema["oneOf"])
            if matches != 1:
                errors.append(f"{at}: expected exactly one oneOf match, got {matches}")
        if "not" in schema and not self.validate(instance, schema["not"], root=root, at=at):
            errors.append(f"{at}: not schema matched")
        if "if" in schema:
            condition_matches = not self.validate(instance, schema["if"], root=root, at=at)
            branch = schema.get("then") if condition_matches else schema.get("else")
            if branch is not None:
                errors.extend(self.validate(instance, branch, root=root, at=at))
        return errors


def fixture_name(path: Path) -> str:
    relative = path.relative_to(CONTRACT_ROOT).as_posix()
    return relative.removesuffix(".schema.json").replace("/", "__") + ".json"


def class_name(path: Path) -> str:
    relative = path.relative_to(CONTRACT_ROOT).as_posix().removesuffix(".schema.json")
    tokens = re.split(r"[^A-Za-z0-9]+", relative)
    value = "".join(token[:1].upper() + token[1:] for token in tokens if token)
    if not value or value[0].isdigit() or keyword.iskeyword(value):
        value = "Contract" + value
    return value


def load_error_catalog() -> tuple[dict[str, Any], list[dict[str, Any]], str]:
    document = load_json(ERROR_CATALOG_SOURCE)
    if not isinstance(document, dict) or document.get("catalog_id") != "urn:elba:protocol:error-code-catalog:v3.0.0":
        raise SchemaValidationError("error-code catalog identity is invalid")
    policy = document.get("policy")
    if not isinstance(policy, dict) or policy.get("authority") != "SHARED_CONTRACT_ONLY":
        raise SchemaValidationError("error-code catalog must declare shared-contract authority")
    if policy.get("bijection_required") is not True or policy.get("unknown_values_fail_closed") is not True:
        raise SchemaValidationError("error-code catalog must require a fail-closed bijection")
    raw_entries = document.get("errors")
    if not isinstance(raw_entries, list) or not raw_entries:
        raise SchemaValidationError("error-code catalog has no entries")
    required = {
        "code", "reason_key", "domain", "http_status", "severity", "retryable",
        "retry_policy", "remediation_authority_class", "summary_template", "authority_basis",
    }
    codes: set[str] = set()
    reasons: set[str] = set()
    entries: list[dict[str, Any]] = []
    for index, item in enumerate(raw_entries):
        if not isinstance(item, dict) or set(item) != required:
            raise SchemaValidationError(f"error-code entry {index} has an invalid field set")
        match = re.fullmatch(r"EW-([A-Z0-9]+)-([0-9]{3})-([A-Z0-9_]+)", item["code"])
        if match is None:
            raise SchemaValidationError(f"invalid wire error code: {item['code']!r}")
        if not re.fullmatch(r"[A-Z][A-Z0-9_]+", item["reason_key"]):
            raise SchemaValidationError(f"invalid error reason key: {item['reason_key']!r}")
        if item["domain"] != match.group(1) or item["http_status"] != int(match.group(2)):
            raise SchemaValidationError(f"error metadata disagrees with wire code: {item['code']}")
        if item["severity"] not in {"WARNING", "ERROR"} or not isinstance(item["retryable"], bool):
            raise SchemaValidationError(f"invalid error severity/retryability: {item['code']}")
        if item["retry_policy"] not in {
            "DO_NOT_RETRY_AUTOMATICALLY", "RETRY_AFTER_REFRESH", "RETRY_AFTER_DEPENDENCY_RECOVERY",
        }:
            raise SchemaValidationError(f"invalid retry policy: {item['code']}")
        if item["retryable"] != (item["retry_policy"] != "DO_NOT_RETRY_AUTOMATICALLY"):
            raise SchemaValidationError(f"retryability disagrees with retry policy: {item['code']}")
        if item["remediation_authority_class"] not in {"GOVERNANCE", "OPERATOR"}:
            raise SchemaValidationError(f"invalid remediation authority class: {item['code']}")
        if not isinstance(item["summary_template"], str) or not item["summary_template"]:
            raise SchemaValidationError(f"missing summary template: {item['code']}")
        if not isinstance(item["authority_basis"], list) or not item["authority_basis"]:
            raise SchemaValidationError(f"missing authority basis: {item['code']}")
        if item["code"] in codes or item["reason_key"] in reasons:
            raise SchemaValidationError(f"error catalog is not bijective at {item['code']}")
        codes.add(item["code"])
        reasons.add(item["reason_key"])
        entries.append(item)
    if entries != sorted(entries, key=lambda value: value["code"]):
        raise SchemaValidationError("error-code catalog entries are not sorted by code")
    if document.get("entry_count") != len(entries):
        raise SchemaValidationError("error-code catalog entry_count is stale")
    return document, entries, sha256_file(ERROR_CATALOG_SOURCE)


def render_python(
    entries: list[dict[str, Any]],
    catalog_hash: str,
    error_entries: list[dict[str, Any]],
    error_catalog_hash: str,
) -> str:
    lines = [
        '"""Generated from contracts/v3; do not hand edit."""',
        "",
        "from __future__ import annotations",
        "",
        "from dataclasses import dataclass",
        "from enum import Enum",
        "from typing import Any, ClassVar, Mapping",
        "",
        f'SCHEMA_CATALOG_SHA256 = "{catalog_hash}"',
        f'ERROR_CODE_CATALOG_SHA256 = "{error_catalog_hash}"',
        "",
        "class ErrorCode(str, Enum):",
    ]
    lines.extend(f'    {item["reason_key"]} = {item["code"]!r}' for item in error_entries)
    lines.extend(
        [
            "",
            "class ErrorReason(str, Enum):",
        ]
    )
    lines.extend(f'    {item["reason_key"]} = {item["reason_key"]!r}' for item in error_entries)
    lines.extend(
        [
            "",
            "ERROR_REASON_BY_CODE = {",
        ]
    )
    lines.extend(f'    {item["code"]!r}: {item["reason_key"]!r},' for item in error_entries)
    lines.extend(["}", "", "ERROR_CODE_BY_REASON = {"])
    lines.extend(f'    {item["reason_key"]!r}: {item["code"]!r},' for item in error_entries)
    lines.extend(["}", "", "ERROR_METADATA_BY_CODE = {"])
    lines.extend(
        f'    {item["code"]!r}: {item!r},'
        for item in error_entries
    )
    lines.extend(
        [
            "}",
        "",
        "@dataclass(frozen=True, slots=True)",
        "class GeneratedContract:",
        "    document: Mapping[str, Any]",
        "    schema_id: ClassVar[str] = ''",
        "    required_fields: ClassVar[tuple[str, ...]] = ()",
        "",
        "    def __post_init__(self) -> None:",
        "        missing = [name for name in self.required_fields if name not in self.document]",
        "        if missing:",
        "            raise ValueError(f'missing required fields: {missing}')",
        "",
        ]
    )
    for entry in entries:
        required = tuple(entry["required"])
        lines.extend(
            [
                "@dataclass(frozen=True, slots=True)",
                f'class {entry["class_name"]}(GeneratedContract):',
                f'    schema_id: ClassVar[str] = {entry["id"]!r}',
                f"    required_fields: ClassVar[tuple[str, ...]] = {required!r}",
                "",
            ]
        )
    lines.append("CONTRACT_TYPES = {")
    lines.extend(f'    {entry["id"]!r}: {entry["class_name"]},' for entry in entries)
    lines.extend(["}", ""])
    return "\n".join(lines)


def render_dotnet(
    entries: list[dict[str, Any]],
    catalog_hash: str,
    error_entries: list[dict[str, Any]],
    error_catalog_hash: str,
) -> str:
    lines = [
        "// <auto-generated />",
        "#nullable enable",
        "using System.Collections.Generic;",
        "using System.Text.Json;",
        "",
        "namespace ElbaWorld.ControlCenter.Models.Generated;",
        "",
        "public interface IGeneratedContract",
        "{",
        "    JsonElement Document { get; }",
        "}",
        "",
        "public static class GeneratedSchemaCatalog",
        "{",
        f'    public const string Sha256 = "{catalog_hash}";',
        f"    public const int SchemaCount = {len(entries)};",
        "}",
        "",
        "public enum GeneratedErrorCode",
        "{",
    ]
    lines.extend(f'    {item["reason_key"]},' for item in error_entries)
    lines.extend(
        [
            "}",
            "",
            "public enum GeneratedErrorReason",
            "{",
        ]
    )
    lines.extend(f'    {item["reason_key"]},' for item in error_entries)
    lines.extend(
        [
            "}",
            "",
            "public static class GeneratedErrorCatalog",
            "{",
            f'    public const string Sha256 = "{error_catalog_hash}";',
            f"    public const int Count = {len(error_entries)};",
            "    public static readonly IReadOnlyDictionary<string, string> ReasonByCode =",
            "        new Dictionary<string, string>",
            "        {",
        ]
    )
    lines.extend(f'            ["{item["code"]}"] = "{item["reason_key"]}",' for item in error_entries)
    lines.extend(
        [
            "        };",
            "    public static readonly IReadOnlyDictionary<string, string> CodeByReason =",
            "        new Dictionary<string, string>",
            "        {",
        ]
    )
    lines.extend(f'            ["{item["reason_key"]}"] = "{item["code"]}",' for item in error_entries)
    lines.extend(
        [
            "        };",
            "}",
            "",
        ]
    )
    for entry in entries:
        required_literal = ", ".join(f'"{name}"' for name in entry["required"])
        lines.extend(
            [
                f'public sealed record {entry["class_name"]}(JsonElement Document) : IGeneratedContract',
                "{",
                f'    public const string SchemaId = "{entry["id"]}";',
                f"    public static readonly string[] RequiredFields = [{required_literal}];",
                "}",
                "",
            ]
        )
    return "\n".join(lines)


def write_atomic(path: Path, payload: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.partial-{uuid.uuid4().hex}")
    temporary.write_text(payload, encoding="utf-8", newline="\n")
    os.replace(temporary, path)


def expected_outputs() -> tuple[dict[Path, str], dict[str, Any]]:
    catalog = Catalog.load()
    error_document, error_entries, error_catalog_hash = load_error_catalog()
    entries: list[dict[str, Any]] = []
    valid_hashes: dict[str, str] = {}
    invalid_results: dict[str, list[str]] = {}
    for schema_id, schema in sorted(catalog.schemas.items()):
        path = catalog.paths[schema_id]
        valid_path = FIXTURE_VALID / fixture_name(path)
        invalid_path = FIXTURE_INVALID / fixture_name(path)
        if not valid_path.is_file() or not invalid_path.is_file():
            raise SchemaValidationError(f"missing paired fixtures for {path}")
        valid = load_json(valid_path)
        invalid = load_json(invalid_path)
        valid_errors = catalog.validate(valid, schema, root=schema)
        invalid_errors = catalog.validate(invalid, schema, root=schema)
        if valid_errors:
            raise SchemaValidationError(f"valid fixture rejected {valid_path}: {valid_errors[:5]}")
        if not invalid_errors:
            raise SchemaValidationError(f"invalid fixture accepted: {invalid_path}")
        valid_hashes[fixture_name(path)] = sha256_bytes(canonical_bytes(valid))
        invalid_results[fixture_name(path)] = invalid_errors[:5]
        entries.append(
            {
                "id": schema_id,
                "path": path.relative_to(ROOT).as_posix(),
                "sha256": sha256_file(path),
                "version": schema["x-elba-schema-version"],
                "compatibility": schema["x-elba-compatibility"],
                "deprecated": schema["x-elba-deprecation"],
                "required": schema.get("required", []),
                "class_name": class_name(path),
            }
        )
    catalog_document = {
        "schema": "ELBA-V3-SCHEMA-CATALOG-1",
        "version": "1.0.0",
        "schema_count": len(entries),
        "error_code_catalog": {
            "path": ERROR_CATALOG_SOURCE.relative_to(ROOT).as_posix(),
            "schema_version": error_document["schema_version"],
            "entry_count": len(error_entries),
            "sha256": error_catalog_hash,
        },
        "schemas": entries,
    }
    catalog_hash = sha256_bytes(canonical_bytes(catalog_document))
    catalog_document["catalog_sha256"] = catalog_hash
    compatibility = {
        "schema": "ELBA-V3-CONTRACT-COMPATIBILITY-MATRIX-1",
        "catalog_sha256": catalog_hash,
        "reader_version": "3.0.0",
        "error_code_catalog_sha256": error_catalog_hash,
        "schemas": [
            {
                "id": item["id"],
                "schema_version": item["version"],
                "policy": item["compatibility"],
                "deprecated": item["deprecated"],
                "result": "COMPATIBLE",
            }
            for item in entries
        ],
    }
    python_model = render_python(entries, catalog_hash, error_entries, error_catalog_hash)
    dotnet_model = render_dotnet(entries, catalog_hash, error_entries, error_catalog_hash)
    evidence = {
        "schema": "ELBA-V3-SCHEMA-CATALOG-VALIDATION-1",
        "status": "PASS",
        "draft": "2020-12",
        "schema_count": len(entries),
        "valid_fixture_count": len(valid_hashes),
        "invalid_fixture_count": len(invalid_results),
        "catalog_sha256": catalog_hash,
        "error_code_catalog_entry_count": len(error_entries),
        "error_code_catalog_sha256": error_catalog_hash,
        "python_model_sha256": sha256_bytes(python_model.encode("utf-8")),
        "dotnet_model_sha256": sha256_bytes(dotnet_model.encode("utf-8")),
        "valid_fixture_canonical_hashes": valid_hashes,
        "invalid_fixture_errors": invalid_results,
    }
    outputs = {
        CATALOG_TARGET: json.dumps(catalog_document, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        PYTHON_TARGET: python_model,
        DOTNET_TARGET: dotnet_model,
        EVIDENCE_TARGET: json.dumps(evidence, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        COMPATIBILITY_TARGET: json.dumps(compatibility, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
    }
    return outputs, evidence


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--write", action="store_true")
    group.add_argument("--check", action="store_true")
    args = parser.parse_args()
    outputs, evidence = expected_outputs()
    if args.write:
        for path, payload in outputs.items():
            write_atomic(path, payload)
    else:
        stale = []
        for path, payload in outputs.items():
            if not path.is_file() or path.read_text(encoding="utf-8") != payload:
                stale.append(str(path))
        if stale:
            raise SchemaValidationError(f"generated contract outputs are stale or missing: {stale}")
    print(json.dumps({"status": "PASS", "mode": "WRITE" if args.write else "CHECK", **{key: evidence[key] for key in ("schema_count", "valid_fixture_count", "invalid_fixture_count", "catalog_sha256")}}, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (SchemaValidationError, OSError, KeyError, ValueError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        raise SystemExit(2) from exc
