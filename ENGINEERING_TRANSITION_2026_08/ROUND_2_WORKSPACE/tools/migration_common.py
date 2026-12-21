"""Shared fail-closed helpers for nonofficial Round-2 migration tooling."""

from __future__ import annotations

import hashlib
import json
import os
import uuid
from pathlib import Path
from typing import Any

from workspace_guard import (
    BoundaryViolation,
    WORKSPACE_ROOT,
    io_path,
    is_within,
    require_workspace_destination,
)


IMPORT_RECORDS = WORKSPACE_ROOT / "migrations" / "import-manifests"
SCRATCH_ROOT = WORKSPACE_ROOT / "runtime" / "scratch"


class MigrationFailure(RuntimeError):
    """Raised before a migration can consume or emit an unbound subject."""


def sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with io_path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")


def canonical_sha256(value: Any) -> str:
    return sha256_bytes(canonical_bytes(value))


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise MigrationFailure(f"cannot read JSON {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise MigrationFailure(f"expected JSON object: {path}")
    return value


def require_nonofficial_output(path: Path) -> Path:
    try:
        destination = require_workspace_destination(path)
    except BoundaryViolation as exc:
        raise MigrationFailure(str(exc)) from exc
    if not is_within(destination, SCRATCH_ROOT):
        raise MigrationFailure(
            f"migration output must remain under ignored runtime/scratch: {destination}"
        )
    forbidden = {"official_runs", "official_tranches", "canonicalreleases", "actual", "canon"}
    tokens = {part.casefold() for part in destination.parts}
    if tokens & forbidden:
        raise MigrationFailure(f"official/Canon/Actual-looking output path rejected: {destination}")
    return destination


def import_record(subject_id: str) -> dict[str, Any]:
    record_path = IMPORT_RECORDS / f"{subject_id}.json"
    record = load_json(record_path)
    if record.get("subject_id") != subject_id:
        raise MigrationFailure(f"import subject identity mismatch: {record_path}")
    if not record.get("copy", {}).get("performed"):
        raise MigrationFailure(f"protected subject has no verified scratch copy: {subject_id}")
    return record


def imported_file(subject_id: str) -> tuple[Path, dict[str, Any]]:
    record = import_record(subject_id)
    if record.get("kind") != "file" or len(record.get("files", [])) != 1:
        raise MigrationFailure(f"subject is not a single file: {subject_id}")
    destination = WORKSPACE_ROOT / record["copy"]["destination"]
    payload = destination / record["files"][0]["path"]
    physical = io_path(payload)
    if not physical.is_file():
        raise MigrationFailure(f"verified scratch payload missing: {payload}")
    actual = sha256_file(payload)
    if actual != record["content_sha256"]:
        raise MigrationFailure(f"verified scratch payload drift: {subject_id}")
    return physical, record


def imported_directory(subject_id: str) -> tuple[Path, dict[str, Any]]:
    record = import_record(subject_id)
    if record.get("kind") != "manifest_directory":
        raise MigrationFailure(f"subject is not an inventory directory: {subject_id}")
    destination = WORKSPACE_ROOT / record["copy"]["destination"]
    physical_destination = io_path(destination)
    if not physical_destination.is_dir():
        raise MigrationFailure(f"verified scratch directory missing: {destination}")
    for member in record["files"]:
        path = physical_destination / Path(member["path"])
        if (
            not path.is_file()
            or path.stat().st_size != member["bytes"]
            or sha256_file(path) != member["sha256"]
        ):
            raise MigrationFailure(f"verified scratch directory drift: {subject_id}:{member['path']}")
    return physical_destination, record


def write_json_atomic(path: Path, value: Any) -> str:
    destination = require_nonofficial_output(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    temporary = destination.with_name(f".{destination.name}.partial-{uuid.uuid4().hex}")
    temporary.write_text(payload, encoding="utf-8", newline="\n")
    os.replace(temporary, destination)
    return sha256_file(destination)


def deterministic_id(kind: str, *bindings: str) -> str:
    digest = sha256_bytes(canonical_bytes({"kind": kind, "bindings": list(bindings)}))
    return f"urn:elba:v3:{kind}:{digest}"
