"""Small dependency-free JSON Schema 2020-12 validation surface used at boundaries."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable, Mapping

from .canonical_json import canonical_sha256


@dataclass(frozen=True)
class ContractViolation:
    path: str
    keyword: str
    message: str


class ContractValidationError(ValueError):
    def __init__(self, violations: Iterable[ContractViolation]):
        self.violations = tuple(violations)
        super().__init__("; ".join(f"{v.path}: {v.message}" for v in self.violations))


class SchemaRegistry:
    def __init__(self, root: str | Path):
        self.root = Path(root)
        self.by_id: dict[str, Mapping[str, Any]] = {}
        self.by_path: dict[Path, Mapping[str, Any]] = {}
        for path in sorted(self.root.rglob("*.schema.json")):
            schema = json.loads(path.read_text(encoding="utf-8"))
            self.by_path[path.relative_to(self.root)] = schema
            if "$id" in schema:
                if schema["$id"] in self.by_id:
                    raise ValueError(f"duplicate schema $id: {schema['$id']}")
                self.by_id[schema["$id"]] = schema

    def resolve(self, ref: str) -> Mapping[str, Any]:
        base, _, pointer = ref.partition("#")
        schema: Any = self.by_id.get(base)
        if schema is None:
            raise KeyError(f"unknown schema reference: {base}")
        if pointer:
            for token in pointer.lstrip("/").split("/"):
                schema = schema[token.replace("~1", "/").replace("~0", "~")]
        return schema

    def validate(self, schema: str | Mapping[str, Any], instance: Any) -> None:
        subject = self.resolve(schema) if isinstance(schema, str) else schema
        violations = list(self._walk(subject, instance, "$"))
        if violations:
            raise ContractValidationError(violations)

    def is_valid(self, schema: str | Mapping[str, Any], instance: Any) -> bool:
        try:
            self.validate(schema, instance)
            return True
        except ContractValidationError:
            return False

    def _walk(self, schema: Mapping[str, Any], value: Any, path: str):
        if "$ref" in schema:
            yield from self._walk(self.resolve(schema["$ref"]), value, path)
            return
        if "const" in schema and value != schema["const"]:
            yield ContractViolation(path, "const", "value differs from required constant")
        if "enum" in schema and value not in schema["enum"]:
            yield ContractViolation(path, "enum", "value is outside controlled vocabulary")
        for choice_key, require_count in (("oneOf", 1), ("anyOf", None)):
            if choice_key in schema:
                matches = sum(not list(self._walk(option, value, path)) for option in schema[choice_key])
                if (require_count == 1 and matches != 1) or (require_count is None and matches == 0):
                    yield ContractViolation(path, choice_key, f"matched {matches} alternatives")
                return
        for part in schema.get("allOf", []):
            yield from self._walk(part, value, path)
        types = schema.get("type")
        if types:
            accepted = [types] if isinstance(types, str) else types
            if not any(self._type_matches(kind, value) for kind in accepted):
                yield ContractViolation(path, "type", f"expected {accepted}, got {type(value).__name__}")
                return
        if isinstance(value, dict):
            required = schema.get("required", [])
            for key in required:
                if key not in value:
                    yield ContractViolation(path, "required", f"missing required property {key}")
            properties = schema.get("properties", {})
            for key, item in value.items():
                if key in properties:
                    yield from self._walk(properties[key], item, f"{path}/{key}")
                elif schema.get("additionalProperties") is False:
                    yield ContractViolation(f"{path}/{key}", "additionalProperties", "property not allowed")
        elif isinstance(value, list):
            if len(value) < schema.get("minItems", 0):
                yield ContractViolation(path, "minItems", "too few items")
            if "maxItems" in schema and len(value) > schema["maxItems"]:
                yield ContractViolation(path, "maxItems", "too many items")
            if schema.get("uniqueItems"):
                hashes = [canonical_sha256(item) for item in value]
                if len(hashes) != len(set(hashes)):
                    yield ContractViolation(path, "uniqueItems", "duplicate items")
            for index, item in enumerate(value):
                yield from self._walk(schema.get("items", {}), item, f"{path}/{index}")
        elif isinstance(value, str):
            if len(value) < schema.get("minLength", 0):
                yield ContractViolation(path, "minLength", "string too short")
            if "pattern" in schema and re.fullmatch(schema["pattern"], value) is None:
                yield ContractViolation(path, "pattern", "string does not match pattern")
            if schema.get("format") == "date-time":
                try:
                    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
                    if parsed.tzinfo is None:
                        raise ValueError
                except ValueError:
                    yield ContractViolation(path, "format", "date-time requires an offset")
        elif isinstance(value, (int, float)) and not isinstance(value, bool):
            if "minimum" in schema and value < schema["minimum"]:
                yield ContractViolation(path, "minimum", "number below minimum")
            if "maximum" in schema and value > schema["maximum"]:
                yield ContractViolation(path, "maximum", "number above maximum")

    @staticmethod
    def _type_matches(kind: str, value: Any) -> bool:
        return {
            "object": isinstance(value, dict),
            "array": isinstance(value, list),
            "string": isinstance(value, str),
            "integer": isinstance(value, int) and not isinstance(value, bool),
            "number": isinstance(value, (int, float)) and not isinstance(value, bool),
            "boolean": isinstance(value, bool),
            "null": value is None,
        }.get(kind, True)

    def catalog_entries(self) -> list[dict[str, Any]]:
        return [
            {"path": path.as_posix(), "$id": schema["$id"], "sha256": canonical_sha256(schema), "version": schema.get("x-elba-schema-version")}
            for path, schema in sorted(self.by_path.items(), key=lambda pair: pair[0].as_posix())
        ]
