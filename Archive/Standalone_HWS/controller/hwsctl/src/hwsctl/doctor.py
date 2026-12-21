from __future__ import annotations

from typing import Any

from .config import ProjectConfig
from .runtime import probe_runtime, run_qualified
from .util import load_json, sha256_file


def doctor(config: ProjectConfig) -> dict[str, Any]:
    checks: dict[str, bool] = {}
    details: dict[str, Any] = {}

    for key in (
        "sealed_hws", "sealed_day1", "sealed_run001", "hws_wheel",
        "official_state", "official_events", "official_checkpoint", "official_contributions",
    ):
        path = config.path(key)
        present = path.is_file()
        checks[f"{key}_present"] = present
        if present:
            actual = sha256_file(path)
            expected = config.expected_hash(key)
            checks[f"{key}_sha256"] = actual == expected
            details[key] = {"path": str(path), "sha256": actual, "expected": expected}

    for key, expected_status_field, expected_value in (
        ("windows_platform_qualification", "classification", "QUALIFIED"),
        ("standing_delegation", "status", "ACTIVE_CURRENT_AUTHORITY"),
        ("continuation_qualification", "status", "CURRENT_AUTHORITY"),
        ("january_canon_decision", "decision", "ACCEPT_WITH_SCOPED_CANON_FREEZE"),
        ("controller_qualification", "classification", "QUALIFIED"),
        ("official_mode_activation_authority", "status", "CURRENT_SCOPED_CONTROLLER_CHANGE_AUTHORITY"),
    ):
        path = config.path(key)
        present = path.is_file()
        checks[f"{key}_present"] = present
        if present:
            actual = sha256_file(path)
            expected = config.expected_hash(key)
            checks[f"{key}_sha256"] = actual == expected
            doc = load_json(path)
            checks[f"{key}_{expected_status_field}"] = doc.get(expected_status_field) == expected_value
            details[key] = {
                "path": str(path),
                "sha256": actual,
                expected_status_field: doc.get(expected_status_field),
            }

    try:
        runtime = probe_runtime(config)
        details["runtime"] = runtime
        checks["python_version"] = runtime.get("python") == config.execution_profile["python_version"]
        for name, expected in config.execution_profile["packages"].items():
            checks[f"package_{name}"] = runtime["packages"].get(name) == expected
        checks["hash_randomization_disabled"] = runtime.get("hash_randomization") == 0
        checks["threadpools_single_thread"] = all(
            pool.get("num_threads") in (None, 1)
            for pool in runtime.get("threadpools", [])
        )
    except Exception as exc:
        checks["runtime_probe"] = False
        details["runtime_error"] = f"{type(exc).__name__}: {exc}"

    pip_check = run_qualified(config, ["-m", "pip", "check"])
    checks["pip_check"] = pip_check.returncode == 0
    details["pip_check"] = {
        "exit_code": pip_check.returncode,
        "stdout": pip_check.stdout.strip(),
        "stderr": pip_check.stderr.strip(),
    }

    controller = config.document.get("controller", {})
    if controller.get("official_mode_qualification_status") == "QUALIFIED":
        oq = config.path("official_mode_qualification")
        checks["official_mode_qualification_present"] = oq.is_file()
        if oq.is_file():
            odoc = load_json(oq)
            checks["official_mode_qualification_class"] = (
                odoc.get("classification") == "QUALIFIED_POLICY_ONLY_ZERO_TICK"
                and odoc.get("controller_version") == "1.1.0"
            )
            checks["official_execution_enabled"] = controller.get("official_execution_enabled") is True
            details["official_mode_qualification"] = {
                "path": str(oq),
                "sha256": sha256_file(oq),
                "classification": odoc.get("classification"),
            }

    failed = sorted(key for key, value in checks.items() if not value)
    return {
        "schema": "HWSCTL-DOCTOR-1",
        "passed": not failed,
        "checks": checks,
        "failed_checks": failed,
        "details": details,
    }
