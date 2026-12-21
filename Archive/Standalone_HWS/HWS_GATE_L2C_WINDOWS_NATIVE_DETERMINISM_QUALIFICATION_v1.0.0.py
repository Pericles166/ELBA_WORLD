#!/usr/bin/env python
from __future__ import annotations

"""
HWS LOCALIZATION — Gate L2-C
WINDOWS NATIVE DETERMINISM QUALIFICATION
Version 1.0.0

Precommitted technical test: three independent clean Windows executions A/B/C
from the same sealed Day-1 package and the same frozen Windows execution profile.
All three successful runs are compared byte-for-byte. No retries, no outcome
selection, no official project tick, no Canon, and no February authorization.

Run with:
D:\\HWS\\envs\\europe1890-win31210\\Scripts\\python.exe \\
  D:\\HWS\\HWS_GATE_L2C_WINDOWS_NATIVE_DETERMINISM_QUALIFICATION_v1.0.0.py \\
  --root D:\\HWS
"""

import argparse
import copy
import hashlib
import importlib.util
import json
import os
import platform
import shutil
import stat
import subprocess
import sys
import time
import traceback
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any

VERSION = "1.0.0"
RUN_LABELS = ("A", "B", "C")
EXPECTED_OUTPUT_NAMES = (
    "EUROPE1890_DAY1_POST_BATCH_STATE.json",
    "EUROPE1890_DAY1_POST_BATCH_EVENTS.json",
    "EUROPE1890_DAY1_POST_BATCH_CHECKPOINT.json",
)

EXPECTED = {
    "hws_zip": "75a1eb96b2d0f3443e969dd1689abb960b4f925bcc16d34c99e41340c3f723af",
    "launch_zip": "46882cbd2ac5af02fde48b4d623765fbd3cf2b367a871eab208a5686b78bbc8c",
    "run_zip": "d2c76b54e280934b617737d90774ec70e870da22d0a86d493822b029891fafc0",
    "wheel": "466fe279754241be69dabe3b816c9e69d70a3c2a6ed20623d691a5683e8144f2",
    "launch_config": "2065414c2b2b23393e8369b422e5503e23a178dd8f551c3162ffd982545a838f",
    "day0": "7516a2079050c2e5044c00bf2afc9209f162bea9cf28e07233d2632de5340ecd",
    "prelaunch_checkpoint": "f60269a7a3ab045e9b28fb5cd0ea3ae1cdb4ab95ddc829b7effb53deb38204c0",
    "launcher": "092019867a30b3567be0ea2b3d7f474a531beadeaafc54e303b4778a36292159",
    "installed_replay": "fb510ab831a0e3ca880c27c016a7b1a2ab39d94982e4041b5191d9c7f65e61e9",
    "installed_checkpoint": "33b381b2fb179d3312bf2d50a80353dc11a3e5184e212f5e11ce47802e12e7ce",
    "installed_events": "75e60ad6d391070d82fe780ffaea4d69111423d369cc38a86b2304234938102f",
    "execution_id": "57826a420e493b84b3512728fa3792f8029fbb15a65f580394f69147059e73ec",
    "event_count": 22,
    "contribution_count": 21,
    # Informational reference to the already-completed Windows L2-B1 execution.
    "b1_state_file": "5c165c9044ce6ce07526ac17222b5db9d27626055109d9a5f5ef186661753917",
    "b1_events_file": "916d70be6a6eddec89b717dd4f9ee7992c7df1c3b9f3f85394c5059b79ad5f21",
    "b1_checkpoint_file": "4930ec8f9e75b3ffd7cfeca5ca1fa3747e5c0ec633da673e990438ccaadf73fe",
    "b1_final_state": "a9c773251e756af8568e4e93a8813c930e3721f78ab105002fe533e2b03308f3",
    "b1_final_event": "e8a590663393c0ba6869a6c7940165e202c90750af359106680798f378af3f64",
    "b1_checkpoint_payload": "948683d1a5bbf56eae493b7c817fa7d555abd7c7a68b38789c82131bcd14b8ff",
    "l2b2_report_sha256": "1812ec256848a8e0c8be2ec8efef7fc5f17ca076e72c8219e4634f990b6ca4f5",
}

# This becomes the frozen process-level determinism profile for launcher children.
PROFILE_ENV = {
    "PYTHONHASHSEED": "0",
    "OMP_NUM_THREADS": "1",
    "OPENBLAS_NUM_THREADS": "1",
    "MKL_NUM_THREADS": "1",
    "NUMEXPR_NUM_THREADS": "1",
    "VECLIB_MAXIMUM_THREADS": "1",
}


class QualificationError(RuntimeError):
    pass


def utc_now() -> str:
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def write_json(path: Path, value: Any, *, compact: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = (
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        if compact
        else json.dumps(value, ensure_ascii=False, indent=2)
    )
    path.write_text(text + "\n", encoding="utf-8")


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def require_hash(path: Path, expected: str, label: str) -> str:
    if not path.is_file():
        raise QualificationError(f"missing required {label}: {path}")
    actual = sha256_file(path)
    if actual != expected:
        raise QualificationError(
            f"{label} SHA-256 mismatch: expected={expected} actual={actual} path={path}"
        )
    return actual


def normcase_path(path: Path) -> str:
    return os.path.normcase(os.path.abspath(str(path)))


def inventory_summary(root: Path) -> dict[str, Any]:
    rows = []
    for p in sorted(
        (x for x in root.rglob("*") if x.is_file()),
        key=lambda x: x.relative_to(root).as_posix(),
    ):
        rows.append(
            {
                "path": p.relative_to(root).as_posix(),
                "bytes": p.stat().st_size,
                "sha256": sha256_file(p),
            }
        )
    payload = json.dumps(
        rows, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return {
        "root": str(root),
        "file_count": len(rows),
        "total_bytes": sum(row["bytes"] for row in rows),
        "inventory_root_sha256": hashlib.sha256(payload).hexdigest(),
    }


def unsafe_zip_member(name: str) -> bool:
    p = PurePosixPath(name.replace("\\", "/"))
    return p.is_absolute() or ".." in p.parts or bool(p.parts and ":" in p.parts[0])


def extract_clean_package(zip_path: Path, destination: Path) -> tuple[Path, dict[str, Any]]:
    destination.mkdir(parents=True, exist_ok=False)
    with zipfile.ZipFile(zip_path, "r") as zf:
        bad_paths, symlinks = [], []
        file_entries = 0
        for info in zf.infolist():
            if unsafe_zip_member(info.filename):
                bad_paths.append(info.filename)
            mode = (info.external_attr >> 16) & 0xFFFF
            if stat.S_ISLNK(mode):
                symlinks.append(info.filename)
            if not info.is_dir():
                file_entries += 1
        if bad_paths or symlinks:
            raise QualificationError(
                f"unsafe sealed launch archive: paths={bad_paths[:5]} symlinks={symlinks[:5]}"
            )
        zf.extractall(destination)

    matches = list(destination.rglob("launch/EUROPE1890_DAY1_LAUNCH_CONFIG.json"))
    if len(matches) != 1:
        raise QualificationError(f"expected one launch config; found {len(matches)}")
    package_root = matches[0].parent.parent

    require_hash(package_root / "launch/EUROPE1890_DAY1_LAUNCH_CONFIG.json", EXPECTED["launch_config"], "extracted launch config")
    require_hash(package_root / "realization/EUROPE1890_DAY0_ACTUAL_REALIZATION.json", EXPECTED["day0"], "extracted Day-0 realization")
    require_hash(package_root / "checkpoint/EUROPE1890_PRELAUNCH_CHECKPOINT.json", EXPECTED["prelaunch_checkpoint"], "extracted prelaunch checkpoint")
    require_hash(package_root / "tools/prelaunch/launch_actual_realization.py", EXPECTED["launcher"], "extracted launcher")

    summary = inventory_summary(package_root)
    summary.update(
        {
            "sealed_zip": str(zip_path),
            "sealed_zip_sha256": sha256_file(zip_path),
            "zip_file_entry_count": file_entries,
            "package_root": str(package_root),
        }
    )
    return package_root, summary


def run_process(command: list[str], *, env: dict[str, str], cwd: Path | None,
                stdout_path: Path, stderr_path: Path) -> dict[str, Any]:
    start_wall = utc_now()
    start = time.perf_counter()
    proc = subprocess.run(
        command,
        cwd=str(cwd) if cwd else None,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    elapsed = time.perf_counter() - start
    stdout_path.write_text(proc.stdout, encoding="utf-8")
    stderr_path.write_text(proc.stderr, encoding="utf-8")
    return {
        "command": command,
        "started_at_utc": start_wall,
        "completed_at_utc": utc_now(),
        "elapsed_seconds": round(elapsed, 6),
        "exit_code": proc.returncode,
        "stdout_file": str(stdout_path),
        "stderr_file": str(stderr_path),
        "stdout_bytes": stdout_path.stat().st_size,
        "stderr_bytes": stderr_path.stat().st_size,
    }


def bounded_diff(a: Any, b: Any, limit: int = 200) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    def walk(x: Any, y: Any, path: str) -> None:
        if len(out) >= limit:
            return
        if type(x) is not type(y):
            out.append({"path": path, "kind": "TYPE", "a": type(x).__name__, "b": type(y).__name__})
            return
        if isinstance(x, dict):
            ax, bx = set(x), set(y)
            for k in sorted(ax - bx, key=str):
                out.append({"path": f"{path}.{k}", "kind": "A_ONLY_KEY"})
                if len(out) >= limit: return
            for k in sorted(bx - ax, key=str):
                out.append({"path": f"{path}.{k}", "kind": "B_ONLY_KEY"})
                if len(out) >= limit: return
            for k in sorted(ax & bx, key=str):
                walk(x[k], y[k], f"{path}.{k}")
                if len(out) >= limit: return
        elif isinstance(x, list):
            if len(x) != len(y):
                out.append({"path": path, "kind": "LENGTH", "a": len(x), "b": len(y)})
            for i, (xx, yy) in enumerate(zip(x, y)):
                walk(xx, yy, f"{path}[{i}]")
                if len(out) >= limit: return
        elif x != y:
            sx, sy = repr(x), repr(y)
            out.append({"path": path, "kind": "VALUE", "a": sx[:400], "b": sy[:400]})
    walk(a, b, "$")
    return out


def make_evidence_zip(evidence_dir: Path, zip_path: Path) -> str:
    checksum_rows = []
    for p in sorted((x for x in evidence_dir.iterdir() if x.is_file()), key=lambda x: x.name):
        if p.name in {"SHA256SUMS.txt", zip_path.name}:
            continue
        checksum_rows.append(f"{sha256_file(p)}  {p.name}")
    (evidence_dir / "SHA256SUMS.txt").write_text("\n".join(checksum_rows) + "\n", encoding="utf-8")
    if zip_path.exists():
        raise QualificationError(f"evidence ZIP already exists: {zip_path}")
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for p in sorted((x for x in evidence_dir.iterdir() if x.is_file() and x != zip_path), key=lambda x: x.name):
            zf.write(p, arcname=p.name)
    return sha256_file(zip_path)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(r"D:\HWS"))
    args = parser.parse_args()
    root = args.root.resolve()

    expected_python = root / "envs/europe1890-win31210/Scripts/python.exe"
    if normcase_path(Path(sys.executable)) != normcase_path(expected_python):
        raise QualificationError(f"run L2-C with the qualified interpreter: {expected_python}")
    if sys.version_info[:3] != (3, 12, 10):
        raise QualificationError(f"requires CPython 3.12.10; got {platform.python_version()}")

    # Profile inherited by every actual launcher/validator child process.
    child_env = os.environ.copy()
    child_env.update(PROFILE_ENV)
    # Thread controls also apply to this harness before numerical imports.
    for k, v in PROFILE_ENV.items():
        if k != "PYTHONHASHSEED":
            os.environ[k] = v

    import numpy as np
    import scipy
    import sklearn
    import joblib
    import threadpoolctl
    import hws32.replay
    import hws32.checkpoint
    import hws32.events
    from hws32.checkpoint import read_checkpoint
    from hws32.replay import replay_events, replay_hash
    from hws32.state import canonical_json_hash

    actual_versions = {
        "python": platform.python_version(),
        "numpy": np.__version__,
        "scipy": scipy.__version__,
        "scikit_learn": sklearn.__version__,
        "joblib": joblib.__version__,
        "threadpoolctl": threadpoolctl.__version__,
    }
    required_versions = {
        "python": "3.12.10",
        "numpy": "2.3.5",
        "scipy": "1.15.2",
        "scikit_learn": "1.6.1",
        "joblib": "1.5.3",
        "threadpoolctl": "3.6.0",
    }
    if actual_versions != required_versions:
        raise QualificationError(f"qualified package drift: expected={required_versions} actual={actual_versions}")

    require_hash(Path(hws32.replay.__file__), EXPECTED["installed_replay"], "installed hws32.replay")
    require_hash(Path(hws32.checkpoint.__file__), EXPECTED["installed_checkpoint"], "installed hws32.checkpoint")
    require_hash(Path(hws32.events.__file__), EXPECTED["installed_events"], "installed hws32.events")

    sealed_hws = root / "authoritative/sealed/HWS_3.5.0_RELEASE.zip"
    sealed_launch = root / "authoritative/sealed/ELBA_WORLD_EUROPE_1890_DAY1_LAUNCH_PACKAGE_v1.0.2.zip"
    sealed_run = root / "authoritative/sealed/ELBA_WORLD_EUROPE_1890_ACTUAL_RUN_001_ATTEMPT_3_COMPLETE_v1.0.0.zip"
    wheel = root / "sources/hws350/HWS_3.5.0_RELEASE/dist/hws32-3.5.0-py3-none-any.whl"
    require_hash(sealed_hws, EXPECTED["hws_zip"], "sealed HWS archive")
    require_hash(sealed_launch, EXPECTED["launch_zip"], "sealed Day-1 launch archive")
    require_hash(sealed_run, EXPECTED["run_zip"], "sealed Run 001 archive")
    require_hash(wheel, EXPECTED["wheel"], "frozen HWS wheel")

    # Preserve the terminal L2-B1 governance stop and capture it in L2-C evidence.
    b1_latch = root / "governance/GATE_L2B1_JAN1891_LOCAL_REPRODUCTION_INVOCATION_LATCH.json"
    if not b1_latch.is_file():
        raise QualificationError("L2-B1 terminal latch is missing")
    b1_latch_before_sha = sha256_file(b1_latch)
    b1_doc = load_json(b1_latch)
    if (b1_doc.get("status") != "TERMINAL_STOP"
            or b1_doc.get("classification") != "FAIL_FULL_LOCAL_REPRODUCTION_SEMANTIC_MISMATCH"
            or b1_doc.get("automatic_retry") is not False):
        raise QualificationError("L2-B1 latch does not show the expected terminal diagnostic stop")

    l2c_latch = root / "governance/GATE_L2C_WINDOWS_NATIVE_DETERMINISM_QUALIFICATION_LATCH.json"
    if l2c_latch.exists():
        raise QualificationError("L2-C latch already exists; this qualification is single-attempt")

    source_day1 = root / "sources/day1_launch_v1.0.2"
    source_run001 = root / "sources/run001_attempt3"
    source_day1_before = inventory_summary(source_day1)
    source_run001_before = inventory_summary(source_run001)

    stamp = time.strftime("%Y%m%d_%H%M%S")
    qroot = root / "experiments/windows_native_determinism" / f"qualification_{stamp}"
    governance_dir = qroot / "governance"
    evidence_dir = qroot / "evidence"
    governance_dir.mkdir(parents=True, exist_ok=False)
    evidence_dir.mkdir(parents=True)

    # Probe the exact child process profile, including PYTHONHASHSEED at startup.
    env_probe_code = r"""
import json, os, platform, sys
import numpy, scipy, sklearn, joblib, threadpoolctl
print(json.dumps({
  "python_version": platform.python_version(),
  "python_full": sys.version,
  "python_executable": sys.executable,
  "platform": platform.platform(),
  "machine": platform.machine(),
  "hash_randomization_flag": sys.flags.hash_randomization,
  "profile_env": {k: os.environ.get(k) for k in [
    "PYTHONHASHSEED","OMP_NUM_THREADS","OPENBLAS_NUM_THREADS",
    "MKL_NUM_THREADS","NUMEXPR_NUM_THREADS","VECLIB_MAXIMUM_THREADS"
  ]},
  "packages": {
    "numpy": numpy.__version__, "scipy": scipy.__version__,
    "scikit_learn": sklearn.__version__, "joblib": joblib.__version__,
    "threadpoolctl": threadpoolctl.__version__
  },
  "threadpools": threadpoolctl.threadpool_info()
}, ensure_ascii=False, indent=2))
"""
    probe = subprocess.run([sys.executable, "-c", env_probe_code], env=child_env,
                           capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    if probe.returncode != 0:
        raise QualificationError(f"execution-profile probe failed: {probe.stderr}")
    profile = json.loads(probe.stdout)
    profile.update({
        "schema": "EUROPE1890_WINDOWS_EXECUTION_PROFILE_1",
        "profile_id": "EUROPE1890_WINDOWS_EXECUTION_PROFILE_V1",
        "frozen_hws": "3.5.0",
        "determinism_policy": {
            "same_qualified_windows_profile_requires_byte_exact_reproduction": True,
            "cross_platform_bitwise_exact_not_required": True,
        },
    })
    write_json(evidence_dir / "WINDOWS_EXECUTION_PROFILE_v1.0.0.json", profile)

    pip = subprocess.run([sys.executable, "-m", "pip", "check"], env=child_env,
                         capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    (evidence_dir / "PIP_CHECK.txt").write_text(pip.stdout + pip.stderr, encoding="utf-8")
    if pip.returncode != 0:
        raise QualificationError("pip check failed")

    print("Gate L2-C: preparing independent clean inputs A/B/C...")
    package_roots: dict[str, Path] = {}
    extraction_summaries: dict[str, dict[str, Any]] = {}
    for label in RUN_LABELS:
        run_dir = qroot / f"run_{label}"
        package_root, summary = extract_clean_package(sealed_launch, run_dir / "input_extracted")
        package_roots[label] = package_root
        extraction_summaries[label] = summary
    inv_roots = {k: v["inventory_root_sha256"] for k, v in extraction_summaries.items()}
    if len(set(inv_roots.values())) != 1:
        raise QualificationError(f"A/B/C extracted input inventories differ: {inv_roots}")
    write_json(evidence_dir / "CLEAN_EXTRACTION_INVENTORIES.json", {
        "schema": "HWS_GATE_L2C_CLEAN_EXTRACTION_INVENTORIES_1",
        "runs": extraction_summaries,
        "all_three_inventory_roots_exact": True,
    })

    # One zero-tick preflight on A is sufficient because A/B/C input inventories are byte-identical.
    preflight_results: dict[str, dict[str, Any]] = {}
    for name, rel in (
        ("INVARIANCE", "tests/validate_frozen_realization_invariance.py"),
        ("INDEPENDENT", "tests/validate_prelaunch_independent.py"),
        ("FORMAL", "tests/validate_prelaunch.py"),
        ("RUNTIME", "tests/validate_runtime_representation_repair.py"),
    ):
        res = run_process(
            [sys.executable, str(package_roots["A"] / rel), "--root", str(package_roots["A"]), "--no-write"],
            env=child_env, cwd=package_roots["A"],
            stdout_path=evidence_dir / f"PREFLIGHT_{name}_STDOUT.txt",
            stderr_path=evidence_dir / f"PREFLIGHT_{name}_STDERR.txt",
        )
        preflight_results[name] = res
        if res["exit_code"] != 0:
            raise QualificationError(f"zero-tick preflight {name} failed; no launch performed")

    launch_config = load_json(package_roots["A"] / "launch/EUROPE1890_DAY1_LAUNCH_CONFIG.json")
    if launch_config["hws_execution_manifest"]["execution_id"] != EXPECTED["execution_id"]:
        raise QualificationError("execution ID mismatch")

    authority = {
        "schema": "EUROPE1890-DAY1-LAUNCH-AUTHORITY-1",
        "artifact_id": "EUROPE1890-WINDOWS-NATIVE-DETERMINISM-QUALIFICATION-AUTHORITY",
        "artifact_version": "1.0.0",
        "decision": "DAY-1 LAUNCH AUTHORIZED",
        "project": "ELBA_WORLD_EUROPE_1890",
        "authority_class": "PROJECT_AUTHOR_OR_DELEGATED_MAIN_GOVERNANCE",
        "execution_id": EXPECTED["execution_id"],
        "launch_config_sha256": EXPECTED["launch_config"],
        "effective_not_before": "1891-01-01T00:00:00",
        "self_granted": False,
        "status": "FORMAL_PROJECT_AUTHORITY_GRANT",
        "authorization_basis": {
            "basis": "PROJECT_AUTHOR_APPROVED_LOCALIZATION_ROADMAP_AND_INSTRUCTED_PROCEED",
            "message_timestamp_utc": "2026-08-17T03:12:11Z",
            "message_text": "我认可上述规划。让我们进入下一步",
            "scope_interpretation": "technical noncanonical qualification only",
        },
        "qualification_scope": {
            "purpose": "WINDOWS_NATIVE_BITWISE_DETERMINISM_QUALIFICATION",
            "precommitted_run_labels": list(RUN_LABELS),
            "precommitted_successful_run_count": 3,
            "same_input_required": True,
            "same_execution_profile_required": True,
            "compare_only_after_three_successful_runs": True,
            "automatic_retry": False,
            "outcome_selection": False,
            "reroll_semantics": False,
            "official_project_tick_authorized": False,
            "official_project_tick_increment": 0,
            "replaces_run001": False,
            "canon_authority": False,
            "canonical_freeze_change": False,
            "february_1891_authorized": False,
        },
        "legacy_cross_platform_note": {
            "l2b2_report_sha256": EXPECTED["l2b2_report_sha256"],
            "policy": "Linux-to-Windows bitwise identity is not an L2-C acceptance requirement.",
        },
    }
    authority_path = governance_dir / "EUROPE1890_WINDOWS_NATIVE_DETERMINISM_QUALIFICATION_AUTHORITY_v1.0.0.json"
    write_json(authority_path, authority, compact=True)
    authority_sha = sha256_file(authority_path)

    # Frozen-launcher authority prevalidation before latch/launch.
    old_path = list(sys.path)
    try:
        sys.path.insert(0, str(package_roots["A"] / "tools/prelaunch"))
        launcher_a = package_roots["A"] / "tools/prelaunch/launch_actual_realization.py"
        spec = importlib.util.spec_from_file_location("l2c_launcher", launcher_a)
        if spec is None or spec.loader is None:
            raise QualificationError("cannot import frozen launcher")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        mod.validate_external_launch_authority(
            authority,
            authority_file_sha256=authority_sha,
            expected_authority_file_sha256=authority_sha,
            expected_execution_id=EXPECTED["execution_id"],
            expected_launch_config_sha256=EXPECTED["launch_config"],
        )
    finally:
        sys.path[:] = old_path
    write_json(evidence_dir / "AUTHORITY_VALIDATION.json", {
        "schema": "HWS_GATE_L2C_AUTHORITY_VALIDATION_1",
        "authority_sha256": authority_sha,
        "frozen_launcher_validation": "PASS",
        "qualification_scope": authority["qualification_scope"],
    })

    # Global single-attempt latch for the complete A/B/C qualification.
    latch: dict[str, Any] = {
        "schema": "HWS_GATE_L2C_WINDOWS_NATIVE_DETERMINISM_LATCH_1",
        "gate": "L2-C",
        "status": "ARMED",
        "armed_at_utc": utc_now(),
        "qualification_root": str(qroot),
        "execution_profile_id": "EUROPE1890_WINDOWS_EXECUTION_PROFILE_V1",
        "planned_run_labels": list(RUN_LABELS),
        "planned_run_count": 3,
        "invocations_started": 0,
        "invocations_completed": 0,
        "completed_runs": [],
        "automatic_retry": False,
        "outcome_selection": False,
        "reroll_semantics": False,
        "official_project_tick_increment": 0,
        "replaces_run001": False,
        "canon_authority": False,
        "february_1891_authorized": False,
        "authority_sha256": authority_sha,
    }
    write_json(l2c_latch, latch)

    print("Gate L2-C: executing precommitted Windows runs A/B/C sequentially...")
    invocation_records: dict[str, dict[str, Any]] = {}
    launch_failure: str | None = None
    for index, label in enumerate(RUN_LABELS, 1):
        package_root = package_roots[label]
        output_dir = qroot / f"run_{label}/output"
        if output_dir.exists():
            launch_failure = f"FAIL_OUTPUT_ALREADY_EXISTS_RUN_{label}"
            break
        latch["status"] = f"INVOKING_RUN_{label}"
        latch["current_run"] = label
        latch["invocations_started"] = index
        write_json(l2c_latch, latch)
        print(f"  [{index}/3] Run {label}")
        rec = run_process(
            [sys.executable, str(package_root / "tools/prelaunch/launch_actual_realization.py"),
             "--root", str(package_root), "--authority", str(authority_path),
             "--authority-sha256", authority_sha, "--output", str(output_dir)],
            env=child_env, cwd=package_root,
            stdout_path=evidence_dir / f"RUN_{label}_LAUNCHER_STDOUT.txt",
            stderr_path=evidence_dir / f"RUN_{label}_LAUNCHER_STDERR.txt",
        )
        rec.update({"label": label, "output": str(output_dir)})
        invocation_records[label] = rec
        write_json(evidence_dir / f"RUN_{label}_INVOCATION.json", rec)
        latch["invocations_completed"] = index
        latch["completed_runs"].append({"label": label, "exit_code": rec["exit_code"]})
        if rec["exit_code"] != 0:
            launch_failure = f"FAIL_LAUNCHER_NONZERO_RUN_{label}_NO_RETRY"
            latch["status"] = launch_failure
            write_json(l2c_latch, latch)
            break
        latch["status"] = f"RUN_{label}_COMPLETED"
        write_json(l2c_latch, latch)

    comparison: dict[str, Any] | None = None
    if launch_failure is None and len(invocation_records) == 3:
        manifests: dict[str, dict[str, Any]] = {}
        parsed: dict[str, dict[str, Any]] = {}
        for label in RUN_LABELS:
            out = qroot / f"run_{label}/output"
            names = sorted(p.name for p in out.iterdir() if p.is_file())
            if names != sorted(EXPECTED_OUTPUT_NAMES):
                raise QualificationError(f"Run {label} output file set mismatch: {names}")
            state_p = out / EXPECTED_OUTPUT_NAMES[0]
            events_p = out / EXPECTED_OUTPUT_NAMES[1]
            checkpoint_p = out / EXPECTED_OUTPUT_NAMES[2]
            state = load_json(state_p)
            events = load_json(events_p)
            checkpoint_raw = load_json(checkpoint_p)
            checkpoint_verified = read_checkpoint(checkpoint_p)
            replayed = replay_events(checkpoint_raw["genesis_state"], events, verify=True)
            m = {
                "label": label,
                "files": {
                    "state": {"bytes": state_p.stat().st_size, "sha256": sha256_file(state_p)},
                    "events": {"bytes": events_p.stat().st_size, "sha256": sha256_file(events_p)},
                    "checkpoint": {"bytes": checkpoint_p.stat().st_size, "sha256": sha256_file(checkpoint_p)},
                },
                "event_count": len(events),
                "contribution_count": len(checkpoint_raw.get("contributions", [])),
                "final_state_sha256": canonical_json_hash(state),
                "final_event_sha256": replay_hash(events),
                "checkpoint_payload_sha256": checkpoint_raw.get("checkpoint_payload_sha256"),
                "checkpoint_reader_exact_object": checkpoint_verified == checkpoint_raw,
                "direct_replay_state_equals_output": replayed.state == state,
                "direct_replay_final_state_sha256": replayed.final_state_sha256,
                "direct_replay_final_event_sha256": replayed.final_event_sha256,
                "event_hash_sequence": [e.get("event_sha256") for e in events],
                "event_type_sequence": [e.get("event_type") for e in events],
                "contributions": checkpoint_raw.get("contributions", []),
            }
            m["independent_validation_pass"] = all([
                m["event_count"] == EXPECTED["event_count"],
                m["contribution_count"] == EXPECTED["contribution_count"],
                m["checkpoint_reader_exact_object"], m["direct_replay_state_equals_output"],
                m["direct_replay_final_state_sha256"] == m["final_state_sha256"],
                m["direct_replay_final_event_sha256"] == m["final_event_sha256"],
            ])
            if not m["independent_validation_pass"]:
                raise QualificationError(f"Run {label} failed independent replay/checkpoint validation")
            manifests[label] = m
            parsed[label] = {"state": state, "events": events, "checkpoint": checkpoint_raw}
            small = copy.deepcopy(m)
            small.pop("event_hash_sequence"); small.pop("event_type_sequence"); small.pop("contributions")
            write_json(evidence_dir / f"RUN_{label}_OUTPUT_MANIFEST.json", small)

        state_file = [manifests[x]["files"]["state"]["sha256"] for x in RUN_LABELS]
        events_file = [manifests[x]["files"]["events"]["sha256"] for x in RUN_LABELS]
        checkpoint_file = [manifests[x]["files"]["checkpoint"]["sha256"] for x in RUN_LABELS]
        checks = {
            "THREE_SUCCESSFUL_PRECOMMITTED_RUNS": all(invocation_records[x]["exit_code"] == 0 for x in RUN_LABELS),
            "INPUT_EXTRACTION_INVENTORY_EXACT": len(set(inv_roots.values())) == 1,
            "RUN_VALIDATION_3_OF_3": all(manifests[x]["independent_validation_pass"] for x in RUN_LABELS),
            "EVENT_COUNT_22_ALL": all(manifests[x]["event_count"] == 22 for x in RUN_LABELS),
            "CONTRIBUTION_COUNT_21_ALL": all(manifests[x]["contribution_count"] == 21 for x in RUN_LABELS),
            "STATE_FILE_SHA_EXACT_3_OF_3": len(set(state_file)) == 1,
            "EVENTS_FILE_SHA_EXACT_3_OF_3": len(set(events_file)) == 1,
            "CHECKPOINT_FILE_SHA_EXACT_3_OF_3": len(set(checkpoint_file)) == 1,
            "FINAL_STATE_HASH_EXACT_3_OF_3": len({manifests[x]["final_state_sha256"] for x in RUN_LABELS}) == 1,
            "FINAL_EVENT_HASH_EXACT_3_OF_3": len({manifests[x]["final_event_sha256"] for x in RUN_LABELS}) == 1,
            "CHECKPOINT_PAYLOAD_HASH_EXACT_3_OF_3": len({manifests[x]["checkpoint_payload_sha256"] for x in RUN_LABELS}) == 1,
            "EVENT_HASH_SEQUENCE_EXACT_3_OF_3": manifests["A"]["event_hash_sequence"] == manifests["B"]["event_hash_sequence"] == manifests["C"]["event_hash_sequence"],
            "EVENT_TYPE_SEQUENCE_EXACT_3_OF_3": manifests["A"]["event_type_sequence"] == manifests["B"]["event_type_sequence"] == manifests["C"]["event_type_sequence"],
            "CONTRIBUTIONS_EXACT_3_OF_3": manifests["A"]["contributions"] == manifests["B"]["contributions"] == manifests["C"]["contributions"],
            "STATE_JSON_EXACT_3_OF_3": parsed["A"]["state"] == parsed["B"]["state"] == parsed["C"]["state"],
            "EVENTS_JSON_EXACT_3_OF_3": parsed["A"]["events"] == parsed["B"]["events"] == parsed["C"]["events"],
            "CHECKPOINT_JSON_EXACT_3_OF_3": parsed["A"]["checkpoint"] == parsed["B"]["checkpoint"] == parsed["C"]["checkpoint"],
        }
        bitwise = all(checks.values())
        prior = {
            "state_file": state_file[0] == EXPECTED["b1_state_file"],
            "events_file": events_file[0] == EXPECTED["b1_events_file"],
            "checkpoint_file": checkpoint_file[0] == EXPECTED["b1_checkpoint_file"],
            "final_state": manifests["A"]["final_state_sha256"] == EXPECTED["b1_final_state"],
            "final_event": manifests["A"]["final_event_sha256"] == EXPECTED["b1_final_event"],
            "checkpoint_payload": manifests["A"]["checkpoint_payload_sha256"] == EXPECTED["b1_checkpoint_payload"],
        }
        prior["all_six_exact"] = all(prior.values())
        diffs = {}
        if not bitwise:
            diffs = {
                "A_vs_B_state": bounded_diff(parsed["A"]["state"], parsed["B"]["state"]),
                "A_vs_B_events": bounded_diff(parsed["A"]["events"], parsed["B"]["events"]),
                "A_vs_B_checkpoint": bounded_diff(parsed["A"]["checkpoint"], parsed["B"]["checkpoint"]),
                "A_vs_C_state": bounded_diff(parsed["A"]["state"], parsed["C"]["state"]),
                "A_vs_C_events": bounded_diff(parsed["A"]["events"], parsed["C"]["events"]),
                "A_vs_C_checkpoint": bounded_diff(parsed["A"]["checkpoint"], parsed["C"]["checkpoint"]),
            }
        comparison = {
            "schema": "HWS_GATE_L2C_WINDOWS_NATIVE_DETERMINISM_COMPARISON_1",
            "checks": checks,
            "failed_checks": [k for k, v in checks.items() if not v],
            "bitwise_exact_3_of_3": bitwise,
            "run_fingerprints": {
                x: {
                    "state_file_sha256": manifests[x]["files"]["state"]["sha256"],
                    "events_file_sha256": manifests[x]["files"]["events"]["sha256"],
                    "checkpoint_file_sha256": manifests[x]["files"]["checkpoint"]["sha256"],
                    "final_state_sha256": manifests[x]["final_state_sha256"],
                    "final_event_sha256": manifests[x]["final_event_sha256"],
                    "checkpoint_payload_sha256": manifests[x]["checkpoint_payload_sha256"],
                    "event_count": manifests[x]["event_count"],
                    "contribution_count": manifests[x]["contribution_count"],
                } for x in RUN_LABELS
            },
            "prior_l2b1_windows_reference": {
                "acceptance_requirement": False,
                "match": prior,
                "interpretation": "If all_six_exact=true, prior L2-B1 plus A/B/C give four observed identical Windows fingerprints.",
            },
            "rng_access_trace_note": {
                "direct_rng_trace_file_compared": False,
                "reason": "Frozen Day-1 launcher does not persist core.rng_access_trace; hwsctl v1 should persist its hash for future formal runs.",
            },
            "diffs_if_any": diffs,
        }
        write_json(evidence_dir / "WINDOWS_NATIVE_DETERMINISM_COMPARISON.json", comparison)

    # Protected artifacts must remain untouched.
    source_day1_after = inventory_summary(source_day1)
    source_run001_after = inventory_summary(source_run001)
    b1_latch_after_sha = sha256_file(b1_latch)
    protected = {
        "sealed_hws_sha256": sha256_file(sealed_hws),
        "sealed_launch_sha256": sha256_file(sealed_launch),
        "sealed_run001_sha256": sha256_file(sealed_run),
        "day1_source_tree_before": source_day1_before,
        "day1_source_tree_after": source_day1_after,
        "run001_source_tree_before": source_run001_before,
        "run001_source_tree_after": source_run001_after,
        "b1_latch_before_sha256": b1_latch_before_sha,
        "b1_latch_after_sha256": b1_latch_after_sha,
    }
    protected["all_protected_unchanged"] = all([
        protected["sealed_hws_sha256"] == EXPECTED["hws_zip"],
        protected["sealed_launch_sha256"] == EXPECTED["launch_zip"],
        protected["sealed_run001_sha256"] == EXPECTED["run_zip"],
        source_day1_before["inventory_root_sha256"] == source_day1_after["inventory_root_sha256"],
        source_run001_before["inventory_root_sha256"] == source_run001_after["inventory_root_sha256"],
        b1_latch_before_sha == b1_latch_after_sha,
    ])
    write_json(evidence_dir / "PROTECTED_ARTIFACT_INTEGRITY.json", protected)

    if launch_failure:
        classification = launch_failure
    elif comparison is None:
        classification = "FAIL_COMPARISON_NOT_COMPLETED_NO_RERUN"
    elif not protected["all_protected_unchanged"]:
        classification = "FAIL_PROTECTED_ARTIFACT_MUTATION_STOP"
    elif comparison["bitwise_exact_3_of_3"]:
        classification = "PASS_WINDOWS_NATIVE_BITWISE_DETERMINISM_3_OF_3"
    else:
        classification = "FAIL_WINDOWS_NATIVE_BITWISE_DETERMINISM_MISMATCH"

    latch.update({"status": "TERMINAL_STOP", "classification": classification, "terminal_at_utc": utc_now()})
    write_json(l2c_latch, latch)

    # Include copies of both latches; this also closes the minor L2-B1 evidence-packaging gap.
    shutil.copy2(b1_latch, evidence_dir / "L2B1_TERMINAL_LATCH_COPY.json")
    shutil.copy2(l2c_latch, evidence_dir / "L2C_TERMINAL_LATCH_COPY.json")
    shutil.copy2(authority_path, evidence_dir / authority_path.name)

    result = {
        "schema": "HWS_GATE_L2C_WINDOWS_NATIVE_DETERMINISM_QUALIFICATION_RESULT_1",
        "version": VERSION,
        "generated_at_utc": utc_now(),
        "classification": classification,
        "execution_profile": {"profile_id": "EUROPE1890_WINDOWS_EXECUTION_PROFILE_V1", "packages": actual_versions, "profile_env": PROFILE_ENV},
        "qualification": {
            "planned_runs": list(RUN_LABELS),
            "launcher_invocations_started": latch["invocations_started"],
            "launcher_invocations_completed": latch["invocations_completed"],
            "automatic_retry": False,
            "outcome_selection": False,
            "input_inventory_exact_A_B_C": len(set(inv_roots.values())) == 1,
            "bitwise_exact_3_of_3": comparison["bitwise_exact_3_of_3"] if comparison else False,
            "prior_l2b1_windows_execution_all_six_exact": comparison["prior_l2b1_windows_reference"]["match"]["all_six_exact"] if comparison else False,
        },
        "fingerprint": comparison["run_fingerprints"]["A"] if comparison else None,
        "preflight": {name: res["exit_code"] for name, res in preflight_results.items()},
        "protection": {"all_protected_unchanged": protected["all_protected_unchanged"], "b1_latch_unchanged": b1_latch_before_sha == b1_latch_after_sha},
        "governance_boundary": {
            "noncanonical_technical_qualification": True,
            "official_project_tick_increment": 0,
            "official_second_tick": False,
            "reroll_semantics": False,
            "replaces_run001": False,
            "canon_granted": False,
            "canonical_freeze_changed": False,
            "february_1891_authorized": False,
        },
        "gate_disposition": "GATE_L2_READY_TO_CLOSE_AND_BEGIN_HWSCTL_CONTROL_PLANE" if classification == "PASS_WINDOWS_NATIVE_BITWISE_DETERMINISM_3_OF_3" else "STOP_FOR_MAIN_GOVERNANCE_DIAGNOSIS_NO_RERUN",
    }
    write_json(evidence_dir / "HWS_GATE_L2C_RESULT_v1.0.0.json", result)

    zip_path = evidence_dir / "HWS_GATE_L2C_WINDOWS_NATIVE_DETERMINISM_EVIDENCE_v1.0.0.zip"
    zip_sha = make_evidence_zip(evidence_dir, zip_path)

    print()
    print("HWS Gate L2-C Windows native determinism qualification complete.")
    print(f"Classification: {classification}")
    print()
    print(f"Precommitted runs completed: {latch['invocations_completed']} / 3")
    print("Automatic retry: False")
    print("Outcome selection: False")
    if comparison:
        fp = comparison["run_fingerprints"]["A"]
        print(f"Byte-exact A/B/C: {comparison['bitwise_exact_3_of_3']}")
        print(f"State file SHA-256:      {fp['state_file_sha256']}")
        print(f"Events file SHA-256:     {fp['events_file_sha256']}")
        print(f"Checkpoint file SHA-256: {fp['checkpoint_file_sha256']}")
        print(f"Final state SHA-256:     {fp['final_state_sha256']}")
        print(f"Final event SHA-256:     {fp['final_event_sha256']}")
        print(f"Checkpoint payload SHA:  {fp['checkpoint_payload_sha256']}")
        print(f"Matches prior L2-B1 Windows fingerprint: {comparison['prior_l2b1_windows_reference']['match']['all_six_exact']}")
    print(f"Protected artifacts unchanged: {protected['all_protected_unchanged']}")
    print()
    print(f"Qualification root: {qroot}")
    print(f"Evidence ZIP: {zip_path}")
    print(f"Evidence ZIP SHA-256: {zip_sha}")
    print()
    print("TERMINAL STOP: L2-C will not automatically rerun.")
    return 0 if classification == "PASS_WINDOWS_NATIVE_BITWISE_DETERMINISM_3_OF_3" else 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except QualificationError as exc:
        print(f"\nQUALIFICATION STOP: {exc}", file=sys.stderr)
        raise SystemExit(2)
    except Exception:
        print("\nUNEXPECTED QUALIFICATION HARNESS FAILURE — NO AUTOMATIC RERUN.", file=sys.stderr)
        traceback.print_exc()
        raise SystemExit(3)
