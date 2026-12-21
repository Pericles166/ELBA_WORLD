"""Run the complete WP17 disposable/nonofficial ELBA WORLD V3 workflow.

This command never performs an official run, qualification, Canon admission,
Actual mutation or publication.  All disposable state is constrained to the
ignored ``runtime/scratch`` boundary; only the compact deterministic evidence
summary is written beneath ``evidence/tests``.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import io
import json
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import tomllib
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Mapping

from import_protected_artifacts import rehydrate_tracked_copies
from migration_common import (
    MigrationFailure,
    WORKSPACE_ROOT,
    load_json,
    require_nonofficial_output,
    sha256_file,
)
from nonofficial_e2e_scenario import run_integrated_scenario
from workspace_guard import (
    PROTECTED_ROOTS,
    io_path,
    is_within,
    require_workspace_destination,
)


PROTECTED_BASELINE = WORKSPACE_ROOT / "evidence" / "imports" / "protected-input-baseline.json"
CONTROL_SCRATCH_ROOT = WORKSPACE_ROOT / "runtime" / "scratch" / "control-plane"
PYTEST_SCRATCH_ROOT = WORKSPACE_ROOT / "runtime" / "scratch" / "pytest"
DOTNET_SCRATCH_ROOT = WORKSPACE_ROOT / "runtime" / "scratch" / "dotnet"
DEFAULT_OUTPUT = CONTROL_SCRATCH_ROOT / "wp17-nonofficial-e2e"
DEFAULT_EVIDENCE = WORKSPACE_ROOT / "evidence" / "tests" / "nonofficial-e2e-summary.json"
WP15_TAG = "round2/wp15-control-plane-integration-hardened"
WP15_COMMIT = "acbc07e266adbb62281e6748fe21aa84b0451c0c"
WP16_TAG = "round2/wp16-control-center-complete"
WP16_EVIDENCE_FILES = (
    "evidence/builds/control-center-build.json",
    "evidence/builds/control-center-install-rehearsal.json",
    "evidence/builds/control-center-ui-test-summary.json",
    "evidence/builds/control-center-principal-view-captures.json",
    "evidence/builds/control-center-gui-protocol-conformance.json",
    "evidence/builds/control-center-wp16-evidence-manifest.json",
)
WP17_OWNED_FILES = (
    "src/python/elba_ehs/orchestration/agent_executor.py",
    "tools/import_protected_artifacts.py",
    "tools/nonofficial_e2e_scenario.py",
    "tools/run_nonofficial_e2e.py",
    "tests/python/integration/test_wp17_nonofficial_e2e_contract.py",
    "tests/python/reproducibility/__init__.py",
    "tests/python/reproducibility/test_legacy_replay_regression.py",
)
PREDECESSOR_EXECUTION_PREFIXES = (
    "contracts/v3",
    "src/python/elba_world_runtime",
    "src/python/elba_ehs",
    "src/python/elba_control",
    "src/dotnet/ElbaWorld.ControlCenter",
    "Directory.Build.props",
    "Directory.Packages.props",
    "global.json",
    "pyproject.toml",
    "uv.lock",
)
PREDECESSOR_TOOL_FILES = (
    "tools/migration_common.py",
    "tools/migrate_europe1890_hws35_to_v3.py",
    "tools/workspace_guard.py",
    # Pytest imports this file for every required Python suite, so it is part
    # of the executed predecessor surface even though it sits above the three
    # explicitly selected test roots.
    "tests/python/conftest.py",
)
EXECUTED_PYTHON_TEST_ROOTS = (
    "tests/python/migration",
    "tests/python/integration",
    "tests/python/reproducibility",
)
EXPECTED_PYTHON_EXECUTABLE = WORKSPACE_ROOT / ".venv" / "Scripts" / "python.exe"
DOTNET_ROOT = WORKSPACE_ROOT / "src" / "dotnet" / "ElbaWorld.ControlCenter"
DOTNET_TEST_PROJECTS = (
    "ElbaWorld.ControlCenter.AccessibilityTests",
    "ElbaWorld.ControlCenter.ContractTests",
    "ElbaWorld.ControlCenter.IntegrationTests",
    "ElbaWorld.ControlCenter.UnitTests",
)
DOTNET_HARNESS_SUITES = (
    (
        "gui-contract-protocol",
        "ElbaWorld.ControlCenter.ContractTests",
        "CONTRACT TEST HARNESS PASSED",
    ),
    (
        "gui-control-integration",
        "ElbaWorld.ControlCenter.IntegrationTests",
        "INTEGRATION TEST HARNESS PASSED",
    ),
)


def validate_output_root(path: Path) -> Path:
    """Fail closed on every non-scratch or authority-looking destination."""

    destination = require_nonofficial_output(path)
    for part in destination.parts:
        token = part.casefold().replace("_", "-")
        if "official" in token and "nonofficial" not in token:
            raise MigrationFailure(f"official-looking output component rejected: {part}")
        if token in {"actual", "canon", "canonical", "qualification", "qualified"}:
            raise MigrationFailure(f"authority-looking output component rejected: {part}")
    if destination.exists():
        raise MigrationFailure(
            f"nonofficial E2E output already exists; choose a fresh disposable path: {destination}"
        )
    if not is_within(destination, CONTROL_SCRATCH_ROOT):
        raise MigrationFailure(
            "WP17 output must remain under runtime/scratch/control-plane so the canonical "
            "Control state boundary and the disposable scenario share one contained root"
        )
    return destination


def validate_evidence_path(path: Path) -> Path:
    """Require a fresh WP17 evidence destination in the one governed review partition."""

    destination = require_workspace_destination(path)
    expected_root = (WORKSPACE_ROOT / "evidence" / "tests").resolve()
    try:
        destination.relative_to(expected_root)
    except ValueError as exc:
        raise MigrationFailure("WP17 compact evidence must remain under evidence/tests") from exc
    if destination.exists():
        raise MigrationFailure(
            f"WP17 evidence already exists and will not be overwritten: {destination}"
        )
    return destination


def _git_bytes(*arguments: str, check: bool = True) -> subprocess.CompletedProcess[bytes]:
    result = subprocess.run(
        [
            "git",
            "-c",
            f"safe.directory={WORKSPACE_ROOT.as_posix()}",
            *arguments,
        ],
        cwd=WORKSPACE_ROOT,
        check=False,
        capture_output=True,
    )
    if check and result.returncode != 0:
        detail = result.stderr.decode("utf-8", "replace").strip()
        raise MigrationFailure(f"git binding command failed ({' '.join(arguments)}): {detail}")
    return result


def _git_value(*arguments: str) -> str:
    return _git_bytes(*arguments).stdout.decode("utf-8", "strict").strip()


def verify_predecessor_chain() -> dict[str, Any]:
    """Bind WP17 to the exact completed WP15.1 -> WP16 predecessor chain."""

    head = _git_value("rev-parse", "HEAD")
    wp15 = _git_value("rev-list", "-n", "1", WP15_TAG)
    if wp15 != WP15_COMMIT:
        raise MigrationFailure(
            f"{WP15_TAG} resolved to {wp15}, expected exact committed WP15.1 {WP15_COMMIT}"
        )
    wp16_result = _git_bytes("rev-list", "-n", "1", WP16_TAG, check=False)
    if wp16_result.returncode != 0:
        detail = wp16_result.stderr.decode("utf-8", "replace").strip()
        raise MigrationFailure(
            "WP16_PREDECESSOR_UNRESOLVED: exact tag "
            f"{WP16_TAG} is not locally resolvable ({detail})"
        )
    wp16 = wp16_result.stdout.decode("utf-8", "strict").strip()
    if not wp16:
        raise MigrationFailure(
            f"WP16_PREDECESSOR_UNRESOLVED: exact tag {WP16_TAG} has no commit"
        )
    if head != wp16:
        raise MigrationFailure(
            f"WP17 must run from the exact {WP16_TAG} checkpoint; HEAD={head}, tag={wp16}"
        )
    ancestor = _git_bytes("merge-base", "--is-ancestor", wp15, wp16, check=False)
    if ancestor.returncode != 0:
        raise MigrationFailure("WP16 tag does not descend from the exact WP15 checkpoint")
    return {
        "status": "PASS_EXACT_ORDERED_PREDECESSOR_CHAIN",
        "head_commit": head,
        "wp15": {"work_package": "WP15.1", "tag": WP15_TAG, "commit": wp15},
        "wp16": {"tag": WP16_TAG, "commit": wp16},
        "wp15_is_ancestor_of_wp16": True,
        "authority_effect": "NONE",
    }


def verify_wp16_evidence(predecessor: Mapping[str, Any]) -> dict[str, Any]:
    """Verify that every GUI acceptance artifact is byte-identical to the WP16 tag."""

    tag = str(predecessor["wp16"]["tag"])
    files: list[dict[str, Any]] = []
    for relative in WP16_EVIDENCE_FILES:
        path = WORKSPACE_ROOT / relative
        if not path.is_file():
            raise MigrationFailure(f"required WP16 evidence is missing: {relative}")
        tagged = _git_bytes("show", f"{tag}:{relative}").stdout
        current = path.read_bytes()
        tagged_sha = hashlib.sha256(tagged).hexdigest()
        current_sha = hashlib.sha256(current).hexdigest()
        if tagged_sha != current_sha:
            raise MigrationFailure(f"WP16 evidence differs from its tagged content: {relative}")
        files.append({"path": relative, "sha256": current_sha, "bytes": len(current)})

    capture_root = WORKSPACE_ROOT / "evidence" / "builds" / "ui-screenshots"
    captures = sorted(capture_root.glob("*.png"), key=lambda item: item.name.casefold())
    if len(captures) != 12:
        raise MigrationFailure(f"WP16 principal-view capture count is {len(captures)}, expected 12")
    capture_files: list[dict[str, Any]] = []
    for path in captures:
        relative = path.relative_to(WORKSPACE_ROOT).as_posix()
        tagged = _git_bytes("show", f"{tag}:{relative}").stdout
        current = path.read_bytes()
        if hashlib.sha256(tagged).digest() != hashlib.sha256(current).digest():
            raise MigrationFailure(f"WP16 view capture differs from its tagged content: {relative}")
        capture_files.append(
            {"path": relative, "sha256": hashlib.sha256(current).hexdigest(), "bytes": len(current)}
        )
    return {
        "status": "PASS_EXACT_TAGGED_WP16_GUI_EVIDENCE",
        "wp16_commit": predecessor["wp16"]["commit"],
        "evidence_files": files,
        "principal_view_captures": capture_files,
        "principal_view_capture_count": len(capture_files),
        "authority_effect": "NONE",
    }


def _tagged_execution_files(tag: str) -> dict[str, bytes]:
    archive = _git_bytes(
        "archive",
        "--format=tar",
        tag,
        *PREDECESSOR_EXECUTION_PREFIXES,
        *PREDECESSOR_TOOL_FILES,
        *EXECUTED_PYTHON_TEST_ROOTS,
    ).stdout
    result: dict[str, bytes] = {}
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:") as bundle:
        for member in bundle.getmembers():
            if not member.isfile():
                continue
            stream = bundle.extractfile(member)
            if stream is None:
                raise MigrationFailure(f"cannot read tagged execution source: {member.name}")
            result[member.name.replace("\\", "/")] = stream.read()
    return result


def _current_execution_paths() -> set[str]:
    paths = set(WP17_OWNED_FILES) | set(PREDECESSOR_TOOL_FILES)
    for relative in PREDECESSOR_EXECUTION_PREFIXES + EXECUTED_PYTHON_TEST_ROOTS:
        root = WORKSPACE_ROOT / relative
        if root.is_file():
            paths.add(relative)
            continue
        if not root.is_dir():
            continue
        for path in root.rglob("*"):
            if not path.is_file() or "__pycache__" in path.parts:
                continue
            if path.suffix.casefold() in {".pyc", ".pdb", ".cache"}:
                continue
            if any(part in {"bin", "obj"} for part in path.parts):
                continue
            paths.add(path.relative_to(WORKSPACE_ROOT).as_posix())
    return paths


def source_manifest(predecessor: Mapping[str, Any]) -> dict[str, Any]:
    """Bind every executed predecessor source and exact allowed WP17 delta."""

    tag = str(predecessor["wp16"]["tag"])
    tagged = _tagged_execution_files(tag)
    current_paths = _current_execution_paths()
    allowed = set(WP17_OWNED_FILES)
    unexpected = sorted(current_paths - set(tagged) - allowed)
    if unexpected:
        raise MigrationFailure(
            f"unbound files exist on the WP17 execution surface: {unexpected}"
        )
    missing = sorted((set(tagged) | allowed) - current_paths)
    if missing:
        raise MigrationFailure(f"WP17 execution source surface is incomplete: {missing}")

    files: list[dict[str, Any]] = []
    for relative in sorted(set(tagged) | allowed):
        path = WORKSPACE_ROOT / relative
        current = path.read_bytes()
        current_sha = hashlib.sha256(current).hexdigest()
        tagged_bytes = tagged.get(relative)
        tagged_sha = hashlib.sha256(tagged_bytes).hexdigest() if tagged_bytes is not None else None
        if relative not in allowed and tagged_sha != current_sha:
            raise MigrationFailure(
                f"predecessor execution source differs from {tag}: {relative}"
            )
        files.append(
            {
                "path": relative,
                "bytes": len(current),
                "sha256": current_sha,
                "wp16_tag_sha256": tagged_sha,
                "binding": (
                    "WP17_EXACT_ALLOWED_DELTA"
                    if relative in allowed
                    else "WP16_TAG_BYTE_IDENTICAL"
                ),
            }
        )
    unsigned = {
        "schema": "ELBA-V3-WP17-EXECUTION-SOURCE-MANIFEST-2",
        "wp16_tag": tag,
        "wp16_commit": predecessor["wp16"]["commit"],
        "allowed_wp17_delta": list(WP17_OWNED_FILES),
        "executed_test_roots": list(EXECUTED_PYTHON_TEST_ROOTS),
        "predecessor_execution_prefixes": list(PREDECESSOR_EXECUTION_PREFIXES),
        "files": files,
        "file_count": len(files),
    }
    return {**unsigned, "manifest_sha256": hashlib.sha256(
        json.dumps(unsigned, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()}


def _canonical_sha256(value: Any) -> str:
    return hashlib.sha256(
        json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()


def _identity_command(*arguments: str) -> list[str]:
    result = subprocess.run(
        list(arguments),
        cwd=WORKSPACE_ROOT,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise MigrationFailure(
            f"execution-environment identity command failed ({' '.join(arguments)}): {detail}"
        )
    return [line.rstrip() for line in result.stdout.splitlines() if line.strip()]


def _gui_host_python_identity() -> dict[str, Any]:
    """Bind the real base CPython binary used by the out-of-process GUI host.

    The workspace virtual-environment executable remains the only interpreter
    for Python tests.  On Windows it is a redirector, however, and the control
    handshake hashes the real process executable.  The GUI host therefore uses
    the exact base interpreter behind that frozen environment and records its
    byte identity separately.
    """

    candidate = Path(sys.base_prefix) / ("python.exe" if os.name == "nt" else "bin/python")
    executable = candidate.resolve(strict=True)
    observed = _identity_command(
        str(executable), "-B", "-c", "import platform; print(platform.python_version())"
    )
    if observed != [platform.python_version()]:
        raise MigrationFailure(
            "GUI control-host base interpreter version differs from the frozen test environment"
        )
    return {
        "status": "PASS_EXACT_BASE_INTERPRETER_GUI_HOST_BINDING",
        "path": str(executable),
        "sha256": sha256_file(executable),
        "version": observed[0],
        "role": "GUI_CONTROL_HOST_ONLY_NO_DEPENDENCY_INSTALL",
    }


def _python_lock_identity() -> dict[str, Any]:
    pyproject_path = WORKSPACE_ROOT / "pyproject.toml"
    lock_path = WORKSPACE_ROOT / "uv.lock"
    pyproject = tomllib.loads(pyproject_path.read_text(encoding="utf-8"))
    lock = tomllib.loads(lock_path.read_text(encoding="utf-8"))
    project = pyproject.get("project", {})
    packages = lock.get("package", [])
    if not isinstance(packages, list) or not packages:
        raise MigrationFailure("uv.lock does not contain a non-empty package set")

    locked: dict[str, str] = {}
    records: list[dict[str, Any]] = []
    for package in packages:
        name = str(package.get("name", "")).strip()
        version = str(package.get("version", "")).strip()
        if not name or not version:
            raise MigrationFailure("uv.lock contains a package without exact name/version")
        normalized = name.casefold().replace("_", "-")
        if normalized in locked:
            raise MigrationFailure(f"uv.lock contains duplicate normalized package: {normalized}")
        locked[normalized] = version
        try:
            installed = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError as exc:
            raise MigrationFailure(f"locked Python distribution is not installed: {name}") from exc
        if installed != version:
            raise MigrationFailure(
                f"Python distribution differs from uv.lock: {name}={installed}, expected {version}"
            )
        records.append(
            {
                "name": normalized,
                "locked_version": version,
                "installed_version": installed,
                "source": package.get("source"),
            }
        )

    project_name = str(project.get("name", "")).casefold().replace("_", "-")
    project_version = str(project.get("version", ""))
    if locked.get(project_name) != project_version:
        raise MigrationFailure("pyproject project identity differs from uv.lock")
    expected_python = EXPECTED_PYTHON_EXECUTABLE.resolve()
    actual_python = Path(sys.executable).resolve()
    if os.path.normcase(str(actual_python)) != os.path.normcase(str(expected_python)):
        raise MigrationFailure(
            f"WP17 must execute with the workspace frozen environment: {expected_python}; "
            f"observed {actual_python}"
        )
    if sys.version_info < (3, 13):
        raise MigrationFailure(f"WP17 requires Python >=3.13; observed {platform.python_version()}")

    identity = {
        "status": "PASS_EXACT_UV_LOCK_AND_INSTALLED_DISTRIBUTIONS",
        "interpreter": {
            "path": str(actual_python),
            "sha256": sha256_file(actual_python),
            "version": platform.python_version(),
            "implementation": platform.python_implementation(),
            "cache_tag": sys.implementation.cache_tag,
            "architecture": platform.architecture()[0],
            "prefix": str(Path(sys.prefix).resolve()),
            "base_prefix": str(Path(sys.base_prefix).resolve()),
        },
        "project": {"name": project_name, "version": project_version},
        "pyproject_sha256": sha256_file(pyproject_path),
        "uv_lock_sha256": sha256_file(lock_path),
        "lock_revision": lock.get("revision"),
        "requires_python": lock.get("requires-python"),
        "packages": sorted(records, key=lambda item: item["name"]),
        "package_count": len(records),
        "gui_control_host_interpreter": _gui_host_python_identity(),
        "dependency_install_performed": False,
    }
    return {**identity, "identity_sha256": _canonical_sha256(identity)}


def _dotnet_lock_identity(source: Mapping[str, Any]) -> dict[str, Any]:
    global_json_path = WORKSPACE_ROOT / "global.json"
    central_packages_path = WORKSPACE_ROOT / "Directory.Packages.props"
    build_props_path = WORKSPACE_ROOT / "Directory.Build.props"
    global_json = load_json(global_json_path)
    required_sdk = str(global_json.get("sdk", {}).get("version", ""))
    observed_sdk_lines = _identity_command("dotnet", "--version")
    observed_sdk = observed_sdk_lines[0] if len(observed_sdk_lines) == 1 else ""
    if not required_sdk or observed_sdk != required_sdk:
        raise MigrationFailure(
            f"dotnet SDK differs from global.json: observed {observed_sdk!r}, expected {required_sdk!r}"
        )

    dotnet_executable_text = shutil.which("dotnet")
    if dotnet_executable_text is None:
        raise MigrationFailure("dotnet executable is unavailable")
    dotnet_executable = Path(dotnet_executable_text).resolve()
    project_paths = sorted(DOTNET_ROOT.rglob("*.csproj"), key=lambda item: item.as_posix())
    expected_names = {"ElbaWorld.ControlCenter", *DOTNET_TEST_PROJECTS}
    observed_names = {path.stem for path in project_paths}
    if observed_names != expected_names or len(project_paths) != len(expected_names):
        raise MigrationFailure(
            f"unexpected .NET project surface: {sorted(observed_names)}; "
            f"expected {sorted(expected_names)}"
        )

    source_bindings = {
        item["path"]: item["binding"] for item in source.get("files", [])
    }
    projects: list[dict[str, Any]] = []
    package_records: list[dict[str, Any]] = []
    for project_path in project_paths:
        lock_path = project_path.with_name("packages.lock.json")
        if not lock_path.is_file():
            raise MigrationFailure(f".NET project lacks tracked packages.lock.json: {project_path}")
        project_relative = project_path.relative_to(WORKSPACE_ROOT).as_posix()
        lock_relative = lock_path.relative_to(WORKSPACE_ROOT).as_posix()
        if source_bindings.get(project_relative) != "WP16_TAG_BYTE_IDENTICAL":
            raise MigrationFailure(f".NET project is not byte-bound to WP16: {project_relative}")
        if source_bindings.get(lock_relative) != "WP16_TAG_BYTE_IDENTICAL":
            raise MigrationFailure(f".NET lock is not byte-bound to WP16: {lock_relative}")
        lock = load_json(lock_path)
        if lock.get("version") != 2 or not isinstance(lock.get("dependencies"), dict):
            raise MigrationFailure(f"unsupported or incomplete .NET lock: {lock_relative}")
        targets: list[dict[str, Any]] = []
        for target, dependencies in sorted(lock["dependencies"].items()):
            if not isinstance(dependencies, dict):
                raise MigrationFailure(f"invalid dependency target in {lock_relative}: {target}")
            entries: list[dict[str, Any]] = []
            for name, binding in sorted(dependencies.items()):
                if not isinstance(binding, dict) or not binding.get("type"):
                    raise MigrationFailure(
                        f"dependency lacks exact type binding in {lock_relative}: {name}"
                    )
                entry = {
                    "name": name,
                    "type": binding.get("type"),
                    "requested": binding.get("requested"),
                    "resolved": binding.get("resolved"),
                    "content_hash": binding.get("contentHash"),
                }
                entries.append(entry)
                package_records.append({"project": project_path.stem, "target": target, **entry})
            targets.append({"target": target, "dependencies": entries})
        projects.append(
            {
                "name": project_path.stem,
                "project_path": project_relative,
                "project_sha256": sha256_file(project_path),
                "lock_path": lock_relative,
                "lock_sha256": sha256_file(lock_path),
                "lock_version": lock["version"],
                "targets": targets,
            }
        )

    files = [
        {"path": path.relative_to(WORKSPACE_ROOT).as_posix(), "sha256": sha256_file(path)}
        for path in (global_json_path, build_props_path, central_packages_path)
    ]
    identity = {
        "status": "PASS_EXACT_GLOBAL_JSON_PROJECT_AND_PACKAGE_LOCK_BINDING",
        "dotnet_executable": {
            "path": str(dotnet_executable),
            "sha256": sha256_file(dotnet_executable),
        },
        "selected_sdk": observed_sdk,
        "required_sdk": required_sdk,
        "installed_sdks": _identity_command("dotnet", "--list-sdks"),
        "installed_runtimes": _identity_command("dotnet", "--list-runtimes"),
        "configuration_files": files,
        "projects": projects,
        "project_count": len(projects),
        "package_bindings": package_records,
        "package_binding_count": len(package_records),
        "restore_strategy": "LOCKED_MODE_TO_DISPOSABLE_WP17_INTERMEDIATE_ROOT",
        "build_strategy": "NO_RESTORE_AFTER_SUCCESSFUL_LOCKED_MODE_RESTORE",
        "source_manifest_sha256": source["manifest_sha256"],
        "dependency_install_performed": False,
    }
    return {**identity, "identity_sha256": _canonical_sha256(identity)}


def execution_environment_identity(
    predecessor: Mapping[str, Any], source: Mapping[str, Any]
) -> dict[str, Any]:
    """Bind interpreter, locks, .NET SDK/runtime and safe deterministic settings."""

    identity = {
        "schema": "ELBA-V3-WP17-EXECUTION-ENVIRONMENT-IDENTITY-1",
        "status": "PASS_EXACT_SOURCE_DEPENDENCY_AND_TOOLCHAIN_BINDING",
        "predecessor": {
            "wp15_1_commit": predecessor["wp15"]["commit"],
            "wp16_commit": predecessor["wp16"]["commit"],
        },
        "source_manifest_sha256": source["manifest_sha256"],
        "python": _python_lock_identity(),
        "dotnet": _dotnet_lock_identity(source),
        "platform": {
            "system": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
        },
        "determinism_environment": {
            "subprocess_pythonhashseed": "0",
            "subprocess_python_dont_write_bytecode": "1",
            "dotnet_continuous_integration_build": True,
            "dotnet_deterministic": True,
            "dotnet_restore_locked_mode": True,
        },
        "authority_effect": "NONE",
    }
    return {**identity, "identity_sha256": _canonical_sha256(identity)}


def _protected_snapshot() -> dict[str, Any]:
    files: list[dict[str, Any]] = []
    for root in PROTECTED_ROOTS:
        paths = sorted(
            (item for item in root.rglob("*") if item.is_file()),
            key=lambda item: item.as_posix().casefold(),
        )
        for path in paths:
            physical = io_path(path)
            stat = physical.stat()
            files.append(
                {
                    "path": str(path.resolve()),
                    "bytes": stat.st_size,
                    "sha256": sha256_file(path),
                    "mtime_ns": stat.st_mtime_ns,
                }
            )
    return {
        "schema": "ELBA-V3-WP17-PROTECTED-ROOT-SNAPSHOT-1",
        "roots": [str(path) for path in PROTECTED_ROOTS],
        "file_count": len(files),
        "files": files,
    }


def _compare_to_wp00(snapshot: Mapping[str, Any]) -> dict[str, Any]:
    baseline = load_json(PROTECTED_BASELINE)
    expected = {item["path"]: item for item in baseline["files"]}
    observed = {item["path"]: item for item in snapshot["files"]}
    added = sorted(set(observed) - set(expected))
    removed = sorted(set(expected) - set(observed))
    changed = sorted(
        path
        for path in set(expected) & set(observed)
        if expected[path]["bytes"] != observed[path]["bytes"]
        or expected[path]["sha256"] != observed[path]["sha256"]
    )
    return {
        "status": "PASS" if not (added or removed or changed) else "FAIL",
        "baseline_sha256": sha256_file(PROTECTED_BASELINE),
        "expected_file_count": len(expected),
        "observed_file_count": len(observed),
        "added": added,
        "removed": removed,
        "changed": changed,
    }


def _compare_snapshots(before: Mapping[str, Any], after: Mapping[str, Any]) -> dict[str, Any]:
    left = {item["path"]: item for item in before["files"]}
    right = {item["path"]: item for item in after["files"]}
    added = sorted(set(right) - set(left))
    removed = sorted(set(left) - set(right))
    hash_or_size_changed = sorted(
        path
        for path in set(left) & set(right)
        if left[path]["bytes"] != right[path]["bytes"]
        or left[path]["sha256"] != right[path]["sha256"]
    )
    mtime_changed = sorted(
        path
        for path in set(left) & set(right)
        if left[path]["mtime_ns"] != right[path]["mtime_ns"]
    )
    return {
        "status": (
            "PASS_HASH_SIZE_AND_MTIME_EQUAL"
            if not (added or removed or hash_or_size_changed or mtime_changed)
            else "FAIL_PROTECTED_ROOT_DRIFT"
        ),
        "file_count": len(right),
        "added": added,
        "removed": removed,
        "hash_or_size_changed": hash_or_size_changed,
        "mtime_changed": mtime_changed,
        "hash_and_size_equal": not (added or removed or hash_or_size_changed),
        "mtime_equal": not (added or removed or mtime_changed),
    }


def _write_json_atomic(path: Path, value: Any) -> str:
    destination = require_workspace_destination(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    temporary = destination.with_name(f".{destination.name}.partial-{uuid.uuid4().hex}")
    try:
        temporary.write_text(payload, encoding="utf-8", newline="\n")
        os.replace(temporary, destination)
    finally:
        if temporary.exists():
            temporary.unlink()
    return sha256_file(destination)


def _write_text_atomic(path: Path, value: str) -> str:
    destination = require_workspace_destination(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(f".{destination.name}.partial-{uuid.uuid4().hex}")
    try:
        temporary.write_text(value, encoding="utf-8", newline="\n")
        os.replace(temporary, destination)
    finally:
        if temporary.exists():
            temporary.unlink()
    return sha256_file(destination)


def _write_json_exclusive(path: Path, value: Any) -> str:
    """Publish one fresh evidence object without an overwrite race."""

    destination = require_workspace_destination(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    payload = (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode(
        "utf-8"
    )
    temporary = destination.with_name(f".{destination.name}.partial-{uuid.uuid4().hex}")
    try:
        with open(temporary, "xb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temporary, destination)
    finally:
        if temporary.exists():
            temporary.unlink()
    return sha256_file(destination)


def _evidence_probe(path: Path) -> dict[str, Any]:
    requested = str(path)
    try:
        resolved = path.resolve(strict=False)
        exists = resolved.exists()
        is_file = resolved.is_file() if exists else False
        return {
            "requested_path": requested,
            "resolved_path": str(resolved),
            "exists": exists,
            "is_file": is_file,
            "bytes": resolved.stat().st_size if is_file else None,
            "sha256": sha256_file(resolved) if is_file else None,
            "probe_error": None,
        }
    except Exception as exc:
        return {
            "requested_path": requested,
            "resolved_path": None,
            "exists": None,
            "is_file": None,
            "bytes": None,
            "sha256": None,
            "probe_error": f"{type(exc).__name__}: {exc}",
        }


def _pytest_counts(report_path: Path) -> dict[str, int]:
    root = ET.parse(report_path).getroot()
    suites = [root] if root.tag == "testsuite" else list(root.findall("testsuite"))
    return {
        field: sum(int(float(suite.attrib.get(field, "0"))) for suite in suites)
        for field in ("tests", "failures", "errors", "skipped")
    }


def _require_passing_pytest_counts(label: str, counts: Mapping[str, int]) -> None:
    if (
        counts.get("failures", 0)
        or counts.get("errors", 0)
        or counts.get("skipped", 0)
        or counts.get("tests", 0) == 0
    ):
        raise MigrationFailure(f"required WP17 pytest suite has invalid counts: {label}: {counts}")


def _run_process_suite(
    *,
    label: str,
    command: list[str],
    output_root: Path,
    required_marker: str | None = None,
    environment: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    result = subprocess.run(
        command,
        cwd=WORKSPACE_ROOT,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=dict(environment) if environment is not None else None,
    )
    combined = result.stdout + ("\n--- STDERR ---\n" + result.stderr if result.stderr else "")
    log_path = output_root / "test-receipts" / f"{label}.log"
    log_sha = _write_text_atomic(log_path, combined)
    marker_present = required_marker is None or required_marker in combined
    receipt = {
        "label": label,
        "status": "PASS" if result.returncode == 0 and marker_present else "FAIL",
        "exit_code": result.returncode,
        "command": command,
        "required_marker": required_marker,
        "required_marker_present": marker_present,
        "log": log_path.relative_to(WORKSPACE_ROOT).as_posix(),
        "log_sha256": log_sha,
    }
    _write_json_atomic(output_root / "test-receipts" / f"{label}.json", receipt)
    if result.returncode != 0 or not receipt["required_marker_present"]:
        raise MigrationFailure(f"required WP17 test suite failed: {label}")
    return receipt


def _run_pytest_suite(label: str, selector: str, output_root: Path) -> dict[str, Any]:
    report_path = output_root / "test-receipts" / f"{label}.xml"
    output_identity = hashlib.sha256(
        str(output_root.resolve(strict=False)).casefold().encode("utf-8")
    ).hexdigest()[:12]
    suite_identity = hashlib.sha256(label.encode("utf-8")).hexdigest()[:8]
    basetemp = require_workspace_destination(
        PYTEST_SCRATCH_ROOT / output_identity / suite_identity
    )
    basetemp.parent.mkdir(parents=True, exist_ok=True)
    command = [
        sys.executable,
        "-B",
        "-m",
        "pytest",
        "-q",
        "-p",
        "no:cacheprovider",
        "--basetemp",
        str(basetemp),
        "--junitxml",
        str(report_path),
        selector,
    ]
    environment = {
        **os.environ,
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONHASHSEED": "0",
    }
    receipt = _run_process_suite(
        label=label,
        command=command,
        output_root=output_root,
        environment=environment,
    )
    counts = _pytest_counts(report_path)
    try:
        _require_passing_pytest_counts(label, counts)
    except MigrationFailure:
        invalid = {**receipt, "status": "FAIL", "counts": counts}
        _write_json_atomic(output_root / "test-receipts" / f"{label}.json", invalid)
        raise
    receipt = {**receipt, "counts": counts, "junit_sha256": sha256_file(report_path)}
    _write_json_atomic(output_root / "test-receipts" / f"{label}.json", receipt)
    return receipt


def _dotnet_test_project(assembly_name: str) -> Path:
    if assembly_name not in DOTNET_TEST_PROJECTS:
        raise MigrationFailure(f"unrecognized WP17 .NET test assembly: {assembly_name}")
    project = DOTNET_ROOT / "tests" / assembly_name / f"{assembly_name}.csproj"
    if not project.is_file() or not project.with_name("packages.lock.json").is_file():
        raise MigrationFailure(f"incomplete .NET test project/lock pair: {assembly_name}")
    return project


def _single_release_harness(dotnet_root: Path, assembly_name: str) -> Path:
    root = dotnet_root / "bin" / assembly_name / "Release"
    candidates = sorted(root.glob(f"*/{assembly_name}.dll"))
    if len(candidates) != 1:
        raise MigrationFailure(
            f"expected one freshly built locked WP17 Release harness for {assembly_name}, "
            f"found {len(candidates)}"
        )
    return candidates[0]


def _prepare_release_harness(
    assembly_name: str,
    output_root: Path,
    environment: Mapping[str, str],
) -> tuple[Path, list[dict[str, Any]]]:
    """Restore exact locks into disposable space, then build without another restore."""

    project = _dotnet_test_project(assembly_name)
    output_identity = hashlib.sha256(
        str(output_root.resolve(strict=False)).casefold().encode("utf-8")
    ).hexdigest()[:12]
    dotnet_root = require_workspace_destination(
        DOTNET_SCRATCH_ROOT / output_identity
    )
    if not is_within(dotnet_root, DOTNET_SCRATCH_ROOT):
        raise MigrationFailure(".NET intermediate root escaped runtime/scratch/dotnet")
    package_root = dotnet_root / "packages"
    scratch_property = f"-p:Round2ScratchRoot={dotnet_root}{os.sep}"
    stem = assembly_name.removeprefix("ElbaWorld.ControlCenter.").removesuffix("Tests")
    label_prefix = f"gui-{stem.casefold()}"
    restore = _run_process_suite(
        label=f"{label_prefix}-locked-restore",
        command=[
            "dotnet",
            "restore",
            str(project),
            "--locked-mode",
            "--packages",
            str(package_root),
            "--verbosity",
            "minimal",
            scratch_property,
        ],
        output_root=output_root,
        environment=environment,
    )
    build = _run_process_suite(
        label=f"{label_prefix}-release-build",
        command=[
            "dotnet",
            "build",
            str(project),
            "--configuration",
            "Release",
            "--no-restore",
            "--verbosity",
            "minimal",
            "-p:RestoreLockedMode=true",
            scratch_property,
        ],
        output_root=output_root,
        environment=environment,
    )
    return _single_release_harness(dotnet_root, assembly_name), [restore, build]


def run_required_test_suites(output_root: Path) -> dict[str, Any]:
    """Run every Blueprint-named WP17 suite with exact disposable lock binding."""

    receipts = [
        _run_pytest_suite("python-migration", "tests/python/migration", output_root),
        _run_pytest_suite("python-integration", "tests/python/integration", output_root),
        _run_pytest_suite("python-reproducibility", "tests/python/reproducibility", output_root),
    ]
    gui_host_python = _gui_host_python_identity()
    dotnet_environment = {
        **os.environ,
        "ELBA_TEST_PYTHON": gui_host_python["path"],
        "DOTNET_NOLOGO": "1",
        "DOTNET_CLI_TELEMETRY_OPTOUT": "1",
        "ContinuousIntegrationBuild": "true",
    }
    dotnet_preparation: list[dict[str, Any]] = []
    for label, assembly, marker in DOTNET_HARNESS_SUITES:
        harness, preparation = _prepare_release_harness(
            assembly, output_root, dotnet_environment
        )
        dotnet_preparation.extend(preparation)
        receipt = _run_process_suite(
            label=label,
            command=["dotnet", str(harness)],
            output_root=output_root,
            required_marker=marker,
            environment=dotnet_environment,
        )
        receipt = {
            **receipt,
            "harness": harness.relative_to(WORKSPACE_ROOT).as_posix(),
            "harness_sha256": sha256_file(harness),
        }
        _write_json_atomic(output_root / "test-receipts" / f"{label}.json", receipt)
        receipts.append(receipt)
    return {
        "status": "PASS_ALL_INTEGRATION_MIGRATION_REPRODUCIBILITY_GUI_PROTOCOL_SUITES",
        "suite_count": len(receipts),
        "suites": receipts,
        "dotnet_preparation": dotnet_preparation,
        "dotnet_preparation_command_count": len(dotnet_preparation),
        "dependency_binding": "EXACT_TRACKED_PACKAGES_LOCK_JSON",
        "gui_control_host_interpreter": gui_host_python,
        "dependency_install_performed": False,
        "restore_performed": True,
        "restore_boundary": "DISPOSABLE_WP17_OUTPUT_ONLY",
        "official_run_performed": False,
        "qualification_performed": False,
    }


def _validate_scenario_acceptance(scenario: Mapping[str, Any]) -> None:
    """Fail closed before any integration-acceptance status can be emitted."""

    imports = scenario["imports"]
    migration = scenario["migration_candidate"]
    coverage = scenario["coverage"]
    world = scenario["world"]
    ehs = scenario["ehs"]
    control = scenario["control"]
    determinism = scenario["determinism"]
    required_domains = {
        "diplomacy",
        "disease",
        "environment",
        "finance",
        "information-media",
        "infrastructure-technology",
        "migration",
        "resources",
        "security",
        "trade",
        "transnational",
    }
    checks = {
        "imports_exact": imports.get("status") == "PASS_EXACT_CONTENT_ADDRESSED_IMPORTS",
        "imports_no_qualification_inheritance": all(
            item.get("qualification_inherited") is False for item in imports.get("records", [])
        ),
        "migration_nonofficial": migration.get("official") is False
        and migration.get("status") == "DERIVED_NONOFFICIAL_MIGRATION_CANDIDATE",
        "coverage_all_domains": set(coverage.get("domains", [])) == required_domains
        and coverage.get("status") == "PASS_ALL_DOMAIN_BOUNDARIES_EXPLICIT"
        and coverage.get("silent_zero_permitted") is False,
        "lifecycle_succession": world.get("lifecycle", {}).get("event_type") == "SUCCEED"
        and bool(world.get("lifecycle", {}).get("lineage_successors")),
        "agency_observation_memory_only": world.get("agency", {}).get("world_truth_accessed") is False
        and bool(world.get("agency", {}).get("observation_refs"))
        and bool(world.get("agency", {}).get("memory_input_ids")),
        "delayed_cross_domain_nonzero": world.get("causal_process", {}).get(
            "external_asia_trade_influence", 0
        )
        != 0
        and world.get("causal_process", {}).get("final_finance_external_pressure", 0) != 0,
        "resolution_promote_demote": world.get("resolution", {}).get(
            "promotion_and_demotion_complete"
        )
        is True
        and len(world.get("resolution", {}).get("transitions", [])) == 2,
        "distinct_branches": world.get("branches", {}).get("distinct_branch_identities") is True
        and bool(world.get("branches", {}).get("uncertainty_sha256")),
        "checkpoint_resume": world.get("checkpoint", {}).get("resume_equivalent") is True
        and world.get("checkpoint", {}).get("uninterrupted_candidate_sha256")
        == world.get("checkpoint", {}).get("resumed_candidate_sha256")
        and all(
            world.get("checkpoint", {}).get(field) is True
            for field in (
                "manifest_reloaded_from_repository",
                "state_reloaded_from_checkpoint_payload",
                "process_queue_reconstructed_from_payload",
                "scheduler_reconstructed_from_persisted_binding",
                "transaction_engine_reconstructed",
            )
        ),
        "observation_boundary": world.get("observation_boundary", {}).get(
            "ehs_truth_store_access"
        )
        is False
        and all(
            world.get("observation_boundary", {}).get(field)
            for field in (
                "trace_sha256",
                "source_content_sha256",
                "access_result_sha256",
                "observation_sha256",
            )
        ),
        "ehs_complete_nonpublishing": ehs.get("chain_complete") is True
        and ehs.get("initial_review", {}).get("revision_required") is True
        and ehs.get("final_review", {}).get("revision_required") is False
        and ehs.get("world_truth_objects_stored") == 0
        and ehs.get("input_boundary") == "EhsObservationEvidenceInput"
        and ehs.get("world_mapping_received") is False
        and ehs.get("world_repository_handle_received") is False
        and ehs.get("simulation_control_capability") is False
        and ehs.get("publication_performed") is False,
        "control_exact_surface": control.get("route_count") == 150
        and control.get("query_route_count") == 81
        and control.get("command_route_count") == 69
        and control.get("frontiers_independent") is True
        and control.get("current_month_field_present") is False
        and control.get("world_lane") == "DERIVED_NONOFFICIAL_MIGRATION",
        "control_typed_ehs": control.get("ehs_query_integrity")
        == "WP14_CANONICAL_EHS_LEDGER"
        and control.get("ehs_query_source_refs_exact") is True,
        "diagnostic_bounded_and_audited": control.get("diagnostic", {}).get("status")
        == "COMPLETED"
        and control.get("diagnostic", {}).get("outcome") == "NO_OP"
        and control.get("diagnostic", {}).get("error_code") is None
        and control.get("diagnostic", {}).get("changed_destinations") == []
        and control.get("diagnostic", {}).get("receipt_kinds")
        == [
            "authorization.decision",
            "control.write-plan.validated",
            "command.completed",
        ]
        and control.get("diagnostic", {}).get("exact_capability_grant_applied") is True
        and control.get("default_deny_probe", {}).get("status") == "REJECTED"
        and control.get("default_deny_probe", {}).get("error_code")
        == "EW-AUTH-403-ACCESS_DENIED"
        and control.get("default_deny_probe", {}).get("changed_destinations") == []
        and control.get("default_deny_probe", {}).get("receipt_kinds")
        == ["authorization.decision", "command.rejected"],
        "no_authority_effect": all(
            control.get(field) is False
            for field in (
                "official_execution_command_invoked",
                "actual_write",
                "canon_write",
                "qualification_grant",
                "publication",
            )
        ),
        "deterministic_repeat": all(determinism.get("comparisons", {}).values()),
    }
    failed = sorted(name for name, passed in checks.items() if not passed)
    if failed:
        raise MigrationFailure(f"WP17 scenario acceptance checks failed: {failed}")


def _failure_receipt(
    exc: Exception,
    *,
    output_root: Path | None,
    predecessor: Mapping[str, Any] | None,
    source: Mapping[str, Any] | None,
    environment_identity: Mapping[str, Any] | None = None,
    import_rehydration: Mapping[str, Any] | None = None,
    before: Mapping[str, Any] | None,
    after: Mapping[str, Any] | None,
    evidence_before: Mapping[str, Any] | None = None,
    evidence_after: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    comparison = _compare_snapshots(before, after) if before is not None and after is not None else None
    protected_equal = (
        comparison is not None
        and comparison["status"] == "PASS_HASH_SIZE_AND_MTIME_EQUAL"
    )
    evidence_written = bool(
        evidence_before is not None
        and evidence_after is not None
        and evidence_before.get("exists") is False
        and evidence_after.get("exists") is True
    )
    output_value: str | None
    if output_root is None:
        output_value = None
    else:
        try:
            output_value = output_root.relative_to(WORKSPACE_ROOT).as_posix()
        except ValueError:
            output_value = str(output_root)
    return {
        "schema": "ELBA-WORLD-V3-WP17-BOUNDED-FAILURE-1",
        "status": "FAILED_BOUNDED_NONOFFICIAL",
        "error_type": type(exc).__name__,
        "error": str(exc),
        "official": False,
        "authority_effect": "NONE",
        "qualification_granted": False,
        "requalification_performed": False,
        "actual_mutated": False if protected_equal else None,
        "canon_mutated": False if protected_equal else None,
        "publication_performed": False,
        "output_root": output_value,
        "rollback": {
            "boundary": (
                "DISPOSABLE_OUTPUT_ROOT_ONLY"
                if output_root is not None
                else "NO_VALIDATED_OUTPUT_DESTINATION"
            ),
            "action": "PRESERVE_PARTIAL_OUTPUT_FOR_AUDIT",
            "external_destination_changed": False if protected_equal else None,
            "final_acceptance_evidence_written": evidence_written,
        },
        "final_evidence_before": evidence_before,
        "final_evidence_after": evidence_after,
        "final_evidence_written_by_this_attempt": evidence_written,
        "predecessor_binding": predecessor,
        "source_manifest": source,
        "execution_environment_identity": environment_identity,
        "protected_import_rehydration": import_rehydration,
        "protected_before_after": comparison,
        "protected_equality": protected_equal if comparison is not None else None,
    }


def _compact_summary(
    scenario: Mapping[str, Any],
    *,
    predecessor: Mapping[str, Any],
    wp16: Mapping[str, Any],
    source: Mapping[str, Any],
    environment_identity: Mapping[str, Any],
    import_rehydration: Mapping[str, Any],
    test_suites: Mapping[str, Any],
    wp00: Mapping[str, Any],
    comparison: Mapping[str, Any],
    before_manifest_sha256: str,
    after_manifest_sha256: str,
) -> dict[str, Any]:
    return {
        "schema": "ELBA-WORLD-V3-WP17-NONOFFICIAL-E2E-SUMMARY-1",
        "version": "1.0.0",
        "status": "PASS_I4_INTEGRATION_ACCEPTED_NONOFFICIAL",
        "gate": "I4_INTEGRATION_ACCEPTED",
        "official": False,
        "execution_lane": "DERIVED_NONOFFICIAL_MIGRATION",
        "authority_effect": "NONE",
        "qualification_granted": False,
        "requalification_performed": False,
        "actual_mutated": False,
        "canon_mutated": False,
        "publication_performed": False,
        "predecessor_binding": predecessor,
        "wp16_gui_binding": wp16,
        "source_manifest": source,
        "execution_environment_identity": environment_identity,
        "protected_import_rehydration": import_rehydration,
        "required_test_suites": test_suites,
        "imports": scenario["imports"],
        "legacy_adapter": scenario["legacy_adapter"],
        "migration_candidate": scenario["migration_candidate"],
        "global_coverage": scenario["coverage"],
        "world": scenario["world"],
        "ehs": scenario["ehs"],
        "control": scenario["control"],
        "identity_graph": scenario["identity_graph"],
        "determinism": scenario["determinism"],
        "protected_roots": {
            "wp00_baseline": wp00,
            "before_manifest_sha256": before_manifest_sha256,
            "after_manifest_sha256": after_manifest_sha256,
            "before_after": comparison,
            "protected_equality": comparison["status"]
            == "PASS_HASH_SIZE_AND_MTIME_EQUAL",
        },
        "final_hashes": {
            "checkpoint_sha256": scenario["world"]["checkpoint"]["final_manifest_sha256"],
            "trace_sha256": scenario["world"]["observation_boundary"]["trace_sha256"],
            "observation_sha256": scenario["world"]["observation_boundary"]["observation_sha256"],
            "ehs_product_candidate_sha256": scenario["ehs"]["product_ref"]["sha256"],
            "identity_graph_sha256": scenario["identity_graph"]["graph_sha256"],
            "deterministic_surface_sha256": scenario["determinism"]["surface"]["surface_sha256"],
            "execution_environment_identity_sha256": environment_identity["identity_sha256"],
            "protected_import_rehydration_sha256": import_rehydration["receipt_sha256"],
        },
        "failure_containment": {
            "all_outputs_disposable": True,
            "diagnostic_zero_write": True,
            "protected_hash_size_mtime_verified": True,
            "old_actual_canon_ehs_run_tranche_gui_artifacts_changed": False,
            "failure_receipt_contract": "ELBA-WORLD-V3-WP17-BOUNDED-FAILURE-1",
            "failed_runs_never_write_final_acceptance_evidence": True,
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--evidence", type=Path, default=DEFAULT_EVIDENCE)
    parser.add_argument("--official", action="store_true")
    args = parser.parse_args(argv)
    output_root: Path | None = None
    evidence_path: Path | None = None
    evidence_before = _evidence_probe(args.evidence)
    predecessor: Mapping[str, Any] | None = None
    wp16: Mapping[str, Any] | None = None
    source: Mapping[str, Any] | None = None
    environment_identity: Mapping[str, Any] | None = None
    import_rehydration: Mapping[str, Any] | None = None
    before: Mapping[str, Any] | None = None
    after: Mapping[str, Any] | None = None
    try:
        if args.official:
            raise MigrationFailure("official execution is not implemented or authorized by WP17")
        output_root = validate_output_root(args.output)
        evidence_path = validate_evidence_path(args.evidence)
        predecessor = verify_predecessor_chain()
        wp16 = verify_wp16_evidence(predecessor)
        source = source_manifest(predecessor)
        environment_identity = execution_environment_identity(predecessor, source)
        before = _protected_snapshot()
        wp00_before = _compare_to_wp00(before)
        if wp00_before["status"] != "PASS":
            raise MigrationFailure("protected roots differ from the WP00 baseline before E2E")

        import_rehydration = rehydrate_tracked_copies()
        receipt_body = {
            key: value
            for key, value in import_rehydration.items()
            if key != "receipt_sha256"
        }
        if (
            import_rehydration.get("status")
            != "PASS_EXACT_TRACKED_RECORD_REHYDRATION"
            or import_rehydration.get("tracked_records_rewritten") is not False
            or import_rehydration.get("receipt_sha256")
            != _canonical_sha256(receipt_body)
        ):
            raise MigrationFailure("protected import rehydration receipt is invalid")

        scenario = run_integrated_scenario(output_root)
        _validate_scenario_acceptance(scenario)
        test_suites = run_required_test_suites(output_root)
        after = _protected_snapshot()
        wp00_after = _compare_to_wp00(after)
        comparison = _compare_snapshots(before, after)
        before_hash = _write_json_atomic(output_root / "protected-before.json", before)
        after_hash = _write_json_atomic(output_root / "protected-after.json", after)
        if (
            wp00_after["status"] != "PASS"
            or comparison["status"] != "PASS_HASH_SIZE_AND_MTIME_EQUAL"
        ):
            raise MigrationFailure("protected root hash/size/mtime drift detected during E2E")

        summary = _compact_summary(
            scenario,
            predecessor=predecessor,
            wp16=wp16,
            source=source,
            environment_identity=environment_identity,
            import_rehydration=import_rehydration,
            test_suites=test_suites,
            wp00=wp00_after,
            comparison=comparison,
            before_manifest_sha256=before_hash,
            after_manifest_sha256=after_hash,
        )
        evidence_payload = (
            json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        ).encode("utf-8")
        expected_evidence_sha = hashlib.sha256(evidence_payload).hexdigest()
        receipt = {
            "status": summary["status"],
            "official": False,
            "authority_effect": "NONE",
            "evidence": str(evidence_path.relative_to(WORKSPACE_ROOT)),
            "evidence_sha256": expected_evidence_sha,
            "final_hashes": summary["final_hashes"],
            "protected_equality": True,
        }
        _write_json_atomic(output_root / "nonofficial-e2e-run-receipt.json", receipt)
        evidence_sha = _write_json_exclusive(evidence_path, summary)
        if evidence_sha != expected_evidence_sha:
            raise AssertionError("final evidence hash differs from the precommitted run receipt")
        print(json.dumps(receipt, ensure_ascii=False, indent=2, sort_keys=True))
        return 0
    except Exception as exc:
        if before is not None and after is None:
            try:
                after = _protected_snapshot()
            except Exception:
                after = None
        evidence_after = _evidence_probe(args.evidence)
        failure = _failure_receipt(
            exc,
            output_root=output_root,
            predecessor=predecessor,
            source=source,
            environment_identity=environment_identity,
            import_rehydration=import_rehydration,
            before=before,
            after=after,
            evidence_before=evidence_before,
            evidence_after=evidence_after,
        )
        if output_root is not None:
            output_root.mkdir(parents=True, exist_ok=True)
            if before is not None:
                _write_json_atomic(output_root / "protected-before.json", before)
            if after is not None:
                _write_json_atomic(output_root / "protected-after.json", after)
            _write_json_atomic(
                output_root / "nonofficial-e2e-failure-receipt.json", failure
            )
        print(json.dumps(failure, ensure_ascii=False, indent=2, sort_keys=True), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
