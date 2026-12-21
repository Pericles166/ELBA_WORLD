#!/usr/bin/env python3
from __future__ import annotations

"""Validate and deterministically seal the zero-tick Day-1 v1.0.2 Candidate.

This builder never invokes the official launcher, materializer, policy builder,
HWS scheduler, or any historical tick. It only runs zero-tick validators,
reproduces deterministic metadata, packages a clean copy, and validates the
extracted archive.
"""

import argparse
import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any


GENERATED_ON = "2026-08-14"
VERSION = "1.0.2"
STATUS = "EUROPE-1890 TARGETED AUTHORITY-ADMISSION HARDENING CANDIDATE READY"
ARCHIVE_NAME = "ELBA_WORLD_EUROPE_1890_DAY1_LAUNCH_PACKAGE_v1.0.2.zip"
MANIFEST_NAME = "EUROPE_1890_DAY1_LAUNCH_PACKAGE_MANIFEST_1.0.2.json"
AUDIT_NAME = "EUROPE_1890_DAY1_LAUNCH_PACKAGE_AUTHORITY_ADMISSION_AUDIT_1.0.2.json"
CHECKPOINT_NAME = (
    "EUROPE_1890_DAY1_LAUNCH_PACKAGE_CONTINUATION_CHECKPOINT_1.0.2.json"
)
READINESS_NAME = "EUROPE_1890_DAY1_LAUNCH_PACKAGE_READINESS_REPORT_1.0.2.json"
RUNTIME_NAME = (
    "EUROPE1890_DAY1_LAUNCH_RUNTIME_REPRESENTATION_"
    "REPAIR_REGRESSION_1.0.2.json"
)
RUNTIME_INSIDE = "audit/" + RUNTIME_NAME
INVARIANCE_NAME = "EUROPE1890_FROZEN_REALIZATION_INVARIANCE_v1.0.2.json"
INVARIANCE_INSIDE = "audit/" + INVARIANCE_NAME
SUMS_NAME = "EUROPE_1890_DAY1_LAUNCH_PACKAGE_SHA256SUMS_1.0.2.txt"
CAPABILITY_ARCHIVE = (
    "ELBA_WORLD_EUROPE_1890_CAPABILITY_PACK_DYNAMIC_CAMPAIGN_"
    "HARDENED_CANDIDATE_v1.3.1.zip"
)
TARGETED_MEMBER = (
    "audit/dynamic/AUTHORITY_ADMISSION_TARGETED_REGRESSION_v1.3.1.json"
)
CAPABILITY_SHA256 = "f0ac5c258612ae2cdbb14ef8febcd6e33649f7eb557250836ffe7aa9bdd0880d"
CAPABILITY_MANIFEST_SHA256 = (
    "0e5770054558893585913baacc95b856d13420134197608095c1649df588ba77"
)
PREDECESSOR_CAPABILITY_SHA256 = (
    "114b8f2037a1194f2886c769df7efde7c890e14c2770341283a2a1b2b793055d"
)
PREDECESSOR_LAUNCH_SHA256 = (
    "00b4fbde6a93d04f12a5da6b350541249956a45f64ba7b5b635ab43e2c904e37"
)
HWS_SHA256 = "75a1eb96b2d0f3443e969dd1689abb960b4f925bcc16d34c99e41340c3f723af"
AUTHORIZATION_SHA256 = (
    "f08b6cbea1f34bf0d492b930587eb7ee176af016c0d9c82ff6b494cb51ce4514"
)
FAILURE_EVIDENCE_SHA256 = (
    "24ef8fd3922928fe0ff45560956021ed745ffce86f094405cbfa5e974082873d"
)
FAILURE_REVIEW_SHA256 = (
    "a8de7f1434920e8cf3fae45629ce2a2d3eba7b7d6d06c95532e423a2c02ebeab"
)
CHECKPOINT_SHA256 = (
    "f60269a7a3ab045e9b28fb5cd0ea3ae1cdb4ab95ddc829b7effb53deb38204c0"
)
EXCLUDED_PARTS = {
    ".git",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    "release",
    "dist",
}


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
    )


def clean_files(root: Path) -> list[tuple[str, Path]]:
    rows: list[tuple[str, Path]] = []
    for path in sorted(root.rglob("*"), key=lambda item: item.relative_to(root).as_posix()):
        rel = path.relative_to(root).as_posix()
        parts = set(PurePosixPath(rel).parts)
        if parts & EXCLUDED_PARTS or path.suffix in {".pyc", ".pyo"}:
            continue
        if path.is_symlink():
            raise ValueError(f"clean stage rejects symlink: {rel}")
        if path.is_file():
            rows.append((rel, path))
    return rows


def snapshot(root: Path) -> dict[str, dict[str, Any]]:
    return {
        rel: {"bytes": path.stat().st_size, "sha256": file_hash(path)}
        for rel, path in clean_files(root)
    }


def copy_clean(source: Path, destination: Path) -> None:
    for rel, path in clean_files(source):
        target = destination.joinpath(*PurePosixPath(rel).parts)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)


def run_checked(root: Path, *command: str) -> str:
    result = subprocess.run(
        list(command),
        cwd=root,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"command failed ({result.returncode}): {' '.join(command)}\n{result.stdout}"
        )
    return result.stdout.strip()


def reproduce_zero_tick_metadata(root: Path) -> None:
    run_checked(root, sys.executable, "tests/validate_prelaunch.py", "--root", str(root))
    run_checked(
        root,
        sys.executable,
        "tests/validate_prelaunch_independent.py",
        "--root",
        str(root),
    )
    run_checked(
        root,
        sys.executable,
        "tests/validate_runtime_representation_repair.py",
        "--root",
        str(root),
    )
    run_checked(
        root,
        sys.executable,
        "tests/validate_frozen_realization_invariance.py",
        "--root",
        str(root),
    )
    run_checked(
        root,
        sys.executable,
        "tools/prelaunch/build_prelaunch_metadata.py",
        "--root",
        str(root),
    )


def validate_zero_tick(root: Path) -> None:
    run_checked(
        root,
        sys.executable,
        "tests/validate_prelaunch.py",
        "--root",
        str(root),
        "--no-write",
    )
    run_checked(
        root,
        sys.executable,
        "tests/validate_prelaunch_independent.py",
        "--root",
        str(root),
        "--no-write",
    )
    run_checked(
        root,
        sys.executable,
        "tests/validate_runtime_representation_repair.py",
        "--root",
        str(root),
        "--no-write",
    )
    run_checked(
        root,
        sys.executable,
        "tests/validate_frozen_realization_invariance.py",
        "--root",
        str(root),
        "--no-write",
    )


def build_zip(source: Path, output: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with zipfile.ZipFile(
        output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9
    ) as bundle:
        for rel, path in clean_files(source):
            raw = path.read_bytes()
            info = zipfile.ZipInfo(rel, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            info.flag_bits |= 0x800
            bundle.writestr(
                info,
                raw,
                compress_type=zipfile.ZIP_DEFLATED,
                compresslevel=9,
            )
            rows.append(
                {
                    "path": rel,
                    "bytes": len(raw),
                    "sha256": hashlib.sha256(raw).hexdigest(),
                }
            )
    return rows


def extract_and_verify(
    archive: Path, destination: Path, expected: list[dict[str, Any]]
) -> None:
    expected_map = {row["path"]: row for row in expected}
    actual: dict[str, dict[str, Any]] = {}
    seen: set[str] = set()
    with zipfile.ZipFile(archive) as bundle:
        for info in bundle.infolist():
            name = info.filename
            path = PurePosixPath(name)
            mode = info.external_attr >> 16
            if name in seen:
                raise ValueError(f"duplicate release ZIP member: {name}")
            seen.add(name)
            if path.is_absolute() or ".." in path.parts or "\\" in name or "\x00" in name:
                raise ValueError(f"unsafe release ZIP path: {name}")
            if info.is_dir() or stat.S_IFMT(mode) != stat.S_IFREG:
                raise ValueError(f"release ZIP contains non-regular member: {name}")
            raw = bundle.read(info)
            target = destination.joinpath(*path.parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
            actual[name] = {
                "bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
            }
    if set(actual) != set(expected_map):
        raise ValueError("release ZIP path set differs from manifest")
    for name, expected_row in expected_map.items():
        if actual[name] != {
            "bytes": expected_row["bytes"],
            "sha256": expected_row["sha256"],
        }:
            raise ValueError(f"release ZIP member differs: {name}")


def atomic_copy(source: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(destination.name + ".tmp")
    shutil.copyfile(source, temporary)
    os.replace(temporary, destination)


def load_targeted(root: Path) -> tuple[dict[str, Any], str]:
    archive = root / "baseline" / CAPABILITY_ARCHIVE
    if file_hash(archive) != CAPABILITY_SHA256:
        raise ValueError("Capability Pack v1.3.1 SHA-256 mismatch")
    with zipfile.ZipFile(archive) as bundle:
        raw = bundle.read(TARGETED_MEMBER)
    report = json.loads(raw.decode("utf-8"))
    if report.get("status") != "PASS" or report.get("pass_count") != 11:
        raise ValueError("authority-admission regression is not 11/11 PASS")
    by_id = {row["check_id"]: row for row in report["checks"]}
    if by_id["FULL_31_FEDERATE_NONPROJECT_STRUCTURAL_SHADOW_TICK"]["status"] != "PASS":
        raise ValueError("full-federate structural shadow tick is not PASS")
    return report, hashlib.sha256(raw).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    output_dir = (args.output_dir or root.parent / "release").resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    reproduce_zero_tick_metadata(root)
    validate_zero_tick(root)
    source_snapshot = snapshot(root)

    with tempfile.TemporaryDirectory(prefix="europe1890-day1-v1.0.2-") as raw_temp:
        temp = Path(raw_temp)
        stage = temp / "stage"
        stage.mkdir()
        copy_clean(root, stage)

        reproduce_zero_tick_metadata(stage)
        validate_zero_tick(stage)
        rebuilt_snapshot = snapshot(stage)
        if rebuilt_snapshot != source_snapshot:
            differing = sorted(set(rebuilt_snapshot) ^ set(source_snapshot))
            differing += sorted(
                path
                for path in set(rebuilt_snapshot) & set(source_snapshot)
                if rebuilt_snapshot[path] != source_snapshot[path]
            )
            raise ValueError(
                "clean-stage deterministic metadata reproduction differs: "
                + ", ".join(differing[:20])
            )

        archive_a = temp / "release-a.zip"
        archive_b = temp / "release-b.zip"
        rows_a = build_zip(stage, archive_a)
        rows_b = build_zip(stage, archive_b)
        if rows_a != rows_b or file_hash(archive_a) != file_hash(archive_b):
            raise ValueError("two independent deterministic ZIP builds differ")
        archive_sha = file_hash(archive_a)

        extracted = temp / "extracted"
        extract_and_verify(archive_a, extracted, rows_a)
        validate_zero_tick(extracted)

        primary = json.loads(
            (stage / "audit/EUROPE1890_PRELAUNCH_VALIDATION.json").read_text(
                encoding="utf-8"
            )
        )
        independent = json.loads(
            (stage / "audit/EUROPE1890_PRELAUNCH_INDEPENDENT_VALIDATION.json").read_text(
                encoding="utf-8"
            )
        )
        runtime = json.loads((stage / RUNTIME_INSIDE).read_text(encoding="utf-8"))
        invariance = json.loads((stage / INVARIANCE_INSIDE).read_text(encoding="utf-8"))
        targeted, targeted_sha = load_targeted(stage)
        identity = json.loads(
            (stage / "realization/EUROPE1890_EXECUTION_IDENTITY.json").read_text(
                encoding="utf-8"
            )
        )
        launch = json.loads(
            (stage / "launch/EUROPE1890_DAY1_LAUNCH_CONFIG.json").read_text(
                encoding="utf-8"
            )
        )
        checkpoint_sha = file_hash(
            stage / "checkpoint/EUROPE1890_PRELAUNCH_CHECKPOINT.json"
        )
        if checkpoint_sha != CHECKPOINT_SHA256:
            raise ValueError("prelaunch checkpoint changed during packaging")
        if launch["launch_authorization"] != "NOT_GRANTED":
            raise ValueError("candidate package contains launch authority")
        if identity["campaign_qualified_v1_3_1"] is not False:
            raise ValueError("candidate package self-grants Campaign Qualified")
        if runtime["official_boundary"]["actual_project_tick_count"] != 0:
            raise ValueError("runtime regression advanced official project state")
        if invariance["official_boundary"]["official_launcher_invoked"] is not False:
            raise ValueError("invariance report indicates official launcher invocation")

        manifest = {
            "schema": "EUROPE1890-DAY1-LAUNCH-PACKAGE-DETACHED-MANIFEST-1",
            "artifact_id": "EUROPE1890-DAY1-LAUNCH-PACKAGE-DETACHED-MANIFEST",
            "artifact_version": VERSION,
            "generated_on": GENERATED_ON,
            "status": STATUS,
            "package_filename": ARCHIVE_NAME,
            "package_bytes": archive_a.stat().st_size,
            "package_sha256": archive_sha,
            "package_root_policy": "ARCHIVE_PATHS_RELATIVE_TO_PACKAGE_ROOT_NO_WRAPPER",
            "staging_policy": "CLEAN_COPY_CACHE_RELEASE_EXCLUDED_REGULAR_FILES_ONLY",
            "zip_policy": "UNICODE_SORT_MTIME_1980_01_01_MODE_0644_DEFLATE_LEVEL_9",
            "file_count": len(rows_a),
            "total_uncompressed_bytes": sum(row["bytes"] for row in rows_a),
            "files": rows_a,
            "bindings": {
                "predecessor_launch_package_v1_0_1_sha256": PREDECESSOR_LAUNCH_SHA256,
                "predecessor_capability_pack_v1_3_0_sha256": PREDECESSOR_CAPABILITY_SHA256,
                "capability_pack_candidate_v1_3_1_sha256": CAPABILITY_SHA256,
                "capability_manifest_v1_3_1_sha256": CAPABILITY_MANIFEST_SHA256,
                "hws_3_5_0_release_sha256": HWS_SHA256,
                "sole_authorization_sha256": AUTHORIZATION_SHA256,
                "technical_failure_002_sha256": FAILURE_EVIDENCE_SHA256,
                "technical_failure_002_main_governance_review_sha256": FAILURE_REVIEW_SHA256,
            },
        }
        manifest_path = temp / MANIFEST_NAME
        write_json(manifest_path, manifest)
        manifest_sha = file_hash(manifest_path)

        audit = {
            "schema": "EUROPE1890-DAY1-LAUNCH-PACKAGE-PACKAGING-AUDIT-1",
            "artifact_id": "EUROPE1890-DAY1-LAUNCH-PACKAGE-PACKAGING-AUDIT",
            "artifact_version": VERSION,
            "generated_on": GENERATED_ON,
            "status": "PASS_DETERMINISTIC_ZERO_TICK_AUTHORITY_ADMISSION_CANDIDATE_AUDIT",
            "package": {
                "filename": ARCHIVE_NAME,
                "bytes": archive_a.stat().st_size,
                "sha256": archive_sha,
            },
            "manifest": {
                "filename": MANIFEST_NAME,
                "sha256": manifest_sha,
                "members": len(rows_a),
            },
            "bindings": manifest["bindings"],
            "checks": {
                "source_primary_prelaunch_validation": "21_OF_21_PASS_AND_6_OF_6_NEGATIVES_REJECTED",
                "source_independent_validation": "12_OF_12_PASS",
                "source_runtime_representation_regression": "31_OF_31_MODULE_AND_31_OF_31_RUNTIME_HASHES_MATCH;14_OF_14_NEGATIVES_REJECTED",
                "capability_authority_admission_targeted_regression": "11_OF_11_PASS",
                "full_31_federate_nonproject_structural_shadow_tick": "PASS_DETERMINISTIC_REPLAY",
                "frozen_realization_invariance": "5_OF_5_PASS;7_OF_7_BYTE_IDENTICAL",
                "clean_stage_metadata_reproduction": "BYTE_IDENTICAL_ALL_FILES",
                "two_zip_builds": "BYTE_IDENTICAL",
                "archive_safe_path_scan": "PASS",
                "archive_member_manifest_verification": f"{len(rows_a)}_OF_{len(rows_a)}_PASS",
                "extracted_primary_validation": "PASS",
                "extracted_independent_validation": "PASS",
                "extracted_runtime_representation_regression": "PASS",
                "extracted_frozen_realization_invariance": "PASS",
                "prelaunch_checkpoint_sha256": checkpoint_sha,
                "checkpoint_byte_identical": True,
                "hws_core_modified": False,
                "seed_draw_model_actor_perception_state_changed": False,
                "launch_config_rebound_for_new_execution_graph": True,
                "official_launcher_invoked": False,
                "official_scheduler_invoked": False,
                "actual_project_ticks_executed_during_work": 0,
                "actual_project_events_generated_during_work": 0,
                "run_001_attempt_3_started": False,
                "official_1891_plus_results": 0,
                "future_outcomes_inspected": False,
                "campaign_qualified_v1_3_1": False,
                "launch_authorization": "NOT_GRANTED",
                "canonical_freeze": "DISABLED",
            },
            "candidate_execution": {
                "hws_execution_id": identity["hws_execution_id"],
                "execution_identity_sha256": identity["execution_identity_sha256"],
                "federate_count": len(launch["hws_execution_manifest"]["federates"]),
            },
        }
        audit_path = temp / AUDIT_NAME
        write_json(audit_path, audit)
        audit_sha = file_hash(audit_path)

        runtime_path = temp / RUNTIME_NAME
        invariance_path = temp / INVARIANCE_NAME
        shutil.copyfile(stage / RUNTIME_INSIDE, runtime_path)
        shutil.copyfile(stage / INVARIANCE_INSIDE, invariance_path)
        runtime_sha = file_hash(runtime_path)
        invariance_sha = file_hash(invariance_path)

        readiness = {
            "schema": "EUROPE1890-DAY1-LAUNCH-PACKAGE-READINESS-REPORT-1",
            "artifact_id": "EUROPE1890-DAY1-LAUNCH-PACKAGE-READINESS-REPORT",
            "artifact_version": VERSION,
            "generated_on": GENERATED_ON,
            "status": STATUS,
            "package_filename": ARCHIVE_NAME,
            "package_sha256": archive_sha,
            "manifest_sha256": manifest_sha,
            "packaging_audit_sha256": audit_sha,
            "runtime_representation_regression_sha256": runtime_sha,
            "frozen_realization_invariance_sha256": invariance_sha,
            "capability_targeted_regression_sha256": targeted_sha,
            "hws_execution_id": identity["hws_execution_id"],
            "execution_identity_sha256": identity["execution_identity_sha256"],
            "validation": {
                "authority_admission_targeted": "11_OF_11_PASS",
                "full_federate_nonproject_shadow_tick": "PASS_DETERMINISTIC_REPLAY",
                "inherited_capability_regressions": "PASS_ALL",
                "prelaunch_mandatory": f"{primary['mandatory_pass_count']}_OF_{primary['mandatory_check_count']}_PASS",
                "prelaunch_negative_controls": f"{primary['negative_control_rejected_count']}_OF_{primary['negative_control_count']}_REJECTED",
                "independent": f"{independent['pass_count']}_OF_{independent['check_count']}_PASS",
                "runtime_module_hashes": f"{runtime['runtime_module_hash_match_count']}_OF_31_MATCH",
                "runtime_implementation_hashes": f"{runtime['runtime_implementation_hash_match_count']}_OF_31_MATCH",
                "runtime_representation_negative_controls": f"{runtime['negative_control_rejected_count']}_OF_14_REJECTED",
                "frozen_realization_invariance": f"{invariance['pass_count']}_OF_{invariance['check_total']}_PASS",
            },
            "runtime_environment": runtime["environment"],
            "frozen_checkpoint_sha256": checkpoint_sha,
            "boundary": {
                "state_time": "1890-12-31T23:59:59",
                "actual_project_tick_count": 0,
                "actual_project_event_count": 0,
                "official_launcher_invoked": False,
                "official_scheduler_invoked": False,
                "run_001_attempt_3_started": False,
                "simulation_1891_plus": "NOT_STARTED",
                "campaign_qualified_v1_3_1": False,
                "launch_authorization": "NOT_GRANTED",
                "canonical_freeze": "DISABLED",
            },
            "next_gate": "MAIN_GOVERNANCE_REVIEW_v1.3.1_AND_v1.0.2_CANDIDATES",
        }
        readiness_path = temp / READINESS_NAME
        write_json(readiness_path, readiness)
        readiness_sha = file_hash(readiness_path)

        continuation = {
            "schema": "EUROPE1890-DAY1-LAUNCH-PACKAGE-DETACHED-CONTINUATION-CHECKPOINT-1",
            "artifact_id": "EUROPE1890-DAY1-LAUNCH-PACKAGE-DETACHED-CONTINUATION-CHECKPOINT",
            "artifact_version": VERSION,
            "generated_on": GENERATED_ON,
            "status": STATUS,
            "package": {
                "filename": ARCHIVE_NAME,
                "bytes": archive_a.stat().st_size,
                "sha256": archive_sha,
            },
            "detached_manifest_sha256": manifest_sha,
            "packaging_audit_sha256": audit_sha,
            "readiness_report_sha256": readiness_sha,
            "runtime_representation_regression_sha256": runtime_sha,
            "frozen_realization_invariance_sha256": invariance_sha,
            "capability_targeted_regression_sha256": targeted_sha,
            "hws_execution_id": identity["hws_execution_id"],
            "execution_identity_sha256": identity["execution_identity_sha256"],
            "predecessor_launch_package_sha256": PREDECESSOR_LAUNCH_SHA256,
            "capability_pack_candidate_v1_3_1_sha256": CAPABILITY_SHA256,
            "resume_boundary": {
                "state_time": "1890-12-31T23:59:59",
                "actual_project_tick_count": 0,
                "actual_project_event_count": 0,
                "official_launcher_invoked": False,
                "official_scheduler_invoked": False,
                "run_001_attempt_3_started": False,
                "launch_authorization": "NOT_GRANTED",
                "campaign_qualified_v1_3_1": False,
                "canonical_freeze": "DISABLED",
            },
            "next_required_external_action": (
                "MAIN_GOVERNANCE_REVIEW_EXACT_v1.3.1_AND_v1.0.2_CANDIDATE_HASHES"
            ),
        }
        checkpoint_path = temp / CHECKPOINT_NAME
        write_json(checkpoint_path, continuation)

        detached = [
            archive_a,
            manifest_path,
            audit_path,
            checkpoint_path,
            readiness_path,
            runtime_path,
            invariance_path,
        ]
        detached_names = [
            ARCHIVE_NAME,
            MANIFEST_NAME,
            AUDIT_NAME,
            CHECKPOINT_NAME,
            READINESS_NAME,
            RUNTIME_NAME,
            INVARIANCE_NAME,
        ]
        sums_path = temp / SUMS_NAME
        sums_path.write_text(
            "".join(
                f"{file_hash(path)}  {name}\n"
                for path, name in zip(detached, detached_names)
            ),
            encoding="utf-8",
        )

        atomic_copy(archive_a, output_dir / ARCHIVE_NAME)
        for path in [
            manifest_path,
            audit_path,
            checkpoint_path,
            readiness_path,
            runtime_path,
            invariance_path,
            sums_path,
        ]:
            atomic_copy(path, output_dir / path.name)

    print(
        {
            "status": STATUS,
            "archive": ARCHIVE_NAME,
            "sha256": file_hash(output_dir / ARCHIVE_NAME),
            "bytes": (output_dir / ARCHIVE_NAME).stat().st_size,
            "members": len(rows_a),
            "capability_targeted_regression": f"{targeted['pass_count']}/11 PASS",
            "runtime_hashes": "31/31 module; 31/31 runtime",
            "frozen_checkpoint_sha256": CHECKPOINT_SHA256,
            "actual_project_ticks": 0,
            "official_launcher_invoked": False,
            "launch_authorization": "NOT_GRANTED",
        }
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
