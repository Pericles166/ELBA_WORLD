from __future__ import annotations

import hashlib
import importlib.resources
import json
import stat
import subprocess
import time
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any

from .config import ProjectConfig
from .errors import AuthorityError, IntegrityError, OneShotLatchError
from .runtime import child_environment, qualified_python
from .official_policy import reserve_official_authority
from .util import atomic_write_json, load_json, safe_id, sha256_file, write_json

OUTPUT_NAMES = (
    "EUROPE1890_DAY1_POST_BATCH_STATE.json",
    "EUROPE1890_DAY1_POST_BATCH_EVENTS.json",
    "EUROPE1890_DAY1_POST_BATCH_CHECKPOINT.json",
)
AUX_NAMES = (
    "HWSCTL_TRACE_MANIFEST.json",
    "HWSCTL_RNG_ACCESS_TRACE.json",
    "HWSCTL_RUNTIME_BRIDGE_EVIDENCE.json",
)

def _utc_now() -> str:
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

def _unsafe(name: str) -> bool:
    p = PurePosixPath(name.replace("\\", "/"))
    return p.is_absolute() or ".." in p.parts or (p.parts and ":" in p.parts[0])

def extract_sealed_day1(config: ProjectConfig, destination: Path) -> Path:
    sealed = config.path("sealed_day1")
    if sha256_file(sealed) != config.expected_hash("sealed_day1"):
        raise IntegrityError("sealed Day-1 archive hash mismatch")
    if destination.exists():
        raise IntegrityError(f"extraction destination exists: {destination}")
    destination.mkdir(parents=True, exist_ok=False)
    with zipfile.ZipFile(sealed, "r") as zf:
        for info in zf.infolist():
            mode = (info.external_attr >> 16) & 0xFFFF
            if _unsafe(info.filename) or stat.S_ISLNK(mode):
                raise IntegrityError(f"unsafe sealed archive member: {info.filename}")
        zf.extractall(destination)
    matches = list(destination.rglob("launch/EUROPE1890_DAY1_LAUNCH_CONFIG.json"))
    if len(matches) != 1:
        raise IntegrityError(f"expected one Day-1 package root, got {len(matches)}")
    return matches[0].parent.parent

def validate_noncanonical_authority(job: dict[str, Any], checkpoint_sha256: str) -> None:
    auth = job.get("authority")
    if not isinstance(auth, dict):
        raise AuthorityError("NONCANONICAL_RUN requires an embedded external authority object")
    required = {
        "schema": "HWSCTL-NONCANONICAL-AUTHORITY-1",
        "project": "ELBA_WORLD_EUROPE_1890",
        "grantor": "PROJECT_AUTHOR",
        "job_id": job.get("job_id"),
        "operation": "NONCANONICAL_RUN",
        "input_checkpoint_sha256": checkpoint_sha256,
        "months": 1,
        "self_granted": False,
        "official_project_tick_authorized": False,
        "canon_authority": False,
        "reroll": False,
        "automatic_retry": False,
    }
    mismatches = [k for k, expected in required.items() if auth.get(k) != expected]
    if mismatches:
        raise AuthorityError("noncanonical authority mismatch: " + ", ".join(sorted(mismatches)))
    if auth.get("status") != "FORMAL_PROJECT_AUTHOR_NONCANONICAL_GRANT":
        raise AuthorityError("noncanonical authority status is not a formal project-author grant")

def _manifest_outputs(output: Path) -> dict[str, Any]:
    files = {}
    for name in OUTPUT_NAMES + AUX_NAMES:
        p = output / name
        if not p.is_file():
            raise IntegrityError(f"expected output missing: {p}")
        files[name] = {"bytes": p.stat().st_size, "sha256": sha256_file(p)}
    return files

def _independent_validate(config: ProjectConfig, output: Path) -> dict[str, Any]:
    state = output / OUTPUT_NAMES[0]
    events = output / OUTPUT_NAMES[1]
    checkpoint = output / OUTPUT_NAMES[2]
    code = r'''
import json, sys
from pathlib import Path
from hws32.checkpoint import read_checkpoint
from hws32.replay import replay_events, replay_hash
from hws32.state import canonical_json_hash

s, e, c = map(Path, sys.argv[1:4])
state = json.loads(s.read_text(encoding="utf-8"))
events = json.loads(e.read_text(encoding="utf-8"))
raw = json.loads(c.read_text(encoding="utf-8"))
verified = read_checkpoint(c)
rep = replay_events(raw["genesis_state"], events, verify=True)
print(json.dumps({
    "passed": verified == raw and rep.state == state,
    "event_count": len(events),
    "contribution_count": len(raw.get("contributions", [])),
    "final_state_sha256": canonical_json_hash(state),
    "final_event_sha256": replay_hash(events),
    "checkpoint_payload_sha256": raw.get("checkpoint_payload_sha256"),
    "replay_state_sha256": rep.final_state_sha256,
    "replay_event_sha256": rep.final_event_sha256,
}, ensure_ascii=False))
'''
    proc = subprocess.run(
        [str(qualified_python(config)), "-c", code, str(state), str(events), str(checkpoint)],
        env=child_environment(config),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if proc.returncode != 0:
        raise IntegrityError("independent postrun validation failed: " + proc.stderr.strip())
    result = json.loads(proc.stdout)
    if result.get("passed") is not True:
        raise IntegrityError("postrun checkpoint/replay validation did not pass")
    return result

def _tree_inventory(root: Path) -> str:
    rows = []
    for p in sorted((x for x in root.rglob("*") if x.is_file()), key=lambda x: x.relative_to(root).as_posix()):
        rows.append((p.relative_to(root).as_posix(), p.stat().st_size, sha256_file(p)))
    return hashlib.sha256(json.dumps(rows, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()

def _package_evidence(evidence: Path) -> Path:
    sums = []
    for p in sorted((x for x in evidence.iterdir() if x.is_file() and x.name != "SHA256SUMS.txt"),
                    key=lambda x: x.name):
        sums.append(f"{sha256_file(p)}  {p.name}")
    (evidence / "SHA256SUMS.txt").write_text("\n".join(sums) + "\n", encoding="utf-8")
    z = evidence / "HWSCTL_EVIDENCE.zip"
    with zipfile.ZipFile(z, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for p in sorted((x for x in evidence.iterdir() if x.is_file() and x != z), key=lambda x: x.name):
            zf.write(p, arcname=p.name)
    return z

def execute_one_month(
    config: ProjectConfig,
    *,
    job_id: str,
    checkpoint: Path,
    authority: dict[str, Any] | None,
    authority_sha256: str | None = None,
    execution_kind: str = "NONCANONICAL_RUN",
    qualification_mode: bool = False,
    qualification_run_label: str | None = None,
) -> dict[str, Any]:
    safe_id(job_id, "job_id")
    checkpoint = checkpoint.resolve()
    if not checkpoint.is_file():
        raise IntegrityError(f"input checkpoint missing: {checkpoint}")
    checkpoint_sha = sha256_file(checkpoint)

    if not qualification_mode and execution_kind == "NONCANONICAL_RUN":
        validate_noncanonical_authority(
            {"job_id": job_id, "operation": "NONCANONICAL_RUN", "authority": authority},
            checkpoint_sha,
        )
    if not qualification_mode and execution_kind == "OFFICIAL_MONTH_RUN":
        if authority is None or authority_sha256 is None:
            raise IntegrityError("official execution requires validated authority and authority hash")
        reserve_official_authority(
            config, authority, authority_sha256, job_id=job_id
        )

    latch_dir = config.path("latch_dir")
    latch_dir.mkdir(parents=True, exist_ok=True)
    latch = latch_dir / f"{job_id}.json"
    if latch.exists():
        raise OneShotLatchError(f"one-shot latch already exists: {latch}")

    exp_root = config.path("official_runs") if execution_kind == "OFFICIAL_MONTH_RUN" else config.path("experiments")
    exp_root.mkdir(parents=True, exist_ok=True)
    run_root = exp_root / job_id
    if run_root.exists():
        raise OneShotLatchError(f"job experiment root already exists: {run_root}")
    run_root.mkdir(parents=True, exist_ok=False)

    input_extract = run_root / "input_extracted"
    output = run_root / "output"
    evidence = run_root / "evidence"
    evidence.mkdir()
    if authority is not None:
        write_json(evidence / "AUTHORITY.json", authority)
    if authority_sha256 is not None:
        write_json(evidence / "AUTHORITY_BINDING.json", {"sha256": authority_sha256, "execution_kind": execution_kind})

    package_root = extract_sealed_day1(config, input_extract)

    source_root = config.path("day1_source")
    source_before = _tree_inventory(source_root)
    official_before = {
        k: sha256_file(config.path(k))
        for k in ("official_state", "official_events", "official_checkpoint", "official_contributions")
    }

    latch_doc = {
        "schema": "HWSCTL-ONE-SHOT-LATCH-1",
        "job_id": job_id,
        "status": "ARMED",
        "armed_at_utc": _utc_now(),
        "automatic_retry": False,
        "invocation_limit": 1,
        "invocation_count": 0,
        "execution_kind": execution_kind,
        "qualification_mode": qualification_mode,
        "qualification_run_label": qualification_run_label,
        "official_project_tick_increment": 1 if execution_kind == "OFFICIAL_MONTH_RUN" else 0,
        "canon_authority": False,
    }
    atomic_write_json(latch, latch_doc)

    child_resource = importlib.resources.files("hwsctl.child").joinpath("one_month_runner.py")
    child_path = run_root / "one_month_runner.py"
    child_path.write_bytes(child_resource.read_bytes())

    cmd = [
        str(qualified_python(config)),
        str(child_path),
        "--package-root", str(package_root),
        "--checkpoint", str(checkpoint),
        "--output", str(output),
        "--months", "1",
    ]
    latch_doc["status"] = "INVOKING"
    latch_doc["invocation_count"] = 1
    latch_doc["invoked_at_utc"] = _utc_now()
    atomic_write_json(latch, latch_doc)

    started = time.perf_counter()
    proc = subprocess.run(
        cmd,
        env=child_environment(config),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    elapsed = time.perf_counter() - started

    (evidence / "LAUNCHER_STDOUT.txt").write_text(proc.stdout, encoding="utf-8")
    (evidence / "LAUNCHER_STDERR.txt").write_text(proc.stderr, encoding="utf-8")
    write_json(evidence / "INVOCATION.json", {
        "schema": "HWSCTL-INVOCATION-1",
        "job_id": job_id,
        "command": cmd,
        "exit_code": proc.returncode,
        "elapsed_seconds": round(elapsed, 6),
        "automatic_retry": False,
        "invocation_count": 1,
    })

    latch_doc["status"] = "COMPLETED_EXIT_ZERO" if proc.returncode == 0 else "COMPLETED_NONZERO_NO_RETRY"
    latch_doc["exit_code"] = proc.returncode
    latch_doc["completed_at_utc"] = _utc_now()
    atomic_write_json(latch, latch_doc)

    if proc.returncode != 0:
        raise IntegrityError(f"one-month child execution failed with exit {proc.returncode}; no retry permitted")

    files = _manifest_outputs(output)
    validation = _independent_validate(config, output)

    source_after = _tree_inventory(source_root)
    official_after = {
        k: sha256_file(config.path(k))
        for k in ("official_state", "official_events", "official_checkpoint", "official_contributions")
    }
    if source_before != source_after or official_before != official_after:
        raise IntegrityError("protected source/reference mutation detected")

    rng = load_json(output / "HWSCTL_RNG_ACCESS_TRACE.json")
    trace = load_json(output / "HWSCTL_TRACE_MANIFEST.json")

    result = {
        "schema": "HWSCTL-RUN-RESULT-1",
        "job_id": job_id,
        "passed": True,
        "execution_kind": execution_kind,
        "qualification_mode": qualification_mode,
        "qualification_run_label": qualification_run_label,
        "input_checkpoint": str(checkpoint),
        "input_checkpoint_sha256": checkpoint_sha,
        "output_dir": str(output),
        "files": files,
        "validation": validation,
        "trace_manifest": trace,
        "rng_access_trace_sha256": rng.get("trace_sha256"),
        "protected_unchanged": True,
        "automatic_retry": False,
        "invocation_count": 1,
        "official_project_tick_increment": 1 if execution_kind == "OFFICIAL_MONTH_RUN" else 0,
        "formal_output_status": "VALID_ACTUAL_OUTPUT_PENDING_FREEZE_GATE" if execution_kind == "OFFICIAL_MONTH_RUN" else "NONCANONICAL_OUTPUT",
        "canon_granted": False,
    }
    write_json(evidence / "RESULT.json", result)
    evidence_zip = _package_evidence(evidence)
    result["evidence_zip"] = str(evidence_zip)
    result["evidence_zip_sha256"] = sha256_file(evidence_zip)

    latch_doc["status"] = "TERMINAL_STOP"
    latch_doc["classification"] = "PASS"
    atomic_write_json(latch, latch_doc)
    return result
