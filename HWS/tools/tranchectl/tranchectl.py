from __future__ import annotations

import argparse
import calendar
import datetime as dt
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any

VERSION = "1.0.0"
TRANCHE_SCHEMA = "ELBA-WORLD-HWS-CONTROL-CENTER-TRANCHE-PACKAGE-1"
AUTH_SCHEMA = "ELBA-WORLD-OFFICIAL-HISTORICAL-TRANCHE-AUTHORITY-1"
AUTH_STATUS = "ACTIVE_SINGLE_USE_SCOPED_TRANCHE_AUTHORITY"
MONTH_AUTH_SCHEMA = "ELBA-WORLD-OFFICIAL-MONTH-RUN-AUTHORITY-1"
MONTH_AUTH_STATUS = "ACTIVE_SINGLE_USE_SCOPED_RUN_AUTHORITY"
PROJECT = "ELBA_WORLD_EUROPE_1890"
OUTPUT_FILES = (
    "EUROPE1890_DAY1_POST_BATCH_STATE.json",
    "EUROPE1890_DAY1_POST_BATCH_EVENTS.json",
    "EUROPE1890_DAY1_POST_BATCH_CHECKPOINT.json",
)
AUX_SMALL = (
    "HWSCTL_TRACE_MANIFEST.json",
    "HWSCTL_RUNTIME_BRIDGE_EVIDENCE.json",
)


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")


def _json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def _sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _safe_member(name: str) -> bool:
    p = PurePosixPath(name.replace("\\", "/"))
    return not p.is_absolute() and ".." not in p.parts and not (p.parts and ":" in p.parts[0])


def _safe_id(value: Any, label: str) -> str:
    s = str(value or "")
    if not s or len(s) > 160 or any(c not in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_.-" for c in s):
        raise ValueError(f"invalid {label}: {s!r}")
    return s


def _month(s: str) -> tuple[int, int]:
    try:
        y, m = map(int, s.split("-"))
        if not 1 <= m <= 12:
            raise ValueError
        return y, m
    except Exception as exc:
        raise ValueError(f"invalid month {s!r}") from exc


def _month_add(s: str, n: int) -> str:
    y, m = _month(s)
    z = y * 12 + (m - 1) + n
    return f"{z // 12:04d}-{z % 12 + 1:02d}"


def _months(start: str, end: str) -> list[str]:
    out = []
    cur = start
    for _ in range(1200):
        out.append(cur)
        if cur == end:
            return out
        cur = _month_add(cur, 1)
    raise ValueError("tranche month range is unbounded")


def _boundary_for_month(month: str) -> str:
    y, m = _month(month)
    d = calendar.monthrange(y, m)[1]
    return f"{y:04d}-{m:02d}-{d:02d}T24:00:00"


def _previous_boundary(month: str) -> str:
    prev = _month_add(month, -1)
    return _boundary_for_month(prev)


def _resolve_under(root: Path, rel: str) -> Path:
    p = Path(rel)
    if p.is_absolute():
        raise ValueError("root-relative path required")
    full = (root / p).resolve()
    base = root.resolve()
    try:
        full.relative_to(base)
    except Exception as exc:
        raise ValueError("path escapes root: " + rel) from exc
    return full


def _parse_json_output(text: str) -> dict[str, Any] | None:
    if not text.strip():
        return None
    try:
        return json.loads(text)
    except Exception:
        a, b = text.find("{"), text.rfind("}")
        if a >= 0 and b > a:
            return json.loads(text[a:b+1])
    return None


def _run_hwsctl(hws: Path, args: list[str], timeout: int = 1800) -> tuple[subprocess.CompletedProcess[str], dict[str, Any] | None]:
    py = hws / "envs" / "hwsctl-controller" / "Scripts" / "python.exe"
    if not py.is_file():
        raise RuntimeError("qualified hwsctl controller Python missing: " + str(py))
    p = subprocess.run(
        [str(py), "-m", "hwsctl", "--root", str(hws), "--json", *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=timeout, env={**os.environ, "PYTHONUTF8": "1"},
    )
    return p, _parse_json_output(p.stdout)


def _load_package(path: Path) -> tuple[dict[str, Any], dict[str, Any], str]:
    if not path.is_file():
        raise FileNotFoundError(path)
    with zipfile.ZipFile(path, "r") as z:
        bad = z.testzip()
        if bad:
            raise ValueError("tranche package CRC failure: " + bad)
        unsafe = [x.filename for x in z.infolist() if not _safe_member(x.filename)]
        if unsafe:
            raise ValueError("unsafe tranche members: " + repr(unsafe))
        try:
            manifest = json.loads(z.read("manifest.json"))
        except KeyError as exc:
            raise ValueError("tranche .elba missing manifest.json") from exc
        if manifest.get("schema") != TRANCHE_SCHEMA:
            raise ValueError("not a supported tranche package")
        aref = manifest.get("authority") or {}
        member = aref.get("member")
        expected = str(aref.get("sha256") or "").lower()
        if not member or len(expected) != 64:
            raise ValueError("invalid tranche authority reference")
        auth_bytes = z.read(member)
        if _sha_bytes(auth_bytes) != expected:
            raise ValueError("tranche authority SHA-256 mismatch")
        authority = json.loads(auth_bytes)
    return manifest, authority, _sha(path)


def _validate_package_docs(manifest: dict[str, Any], authority: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if manifest.get("schema") != TRANCHE_SCHEMA:
        errors.append("manifest schema")
    if authority.get("schema") != AUTH_SCHEMA:
        errors.append("authority schema")
    if authority.get("status") != AUTH_STATUS:
        errors.append("authority status")
    for label, doc in (("manifest", manifest), ("authority", authority)):
        if doc.get("project") != PROJECT:
            errors.append(label + " project")
    tranche_id = manifest.get("tranche_id")
    try:
        _safe_id(tranche_id, "tranche_id")
    except Exception as exc:
        errors.append(str(exc))
    if authority.get("tranche_id") != tranche_id:
        errors.append("tranche_id mismatch")
    start, end = manifest.get("period_start"), manifest.get("period_end")
    try:
        months = _months(start, end)
    except Exception as exc:
        errors.append(str(exc)); months = []
    count = manifest.get("month_count")
    if count != len(months) or count != authority.get("months"):
        errors.append("month_count mismatch")
    if not (2 <= len(months) <= 12):
        errors.append("tranche must contain 2..12 months")
    if authority.get("rollout_class") == "FIRST_PRODUCTION_TRANCHE" and len(months) > 6:
        errors.append("first production tranche exceeds six months")
    expected = {
        "issuer": "MAIN_GOVERNANCE",
        "issuer_basis": "PROJECT_AUTHOR_TRANCHE_WORKFLOW_DECISION_AND_STANDING_DELEGATION_ADDENDUM",
        "bounded_sequential_execution": True,
        "simulation_atomic_unit": "MONTH",
        "author_interaction_unit": "OFFICIAL_HISTORICAL_TRANCHE",
        "automatic_retry": False,
        "reroll": False,
        "outcome_selection": False,
        "canon_authority": False,
        "self_granted": False,
        "child_authority_derivation": "DETERMINISTIC_FROM_PARENT_AND_PRIOR_ACTUAL_CHECKPOINT",
        "intermediate_canon_required": False,
        "dependent_tail_policy": "QUARANTINE_FROM_EARLIEST_MATERIAL_ISSUE",
        "unbounded_future_execution": False,
    }
    for k, v in expected.items():
        if authority.get(k) != v:
            errors.append("authority mismatch: " + k)
    if authority.get("period_start") != start or authority.get("period_end") != end:
        errors.append("authority period mismatch")
    if authority.get("start_boundary") != manifest.get("start_boundary"):
        errors.append("start boundary mismatch")
    if authority.get("hard_stop_boundary") != manifest.get("hard_stop_boundary"):
        errors.append("hard-stop boundary mismatch")
    if months:
        if manifest.get("start_boundary") != _previous_boundary(months[0]):
            errors.append("start boundary is not predecessor of period_start")
        if manifest.get("hard_stop_boundary") != _boundary_for_month(months[-1]):
            errors.append("hard-stop boundary does not match period_end")
    for k in ("input_checkpoint_sha256", "input_checkpoint_payload_sha256"):
        v = str(authority.get(k) or "")
        if len(v) != 64 or any(c not in "0123456789abcdefABCDEF" for c in v):
            errors.append(k)
    if authority.get("controller_version") != "1.1.0":
        errors.append("controller_version must remain 1.1.0")
    if manifest.get("control_center_minimum") != "1.2.0":
        errors.append("control_center_minimum")
    if manifest.get("general_history_triggered") is not False:
        errors.append("tranche package may not trigger General History")
    return errors


def validate_package(path: Path) -> dict[str, Any]:
    manifest, authority, package_sha = _load_package(path)
    errors = _validate_package_docs(manifest, authority)
    return {
        "schema": "ELBA-WORLD-TRANCHE-PACKAGE-VALIDATION-1",
        "passed": not errors,
        "tranche_id": manifest.get("tranche_id"),
        "display_name": manifest.get("display_name"),
        "period_start": manifest.get("period_start"),
        "period_end": manifest.get("period_end"),
        "month_count": manifest.get("month_count"),
        "package_sha256": package_sha,
        "errors": errors,
    }


def _load_config(hws: Path) -> dict[str, Any]:
    p = hws / "config" / "hwsctl" / "europe1890.json"
    if not p.is_file():
        raise RuntimeError("hwsctl config missing: " + str(p))
    return _json(p)


def _verify_governance_ref(prod: Path, ref: dict[str, Any], label: str) -> None:
    rel = ref.get("path")
    expected = str(ref.get("sha256") or "").lower()
    if not isinstance(rel, str) or len(expected) != 64:
        raise RuntimeError(label + " reference invalid")
    p = _resolve_under(prod, rel)
    if not p.is_file() or _sha(p) != expected:
        raise RuntimeError(label + " identity mismatch: " + str(p))


def _preflight(prod: Path, hws: Path, manifest: dict[str, Any], auth: dict[str, Any]) -> dict[str, Any]:
    for refname in ("project_author_decision", "standing_delegation_addendum"):
        _verify_governance_ref(prod, auth[refname], refname)

    ehs = _json(prod / "EHS" / "current.json")
    if ehs.get("status") != "ACTIVE_CURRENT_HISTORIOGRAPHICAL_SYSTEM" or ehs.get("release_sha256") != auth.get("required_ehs_release_sha256"):
        raise RuntimeError("active EHS identity mismatch")
    se = _json(prod / "EHS" / "state" / "source_ecology_current.json")
    if se.get("release_sha256") != auth.get("required_source_ecology_release_sha256"):
        raise RuntimeError("active Source Ecology identity mismatch")

    status_p, status = _run_hwsctl(hws, ["status"])
    doctor_p, doctor = _run_hwsctl(hws, ["doctor"])
    replay_p, replay = _run_hwsctl(hws, ["replay", "current"])
    if status_p.returncode != 0 or not isinstance(status, dict):
        raise RuntimeError("hwsctl status failed")
    if doctor_p.returncode != 0 or not isinstance(doctor, dict) or doctor.get("passed") is not True:
        raise RuntimeError("hwsctl doctor failed")
    if replay_p.returncode != 0 or not isinstance(replay, dict) or replay.get("passed") is not True:
        raise RuntimeError("hwsctl replay current failed")
    if status.get("controller_version") != "1.1.0" or status.get("official_mode_qualification_status") != "QUALIFIED" or status.get("official_execution_enabled") is not True:
        raise RuntimeError("qualified hwsctl 1.1 official mode required")
    if status.get("official_boundary") != auth.get("start_boundary"):
        raise RuntimeError("current Canon boundary does not match tranche start boundary")

    cfg = _load_config(hws)
    ck_rel = cfg.get("paths", {}).get("official_checkpoint")
    ck = _resolve_under(hws, ck_rel)
    if _sha(ck) != str(auth.get("input_checkpoint_sha256")).lower():
        raise RuntimeError("current official checkpoint SHA mismatch")
    ckdoc = _json(ck)
    if ckdoc.get("checkpoint_payload_sha256") != auth.get("input_checkpoint_payload_sha256"):
        raise RuntimeError("current official checkpoint payload mismatch")
    rr = replay.get("result", replay)
    if rr.get("event_count") != auth.get("start_event_count") or rr.get("final_state_sha256") != auth.get("start_final_state_sha256") or rr.get("final_event_sha256") != auth.get("start_final_event_sha256"):
        raise RuntimeError("current replay identity does not match tranche authority")
    return {
        "status": status,
        "doctor": doctor,
        "replay": replay,
        "checkpoint_path": str(ck),
        "checkpoint_sha256": _sha(ck),
        "checkpoint_payload_sha256": ckdoc.get("checkpoint_payload_sha256"),
        "config_sha256": _sha(hws / "config" / "hwsctl" / "europe1890.json"),
    }


def _derive_child(prod: Path, hws: Path, manifest: dict[str, Any], auth: dict[str, Any], parent_sha: str, tranche_root: Path, month: str, index: int, input_checkpoint: Path) -> tuple[Path, Path, dict[str, Any]]:
    cfg = _load_config(hws)
    input_sha = _sha(input_checkpoint)
    ck = _json(input_checkpoint)
    payload_sha = ck.get("checkpoint_payload_sha256")
    if not payload_sha:
        raise RuntimeError("input checkpoint payload hash missing")
    tranche_id = manifest["tranche_id"]
    job_id = f"{tranche_id}_{month.replace('-', '_')}_M{index:02d}"
    authority_id = job_id + "_AUTH"
    child_dir = tranche_root / "children" / month.replace("-", "_")
    child_dir.mkdir(parents=True, exist_ok=False)
    auth_path = child_dir / "AUTHORITY.json"
    job_path = child_dir / "JOB.json"
    input_rel = input_checkpoint.resolve().relative_to(hws.resolve()).as_posix()
    base_standing = cfg["hashes"]["standing_delegation"]
    continuation = cfg["hashes"]["continuation_qualification"]
    current_decision = auth["canonical_head_authority"]
    child_auth = {
        "schema": MONTH_AUTH_SCHEMA,
        "status": MONTH_AUTH_STATUS,
        "authority_id": authority_id,
        "project": PROJECT,
        "issuer": "MAIN_GOVERNANCE",
        "issuer_basis": "PROJECT_AUTHOR_STANDING_DELEGATION",
        "standing_delegation_sha256": base_standing,
        "continuation_qualification_sha256": continuation,
        "job_id": job_id,
        "operation": "OFFICIAL_MONTH_RUN",
        "target_month": month,
        "start_boundary": _previous_boundary(month),
        "hard_stop_boundary": _boundary_for_month(month),
        "input_checkpoint_sha256": input_sha,
        "input_checkpoint_payload_sha256": payload_sha,
        "canonical_head_authority": current_decision,
        "months": 1,
        "automatic_retry": False,
        "reroll": False,
        "outcome_selection": False,
        "canon_authority": False,
        "self_granted": False,
        "project_author_direct_signature_required": False,
        "qualified_execution_profile_id": cfg["execution_profile"]["profile_id"],
        "controller_version": "1.1.0",
        "formal_output_status": "VALID_ACTUAL_OUTPUT_PENDING_FREEZE_GATE",
        "issued_at_utc": _now(),
        "tranche_derivation": {
            "parent_tranche_id": tranche_id,
            "parent_authority_sha256": parent_sha,
            "month_index_within_tranche": index,
            "derivation_basis": "PARENT_AUTHORITY_PLUS_PRIOR_ACTUAL_CHECKPOINT",
            "bounded_execution": True,
            "intermediate_canon_required": False,
            "standing_delegation_addendum_sha256": auth["standing_delegation_addendum"]["sha256"],
        },
        "scope_notes": {
            "authorizes_only": month + " as one atomic month inside " + tranche_id,
            "does_not_authorize": ["automatic retry", "reroll", "outcome selection", "Canon self-grant", "execution beyond parent tranche end"],
        },
    }
    _write_json(auth_path, child_auth)
    auth_sha = _sha(auth_path)
    auth_rel = auth_path.resolve().relative_to(hws.resolve()).as_posix()
    job = {
        "schema": "HWSCTL-JOB-1",
        "job_id": job_id,
        "project": PROJECT,
        "operation": "OFFICIAL_MONTH_RUN",
        "months": 1,
        "input": {"checkpoint": input_rel, "checkpoint_sha256": input_sha},
        "authority": {"path": auth_rel, "sha256": auth_sha},
        "policy": {"automatic_retry": False, "reroll": False, "outcome_selection": False, "canon_authority": False},
    }
    _write_json(job_path, job)
    return job_path, auth_path, {"job_id": job_id, "authority_sha256": auth_sha, "input_checkpoint_sha256": input_sha, "input_checkpoint_payload_sha256": payload_sha}


def _validate_month_output(hws: Path, month: str, child: dict[str, Any], result: dict[str, Any]) -> dict[str, Any]:
    if result.get("passed") is not True or result.get("job_id") != child["job_id"] or result.get("execution_kind") != "OFFICIAL_MONTH_RUN" or result.get("invocation_count") != 1 or result.get("automatic_retry") is not False or result.get("canon_granted") is not False:
        raise RuntimeError("invalid child month RESULT identity/policy: " + month)
    if result.get("input_checkpoint_sha256") != child["input_checkpoint_sha256"]:
        raise RuntimeError("child input checkpoint chain mismatch: " + month)
    out = Path(result["output_dir"])
    checkpoint = out / OUTPUT_FILES[2]
    if not checkpoint.is_file():
        raise RuntimeError("child output checkpoint missing: " + month)
    c = _json(checkpoint)
    if c.get("state", {}).get("time") != _boundary_for_month(month):
        raise RuntimeError("child output time boundary mismatch: " + month)
    val = result.get("validation") or {}
    if val.get("passed") is not True or val.get("checkpoint_payload_sha256") != c.get("checkpoint_payload_sha256"):
        raise RuntimeError("child independent validation mismatch: " + month)
    return {
        "target_month": month,
        "job_id": child["job_id"],
        "authority_sha256": child["authority_sha256"],
        "input_checkpoint_sha256": child["input_checkpoint_sha256"],
        "input_checkpoint_payload_sha256": child["input_checkpoint_payload_sha256"],
        "output_checkpoint": str(checkpoint),
        "output_checkpoint_sha256": _sha(checkpoint),
        "output_checkpoint_payload_sha256": c.get("checkpoint_payload_sha256"),
        "event_count": val.get("event_count"),
        "contribution_count": val.get("contribution_count"),
        "final_state_sha256": val.get("final_state_sha256"),
        "final_event_sha256": val.get("final_event_sha256"),
        "output_dir": str(out),
        "formal_output_status": result.get("formal_output_status"),
    }


def _copy_file(src: Path, dst: Path, inventory: list[dict[str, Any]]) -> None:
    if not src.is_file():
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    inventory.append({"path": dst.as_posix(), "sha256": _sha(dst), "bytes": dst.stat().st_size})


def _make_review(prod: Path, hws: Path, tranche_root: Path, package_path: Path, manifest: dict[str, Any], state: dict[str, Any]) -> Path:
    export_root = prod / "Exports" / "AI_Review"
    export_root.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    out_zip = export_root / f"ELBA_WORLD_TRANCHE_{manifest['period_start'].replace('-','_')}_{manifest['period_end'].replace('-','_')}_AI_REVIEW_{stamp}.zip"
    tmp = Path(tempfile.mkdtemp(prefix="ElbaTrancheReview_"))
    inv: list[dict[str, Any]] = []
    try:
        def cp(src: Path, rel: str) -> None:
            dst = tmp / rel
            if src.is_file():
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)
                inv.append({"path": rel.replace("\\", "/"), "sha256": _sha(dst), "bytes": dst.stat().st_size})

        cp(package_path, "tranche/PARENT_PACKAGE.elba")
        cp(tranche_root / "TRANCHE_AUTHORITY.json", "tranche/TRANCHE_AUTHORITY.json")
        cp(tranche_root / "TRANCHE_STATE.json", "tranche/TRANCHE_STATE.json")
        _write_json(tmp / "tranche" / "MONTH_CHAIN_INDEX.json", state["completed_months"])
        inv.append({"path":"tranche/MONTH_CHAIN_INDEX.json","sha256":_sha(tmp/"tranche"/"MONTH_CHAIN_INDEX.json"),"bytes":(tmp/"tranche"/"MONTH_CHAIN_INDEX.json").stat().st_size})

        for m in state["completed_months"]:
            month = m["target_month"]
            child_dir = tranche_root / "children" / month.replace("-", "_")
            run_root = hws / "official_runs" / "hwsctl" / m["job_id"]
            cp(child_dir / "JOB.json", f"months/{month}/JOB.json")
            cp(child_dir / "AUTHORITY.json", f"months/{month}/AUTHORITY.json")
            cp(run_root / "evidence" / "RESULT.json", f"months/{month}/RESULT.json")
            cp(run_root / "evidence" / "INVOCATION.json", f"months/{month}/INVOCATION.json")
            cp(run_root / "evidence" / "AUTHORITY_BINDING.json", f"months/{month}/AUTHORITY_BINDING.json")
            cp(run_root / "evidence" / "HWSCTL_EVIDENCE.zip", f"months/{month}/HWSCTL_EVIDENCE.zip")
            for name in AUX_SMALL:
                cp(run_root / "output" / name, f"months/{month}/{name}")

        final = state["completed_months"][-1]
        final_out = Path(final["output_dir"])
        for name in OUTPUT_FILES + ("HWSCTL_RNG_ACCESS_TRACE.json",) + AUX_SMALL:
            cp(final_out / name, "final_raw_output/" + name)

        events = json.loads((final_out / OUTPUT_FILES[1]).read_text(encoding="utf-8"))
        prev = int(state["start_identity"]["event_count"])
        for m in state["completed_months"]:
            end = int(m["event_count"])
            delta = events[prev:end]
            p = tmp / "month_event_deltas" / (m["target_month"] + ".json")
            _write_json(p, delta)
            rel = "month_event_deltas/" + m["target_month"] + ".json"
            inv.append({"path":rel,"sha256":_sha(p),"bytes":p.stat().st_size})
            prev = end

        review_manifest = {
            "schema": "ELBA-WORLD-TRANCHE-AI-REVIEW-PACKAGE-1",
            "generated_at": _now(),
            "tranche_id": manifest["tranche_id"],
            "period_start": manifest["period_start"],
            "period_end": manifest["period_end"],
            "month_count": manifest["month_count"],
            "start_canonical_boundary": manifest["start_boundary"],
            "final_actual_boundary": _boundary_for_month(manifest["period_end"]),
            "formal_output_status": "IMMUTABLE_OFFICIAL_ACTUAL_OUTPUT_PENDING_TRANCHE_FREEZE_GATE",
            "canon_granted": False,
            "general_history_triggered": False,
            "compact_review_strategy": "FINAL_CUMULATIVE_RAW_OUTPUT_PLUS_MONTHLY_AUTHORITY_RESULT_TRACE_AND_EVENT_DELTAS",
            "files": inv,
        }
        _write_json(tmp / "TRANCHE_AI_REVIEW_MANIFEST.json", review_manifest)
        with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
            for p in sorted((x for x in tmp.rglob("*") if x.is_file()), key=lambda x: x.relative_to(tmp).as_posix()):
                z.write(p, p.relative_to(tmp).as_posix())
        return out_zip
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def run_package(prod: Path, package_path: Path) -> dict[str, Any]:
    prod = prod.resolve(); hws = prod / "HWS"
    manifest, auth, package_sha = _load_package(package_path)
    errors = _validate_package_docs(manifest, auth)
    if errors:
        raise RuntimeError("tranche package validation failed: " + "; ".join(errors))
    parent_auth_sha = manifest["authority"]["sha256"].lower()
    pre = _preflight(prod, hws, manifest, auth)

    tranche_id = _safe_id(manifest["tranche_id"], "tranche_id")
    root = hws / "official_tranches" / "tranchectl" / tranche_id
    if root.exists():
        st = root / "TRANCHE_STATE.json"
        if st.is_file():
            old = _json(st)
            if old.get("status") == "TERMINAL_PASS" and old.get("package_sha256") == package_sha:
                return old.get("terminal_result", old)
        raise RuntimeError("tranche root already exists; no retry/resume is authorized: " + str(root))
    root.mkdir(parents=True, exist_ok=False)
    shutil.copy2(package_path, root / "PARENT_PACKAGE.elba")
    with zipfile.ZipFile(package_path) as z:
        (root / "TRANCHE_AUTHORITY.json").write_bytes(z.read(manifest["authority"]["member"]))

    state = {
        "schema": "ELBA-WORLD-OFFICIAL-TRANCHE-STATE-1",
        "tranche_id": tranche_id,
        "package_sha256": package_sha,
        "parent_authority_sha256": parent_auth_sha,
        "period_start": manifest["period_start"],
        "period_end": manifest["period_end"],
        "month_count": manifest["month_count"],
        "status": "ARMED",
        "armed_at_utc": _now(),
        "automatic_retry": False,
        "reroll": False,
        "outcome_selection": False,
        "canon_granted": False,
        "completed_months": [],
        "start_identity": {
            "canonical_boundary": auth["start_boundary"],
            "checkpoint_sha256": pre["checkpoint_sha256"],
            "checkpoint_payload_sha256": pre["checkpoint_payload_sha256"],
            "event_count": auth["start_event_count"],
            "final_state_sha256": auth["start_final_state_sha256"],
            "final_event_sha256": auth["start_final_event_sha256"],
            "config_sha256": pre["config_sha256"],
        },
    }
    _write_json(root / "TRANCHE_STATE.json", state)

    input_checkpoint = Path(pre["checkpoint_path"])
    try:
        for idx, month in enumerate(_months(manifest["period_start"], manifest["period_end"]), 1):
            state["status"] = "RUNNING"
            state["current_month"] = month
            state["current_index"] = idx
            state["current_stage"] = "DERIVING_SINGLE_USE_CHILD_AUTHORITY"
            _write_json(root / "TRANCHE_STATE.json", state)
            job_path, auth_path, child = _derive_child(prod, hws, manifest, auth, parent_auth_sha, root, month, idx, input_checkpoint)

            state["current_stage"] = "VALIDATING_CHILD_JOB"
            _write_json(root / "TRANCHE_STATE.json", state)
            vp, vd = _run_hwsctl(hws, ["validate-job", str(job_path)])
            if vp.returncode != 0 or not isinstance(vd, dict) or vd.get("passed") is not True:
                raise RuntimeError("child job validation failed for " + month + ": " + (vp.stdout or vp.stderr))

            state["current_stage"] = "INVOKING_SINGLE_MONTH_NO_RETRY"
            state["current_job_id"] = child["job_id"]
            _write_json(root / "TRANCHE_STATE.json", state)
            rp, rd = _run_hwsctl(hws, ["run-job", str(job_path)], timeout=3600)
            if rp.returncode != 0 or not isinstance(rd, dict) or rd.get("passed") is not True:
                raise RuntimeError("official child month failed; no retry permitted: " + month + ": " + (rp.stdout or rp.stderr))
            summary = _validate_month_output(hws, month, child, rd)
            state["completed_months"].append(summary)
            input_checkpoint = Path(summary["output_checkpoint"])
            state["current_stage"] = "MONTH_TERMINAL_PASS"
            _write_json(root / "TRANCHE_STATE.json", state)

        post_status_p, post_status = _run_hwsctl(hws, ["status"])
        post_doctor_p, post_doctor = _run_hwsctl(hws, ["doctor"])
        post_replay_p, post_replay = _run_hwsctl(hws, ["replay", "current"])
        if post_status_p.returncode != 0 or post_status != pre["status"]:
            raise RuntimeError("canonical hwsctl status changed during tranche")
        if post_doctor_p.returncode != 0 or not isinstance(post_doctor, dict) or post_doctor.get("passed") is not True:
            raise RuntimeError("post-tranche doctor failed")
        if post_replay_p.returncode != 0 or post_replay != pre["replay"]:
            raise RuntimeError("canonical replay identity changed during tranche")
        if _sha(hws / "config" / "hwsctl" / "europe1890.json") != pre["config_sha256"]:
            raise RuntimeError("hwsctl config changed during tranche")

        state["status"] = "PACKAGING_SINGLE_AI_REVIEW"
        _write_json(root / "TRANCHE_STATE.json", state)
        review = _make_review(prod, hws, root, package_path, manifest, state)
        terminal = {
            "schema": "ELBA-WORLD-OFFICIAL-TRANCHE-RESULT-1",
            "passed": True,
            "classification": "PASS_BOUNDED_OFFICIAL_HISTORICAL_TRANCHE_EXECUTED_PENDING_CANON_REVIEW",
            "tranche_id": tranche_id,
            "period_start": manifest["period_start"],
            "period_end": manifest["period_end"],
            "month_count": manifest["month_count"],
            "months_completed": len(state["completed_months"]),
            "review_zip": str(review),
            "review_zip_sha256": _sha(review),
            "final_actual_checkpoint": state["completed_months"][-1]["output_checkpoint"],
            "final_actual_checkpoint_sha256": state["completed_months"][-1]["output_checkpoint_sha256"],
            "final_event_count": state["completed_months"][-1]["event_count"],
            "final_state_sha256": state["completed_months"][-1]["final_state_sha256"],
            "final_event_sha256": state["completed_months"][-1]["final_event_sha256"],
            "canonical_boundary_unchanged": auth["start_boundary"],
            "canon_granted": False,
            "general_history_triggered": False,
            "automatic_retry": False,
            "reroll": False,
            "outcome_selection": False,
            "march_or_future_execution_outside_tranche": False,
        }
        state["status"] = "TERMINAL_PASS"
        state["completed_at_utc"] = _now()
        state["current_stage"] = "STOP_FOR_MAIN_GOVERNANCE_TRANCHE_REVIEW"
        state["terminal_result"] = terminal
        _write_json(root / "TRANCHE_STATE.json", state)
        return terminal
    except Exception as exc:
        state["status"] = "STOPPED_NO_RETRY"
        state["stopped_at_utc"] = _now()
        state["error_type"] = type(exc).__name__
        state["error"] = str(exc)
        state["automatic_retry"] = False
        state["resume_authorized"] = False
        state["instruction"] = "Do not rerun this tranche. Provide the state/evidence to Main Governance."
        _write_json(root / "TRANCHE_STATE.json", state)
        stop_zip = root / "TRANCHE_STOP_EVIDENCE.zip"
        with zipfile.ZipFile(stop_zip, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
            for p in sorted((x for x in root.rglob("*") if x.is_file() and x != stop_zip), key=lambda x: x.relative_to(root).as_posix()):
                if p.name == "HWSCTL_RNG_ACCESS_TRACE.json":
                    continue
                z.write(p, p.relative_to(root).as_posix())
        raise


def latest_status(prod: Path) -> dict[str, Any]:
    base = prod / "HWS" / "official_tranches" / "tranchectl"
    if not base.is_dir():
        return {"schema":"ELBA-WORLD-TRANCHE-STATUS-1","passed":True,"exists":False}
    states = [p for p in base.glob("*/TRANCHE_STATE.json") if p.is_file()]
    if not states:
        return {"schema":"ELBA-WORLD-TRANCHE-STATUS-1","passed":True,"exists":False}
    p = max(states, key=lambda x: x.stat().st_mtime)
    s = _json(p)
    return {
        "schema":"ELBA-WORLD-TRANCHE-STATUS-1","passed":True,"exists":True,
        "tranche_id":s.get("tranche_id"),"status":s.get("status"),
        "period_start":s.get("period_start"),"period_end":s.get("period_end"),
        "month_count":s.get("month_count"),"months_completed":len(s.get("completed_months",[])),
        "current_month":s.get("current_month"),"current_stage":s.get("current_stage"),
        "review_zip":(s.get("terminal_result") or {}).get("review_zip"),
        "error":s.get("error"),"state_path":str(p),
    }


def policy_selftest() -> dict[str, Any]:
    base = {
        "schema": TRANCHE_SCHEMA, "project": PROJECT, "tranche_id": "T_TEST", "display_name": "test",
        "period_start":"1891-03","period_end":"1891-08","month_count":6,
        "start_boundary":"1891-02-28T24:00:00","hard_stop_boundary":"1891-08-31T24:00:00",
        "control_center_minimum":"1.2.0","general_history_triggered":False,
    }
    a = {
        "schema":AUTH_SCHEMA,"status":AUTH_STATUS,"project":PROJECT,"tranche_id":"T_TEST",
        "issuer":"MAIN_GOVERNANCE","issuer_basis":"PROJECT_AUTHOR_TRANCHE_WORKFLOW_DECISION_AND_STANDING_DELEGATION_ADDENDUM",
        "period_start":"1891-03","period_end":"1891-08","months":6,"start_boundary":"1891-02-28T24:00:00","hard_stop_boundary":"1891-08-31T24:00:00",
        "input_checkpoint_sha256":"0"*64,"input_checkpoint_payload_sha256":"1"*64,"controller_version":"1.1.0",
        "rollout_class":"FIRST_PRODUCTION_TRANCHE","bounded_sequential_execution":True,"simulation_atomic_unit":"MONTH","author_interaction_unit":"OFFICIAL_HISTORICAL_TRANCHE",
        "automatic_retry":False,"reroll":False,"outcome_selection":False,"canon_authority":False,"self_granted":False,
        "child_authority_derivation":"DETERMINISTIC_FROM_PARENT_AND_PRIOR_ACTUAL_CHECKPOINT","intermediate_canon_required":False,
        "dependent_tail_policy":"QUARANTINE_FROM_EARLIEST_MATERIAL_ISSUE","unbounded_future_execution":False,
    }
    if _validate_package_docs(base, a):
        raise RuntimeError("positive policy fixture failed")
    cases = []
    for name, key, value in [
        ("retry", "automatic_retry", True), ("reroll", "reroll", True), ("outcome", "outcome_selection", True),
        ("canon", "canon_authority", True), ("unbounded", "unbounded_future_execution", True),
        ("intermediate_canon", "intermediate_canon_required", True),
    ]:
        x = dict(a); x[key] = value
        if not _validate_package_docs(base, x):
            raise RuntimeError("negative policy fixture unexpectedly passed: " + name)
        cases.append(name)
    x = dict(a); x["period_end"]="1891-09"; x["months"]=7
    b = dict(base); b["period_end"]="1891-09"; b["month_count"]=7; b["hard_stop_boundary"]="1891-09-30T24:00:00"; x["hard_stop_boundary"]="1891-09-30T24:00:00"
    if not _validate_package_docs(b, x):
        raise RuntimeError("first rollout >6 negative fixture unexpectedly passed")
    cases.append("first_rollout_seven_months")
    return {"schema":"ELBA-WORLD-TRANCHE-POLICY-SELFTEST-1","passed":True,"positive_control":"PASS","negative_controls":cases,"negative_control_count":len(cases)}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="tranchectl")
    ap.add_argument("--production-root", default=r"D:\ELBA_WORLD")
    sub = ap.add_subparsers(dest="command", required=True)
    v = sub.add_parser("validate-package"); v.add_argument("package")
    r = sub.add_parser("run-package"); r.add_argument("package")
    sub.add_parser("status")
    sub.add_parser("policy-selftest")
    args = ap.parse_args(argv)
    try:
        if args.command == "validate-package": out = validate_package(Path(args.package))
        elif args.command == "run-package": out = run_package(Path(args.production_root), Path(args.package))
        elif args.command == "status": out = latest_status(Path(args.production_root))
        elif args.command == "policy-selftest": out = policy_selftest()
        else: raise RuntimeError("unreachable")
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0 if out.get("passed", True) else 1
    except Exception as exc:
        print(json.dumps({"schema":"ELBA-WORLD-TRANCHECTL-ERROR-1","passed":False,"error_type":type(exc).__name__,"message":str(exc)},ensure_ascii=False,indent=2))
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
