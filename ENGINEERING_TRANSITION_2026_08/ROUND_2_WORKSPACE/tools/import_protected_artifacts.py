"""Verify and import hash-bound protected artifacts without mutating their sources.

The copied payloads are deliberately placed under ``runtime/scratch`` (ignored by
Git).  Only compact provenance manifests are written to tracked directories.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any

from workspace_guard import (
    BoundaryViolation,
    WORKSPACE_ROOT,
    io_path,
    require_protected_source,
    require_workspace_destination,
    safe_relative_member,
)


TOOL_VERSION = "1.0.0"
SUBJECT_SET = WORKSPACE_ROOT / "migrations" / "import-manifests" / "import-subjects.json"
MANIFEST_DIR = WORKSPACE_ROOT / "migrations" / "import-manifests"
SUMMARY_PATH = WORKSPACE_ROOT / "evidence" / "imports" / "import-summary.json"
SCRATCH_ROOT = WORKSPACE_ROOT / "runtime" / "scratch" / "protected-imports"


class ImportFailure(RuntimeError):
    """Raised when a protected artifact cannot be verified exactly."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with io_path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical_sha256(value: Any) -> str:
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ImportFailure(f"cannot parse JSON {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ImportFailure(f"expected JSON object: {path}")
    return value


def git_head() -> str:
    result = subprocess.run(
        ["git", "-c", f"safe.directory={WORKSPACE_ROOT.as_posix()}", "rev-parse", "HEAD"],
        cwd=WORKSPACE_ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def verify_file(subject: dict[str, Any], source_root: Path) -> dict[str, Any]:
    source = require_protected_source(source_root / str(subject["path"]))
    if not source.is_file() or source.is_symlink():
        raise ImportFailure(f"expected regular, non-symlink file: {source}")
    actual_sha = sha256_file(source)
    expected_sha = str(subject.get("sha256", "")).lower()
    if actual_sha != expected_sha:
        raise ImportFailure(
            f"SHA-256 mismatch for {subject['id']}: expected {expected_sha}, got {actual_sha}"
        )
    return {
        "source": source,
        "content_sha256": actual_sha,
        "bytes": source.stat().st_size,
        "files": [
            {
                "path": source.name,
                "bytes": source.stat().st_size,
                "sha256": actual_sha,
            }
        ],
        "manifest": None,
    }


def verify_manifest_directory(
    subject: dict[str, Any], source_root: Path
) -> dict[str, Any]:
    source = require_protected_source(source_root / str(subject["path"]))
    if not source.is_dir() or source.is_symlink():
        raise ImportFailure(f"expected regular, non-symlink directory: {source}")

    manifest_name = str(subject.get("manifest", ""))
    manifest_path = safe_relative_member(source, manifest_name)
    if not manifest_path.is_file() or manifest_path.is_symlink():
        raise ImportFailure(f"invalid inventory manifest: {manifest_path}")
    manifest_sha = sha256_file(manifest_path)
    expected_manifest_sha = subject.get("manifest_sha256")
    if expected_manifest_sha and manifest_sha != str(expected_manifest_sha).lower():
        raise ImportFailure(
            f"manifest SHA-256 mismatch for {subject['id']}: "
            f"expected {expected_manifest_sha}, got {manifest_sha}"
        )

    inventory = load_json(manifest_path)
    members = inventory.get("files")
    if not isinstance(members, list):
        raise ImportFailure(f"inventory has no files list: {manifest_path}")
    expected_count = int(subject["member_count"])
    declared_count = inventory.get("file_count")
    if len(members) != expected_count or declared_count != expected_count:
        raise ImportFailure(
            f"member count mismatch for {subject['id']}: subject={expected_count}, "
            f"manifest={declared_count}, records={len(members)}"
        )

    verified: list[dict[str, Any]] = []
    normalized_paths: set[str] = set()
    for record in members:
        if not isinstance(record, dict):
            raise ImportFailure(f"non-object inventory record in {manifest_path}")
        member_name = str(record.get("path", "")).replace("\\", "/")
        normalized = member_name.casefold()
        if normalized in normalized_paths:
            raise ImportFailure(f"duplicate normalized member path: {member_name}")
        normalized_paths.add(normalized)
        member = safe_relative_member(source, member_name)
        if not member.is_file() or member.is_symlink():
            raise ImportFailure(f"inventory member is not a regular file: {member_name}")
        actual_bytes = member.stat().st_size
        actual_sha = sha256_file(member)
        expected_bytes = record.get("bytes")
        expected_sha = str(record.get("sha256", "")).lower()
        if expected_bytes != actual_bytes or expected_sha != actual_sha:
            raise ImportFailure(
                f"inventory mismatch for {subject['id']}:{member_name}: "
                f"expected bytes/SHA {expected_bytes}/{expected_sha}, "
                f"got {actual_bytes}/{actual_sha}"
            )
        verified.append(
            {"path": member_name, "bytes": actual_bytes, "sha256": actual_sha}
        )

    verified.sort(key=lambda item: item["path"].casefold())
    content_descriptor = {
        "manifest": {
            "path": manifest_name,
            "bytes": manifest_path.stat().st_size,
            "sha256": manifest_sha,
        },
        "files": verified,
    }
    return {
        "source": source,
        "content_sha256": canonical_sha256(content_descriptor),
        "bytes": manifest_path.stat().st_size + sum(item["bytes"] for item in verified),
        "files": verified,
        "manifest": content_descriptor["manifest"],
    }


def _is_reparse_point(value: os.stat_result) -> bool:
    attributes = getattr(value, "st_file_attributes", 0)
    marker = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
    return bool(attributes & marker)


def _copy_tree_inventory(destination: Path) -> tuple[set[str], set[str]]:
    """Inventory one cache tree without following links or reparse points."""

    root = io_path(destination)
    try:
        root_stat = os.lstat(root)
    except OSError as exc:
        raise ImportFailure(f"copied cache root is unavailable: {destination}") from exc
    if not stat.S_ISDIR(root_stat.st_mode) or _is_reparse_point(root_stat):
        raise ImportFailure(f"copied cache root is not a regular directory: {destination}")

    files: set[str] = set()
    directories: set[str] = set()
    pending: list[tuple[Path, PurePosixPath]] = [(root, PurePosixPath())]
    while pending:
        current, prefix = pending.pop()
        try:
            entries = sorted(os.scandir(current), key=lambda item: item.name.casefold())
        except OSError as exc:
            raise ImportFailure(f"cannot inventory copied cache: {destination}") from exc
        for entry in entries:
            relative = prefix / entry.name
            relative_text = relative.as_posix()
            try:
                entry_stat = entry.stat(follow_symlinks=False)
            except OSError as exc:
                raise ImportFailure(
                    f"cannot stat copied cache member: {relative_text}"
                ) from exc
            if entry.is_symlink() or _is_reparse_point(entry_stat):
                raise ImportFailure(
                    f"copied cache contains a link or reparse point: {relative_text}"
                )
            if stat.S_ISDIR(entry_stat.st_mode):
                directories.add(relative_text)
                pending.append((Path(entry.path), relative))
            elif stat.S_ISREG(entry_stat.st_mode):
                files.add(relative_text)
            else:
                raise ImportFailure(
                    f"copied cache contains a non-regular member: {relative_text}"
                )
    return files, directories


def _expected_copy_records(
    verified: dict[str, Any], kind: str
) -> tuple[dict[str, dict[str, Any]], set[str]]:
    records: list[dict[str, Any]]
    if kind == "file":
        records = list(verified["files"])
    elif kind == "manifest_directory":
        records = [verified["manifest"], *verified["files"]]
    else:
        raise ImportFailure(f"unsupported copy kind: {kind!r}")

    expected: dict[str, dict[str, Any]] = {}
    normalized: set[str] = set()
    directories: set[str] = set()
    for record in records:
        path = str(record.get("path", "")).replace("\\", "/")
        pure = PurePosixPath(path)
        if not path or pure.is_absolute() or ".." in pure.parts or ":" in path:
            raise ImportFailure(f"invalid copied cache member path: {path!r}")
        folded = path.casefold()
        if folded in normalized:
            raise ImportFailure(f"duplicate normalized copied cache member: {path}")
        normalized.add(folded)
        expected[path] = record
        parent = pure.parent
        while parent != PurePosixPath():
            directories.add(parent.as_posix())
            parent = parent.parent
    return expected, directories


def validate_copy(destination: Path, verified: dict[str, Any], kind: str) -> None:
    expected, expected_directories = _expected_copy_records(verified, kind)
    observed, observed_directories = _copy_tree_inventory(destination)
    if observed != set(expected) or observed_directories != expected_directories:
        raise ImportFailure(
            "copied cache closure mismatch; failed verification: "
            f"missing_files={sorted(set(expected) - observed)}, "
            f"extra_files={sorted(observed - set(expected))}, "
            f"missing_directories={sorted(expected_directories - observed_directories)}, "
            f"extra_directories={sorted(observed_directories - expected_directories)}"
        )
    for relative, record in expected.items():
        copied = destination / Path(relative)
        if (
            not io_path(copied).is_file()
            or io_path(copied).stat().st_size != record["bytes"]
            or sha256_file(copied) != record["sha256"]
        ):
            raise ImportFailure(f"copied inventory member failed verification: {copied}")


def copy_verified(subject: dict[str, Any], verified: dict[str, Any]) -> Path:
    destination = require_workspace_destination(
        SCRATCH_ROOT / str(subject["id"]) / verified["content_sha256"]
    )
    if io_path(destination).exists():
        validate_copy(destination, verified, str(subject["kind"]))
        return destination

    io_path(destination.parent).mkdir(parents=True, exist_ok=True)
    # Keep the staging path short: Windows may reject a source filename when a
    # 64-character content directory is further extended by a temporary suffix.
    temporary = require_workspace_destination(SCRATCH_ROOT / f".partial-{uuid.uuid4().hex}")
    io_path(temporary).mkdir(parents=False, exist_ok=False)
    try:
        source: Path = verified["source"]
        if subject["kind"] == "file":
            shutil.copy2(io_path(source), io_path(temporary / source.name))
        else:
            manifest_record = verified["manifest"]
            target_manifest = temporary / manifest_record["path"]
            io_path(target_manifest.parent).mkdir(parents=True, exist_ok=True)
            shutil.copy2(
                io_path(source / manifest_record["path"]), io_path(target_manifest)
            )
            for record in verified["files"]:
                target = temporary / Path(record["path"])
                io_path(target.parent).mkdir(parents=True, exist_ok=True)
                shutil.copy2(io_path(source / Path(record["path"])), io_path(target))
        validate_copy(temporary, verified, str(subject["kind"]))
        os.replace(io_path(temporary), io_path(destination))
        validate_copy(destination, verified, str(subject["kind"]))
    finally:
        if io_path(temporary).exists():
            shutil.rmtree(io_path(temporary))
    return destination


def _tracked_import_state(paths: list[Path]) -> dict[str, Any]:
    files = [
        {
            "path": path.relative_to(WORKSPACE_ROOT).as_posix(),
            "bytes": path.stat().st_size,
            "sha256": sha256_file(path),
        }
        for path in paths
    ]
    state = {"files": files, "file_count": len(files)}
    return {**state, "content_root_sha256": canonical_sha256(state)}


def _require_record_binding(
    *,
    subject: dict[str, Any],
    record: dict[str, Any],
    verified: dict[str, Any],
    subject_set_sha256: str,
    license_default: Any,
) -> Path:
    subject_id = str(subject["id"])
    kind = str(subject["kind"])
    required_keys = {
        "schema",
        "version",
        "subject_id",
        "kind",
        "role",
        "source",
        "source_relative",
        "content_sha256",
        "bytes",
        "manifest",
        "files",
        "canonical_state_sha256",
        "license",
        "provenance",
        "copy",
    }
    if set(record) != required_keys:
        raise ImportFailure(f"tracked import record shape mismatch: {subject_id}")
    expected_values = {
        "schema": "ELBA-V3-IMPORTED-DEPENDENCY-RECORD-1",
        "version": "1.0.0",
        "subject_id": subject_id,
        "kind": kind,
        "role": subject["role"],
        "source_relative": str(subject["path"]).replace("\\", "/"),
        "content_sha256": verified["content_sha256"],
        "bytes": verified["bytes"],
        "manifest": verified["manifest"],
        "files": verified["files"],
        "canonical_state_sha256": subject.get("canonical_state_sha256"),
        "license": license_default,
    }
    for field, expected in expected_values.items():
        if record.get(field) != expected:
            raise ImportFailure(
                f"tracked import record differs from protected source: {subject_id}:{field}"
            )
    try:
        recorded_source = Path(str(record["source"])).resolve(strict=True)
    except OSError as exc:
        raise ImportFailure(f"tracked import source is unavailable: {subject_id}") from exc
    if os.path.normcase(str(recorded_source)) != os.path.normcase(str(verified["source"])):
        raise ImportFailure(f"tracked import source path mismatch: {subject_id}")

    provenance = record.get("provenance")
    if not isinstance(provenance, dict) or set(provenance) != {
        "subject_set",
        "subject_set_sha256",
        "round1_authority",
        "workspace_git_commit",
        "import_tool",
        "verified_at_utc",
    }:
        raise ImportFailure(f"tracked import provenance shape mismatch: {subject_id}")
    if (
        provenance.get("subject_set")
        != SUBJECT_SET.relative_to(WORKSPACE_ROOT).as_posix()
        or provenance.get("subject_set_sha256") != subject_set_sha256
        or not provenance.get("round1_authority")
        or not provenance.get("workspace_git_commit")
        or not provenance.get("import_tool")
        or not provenance.get("verified_at_utc")
    ):
        raise ImportFailure(f"tracked import provenance binding mismatch: {subject_id}")

    expected_destination = require_workspace_destination(
        SCRATCH_ROOT / subject_id / str(verified["content_sha256"])
    )
    expected_relative = expected_destination.relative_to(WORKSPACE_ROOT).as_posix()
    if record.get("copy") != {
        "performed": True,
        "destination": expected_relative,
        "tracked": False,
    }:
        raise ImportFailure(f"tracked import copy binding mismatch: {subject_id}")
    return expected_destination


def _require_summary_binding(
    configuration: dict[str, Any], records: list[dict[str, Any]], subject_set_sha256: str
) -> dict[str, Any]:
    summary = load_json(SUMMARY_PATH)
    if set(summary) != {
        "schema",
        "version",
        "status",
        "generated_at_utc",
        "subject_set_sha256",
        "workspace_git_commit",
        "subject_count",
        "subjects",
    }:
        raise ImportFailure("tracked import summary shape mismatch")
    expected_subjects = [
        {
            "id": record["subject_id"],
            "kind": record["kind"],
            "content_sha256": record["content_sha256"],
            "bytes": record["bytes"],
            "record": f"migrations/import-manifests/{record['subject_id']}.json",
            "copy_destination": record["copy"]["destination"],
        }
        for record in records
    ]
    if (
        summary.get("schema") != "ELBA-V3-PROTECTED-IMPORT-SUMMARY-1"
        or summary.get("version") != "1.0.0"
        or summary.get("status") != "VERIFIED_AND_COPIED"
        or summary.get("subject_set_sha256") != subject_set_sha256
        or summary.get("subject_count") != len(configuration["subjects"])
        or summary.get("subjects") != expected_subjects
        or not summary.get("generated_at_utc")
        or not summary.get("workspace_git_commit")
    ):
        raise ImportFailure("tracked import summary binding mismatch")
    return summary


def rehydrate_tracked_copies() -> dict[str, Any]:
    """Rebuild ignored import copies from protected bytes without rewriting records."""

    configuration = load_json(SUBJECT_SET)
    subjects = configuration.get("subjects")
    if not isinstance(subjects, list) or not subjects:
        raise ImportFailure("tracked import subject set is empty or malformed")
    subject_ids = [str(subject.get("id", "")) for subject in subjects]
    if any(not subject_id for subject_id in subject_ids) or len(
        {value.casefold() for value in subject_ids}
    ) != len(subject_ids):
        raise ImportFailure("tracked import subject identities are empty or duplicated")

    expected_record_names = {"import-subjects.json"} | {
        f"{subject_id}.json" for subject_id in subject_ids
    }
    observed_record_names = {path.name for path in MANIFEST_DIR.glob("*.json")}
    if observed_record_names != expected_record_names:
        raise ImportFailure(
            "tracked import record closure mismatch: "
            f"missing={sorted(expected_record_names - observed_record_names)}, "
            f"extra={sorted(observed_record_names - expected_record_names)}"
        )

    record_paths = [MANIFEST_DIR / f"{subject_id}.json" for subject_id in subject_ids]
    tracked_paths = [SUBJECT_SET, *record_paths, SUMMARY_PATH]
    tracked_before = _tracked_import_state(tracked_paths)
    subject_set_sha = sha256_file(SUBJECT_SET)
    source_root = Path(str(configuration["source_root"])).resolve(strict=True)
    license_default = configuration["license_default"]
    records: list[dict[str, Any]] = []
    entries: list[dict[str, Any]] = []
    copied_count = 0
    existing_count = 0

    for subject, record_path in zip(subjects, record_paths, strict=True):
        kind = subject.get("kind")
        if kind == "file":
            verified = verify_file(subject, source_root)
        elif kind == "manifest_directory":
            verified = verify_manifest_directory(subject, source_root)
        else:
            raise ImportFailure(f"unsupported subject kind: {kind!r}")
        record = load_json(record_path)
        destination = _require_record_binding(
            subject=subject,
            record=record,
            verified=verified,
            subject_set_sha256=subject_set_sha,
            license_default=license_default,
        )
        existed = io_path(destination).exists()
        copied_destination = copy_verified(subject, verified)
        if copied_destination != destination:
            raise ImportFailure(f"rehydrated destination identity mismatch: {subject['id']}")
        validate_copy(destination, verified, str(kind))
        copied_count += int(not existed)
        existing_count += int(existed)
        records.append(record)
        entries.append(
            {
                "subject_id": subject["id"],
                "kind": kind,
                "content_sha256": verified["content_sha256"],
                "member_count": len(verified["files"]),
                "record_sha256": sha256_file(record_path),
                "copy_destination": destination.relative_to(WORKSPACE_ROOT).as_posix(),
                "copy_action": "VERIFIED_EXISTING" if existed else "REHYDRATED",
            }
        )

    _require_summary_binding(configuration, records, subject_set_sha)
    tracked_after = _tracked_import_state(tracked_paths)
    if tracked_after != tracked_before:
        raise ImportFailure("rehydration changed tracked import records or summary")
    body = {
        "schema": "ELBA-V3-WP17-PROTECTED-IMPORT-REHYDRATION-1",
        "status": "PASS_EXACT_TRACKED_RECORD_REHYDRATION",
        "official": False,
        "authority_effect": "NONE",
        "tracked_records_rewritten": False,
        "subject_set_sha256": subject_set_sha,
        "tracked_import_state_sha256": tracked_after["content_root_sha256"],
        "subject_count": len(entries),
        "rehydrated_count": copied_count,
        "verified_existing_count": existing_count,
        "entries": entries,
    }
    return {**body, "receipt_sha256": canonical_sha256(body)}


def write_json(path: Path, value: Any) -> None:
    require_workspace_destination(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.partial-{uuid.uuid4().hex}")
    temporary.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    os.replace(temporary, path)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--copy",
        action="store_true",
        help="copy verified payloads into ignored runtime/scratch storage",
    )
    mode.add_argument(
        "--rehydrate",
        action="store_true",
        help=(
            "rebuild or verify ignored copies against the existing tracked records "
            "without rewriting any tracked import manifest or evidence"
        ),
    )
    args = parser.parse_args()

    if args.rehydrate:
        print(json.dumps(rehydrate_tracked_copies(), ensure_ascii=False, indent=2, sort_keys=True))
        return 0

    subject_set_sha = sha256_file(SUBJECT_SET)
    configuration = load_json(SUBJECT_SET)
    source_root = Path(str(configuration["source_root"])).resolve(strict=True)
    license_default = configuration["license_default"]
    imported_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    head = git_head()
    results: list[dict[str, Any]] = []

    for subject in configuration.get("subjects", []):
        kind = subject.get("kind")
        if kind == "file":
            verified = verify_file(subject, source_root)
        elif kind == "manifest_directory":
            verified = verify_manifest_directory(subject, source_root)
        else:
            raise ImportFailure(f"unsupported subject kind: {kind!r}")

        destination = copy_verified(subject, verified) if args.copy else None
        source: Path = verified["source"]
        result = {
            "schema": "ELBA-V3-IMPORTED-DEPENDENCY-RECORD-1",
            "version": "1.0.0",
            "subject_id": subject["id"],
            "kind": kind,
            "role": subject["role"],
            "source": str(source),
            "source_relative": str(subject["path"]).replace("\\", "/"),
            "content_sha256": verified["content_sha256"],
            "bytes": verified["bytes"],
            "manifest": verified["manifest"],
            "files": verified["files"],
            "canonical_state_sha256": subject.get("canonical_state_sha256"),
            "license": license_default,
            "provenance": {
                "subject_set": str(SUBJECT_SET.relative_to(WORKSPACE_ROOT)).replace("\\", "/"),
                "subject_set_sha256": subject_set_sha,
                "round1_authority": [
                    "../ROUND_1/ELBA_WORLD_V3_FINAL_ENGINEERING_SPECIFICATION_v1.0.md",
                    "../ROUND_1/ELBA_WORLD_V3_ROUND2_IMPLEMENTATION_BLUEPRINT_v1.0.md",
                    "../ROUND_1/ELBA_WORLD_ROUND1_ENGINEERING_HANDOFF_v1.0.md",
                ],
                "workspace_git_commit": head,
                "import_tool": f"tools/import_protected_artifacts.py@{TOOL_VERSION}",
                "verified_at_utc": imported_at,
            },
            "copy": {
                "performed": bool(args.copy),
                "destination": (
                    str(destination.relative_to(WORKSPACE_ROOT)).replace("\\", "/")
                    if destination
                    else None
                ),
                "tracked": False,
            },
        }
        write_json(MANIFEST_DIR / f"{subject['id']}.json", result)
        results.append(result)
        print(f"VERIFIED {subject['id']} {verified['content_sha256']}")

    summary = {
        "schema": "ELBA-V3-PROTECTED-IMPORT-SUMMARY-1",
        "version": "1.0.0",
        "status": "VERIFIED_AND_COPIED" if args.copy else "VERIFIED_ONLY",
        "generated_at_utc": imported_at,
        "subject_set_sha256": subject_set_sha,
        "workspace_git_commit": head,
        "subject_count": len(results),
        "subjects": [
            {
                "id": item["subject_id"],
                "kind": item["kind"],
                "content_sha256": item["content_sha256"],
                "bytes": item["bytes"],
                "record": f"migrations/import-manifests/{item['subject_id']}.json",
                "copy_destination": item["copy"]["destination"],
            }
            for item in results
        ],
    }
    write_json(SUMMARY_PATH, summary)
    print(f"PASS: {len(results)} protected import subjects verified")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (BoundaryViolation, ImportFailure, KeyError, OSError, subprocess.CalledProcessError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
