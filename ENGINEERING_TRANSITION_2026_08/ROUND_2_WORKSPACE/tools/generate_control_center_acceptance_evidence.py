"""Generate deterministic WP16 GUI acceptance evidence from executed artifacts.

The tool is intentionally non-activating.  It runs only the Control Center test
harnesses and packaged read-only diagnostics, writes evidence beneath
``evidence/builds``, and copies deterministic view captures there.  It never
installs into a production root, selects a product pointer, signs a candidate,
or creates authority.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
from pathlib import Path
from typing import Any, Mapping, Sequence


# Keep the invocation drive identity.  Resolving a SUBST path here expands the
# already-deep workspace path and can push otherwise valid members past
# Windows MAX_PATH before the long-path prefix is established.
ROOT = Path(__file__).absolute().parents[1]
EVIDENCE_ROOT = ROOT / "evidence" / "builds"
SCREENSHOT_ROOT = EVIDENCE_ROOT / "ui-screenshots"
BUILD_EVIDENCE = EVIDENCE_ROOT / "control-center-build.json"
REHEARSAL_EVIDENCE = EVIDENCE_ROOT / "control-center-install-rehearsal.json"
WP15_COMMIT = "acbc07e266adbb62281e6748fe21aa84b0451c0c"
WP15_TAG = "round2/wp15-control-plane-integration-hardened"
WP16_TAG = "round2/wp16-control-center-complete"
SOURCE_SCOPES = (
    "Directory.Build.props",
    "src/dotnet/ElbaWorld.ControlCenter",
    "packaging/windows",
    "tests/python/integration/gui_command_signature_probe.py",
    "tests/python/integration/test_gui_protocol_end_to_end.py",
    "tools/generate_control_center_acceptance_evidence.py",
)
HARNESS_DEFINITIONS = (
    ("UNIT", "ElbaWorld.ControlCenter.UnitTests", "UNIT TEST HARNESS PASSED"),
    ("CONTRACT", "ElbaWorld.ControlCenter.ContractTests", "CONTRACT TEST HARNESS PASSED"),
    ("ACCESSIBILITY", "ElbaWorld.ControlCenter.AccessibilityTests", "ACCESSIBILITY TEST HARNESS PASSED"),
    ("INTEGRATION", "ElbaWorld.ControlCenter.IntegrationTests", "INTEGRATION TEST HARNESS PASSED"),
)


class AcceptanceError(RuntimeError):
    """Fail-closed WP16 evidence error."""


def json_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def canonical_sha256(value: Any) -> str:
    return hashlib.sha256(
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def absolute_path(path: Path) -> Path:
    return Path(os.path.abspath(os.fspath(path)))


def is_inside(path: Path, boundary: Path) -> bool:
    candidate_key = os.path.normcase(os.path.normpath(os.fspath(path)))
    boundary_key = os.path.normcase(os.path.normpath(os.fspath(boundary)))
    try:
        return os.path.commonpath((candidate_key, boundary_key)) == boundary_key
    except ValueError:
        return False


def relative(path: Path) -> str:
    absolute = require_inside(path, ROOT, "RELATIVE_PATH")
    return Path(os.path.relpath(absolute, absolute_path(ROOT))).as_posix()


def require_inside(path: Path, boundary: Path, label: str) -> Path:
    absolute = absolute_path(path)
    absolute_boundary = absolute_path(boundary)
    if not is_inside(absolute, absolute_boundary):
        raise AcceptanceError(f"{label}_OUTSIDE_BOUNDARY:{absolute}")

    cursor = absolute if os.path.lexists(absolute) else absolute.parent
    reparse_attribute = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x0400)
    while is_inside(cursor, absolute_boundary):
        try:
            metadata = os.lstat(cursor)
        except FileNotFoundError:
            pass
        else:
            if stat.S_ISLNK(metadata.st_mode) or (
                getattr(metadata, "st_file_attributes", 0) & reparse_attribute
            ):
                raise AcceptanceError(f"{label}_REPARSE_POINT:{cursor}")
        if os.path.normcase(os.fspath(cursor)) == os.path.normcase(os.fspath(absolute_boundary)):
            break
        parent = cursor.parent
        if parent == cursor:
            raise AcceptanceError(f"{label}_BOUNDARY_WALK_FAILED:{absolute}")
        cursor = parent
    return absolute


def load_object(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise AcceptanceError(f"INVALID_JSON:{path}:{error}") from error
    if not isinstance(value, dict):
        raise AcceptanceError(f"JSON_OBJECT_REQUIRED:{path}")
    return value


def git(*arguments: str) -> str:
    result = subprocess.run(
        ["git", "-c", f"safe.directory={ROOT.as_posix()}", *arguments],
        cwd=ROOT,
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        raise AcceptanceError(
            f"GIT_FAILED:{' '.join(arguments)}:{result.stderr.decode('utf-8', 'replace').strip()}"
        )
    return result.stdout.decode("utf-8", "strict").strip()


def run_checked(
    command: Sequence[str],
    *,
    environment: Mapping[str, str] | None = None,
    marker: str | None = None,
) -> dict[str, Any]:
    result = subprocess.run(
        list(command),
        cwd=ROOT,
        env=dict(environment) if environment is not None else None,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    combined = result.stdout + ("\n" if result.stdout and result.stderr else "") + result.stderr
    if result.returncode != 0:
        raise AcceptanceError(f"COMMAND_FAILED:{command[0]}:{result.returncode}:{combined[-4000:]}")
    if marker is not None and marker not in result.stdout:
        raise AcceptanceError(f"COMPLETION_MARKER_MISSING:{marker}")
    lowered = combined.casefold()
    if re.search(r"\b(?:skipped|deselected|failed)\b", lowered) and "0 failed" not in lowered:
        raise AcceptanceError(f"NONPASS_TEST_OUTCOME:{combined[-4000:]}")
    assertion_lines = [line for line in result.stdout.splitlines() if line.startswith("PASS:")]
    pytest_passed = re.search(r"(?m)(?:^|\s)(\d+) passed(?:,|\s|$)", combined)
    pytest_skipped = re.search(r"(?m)(?:^|\s)(\d+) skipped(?:,|\s|$)", combined)
    pytest_failed = re.search(r"(?m)(?:^|\s)(\d+) failed(?:,|\s|$)", combined)
    return {
        "assertion_lines_sha256": hashlib.sha256("\n".join(assertion_lines).encode("utf-8")).hexdigest(),
        "assertions_passed": len(assertion_lines),
        "command": list(command),
        "completion_marker": marker,
        "diagnostic_stderr_empty": not result.stderr,
        "exit_code": result.returncode,
        "pytest_failed": int(pytest_failed.group(1)) if pytest_failed else 0,
        "pytest_passed": int(pytest_passed.group(1)) if pytest_passed else None,
        "pytest_skipped": int(pytest_skipped.group(1)) if pytest_skipped else 0,
    }


def source_manifest(commit: str, tree: str) -> dict[str, Any]:
    status = git("status", "--porcelain=v1", "--untracked-files=all", "--", *SOURCE_SCOPES)
    if status:
        raise AcceptanceError(f"WP16_SOURCE_SURFACE_NOT_CLEAN:{status}")
    names = git("ls-files", "--", *SOURCE_SCOPES).splitlines()
    if not names:
        raise AcceptanceError("WP16_SOURCE_MANIFEST_EMPTY")
    files: list[dict[str, Any]] = []
    for name in sorted(set(names)):
        path = ROOT / name
        if not path.is_file():
            raise AcceptanceError(f"WP16_SOURCE_FILE_MISSING:{name}")
        files.append({"bytes": path.stat().st_size, "path": name.replace("\\", "/"), "sha256": sha256_file(path)})
    unsigned = {
        "commit": commit,
        "files": files,
        "file_count": len(files),
        "selection": list(SOURCE_SCOPES),
        "tree": tree,
    }
    return {**unsigned, "manifest_sha256": canonical_sha256(unsigned)}


def validate_publish_payload(build: Mapping[str, Any], publish: Path) -> None:
    manifest_path = publish / "ELBA_WORLD_V3_CONTROL_CENTER_CANDIDATE_MANIFEST.json"
    manifest = load_object(manifest_path)
    if (
        sha256_file(manifest_path) != build.get("candidate_manifest_sha256")
        or manifest.get("schema_version") != "2.0.0"
        or manifest.get("product") != "ELBA WORLD V3 Control Center"
        or manifest.get("version") != build.get("component_version")
        or manifest.get("candidate_id") != build.get("candidate_id")
        or manifest.get("payload_sha256") != build.get("payload_sha256")
        or manifest.get("implementation_source_commit") != build.get("implementation_source_commit")
        or manifest.get("implementation_source_tree") != build.get("implementation_source_tree")
        or manifest.get("signature_status") != "UNSIGNED_DEVELOPMENT_CANDIDATE"
        or manifest.get("release_eligible") is not False
    ):
        raise AcceptanceError("WP16_PUBLISH_MANIFEST_BINDING_INVALID")
    rows = manifest.get("members")
    if not isinstance(rows, list) or not rows:
        raise AcceptanceError("WP16_PUBLISH_MEMBER_LIST_INVALID")
    declared: set[str] = set()
    previous = ""
    for row in rows:
        if not isinstance(row, dict):
            raise AcceptanceError("WP16_PUBLISH_MEMBER_ROW_INVALID")
        name = str(row.get("path", ""))
        if not name or name <= previous or name in declared or "\\" in name:
            raise AcceptanceError(f"WP16_PUBLISH_MEMBER_ORDER_OR_PATH_INVALID:{name}")
        previous = name
        declared.add(name)
        path = require_inside(publish / name, publish, "PUBLISH_MEMBER")
        if (
            not path.is_file()
            or path.stat().st_size != row.get("size")
            or sha256_file(path) != row.get("sha256")
        ):
            raise AcceptanceError(f"WP16_PUBLISH_MEMBER_DRIFT:{name}")
    actual = {
        path.relative_to(publish).as_posix()
        for path in publish.rglob("*")
        if path.is_file() and path.name != manifest_path.name
    }
    signature = manifest.get("release_signature")
    if signature:
        actual.discard(str(signature))
    if actual != declared:
        raise AcceptanceError("WP16_PUBLISH_MEMBER_CLOSURE_INVALID")


def validate_build_inputs() -> tuple[dict[str, Any], dict[str, Any], str, str, Path, Path]:
    build = load_object(BUILD_EVIDENCE)
    rehearsal = load_object(REHEARSAL_EVIDENCE)
    head = git("rev-parse", "HEAD")
    tree = git("rev-parse", "HEAD^{tree}")
    if (
        build.get("schema_version") != "2.0.0"
        or build.get("status") != "PASS_WITH_EXTERNAL_RELEASE_BLOCKERS"
        or build.get("predecessor_commit") != WP15_COMMIT
        or build.get("predecessor_tag") != WP15_TAG
        or build.get("implementation_source_commit") != head
        or build.get("implementation_source_tree") != tree
        or build.get("acceptance_tag") != WP16_TAG
        or build.get("source_worktree_status") != "COMMITTED_TRACKED_CLEAN"
        or build.get("package_smoke_status") != "PASS"
        or build.get("package_smoke_global_runtime_resolution") is not False
        or build.get("protected_path_guard_status") != "PASS_BEFORE_PAYLOAD_AND_AFTER_ARCHIVE"
        or build.get("activation_authorized") is not False
        or build.get("release_eligible") is not False
    ):
        raise AcceptanceError("WP16_BUILD_EVIDENCE_BINDING_INVALID")
    if (
        rehearsal.get("schema_version") != "2.0.0"
        or rehearsal.get("status") != "PASS"
        or rehearsal.get("rehearsal_status") != "INSTALL_ROLLBACK_UNINSTALL_VERIFIED"
        or rehearsal.get("install") != "PASS"
        or rehearsal.get("rollback") != "PASS"
        or rehearsal.get("uninstall") != "PASS"
        or rehearsal.get("production_write") is not False
        or rehearsal.get("production_pointer_changed") is not False
        or rehearsal.get("activation_gate_status") != "NOT_AUTHORIZED_IN_CURRENT_ROUND"
        or rehearsal.get("candidate_sha256") != build.get("candidate_sha256")
        or rehearsal.get("candidate_id") != build.get("candidate_id")
        or rehearsal.get("payload_sha256") != build.get("payload_sha256")
        or rehearsal.get("candidate_manifest_sha256") != build.get("candidate_manifest_sha256")
        or rehearsal.get("implementation_source_commit") != head
        or rehearsal.get("implementation_source_tree") != tree
        or rehearsal.get("acceptance_tag") != WP16_TAG
        or rehearsal.get("candidate_stream_lock") != "HELD_FROM_HASH_THROUGH_EXTRACTION"
        or rehearsal.get("archive_ingress_validation") != "PASS"
        or rehearsal.get("manifest_internal_binding") != "PASS"
        or rehearsal.get("extracted_member_rehash") != "PASS"
        or rehearsal.get("signature_status") != "UNSIGNED_DEVELOPMENT_CANDIDATE"
        or rehearsal.get("archive_payload_execution") != "NOT_EXECUTED_UNSIGNED_ARCHIVE"
        or rehearsal.get("packaged_application_smoke") != "NOT_EXECUTED_UNSIGNED_ARCHIVE"
    ):
        raise AcceptanceError("WP16_REHEARSAL_EVIDENCE_BINDING_INVALID")
    candidate = require_inside(ROOT / str(build["candidate_path"]), ROOT / "runtime" / "scratch", "CANDIDATE")
    publish = require_inside(ROOT / str(build["publish_root"]), ROOT / "runtime" / "scratch", "PUBLISH")
    if not candidate.is_file() or sha256_file(candidate) != build.get("candidate_sha256"):
        raise AcceptanceError("WP16_CANDIDATE_HASH_MISMATCH")
    if not publish.is_dir():
        raise AcceptanceError("WP16_PUBLISH_ROOT_MISSING")
    expected_name = (
        f"ELBA_WORLD_V3_CONTROL_CENTER_{build.get('component_version')}_"
        f"{build.get('payload_sha256')}.zip"
    )
    if candidate.name != expected_name:
        raise AcceptanceError("WP16_CANDIDATE_FILENAME_INVALID")
    validate_publish_payload(build, publish)
    return build, rehearsal, head, tree, candidate, publish


def execute_harnesses(
    dotnet: Path,
    python: Path,
    dotnet_build_root: Path,
    publish: Path,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if not dotnet.is_file() or not python.is_file():
        raise AcceptanceError("TEST_RUNTIME_MISSING")
    harnesses: list[dict[str, Any]] = []
    for kind, project, marker in HARNESS_DEFINITIONS:
        assembly = dotnet_build_root / "bin" / project / "Release" / "net10.0-windows" / f"{project}.dll"
        if not assembly.is_file():
            raise AcceptanceError(f"HARNESS_ASSEMBLY_MISSING:{project}")
        environment = os.environ.copy()
        environment["ELBA_TEST_PYTHON"] = str(python)
        if kind == "INTEGRATION":
            environment["ELBA_WP16_PACKAGED_ROOT"] = str(publish)
        record = run_checked([str(dotnet), str(assembly)], environment=environment, marker=marker)
        record.update({
            "assembly_sha256": sha256_file(assembly),
            "command": ["dotnet", f"<DOTNET_BUILD_ROOT>/bin/{project}/Release/net10.0-windows/{project}.dll"],
            "kind": kind,
            "project": project,
        })
        if record["assertions_passed"] <= 0:
            raise AcceptanceError(f"HARNESS_ASSERTION_COUNT_INVALID:{project}")
        harnesses.append(record)

    basetemp = ROOT / "runtime" / "scratch" / "wp16-python-gui-basetemp"
    if basetemp.exists() and any(basetemp.iterdir()):
        raise AcceptanceError("WP16_PYTHON_BASETEMP_NOT_CLEAN")
    basetemp.mkdir(parents=True, exist_ok=True)
    python_result = run_checked(
        [
            str(python), "-B", "-m", "pytest", "-q",
            "tests/python/integration/test_gui_protocol_end_to_end.py",
            "--basetemp", str(basetemp),
        ]
    )
    if (
        python_result["pytest_passed"] != 4
        or python_result["pytest_skipped"] != 0
        or python_result["pytest_failed"] != 0
    ):
        raise AcceptanceError("PYTHON_GUI_PROTOCOL_RESULT_COUNT_INVALID")
    python_result.update({
        "command": [
            "python", "-B", "-m", "pytest", "-q",
            "tests/python/integration/test_gui_protocol_end_to_end.py",
            "--basetemp", "<ROUND2_SCRATCH>/wp16-python-gui-basetemp",
        ],
        "kind": "PYTHON_GUI_PROTOCOL",
        "passed": python_result.pop("pytest_passed"),
        "skipped": python_result.pop("pytest_skipped"),
        "failed": python_result.pop("pytest_failed"),
    })
    return harnesses, python_result


def run_packaged_capture(publish: Path, build: Mapping[str, Any]) -> tuple[dict[str, Any], Path]:
    capture_root = ROOT / "runtime" / "scratch" / "wp16-principal-view-captures"
    if capture_root.exists() and any(capture_root.iterdir()):
        raise AcceptanceError("WP16_CAPTURE_ROOT_NOT_CLEAN")
    capture_root.mkdir(parents=True, exist_ok=True)
    if build.get("runtime_model") == "APP_LOCAL_FRAMEWORK_BUNDLE":
        runtime = publish / "runtime" / "dotnet" / "dotnet.exe"
        assembly = publish / "ElbaWorld.ControlCenter.V3.dll"
        command = [str(runtime), str(assembly), "--capture-principal-views", str(capture_root)]
        environment = os.environ.copy()
        environment["DOTNET_ROOT"] = str(runtime.parent)
        environment["DOTNET_MULTILEVEL_LOOKUP"] = "0"
    elif build.get("runtime_model") == "SELF_CONTAINED_WIN_X64":
        command = [str(publish / "ElbaWorld.ControlCenter.V3.exe"), "--capture-principal-views", str(capture_root)]
        environment = os.environ.copy()
    else:
        raise AcceptanceError("WP16_RUNTIME_MODEL_INVALID")
    result = subprocess.run(
        command, cwd=publish, env=environment, capture_output=True, text=True,
        encoding="utf-8", errors="replace", check=False,
    )
    if result.returncode != 0 or result.stderr.strip():
        raise AcceptanceError(f"PRINCIPAL_VIEW_CAPTURE_FAILED:{result.returncode}:{result.stderr[-4000:]}")
    try:
        manifest = json.loads(result.stdout.strip())
    except json.JSONDecodeError as error:
        raise AcceptanceError("PRINCIPAL_VIEW_CAPTURE_OUTPUT_INVALID") from error
    if (
        not isinstance(manifest, dict)
        or manifest.get("status") != "PASS"
        or manifest.get("capture_count") != 12
        or manifest.get("control_host_started") is not False
        or manifest.get("failures") != []
    ):
        raise AcceptanceError("PRINCIPAL_VIEW_CAPTURE_STATUS_INVALID")
    captures = manifest.get("captures")
    if not isinstance(captures, list) or len(captures) != 12:
        raise AcceptanceError("PRINCIPAL_VIEW_CAPTURE_SET_INVALID")
    hashes: set[str] = set()
    routes: set[str] = set()
    for row in captures:
        if not isinstance(row, dict):
            raise AcceptanceError("PRINCIPAL_VIEW_CAPTURE_ROW_INVALID")
        path = capture_root / str(row.get("file"))
        digest = str(row.get("sha256"))
        route = str(row.get("route"))
        if (
            not path.is_file()
            or sha256_file(path) != digest
            or digest in hashes
            or route in routes
            or row.get("pixel_width") != 1600
            or row.get("pixel_height") != 1000
            or row.get("nonblank") is not True
            or row.get("nonidentical") is not True
            or row.get("placeholder_free") is not True
        ):
            raise AcceptanceError(f"PRINCIPAL_VIEW_CAPTURE_BINDING_INVALID:{route}")
        hashes.add(digest)
        routes.add(route)
    return manifest, capture_root


def publish_outputs(
    build: Mapping[str, Any],
    rehearsal: Mapping[str, Any],
    commit: str,
    tree: str,
    candidate: Path,
    source: Mapping[str, Any],
    harnesses: Sequence[Mapping[str, Any]],
    python_result: Mapping[str, Any],
    captures: Mapping[str, Any],
    capture_root: Path,
    security: Mapping[str, Any],
) -> None:
    if (
        security.get("schema_version") != "2.0.0"
        or security.get("status") != "PASS"
        or security.get("archive_ingress_negative_coverage") != "SUBSTANTIVE"
        or security.get("outside_write") is not False
        or security.get("extraction_attempted") is not False
        or security.get("archive_payload_execution") != "NOT_EXECUTED_UNSIGNED_NEGATIVE_SUITE"
        or security.get("baseline_candidate_verification") != "PASS"
        or security.get("candidate_sha256") != build.get("candidate_sha256")
        or security.get("candidate_manifest_sha256") != build.get("candidate_manifest_sha256")
        or security.get("implementation_source_commit") != commit
        or security.get("implementation_source_tree") != tree
        or security.get("security_test_script_sha256") != sha256_file(ROOT / "packaging/windows/test_installer_security.ps1")
        or security.get("verifier_script_sha256") != sha256_file(ROOT / "packaging/windows/verify_installer.ps1")
        or security.get("builder_script_sha256") != sha256_file(ROOT / "packaging/windows/build_installer.ps1")
        or security.get("rehearsal_script_sha256") != sha256_file(ROOT / "packaging/windows/rehearse_installer.ps1")
        or int(security.get("case_count", 0)) < 15
    ):
        raise AcceptanceError("INSTALLER_SECURITY_RESULT_INVALID")
    EVIDENCE_ROOT.mkdir(parents=True, exist_ok=True)
    if SCREENSHOT_ROOT.exists() and any(SCREENSHOT_ROOT.iterdir()):
        raise AcceptanceError("TRACKED_SCREENSHOT_ROOT_NOT_CLEAN")
    SCREENSHOT_ROOT.mkdir(parents=True, exist_ok=True)
    captured_rows: list[dict[str, Any]] = []
    for row in captures["captures"]:
        source_path = capture_root / str(row["file"])
        destination = SCREENSHOT_ROOT / str(row["file"])
        shutil.copyfile(source_path, destination)
        copied = {**row, "path": relative(destination), "bytes": destination.stat().st_size}
        if sha256_file(destination) != copied["sha256"]:
            raise AcceptanceError(f"TRACKED_CAPTURE_COPY_DRIFT:{destination.name}")
        captured_rows.append(copied)

    common = {
        "acceptance_tag": WP16_TAG,
        "acceptance_tag_binding": "FINAL_ACCEPTANCE_COMMIT_CONTAINS_THIS_EVIDENCE_NOT_A_BUILD_INPUT",
        "authority_effect": "NONE",
        "canon_effect": "NONE",
        "implementation_source_commit": commit,
        "implementation_source_tree": tree,
        "official_run_executed": False,
        "predecessor_commit": WP15_COMMIT,
        "predecessor_tag": WP15_TAG,
        "production_activation_performed": False,
        "qualification_effect": "NONE",
        "requalification_performed": False,
        "simulation_executed": False,
        "source_manifest_sha256": source["manifest_sha256"],
        "work_package": "WP16",
    }
    ui_summary = {
        **common,
        "schema": "ELBA-V3-WP16-UI-TEST-SUMMARY-2",
        "status": "PASS_NONOFFICIAL_GUI_ACCEPTANCE",
        "harnesses": list(harnesses),
        "harness_count": len(harnesses),
        "total_assertions_passed": sum(int(row["assertions_passed"]) for row in harnesses),
        "python_gui_protocol": dict(python_result),
        "source_manifest": source,
    }
    capture_evidence = {
        **common,
        "schema": "ELBA-V3-WP16-PRINCIPAL-VIEW-CAPTURES-2",
        "status": "PASS_TWELVE_REAL_PRODUCTION_VIEWS_CAPTURED",
        "bootstrap_mode": captures["bootstrap_mode"],
        "capture_count": 12,
        "captures": captured_rows,
        "control_host_started": False,
        "pixel_height": 1000,
        "pixel_width": 1600,
        "runtime_model": build["runtime_model"],
    }
    protocol_evidence = {
        **common,
        "schema": "ELBA-V3-WP16-GUI-PROTOCOL-CONFORMANCE-2",
        "status": "PASS_NONOFFICIAL_EXACT_PROTOCOL_CONFORMANCE",
        "candidate_sha256": build["candidate_sha256"],
        "command_broker_status": build["command_broker_status"],
        "command_route_count": 69,
        "control_binding_id": build["control_binding_id"],
        "integration_assertions_passed": next(
            int(row["assertions_passed"]) for row in harnesses if row["kind"] == "INTEGRATION"
        ),
        "installer_security": dict(security),
        "package_smoke_global_runtime_resolution": False,
        "package_smoke_status": build["package_smoke_status"],
        "packaged_bootstrap_exercised": True,
        "query_route_count": 81,
        "release_eligible": False,
        "route_catalog_sha256": build["route_catalog_sha256"],
        "schema_catalog_sha256": build["schema_catalog_sha256"],
    }
    outputs = {
        EVIDENCE_ROOT / "control-center-ui-test-summary.json": ui_summary,
        EVIDENCE_ROOT / "control-center-principal-view-captures.json": capture_evidence,
        EVIDENCE_ROOT / "control-center-gui-protocol-conformance.json": protocol_evidence,
    }
    for path, value in outputs.items():
        temporary = path.with_name(f".{path.name}.tmp-{os.getpid()}")
        temporary.write_bytes(json_bytes(value))
        os.replace(temporary, path)

    manifest_files = []
    for path in sorted(
        [BUILD_EVIDENCE, REHEARSAL_EVIDENCE, *outputs.keys(), *SCREENSHOT_ROOT.glob("*.png")],
        key=lambda item: relative(item),
    ):
        manifest_files.append({"bytes": path.stat().st_size, "path": relative(path), "sha256": sha256_file(path)})
    manifest_unsigned = {
        **common,
        "schema": "ELBA-V3-WP16-EVIDENCE-MANIFEST-2",
        "status": "PASS_IMPLEMENTATION_ACCEPTED_EXTERNAL_RELEASE_AND_A0_GATES_UNGRANTED",
        "activation_gate_status": "NOT_AUTHORIZED_IN_CURRENT_ROUND",
        "candidate_path": relative(candidate),
        "candidate_sha256": build["candidate_sha256"],
        "evidence_files": manifest_files,
        "evidence_file_count": len(manifest_files),
        "external_release_blockers": build["blocking_conditions"],
        "release_acceptance": build["release_acceptance"],
        "release_eligible": False,
        "rehearsal_status": rehearsal["rehearsal_status"],
    }
    evidence_manifest = {**manifest_unsigned, "content_root_sha256": canonical_sha256(manifest_files)}
    (EVIDENCE_ROOT / "control-center-wp16-evidence-manifest.json").write_bytes(json_bytes(evidence_manifest))


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dotnet-build-root", type=Path, required=True)
    parser.add_argument("--dotnet-executable", type=Path, required=True)
    parser.add_argument("--python-executable", type=Path, required=True)
    parser.add_argument("--installer-security-result", type=Path, required=True)
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        build, rehearsal, commit, tree, candidate, publish = validate_build_inputs()
        source = source_manifest(commit, tree)
        dotnet_build_root = require_inside(args.dotnet_build_root, ROOT / "runtime" / "scratch", "DOTNET_BUILD")
        dotnet = args.dotnet_executable.resolve()
        python = args.python_executable.resolve()
        if (
            not dotnet.is_file()
            or sha256_file(dotnet) != build.get("dotnet_executable_sha256")
            or not python.is_file()
            or sha256_file(python) != build.get("python_executable_sha256")
        ):
            raise AcceptanceError("WP16_TEST_TOOLCHAIN_IDENTITY_INVALID")
        harnesses, python_result = execute_harnesses(
            dotnet, python, dotnet_build_root, publish
        )
        captures, capture_root = run_packaged_capture(publish, build)
        security_path = require_inside(
            args.installer_security_result,
            ROOT / "runtime" / "scratch",
            "INSTALLER_SECURITY_RESULT",
        )
        security = load_object(security_path)
        publish_outputs(
            build, rehearsal, commit, tree, candidate, source, harnesses, python_result,
            captures, capture_root, security,
        )
    except AcceptanceError as error:
        print(f"WP16 ACCEPTANCE EVIDENCE FAILED: {error}", file=sys.stderr)
        return 1
    print(
        "WP16 PASS_NONOFFICIAL_GUI_ACCEPTANCE: 4 .NET harnesses, 4 Python protocol tests, "
        "12 production-view captures; release signing and A0 remain ungranted"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
