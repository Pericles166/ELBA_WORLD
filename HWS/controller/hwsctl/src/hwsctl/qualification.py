from __future__ import annotations

import importlib.resources
import json
from pathlib import Path
from typing import Any

from .config import ProjectConfig
from .doctor import doctor
from .errors import QualificationError
from .execution import OUTPUT_NAMES, execute_one_month
from .replay import replay_current
from .util import atomic_write_json, load_json, sha256_file, write_json

EXPECTED_L2C = {
    "state": "5c165c9044ce6ce07526ac17222b5db9d27626055109d9a5f5ef186661753917",
    "events": "916d70be6a6eddec89b717dd4f9ee7992c7df1c3b9f3f85394c5059b79ad5f21",
    "checkpoint": "4930ec8f9e75b3ffd7cfeca5ca1fa3747e5c0ec633da673e990438ccaadf73fe",
    "final_state": "a9c773251e756af8568e4e93a8813c930e3721f78ab105002fe533e2b03308f3",
    "final_event": "e8a590663393c0ba6869a6c7940165e202c90750af359106680798f378af3f64",
    "checkpoint_payload": "948683d1a5bbf56eae493b7c817fa7d555abd7c7a68b38789c82131bcd14b8ff",
}

def _bundled_authority() -> dict[str, Any]:
    resource = importlib.resources.files("hwsctl.defaults").joinpath(
        "controller_qualification_authority_v1.0.0.json"
    )
    return json.loads(resource.read_text(encoding="utf-8"))

def _validate_authority(auth: dict[str, Any]) -> None:
    if auth.get("schema") != "HWSCTL-CONTROLLER-QUALIFICATION-AUTHORITY-1":
        raise QualificationError("qualification authority schema mismatch")
    if auth.get("project") != "ELBA_WORLD_EUROPE_1890":
        raise QualificationError("qualification authority project mismatch")
    if auth.get("grantor") != "PROJECT_AUTHOR" or auth.get("self_granted") is not False:
        raise QualificationError("qualification authority grantor invalid")

    scope = auth.get("scope", {})
    required = {
        "purpose": "HWSCTL_V1_CONTROLLER_QUALIFICATION",
        "precommitted_run_labels": ["A", "B", "C"],
        "precommitted_run_count": 3,
        "months_per_run": 1,
        "automatic_retry": False,
        "outcome_selection": False,
        "reroll": False,
        "official_project_tick_authorized": False,
        "official_second_tick": False,
        "replaces_run001": False,
        "canon_authority": False,
        "canonical_freeze_change": False,
        "february_1891_authorized": False,
    }
    mismatches = [k for k, expected in required.items() if scope.get(k) != expected]
    if mismatches:
        raise QualificationError(
            "qualification authority scope mismatch: " + ", ".join(sorted(mismatches))
        )
    if auth.get("status") != "FORMAL_PROJECT_AUTHOR_TECHNICAL_QUALIFICATION_GRANT":
        raise QualificationError("qualification authority status invalid")

def qualify_controller(config: ProjectConfig) -> dict[str, Any]:
    target = config.path("controller_qualification")
    if target.exists():
        doc = load_json(target)
        if doc.get("classification") == "QUALIFIED":
            return {
                "schema": "HWSCTL-CONTROLLER-QUALIFICATION-RESULT-1",
                "passed": True,
                "status": "ALREADY_QUALIFIED",
                "artifact": str(target),
                "sha256": sha256_file(target),
            }
        raise QualificationError(
            f"controller qualification artifact already exists but is not QUALIFIED: {target}"
        )

    qualification_latch = config.root / "governance" / "HWSCTL_CONTROLLER_QUALIFICATION_LATCH_v1.0.0.json"
    if qualification_latch.exists():
        raise QualificationError(
            f"controller qualification latch already exists; no automatic retry: {qualification_latch}"
        )

    auth = _bundled_authority()
    _validate_authority(auth)

    pre_doctor = doctor(config)
    if not pre_doctor.get("passed"):
        raise QualificationError("doctor must pass before controller qualification")
    pre_replay = replay_current(config)
    if not pre_replay.get("passed"):
        raise QualificationError("official current replay must pass before controller qualification")

    checkpoint = (
        config.root
        / "sources/day1_launch_v1.0.2/checkpoint/EUROPE1890_PRELAUNCH_CHECKPOINT.json"
    )
    if not checkpoint.is_file():
        raise QualificationError(f"qualification checkpoint missing: {checkpoint}")

    atomic_write_json(
        qualification_latch,
        {
            "schema": "HWSCTL-CONTROLLER-QUALIFICATION-LATCH-1",
            "status": "ARMED",
            "controller_version": "1.0.0",
            "precommitted_runs": ["A", "B", "C"],
            "invocations_completed": 0,
            "automatic_retry": False,
            "official_project_tick_increment": 0,
            "february_1891_authorized": False,
        },
    )

    results = []
    for index, label in enumerate(("A", "B", "C"), start=1):
        job_id = f"hwsctl_v1_qual_{label}"
        result = execute_one_month(
            config,
            job_id=job_id,
            checkpoint=checkpoint,
            authority=None,
            qualification_mode=True,
            qualification_run_label=label,
        )
        results.append(result)
        latch = load_json(qualification_latch)
        latch["status"] = f"RUN_{label}_COMPLETED"
        latch["invocations_completed"] = index
        atomic_write_json(qualification_latch, latch)

    fingerprints = []
    for result in results:
        files = result["files"]
        fingerprints.append(
            {
                "state": files[OUTPUT_NAMES[0]]["sha256"],
                "events": files[OUTPUT_NAMES[1]]["sha256"],
                "checkpoint": files[OUTPUT_NAMES[2]]["sha256"],
                "final_state": result["validation"]["final_state_sha256"],
                "final_event": result["validation"]["final_event_sha256"],
                "checkpoint_payload": result["validation"]["checkpoint_payload_sha256"],
                "rng_access_trace_sha256": result["rng_access_trace_sha256"],
            }
        )

    exact = all(fp == fingerprints[0] for fp in fingerprints[1:])
    l2c_match = all(fingerprints[0][key] == value for key, value in EXPECTED_L2C.items())

    if not exact:
        raise QualificationError("controller A/B/C outputs are not exact")
    if not l2c_match:
        raise QualificationError(
            "controller execution fingerprint does not match prior qualified Windows L2-C fingerprint"
        )

    artifact = {
        "schema": "EUROPE1890-HWSCTL-CONTROLLER-QUALIFICATION-1",
        "artifact_version": "1.0.0",
        "project": "ELBA_WORLD_EUROPE_1890",
        "controller_version": "1.0.0",
        "classification": "QUALIFIED",
        "authority": auth,
        "preflight": {"doctor": "PASS", "official_replay": "PASS"},
        "precommitted_runs": ["A", "B", "C"],
        "successful_runs": 3,
        "automatic_retry": False,
        "outcome_selection": False,
        "byte_exact_3_of_3": True,
        "matches_prior_l2c_windows_fingerprint": True,
        "fingerprint": fingerprints[0],
        "governance_boundary": {
            "official_project_tick_increment": 0,
            "official_second_tick": False,
            "replaces_run001": False,
            "canon_granted": False,
            "canonical_freeze_changed": False,
            "february_1891_authorized": False,
        },
        "capabilities_granted": {
            "read_only_commands": True,
            "noncanonical_run_job": True,
            "official_month_run": False,
        },
    }
    write_json(target, artifact)

    config_path = config.root / "config/hwsctl/europe1890.json"
    config_doc = load_json(config_path)
    config_doc["controller"]["version"] = "1.0.0"
    config_doc["controller"]["qualification_status"] = "QUALIFIED"
    config_doc["controller"]["noncanonical_execution_enabled"] = True
    config_doc["controller"]["official_execution_enabled"] = False
    config_doc["controller"]["qualification_artifact"] = (
        "governance/EUROPE1890_HWSCTL_CONTROLLER_QUALIFICATION_v1.0.0.json"
    )
    atomic_write_json(config_path, config_doc)

    latch = load_json(qualification_latch)
    latch["status"] = "TERMINAL_PASS"
    latch["classification"] = "PASS_HWSCTL_V1_CONTROLLER_QUALIFICATION"
    atomic_write_json(qualification_latch, latch)

    return {
        "schema": "HWSCTL-CONTROLLER-QUALIFICATION-RESULT-1",
        "passed": True,
        "status": "QUALIFIED",
        "artifact": str(target),
        "sha256": sha256_file(target),
        "fingerprint": fingerprints[0],
        "successful_runs": 3,
    }
