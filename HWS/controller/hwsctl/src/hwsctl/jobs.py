from __future__ import annotations

from pathlib import Path
from typing import Any

from .config import ProjectConfig
from .errors import ExecutionLockedError, PolicyError
from .execution import execute_one_month
from .official_policy import validate_official_job
from .util import load_json, resolve_under, safe_id, sha256_file

SUPPORTED_OPERATIONS = {"REPLAY", "VALIDATE", "COMPARE", "NONCANONICAL_RUN", "OFFICIAL_MONTH_RUN"}


def validate_job_document(config: ProjectConfig, document: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    if document.get("schema") != "HWSCTL-JOB-1":
        errors.append("schema must be HWSCTL-JOB-1")
    if document.get("project") != config.project:
        errors.append(f"project must be {config.project}")
    try:
        safe_id(document.get("job_id"), "job_id")
    except Exception as exc:
        errors.append(str(exc))

    operation = document.get("operation")
    if operation not in SUPPORTED_OPERATIONS:
        errors.append(f"unsupported operation: {operation!r}")

    policy = document.get("policy")
    if not isinstance(policy, dict):
        errors.append("policy must be an object")
        policy = {}
    if policy.get("automatic_retry") is not False:
        errors.append("policy.automatic_retry must be false")
    if policy.get("reroll") is not False:
        errors.append("policy.reroll must be false")

    if operation in {"NONCANONICAL_RUN", "OFFICIAL_MONTH_RUN"}:
        if document.get("months") != 1:
            errors.append("execution jobs require months=1")
        inp = document.get("input")
        if not isinstance(inp, dict):
            errors.append("execution job input must be an object")
        else:
            if not isinstance(inp.get("checkpoint"), str):
                errors.append("input.checkpoint must be a root-relative path")
            sha = inp.get("checkpoint_sha256")
            if not isinstance(sha, str) or len(sha) != 64:
                errors.append("input.checkpoint_sha256 must be a 64-hex string")

    if operation == "NONCANONICAL_RUN":
        if policy.get("canon_authority") is not False:
            errors.append("noncanonical run must set policy.canon_authority=false")
        if not isinstance(document.get("authority"), dict):
            errors.append("noncanonical run requires embedded authority")

    if operation == "OFFICIAL_MONTH_RUN":
        if policy.get("canon_authority") is not False:
            errors.append("official run must set policy.canon_authority=false")
        if policy.get("outcome_selection") is not False:
            errors.append("official run must set policy.outcome_selection=false")
        official_errors, _, _ = validate_official_job(config, document, require_enabled=True)
        errors.extend(official_errors)

    return {
        "schema": "HWSCTL-JOB-VALIDATION-1",
        "passed": not errors,
        "operation": operation,
        "errors": errors,
    }


def validate_job_file(config: ProjectConfig, path: Path) -> dict[str, Any]:
    return validate_job_document(config, load_json(path))


def run_job(config: ProjectConfig, path: Path) -> dict[str, Any]:
    document = load_json(path)
    validation = validate_job_document(config, document)
    if not validation["passed"]:
        raise PolicyError("job validation failed: " + "; ".join(validation["errors"]))

    operation = document["operation"]
    if operation not in {"NONCANONICAL_RUN", "OFFICIAL_MONTH_RUN"}:
        raise ExecutionLockedError("run-job only executes NONCANONICAL_RUN or OFFICIAL_MONTH_RUN")

    controller = config.document["controller"]
    inp = document["input"]
    checkpoint = resolve_under(config.root, inp["checkpoint"])
    actual = sha256_file(checkpoint) if checkpoint.is_file() else None
    if actual != inp["checkpoint_sha256"].lower():
        raise PolicyError(
            f"input checkpoint hash mismatch: expected={inp['checkpoint_sha256']} actual={actual}"
        )

    if operation == "NONCANONICAL_RUN":
        if (
            controller.get("qualification_status") != "QUALIFIED"
            or controller.get("noncanonical_execution_enabled") is not True
        ):
            raise ExecutionLockedError("CONTROLLER_NONCANONICAL_EXECUTION_NOT_QUALIFIED")
        return execute_one_month(
            config,
            job_id=document["job_id"],
            checkpoint=checkpoint,
            authority=document["authority"],
            execution_kind="NONCANONICAL_RUN",
        )

    if (
        controller.get("qualification_status") != "QUALIFIED"
        or controller.get("official_mode_qualification_status") != "QUALIFIED"
        or controller.get("official_execution_enabled") is not True
    ):
        raise ExecutionLockedError("CONTROLLER_OFFICIAL_EXECUTION_NOT_QUALIFIED")

    official_errors, authority, authority_sha = validate_official_job(
        config, document, require_enabled=True
    )
    if official_errors or authority is None or authority_sha is None:
        raise PolicyError("official authority validation failed: " + "; ".join(official_errors))

    return execute_one_month(
        config,
        job_id=document["job_id"],
        checkpoint=checkpoint,
        authority=authority,
        authority_sha256=authority_sha,
        execution_kind="OFFICIAL_MONTH_RUN",
    )
