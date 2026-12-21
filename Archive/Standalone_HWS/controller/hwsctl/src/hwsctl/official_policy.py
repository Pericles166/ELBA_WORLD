from __future__ import annotations

import copy
import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any

from .config import ProjectConfig
from .errors import AuthorityError, IntegrityError, OneShotLatchError, QualificationError
from .util import atomic_write_json, load_json, resolve_under, safe_id, sha256_file, write_json

AUTHORITY_SCHEMA = "ELBA-WORLD-OFFICIAL-MONTH-RUN-AUTHORITY-1"
AUTHORITY_STATUS = "ACTIVE_SINGLE_USE_SCOPED_RUN_AUTHORITY"
QUALIFICATION_SCHEMA = "EUROPE1890-HWSCTL-OFFICIAL-MODE-POLICY-QUALIFICATION-1"
TARGET_MONTH_RE = re.compile(r"^\d{4}-\d{2}$")


def _exact_governance_file(config: ProjectConfig, path_key: str, hash_key: str) -> tuple[Path, dict[str, Any]]:
    path = config.path(path_key)
    if not path.is_file():
        raise IntegrityError(f"required governance artifact missing: {path}")
    actual = sha256_file(path)
    expected = config.expected_hash(hash_key)
    if actual != expected:
        raise IntegrityError(
            f"governance artifact hash mismatch for {path_key}: expected={expected} actual={actual}"
        )
    return path, load_json(path)


def verify_governance_prerequisites(config: ProjectConfig) -> dict[str, Any]:
    standing_path, standing = _exact_governance_file(
        config, "standing_delegation", "standing_delegation"
    )
    continuation_path, continuation = _exact_governance_file(
        config, "continuation_qualification", "continuation_qualification"
    )
    january_path, january = _exact_governance_file(
        config, "january_canon_decision", "january_canon_decision"
    )
    base_qual_path, base_qual = _exact_governance_file(
        config, "controller_qualification", "controller_qualification"
    )
    activation_path, activation = _exact_governance_file(
        config, "official_mode_activation_authority", "official_mode_activation_authority"
    )

    if standing.get("status") != "ACTIVE_CURRENT_AUTHORITY":
        raise IntegrityError("standing delegation is not ACTIVE_CURRENT_AUTHORITY")
    if standing.get("delegate") != "MAIN_GOVERNANCE":
        raise IntegrityError("standing delegation does not delegate to MAIN_GOVERNANCE")
    if continuation.get("status") != "CURRENT_AUTHORITY":
        raise IntegrityError("continuation qualification is not CURRENT_AUTHORITY")
    if not str(continuation.get("classification", "")).startswith(
        "GOVERNANCE_CONTINUATION_QUALIFIED"
    ):
        raise IntegrityError("continuation qualification classification is not qualified")
    if january.get("decision") != "ACCEPT_WITH_SCOPED_CANON_FREEZE":
        raise IntegrityError("January Canon decision is not ACCEPT_WITH_SCOPED_CANON_FREEZE")
    if base_qual.get("classification") != "QUALIFIED":
        raise IntegrityError("base hwsctl controller qualification is not QUALIFIED")
    if base_qual.get("controller_version") != "1.0.0":
        raise IntegrityError("base hwsctl qualification is not the frozen v1.0.0 qualification")
    if activation.get("status") != "CURRENT_SCOPED_CONTROLLER_CHANGE_AUTHORITY":
        raise IntegrityError("official-mode activation authority is not current")
    if activation.get("issuer") != "MAIN_GOVERNANCE":
        raise IntegrityError("official-mode activation authority issuer is not MAIN_GOVERNANCE")

    return {
        "standing_delegation": {
            "path": str(standing_path),
            "sha256": sha256_file(standing_path),
            "status": standing.get("status"),
        },
        "continuation_qualification": {
            "path": str(continuation_path),
            "sha256": sha256_file(continuation_path),
            "classification": continuation.get("classification"),
        },
        "january_canon_decision": {
            "path": str(january_path),
            "sha256": sha256_file(january_path),
            "decision": january.get("decision"),
        },
        "base_controller_qualification": {
            "path": str(base_qual_path),
            "sha256": sha256_file(base_qual_path),
            "classification": base_qual.get("classification"),
        },
        "official_mode_activation_authority": {
            "path": str(activation_path),
            "sha256": sha256_file(activation_path),
            "status": activation.get("status"),
        },
    }


def _authority_ref(config: ProjectConfig, ref: Any) -> tuple[Path | None, str | None, list[str]]:
    errors: list[str] = []
    if not isinstance(ref, dict):
        return None, None, ["official run requires authority reference object"]
    relative = ref.get("path")
    expected = ref.get("sha256")
    if not isinstance(relative, str) or not relative:
        errors.append("authority.path must be a root-relative path")
    if not isinstance(expected, str) or len(expected) != 64:
        errors.append("authority.sha256 must be a 64-hex string")
    if errors:
        return None, None, errors
    try:
        path = resolve_under(config.root, relative)
    except Exception as exc:
        return None, None, [f"authority path invalid: {exc}"]
    if not path.is_file():
        return path, expected.lower(), [f"authority artifact missing: {path}"]
    actual = sha256_file(path)
    if actual != expected.lower():
        return path, expected.lower(), [
            f"authority artifact hash mismatch: expected={expected.lower()} actual={actual}"
        ]
    return path, actual, []


def load_official_authority(config: ProjectConfig, ref: Any) -> tuple[dict[str, Any] | None, str | None, list[str]]:
    path, actual, errors = _authority_ref(config, ref)
    if errors or path is None or actual is None:
        return None, actual, errors
    try:
        return load_json(path), actual, []
    except Exception as exc:
        return None, actual, [f"authority JSON invalid: {exc}"]


def _canonical_head_check(config: ProjectConfig, value: Any) -> list[str]:
    if not isinstance(value, dict):
        return ["canonical_head_authority must be an object"]
    relative = value.get("path")
    expected = value.get("sha256")
    if not isinstance(relative, str) or not relative:
        return ["canonical_head_authority.path must be root-relative"]
    if not isinstance(expected, str) or len(expected) != 64:
        return ["canonical_head_authority.sha256 must be a 64-hex string"]
    try:
        path = resolve_under(config.root, relative)
    except Exception as exc:
        return [f"canonical head authority path invalid: {exc}"]
    if not path.is_file():
        return [f"canonical head authority missing: {path}"]
    actual = sha256_file(path)
    if actual != expected.lower():
        return [
            f"canonical head authority hash mismatch: expected={expected.lower()} actual={actual}"
        ]
    return []


def validate_official_authority_document(
    config: ProjectConfig,
    job: dict[str, Any],
    authority: dict[str, Any],
    authority_sha256: str,
    *,
    require_enabled: bool = True,
) -> list[str]:
    errors: list[str] = []
    controller = config.document.get("controller", {})
    if require_enabled:
        if controller.get("qualification_status") != "QUALIFIED":
            errors.append("base controller qualification is not QUALIFIED")
        if controller.get("official_mode_qualification_status") != "QUALIFIED":
            errors.append("official-mode policy qualification is not QUALIFIED")
        if controller.get("official_execution_enabled") is not True:
            errors.append("official execution capability is not enabled")

    try:
        verify_governance_prerequisites(config)
    except Exception as exc:
        errors.append(f"governance prerequisite failure: {exc}")
        return errors

    try:
        safe_id(authority.get("authority_id"), "authority_id")
    except Exception as exc:
        errors.append(str(exc))

    input_doc = job.get("input") if isinstance(job.get("input"), dict) else {}
    policy = job.get("policy") if isinstance(job.get("policy"), dict) else {}

    required = {
        "schema": AUTHORITY_SCHEMA,
        "status": AUTHORITY_STATUS,
        "project": config.project,
        "issuer": "MAIN_GOVERNANCE",
        "issuer_basis": "PROJECT_AUTHOR_STANDING_DELEGATION",
        "standing_delegation_sha256": config.expected_hash("standing_delegation"),
        "continuation_qualification_sha256": config.expected_hash("continuation_qualification"),
        "job_id": job.get("job_id"),
        "operation": "OFFICIAL_MONTH_RUN",
        "input_checkpoint_sha256": input_doc.get("checkpoint_sha256"),
        "months": 1,
        "automatic_retry": False,
        "reroll": False,
        "outcome_selection": False,
        "canon_authority": False,
        "self_granted": False,
        "project_author_direct_signature_required": False,
        "qualified_execution_profile_id": config.execution_profile.get("profile_id"),
        "controller_version": "1.1.0",
        "formal_output_status": "VALID_ACTUAL_OUTPUT_PENDING_FREEZE_GATE",
    }
    mismatches = [k for k, expected in required.items() if authority.get(k) != expected]
    if mismatches:
        errors.append("official authority mismatch: " + ", ".join(sorted(mismatches)))

    if job.get("operation") != "OFFICIAL_MONTH_RUN":
        errors.append("job operation is not OFFICIAL_MONTH_RUN")
    if job.get("months") != 1:
        errors.append("official job requires months=1")
    if policy.get("automatic_retry") is not False:
        errors.append("policy.automatic_retry must be false")
    if policy.get("reroll") is not False:
        errors.append("policy.reroll must be false")
    if policy.get("outcome_selection") is not False:
        errors.append("policy.outcome_selection must be false")
    if policy.get("canon_authority") is not False:
        errors.append("policy.canon_authority must be false")

    if not isinstance(authority.get("start_boundary"), str) or not authority.get("start_boundary"):
        errors.append("authority.start_boundary must be explicit")
    target_month = authority.get("target_month")
    if not isinstance(target_month, str) or not TARGET_MONTH_RE.fullmatch(target_month):
        errors.append("authority.target_month must be YYYY-MM")
    if not isinstance(authority.get("hard_stop_boundary"), str) or not authority.get("hard_stop_boundary"):
        errors.append("authority.hard_stop_boundary must be explicit")

    checkpoint_rel = input_doc.get("checkpoint")
    if isinstance(checkpoint_rel, str):
        try:
            checkpoint = resolve_under(config.root, checkpoint_rel)
            if checkpoint.is_file():
                raw = load_json(checkpoint)
                actual_payload = raw.get("checkpoint_payload_sha256")
                if authority.get("input_checkpoint_payload_sha256") != actual_payload:
                    errors.append("authority input checkpoint payload hash does not match checkpoint")
            else:
                errors.append(f"input checkpoint missing: {checkpoint}")
        except Exception as exc:
            errors.append(f"checkpoint payload validation failed: {exc}")

    errors.extend(_canonical_head_check(config, authority.get("canonical_head_authority")))

    if authority.get("authority_sha256") not in (None, authority_sha256):
        errors.append("embedded authority_sha256 does not match authority artifact bytes")

    return errors


def validate_official_job(
    config: ProjectConfig,
    job: dict[str, Any],
    *,
    require_enabled: bool = True,
) -> tuple[list[str], dict[str, Any] | None, str | None]:
    authority, authority_sha, errors = load_official_authority(config, job.get("authority"))
    if errors or authority is None or authority_sha is None:
        return errors, authority, authority_sha
    errors.extend(
        validate_official_authority_document(
            config, job, authority, authority_sha, require_enabled=require_enabled
        )
    )
    return errors, authority, authority_sha


def reserve_official_authority(
    config: ProjectConfig,
    authority: dict[str, Any],
    authority_sha256: str,
    *,
    job_id: str,
) -> Path:
    authority_id = safe_id(authority.get("authority_id"), "authority_id")
    latch_dir = config.path("official_authority_latch_dir")
    latch_dir.mkdir(parents=True, exist_ok=True)
    latch = latch_dir / f"{authority_id}.json"
    payload = {
        "schema": "HWSCTL-OFFICIAL-AUTHORITY-CONSUMPTION-LATCH-1",
        "authority_id": authority_id,
        "authority_sha256": authority_sha256,
        "job_id": job_id,
        "status": "CONSUMED_FOR_SINGLE_INVOCATION",
        "automatic_retry": False,
        "reroll": False,
        "reusable": False,
    }
    data = (json.dumps(payload, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    try:
        fd = os.open(latch, flags, 0o600)
    except FileExistsError as exc:
        raise OneShotLatchError(f"official authority already consumed: {latch}") from exc
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
    except Exception:
        latch.unlink(missing_ok=True)
        raise
    return latch


def _qualification_fixture(config: ProjectConfig) -> tuple[dict[str, Any], dict[str, Any]]:
    checkpoint = config.path("official_checkpoint")
    checkpoint_sha = sha256_file(checkpoint)
    raw = load_json(checkpoint)
    job_id = "hwsctl_v1_1_official_policy_fixture"
    authority_id = "hwsctl_v1_1_official_policy_fixture_authority"
    authority = {
        "schema": AUTHORITY_SCHEMA,
        "status": AUTHORITY_STATUS,
        "authority_id": authority_id,
        "project": config.project,
        "issuer": "MAIN_GOVERNANCE",
        "issuer_basis": "PROJECT_AUTHOR_STANDING_DELEGATION",
        "standing_delegation_sha256": config.expected_hash("standing_delegation"),
        "continuation_qualification_sha256": config.expected_hash("continuation_qualification"),
        "job_id": job_id,
        "operation": "OFFICIAL_MONTH_RUN",
        "target_month": "1891-02",
        "start_boundary": "1891-01-31T24:00:00",
        "hard_stop_boundary": "1891-02-28T24:00:00",
        "input_checkpoint_sha256": checkpoint_sha,
        "input_checkpoint_payload_sha256": raw.get("checkpoint_payload_sha256"),
        "canonical_head_authority": {
            "path": config.document["paths"]["january_canon_decision"],
            "sha256": config.expected_hash("january_canon_decision"),
        },
        "months": 1,
        "automatic_retry": False,
        "reroll": False,
        "outcome_selection": False,
        "canon_authority": False,
        "self_granted": False,
        "project_author_direct_signature_required": False,
        "qualified_execution_profile_id": config.execution_profile.get("profile_id"),
        "controller_version": "1.1.0",
        "formal_output_status": "VALID_ACTUAL_OUTPUT_PENDING_FREEZE_GATE",
    }
    job = {
        "schema": "HWSCTL-JOB-1",
        "job_id": job_id,
        "project": config.project,
        "operation": "OFFICIAL_MONTH_RUN",
        "months": 1,
        "input": {
            "checkpoint": config.document["paths"]["official_checkpoint"],
            "checkpoint_sha256": checkpoint_sha,
        },
        "authority": {"path": "qualification-fixture-not-used.json", "sha256": "0" * 64},
        "policy": {
            "automatic_retry": False,
            "reroll": False,
            "outcome_selection": False,
            "canon_authority": False,
        },
    }
    return job, authority


def run_policy_selftest(config: ProjectConfig) -> dict[str, Any]:
    verify_governance_prerequisites(config)
    job, authority = _qualification_fixture(config)
    authority_sha = hashlib.sha256(
        (json.dumps(authority, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
    ).hexdigest()
    positive_errors = validate_official_authority_document(
        config, job, authority, authority_sha, require_enabled=False
    )
    if positive_errors:
        raise QualificationError("positive official-policy fixture failed: " + "; ".join(positive_errors))

    cases: list[tuple[str, dict[str, Any], dict[str, Any]]] = []

    def mutated(label: str, *, auth_key: str | None = None, auth_value: Any = None,
                policy_key: str | None = None, policy_value: Any = None,
                job_key: str | None = None, job_value: Any = None) -> None:
        j = copy.deepcopy(job)
        a = copy.deepcopy(authority)
        if auth_key is not None:
            a[auth_key] = auth_value
        if policy_key is not None:
            j["policy"][policy_key] = policy_value
        if job_key is not None:
            j[job_key] = job_value
        cases.append((label, j, a))

    mutated("wrong_standing_delegation", auth_key="standing_delegation_sha256", auth_value="0" * 64)
    mutated("wrong_continuation_qualification", auth_key="continuation_qualification_sha256", auth_value="0" * 64)
    mutated("wrong_checkpoint_sha", auth_key="input_checkpoint_sha256", auth_value="0" * 64)
    mutated("wrong_checkpoint_payload", auth_key="input_checkpoint_payload_sha256", auth_value="0" * 64)
    mutated("automatic_retry_true", policy_key="automatic_retry", policy_value=True)
    mutated("reroll_true", policy_key="reroll", policy_value=True)
    mutated("outcome_selection_true", policy_key="outcome_selection", policy_value=True)
    mutated("canon_authority_true", policy_key="canon_authority", policy_value=True)
    mutated("job_id_mismatch", auth_key="job_id", auth_value="different_job")
    mutated("months_two", job_key="months", job_value=2)
    j = copy.deepcopy(job); a = copy.deepcopy(authority); a["canonical_head_authority"]["sha256"] = "0" * 64
    cases.append(("wrong_canonical_head", j, a))
    mutated("direct_author_signature_required", auth_key="project_author_direct_signature_required", auth_value=True)

    results = []
    for label, j, a in cases:
        asha = hashlib.sha256(
            (json.dumps(a, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
        ).hexdigest()
        errs = validate_official_authority_document(
            config, j, a, asha, require_enabled=False
        )
        if not errs:
            raise QualificationError(f"negative official-policy control unexpectedly passed: {label}")
        results.append({"case": label, "rejected": True, "error_count": len(errs)})

    return {
        "schema": "HWSCTL-OFFICIAL-POLICY-SELFTEST-1",
        "passed": True,
        "positive_control": "PASS",
        "negative_controls": results,
        "negative_control_count": len(results),
        "post_january_ticks_executed": 0,
        "future_outcomes_inspected": False,
    }


def qualify_official_mode(config: ProjectConfig) -> dict[str, Any]:
    target = config.path("official_mode_qualification")
    if target.exists():
        doc = load_json(target)
        if doc.get("classification") == "QUALIFIED_POLICY_ONLY_ZERO_TICK" and doc.get(
            "controller_version"
        ) == "1.1.0":
            return {
                "schema": "HWSCTL-OFFICIAL-MODE-QUALIFICATION-RESULT-1",
                "passed": True,
                "status": "ALREADY_QUALIFIED",
                "artifact": str(target),
                "sha256": sha256_file(target),
            }
        raise QualificationError(f"official-mode qualification target already exists: {target}")

    latch = config.path("official_mode_qualification_latch")
    if latch.exists():
        raise QualificationError(
            f"official-mode policy qualification latch already exists; no automatic retry: {latch}"
        )

    prereq = verify_governance_prerequisites(config)
    atomic_write_json(
        latch,
        {
            "schema": "HWSCTL-OFFICIAL-MODE-POLICY-QUALIFICATION-LATCH-1",
            "status": "ARMED",
            "controller_version": "1.1.0",
            "execution_invocations": 0,
            "post_january_ticks_executed": 0,
            "future_outcomes_inspected": False,
            "automatic_retry": False,
        },
    )

    selftest = run_policy_selftest(config)
    policy_sha = sha256_file(Path(__file__).resolve())
    artifact = {
        "schema": QUALIFICATION_SCHEMA,
        "artifact_version": "1.0.0",
        "project": config.project,
        "controller_version": "1.1.0",
        "classification": "QUALIFIED_POLICY_ONLY_ZERO_TICK",
        "method": "CONTROLLER_POLICY_ONLY_ZERO_FUTURE_PEEK_QUALIFICATION",
        "prerequisites": prereq,
        "policy_module_sha256": policy_sha,
        "selftest": selftest,
        "execution_invocations": 0,
        "post_january_ticks_executed": 0,
        "february_executed": False,
        "future_outcomes_inspected": False,
        "reuses_frozen_execution_semantics_from_base_controller_qualification": True,
        "base_controller_qualification_sha256": config.expected_hash("controller_qualification"),
        "activation_authority_sha256": config.expected_hash("official_mode_activation_authority"),
        "capabilities_granted": {
            "official_month_run_under_exact_single_use_scoped_authority": True,
            "automatic_future_run": False,
            "automatic_retry": False,
            "reroll": False,
            "outcome_selection": False,
            "self_grant_canon": False,
        },
    }
    write_json(target, artifact)

    config_path = config.root / "config" / "hwsctl" / "europe1890.json"
    config_doc = load_json(config_path)
    controller = config_doc.setdefault("controller", {})
    controller["version"] = "1.1.0"
    controller["qualification_status"] = "QUALIFIED"
    controller["official_mode_qualification_status"] = "QUALIFIED"
    controller["official_mode_qualification_artifact"] = config.document["paths"][
        "official_mode_qualification"
    ]
    controller["official_execution_enabled"] = True
    controller["official_execution_requires_scoped_authority"] = True
    controller["official_execution_lock_reason"] = None
    atomic_write_json(config_path, config_doc)

    atomic_write_json(
        latch,
        {
            "schema": "HWSCTL-OFFICIAL-MODE-POLICY-QUALIFICATION-LATCH-1",
            "status": "TERMINAL_PASS",
            "classification": "PASS_HWSCTL_V1_1_OFFICIAL_MODE_POLICY_QUALIFICATION",
            "controller_version": "1.1.0",
            "execution_invocations": 0,
            "post_january_ticks_executed": 0,
            "future_outcomes_inspected": False,
            "automatic_retry": False,
            "qualification_artifact_sha256": sha256_file(target),
        },
    )

    return {
        "schema": "HWSCTL-OFFICIAL-MODE-QUALIFICATION-RESULT-1",
        "passed": True,
        "status": "QUALIFIED",
        "artifact": str(target),
        "sha256": sha256_file(target),
        "post_january_ticks_executed": 0,
        "future_outcomes_inspected": False,
        "negative_controls": selftest["negative_control_count"],
    }
