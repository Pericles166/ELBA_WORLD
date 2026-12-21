"""Exact WP01 contract validation helpers for the control boundary.

The control service never maintains a private wire shape.  Documents entering
or leaving a governed boundary are validated against the immutable schema
catalog in ``contracts/v3`` and references use the shared runtime ``TypedRef``.
"""

from __future__ import annotations

import hashlib
import json
import os
import stat
from functools import lru_cache
from pathlib import Path, PurePosixPath
from typing import Any, Mapping

from elba_world_runtime.canonical_json import canonical_sha256
from elba_world_runtime.contracts import ContractValidationError, SchemaRegistry
from elba_world_runtime.identity import TypedRef

from .protocol.errors import ControlError, ErrorDescriptor


_REQUIRED_CONTRACT_FILES = (
    "schema_catalog.json",
    "identity/typed-ref.schema.json",
    "protocol/client-hello.schema.json",
    "protocol/server-hello.schema.json",
    "protocol/request.schema.json",
    "protocol/response.schema.json",
)


def _absolute(path: Path) -> Path:
    return Path(os.path.abspath(os.fspath(path)))


def _is_reparse(path: Path) -> bool:
    metadata = os.lstat(path)
    return stat.S_ISLNK(metadata.st_mode) or bool(
        getattr(metadata, "st_file_attributes", 0)
        & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x0400)
    )


def _discover_contract_root(module_file: Path) -> Path:
    module = _absolute(module_file)
    candidates: dict[str, Path] = {}
    for parent_index in (2, 3):
        if parent_index >= len(module.parents):
            continue
        candidate = _absolute(module.parents[parent_index] / "contracts" / "v3")
        if all((candidate / PurePosixPath(relative)).is_file() for relative in _REQUIRED_CONTRACT_FILES):
            candidates[os.path.normcase(os.fspath(candidate))] = candidate
    if len(candidates) != 1:
        raise RuntimeError("exactly one source or packaged V3 contract root is required")
    return next(iter(candidates.values()))


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _catalog_relative(value: Any) -> PurePosixPath:
    if not isinstance(value, str) or not value.startswith("contracts/v3/") or "\\" in value:
        raise RuntimeError("schema catalog path is not an exact V3 relative path")
    raw_relative = value.removeprefix("contracts/v3/")
    relative = PurePosixPath(raw_relative)
    if (
        relative.is_absolute()
        or not relative.parts
        or relative.as_posix() != raw_relative
        or any(part in {"", ".", ".."} or ":" in part for part in relative.parts)
    ):
        raise RuntimeError("schema catalog path escapes the V3 contract root")
    return relative


def _member_path(root: Path, relative: PurePosixPath) -> Path:
    boundary = _absolute(root)
    target = _absolute(boundary.joinpath(*relative.parts))
    try:
        target.relative_to(boundary)
    except ValueError as exc:
        raise RuntimeError("schema catalog path escapes the V3 contract root") from exc
    return target


def _reject_reparse_tree(root: Path) -> None:
    pending = [root]
    while pending:
        directory = pending.pop()
        if _is_reparse(directory):
            raise RuntimeError("V3 contract root contains a reparse point")
        with os.scandir(directory) as entries:
            for entry in entries:
                path = Path(entry.path)
                if _is_reparse(path):
                    raise RuntimeError("V3 contract root contains a reparse point")
                if entry.is_dir(follow_symlinks=False):
                    pending.append(path)


def _validate_contract_root(root: Path) -> None:
    root = _absolute(root)
    _reject_reparse_tree(root)
    catalog_path = root / "schema_catalog.json"
    try:
        document = json.loads(catalog_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise RuntimeError("V3 schema catalog is unreadable") from exc
    if not isinstance(document, dict) or set(document) != {
        "catalog_sha256", "error_code_catalog", "schema", "schema_count", "schemas", "version"
    }:
        raise RuntimeError("V3 schema catalog shape is invalid")
    expected_catalog_hash = document.get("catalog_sha256")
    unsigned = {key: value for key, value in document.items() if key != "catalog_sha256"}
    if not isinstance(expected_catalog_hash, str) or canonical_sha256(unsigned) != expected_catalog_hash:
        raise RuntimeError("V3 schema catalog self-hash is invalid")
    rows = document.get("schemas")
    schema_count = document.get("schema_count")
    if not isinstance(rows, list) or type(schema_count) is not int or schema_count != len(rows):
        raise RuntimeError("V3 schema catalog count is invalid")

    expected_paths: set[str] = set()
    expected_ids: set[str] = set()
    for row in rows:
        if not isinstance(row, dict) or set(row) != {
            "class_name", "compatibility", "deprecated", "id", "path", "required", "sha256", "version"
        }:
            raise RuntimeError("V3 schema catalog row shape is invalid")
        relative = _catalog_relative(row.get("path"))
        relative_text = relative.as_posix()
        if relative_text in expected_paths:
            raise RuntimeError("V3 schema catalog contains a duplicate path")
        schema_id = row.get("id")
        if not isinstance(schema_id, str) or not schema_id or schema_id in expected_ids:
            raise RuntimeError("V3 schema catalog member identity is invalid")
        target = _member_path(root, relative)
        if not target.is_file() or _sha256_file(target) != row.get("sha256"):
            raise RuntimeError("V3 schema catalog member hash is invalid")
        try:
            schema = json.loads(target.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise RuntimeError("V3 schema catalog member is unreadable") from exc
        if not isinstance(schema, dict) or schema.get("$id") != schema_id:
            raise RuntimeError("V3 schema catalog member identity is invalid")
        expected_paths.add(relative_text)
        expected_ids.add(schema_id)
    actual_paths = {
        path.relative_to(root).as_posix()
        for path in root.rglob("*.schema.json")
        if path.is_file()
    }
    if actual_paths != expected_paths:
        raise RuntimeError("V3 schema catalog member closure is invalid")

    error_row = document.get("error_code_catalog")
    if not isinstance(error_row, dict) or set(error_row) != {"entry_count", "path", "schema_version", "sha256"}:
        raise RuntimeError("V3 error catalog binding is invalid")
    error_relative = _catalog_relative(error_row.get("path"))
    if error_relative != PurePosixPath("protocol/error-code-catalog.json"):
        raise RuntimeError("V3 error catalog binding is invalid")
    error_path = _member_path(root, error_relative)
    if not error_path.is_file() or _sha256_file(error_path) != error_row.get("sha256"):
        raise RuntimeError("V3 error catalog hash is invalid")
    try:
        error_document = json.loads(error_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise RuntimeError("V3 error catalog is unreadable") from exc
    errors = error_document.get("errors") if isinstance(error_document, dict) else None
    error_count = error_row.get("entry_count")
    document_error_count = error_document.get("entry_count") if isinstance(error_document, dict) else None
    error_version = error_row.get("schema_version")
    if (
        not isinstance(errors, list)
        or type(error_count) is not int
        or type(document_error_count) is not int
        or error_count != document_error_count
        or error_count != len(errors)
        or not isinstance(error_version, str)
        or not error_version
        or error_document.get("schema_version") != error_version
    ):
        raise RuntimeError("V3 error catalog semantic binding is invalid")


CONTRACT_ROOT = _discover_contract_root(Path(__file__))
COMMAND_ENVELOPE_SCHEMA = "https://schemas.elba.world/v3/operation/command-envelope.schema.json"
COMMAND_RESULT_SCHEMA = "https://schemas.elba.world/v3/operation/command-result.schema.json"
TYPED_REF_SCHEMA = "https://schemas.elba.world/v3/identity/typed-ref.schema.json"
PROPOSAL_ENVELOPE_SCHEMA = "https://schemas.elba.world/v3/proposal/proposal-envelope.schema.json"
REQUEST_SCHEMA = "https://schemas.elba.world/v3/protocol/request.schema.json"
RESPONSE_SCHEMA = "https://schemas.elba.world/v3/protocol/response.schema.json"
CLIENT_HELLO_SCHEMA = "https://schemas.elba.world/v3/protocol/client-hello.schema.json"
SERVER_HELLO_SCHEMA = "https://schemas.elba.world/v3/protocol/server-hello.schema.json"


@lru_cache(maxsize=1)
def registry() -> SchemaRegistry:
    _validate_contract_root(CONTRACT_ROOT)
    return SchemaRegistry(CONTRACT_ROOT)


def validate_document(
    schema_id: str,
    value: Any,
    *,
    code: str = "EW-PROTO-400-PAYLOAD_INVALID",
    reason_key: str = "PAYLOAD_INVALID",
    summary: str = "Payload does not conform to the canonical V3 contract.",
) -> None:
    try:
        registry().validate(schema_id, value)
    except (ContractValidationError, KeyError, TypeError, ValueError) as exc:
        violations = []
        if isinstance(exc, ContractValidationError):
            violations = [
                {"path": item.path, "keyword": item.keyword, "message": item.message}
                for item in exc.violations
            ]
        raise ControlError(
            ErrorDescriptor(code, reason_key, summary, details={"schema_id": schema_id, "violations": violations})
        ) from exc


def typed_ref(value: Mapping[str, Any], *, field: str = "reference") -> TypedRef:
    if not isinstance(value, Mapping):
        raise ControlError(
            ErrorDescriptor(
                "EW-INTEGRITY-422-REFERENCE_BROKEN",
                "REFERENCE_BROKEN",
                f"{field} must be a canonical TypedRef.",
            )
        )
    document = dict(value)
    try:
        registry().validate(TYPED_REF_SCHEMA, document)
        return TypedRef(**document)
    except (ContractValidationError, TypeError, ValueError) as exc:
        raise ControlError(
            ErrorDescriptor(
                "EW-INTEGRITY-422-REFERENCE_BROKEN",
                "REFERENCE_BROKEN",
                f"{field} is not an exact canonical TypedRef.",
            )
        ) from exc


def typed_ref_document(value: TypedRef | Mapping[str, Any]) -> dict[str, Any]:
    document = value.to_dict() if isinstance(value, TypedRef) else dict(value)
    typed_ref(document)
    return document


def require_object_ref(value: Mapping[str, Any], *, field: str) -> TypedRef:
    reference = typed_ref(value, field=field)
    if reference.ref_type != "object" or not reference.object_id or not reference.revision_id:
        raise ControlError(
            ErrorDescriptor(
                "EW-INTEGRITY-422-REFERENCE_BROKEN",
                "REFERENCE_BROKEN",
                f"{field} must be an object TypedRef with exact revision and content hash.",
            )
        )
    return reference
