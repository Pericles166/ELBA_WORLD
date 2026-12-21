"""Build and verify the authority-safe ELBA WORLD V3 WP19 release candidate.

The tool is intentionally unable to activate, qualify, publish, run an official
simulation, replace Actual, or advance Canon.  It freezes a committed source
subject, consumes the exact annotated WP18 predecessor and nonofficial
acceptance evidence, and writes compact release evidence only beneath
``evidence/release``.  Binary packages and clean-checkout products remain in
``runtime/scratch``.

The evidence index and release manifest use a layered binding.  The release
manifest binds a canonical projection of every evidence artifact except itself
and ``evidence/EVIDENCE_INDEX.json``.  The final evidence index then includes
the release manifest, and the annotated final acceptance tag is the outer
binding for both.  No document attempts to contain its own hash.
"""

from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import io
import json
import os
import platform
import re
import shutil
import stat
import struct
import subprocess
import sys
import tomllib
import uuid
import zipfile
from collections.abc import Iterable, Mapping, Sequence
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).absolute().parents[1]
WP18_TAG = "round2/wp18-conformance-complete"
WP18_SUBJECT = "test(conformance): complete architecture and qualification evidence"
WP18_TAG_OBJECT = "df8875b4768b6e636e74cb49862cc41548771ffe"
WP18_COMMIT = "aeafe085262de3b0f3b2009132847a21f04a1c78"
WP18_TREE = "d9229e87f6cdfa5bd999394fb4c3441ec12d0019"
WP18_GENERATION_COMMIT = "518ca31a8333e45e7ffd7f9c364ec5d114ede190"
WP18_GENERATION_TREE = "855633987d5942298cdfcf67ecfc0d19c3a9e9f5"
FINAL_TAG = "round2/v3-complete-implementation-candidate"
FINAL_SUBJECT = "chore(release): freeze complete V3 implementation candidate"
RELEASE_ROOT = ROOT / "evidence" / "release"
SCRATCH_ROOT = ROOT / "runtime" / "scratch"
EVIDENCE_INDEX = ROOT / "evidence" / "EVIDENCE_INDEX.json"

RELEASE_OUTPUTS: Mapping[str, str] = {
    "activation_gate_matrix": "evidence/release/ELBA_WORLD_V3_ACTIVATION_GATE_MATRIX.json",
    "claim_register": "evidence/release/ELBA_WORLD_V3_CLAIM_REGISTER.json",
    "clean_build_receipt": "evidence/release/ELBA_WORLD_V3_CLEAN_BUILD_RECEIPT.json",
    "control_center_component_manifest": "evidence/release/ELBA_WORLD_V3_CONTROL_CENTER_COMPONENT_MANIFEST.json",
    "limitations_register": "evidence/release/ELBA_WORLD_V3_LIMITATIONS_REGISTER.json",
    "migration_dry_run_receipt": "evidence/release/ELBA_WORLD_V3_MIGRATION_DRY_RUN_RECEIPT.json",
    "migration_package_manifest": "evidence/release/ELBA_WORLD_V3_MIGRATION_PACKAGE_MANIFEST.json",
    "package_manifest": "evidence/release/ELBA_WORLD_V3_PACKAGE_MANIFEST.json",
    "release_candidate_manifest": "evidence/release/ELBA_WORLD_V3_RELEASE_CANDIDATE_MANIFEST.json",
    "rollback_package_manifest": "evidence/release/ELBA_WORLD_V3_ROLLBACK_PACKAGE_MANIFEST.json",
    "rollback_rehearsal": "evidence/release/ELBA_WORLD_V3_ROLLBACK_REHEARSAL.json",
    "runtime_manifest": "evidence/release/ELBA_WORLD_V3_RUNTIME_MANIFEST.json",
    "sbom": "evidence/release/ELBA_WORLD_V3_SBOM.spdx.json",
    "source_manifest": "evidence/release/ELBA_WORLD_V3_SOURCE_MANIFEST.json",
    "ungranted_authority_list": "evidence/release/ELBA_WORLD_V3_UNGRANTED_AUTHORITY_LIST.json",
}

WP18_FIXED_OUTPUTS: Mapping[str, str] = {
    "activation_gate_matrix": RELEASE_OUTPUTS["activation_gate_matrix"],
    "clean_build_receipt": RELEASE_OUTPUTS["clean_build_receipt"],
    "release_candidate_manifest": RELEASE_OUTPUTS["release_candidate_manifest"],
    "rollback_rehearsal": RELEASE_OUTPUTS["rollback_rehearsal"],
    "sbom": RELEASE_OUTPUTS["sbom"],
}

SOURCE_SCOPES: tuple[str, ...] = (
    ".editorconfig",
    ".gitattributes",
    ".gitignore",
    "Directory.Build.props",
    "Directory.Packages.props",
    "README.md",
    "WORKSPACE_POLICY.md",
    "contracts/v3",
    "global.json",
    "migrations",
    "packaging/windows",
    "pyproject.toml",
    "release",
    "src/dotnet/ElbaWorld.ControlCenter",
    "src/python",
    "tests/python",
    "tools",
    "uv.lock",
)

CONFIGURATION_PATHS = frozenset(
    {
        "Directory.Build.props",
        "Directory.Packages.props",
        "WORKSPACE_POLICY.md",
        "global.json",
        "pyproject.toml",
    }
)
DEPENDENCY_NAMES = frozenset(
    {
        "uv.lock",
        "pyproject.toml",
        "global.json",
        "Directory.Build.props",
        "Directory.Packages.props",
        "packages.lock.json",
    }
)
HANDOFF_MIGRATION_TOOL_NAMES = frozenset(
    {
        "generate_legacy_preflight_evidence.py",
        "migrate_ehs_v1_to_v3.py",
        "migrate_europe1890_hws35_to_v3.py",
    }
)
MIGRATION_TOOL_NAMES = HANDOFF_MIGRATION_TOOL_NAMES | frozenset(
    {
        "generate_legacy_mappings.py",
        "migration_common.py",
        "rehearse_migration.py",
        "validate_migration_roundtrip.py",
    }
)
PROCEDURE_PATHS: tuple[str, ...] = (
    "release/procedures/RELEASE_CANDIDATE_ACCEPTANCE.md",
    "release/procedures/SIDE_BY_SIDE_INSTALL.md",
    "release/procedures/UNINSTALL.md",
    "release/procedures/ROLLBACK.md",
)
REGISTER_PATHS: Mapping[str, str] = {
    "claim_register": "release/registers/ELBA_WORLD_V3_CLAIM_REGISTER.json",
    "limitations_register": "release/registers/ELBA_WORLD_V3_LIMITATIONS_REGISTER.json",
    "ungranted_authority_list": "release/registers/ELBA_WORLD_V3_UNGRANTED_AUTHORITY_LIST.json",
}
WP18_INPUT_PATHS: Mapping[str, str] = {
    "architecture_conformance": "evidence/conformance/architecture-conformance-index.json",
    "qualification_index": "evidence/qualification-candidates/qualification-candidate-index.json",
    "qualification_subject_manifest": "evidence/qualification-candidates/qualification-subject-manifest.json",
    "qualification_invalidation_graph": "evidence/qualification-candidates/qualification-invalidation-graph.json",
    "reproducibility": "evidence/reproducibility/wp18-conformance-reproducibility.json",
    "wp17_summary": "evidence/tests/nonofficial-e2e-summary.json",
}
WP18_REQUIRED_FIXED_PATHS = frozenset(WP18_INPUT_PATHS.values())
EXPECTED_HANDOFF_ROOTS = frozenset(
    {
        "configuration_root",
        "contract_root",
        "dependency_root",
        "dotnet_test_root",
        "environment_root",
        "gui_root",
        "migration_root",
        "model_root",
        "python_test_root",
        "source_root",
        "validated_input_evidence_root",
    }
)
WP19_ALLOWED_GUI_SUCCESSOR_PATHS = frozenset(
    {
        "packaging/windows/build_installer.ps1",
        "packaging/windows/corehost_trace_projection.ps1",
        "packaging/windows/test_installer_security.ps1",
        "packaging/windows/verify_installer.ps1",
    }
)
WP19_EXPECTED_GUI_SUCCESSOR_STATUS = {
    "packaging/windows/build_installer.ps1": "M",
    "packaging/windows/corehost_trace_projection.ps1": "A",
    "packaging/windows/test_installer_security.ps1": "M",
    "packaging/windows/verify_installer.ps1": "M",
}
WP18_ALLOWED_CRLF_CHECKOUT_PROJECTION_PATHS = frozenset(
    {
        ".gitattributes",
        ".gitignore",
        "src/dotnet/ElbaWorld.ControlCenter/src/ElbaWorld.ControlCenter/app.manifest",
        "uv.lock",
    }
)
RELEASE_ADMISSION_SURFACES: Mapping[str, str] = {
    "configuration": "configuration",
    "contract": "contracts",
    "dependency": "dependencies",
    "model": "models",
    "source": "complete_source",
}
HEX64 = re.compile(r"^[0-9a-f]{64}$")
HEX40 = re.compile(r"^[0-9a-f]{40}$")
BUILD_BACKEND = {
    "name": "setuptools",
    "version": "70.2.0",
    "sha256": "b8b8060bb426838fbe942479c90296ce976249451118ef566a5a0b7d8b78fb05",
    "url": "https://files.pythonhosted.org/packages/42/54/2a8ecfcc9a714a6fbf86559a4b0f50b126a4ac4269ea8134f2c75c3e73de/setuptools-70.2.0-py3-none-any.whl",
}


class ReleaseError(RuntimeError):
    """The WP19 candidate cannot be produced without weakening a boundary."""


def sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")


def canonical_sha256(value: Any) -> str:
    return sha256_bytes(canonical_bytes(value))


def pretty_json_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ReleaseError(f"cannot read JSON {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ReleaseError(f"expected JSON object: {path}")
    return value


def load_json_artifact(path: Path, root: Path) -> tuple[dict[str, Any], dict[str, Any], bytes]:
    path = require_within(path, root, must_exist=True)
    payload = path.read_bytes()
    try:
        value = json.loads(payload.decode("utf-8-sig"))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise ReleaseError(f"cannot read JSON {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ReleaseError(f"expected JSON object: {path}")
    return (
        value,
        {
            "path": relative(path, root),
            "sha256": sha256_bytes(payload),
            "size": len(payload),
        },
        payload,
    )


def _norm(path: Path) -> str:
    return os.path.normcase(os.path.abspath(os.fspath(path)))


def is_within(path: Path, root: Path) -> bool:
    try:
        return os.path.commonpath((_norm(path), _norm(root))) == _norm(root)
    except ValueError:
        return False


def _reject_reparse_chain(path: Path, boundary: Path) -> None:
    reparse = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x0400)
    candidate = Path(os.path.abspath(os.fspath(path)))
    root = Path(os.path.abspath(os.fspath(boundary)))
    if not is_within(candidate, root):
        raise ReleaseError(f"path escapes boundary: {candidate}")
    cursor = candidate if os.path.lexists(candidate) else candidate.parent
    while is_within(cursor, root):
        if os.path.lexists(cursor):
            info = os.lstat(cursor)
            attributes = getattr(info, "st_file_attributes", 0)
            if stat.S_ISLNK(info.st_mode) or attributes & reparse:
                raise ReleaseError(f"symlink or reparse path prohibited: {cursor}")
        if _norm(cursor) == _norm(root):
            break
        parent = cursor.parent
        if parent == cursor:
            break
        cursor = parent


def require_within(path: Path, boundary: Path, *, must_exist: bool = False) -> Path:
    candidate = Path(os.path.abspath(os.fspath(path)))
    root = Path(os.path.abspath(os.fspath(boundary)))
    if not is_within(candidate, root) or _norm(candidate) == _norm(root):
        raise ReleaseError(f"path must be strictly beneath {root}: {candidate}")
    _reject_reparse_chain(candidate, root)
    if must_exist and not candidate.exists():
        raise ReleaseError(f"required path is absent: {candidate}")
    return candidate


def relative(path: Path, root: Path = ROOT) -> str:
    candidate = Path(os.path.abspath(os.fspath(path)))
    if not is_within(candidate, root):
        raise ReleaseError(f"cannot represent external path in release evidence: {candidate}")
    return Path(os.path.relpath(candidate, root)).as_posix()


def _git(root: Path, *arguments: str, binary: bool = False) -> bytes | str:
    result = subprocess.run(
        ["git", "-c", f"safe.directory={root.as_posix()}", *arguments],
        cwd=root,
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        detail = result.stderr.decode("utf-8", "replace").strip()
        raise ReleaseError(f"git command failed ({' '.join(arguments)}): {detail}")
    return result.stdout if binary else result.stdout.decode("utf-8", "strict").strip()


def _git_success(root: Path, *arguments: str) -> bool:
    result = subprocess.run(
        ["git", "-c", f"safe.directory={root.as_posix()}", *arguments],
        cwd=root,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    return result.returncode == 0


def verify_subject_chain(root: Path, source_commit: str | None = None) -> dict[str, Any]:
    branch = str(_git(root, "branch", "--show-current"))
    if branch != "engineering/v3-complete-implementation":
        raise ReleaseError(f"unexpected implementation branch: {branch}")
    tag_type = str(_git(root, "cat-file", "-t", WP18_TAG))
    if tag_type != "tag":
        raise ReleaseError(f"WP18 predecessor is absent or not annotated: {WP18_TAG}")
    tag_object = str(_git(root, "rev-parse", WP18_TAG))
    wp18_commit = str(_git(root, "rev-parse", f"{WP18_TAG}^{{commit}}"))
    wp18_tree = str(_git(root, "rev-parse", f"{wp18_commit}^{{tree}}"))
    wp18_subject = str(_git(root, "show", "-s", "--format=%s", wp18_commit))
    if wp18_subject != WP18_SUBJECT:
        raise ReleaseError(f"WP18 predecessor subject mismatch: {wp18_subject!r}")
    if (tag_object, wp18_commit, wp18_tree) != (WP18_TAG_OBJECT, WP18_COMMIT, WP18_TREE):
        raise ReleaseError("WP18 annotated predecessor exact object binding mismatch")
    selected_commit = source_commit or str(_git(root, "rev-parse", "HEAD"))
    selected_commit = str(_git(root, "rev-parse", f"{selected_commit}^{{commit}}"))
    selected_tree = str(_git(root, "rev-parse", f"{selected_commit}^{{tree}}"))
    selected_timestamp_raw = str(_git(root, "show", "-s", "--format=%cI", selected_commit))
    try:
        selected_timestamp = datetime.fromisoformat(selected_timestamp_raw).astimezone(
            timezone.utc
        ).strftime("%Y-%m-%dT%H:%M:%SZ")
    except ValueError as exc:
        raise ReleaseError("release source commit timestamp is malformed") from exc
    head_commit = str(_git(root, "rev-parse", "HEAD"))
    if selected_commit != head_commit and not _git_success(
        root,
        "diff",
        "--quiet",
        selected_commit,
        head_commit,
        "--",
        *SOURCE_SCOPES,
    ):
        raise ReleaseError("current HEAD has source-surface changes after the selected commit")
    if not _git_success(root, "merge-base", "--is-ancestor", wp18_commit, selected_commit):
        raise ReleaseError("WP18 predecessor is not an ancestor of the release source commit")
    if not all(HEX40.fullmatch(value) for value in (tag_object, wp18_commit, wp18_tree, selected_commit, selected_tree)):
        raise ReleaseError("Git subject identities are malformed")
    return {
        "branch": branch,
        "predecessor": {
            "tag": WP18_TAG,
            "tag_object": tag_object,
            "tag_type": "annotated",
            "commit": wp18_commit,
            "tree": wp18_tree,
            "commit_subject": wp18_subject,
        },
        "source": {
            "commit": selected_commit,
            "commit_timestamp": selected_timestamp,
            "tree": selected_tree,
        },
    }


def _parse_ls_tree(payload: bytes) -> list[tuple[str, str, str, str]]:
    records: list[tuple[str, str, str, str]] = []
    for raw in payload.split(b"\0"):
        if not raw:
            continue
        try:
            header, path = raw.split(b"\t", 1)
            mode, kind, object_id = header.decode("ascii").split(" ", 2)
            relative_path = path.decode("utf-8", "strict").replace("\\", "/")
        except (ValueError, UnicodeError) as exc:
            raise ReleaseError("invalid git ls-tree record") from exc
        records.append((mode, kind, object_id, relative_path))
    return records


def _commit_tree(
    root: Path,
    commit: str,
    scopes: Sequence[str] = (),
) -> dict[str, tuple[str, str]]:
    arguments = ["ls-tree", "-r", "-z", commit]
    if scopes:
        arguments.extend(["--", *scopes])
    payload = _git(root, *arguments, binary=True)
    assert isinstance(payload, bytes)
    entries: dict[str, tuple[str, str]] = {}
    for mode, kind, object_id, path_text in _parse_ls_tree(payload):
        if path_text in entries:
            raise ReleaseError(f"duplicate committed path: {path_text}")
        if mode == "120000" or kind != "blob":
            raise ReleaseError(f"non-regular committed member prohibited: {path_text}")
        entries[path_text] = (mode, object_id)
    return entries


def _commit_blob(
    root: Path,
    tree: Mapping[str, tuple[str, str]],
    path_text: str,
    label: str,
) -> tuple[str, bytes]:
    entry = tree.get(path_text)
    if entry is None:
        raise ReleaseError(f"{label} is absent from its exact commit: {path_text}")
    _, object_id = entry
    payload = _git(root, "cat-file", "blob", object_id, binary=True)
    assert isinstance(payload, bytes)
    return object_id, payload


def committed_source_rows(root: Path, commit: str) -> list[dict[str, Any]]:
    status = str(
        _git(
            root,
            "status",
            "--porcelain=v1",
            "--untracked-files=all",
            "--",
            *SOURCE_SCOPES,
        )
    )
    if status:
        raise ReleaseError(f"release source surface is not committed and clean: {status}")
    index_flags = _git(
        root,
        "ls-files",
        "-v",
        "-z",
        "--",
        *SOURCE_SCOPES,
        binary=True,
    )
    assert isinstance(index_flags, bytes)
    flagged = [
        item.decode("utf-8", "strict")
        for item in index_flags.split(b"\0")
        if item and not item.startswith(b"H ")
    ]
    if flagged:
        raise ReleaseError(
            "release source surface contains non-normal index flags: "
            + "; ".join(flagged)
        )
    payload = _git(root, "ls-tree", "-r", "-z", commit, "--", *SOURCE_SCOPES, binary=True)
    assert isinstance(payload, bytes)
    parsed = _parse_ls_tree(payload)
    if not parsed:
        raise ReleaseError("release source manifest is empty")
    rows: list[dict[str, Any]] = []
    previous: str | None = None
    for mode, kind, object_id, path_text in sorted(parsed, key=lambda item: item[3]):
        if kind != "blob" or mode == "120000":
            raise ReleaseError(f"non-regular committed source member prohibited: {path_text}")
        if previous is not None and path_text <= previous:
            raise ReleaseError("release source paths are not unique and ordinal")
        previous = path_text
        path = root / Path(path_text)
        if not path.is_file():
            raise ReleaseError(f"committed release source is absent: {path_text}")
        _reject_reparse_chain(path, root)
        committed = _git(root, "cat-file", "blob", object_id, binary=True)
        assert isinstance(committed, bytes)
        rows.append(
            {
                "git_blob": object_id,
                "path": path_text,
                "sha256": sha256_bytes(committed),
                "size": len(committed),
            }
        )
    return rows


def committed_pre_wp19_evidence(
    root: Path,
    source_commit: str,
    wp18_commit: str,
) -> dict[str, Any]:
    """Freeze all pre-WP19 evidence, not merely the six handoff documents."""

    if not _git_success(root, "diff", "--quiet", wp18_commit, source_commit, "--", "evidence"):
        raise ReleaseError("pre-WP19 evidence changed after the annotated WP18 checkpoint")
    payload = _git(root, "ls-tree", "-r", "-z", source_commit, "--", "evidence", binary=True)
    assert isinstance(payload, bytes)
    rows: list[dict[str, Any]] = []
    for mode, kind, object_id, path_text in sorted(
        _parse_ls_tree(payload), key=lambda item: item[3]
    ):
        if path_text == "evidence/EVIDENCE_INDEX.json":
            continue
        if path_text.startswith("evidence/release/"):
            raise ReleaseError("release evidence already exists in the selected source commit")
        if mode == "120000" or kind != "blob":
            raise ReleaseError(f"non-regular pre-WP19 evidence member: {path_text}")
        committed = _git(root, "cat-file", "blob", object_id, binary=True)
        assert isinstance(committed, bytes)
        rows.append(
            {
                "git_blob": object_id,
                "path": path_text,
                "sha256": sha256_bytes(committed),
                "size": len(committed),
            }
        )
    status_payload = _git(
        root,
        "status",
        "--porcelain=v1",
        "--untracked-files=all",
        "--",
        "evidence",
        binary=True,
    )
    assert isinstance(status_payload, bytes)
    try:
        status = status_payload.decode("utf-8", "strict")
    except UnicodeError as exc:
        raise ReleaseError("working evidence status contains an invalid path") from exc
    disallowed_status: list[str] = []
    for line in status.splitlines():
        path_text = line[3:].replace("\\", "/") if len(line) >= 4 else ""
        if path_text == "evidence/EVIDENCE_INDEX.json" or path_text.startswith(
            "evidence/release/"
        ):
            continue
        disallowed_status.append(line)
    if disallowed_status:
        raise ReleaseError(
            "working pre-WP19 evidence has non-release drift: "
            + "; ".join(disallowed_status)
        )
    index_flags = _git(
        root,
        "ls-files",
        "-v",
        "-z",
        "--",
        "evidence",
        binary=True,
    )
    assert isinstance(index_flags, bytes)
    flags_by_path: dict[str, str] = {}
    for item in index_flags.split(b"\0"):
        if not item:
            continue
        try:
            decoded = item.decode("utf-8", "strict")
        except UnicodeError as exc:
            raise ReleaseError("evidence index flags contain an invalid path") from exc
        if len(decoded) < 3 or decoded[1] != " ":
            raise ReleaseError("evidence index flags are malformed")
        flags_by_path[decoded[2:].replace("\\", "/")] = decoded[0]
    expected_path_set = {str(row["path"]) for row in rows}
    abnormal = sorted(
        path_text
        for path_text in expected_path_set
        if flags_by_path.get(path_text) != "H"
    )
    if abnormal:
        raise ReleaseError(
            "pre-WP19 evidence contains non-normal index flags: " + "; ".join(abnormal)
        )
    current_paths: list[Path] = []
    for path in (root / "evidence").rglob("*"):
        if not path.is_file():
            continue
        path_text = relative(path, root)
        if path_text == "evidence/EVIDENCE_INDEX.json" or path_text.startswith(
            "evidence/release/"
        ):
            continue
        current_paths.append(path)
    current_path_set = {relative(path, root) for path in current_paths}
    if current_path_set != expected_path_set:
        raise ReleaseError("working pre-WP19 evidence path set differs from the selected committed baseline")
    for path in current_paths:
        _reject_reparse_chain(path, root)
    return binding("urn:elba:v3:release-root:pre-wp19-evidence", rows)


def member_root(rows: Sequence[Mapping[str, Any]]) -> str:
    projection = [
        {"path": str(row["path"]), "sha256": str(row["sha256"])}
        for row in rows
    ]
    return canonical_sha256(projection)


def binding(binding_id: str, rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    ordered = [
        dict(row)
        for row in sorted(rows, key=lambda item: str(item["path"]).casefold())
    ]
    if not ordered:
        raise ReleaseError(f"empty release binding surface: {binding_id}")
    return {
        "artifact_count": len(ordered),
        "artifact_manifest": ordered,
        "binding_id": binding_id,
        "root_algorithm": "RFC8785_SHA256_OF_ORDERED_PATH_SHA256_RECORDS",
        "root_sha256": member_root(ordered),
    }


def source_surfaces(rows: Sequence[Mapping[str, Any]]) -> dict[str, dict[str, Any]]:
    def select(predicate: Any) -> list[dict[str, Any]]:
        return [dict(row) for row in rows if predicate(str(row["path"]))]

    contracts = select(lambda path: path.startswith("contracts/v3/"))
    models = select(
        lambda path: path == "contracts/v3/schema_catalog.json"
        or path.startswith("src/python/elba_world_runtime/resources/global_world_v1/")
        or path.startswith("src/dotnet/ElbaWorld.ControlCenter/src/ElbaWorld.ControlCenter/Models/")
    )
    configuration = select(lambda path: path in CONFIGURATION_PATHS)
    dependencies = select(
        lambda path: Path(path).name in DEPENDENCY_NAMES
        and (path == Path(path).name or path.startswith("src/dotnet/"))
    )
    dependencies_handoff = list(dependencies)
    dependencies.extend(select(lambda path: path == "release/build-constraints.txt"))
    gui = select(
        lambda path: path.startswith("src/dotnet/ElbaWorld.ControlCenter/")
        or path.startswith("packaging/windows/")
    )
    migration_handoff = select(
        lambda path: path.startswith("migrations/")
        or (path.startswith("tools/") and Path(path).name in HANDOFF_MIGRATION_TOOL_NAMES)
    )
    migration = select(
        lambda path: path.startswith("migrations/")
        or (path.startswith("tools/") and Path(path).name in MIGRATION_TOOL_NAMES)
    )
    tests = select(lambda path: path.startswith("tests/python/") or "/tests/" in path)
    procedures = select(lambda path: path in PROCEDURE_PATHS or path.startswith("release/registers/"))
    surfaces = {
        "complete_source": binding("urn:elba:v3:release-root:complete-source", rows),
        "configuration": binding("urn:elba:v3:release-root:configuration", configuration),
        "contracts": binding("urn:elba:v3:release-root:contracts", contracts),
        "dependencies": binding("urn:elba:v3:release-root:dependencies", dependencies),
        "dependencies_handoff": binding(
            "urn:elba:v3:release-input-root:dependencies", dependencies_handoff
        ),
        "gui": binding("urn:elba:v3:release-root:gui", gui),
        "migration_handoff": binding(
            "urn:elba:v3:release-input-root:migration", migration_handoff
        ),
        "migration": binding("urn:elba:v3:release-root:migration", migration),
        "models": binding("urn:elba:v3:release-root:models", models),
        "procedures_and_registers": binding(
            "urn:elba:v3:release-root:procedures-and-registers", procedures
        ),
        "tests": binding("urn:elba:v3:release-root:tests", tests),
    }
    return surfaces


def _artifact_row(path: Path, *, root: Path = ROOT) -> dict[str, Any]:
    if not path.is_file():
        raise ReleaseError(f"required artifact is absent: {path}")
    _reject_reparse_chain(path, root)
    return {
        "path": relative(path, root),
        "sha256": sha256_file(path),
        "size": path.stat().st_size,
    }


def _assert_artifact_identity(root: Path, record: Mapping[str, Any], label: str) -> None:
    path_text = record.get("path")
    if not isinstance(path_text, str):
        raise ReleaseError(f"{label} has no relative path identity")
    if _artifact_row(root / path_text, root=root) != {
        "path": path_text,
        "sha256": record.get("sha256"),
        "size": record.get("size"),
    }:
        raise ReleaseError(f"{label} drifted after validation")


def _validate_binding_document(document: Mapping[str, Any], name: str) -> None:
    count = document.get("artifact_count")
    root_hash = document.get("root_sha256")
    if not isinstance(count, int) or count <= 0 or not HEX64.fullmatch(str(root_hash)):
        raise ReleaseError(f"WP18 handoff binding is malformed: {name}")
    manifest = document.get("artifact_manifest")
    if manifest is not None:
        if not isinstance(manifest, list) or len(manifest) != count:
            raise ReleaseError(f"WP18 handoff manifest count mismatch: {name}")
        paths = [item.get("path") for item in manifest if isinstance(item, dict)]
        if len(paths) != len(manifest) or len(set(paths)) != len(paths):
            raise ReleaseError(f"WP18 handoff manifest paths are invalid: {name}")
        if member_root(manifest) != root_hash:
            raise ReleaseError(f"WP18 handoff root does not match its manifest: {name}")


def load_wp18_inputs(root: Path, subject: Mapping[str, Any]) -> dict[str, Any]:
    artifacts: dict[str, dict[str, Any]] = {}
    documents: dict[str, dict[str, Any]] = {}
    wp18_commit = str(subject["predecessor"]["commit"])
    if not _git_success(
        root,
        "diff",
        "--quiet",
        wp18_commit,
        str(subject["source"]["commit"]),
        "--",
        *WP18_INPUT_PATHS.values(),
    ):
        raise ReleaseError("WP18 handoff documents changed after the annotated checkpoint")
    wp18_tree = _commit_tree(root, wp18_commit, tuple(WP18_INPUT_PATHS.values()))
    for name, relative_path in WP18_INPUT_PATHS.items():
        _, committed = _commit_blob(
            root, wp18_tree, relative_path, "WP18 handoff document"
        )
        try:
            document = json.loads(committed.decode("utf-8-sig"))
        except (UnicodeError, json.JSONDecodeError) as exc:
            raise ReleaseError(f"WP18 input JSON is invalid: {relative_path}") from exc
        if not isinstance(document, dict):
            raise ReleaseError(f"WP18 input is not a JSON object: {relative_path}")
        documents[name] = document
        artifacts[name] = {
            "path": relative_path,
            "sha256": sha256_bytes(committed),
            "size": len(committed),
        }

    architecture = documents["architecture_conformance"]
    qualification = documents["qualification_index"]
    if architecture.get("schema") != "ELBA-V3-WP18-ARCHITECTURE-CONFORMANCE-INDEX-1":
        raise ReleaseError("WP18 architecture-conformance schema is invalid")
    if architecture.get("status") != "PASS_NONOFFICIAL_ARCHITECTURE_CONFORMANCE":
        raise ReleaseError("WP18 architecture conformance is not PASS")
    gate = architecture.get("authority_gate")
    if not isinstance(gate, dict) or any(
        gate.get(key) is not False
        for key in ("deployment_ready", "qualification_performed", "signed_release_candidate_available")
    ):
        raise ReleaseError("WP18 authority gate contains an unauthorized positive state")
    if gate.get("activation") != "NOT_AUTHORIZED_IN_CURRENT_ROUND":
        raise ReleaseError("WP18 A0 activation state is not fail-closed")
    if qualification.get("candidate_only") is not True:
        raise ReleaseError("WP18 qualification index is not candidate-only")
    handoff = qualification.get("wp19_release_handoff")
    if not isinstance(handoff, dict):
        raise ReleaseError("WP18 qualification index has no WP19 handoff")
    if handoff.get("schema") != "ELBA-V3-WP18-TO-WP19-RELEASE-HANDOFF-1":
        raise ReleaseError("WP18-to-WP19 handoff schema is invalid")
    checkpoint = handoff.get("wp18_expected_checkpoint")
    if checkpoint != {
        "commit_subject": WP18_SUBJECT,
        "tag": WP18_TAG,
        "tag_type": "annotated",
    }:
        raise ReleaseError("WP18 handoff checkpoint contract is inexact")
    expected_outputs = handoff.get("expected_wp19_outputs")
    if not isinstance(expected_outputs, dict) or {
        name: record.get("path") if isinstance(record, dict) else None
        for name, record in expected_outputs.items()
    } != dict(WP18_FIXED_OUTPUTS):
        raise ReleaseError("WP18 handoff output paths are inexact")
    roots = handoff.get("binding_roots")
    if not isinstance(roots, dict) or set(roots) != EXPECTED_HANDOFF_ROOTS:
        raise ReleaseError("WP18 handoff root set is inexact")
    for name, value in roots.items():
        if not isinstance(value, dict):
            raise ReleaseError(f"WP18 handoff root is not an object: {name}")
        _validate_binding_document(value, name)
    external = handoff.get("external_gates")
    if not isinstance(external, dict) or any(
        external.get(key) is not False
        for key in (
            "activation_authorized",
            "deployment_ready",
            "production_install_authorized",
            "production_pointer_switch_authorized",
            "signed_build_release_provenance_complete",
            "signed_release_candidate_available",
        )
    ):
        raise ReleaseError("WP18 handoff external gates are not fail-closed")
    if external.get("a0_activation_status") != "NOT_AUTHORIZED_IN_CURRENT_ROUND":
        raise ReleaseError("WP18 handoff A0 status is not fail-closed")
    if handoff.get("authority_effect") != "NONE" or handoff.get("official_execution_effect") != "NONE":
        raise ReleaseError("WP18 handoff claims an authority effect")
    if handoff.get("qualification_effect") != "NONE":
        raise ReleaseError("WP18 handoff claims a qualification effect")
    if handoff.get("final_evidence_index_contract") != {
        "generation_phase": "WP19",
        "path": "evidence/EVIDENCE_INDEX.json",
        "preterminal_root_excludes": [
            "evidence/EVIDENCE_INDEX.json",
            RELEASE_OUTPUTS["release_candidate_manifest"],
        ],
        "release_manifest_binding_field": "evidence_preterminal_content_root_sha256",
        "required_status": "COMPLETE",
        "terminal_layer_includes": [RELEASE_OUTPUTS["release_candidate_manifest"]],
        "wp19_must_bind_preterminal_root": True,
    }:
        raise ReleaseError("WP18 final evidence-index layering contract is inexact")
    if subject["predecessor"]["commit"] != str(
        _git(root, "rev-parse", f"{WP18_TAG}^{{commit}}")
    ):
        raise ReleaseError("WP18 handoff is not being consumed at its exact annotated checkpoint")

    pre_index_bytes = _git(
        root,
        "show",
        f"{subject['predecessor']['commit']}:evidence/EVIDENCE_INDEX.json",
        binary=True,
    )
    assert isinstance(pre_index_bytes, bytes)
    try:
        pre_index = json.loads(pre_index_bytes.decode("utf-8-sig"))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise ReleaseError("WP18 checkpoint evidence index is invalid") from exc
    if (
        not isinstance(pre_index, dict)
        or pre_index.get("schema") != "ELBA-V3-EVIDENCE-INDEX-2"
        or pre_index.get("status") != "COMPLETE"
        or pre_index.get("completion_phase") != "WP18"
    ):
        raise ReleaseError("WP18 evidence index is not COMPLETE")
    if not (root / "evidence/release").exists() and (
        root / "evidence/EVIDENCE_INDEX.json"
    ).read_bytes() != pre_index_bytes:
        raise ReleaseError("pre-WP19 evidence index differs from the WP18 checkpoint")
    artifacts["evidence_index_before_wp19"] = {
        "path": "evidence/EVIDENCE_INDEX.json",
        "sha256": sha256_bytes(pre_index_bytes),
        "size": len(pre_index_bytes),
    }
    return {
        "artifacts": artifacts,
        "documents": documents,
        "handoff": handoff,
        "handoff_sha256": canonical_sha256(handoff),
        "input_root_sha256": member_root(list(artifacts.values())),
        "pre_release_evidence_index": pre_index,
    }


def _member_identity_binary(rows: Sequence[Mapping[str, Any]]) -> str:
    digest = hashlib.sha256()
    previous: str | None = None
    for row in rows:
        path = str(row["path"])
        if previous is not None and path <= previous:
            raise ReleaseError("package members are not unique and ordinal")
        previous = path
        encoded = path.encode("utf-8")
        sha = str(row["sha256"])
        size = int(row["size"])
        if not HEX64.fullmatch(sha) or size < 0:
            raise ReleaseError(f"invalid package member identity: {path}")
        digest.update(struct.pack(">I", len(encoded)))
        digest.update(encoded)
        digest.update(struct.pack(">Q", size))
        digest.update(bytes.fromhex(sha))
    return digest.hexdigest()


def _zip_entry_bytes(archive: zipfile.ZipFile, name: str) -> bytes:
    try:
        info = archive.getinfo(name)
    except KeyError as exc:
        raise ReleaseError(f"required candidate member is absent: {name}") from exc
    if info.is_dir():
        raise ReleaseError(f"required candidate member is a directory: {name}")
    return archive.read(info)


def validate_control_center_component(
    root: Path,
    build_receipt_path: Path,
    rehearsal_receipt_path: Path,
    security_receipt_path: Path,
    subject: Mapping[str, Any],
    environment: Mapping[str, Any],
) -> dict[str, Any]:
    build, build_artifact, _ = load_json_artifact(build_receipt_path, root)
    rehearsal, rehearsal_artifact, _ = load_json_artifact(rehearsal_receipt_path, root)
    security, security_artifact, _ = load_json_artifact(security_receipt_path, root)
    if build.get("status") != "PASS_WITH_EXTERNAL_RELEASE_BLOCKERS":
        raise ReleaseError("Control Center component build is not accepted")
    if (
        build.get("release_acceptance")
        != "BLOCKED_EXTERNAL_SIGNING_IDENTITY_AND_TOOL_REQUIRED"
        or build.get("release_eligible") is not False
        or build.get("signature_status") != "UNSIGNED_DEVELOPMENT_CANDIDATE"
        or build.get("signing_pipeline_status") != "IMPLEMENTED"
        or build.get("signer_chain_status") != "NOT_AVAILABLE"
    ):
        raise ReleaseError("Control Center component release boundary is not fail-closed")
    if build.get("implementation_source_commit") != subject["source"]["commit"]:
        raise ReleaseError("Control Center component is not built from the release source commit")
    if build.get("implementation_source_tree") != subject["source"]["tree"]:
        raise ReleaseError("Control Center component is not built from the release source tree")
    if build.get("activation_authorized") is not False or build.get("production_write") is not False:
        raise ReleaseError("Control Center component claims activation or production write")
    if build.get("acceptance_tag") != "round2/wp16-control-center-complete":
        raise ReleaseError("Control Center component lost its WP16 acceptance lineage")
    environment_hashes = {
        str(item.get("path")): item.get("sha256")
        for item in environment.get("artifacts", [])
        if isinstance(item, dict)
    }
    if (
        build.get("python_executable_sha256")
        != environment_hashes.get("toolchain/python-executable")
        or build.get("python_dependency_sha256")
        != environment_hashes.get("toolchain/python-base-executable")
        or build.get("dotnet_executable_sha256")
        != environment_hashes.get("toolchain/dotnet-executable")
    ):
        raise ReleaseError("Control Center build toolchain differs from the WP18 environment")
    candidate_path = require_within(
        root / str(build.get("candidate_path", "")),
        root / "runtime/scratch",
        must_exist=True,
    )
    if not candidate_path.is_file() or sha256_file(candidate_path) != build.get("candidate_sha256"):
        raise ReleaseError("Control Center candidate archive hash mismatch")
    if rehearsal.get("status") != "PASS" or rehearsal.get("rehearsal_status") != "INSTALL_ROLLBACK_UNINSTALL_VERIFIED":
        raise ReleaseError("Control Center isolated lifecycle rehearsal is not PASS")
    if any(rehearsal.get(key) != "PASS" for key in ("install", "rollback", "uninstall")):
        raise ReleaseError("Control Center isolated lifecycle phases are incomplete")
    if rehearsal.get("production_write") is not False or rehearsal.get("production_pointer_changed") is not False:
        raise ReleaseError("Control Center rehearsal changed production state")
    if rehearsal.get("A0") is not False or rehearsal.get("activation_gate_status") != "NOT_AUTHORIZED_IN_CURRENT_ROUND":
        raise ReleaseError("Control Center rehearsal did not preserve the A0 gate")
    if rehearsal.get("candidate_sha256") != build.get("candidate_sha256"):
        raise ReleaseError("Control Center rehearsal subject differs from build subject")
    if (
        rehearsal.get("implementation_source_commit") != subject["source"]["commit"]
        or rehearsal.get("implementation_source_tree") != subject["source"]["tree"]
    ):
        raise ReleaseError("Control Center rehearsal is not bound to the release source")
    if security.get("status") != "PASS" or security.get("case_count") != 22:
        raise ReleaseError("Control Center installer security suite is not 22/22 PASS")
    if security.get("outside_write") is not False or security.get("extraction_attempted") is not False:
        raise ReleaseError("Control Center negative suite crossed its write boundary")
    if security.get("candidate_sha256") != build.get("candidate_sha256"):
        raise ReleaseError("Control Center security suite tested a different candidate")
    if (
        security.get("implementation_source_commit") != subject["source"]["commit"]
        or security.get("implementation_source_tree") != subject["source"]["tree"]
    ):
        raise ReleaseError("Control Center security suite is not bound to the release source")

    with candidate_path.open("rb") as locked_stream:
        candidate_payload = locked_stream.read()
        candidate_sha = hashlib.sha256(candidate_payload).hexdigest()
        candidate_artifact = {
            "path": relative(candidate_path, root),
            "sha256": candidate_sha,
            "size": len(candidate_payload),
        }
        if candidate_sha != build["candidate_sha256"]:
            raise ReleaseError("Control Center candidate drifted after opening")
        locked_stream.seek(0)
        with zipfile.ZipFile(locked_stream) as archive:
            manifest_bytes = _zip_entry_bytes(
                archive, "ELBA_WORLD_V3_CONTROL_CENTER_CANDIDATE_MANIFEST.json"
            )
            try:
                manifest = json.loads(manifest_bytes.decode("utf-8-sig"))
            except (UnicodeError, json.JSONDecodeError) as exc:
                raise ReleaseError("Control Center candidate manifest is invalid") from exc
            rows = manifest.get("members")
            if not isinstance(rows, list) or not rows:
                raise ReleaseError("Control Center candidate has no member manifest")
            verified: list[dict[str, Any]] = []
            for row in rows:
                if not isinstance(row, dict):
                    raise ReleaseError("Control Center member row is malformed")
                path = str(row.get("path", ""))
                payload = _zip_entry_bytes(archive, path)
                normalized = {
                    "path": path,
                    "sha256": sha256_bytes(payload),
                    "size": len(payload),
                }
                if normalized["sha256"] != row.get("sha256") or normalized["size"] != row.get("size"):
                    raise ReleaseError(f"Control Center candidate member drift: {path}")
                verified.append(normalized)
            payload_root = _member_identity_binary(verified)
            if manifest.get("payload_sha256") != payload_root:
                raise ReleaseError("Control Center candidate payload root mismatch")
            if manifest.get("candidate_id") != f"elba-control-center-v3-{payload_root}":
                raise ReleaseError("Control Center candidate ID mismatch")
            if manifest.get("activation_authorized") is not False:
                raise ReleaseError("Control Center candidate self-authorized activation")
            if (
                manifest.get("implementation_source_commit") != subject["source"]["commit"]
                or manifest.get("implementation_source_tree") != subject["source"]["tree"]
                or manifest.get("candidate_id") != build.get("candidate_id")
                or manifest.get("payload_sha256") != build.get("payload_sha256")
                or sha256_bytes(manifest_bytes) != build.get("candidate_manifest_sha256")
            ):
                raise ReleaseError("Control Center inner manifest differs from its build receipt")
            declared_names = {str(row["path"]) for row in verified}
            expected_names = declared_names | {
                "ELBA_WORLD_V3_CONTROL_CENTER_CANDIDATE_MANIFEST.json"
            }
            signature_name = manifest.get("release_signature")
            if signature_name:
                expected_names.add(str(signature_name))
            actual_name_list = [item.filename for item in archive.infolist() if not item.is_dir()]
            actual_names = set(actual_name_list)
            if (
                len(actual_names) != len(actual_name_list)
                or len({name.casefold() for name in actual_name_list}) != len(actual_name_list)
                or actual_names != expected_names
            ):
                raise ReleaseError("Control Center archive contains undeclared or missing members")
            if (
                rehearsal.get("candidate_manifest_sha256") != sha256_bytes(manifest_bytes)
                or security.get("candidate_manifest_sha256") != sha256_bytes(manifest_bytes)
            ):
                raise ReleaseError("Control Center lifecycle evidence binds another inner manifest")
            runtime_bytes = _zip_entry_bytes(
                archive, "release-metadata/RUNTIME_BUNDLE_MANIFEST.json"
            )
            sbom_bytes = _zip_entry_bytes(archive, "release-metadata/SBOM.cdx.json")
            rollback_bytes = _zip_entry_bytes(
                archive, "release-metadata/ROLLBACK_METADATA.json"
            )
            source_bytes = _zip_entry_bytes(
                archive, "release-metadata/SOURCE_MANIFEST.json"
            )
    return {
        "build_receipt": build_artifact,
        "candidate": candidate_artifact,
        "_candidate_payload_bytes": candidate_payload,
        "candidate_id": manifest["candidate_id"],
        "candidate_manifest_sha256": sha256_bytes(manifest_bytes),
        "candidate_payload_sha256": payload_root,
        "candidate_path": relative(candidate_path, root),
        "component_acceptance_tag": "round2/wp16-control-center-complete",
        "component_manifest": manifest,
        "internal_rollback_metadata_sha256": sha256_bytes(rollback_bytes),
        "internal_rollback_metadata_bytes": rollback_bytes,
        "internal_runtime_manifest": json.loads(runtime_bytes.decode("utf-8-sig")),
        "internal_runtime_manifest_sha256": sha256_bytes(runtime_bytes),
        "internal_sbom_sha256": sha256_bytes(sbom_bytes),
        "internal_source_manifest_sha256": sha256_bytes(source_bytes),
        "rehearsal": rehearsal,
        "rehearsal_receipt": rehearsal_artifact,
        "security": security,
        "security_receipt": security_artifact,
    }


def _zip_bytes(root: Path, rows: Sequence[Mapping[str, Any]]) -> bytes:
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for row in sorted(rows, key=lambda item: str(item["path"])):
            path_text = str(row["path"])
            path = root / Path(path_text)
            payload = path.read_bytes()
            if sha256_bytes(payload) != row["sha256"] or len(payload) != row["size"]:
                raise ReleaseError(f"migration package source drift: {path_text}")
            info = zipfile.ZipInfo(path_text, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = (0o100644 & 0xFFFF) << 16
            archive.writestr(info, payload, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    return output.getvalue()


def _zip_payloads(payloads: Mapping[str, bytes]) -> tuple[bytes, list[dict[str, Any]]]:
    rows = [
        {"path": path, "sha256": sha256_bytes(payload), "size": len(payload)}
        for path, payload in sorted(payloads.items())
    ]
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path, payload in sorted(payloads.items()):
            info = zipfile.ZipInfo(path, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = (0o100644 & 0xFFFF) << 16
            archive.writestr(info, payload, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    return output.getvalue(), rows


def _materialize_reproducible_package(
    package_path: Path,
    payload: bytes,
    root: Path,
    *,
    write: bool,
    label: str,
) -> None:
    expected_sha = sha256_bytes(payload)
    package_path = require_within(package_path, root / "runtime/scratch")
    if write:
        if package_path.exists():
            if not package_path.is_file() or sha256_file(package_path) != expected_sha:
                raise ReleaseError(f"refusing to replace {label} package: {package_path}")
        else:
            package_path.parent.mkdir(parents=True, exist_ok=True)
            temporary = package_path.with_name(f".{package_path.name}.partial-{uuid.uuid4().hex}")
            temporary.write_bytes(payload)
            os.replace(temporary, package_path)
    elif not package_path.is_file() or sha256_file(package_path) != expected_sha:
        raise ReleaseError(f"{label} package is absent or not reproducible")


def validate_python_wheel(path: Path, root: Path, subject: Mapping[str, Any]) -> dict[str, Any]:
    """Validate and bind the exact clean-clone Python wheel without installing it."""

    path = require_within(path, root / "runtime/scratch", must_exist=True)
    if not path.is_file() or path.suffix.casefold() != ".whl":
        raise ReleaseError("Python wheel input is absent or has an invalid suffix")
    payload = path.read_bytes()
    rows: list[dict[str, Any]] = []
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        names = [item.filename for item in archive.infolist() if not item.is_dir()]
        if len(names) != len(set(names)) or len(names) != len({name.casefold() for name in names}):
            raise ReleaseError("Python wheel members are not unique")
        for name in sorted(names):
            member_path = Path(name)
            if (
                name.startswith(("/", "\\"))
                or member_path.is_absolute()
                or bool(member_path.drive)
                or ":" in name
                or ".." in member_path.parts
                or "\\" in name
            ):
                raise ReleaseError(f"Python wheel member path is unsafe: {name}")
            member = archive.read(name)
            rows.append({"path": name, "sha256": sha256_bytes(member), "size": len(member)})
        source_members: dict[str, bytes] = {}
        for package_name in ("elba_control", "elba_ehs", "elba_world_runtime"):
            package_root = root / "src/python" / package_name
            if not package_root.is_dir():
                raise ReleaseError(f"Python wheel source package is absent: {package_name}")
            for source_path in package_root.rglob("*"):
                if not source_path.is_file() or "__pycache__" in source_path.parts:
                    continue
                if source_path.suffix.casefold() == ".pyc":
                    continue
                _reject_reparse_chain(source_path, root)
                source_members[source_path.relative_to(root / "src/python").as_posix()] = (
                    source_path.read_bytes()
                )
        wheel_application_names = {
            name
            for name in names
            if name.split("/", 1)[0] in {"elba_control", "elba_ehs", "elba_world_runtime"}
        }
        if wheel_application_names != set(source_members):
            raise ReleaseError("Python wheel application member set differs from source")
        for name, source_payload in source_members.items():
            if archive.read(name) != source_payload:
                raise ReleaseError(f"Python wheel application member differs from source: {name}")
        metadata_names = [name for name in names if name.endswith(".dist-info/METADATA")]
        wheel_names = [name for name in names if name.endswith(".dist-info/WHEEL")]
        record_names = [name for name in names if name.endswith(".dist-info/RECORD")]
        if len(metadata_names) != 1 or len(wheel_names) != 1 or len(record_names) != 1:
            raise ReleaseError("Python wheel has an inexact dist-info metadata set")
        metadata_text = archive.read(metadata_names[0]).decode("utf-8")
        fields: dict[str, str] = {}
        for line in metadata_text.splitlines():
            if ": " in line:
                key, value = line.split(": ", 1)
                fields.setdefault(key, value)
        if fields.get("Name", "").casefold().replace("_", "-") != "elba-world-v3":
            raise ReleaseError("Python wheel project name is invalid")
        if fields.get("Version") != "3.0.0":
            raise ReleaseError("Python wheel version is invalid")
        record_rows = list(
            csv.reader(io.StringIO(archive.read(record_names[0]).decode("utf-8", errors="strict")))
        )
        if len(record_rows) != len(names):
            raise ReleaseError("Python wheel RECORD does not cover every archive member")
        record_map = {row[0]: row for row in record_rows if len(row) == 3}
        if set(record_map) != set(names):
            raise ReleaseError("Python wheel RECORD member set is inexact")
        for name in names:
            record = record_map[name]
            member = archive.read(name)
            if name == record_names[0]:
                if record[1:] != ["", ""]:
                    raise ReleaseError("Python wheel RECORD self-row is not empty")
                continue
            algorithm, separator, encoded = record[1].partition("=")
            if separator != "=" or algorithm != "sha256":
                raise ReleaseError(f"Python wheel RECORD hash is invalid: {name}")
            padding = "=" * ((4 - len(encoded) % 4) % 4)
            try:
                observed_bytes = base64.b64decode(
                    (encoded + padding).encode("ascii"), altchars=b"-_", validate=True
                )
            except (ValueError, TypeError) as exc:
                raise ReleaseError(f"Python wheel RECORD hash is malformed: {name}") from exc
            canonical_encoded = base64.urlsafe_b64encode(observed_bytes).decode("ascii").rstrip("=")
            if canonical_encoded != encoded:
                raise ReleaseError(f"Python wheel RECORD hash is noncanonical: {name}")
            if observed_bytes.hex() != sha256_bytes(member) or record[2] != str(len(member)):
                raise ReleaseError(f"Python wheel RECORD content mismatch: {name}")
    return {
        "archive_format": "PYTHON_WHEEL",
        "member_count": len(rows),
        "member_root_sha256": member_root(rows),
        "members": rows,
        "metadata": {"name": fields["Name"], "version": fields["Version"]},
        "source_commit": subject["source"]["commit"],
        "source_tree": subject["source"]["tree"],
        "path": relative(path, root),
        "sha256": sha256_bytes(payload),
        "size": len(payload),
        "_wheel_payload_bytes": payload,
    }


def migration_package(
    root: Path,
    source_surface: Mapping[str, Any],
    package_path: Path,
    *,
    write: bool,
) -> dict[str, Any]:
    rows = source_surface.get("artifact_manifest")
    if not isinstance(rows, list) or not rows:
        raise ReleaseError("migration source surface is empty")
    payload = _zip_bytes(root, rows)
    expected_sha = sha256_bytes(payload)
    package_path = require_within(package_path, root / "runtime/scratch")
    _materialize_reproducible_package(
        package_path, payload, root, write=write, label="migration"
    )
    return {
        "archive_format": "DETERMINISTIC_ZIP_DEFLATE9",
        "archive_path": relative(package_path, root),
        "archive_sha256": expected_sha,
        "archive_size": len(payload),
        "member_count": len(rows),
        "member_root_sha256": member_root(rows),
        "members": rows,
    }


def rollback_package(
    root: Path,
    subject: Mapping[str, Any],
    control: Mapping[str, Any],
    migration: Mapping[str, Any],
    package_path: Path,
    *,
    write: bool,
) -> dict[str, Any]:
    rollback_metadata = control.get("internal_rollback_metadata_bytes")
    if not isinstance(rollback_metadata, bytes):
        raise ReleaseError("Control Center rollback metadata bytes are unavailable")
    rollback_subject = {
        "schema": "ELBA-V3-WP19-ROLLBACK-SUBJECT-1",
        "status": "ISOLATED_ROLLBACK_SUBJECT_BOUND",
        "source": subject["source"],
        "predecessor": subject["predecessor"],
        "control_center_candidate_sha256": control["candidate"]["sha256"],
        "control_center_rollback_metadata_sha256": sha256_bytes(rollback_metadata),
        "isolated_lifecycle_receipt_sha256": control["rehearsal_receipt"]["sha256"],
        "migration_package_sha256": migration["archive_sha256"],
        "production_pointer_switch_authorized": False,
        "activation_authorized": False,
        "authority_effect": "NONE",
    }
    rehearsal_path = root / str(control["rehearsal_receipt"]["path"])
    rehearsal_bytes = rehearsal_path.read_bytes()
    if sha256_bytes(rehearsal_bytes) != control["rehearsal_receipt"]["sha256"]:
        raise ReleaseError("Control Center lifecycle receipt drifted before rollback packaging")
    payloads = {
        "ELBA_WORLD_V3_ROLLBACK_SUBJECT.json": pretty_json_bytes(rollback_subject),
        "procedures/ROLLBACK.md": (root / "release/procedures/ROLLBACK.md").read_bytes(),
        "procedures/UNINSTALL.md": (root / "release/procedures/UNINSTALL.md").read_bytes(),
        "release-metadata/CONTROL_CENTER_ROLLBACK_METADATA.json": rollback_metadata,
        "receipts/CONTROL_CENTER_INSTALL_ROLLBACK_UNINSTALL.json": rehearsal_bytes,
    }
    payload, rows = _zip_payloads(payloads)
    package_path = require_within(package_path, root / "runtime/scratch")
    _materialize_reproducible_package(
        package_path, payload, root, write=write, label="rollback"
    )
    return {
        "archive_format": "DETERMINISTIC_ZIP_DEFLATE9",
        "archive_path": relative(package_path, root),
        "archive_sha256": sha256_bytes(payload),
        "archive_size": len(payload),
        "member_count": len(rows),
        "member_root_sha256": member_root(rows),
        "members": rows,
        "rollback_subject_sha256": canonical_sha256(rollback_subject),
    }


def normalize_migration_receipt(path: Path, root: Path) -> dict[str, Any]:
    document, source_artifact, _ = load_json_artifact(path, root)
    schema = document.get("schema")
    if schema == "ELBA-V3-NONOFFICIAL-MIGRATION-REHEARSAL-1":
        validation = document.get("validation")
        reproducibility = document.get("reproducibility")
        before = document.get("protected_before")
        after = document.get("protected_after")
        protected_fields_are_exact = all(
            isinstance(item, dict)
            and item.get("added") == []
            and item.get("removed") == []
            and item.get("changed") == []
            and isinstance(item.get("file_count"), int)
            and item["file_count"] > 0
            and HEX64.fullmatch(str(item.get("baseline_sha256", "")))
            for item in (before, after)
        )
        if (
            document.get("status") != "PASS"
            or document.get("official") is not False
            or not isinstance(validation, dict)
            or validation.get("status") != "PASS"
            or validation.get("schema") != "ELBA-V3-MIGRATION-ROUNDTRIP-VALIDATION-1"
            or not isinstance(reproducibility, dict)
            or reproducibility
            != {"ehs_bitwise_equal": True, "world_bitwise_equal": True}
            or not HEX64.fullmatch(str(document.get("world_output_sha256", "")))
            or not HEX64.fullmatch(str(document.get("ehs_output_sha256", "")))
            or validation.get("world_output_sha256") != document.get("world_output_sha256")
            or validation.get("ehs_output_sha256") != document.get("ehs_output_sha256")
            or not isinstance(before, dict)
            or before.get("status") != "PASS"
            or not isinstance(after, dict)
            or after.get("status") != "PASS"
            or not protected_fields_are_exact
            or before.get("baseline_sha256") != after.get("baseline_sha256")
            or before.get("file_count") != after.get("file_count")
        ):
            raise ReleaseError("migration dry-run receipt is not exact nonofficial PASS")
        projection = {
            "ehs_output_sha256": document.get("ehs_output_sha256"),
            "protected_after": {
                "added": after.get("added"),
                "baseline_sha256": after.get("baseline_sha256"),
                "changed": after.get("changed"),
                "file_count": after.get("file_count"),
                "removed": after.get("removed"),
                "status": after.get("status"),
            },
            "protected_before": {
                "added": before.get("added"),
                "baseline_sha256": before.get("baseline_sha256"),
                "changed": before.get("changed"),
                "file_count": before.get("file_count"),
                "removed": before.get("removed"),
                "status": before.get("status"),
            },
            "reproducibility": reproducibility,
            "validation": validation,
            "world_output_sha256": document.get("world_output_sha256"),
        }
    elif schema == "ELBA-WORLD-V3-WP17-NONOFFICIAL-E2E-SUMMARY-1":
        protected = document.get("protected_roots")
        migration_candidate = document.get("migration_candidate")
        identity_graph = document.get("identity_graph")
        determinism = document.get("determinism")
        final_hashes = document.get("final_hashes")
        protected_comparison = protected.get("before_after") if isinstance(protected, dict) else None
        expected_determinism_keys = {
            "ehs_product_candidate_sha256_equal",
            "final_checkpoint_sha256_equal",
            "identity_graph_sha256_equal",
            "migration_content_identity_equal",
            "migration_payload_sha256_equal",
            "observation_sha256_equal",
            "trace_sha256_equal",
            "world_content_sha256_equal",
        }
        if (
            document.get("status") != "PASS_I4_INTEGRATION_ACCEPTED_NONOFFICIAL"
            or document.get("gate") != "I4_INTEGRATION_ACCEPTED"
            or document.get("official") is not False
            or document.get("authority_effect") != "NONE"
            or document.get("actual_mutated") is not False
            or document.get("canon_mutated") is not False
            or not isinstance(protected, dict)
            or protected.get("protected_equality") is not True
            or not isinstance(protected_comparison, dict)
            or protected_comparison.get("status") != "PASS_HASH_SIZE_AND_MTIME_EQUAL"
            or protected_comparison.get("added") != []
            or protected_comparison.get("removed") != []
            or protected_comparison.get("hash_or_size_changed") != []
            or protected_comparison.get("mtime_changed") != []
            or protected_comparison.get("hash_and_size_equal") is not True
            or protected_comparison.get("mtime_equal") is not True
            or not isinstance(migration_candidate, dict)
            or migration_candidate.get("status") != "DERIVED_NONOFFICIAL_MIGRATION_CANDIDATE"
            or migration_candidate.get("official") is not False
            or not isinstance(identity_graph, dict)
            or not HEX64.fullmatch(str(identity_graph.get("graph_sha256", "")))
            or not isinstance(determinism, dict)
            or not isinstance(determinism.get("comparisons"), dict)
            or set(determinism["comparisons"]) != expected_determinism_keys
            or not all(value is True for value in determinism["comparisons"].values())
            or not isinstance(final_hashes, dict)
            or not final_hashes
            or not all(HEX64.fullmatch(str(value)) for value in final_hashes.values())
        ):
            raise ReleaseError("WP17 integrated migration evidence is not accepted")
        projection = {
            "identity_graph_sha256": identity_graph["graph_sha256"],
            "migration": migration_candidate,
            "protected_roots": protected,
            "reproducibility": determinism,
            "final_hashes": final_hashes,
        }
    else:
        raise ReleaseError(f"unsupported migration dry-run receipt schema: {schema}")
    return {
        "schema": "ELBA-V3-WP19-MIGRATION-DRY-RUN-RECEIPT-1",
        "status": "PASS_NONOFFICIAL_DRY_RUN",
        "official": False,
        "source_receipt": source_artifact,
        "normalized_result": projection,
        "normalized_result_sha256": canonical_sha256(projection),
        "authority_effect": "NONE",
    }


def validate_clean_build_input(path: Path, root: Path, subject: Mapping[str, Any]) -> dict[str, Any]:
    document, input_artifact, _ = load_json_artifact(path, root)
    runs = document.get("runs")
    rehydration_toolchain = document.get("rehydration_toolchain")
    expected_document_keys = {
        "schema",
        "status",
        "source_commit",
        "source_tree",
        "wp18_predecessor_tag",
        "wp18_predecessor_commit",
        "runs",
        "snapshot_reproduction_equal",
        "candidate_reproduction_equal",
        "wheel_reproduction_equal",
        "rollback_reproduction_equal",
        "protected_roots_unchanged",
        "all_tests_passed",
        "rehydration_toolchain",
        "selected_release_inputs",
        "official",
        "production_installation",
        "authority_effect",
    }
    expected_run_keys = {
        "run_id",
        "status",
        "source_commit",
        "source_tree",
        "git_clean_before_build",
        "test_status",
        "protected_before_after_equal",
        "snapshot_sha256",
        "snapshot_file_sha256",
        "candidate_sha256",
        "wheel_sha256",
        "rollback_sha256",
    }
    deprecated_release_assertions = {
        "release_document_reproduction_equal",
        "release_manifest_reproduction_equal",
        "sbom_reproduction_equal",
        "evidence_index_reproduction_equal",
        "release_content_root_reproduction_equal",
    }
    if deprecated_release_assertions & set(document):
        raise ReleaseError(
            "clean-build input cannot predict terminal release-reproduction results"
        )
    if (
        document.get("schema") != "ELBA-V3-WP19-CLEAN-BUILD-INPUT-2"
        or document.get("status")
        != "PASS_TWO_CLEAN_CHECKOUT_BUILD_PRODUCTS_REPRODUCED"
        or document.get("source_commit") != subject["source"]["commit"]
        or document.get("source_tree") != subject["source"]["tree"]
        or document.get("wp18_predecessor_commit") != subject["predecessor"]["commit"]
        or document.get("wp18_predecessor_tag") != WP18_TAG
        or document.get("snapshot_reproduction_equal") is not True
        or document.get("candidate_reproduction_equal") is not True
        or document.get("wheel_reproduction_equal") is not True
        or document.get("rollback_reproduction_equal") is not True
        or document.get("protected_roots_unchanged") is not True
        or document.get("all_tests_passed") is not True
        or document.get("official") is not False
        or document.get("production_installation") is not False
        or document.get("authority_effect") != "NONE"
        or set(document) != expected_document_keys
        or not isinstance(runs, list)
        or len(runs) != 2
        or not isinstance(rehydration_toolchain, dict)
        or set(rehydration_toolchain)
        != {
            "dotnet_executable_sha256",
            "python_executable_sha256",
            "uv_executable_sha256",
            "uv_version",
        }
        or any(
            not HEX64.fullmatch(str(rehydration_toolchain.get(name, "")))
            for name in (
                "dotnet_executable_sha256",
                "python_executable_sha256",
                "uv_executable_sha256",
            )
        )
        or not str(rehydration_toolchain.get("uv_version", "")).startswith("uv ")
    ):
        raise ReleaseError("clean-build input does not bind two exact PASS checkouts")
    if any(not isinstance(run, dict) or set(run) != expected_run_keys for run in runs):
        raise ReleaseError("clean-build run shape is inexact")
    run_ids = {run.get("run_id") for run in runs if isinstance(run, dict)}
    snapshot_hashes = {run.get("snapshot_sha256") for run in runs if isinstance(run, dict)}
    snapshot_file_hashes = {run.get("snapshot_file_sha256") for run in runs if isinstance(run, dict)}
    candidate_hashes = {run.get("candidate_sha256") for run in runs if isinstance(run, dict)}
    wheel_hashes = {run.get("wheel_sha256") for run in runs if isinstance(run, dict)}
    rollback_hashes = {run.get("rollback_sha256") for run in runs if isinstance(run, dict)}
    if (
        run_ids != {"clean-clone-a", "clean-clone-b"}
        or len(snapshot_hashes) != 1
        or len(snapshot_file_hashes) != 1
        or len(candidate_hashes) != 1
        or len(wheel_hashes) != 1
        or len(rollback_hashes) != 1
        or any(
            not HEX64.fullmatch(str(value))
            for value in snapshot_hashes
            | snapshot_file_hashes
            | candidate_hashes
            | wheel_hashes
            | rollback_hashes
        )
        or any(
            run.get("status") != "PASS"
            or run.get("source_commit") != subject["source"]["commit"]
            or run.get("source_tree") != subject["source"]["tree"]
            or run.get("git_clean_before_build") is not True
            or run.get("protected_before_after_equal") is not True
            or run.get("test_status") != "PASS"
            for run in runs
            if isinstance(run, dict)
        )
    ):
        raise ReleaseError("clean-build run identities are inconsistent")
    selected = document.get("selected_release_inputs")
    expected_selected = {
        "candidate",
        "clean_checkout_snapshot",
        "control_center_build_receipt",
        "control_center_rehearsal_receipt",
        "installer_security_result",
        "migration_dry_run_input",
        "python_wheel",
    }
    if not isinstance(selected, dict) or set(selected) != expected_selected:
        raise ReleaseError("clean-build input has no exact selected release-input set")
    selected_artifacts: dict[str, dict[str, Any]] = {}
    for name, path_text in selected.items():
        if not isinstance(path_text, str) or Path(path_text).is_absolute():
            raise ReleaseError(f"selected release input path is invalid: {name}")
        selected_path = require_within(
            root / path_text,
            root / "runtime/scratch",
            must_exist=True,
        )
        selected_artifacts[name] = _artifact_row(selected_path, root=root)
    candidate_hash = next(iter(candidate_hashes))
    if selected_artifacts["candidate"]["sha256"] != candidate_hash:
        raise ReleaseError("selected Control Center candidate differs from clean-clone runs")
    if selected_artifacts["python_wheel"]["sha256"] != next(iter(wheel_hashes)):
        raise ReleaseError("selected Python wheel differs from clean-clone runs")
    if selected_artifacts["clean_checkout_snapshot"]["sha256"] != next(
        iter(snapshot_file_hashes)
    ):
        raise ReleaseError("selected clean-checkout snapshot differs from clean-clone runs")
    snapshot_document = load_json(
        root / str(selected_artifacts["clean_checkout_snapshot"]["path"])
    )
    snapshot_projection = snapshot_document.get("snapshot")
    if (
        snapshot_document.get("schema") != "ELBA-V3-WP19-CLEAN-CHECKOUT-SNAPSHOT-1"
        or snapshot_document.get("status") != "PASS_REHYDRATED_CANDIDATE"
        or snapshot_document.get("official") is not False
        or snapshot_document.get("authority_effect") != "NONE"
        or not isinstance(snapshot_projection, dict)
        or snapshot_document.get("snapshot_sha256")
        != canonical_sha256(snapshot_projection)
        or snapshot_document.get("snapshot_sha256") != next(iter(snapshot_hashes))
    ):
        raise ReleaseError("selected clean-checkout snapshot is internally inconsistent")
    normalized_runs = [
        {
            "candidate_sha256": run["candidate_sha256"],
            "git_clean_before_build": run["git_clean_before_build"],
            "protected_before_after_equal": run["protected_before_after_equal"],
            "run_id": run["run_id"],
            "snapshot_sha256": run["snapshot_sha256"],
            "snapshot_file_sha256": run["snapshot_file_sha256"],
            "source_commit": run["source_commit"],
            "source_tree": run["source_tree"],
            "status": run["status"],
            "test_status": run["test_status"],
            "wheel_sha256": run["wheel_sha256"],
            "rollback_sha256": run["rollback_sha256"],
        }
        for run in runs
    ]
    normalized = {
        "schema": document["schema"],
        "status": document["status"],
        "source_commit": document["source_commit"],
        "source_tree": document["source_tree"],
        "wp18_predecessor_commit": document["wp18_predecessor_commit"],
        "wp18_predecessor_tag": document["wp18_predecessor_tag"],
        "runs": normalized_runs,
        "snapshot_reproduction_equal": True,
        "candidate_reproduction_equal": True,
        "wheel_reproduction_equal": True,
        "rollback_reproduction_equal": True,
        "protected_roots_unchanged": True,
        "all_tests_passed": True,
        "rehydration_toolchain": rehydration_toolchain,
        "selected_release_inputs": selected_artifacts,
        "input_receipt": input_artifact,
        "authority_effect": "NONE",
        "official_execution": False,
        "production_installation": False,
    }
    return normalized


def validate_selected_argument_bindings(
    root: Path,
    clean_receipt: Mapping[str, Any],
    control: Mapping[str, Any],
    build_receipt_path: Path,
    rehearsal_receipt_path: Path,
    security_receipt_path: Path,
    migration_receipt_path: Path,
    python_wheel_path: Path,
) -> None:
    selected = clean_receipt["selected_release_inputs"]
    observed = {
        "candidate": control["candidate"],
        "clean_checkout_snapshot": selected["clean_checkout_snapshot"],
        "control_center_build_receipt": _artifact_row(build_receipt_path, root=root),
        "control_center_rehearsal_receipt": _artifact_row(rehearsal_receipt_path, root=root),
        "installer_security_result": _artifact_row(security_receipt_path, root=root),
        "migration_dry_run_input": _artifact_row(migration_receipt_path, root=root),
        "python_wheel": _artifact_row(python_wheel_path, root=root),
    }
    if observed != selected:
        raise ReleaseError("release arguments differ from the two-clean-checkout selected inputs")


def _spdx_id(name: str) -> str:
    value = re.sub(r"[^A-Za-z0-9.-]+", "-", name).strip("-")
    return f"SPDXRef-{value or 'Package'}"


def _uv_packages(root: Path) -> list[dict[str, Any]]:
    lock = tomllib.loads((root / "uv.lock").read_text(encoding="utf-8"))
    packages = lock.get("package")
    if not isinstance(packages, list) or not packages:
        raise ReleaseError("uv.lock has no package closure")
    rows: list[dict[str, Any]] = []
    for package in packages:
        if not isinstance(package, dict):
            raise ReleaseError("uv.lock package row is malformed")
        name = str(package.get("name", ""))
        version = str(package.get("version", ""))
        if not name or not version:
            raise ReleaseError("uv.lock package identity is incomplete")
        source = package.get("source")
        if isinstance(source, dict) and source.get("editable") is not None:
            # The root SPDX package and the separately validated built wheel bind
            # the local project; an editable lock row is not a downloadable package.
            continue
        distributions = [
            item for item in package.get("wheels", []) if isinstance(item, dict)
        ]
        if not distributions and isinstance(package.get("sdist"), dict):
            distributions = [package["sdist"]]
        if not distributions:
            raise ReleaseError(f"uv.lock dependency has no immutable distribution: {name}")
        distribution = sorted(distributions, key=lambda item: str(item.get("url", "")))[0]
        algorithm, separator, value = str(distribution.get("hash", "")).partition(":")
        if separator != ":" or algorithm.casefold() != "sha256" or not HEX64.fullmatch(value):
            raise ReleaseError(f"uv.lock dependency hash is invalid: {name}")
        url = str(distribution.get("url", ""))
        if not url.startswith("https://"):
            raise ReleaseError(f"uv.lock dependency URL is invalid: {name}")
        record = {
                "SPDXID": _spdx_id(f"Python-{name}-{version}"),
                "checksums": [{"algorithm": "SHA256", "checksumValue": value}],
                "comment": "EXACT_LOCKED_DISTRIBUTION_SHA256",
                "copyrightText": "NOASSERTION",
                "downloadLocation": url,
                "filesAnalyzed": False,
                "licenseConcluded": "NOASSERTION",
                "licenseDeclared": "NOASSERTION",
                "name": name,
                "primaryPackagePurpose": "LIBRARY",
                "supplier": "NOASSERTION",
                "versionInfo": version,
            }
        if isinstance(source, dict) and source.get("registry"):
            record["externalRefs"] = [
                {
                    "referenceCategory": "PACKAGE-MANAGER",
                    "referenceLocator": f"pkg:pypi/{name}@{version}",
                    "referenceType": "purl",
                }
            ]
        rows.append(record)
    return rows


def _nuget_packages(root: Path) -> list[dict[str, Any]]:
    discovered: dict[tuple[str, str], dict[str, Any]] = {}
    for lock_path in sorted((root / "src/dotnet").rglob("packages.lock.json")):
        document = load_json(lock_path)
        dependencies = document.get("dependencies")
        if not isinstance(dependencies, dict):
            raise ReleaseError(f"NuGet lock is malformed: {relative(lock_path, root)}")
        for framework in dependencies.values():
            if not isinstance(framework, dict):
                continue
            for name, metadata in framework.items():
                if not isinstance(metadata, dict):
                    continue
                if metadata.get("type") == "Project":
                    continue
                version = str(metadata.get("resolved", ""))
                if not version:
                    raise ReleaseError(f"NuGet package has no resolved version: {name}")
                identity = {
                    "contentHash": metadata.get("contentHash"),
                    "dependencies": metadata.get("dependencies", {}),
                    "name": name,
                    "type": metadata.get("type"),
                    "version": version,
                }
                content_hash = identity["contentHash"]
                if not isinstance(content_hash, str):
                    raise ReleaseError(f"NuGet package has no content hash: {name}")
                try:
                    decoded = base64.b64decode(content_hash, validate=True)
                except (ValueError, TypeError) as exc:
                    raise ReleaseError(f"NuGet package content hash is malformed: {name}") from exc
                if len(decoded) != 64:
                    raise ReleaseError(f"NuGet package content hash is not SHA-512: {name}")
                discovered[(name.casefold(), version)] = {
                    "SPDXID": _spdx_id(f"NuGet-{name}-{version}"),
                    "checksums": [
                        {"algorithm": "SHA512", "checksumValue": decoded.hex()}
                    ],
                    "copyrightText": "NOASSERTION",
                    "downloadLocation": "NOASSERTION",
                    "filesAnalyzed": False,
                    "licenseConcluded": "NOASSERTION",
                    "licenseDeclared": "NOASSERTION",
                    "name": name,
                    "primaryPackagePurpose": "LIBRARY",
                    "supplier": "NOASSERTION",
                    "versionInfo": version,
                }
    return [discovered[key] for key in sorted(discovered)]


def _build_backend_package(root: Path) -> dict[str, Any]:
    expected = (
        "# Exact PEP 517 build dependency for pyproject.toml.  The hash is the\n"
        "# setuptools 70.2.0 universal wheel published by PyPI.\n"
        f"setuptools=={BUILD_BACKEND['version']} --hash=sha256:{BUILD_BACKEND['sha256']}\n"
    )
    path = root / "release/build-constraints.txt"
    if path.read_text(encoding="utf-8") != expected:
        raise ReleaseError("PEP 517 build constraint is not the exact hash-bound backend")
    return {
        "SPDXID": "SPDXRef-Python-Build-Backend-setuptools-70.2.0",
        "checksums": [
            {"algorithm": "SHA256", "checksumValue": BUILD_BACKEND["sha256"]}
        ],
        "comment": "EXACT_HASH_CONSTRAINED_PEP517_BUILD_BACKEND",
        "copyrightText": "NOASSERTION",
        "downloadLocation": BUILD_BACKEND["url"],
        "filesAnalyzed": False,
        "licenseConcluded": "NOASSERTION",
        "licenseDeclared": "NOASSERTION",
        "name": BUILD_BACKEND["name"],
        "primaryPackagePurpose": "BUILD_TOOL",
        "supplier": "Organization: Python Packaging Authority",
        "versionInfo": BUILD_BACKEND["version"],
    }


def build_spdx_sbom(
    root: Path,
    subject: Mapping[str, Any],
    control: Mapping[str, Any],
    migration: Mapping[str, Any],
    python_wheel: Mapping[str, Any],
    rollback: Mapping[str, Any],
    environment: Mapping[str, Any],
    source_root_sha256: str,
) -> dict[str, Any]:
    root_package = {
        "SPDXID": "SPDXRef-ELBA-WORLD-V3",
        "checksums": [
            {
                "algorithm": "SHA256",
                "checksumValue": source_root_sha256,
            }
        ],
        "copyrightText": "NOASSERTION",
        "downloadLocation": "NOASSERTION",
        "filesAnalyzed": False,
        "licenseConcluded": "NOASSERTION",
        "licenseDeclared": "NOASSERTION",
        "name": "ELBA WORLD V3",
        "primaryPackagePurpose": "APPLICATION",
        "supplier": "Organization: ELBA WORLD",
        "versionInfo": "3.0.0",
    }
    component_packages = [
        {
            "SPDXID": "SPDXRef-Control-Center-Candidate",
            "checksums": [
                {"algorithm": "SHA256", "checksumValue": control["candidate"]["sha256"]}
            ],
            "copyrightText": "NOASSERTION",
            "downloadLocation": "NOASSERTION",
            "filesAnalyzed": False,
            "licenseConcluded": "NOASSERTION",
            "licenseDeclared": "NOASSERTION",
            "name": "ELBA WORLD V3 Control Center candidate",
            "primaryPackagePurpose": "APPLICATION",
            "supplier": "Organization: ELBA WORLD",
            "versionInfo": str(control["component_manifest"].get("version", "3.0.0")),
        },
        {
            "SPDXID": "SPDXRef-Migration-Package",
            "checksums": [
                {"algorithm": "SHA256", "checksumValue": migration["archive_sha256"]}
            ],
            "copyrightText": "NOASSERTION",
            "downloadLocation": "NOASSERTION",
            "filesAnalyzed": False,
            "licenseConcluded": "NOASSERTION",
            "licenseDeclared": "NOASSERTION",
            "name": "ELBA WORLD V3 migration package",
            "primaryPackagePurpose": "APPLICATION",
            "supplier": "Organization: ELBA WORLD",
            "versionInfo": "3.0.0",
        },
        {
            "SPDXID": "SPDXRef-ELBA-WORLD-V3-Python-Wheel",
            "checksums": [
                {"algorithm": "SHA256", "checksumValue": python_wheel["sha256"]}
            ],
            "copyrightText": "NOASSERTION",
            "downloadLocation": "NOASSERTION",
            "filesAnalyzed": False,
            "licenseConcluded": "NOASSERTION",
            "licenseDeclared": "NOASSERTION",
            "name": "elba-world-v3 Python wheel",
            "primaryPackagePurpose": "APPLICATION",
            "supplier": "Organization: ELBA WORLD",
            "versionInfo": str(python_wheel["metadata"]["version"]),
        },
        {
            "SPDXID": "SPDXRef-Rollback-Package",
            "checksums": [
                {"algorithm": "SHA256", "checksumValue": rollback["archive_sha256"]}
            ],
            "copyrightText": "NOASSERTION",
            "downloadLocation": "NOASSERTION",
            "filesAnalyzed": False,
            "licenseConcluded": "NOASSERTION",
            "licenseDeclared": "NOASSERTION",
            "name": "ELBA WORLD V3 rollback package",
            "primaryPackagePurpose": "APPLICATION",
            "supplier": "Organization: ELBA WORLD",
            "versionInfo": "3.0.0",
        },
    ]
    toolchain_packages: list[dict[str, Any]] = []
    for index, artifact in enumerate(environment.get("artifacts", [])):
        if not isinstance(artifact, dict) or artifact.get("kind") not in {
            "TOOLCHAIN_EXECUTABLE",
            "TOOLCHAIN_BASE_EXECUTABLE",
        }:
            continue
        toolchain_packages.append(
            {
                "SPDXID": _spdx_id(f"Toolchain-{index}-{artifact.get('path')}"),
                "checksums": [
                    {"algorithm": "SHA256", "checksumValue": artifact.get("sha256")}
                ],
                "copyrightText": "NOASSERTION",
                "downloadLocation": "NOASSERTION",
                "filesAnalyzed": False,
                "licenseConcluded": "NOASSERTION",
                "licenseDeclared": "NOASSERTION",
                "name": str(artifact.get("path")),
                "primaryPackagePurpose": "RUNTIME",
                "supplier": "NOASSERTION",
                "versionInfo": "NOASSERTION",
            }
        )
    packages = [
        root_package,
        *component_packages,
        _build_backend_package(root),
        *_uv_packages(root),
        *_nuget_packages(root),
        *toolchain_packages,
    ]
    identifiers = [package["SPDXID"] for package in packages]
    if len(identifiers) != len(set(identifiers)):
        raise ReleaseError("SPDX package identifiers collide")
    relationships = [
        {
            "relatedSpdxElement": root_package["SPDXID"],
            "relationshipType": "DESCRIBES",
            "spdxElementId": "SPDXRef-DOCUMENT",
        }
    ]
    relationships.extend(
        {
            "relatedSpdxElement": package["SPDXID"],
            "relationshipType": "DEPENDS_ON",
            "spdxElementId": root_package["SPDXID"],
        }
        for package in packages[1:]
    )
    return {
        "SPDXID": "SPDXRef-DOCUMENT",
        "creationInfo": {
            "created": subject["source"]["commit_timestamp"],
            "creators": ["Tool: ELBA-WORLD-V3-WP19-release_candidate.py"],
            "licenseListVersion": "3.26",
        },
        "dataLicense": "CC0-1.0",
        "documentNamespace": (
            "https://elba.world/spdx/elba-world-v3/"
            f"{subject['source']['commit']}/{canonical_sha256(environment)}"
        ),
        "name": "ELBA WORLD V3 complete implementation candidate SBOM",
        "packages": packages,
        "relationships": relationships,
        "spdxVersion": "SPDX-2.3",
    }


def load_registers(root: Path) -> dict[str, dict[str, Any]]:
    values: dict[str, dict[str, Any]] = {}
    expected_schemas = {
        "claim_register": "ELBA-V3-WP19-CLAIM-REGISTER-1",
        "limitations_register": "ELBA-V3-WP19-LIMITATIONS-REGISTER-1",
        "ungranted_authority_list": "ELBA-V3-WP19-UNGRANTED-AUTHORITY-LIST-1",
    }
    for name, relative_path in REGISTER_PATHS.items():
        document = load_json(root / relative_path)
        if (
            document.get("schema") != expected_schemas[name]
            or document.get("authority_effect") != "NONE"
        ):
            raise ReleaseError(f"release register claims authority: {relative_path}")
        values[name] = document
    claims = values["claim_register"]
    if not claims.get("permitted_claims") or not claims.get("prohibited_claims"):
        raise ReleaseError("release claim register is incomplete")
    if not values["limitations_register"].get("limitations"):
        raise ReleaseError("release limitations register is incomplete")
    authorities = values["ungranted_authority_list"]
    required_authorities = {
        "A0_ACTIVATION_AUTHORIZED",
        "ACTUAL_REPLACEMENT_AUTHORITY",
        "CANON_ADVANCEMENT_AUTHORITY",
        "OFFICIAL_EXECUTION_AUTHORITY",
        "PRODUCTION_INSTALL_AUTHORITY",
        "PUBLICATION_AUTHORITY",
        "QUALIFICATION_GRANT",
        "RELEASE_SIGNING_AUTHORITY",
    }
    if (
        authorities.get("status") != "NOT_AUTHORIZED_IN_CURRENT_ROUND"
        or not required_authorities.issubset(set(authorities.get("authorities", [])))
    ):
        raise ReleaseError("ungranted-authority register is not fail-closed")
    return values


def one_byte_mutation_matrix(category_payloads: Mapping[str, bytes]) -> list[dict[str, Any]]:
    required = {"configuration", "contract", "dependency", "gui_package", "model", "source"}
    if set(category_payloads) != required:
        raise ReleaseError("one-byte mutation matrix category set is inexact")
    results: list[dict[str, Any]] = []
    for category in sorted(required):
        payload = category_payloads[category]
        if not payload:
            raise ReleaseError(f"one-byte mutation subject is empty: {category}")
        mutated = bytearray(payload)
        mutated[0] ^= 0x01
        expected = sha256_bytes(payload)
        observed = sha256_bytes(bytes(mutated))
        detected = observed != expected
        if not detected:
            raise ReleaseError(f"one-byte mutation was not detected: {category}")
        results.append(
            {
                "category": category,
                "detection": "PASS_REJECTED_HASH_MISMATCH",
                "expected_sha256": expected,
                "mutated_sha256": observed,
                "mutation_offset": 0,
                "write_scope": "IN_MEMORY_ONLY",
            }
        )
    return results


def _verify_surface_admission(
    expected: Mapping[str, Any],
    rows: Sequence[Mapping[str, Any]],
    label: str,
) -> None:
    if (
        expected.get("artifact_count") != len(rows)
        or expected.get("root_sha256") != member_root(rows)
    ):
        raise ReleaseError(f"{label} release admission root mismatch")


def _verify_payload_admission(payload: bytes, expected_sha256: str, label: str) -> None:
    if sha256_bytes(payload) != expected_sha256:
        raise ReleaseError(f"{label} release admission payload mismatch")


def verify_release_admission_inputs(
    surfaces: Mapping[str, Mapping[str, Any]],
    control: Mapping[str, Any],
) -> None:
    for category, surface_name in sorted(RELEASE_ADMISSION_SURFACES.items()):
        surface = surfaces[surface_name]
        rows = surface.get("artifact_manifest")
        if not isinstance(rows, list):
            raise ReleaseError(f"{category} release admission manifest is absent")
        _verify_surface_admission(surface, rows, category)
    candidate_payload = control.get("_candidate_payload_bytes")
    if not isinstance(candidate_payload, bytes) or not candidate_payload:
        raise ReleaseError("GUI candidate admission payload is absent")
    _verify_payload_admission(
        candidate_payload,
        str(control["candidate"]["sha256"]),
        "gui_package",
    )


def one_byte_surface_mutation_matrix(
    root: Path,
    surfaces: Mapping[str, Mapping[str, Any]],
    control: Mapping[str, Any],
) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for category, surface_name in sorted(RELEASE_ADMISSION_SURFACES.items()):
        surface = surfaces[surface_name]
        rows = [dict(item) for item in surface["artifact_manifest"]]
        _verify_surface_admission(surface, rows, category)
        selected_index: int | None = None
        selected_payload = b""
        for index, row in enumerate(rows):
            object_id = str(row.get("git_blob", ""))
            if not HEX40.fullmatch(object_id):
                raise ReleaseError(f"one-byte mutation subject has no Git blob: {category}")
            payload = _git(root, "cat-file", "blob", object_id, binary=True)
            assert isinstance(payload, bytes)
            if payload:
                selected_index = index
                selected_payload = payload
                break
        if selected_index is None:
            raise ReleaseError(f"one-byte mutation surface has no nonempty member: {category}")
        if sha256_bytes(selected_payload) != rows[selected_index]["sha256"]:
            raise ReleaseError(f"one-byte mutation subject drifted before test: {category}")
        mutated = bytearray(selected_payload)
        mutated[0] ^= 0x01
        rows[selected_index]["sha256"] = sha256_bytes(bytes(mutated))
        expected_root = str(surface["root_sha256"])
        mutated_root = member_root(rows)
        try:
            _verify_surface_admission(surface, rows, category)
        except ReleaseError as error:
            verifier_error = str(error)
        else:
            raise ReleaseError(f"one-byte surface mutation passed admission: {category}")
        results.append(
            {
                "category": category,
                "detection": "PASS_ADMISSION_VERIFIER_REJECTED_ONE_BYTE_MUTATION",
                "expected_root_sha256": expected_root,
                "mutated_root_sha256": mutated_root,
                "mutation_offset": 0,
                "subject_path": rows[selected_index]["path"],
                "verifier_error": verifier_error,
                "write_scope": "IN_MEMORY_ONLY",
            }
        )
    candidate_payload = control.get("_candidate_payload_bytes")
    if not isinstance(candidate_payload, bytes) or not candidate_payload:
        raise ReleaseError("GUI candidate is empty")
    candidate_mutated = bytearray(candidate_payload)
    candidate_mutated[0] ^= 0x01
    candidate_sha = sha256_bytes(candidate_payload)
    mutated_candidate_sha = sha256_bytes(bytes(candidate_mutated))
    _verify_payload_admission(
        candidate_payload, str(control["candidate"]["sha256"]), "gui_package"
    )
    try:
        _verify_payload_admission(
            bytes(candidate_mutated), str(control["candidate"]["sha256"]), "gui_package"
        )
    except ReleaseError as error:
        verifier_error = str(error)
    else:
        raise ReleaseError("one-byte GUI package mutation passed admission")
    results.append(
        {
            "category": "gui_package",
            "detection": "PASS_ADMISSION_VERIFIER_REJECTED_ONE_BYTE_MUTATION",
            "expected_sha256": candidate_sha,
            "mutated_sha256": mutated_candidate_sha,
            "mutation_offset": 0,
            "subject_path": control["candidate"]["path"],
            "verifier_error": verifier_error,
            "write_scope": "IN_MEMORY_ONLY",
        }
    )
    if {item["category"] for item in results} != {
        "configuration",
        "contract",
        "dependency",
        "gui_package",
        "model",
        "source",
    }:
        raise ReleaseError("one-byte surface mutation coverage is inexact")
    return sorted(results, key=lambda item: str(item["category"]))


def _recorded_size(record: Mapping[str, Any]) -> int:
    value = record.get("bytes", record.get("size"))
    if not isinstance(value, int) or value < 0:
        raise ReleaseError("recorded artifact size is invalid")
    return value


def _validate_recorded_checkout_projection(
    record: Mapping[str, Any],
    committed: bytes,
    label: str,
) -> str:
    expected_sha = str(record.get("sha256", ""))
    expected_size = _recorded_size(record)
    if not HEX64.fullmatch(expected_sha):
        raise ReleaseError(f"{label} has an invalid recorded hash")
    if len(committed) == expected_size and sha256_bytes(committed) == expected_sha:
        return "EXACT_GIT_BLOB_BYTES"
    path_text = str(record.get("path", ""))
    if path_text not in WP18_ALLOWED_CRLF_CHECKOUT_PROJECTION_PATHS:
        raise ReleaseError(f"{label} is not an allowed historical checkout projection")
    if b"\r" in committed or b"\n" not in committed:
        raise ReleaseError(f"{label} is not a canonical LF-only text blob")
    crlf_projection = committed.replace(b"\n", b"\r\n")
    if len(crlf_projection) == expected_size and sha256_bytes(crlf_projection) == expected_sha:
        return "GIT_TEXT_CRLF_CHECKOUT_PROJECTION"
    raise ReleaseError(f"{label} is not derivable from its generation commit blob")


def _validate_historical_artifacts(
    root: Path,
    generation_tree: Mapping[str, tuple[str, str]],
    artifacts: Sequence[Mapping[str, Any]],
    label: str,
    blob_cache: dict[str, bytes],
) -> dict[str, Any]:
    projections = {"EXACT_GIT_BLOB_BYTES": 0, "GIT_TEXT_CRLF_CHECKOUT_PROJECTION": 0}
    paths: set[str] = set()
    git_blob_rows: list[dict[str, Any]] = []
    for item in artifacts:
        if not isinstance(item, Mapping):
            raise ReleaseError(f"{label} contains a malformed artifact")
        path_text = str(item.get("path", ""))
        if not path_text or path_text in paths:
            raise ReleaseError(f"{label} contains an empty or duplicate path")
        paths.add(path_text)
        entry = generation_tree.get(path_text)
        if entry is None:
            raise ReleaseError(f"{label} path is absent from the WP18 generation commit: {path_text}")
        _, object_id = entry
        committed = blob_cache.get(object_id)
        if committed is None:
            committed = _git(root, "cat-file", "blob", object_id, binary=True)
            assert isinstance(committed, bytes)
            blob_cache[object_id] = committed
        projection = _validate_recorded_checkout_projection(
            item, committed, f"{label}/{path_text}"
        )
        projections[projection] += 1
        git_blob_rows.append(
            {"path": path_text, "sha256": sha256_bytes(committed), "size": len(committed)}
        )
    return {
        "artifact_count": len(artifacts),
        "checkout_projection_counts": projections,
        "generation_git_blob_root_sha256": member_root(git_blob_rows),
        "status": "PASS_GENERATION_COMMIT_BLOBS_RECONCILED",
    }


def _validate_selector_root(
    root_record: Mapping[str, Any],
    artifacts: Sequence[Mapping[str, Any]],
    label: str,
) -> None:
    if (
        root_record.get("artifact_count") != len(artifacts)
        or root_record.get("root_sha256") != member_root(artifacts)
    ):
        raise ReleaseError(f"WP18 selector root is inconsistent: {label}")


def _source_delta_manifest(root: Path, before: str, after: str) -> list[dict[str, Any]]:
    output = str(
        _git(
            root,
            "diff",
            "--name-status",
            "--no-renames",
            before,
            after,
            "--",
            *SOURCE_SCOPES,
        )
    )
    before_tree = _commit_tree(root, before, SOURCE_SCOPES)
    after_tree = _commit_tree(root, after, SOURCE_SCOPES)
    rows: list[dict[str, Any]] = []
    for line in output.splitlines():
        status, separator, path_text = line.partition("\t")
        path_text = path_text.replace("\\", "/")
        if separator != "\t" or status not in {"A", "D", "M"} or not path_text:
            raise ReleaseError(f"unsupported WP19 successor delta row: {line!r}")
        before_entry = before_tree.get(path_text)
        after_entry = after_tree.get(path_text)
        if status == "A" and (before_entry is not None or after_entry is None):
            raise ReleaseError(f"invalid added successor path: {path_text}")
        if status == "D" and (before_entry is None or after_entry is not None):
            raise ReleaseError(f"invalid deleted successor path: {path_text}")
        if status == "M" and (before_entry is None or after_entry is None):
            raise ReleaseError(f"invalid modified successor path: {path_text}")
        rows.append(
            {
                "generation_git_blob": before_entry[1] if before_entry else None,
                "path": path_text,
                "source_git_blob": after_entry[1] if after_entry else None,
                "status": status,
            }
        )
    return sorted(rows, key=lambda item: str(item["path"]))


def validate_handoff_roots(
    root: Path,
    wp18: Mapping[str, Any],
    surfaces: Mapping[str, Mapping[str, Any]],
    subject: Mapping[str, Any],
) -> dict[str, Any]:
    """Bind the immutable WP18 snapshot and the exact post-WP18 successor separately."""

    roots = wp18["handoff"]["binding_roots"]
    architecture = wp18["documents"]["architecture_conformance"]
    subject_manifest = wp18["documents"]["qualification_subject_manifest"]
    generation = architecture.get("generation_source")
    if not isinstance(generation, dict) or generation != subject_manifest.get("generation_source"):
        raise ReleaseError("WP18 generation-source records are inconsistent")
    if (
        generation.get("commit") != WP18_GENERATION_COMMIT
        or generation.get("tree") != WP18_GENERATION_TREE
        or generation.get("relevant_worktree_clean") is not True
        or str(_git(root, "rev-parse", f"{WP18_GENERATION_COMMIT}^{{tree}}"))
        != WP18_GENERATION_TREE
    ):
        raise ReleaseError("WP18 generation source exact commit/tree binding is invalid")
    generated_time = datetime.fromisoformat(
        str(_git(root, "show", "-s", "--format=%cI", WP18_GENERATION_COMMIT))
    ).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if generated_time != generation.get("commit_time_utc"):
        raise ReleaseError("WP18 generation source time binding is invalid")
    if not _git_success(root, "merge-base", "--is-ancestor", WP18_GENERATION_COMMIT, WP18_COMMIT):
        raise ReleaseError("WP18 generation source is not an ancestor of the accepted checkpoint")
    relevant_pathspec = generation.get("relevant_pathspec")
    if not isinstance(relevant_pathspec, list) or not all(
        isinstance(item, str) and item for item in relevant_pathspec
    ):
        raise ReleaseError("WP18 generation source pathspec is malformed")
    if not _git_success(
        root,
        "diff",
        "--quiet",
        WP18_GENERATION_COMMIT,
        WP18_COMMIT,
        "--",
        *relevant_pathspec,
    ):
        raise ReleaseError("WP18 relevant source changed before its acceptance checkpoint")

    source = architecture.get("complete_implementation_source")
    python_tests = architecture.get("complete_python_test_suite")
    dotnet_tests = architecture.get("dotnet_test_suite")
    environment = subject_manifest.get("environment")
    if not all(isinstance(item, dict) for item in (source, python_tests, dotnet_tests, environment)):
        raise ReleaseError("WP18 selector-bound handoff inputs are malformed")
    source_artifacts = source.get("artifacts")
    python_artifacts = python_tests.get("source_artifacts")
    dotnet_artifacts = dotnet_tests.get("source_artifacts")
    environment_artifacts = environment.get("artifacts")
    if not all(isinstance(item, list) for item in (source_artifacts, python_artifacts, dotnet_artifacts, environment_artifacts)):
        raise ReleaseError("WP18 selector-bound handoff manifests are malformed")
    _validate_selector_root(roots["source_root"], source_artifacts, "source_root")
    _validate_selector_root(roots["python_test_root"], python_artifacts, "python_test_root")
    _validate_selector_root(roots["dotnet_test_root"], dotnet_artifacts, "dotnet_test_root")
    if (
        roots["environment_root"].get("artifact_count") != len(environment_artifacts)
        or roots["environment_root"].get("root_sha256") != member_root(environment_artifacts)
        or roots["environment_root"].get("environment_identity_sha256")
        != environment.get("identity_sha256")
    ):
        raise ReleaseError("WP18 environment selector root is inconsistent")
    identity_payload = {
        "artifacts": environment_artifacts,
        "platform_boundary": environment.get("platform_boundary"),
        "toolchain": environment.get("toolchain"),
    }
    if canonical_sha256(identity_payload) != environment.get("identity_sha256"):
        raise ReleaseError("WP18 historical environment identity is inconsistent")

    generation_tree = _commit_tree(root, WP18_GENERATION_COMMIT)
    blob_cache: dict[str, bytes] = {}
    historical_validation: dict[str, Any] = {}
    for name, record in roots.items():
        manifest = record.get("artifact_manifest")
        if manifest is None:
            continue
        if not isinstance(manifest, list):
            raise ReleaseError(f"WP18 handoff manifest is malformed: {name}")
        historical_validation[name] = _validate_historical_artifacts(
            root, generation_tree, manifest, name, blob_cache
        )
    for name, artifacts in (
        ("source_root", source_artifacts),
        ("python_test_root", python_artifacts),
        ("dotnet_test_root", dotnet_artifacts),
    ):
        historical_validation[name] = _validate_historical_artifacts(
            root, generation_tree, artifacts, name, blob_cache
        )
    repository_environment_artifacts = [
        item
        for item in environment_artifacts
        if isinstance(item, Mapping) and not str(item.get("path", "")).startswith("toolchain/")
    ]
    historical_validation["environment_repository_artifacts"] = _validate_historical_artifacts(
        root,
        generation_tree,
        repository_environment_artifacts,
        "environment_root",
        blob_cache,
    )

    source_commit = str(subject["source"]["commit"])
    delta = _source_delta_manifest(root, WP18_GENERATION_COMMIT, source_commit)
    delta_paths = {str(item["path"]) for item in delta}
    immutable_surface_mapping = {
        "configuration_root": "configuration",
        "contract_root": "contracts",
        "dependency_root": "dependencies_handoff",
        "migration_root": "migration_handoff",
        "model_root": "models",
    }
    successor_roots: dict[str, Any] = {}
    for handoff_name, surface_name in immutable_surface_mapping.items():
        historical_manifest = roots[handoff_name].get("artifact_manifest")
        if not isinstance(historical_manifest, list):
            raise ReleaseError(f"WP18 immutable handoff manifest is absent: {handoff_name}")
        historical_paths = {str(item.get("path", "")) for item in historical_manifest}
        current_paths = {
            str(item.get("path", ""))
            for item in surfaces[surface_name]["artifact_manifest"]
        }
        current_manifest = surfaces[surface_name].get("artifact_manifest")
        if (
            not isinstance(current_manifest, list)
            or surfaces[surface_name].get("artifact_count") != len(current_manifest)
            or surfaces[surface_name].get("root_sha256") != member_root(current_manifest)
        ):
            raise ReleaseError(f"WP19 successor surface is internally inconsistent: {surface_name}")
        changed = sorted(delta_paths.intersection(historical_paths | current_paths))
        reconciled_historical_root = historical_validation[handoff_name].get(
            "generation_git_blob_root_sha256"
        )
        if (
            changed
            or historical_paths != current_paths
            or surfaces[surface_name].get("artifact_count") != len(historical_manifest)
            or surfaces[surface_name].get("root_sha256") != reconciled_historical_root
        ):
            raise ReleaseError(
                f"non-GUI WP18 handoff surface changed in the WP19 successor: {handoff_name}"
            )
        successor_roots[handoff_name] = {
            "current_artifact_count": surfaces[surface_name]["artifact_count"],
            "current_root_sha256": surfaces[surface_name]["root_sha256"],
            "historical_artifact_count": roots[handoff_name]["artifact_count"],
            "historical_root_sha256": roots[handoff_name]["root_sha256"],
            "historical_generation_git_blob_root_sha256": reconciled_historical_root,
            "source_delta_count": 0,
            "status": "UNCHANGED_GIT_BLOBS_IDENTITY_BASIS_RECONCILED",
        }
    gui_delta = [
        item
        for item in delta
        if str(item["path"]).startswith("src/dotnet/ElbaWorld.ControlCenter/")
        or str(item["path"]).startswith("packaging/windows/")
    ]
    gui_paths = {str(item["path"]) for item in gui_delta}
    gui_status = {str(item["path"]): str(item["status"]) for item in gui_delta}
    current_gui_manifest = surfaces["gui"].get("artifact_manifest")
    if (
        not isinstance(current_gui_manifest, list)
        or surfaces["gui"].get("artifact_count") != len(current_gui_manifest)
        or surfaces["gui"].get("root_sha256") != member_root(current_gui_manifest)
    ):
        raise ReleaseError("WP19 GUI successor surface is internally inconsistent")
    if (
        gui_paths != WP19_ALLOWED_GUI_SUCCESSOR_PATHS
        or gui_status != WP19_EXPECTED_GUI_SUCCESSOR_STATUS
    ):
        raise ReleaseError(
            "WP19 GUI successor delta is outside the exact release-packaging allowlist"
        )
    successor_roots["gui_root"] = {
        "current_artifact_count": surfaces["gui"]["artifact_count"],
        "current_root_sha256": surfaces["gui"]["root_sha256"],
        "historical_artifact_count": roots["gui_root"]["artifact_count"],
        "historical_root_sha256": roots["gui_root"]["root_sha256"],
        "source_delta": gui_delta,
        "source_delta_count": len(gui_delta),
        "status": "PASS_EXACT_WP19_GUI_PACKAGING_SUCCESSOR_DELTA_BOUND",
    }
    return {
        "binding_root_count": len(roots),
        "binding_roots": roots,
        "environment": environment,
        "generation_source": generation,
        "handoff_sha256": wp18["handoff_sha256"],
        "historical_validation": historical_validation,
        "status": "PASS_WP18_SNAPSHOT_AND_WP19_SUCCESSOR_RECONCILED",
        "successor": {
            "complete_source_root_sha256": surfaces["complete_source"]["root_sha256"],
            "source_commit": source_commit,
            "source_delta": delta,
            "source_delta_count": len(delta),
            "source_delta_sha256": canonical_sha256(delta),
            "source_tree": subject["source"]["tree"],
            "surface_roots": successor_roots,
            "status": "PASS_EXACT_WP19_SUCCESSOR_DELTA_BOUND",
        },
    }


def validate_current_environment(
    root: Path,
    environment: Mapping[str, Any],
    generation_source_commit: str,
    source_commit: str,
) -> dict[str, Any]:
    artifacts = environment.get("artifacts")
    toolchain = environment.get("toolchain")
    if not isinstance(artifacts, list) or not isinstance(toolchain, dict):
        raise ReleaseError("WP18 environment manifest is malformed")
    python_path = Path(sys.executable)
    base_python_path = Path(getattr(sys, "_base_executable", sys.executable))
    dotnet_value = shutil.which("dotnet")
    if dotnet_value is None:
        raise ReleaseError("dotnet is absent from the WP19 verification environment")
    executable_paths = {
        "toolchain/python-executable": python_path,
        "toolchain/python-base-executable": base_python_path,
        "toolchain/dotnet-executable": Path(dotnet_value),
    }
    generation_tree = _commit_tree(root, generation_source_commit)
    source_tree = _commit_tree(root, source_commit)
    current_artifacts: list[dict[str, Any]] = []
    blob_cache: dict[str, bytes] = {}
    for artifact in artifacts:
        if not isinstance(artifact, dict):
            raise ReleaseError("WP18 environment artifact is malformed")
        path_text = str(artifact.get("path", ""))
        if path_text in executable_paths:
            path = executable_paths[path_text]
            if (
                not path.is_file()
                or path.stat().st_size != artifact.get("bytes")
                or sha256_file(path) != artifact.get("sha256")
            ):
                raise ReleaseError(f"WP19 toolchain executable drift: {path_text}")
            current_artifacts.append(dict(artifact))
            continue
        generation_object, generation_blob = _commit_blob(
            root, generation_tree, path_text, "WP18 environment repository artifact"
        )
        _validate_recorded_checkout_projection(
            artifact, generation_blob, f"WP18 environment/{path_text}"
        )
        current_object, current_blob = _commit_blob(
            root, source_tree, path_text, "WP19 environment repository artifact"
        )
        if current_object != generation_object:
            raise ReleaseError(f"WP19 environment repository artifact changed: {path_text}")
        current_artifacts.append(
            {
                "bytes": len(current_blob),
                "kind": artifact.get("kind"),
                "path": path_text,
                "sha256": sha256_bytes(current_blob),
            }
        )
    version = subprocess.run(
        [dotnet_value, "--version"],
        cwd=root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="strict",
        check=False,
    )
    observed_toolchain = {
        "dotnet_sdk_version": version.stdout.strip() if version.returncode == 0 else "",
        "machine": platform.machine(),
        "operating_system": platform.system(),
        "operating_system_release": platform.release(),
        "python_cache_tag": sys.implementation.cache_tag,
        "python_implementation": sys.implementation.name,
        "python_version": platform.python_version(),
    }
    if observed_toolchain != toolchain:
        raise ReleaseError("WP19 toolchain differs from the exact WP18 environment")
    identity_payload = {
        "artifacts": artifacts,
        "platform_boundary": environment.get("platform_boundary"),
        "toolchain": toolchain,
    }
    if canonical_sha256(identity_payload) != environment.get("identity_sha256"):
        raise ReleaseError("WP18 environment identity does not match its manifest")
    current_identity_payload = {
        "artifacts": current_artifacts,
        "platform_boundary": environment.get("platform_boundary"),
        "toolchain": toolchain,
    }
    return {
        "artifacts": current_artifacts,
        "environment_id": "urn:elba:v3:environment:round2-wp19-successor",
        "generation_source_commit": generation_source_commit,
        "historical_identity_sha256": environment.get("identity_sha256"),
        "identity_sha256": canonical_sha256(current_identity_payload),
        "platform_boundary": environment.get("platform_boundary"),
        "source_commit": source_commit,
        "status": "PASS_CURRENT_SOURCE_AND_TOOLCHAIN_ENVIRONMENT_BOUND",
        "toolchain": toolchain,
    }


def evidence_entry_from_bytes(path: str, payload: bytes) -> dict[str, Any]:
    suffix = Path(path).suffix.casefold()
    media_type = {
        ".json": "application/json",
        ".md": "text/markdown",
        ".png": "image/png",
        ".zip": "application/zip",
    }.get(suffix, "application/octet-stream")
    result: dict[str, Any] = {
        "artifact_id": f"urn:elba:v3:evidence:{sha256_bytes(payload)}",
        "bytes": len(payload),
        "media_type": media_type,
        "path": path,
        "sha256": sha256_bytes(payload),
    }
    if suffix == ".json":
        try:
            value = json.loads(payload.decode("utf-8-sig"))
        except (UnicodeError, json.JSONDecodeError) as exc:
            raise ReleaseError(f"evidence JSON is invalid: {path}") from exc
        result["canonical_sha256"] = canonical_sha256(value)
        if isinstance(value, dict):
            result["official"] = value.get("official")
            result["schema"] = value.get("schema")
            result["status"] = value.get("status")
    return result


def evidence_payloads(
    root: Path,
    virtual_outputs: Mapping[str, bytes] | None = None,
    *,
    exclude_release_manifest: bool,
) -> dict[str, bytes]:
    """Return the exact evidence byte surface without ever hashing the index itself."""

    virtual = dict(virtual_outputs or {})
    index_path = "evidence/EVIDENCE_INDEX.json"
    manifest_path = RELEASE_OUTPUTS["release_candidate_manifest"]
    result: dict[str, bytes] = {}
    virtual_paths = set(virtual)
    for path in (root / "evidence").rglob("*"):
        if not path.is_file():
            continue
        _reject_reparse_chain(path, root)
        path_text = relative(path, root)
        if any(part.startswith(".release.partial-") for part in path.relative_to(root / "evidence").parts):
            raise ReleaseError(f"stale partial release evidence must be reconciled: {path_text}")
        if path_text == index_path or (
            path.parent == root / "evidence"
            and path.name.startswith(".EVIDENCE_INDEX.json.partial-")
        ):
            continue
        if path_text in virtual_paths:
            continue
        if exclude_release_manifest and path_text == manifest_path:
            continue
        result[path_text] = path.read_bytes()
    for path_text, payload in virtual.items():
        if not path_text.startswith("evidence/release/"):
            raise ReleaseError(f"virtual release output escaped release evidence: {path_text}")
        if exclude_release_manifest and path_text == manifest_path:
            continue
        result[path_text] = payload
    folded: dict[str, str] = {}
    for path_text in result:
        key = path_text.casefold()
        if key in folded and folded[key] != path_text:
            raise ReleaseError(
                f"case-insensitive evidence path collision: {folded[key]} vs {path_text}"
            )
        folded[key] = path_text
    return dict(sorted(result.items(), key=lambda item: item[0].casefold()))


def evidence_projection(
    root: Path,
    virtual_outputs: Mapping[str, bytes],
) -> dict[str, Any]:
    payloads = evidence_payloads(
        root,
        virtual_outputs,
        exclude_release_manifest=True,
    )
    rows = [
        {"path": path, "sha256": sha256_bytes(payload), "size": len(payload)}
        for path, payload in payloads.items()
    ]
    return {
        "artifact_count": len(rows),
        "artifact_manifest": rows,
        "excluded_paths": [
            "evidence/EVIDENCE_INDEX.json",
            RELEASE_OUTPUTS["release_candidate_manifest"],
        ],
        "projection": "ALL_EVIDENCE_BYTES_EXCEPT_INDEX_AND_RELEASE_MANIFEST",
        "root_algorithm": "RFC8785_SHA256_OF_ORDERED_PATH_SHA256_RECORDS",
        "root_sha256": member_root(rows),
    }


def expected_final_evidence_index(
    root: Path,
    virtual_outputs: Mapping[str, bytes] | None = None,
) -> dict[str, Any]:
    payloads = evidence_payloads(
        root,
        virtual_outputs,
        exclude_release_manifest=False,
    )
    entries = [evidence_entry_from_bytes(path, payload) for path, payload in payloads.items()]
    manifest_path = RELEASE_OUTPUTS["release_candidate_manifest"]
    preterminal_entries = [item for item in entries if item["path"] != manifest_path]
    preterminal_root = canonical_sha256(
        [{"path": item["path"], "sha256": item["sha256"]} for item in preterminal_entries]
    )
    manifest_entry = next((item for item in entries if item["path"] == manifest_path), None)
    if manifest_entry is None:
        terminal_layer: dict[str, Any] = {
            "included_paths": [],
            "status": "NO_TERMINAL_RELEASE_LAYER_IN_WP18",
        }
        phase = "WP18"
    else:
        terminal_layer = {
            "binding_field": "evidence_preterminal_content_root_sha256",
            "included_paths": [manifest_path],
            "release_manifest_sha256": manifest_entry["sha256"],
            "status": "ACYCLIC_TERMINAL_LAYER_BOUND",
        }
        phase = "WP19"
    release_count = sum(
        item["path"].startswith("evidence/release/") for item in entries
    )
    return {
        "authority_disclaimer": {
            "implementation_evidence_grants_activation": False,
            "implementation_evidence_grants_canon": False,
            "implementation_evidence_grants_official_execution": False,
            "implementation_evidence_grants_publication": False,
            "implementation_evidence_grants_qualification": False,
        },
        "content_root_sha256": canonical_sha256(
            [{"path": item["path"], "sha256": item["sha256"]} for item in entries]
        ),
        "completion_phase": phase,
        "completion_basis": {
            "candidate_artifact_count": 23,
            "fixed_artifact_paths": sorted(WP18_REQUIRED_FIXED_PATHS),
            "primary_profile_artifact_count": 5,
            "release_artifact_count": release_count,
            "status": "EXACT_PHASE_COMPLETION_CONTRACT_SATISFIED",
        },
        "entries": entries,
        "entry_count": len(entries),
        "preterminal_content_root_sha256": preterminal_root,
        "schema": "ELBA-V3-EVIDENCE-INDEX-2",
        "status": "COMPLETE",
        "terminal_layer": terminal_layer,
        "version": "2.0.0",
    }


def verify_final_evidence_index(root: Path) -> dict[str, Any]:
    path = root / "evidence/EVIDENCE_INDEX.json"
    if not path.is_file():
        raise ReleaseError("final evidence index is absent")
    expected = pretty_json_bytes(expected_final_evidence_index(root))
    actual = path.read_bytes()
    if actual != expected:
        raise ReleaseError("final evidence index does not close over exact evidence bytes")
    document = json.loads(actual.decode("utf-8"))
    manifest_path = RELEASE_OUTPUTS["release_candidate_manifest"]
    manifest = root / manifest_path
    if (
        document.get("schema") != "ELBA-V3-EVIDENCE-INDEX-2"
        or document.get("completion_phase") != "WP19"
        or document.get("status") != "COMPLETE"
        or document.get("preterminal_content_root_sha256")
        != load_json(manifest).get("evidence_preterminal_content_root_sha256")
    ):
        raise ReleaseError("final evidence index terminal-layer semantics are invalid")
    indexed = {item["path"]: item for item in document["entries"]}
    if (
        manifest_path not in indexed
        or indexed[manifest_path]["sha256"] != sha256_file(manifest)
    ):
        raise ReleaseError("final evidence index does not bind the release manifest")
    return {
        "content_root_sha256": document["content_root_sha256"],
        "preterminal_content_root_sha256": document["preterminal_content_root_sha256"],
        "entry_count": document["entry_count"],
        "path": "evidence/EVIDENCE_INDEX.json",
        "sha256": sha256_bytes(actual),
        "status": "PASS_COMPLETE_INDEX_CLOSURE",
    }


def full_release_identity_from_payloads(
    payloads: Mapping[str, bytes],
) -> dict[str, Any]:
    expected_paths = {"evidence/EVIDENCE_INDEX.json", *RELEASE_OUTPUTS.values()}
    if set(payloads) != expected_paths:
        raise ReleaseError("full-release identity has an inexact artifact set")
    rows = [
        _release_artifact(path, payloads[path])
        for path in sorted(expected_paths)
    ]
    manifest = json.loads(
        payloads[RELEASE_OUTPUTS["release_candidate_manifest"]].decode("utf-8")
    )
    index = json.loads(payloads["evidence/EVIDENCE_INDEX.json"].decode("utf-8"))
    release_content_root = manifest.get("release_content_root_sha256")
    evidence_content_root = index.get("content_root_sha256")
    if (
        manifest.get("status") != "READY_FOR_SEPARATELY_GOVERNED_RELEASE_REVIEW"
        or index.get("status") != "COMPLETE"
        or index.get("completion_phase") != "WP19"
        or not HEX64.fullmatch(str(release_content_root or ""))
        or not HEX64.fullmatch(str(evidence_content_root or ""))
    ):
        raise ReleaseError("full-release identity contains invalid terminal documents")
    return {
        "status": "PASS_FULL_RELEASE_EVIDENCE_GENERATED_AND_CHECKED",
        "artifact_count": len(rows),
        "artifact_manifest": rows,
        "artifact_root_sha256": member_root(rows),
        "release_manifest_sha256": sha256_bytes(
            payloads[RELEASE_OUTPUTS["release_candidate_manifest"]]
        ),
        "sbom_sha256": sha256_bytes(payloads[RELEASE_OUTPUTS["sbom"]]),
        "evidence_index_sha256": sha256_bytes(
            payloads["evidence/EVIDENCE_INDEX.json"]
        ),
        "evidence_index_content_root_sha256": evidence_content_root,
        "release_content_root_sha256": release_content_root,
    }


def current_full_release_identity(root: Path) -> dict[str, Any]:
    paths = {"evidence/EVIDENCE_INDEX.json", *RELEASE_OUTPUTS.values()}
    payloads: dict[str, bytes] = {}
    for path_text in paths:
        path = require_within(root / path_text, root, must_exist=True)
        if not path.is_file():
            raise ReleaseError(f"full-release artifact is absent: {path_text}")
        payloads[path_text] = path.read_bytes()
    return full_release_identity_from_payloads(payloads)


def _normalized_full_release_identity(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ReleaseError("full-release run identity is not an object")
    expected_keys = {
        "status",
        "artifact_count",
        "artifact_manifest",
        "artifact_root_sha256",
        "release_manifest_sha256",
        "sbom_sha256",
        "evidence_index_sha256",
        "evidence_index_content_root_sha256",
        "release_content_root_sha256",
    }
    rows = value.get("artifact_manifest")
    expected_paths = sorted({"evidence/EVIDENCE_INDEX.json", *RELEASE_OUTPUTS.values()})
    if (
        set(value) != expected_keys
        or value.get("status") != "PASS_FULL_RELEASE_EVIDENCE_GENERATED_AND_CHECKED"
        or value.get("artifact_count") != len(expected_paths)
        or not isinstance(rows, list)
        or len(rows) != len(expected_paths)
    ):
        raise ReleaseError("full-release run identity shape is invalid")
    normalized_rows: list[dict[str, Any]] = []
    for expected_path, row in zip(expected_paths, rows, strict=True):
        if (
            not isinstance(row, dict)
            or set(row) != {"path", "sha256", "size"}
            or row.get("path") != expected_path
            or not isinstance(row.get("size"), int)
            or row["size"] < 0
            or not HEX64.fullmatch(str(row.get("sha256", "")))
        ):
            raise ReleaseError("full-release artifact manifest is invalid")
        normalized_rows.append(
            {"path": expected_path, "sha256": row["sha256"], "size": row["size"]}
        )
    by_path = {row["path"]: row for row in normalized_rows}
    dedicated = {
        "release_manifest_sha256": RELEASE_OUTPUTS["release_candidate_manifest"],
        "sbom_sha256": RELEASE_OUTPUTS["sbom"],
        "evidence_index_sha256": "evidence/EVIDENCE_INDEX.json",
    }
    if (
        value.get("artifact_root_sha256") != member_root(normalized_rows)
        or any(value.get(name) != by_path[path]["sha256"] for name, path in dedicated.items())
        or any(
            not HEX64.fullmatch(str(value.get(name, "")))
            for name in (
                "evidence_index_content_root_sha256",
                "release_content_root_sha256",
            )
        )
    ):
        raise ReleaseError("full-release run identity hashes are inconsistent")
    return {
        "status": value["status"],
        "artifact_count": len(normalized_rows),
        "artifact_manifest": normalized_rows,
        "artifact_root_sha256": value["artifact_root_sha256"],
        "release_manifest_sha256": value["release_manifest_sha256"],
        "sbom_sha256": value["sbom_sha256"],
        "evidence_index_sha256": value["evidence_index_sha256"],
        "evidence_index_content_root_sha256": value[
            "evidence_index_content_root_sha256"
        ],
        "release_content_root_sha256": value["release_content_root_sha256"],
    }


def validate_full_release_reproduction_input(
    path: Path,
    root: Path,
    subject: Mapping[str, Any],
    clean_input_artifact: Mapping[str, Any],
    expected_identity: Mapping[str, Any],
) -> dict[str, Any]:
    document, input_artifact, _ = load_json_artifact(path, root)
    runs = document.get("runs")
    expected_document_keys = {
        "schema",
        "status",
        "source_commit",
        "source_tree",
        "clean_build_input",
        "runs",
        "exact_release_document_set_equal",
        "release_manifest_equal",
        "sbom_equal",
        "evidence_index_equal",
        "release_content_root_equal",
        "official",
        "authority_effect",
    }
    if (
        document.get("schema") != "ELBA-V3-WP19-FULL-RELEASE-REPRODUCIBILITY-1"
        or document.get("status")
        != "PASS_TWO_CLEAN_CHECKOUT_FULL_RELEASE_EVIDENCE_REPRODUCED"
        or document.get("source_commit") != subject["source"]["commit"]
        or document.get("source_tree") != subject["source"]["tree"]
        or document.get("clean_build_input") != clean_input_artifact
        or document.get("exact_release_document_set_equal") is not True
        or document.get("release_manifest_equal") is not True
        or document.get("sbom_equal") is not True
        or document.get("evidence_index_equal") is not True
        or document.get("release_content_root_equal") is not True
        or document.get("official") is not False
        or document.get("authority_effect") != "NONE"
        or set(document) != expected_document_keys
        or not isinstance(runs, list)
        or len(runs) != 2
    ):
        raise ReleaseError("full-release reproduction witness is invalid")
    run_ids: list[str] = []
    identities: list[dict[str, Any]] = []
    for run in runs:
        if not isinstance(run, dict) or set(run) != {"run_id", "release_identity"}:
            raise ReleaseError("full-release reproduction run is invalid")
        run_ids.append(str(run.get("run_id")))
        identities.append(_normalized_full_release_identity(run.get("release_identity")))
    if run_ids != ["clean-clone-a", "clean-clone-b"]:
        raise ReleaseError("full-release reproduction run identities are inexact")
    normalized_expected = _normalized_full_release_identity(dict(expected_identity))
    if identities[0] != identities[1]:
        raise ReleaseError("full-release reproduction runs diverged")
    if identities[0] != normalized_expected:
        raise ReleaseError("full-release reproduction witness differs from current evidence")
    return {
        "schema": document["schema"],
        "status": document["status"],
        "source_commit": document["source_commit"],
        "source_tree": document["source_tree"],
        "clean_build_input": dict(clean_input_artifact),
        "runs": [
            {"run_id": run_id, "release_identity": identity}
            for run_id, identity in zip(run_ids, identities, strict=True)
        ],
        "exact_release_document_set_equal": True,
        "release_manifest_equal": True,
        "sbom_equal": True,
        "evidence_index_equal": True,
        "release_content_root_equal": True,
        "official": False,
        "authority_effect": "NONE",
        "input_artifact": input_artifact,
    }


def release_reproduction_tag_projection(
    reproduction: Mapping[str, Any],
) -> dict[str, Any]:
    projection = {
        key: value for key, value in reproduction.items() if key != "input_artifact"
    }
    if set(projection) != {
        "schema",
        "status",
        "source_commit",
        "source_tree",
        "clean_build_input",
        "runs",
        "exact_release_document_set_equal",
        "release_manifest_equal",
        "sbom_equal",
        "evidence_index_equal",
        "release_content_root_equal",
        "official",
        "authority_effect",
    }:
        raise ReleaseError("release-reproduction tag projection is inexact")
    return projection


def _release_artifact(path: str, payload: bytes) -> dict[str, Any]:
    return {"path": path, "sha256": sha256_bytes(payload), "size": len(payload)}


def build_release_documents(
    root: Path,
    subject: Mapping[str, Any],
    source_rows: Sequence[Mapping[str, Any]],
    surfaces: Mapping[str, Mapping[str, Any]],
    wp18: Mapping[str, Any],
    handoff: Mapping[str, Any],
    control: Mapping[str, Any],
    migration: Mapping[str, Any],
    python_wheel: Mapping[str, Any],
    rollback: Mapping[str, Any],
    migration_receipt: Mapping[str, Any],
    clean_receipt: Mapping[str, Any],
    registers: Mapping[str, Mapping[str, Any]],
    mutation_results: Sequence[Mapping[str, Any]],
) -> dict[str, bytes]:
    environment = handoff["current_environment"]
    source_manifest = {
        "schema": "ELBA-V3-WP19-SOURCE-MANIFEST-1",
        "status": "PASS_EXACT_COMMITTED_SOURCE_BOUND",
        "subject": subject,
        "committed_member_count": len(source_rows),
        "surfaces": surfaces,
        "source_identity_basis": "COMMITTED_GIT_BLOBS_WITH_GIT_CLEAN_WORKTREE",
        "working_source_git_clean": True,
        "wp18_handoff_roots": handoff["binding_roots"],
        "wp18_handoff_sha256": handoff["handoff_sha256"],
        "wp18_historical_validation": handoff["historical_validation"],
        "wp18_to_wp19_successor_reconciliation": handoff["successor"],
        "pre_wp19_evidence_baseline": wp18["pre_wp19_evidence_baseline"],
        "authority_effect": "NONE",
    }
    control_manifest = {
        "schema": "ELBA-V3-WP19-CONTROL-CENTER-COMPONENT-MANIFEST-1",
        "status": "PASS_COMPONENT_HASH_AND_ISOLATED_LIFECYCLE_BOUND",
        "component_role": "WP16_GUI_AND_CONTROL_CENTER_COMPONENT_ONLY",
        "component_acceptance_tag": control["component_acceptance_tag"],
        "candidate": control["candidate"],
        "candidate_id": control["candidate_id"],
        "candidate_manifest_sha256": control["candidate_manifest_sha256"],
        "candidate_payload_sha256": control["candidate_payload_sha256"],
        "internal_runtime_manifest_sha256": control["internal_runtime_manifest_sha256"],
        "internal_sbom_sha256": control["internal_sbom_sha256"],
        "internal_source_manifest_sha256": control["internal_source_manifest_sha256"],
        "internal_rollback_metadata_sha256": control["internal_rollback_metadata_sha256"],
        "build_receipt": control["build_receipt"],
        "rehearsal_receipt": control["rehearsal_receipt"],
        "security_receipt": control["security_receipt"],
        "activation_authorized": False,
        "production_write": False,
        "authority_effect": "NONE",
    }
    runtime_manifest = {
        "schema": "ELBA-V3-WP19-RUNTIME-MANIFEST-1",
        "status": "PASS_RUNTIME_IDENTITIES_BOUND",
        "source_subject": subject["source"],
        "complete_source_root_sha256": surfaces["complete_source"]["root_sha256"],
        "contract_root_sha256": surfaces["contracts"]["root_sha256"],
        "model_root_sha256": surfaces["models"]["root_sha256"],
        "control_center_candidate_sha256": control["candidate"]["sha256"],
        "control_center_runtime": control["internal_runtime_manifest"],
        "environment_identity_sha256": environment["identity_sha256"],
        "official_execution": False,
        "activation_authorized": False,
        "authority_effect": "NONE",
    }
    migration_manifest = {
        "schema": "ELBA-V3-WP19-MIGRATION-PACKAGE-MANIFEST-1",
        "status": "PASS_DETERMINISTIC_NONOFFICIAL_PACKAGE",
        "package": migration,
        "migration_source_root_sha256": surfaces["migration"]["root_sha256"],
        "dry_run_result_sha256": migration_receipt["normalized_result_sha256"],
        "official": False,
        "production_write": False,
        "authority_effect": "NONE",
    }
    rollback_manifest = {
        "schema": "ELBA-V3-WP19-ROLLBACK-PACKAGE-MANIFEST-1",
        "status": "PASS_ROLLBACK_IDENTITIES_BOUND",
        "control_center_candidate_sha256": control["candidate"]["sha256"],
        "control_center_rollback_metadata_sha256": control["internal_rollback_metadata_sha256"],
        "migration_package_sha256": migration["archive_sha256"],
        "package": rollback,
        "source_subject": subject["source"],
        "wp18_predecessor": subject["predecessor"],
        "procedures": [
            _artifact_row(root / path, root=root)
            for path in PROCEDURE_PATHS
            if Path(path).name in {"ROLLBACK.md", "UNINSTALL.md"}
        ],
        "production_pointer_switch_authorized": False,
        "authority_effect": "NONE",
    }
    rollback_rehearsal = {
        "schema": "ELBA-V3-WP19-ROLLBACK-REHEARSAL-1",
        "status": "PASS_ISOLATED_INSTALL_UNINSTALL_ROLLBACK",
        "candidate_sha256": control["candidate"]["sha256"],
        "install": control["rehearsal"]["install"],
        "rollback": control["rehearsal"]["rollback"],
        "uninstall": control["rehearsal"]["uninstall"],
        "migration_dry_run": migration_receipt["status"],
        "isolated_scope": "RUNTIME_SCRATCH_ONLY",
        "production_write": False,
        "production_pointer_changed": False,
        "activation_authorized": False,
        "official": False,
        "authority_effect": "NONE",
    }
    package_manifest = {
        "schema": "ELBA-V3-WP19-PACKAGE-MANIFEST-1",
        "status": "PASS_COMPONENT_PACKAGES_BOUND",
        "source_subject": subject["source"],
        "packages": [
            {
                "kind": "PYTHON_WHEEL",
                "path": python_wheel["path"],
                "sha256": python_wheel["sha256"],
                "size": python_wheel["size"],
                "member_root_sha256": python_wheel["member_root_sha256"],
            },
            {
                "kind": "CONTROL_CENTER_GUI_COMPONENT",
                **control["candidate"],
                "candidate_id": control["candidate_id"],
            },
            {
                "kind": "MIGRATION_COMPATIBILITY_COMPONENT",
                "path": migration["archive_path"],
                "sha256": migration["archive_sha256"],
                "size": migration["archive_size"],
            },
            {
                "kind": "ROLLBACK_COMPONENT",
                "path": rollback["archive_path"],
                "sha256": rollback["archive_sha256"],
                "size": rollback["archive_size"],
                "member_root_sha256": rollback["member_root_sha256"],
            },
        ],
        "complete_source_root_sha256": surfaces["complete_source"]["root_sha256"],
        "dependency_root_sha256": surfaces["dependencies"]["root_sha256"],
        "environment_identity_sha256": environment["identity_sha256"],
        "release_signing_status": "NOT_AVAILABLE",
        "activation_authorized": False,
        "authority_effect": "NONE",
    }
    clean_document = {
        "schema": "ELBA-V3-WP19-CLEAN-BUILD-RECEIPT-2",
        "status": "PASS_TWO_CLEAN_CHECKOUT_BUILD_PRODUCTS_AND_ONE_BYTE_MUTATIONS",
        "clean_checkout_verification": clean_receipt,
        "mutation_verification": list(mutation_results),
        "mutation_category_count": len(mutation_results),
        "source_subject": subject["source"],
        "official": False,
        "authority_effect": "NONE",
    }
    activation_matrix = {
        "schema": "ELBA-V3-WP19-ACTIVATION-GATE-MATRIX-1",
        "status": "ENGINEERING_CANDIDATE_COMPLETE_EXTERNAL_GATES_FAIL_CLOSED",
        "sections": {
            "implementation_complete": {
                "granted": True,
                "status": "PASS_EXACT_WP19_IMPLEMENTATION_CANDIDATE",
                "basis": [
                    "WP18_ANNOTATED_PREDECESSOR",
                    "TWO_CLEAN_CHECKOUTS_REPRODUCED",
                    "SOURCE_MIGRATION_GUI_AND_EVIDENCE_IDENTITIES_BOUND",
                    "ISOLATED_INSTALL_ROLLBACK_UNINSTALL_PASS",
                    "ONE_BYTE_MUTATIONS_REJECTED",
                ],
            },
            "qualification_granted": {
                "granted": False,
                "status": "NOT_GRANTED_BY_IMPLEMENTATION_EVIDENCE",
                "basis": "SEPARATE_EXACT_AUTHORITY_REQUIRED",
            },
            "activation_authorized": {
                "granted": False,
                "status": "NOT_AUTHORIZED_IN_CURRENT_ROUND",
                "basis": "EXACT_A0_AUTHORITY_REQUIRED",
            },
        },
        "gates": [
            {"gate": "IMPLEMENTATION_CANDIDATE", "granted": True, "basis": "WP19_EXACT_EVIDENCE"},
            {"gate": "FORMAL_QUALIFICATION", "granted": False, "basis": "SEPARATE_AUTHORITY_REQUIRED"},
            {"gate": "RELEASE_SIGNING", "granted": False, "basis": "EXTERNAL_SIGNER_NOT_AVAILABLE"},
            {"gate": "A0_ACTIVATION", "granted": False, "basis": "NOT_AUTHORIZED_IN_CURRENT_ROUND"},
            {"gate": "PRODUCTION_INSTALL", "granted": False, "basis": "A0_AND_SIGNED_RELEASE_REQUIRED"},
            {"gate": "OFFICIAL_EXECUTION", "granted": False, "basis": "SEPARATE_AUTHORITY_REQUIRED"},
            {"gate": "ACTUAL_OR_CANON_CHANGE", "granted": False, "basis": "PROHIBITED"},
        ],
        "deployment_ready": False,
        "activation_authorized": False,
        "external_authority_reconciliation": "EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED",
        "authority_effect": "NONE",
    }
    sbom = build_spdx_sbom(
        root,
        subject,
        control,
        migration,
        python_wheel,
        rollback,
        environment,
        str(surfaces["complete_source"]["root_sha256"]),
    )
    values: dict[str, Mapping[str, Any]] = {
        "activation_gate_matrix": activation_matrix,
        "claim_register": registers["claim_register"],
        "clean_build_receipt": clean_document,
        "control_center_component_manifest": control_manifest,
        "limitations_register": registers["limitations_register"],
        "migration_dry_run_receipt": migration_receipt,
        "migration_package_manifest": migration_manifest,
        "package_manifest": package_manifest,
        "rollback_package_manifest": rollback_manifest,
        "rollback_rehearsal": rollback_rehearsal,
        "runtime_manifest": runtime_manifest,
        "sbom": sbom,
        "source_manifest": source_manifest,
        "ungranted_authority_list": registers["ungranted_authority_list"],
    }
    rendered = {RELEASE_OUTPUTS[name]: pretty_json_bytes(value) for name, value in values.items()}
    projection = evidence_projection(root, rendered)
    generated_rows = [
        _release_artifact(path, payload)
        for path, payload in sorted(rendered.items())
    ]
    release_root_payload = {
        "control_center_candidate_sha256": control["candidate"]["sha256"],
        "evidence_projection_root_sha256": projection["root_sha256"],
        "generated_document_root_sha256": member_root(generated_rows),
        "migration_package_sha256": migration["archive_sha256"],
        "rollback_package_sha256": rollback["archive_sha256"],
        "source_root_sha256": surfaces["complete_source"]["root_sha256"],
        "wp18_handoff_sha256": wp18["handoff_sha256"],
        "pre_wp19_evidence_root_sha256": wp18["pre_wp19_evidence_baseline"][
            "root_sha256"
        ],
    }
    release_manifest = {
        "schema": "ELBA-V3-WP19-RELEASE-CANDIDATE-MANIFEST-1",
        "status": "READY_FOR_SEPARATELY_GOVERNED_RELEASE_REVIEW",
        "candidate_id": f"urn:elba:v3:release-candidate:{canonical_sha256(release_root_payload)}",
        "candidate_version": "3.0.0",
        "subject": subject,
        "wp18_handoff": {
            "artifact_root_sha256": wp18["input_root_sha256"],
            "handoff_sha256": wp18["handoff_sha256"],
            "predecessor": subject["predecessor"],
        },
        "release_components": generated_rows,
        "release_content": release_root_payload,
        "release_content_root_sha256": canonical_sha256(release_root_payload),
        "evidence_preterminal_content_root_sha256": projection["root_sha256"],
        "layered_evidence_binding": {
            "pre_manifest_projection": projection,
            "final_index_contract": {
                "path": "evidence/EVIDENCE_INDEX.json",
                "required_status": "COMPLETE",
                "must_include_this_manifest": True,
                "exact_bytes_verified_by_tool": True,
            },
            "outer_binding": {
                "tag": FINAL_TAG,
                "tag_type": "annotated",
                "commit_subject": FINAL_SUBJECT,
                "tag_message_must_bind_manifest_and_index_sha256": True,
            },
            "self_hash_cycle": "ABSENT_BY_LAYERED_PROJECTION",
        },
        "qualification_granted": False,
        "activation_authorized": False,
        "deployment_ready": False,
        "official_execution_authorized": False,
        "actual_or_canon_effect": "NONE",
        "authority_effect": "NONE",
    }
    rendered[RELEASE_OUTPUTS["release_candidate_manifest"]] = pretty_json_bytes(release_manifest)
    if set(rendered) != set(RELEASE_OUTPUTS.values()):
        raise ReleaseError("release output set is inexact")
    return dict(sorted(rendered.items()))


def build_snapshot(
    subject: Mapping[str, Any],
    surfaces: Mapping[str, Mapping[str, Any]],
    wp18: Mapping[str, Any],
    handoff: Mapping[str, Any],
    control: Mapping[str, Any],
    migration: Mapping[str, Any],
    python_wheel: Mapping[str, Any],
    rollback: Mapping[str, Any],
    migration_receipt: Mapping[str, Any],
    sbom: Mapping[str, Any],
    mutation_results: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    projection = {
        "control_center_candidate_sha256": control["candidate"]["sha256"],
        "control_center_payload_sha256": control["candidate_payload_sha256"],
        "control_center_build_receipt_sha256": control["build_receipt"]["sha256"],
        "control_center_rehearsal_receipt_sha256": control["rehearsal_receipt"]["sha256"],
        "control_center_security_receipt_sha256": control["security_receipt"]["sha256"],
        "environment_identity_sha256": handoff["current_environment"]["identity_sha256"],
        "wp18_environment_identity_sha256": handoff["environment"]["identity_sha256"],
        "migration_archive_sha256": migration["archive_sha256"],
        "migration_dry_run_sha256": migration_receipt["normalized_result_sha256"],
        "migration_source_receipt_sha256": migration_receipt["source_receipt"]["sha256"],
        "python_wheel_sha256": python_wheel["sha256"],
        "python_wheel_member_root_sha256": python_wheel["member_root_sha256"],
        "rollback_archive_sha256": rollback["archive_sha256"],
        "rollback_member_root_sha256": rollback["member_root_sha256"],
        "mutation_matrix_sha256": canonical_sha256(list(mutation_results)),
        "sbom_sha256": canonical_sha256(sbom),
        "source_roots": {
            name: value["root_sha256"] for name, value in sorted(surfaces.items())
        },
        "source_subject": subject["source"],
        "wp18_handoff_sha256": wp18["handoff_sha256"],
        "wp18_to_wp19_successor_delta_sha256": handoff["successor"]["source_delta_sha256"],
        "pre_wp19_evidence_root_sha256": wp18["pre_wp19_evidence_baseline"][
            "root_sha256"
        ],
        "wp18_predecessor": subject["predecessor"],
    }
    return {
        "schema": "ELBA-V3-WP19-CLEAN-CHECKOUT-SNAPSHOT-1",
        "status": "PASS_REHYDRATED_CANDIDATE",
        "snapshot": projection,
        "snapshot_sha256": canonical_sha256(projection),
        "official": False,
        "authority_effect": "NONE",
    }


def _assert_release_directory(root: Path, documents: Mapping[str, bytes]) -> None:
    release_root = root / "evidence/release"
    if not release_root.is_dir():
        raise ReleaseError("release evidence directory is absent")
    _reject_reparse_chain(release_root, root)
    expected = {Path(path).name for path in documents}
    actual = {path.name for path in release_root.iterdir() if path.is_file()}
    if any(path.is_dir() for path in release_root.iterdir()) or actual != expected:
        raise ReleaseError("release evidence directory contains an inexact output set")
    for path_text, payload in documents.items():
        path = root / path_text
        if not path.is_file() or path.read_bytes() != payload:
            raise ReleaseError(f"release evidence is stale: {path_text}")


def write_release_documents(root: Path, documents: Mapping[str, bytes]) -> None:
    release_root = root / "evidence/release"
    if os.path.lexists(release_root):
        raise ReleaseError("release evidence destination must be absent before generation")
    temporary = root / "evidence" / f".release.partial-{uuid.uuid4().hex}"
    require_within(temporary, root / "evidence")
    temporary.mkdir(parents=False, exist_ok=False)
    try:
        for path_text, payload in documents.items():
            destination = temporary / Path(path_text).name
            destination.write_bytes(payload)
        os.replace(temporary, release_root)
        _assert_release_directory(root, documents)
    except BaseException:
        if temporary.is_dir():
            shutil.rmtree(temporary)
        raise


def run_evidence_index(root: Path, mode: str) -> None:
    command = [
        sys.executable,
        str(root / "tools/generate_evidence_index.py"),
        f"--{mode}",
        "--phase",
        "WP19",
    ]
    result = subprocess.run(command, cwd=root, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise ReleaseError(f"evidence index {mode} failed: {detail}")


def write_snapshot(path: Path, root: Path, snapshot: Mapping[str, Any]) -> None:
    path = require_within(path, root / "runtime/scratch")
    if os.path.lexists(path):
        raise ReleaseError("clean-checkout snapshot destination already exists")
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.partial-{uuid.uuid4().hex}")
    temporary.write_bytes(pretty_json_bytes(snapshot))
    os.replace(temporary, path)


def _require_final_release_surfaces_clean(root: Path) -> None:
    status = str(
        _git(
            root,
            "status",
            "--porcelain=v1",
            "--untracked-files=all",
            "--",
            *SOURCE_SCOPES,
            "evidence",
        )
    )
    if status:
        raise ReleaseError(f"final candidate verification requires clean release-governed surfaces: {status}")


def verify_final_tag(
    root: Path,
    source_commit: str,
    reproduction: Mapping[str, Any],
) -> dict[str, Any]:
    if str(_git(root, "cat-file", "-t", FINAL_TAG)) != "tag":
        raise ReleaseError(f"final candidate tag is absent or not annotated: {FINAL_TAG}")
    tag_object = str(_git(root, "rev-parse", FINAL_TAG))
    commit = str(_git(root, "rev-parse", f"{FINAL_TAG}^{{commit}}"))
    tree = str(_git(root, "rev-parse", f"{commit}^{{tree}}"))
    if str(_git(root, "rev-parse", "HEAD")) != commit:
        raise ReleaseError("final candidate tag does not target current HEAD")
    _require_final_release_surfaces_clean(root)
    if str(_git(root, "show", "-s", "--format=%s", commit)) != FINAL_SUBJECT:
        raise ReleaseError("final candidate commit subject is inexact")
    if not _git_success(root, "merge-base", "--is-ancestor", source_commit, commit):
        raise ReleaseError("release source commit is not an ancestor of the final candidate tag")
    if not _git_success(root, "diff", "--quiet", source_commit, commit, "--", *SOURCE_SCOPES):
        raise ReleaseError("implementation source changed inside the evidence-only final commit")
    diff_payload = _git(
        root,
        "diff",
        "--name-status",
        "--no-renames",
        "-z",
        source_commit,
        commit,
        binary=True,
    )
    assert isinstance(diff_payload, bytes)
    tokens = [token.decode("utf-8", "strict") for token in diff_payload.split(b"\0") if token]
    if len(tokens) % 2:
        raise ReleaseError("final candidate commit diff is malformed")
    observed_diff = {(tokens[index], tokens[index + 1]) for index in range(0, len(tokens), 2)}
    expected_diff = {("M", "evidence/EVIDENCE_INDEX.json")} | {
        ("A", path) for path in RELEASE_OUTPUTS.values()
    }
    if observed_diff != expected_diff:
        raise ReleaseError("final candidate commit is not the exact release-evidence allowlist")
    manifest = root / RELEASE_OUTPUTS["release_candidate_manifest"]
    index = root / "evidence/EVIDENCE_INDEX.json"
    contents = str(_git(root, "for-each-ref", "--format=%(contents)", f"refs/tags/{FINAL_TAG}"))
    try:
        message = json.loads(contents)
    except json.JSONDecodeError as exc:
        raise ReleaseError("final annotated tag message is not the required JSON binding") from exc
    expected = {
        "authority_effect": "NONE",
        "evidence_index_sha256": sha256_file(index),
        "release_manifest_sha256": sha256_file(manifest),
        "release_reproduction_artifact_root_sha256": reproduction["runs"][0][
            "release_identity"
        ]["artifact_root_sha256"],
        "release_reproduction_witness": release_reproduction_tag_projection(
            reproduction
        ),
        "release_reproduction_witness_sha256": reproduction["input_artifact"][
            "sha256"
        ],
        "schema": "ELBA-V3-WP19-FINAL-TAG-BINDING-1",
        "source_commit": source_commit,
        "source_tree": str(_git(root, "rev-parse", f"{source_commit}^{{tree}}")),
    }
    if message != expected:
        raise ReleaseError("final annotated tag message does not exactly bind release evidence")
    for path in (manifest, index):
        committed = _git(root, "show", f"{commit}:{relative(path, root)}", binary=True)
        assert isinstance(committed, bytes)
        if committed != path.read_bytes():
            raise ReleaseError(f"final tag does not contain exact bytes: {relative(path, root)}")
    return {"commit": commit, "tag": FINAL_TAG, "tag_object": tag_object, "tree": tree}


def _path_argument(root: Path, value: Path | None, name: str) -> Path:
    if value is None:
        raise ReleaseError(f"required argument is absent: {name}")
    return value if value.is_absolute() else root / value


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--snapshot", action="store_true")
    parser.add_argument("--source-commit")
    parser.add_argument("--control-center-build-receipt", type=Path, required=True)
    parser.add_argument("--control-center-rehearsal-receipt", type=Path, required=True)
    parser.add_argument("--installer-security-result", type=Path, required=True)
    parser.add_argument("--migration-dry-run-input", type=Path, required=True)
    parser.add_argument("--clean-build-input", type=Path)
    parser.add_argument("--release-reproduction-input", type=Path)
    parser.add_argument("--migration-package", type=Path)
    parser.add_argument("--python-wheel", type=Path, required=True)
    parser.add_argument("--rollback-package", type=Path)
    parser.add_argument("--snapshot-output", type=Path)
    parser.add_argument("--require-final-tag", action="store_true")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    source_commit = args.source_commit
    if args.check and source_commit is None:
        manifest_path = ROOT / RELEASE_OUTPUTS["release_candidate_manifest"]
        if manifest_path.is_file():
            source_commit = str(load_json(manifest_path).get("subject", {}).get("source", {}).get("commit", ""))
    subject = verify_subject_chain(ROOT, source_commit or None)
    source_rows = committed_source_rows(ROOT, subject["source"]["commit"])
    surfaces = source_surfaces(source_rows)
    wp18 = load_wp18_inputs(ROOT, subject)
    wp18["pre_wp19_evidence_baseline"] = committed_pre_wp19_evidence(
        ROOT,
        subject["source"]["commit"],
        subject["predecessor"]["commit"],
    )
    handoff = validate_handoff_roots(ROOT, wp18, surfaces, subject)
    current_environment = validate_current_environment(
        ROOT,
        handoff["environment"],
        str(handoff["generation_source"]["commit"]),
        str(subject["source"]["commit"]),
    )
    handoff = {**handoff, "current_environment": current_environment}
    build_receipt_path = _path_argument(
        ROOT,
        args.control_center_build_receipt,
        "--control-center-build-receipt",
    )
    rehearsal_receipt_path = _path_argument(
        ROOT,
        args.control_center_rehearsal_receipt,
        "--control-center-rehearsal-receipt",
    )
    security_receipt_path = _path_argument(
        ROOT,
        args.installer_security_result,
        "--installer-security-result",
    )
    migration_receipt_path = _path_argument(
        ROOT,
        args.migration_dry_run_input,
        "--migration-dry-run-input",
    )
    control = validate_control_center_component(
        ROOT,
        build_receipt_path,
        rehearsal_receipt_path,
        security_receipt_path,
        subject,
        handoff["current_environment"],
    )
    python_wheel_path = _path_argument(ROOT, args.python_wheel, "--python-wheel")
    python_wheel = validate_python_wheel(python_wheel_path, ROOT, subject)
    package_path = args.migration_package or Path(
        f"runtime/scratch/wp19-release/{subject['source']['commit'][:12]}/ELBA_WORLD_V3_MIGRATION_3.0.0.zip"
    )
    package_path = package_path if package_path.is_absolute() else ROOT / package_path
    migration = migration_package(
        ROOT,
        surfaces["migration"],
        package_path,
        write=args.write or args.snapshot,
    )
    rollback_path = args.rollback_package or Path(
        f"runtime/scratch/wp19-release/{subject['source']['commit'][:12]}/ELBA_WORLD_V3_ROLLBACK_3.0.0.zip"
    )
    rollback_path = rollback_path if rollback_path.is_absolute() else ROOT / rollback_path
    rollback = rollback_package(
        ROOT,
        subject,
        control,
        migration,
        rollback_path,
        write=args.write or args.snapshot,
    )
    migration_receipt = normalize_migration_receipt(
        migration_receipt_path,
        ROOT,
    )
    registers = load_registers(ROOT)
    verify_release_admission_inputs(surfaces, control)
    mutation_results = one_byte_surface_mutation_matrix(ROOT, surfaces, control)
    sbom = build_spdx_sbom(
        ROOT,
        subject,
        control,
        migration,
        python_wheel,
        rollback,
        handoff["current_environment"],
        str(surfaces["complete_source"]["root_sha256"]),
    )
    _assert_artifact_identity(ROOT, control["candidate"], "Control Center candidate")
    _assert_artifact_identity(ROOT, python_wheel, "Python wheel")
    _assert_artifact_identity(
        ROOT,
        {
            "path": migration["archive_path"],
            "sha256": migration["archive_sha256"],
            "size": migration["archive_size"],
        },
        "migration package",
    )
    _assert_artifact_identity(
        ROOT,
        {
            "path": rollback["archive_path"],
            "sha256": rollback["archive_sha256"],
            "size": rollback["archive_size"],
        },
        "rollback package",
    )

    if args.snapshot:
        if args.snapshot_output is None:
            raise ReleaseError("--snapshot-output is required in snapshot mode")
        if (
            args.clean_build_input is not None
            or args.release_reproduction_input is not None
            or args.require_final_tag
        ):
            raise ReleaseError("snapshot mode does not accept final-release options")
        snapshot = build_snapshot(
            subject,
            surfaces,
            wp18,
            handoff,
            control,
            migration,
            python_wheel,
            rollback,
            migration_receipt,
            sbom,
            mutation_results,
        )
        output = args.snapshot_output if args.snapshot_output.is_absolute() else ROOT / args.snapshot_output
        write_snapshot(output, ROOT, snapshot)
        print(json.dumps({"status": "PASS", "snapshot": relative(output, ROOT), "snapshot_sha256": snapshot["snapshot_sha256"]}, indent=2))
        return 0

    if args.snapshot_output is not None:
        raise ReleaseError("--snapshot-output is valid only in snapshot mode")
    if args.write and args.release_reproduction_input is not None:
        raise ReleaseError(
            "release-reproduction input is an outer witness created after generation"
        )
    clean_receipt = validate_clean_build_input(
        _path_argument(ROOT, args.clean_build_input, "--clean-build-input"),
        ROOT,
        subject,
    )
    environment_hashes = {
        str(item.get("path")): item.get("sha256")
        for item in handoff["current_environment"].get("artifacts", [])
        if isinstance(item, dict)
    }
    if (
        clean_receipt["rehydration_toolchain"]["python_executable_sha256"]
        != environment_hashes.get("toolchain/python-executable")
        or clean_receipt["rehydration_toolchain"]["dotnet_executable_sha256"]
        != environment_hashes.get("toolchain/dotnet-executable")
    ):
        raise ReleaseError("clean rehydration toolchain differs from the WP18 environment")
    if rollback["archive_sha256"] != clean_receipt["runs"][0]["rollback_sha256"]:
        raise ReleaseError("final rollback package differs from the two clean-clone runs")
    validate_selected_argument_bindings(
        ROOT,
        clean_receipt,
        control,
        build_receipt_path,
        rehearsal_receipt_path,
        security_receipt_path,
        migration_receipt_path,
        python_wheel_path,
    )
    for label, record in (
        ("Control Center build receipt", control["build_receipt"]),
        ("Control Center rehearsal receipt", control["rehearsal_receipt"]),
        ("Control Center security receipt", control["security_receipt"]),
        ("migration dry-run receipt", migration_receipt["source_receipt"]),
        ("clean-build input receipt", clean_receipt["input_receipt"]),
        (
            "selected clean-checkout snapshot",
            clean_receipt["selected_release_inputs"]["clean_checkout_snapshot"],
        ),
    ):
        _assert_artifact_identity(ROOT, record, label)
    recomputed_snapshot = build_snapshot(
        subject,
        surfaces,
        wp18,
        handoff,
        control,
        migration,
        python_wheel,
        rollback,
        migration_receipt,
        sbom,
        mutation_results,
    )
    selected_snapshot_record = clean_receipt["selected_release_inputs"][
        "clean_checkout_snapshot"
    ]
    selected_snapshot_path = ROOT / str(selected_snapshot_record["path"])
    if selected_snapshot_path.read_bytes() != pretty_json_bytes(recomputed_snapshot):
        raise ReleaseError("final release inputs do not reproduce the selected clean snapshot")
    if recomputed_snapshot["snapshot_sha256"] != clean_receipt["runs"][0]["snapshot_sha256"]:
        raise ReleaseError("final clean snapshot identity differs from the two clean-clone runs")
    documents = build_release_documents(
        ROOT,
        subject,
        source_rows,
        surfaces,
        wp18,
        handoff,
        control,
        migration,
        python_wheel,
        rollback,
        migration_receipt,
        clean_receipt,
        registers,
        mutation_results,
    )
    if args.write:
        if args.require_final_tag:
            raise ReleaseError("the final tag can only be required after evidence is committed")
        write_release_documents(ROOT, documents)
        run_evidence_index(ROOT, "write")
    else:
        _assert_release_directory(ROOT, documents)
        run_evidence_index(ROOT, "check")
    final_index = verify_final_evidence_index(ROOT)
    full_identity = current_full_release_identity(ROOT)
    reproduction: dict[str, Any] | None = None
    if args.release_reproduction_input is not None:
        reproduction = validate_full_release_reproduction_input(
            _path_argument(
                ROOT,
                args.release_reproduction_input,
                "--release-reproduction-input",
            ),
            ROOT,
            subject,
            clean_receipt["input_receipt"],
            full_identity,
        )
    if args.require_final_tag and reproduction is None:
        raise ReleaseError(
            "the final tag requires a detailed full-release reproduction witness"
        )
    result: dict[str, Any] = {
        "status": (
            "PASS_WP19_RELEASE_CANDIDATE_AND_REPRODUCTION_VERIFIED"
            if reproduction is not None
            else "PASS_WP19_PRETERMINAL_RELEASE_CANDIDATE_VERIFIED"
        ),
        "final_evidence_index": final_index,
        "full_release_identity": full_identity,
        "release_manifest_sha256": sha256_file(
            ROOT / RELEASE_OUTPUTS["release_candidate_manifest"]
        ),
        "source": subject["source"],
    }
    if reproduction is not None:
        result["release_reproduction"] = reproduction
    if args.require_final_tag:
        assert reproduction is not None
        result["final_tag"] = verify_final_tag(
            ROOT,
            subject["source"]["commit"],
            reproduction,
        )
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ReleaseError, OSError, KeyError, TypeError, ValueError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        raise SystemExit(2) from exc
