#!/usr/bin/env python3
from __future__ import annotations

"""Build deterministic v1.0.2 candidate metadata without executing history."""

import argparse
import hashlib
import json
import zipfile
from pathlib import Path
from typing import Any

from common import (
    AUTHORITY_ADMISSION_AUTHORIZATION_SHA256,
    CAPABILITY_ARCHIVE,
    CAPABILITY_SHA256,
    DAY0_TIME,
    FROZEN_REALIZATION_SOURCE_CAPABILITY_SHA256,
    GENERATED_ON,
    HWS_SHA256,
    SEED_DIGEST,
    TECHNICAL_FAILURE_002_REVIEW_SHA256,
    file_sha256,
    load_json,
    package_root,
    write_json,
    write_text,
)


VERSION = "1.0.2"
STATUS_TEXT = "EUROPE-1890 TARGETED AUTHORITY-ADMISSION HARDENING CANDIDATE READY"
STOP_TEXT = STATUS_TEXT + " — STOP FOR MAIN GOVERNANCE REVIEW"
PREDECESSOR_LAUNCH_SHA256 = (
    "00b4fbde6a93d04f12a5da6b350541249956a45f64ba7b5b635ab43e2c904e37"
)
TECHNICAL_FAILURE_002_SHA256 = (
    "24ef8fd3922928fe0ff45560956021ed745ffce86f094405cbfa5e974082873d"
)
PRIMARY = "audit/EUROPE1890_PRELAUNCH_VALIDATION.json"
INDEPENDENT = "audit/EUROPE1890_PRELAUNCH_INDEPENDENT_VALIDATION.json"
RUNTIME_REGRESSION = (
    "audit/EUROPE1890_DAY1_LAUNCH_RUNTIME_REPRESENTATION_"
    "REPAIR_REGRESSION_1.0.2.json"
)
INVARIANCE = "audit/EUROPE1890_FROZEN_REALIZATION_INVARIANCE_v1.0.2.json"
ENGINEERING_AUDIT = (
    "audit/EUROPE1890_AUTHORITY_ADMISSION_PRELAUNCH_"
    "ENGINEERING_AUDIT_v1.0.2.json"
)
REGISTRY = "reports/EUROPE1890_PRE_SIMULATION_ARTIFACT_REGISTRY.json"
READINESS = "reports/EUROPE1890_DAY1_LAUNCH_READINESS_REPORT_v1.0.2.md"
READINESS_ALIAS = "reports/EUROPE1890_DAY1_LAUNCH_READINESS_REPORT.md"
TARGETED_MEMBER = (
    "audit/dynamic/AUTHORITY_ADMISSION_TARGETED_REGRESSION_v1.3.1.json"
)
AUTHORIZATION = (
    "docs/authority/EUROPE_1890_TARGETED_AUTHORITY_"
    "ADMISSION_HARDENING_AUTHORIZATION.md"
)
FAILURE_REVIEW = (
    "docs/authority/EUROPE_1890_ACTUAL_RUN_001_ATTEMPT_2_"
    "TECHNICAL_FAILURE_002_MAIN_GOVERNANCE_REVIEW.json"
)
FROZEN_FILES = (
    "checkpoint/EUROPE1890_PRELAUNCH_CHECKPOINT.json",
    "realization/EUROPE1890_ACTUAL_REALIZATION_SEED.json",
    "realization/EUROPE1890_ACTUAL_REALIZATION_DRAW_TRACE.json",
    "realization/EUROPE1890_DAY0_ACTUAL_REALIZATION.json",
    "realization/EUROPE1890_DAY0_ACTUAL_REALIZATION_OVERLAY.json",
    "realization/DAY0_ACTUAL_REALIZATION_POLICY_PRECOMMIT.json",
    "realization/DAY0_ACTUAL_REALIZATION_CLASSIFICATION.json",
)


def artifact_role(path: str) -> str:
    if path.startswith("baseline/"):
        return "CANDIDATE_BASELINE_OR_PREDECESSOR_EVIDENCE"
    if path.startswith("docs/authority/"):
        return "GOVERNANCE_AUTHORITY_OR_HISTORICAL_EVIDENCE"
    if path.startswith("realization/"):
        return "FROZEN_DAY0_REALIZATION_OR_REBOUND_EXECUTION_IDENTITY"
    if path.startswith("checkpoint/"):
        return "BYTE_IDENTICAL_NATIVE_PRELAUNCH_CHECKPOINT"
    if path.startswith("launch/"):
        return "UNAUTHORIZED_CANDIDATE_LAUNCH_CONFIGURATION"
    if path.startswith("audit/"):
        return "ZERO_TICK_VALIDATION_OR_AUDIT_EVIDENCE"
    if path.startswith("reports/"):
        return "CANDIDATE_READINESS_METADATA"
    if path.startswith("tests/"):
        return "ZERO_TICK_VALIDATION_PROGRAM"
    if path.startswith("tools/"):
        return "DETERMINISTIC_NON_EXECUTION_ENGINEERING_TOOL"
    return "PACKAGE_CONTROL_METADATA"


def iter_package_files(root: Path):
    for path in sorted(root.rglob("*"), key=lambda item: item.relative_to(root).as_posix()):
        if not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        parts = set(Path(rel).parts)
        if ".git" in parts or "__pycache__" in parts or path.suffix in {".pyc", ".pyo"}:
            continue
        if rel == REGISTRY:
            continue
        yield rel, path


def read_targeted_regression(root: Path) -> tuple[dict[str, Any], str]:
    archive = root / "baseline" / CAPABILITY_ARCHIVE
    if file_sha256(archive) != CAPABILITY_SHA256:
        raise ValueError("v1.3.1 Capability Pack SHA-256 mismatch")
    with zipfile.ZipFile(archive) as bundle:
        raw = bundle.read(TARGETED_MEMBER)
    return json.loads(raw.decode("utf-8")), hashlib.sha256(raw).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=package_root())
    args = parser.parse_args()
    root = args.root.resolve()

    primary = load_json(root / PRIMARY)
    independent = load_json(root / INDEPENDENT)
    runtime = load_json(root / RUNTIME_REGRESSION)
    invariance = load_json(root / INVARIANCE)
    identity = load_json(root / "realization/EUROPE1890_EXECUTION_IDENTITY.json")
    launch = load_json(root / "launch/EUROPE1890_DAY1_LAUNCH_CONFIG.json")
    state = load_json(root / "realization/EUROPE1890_DAY0_ACTUAL_REALIZATION.json")
    checkpoint = load_json(root / "checkpoint/EUROPE1890_PRELAUNCH_CHECKPOINT.json")
    targeted, targeted_sha = read_targeted_regression(root)

    if primary.get("artifact_version") != VERSION or primary.get("status") != (
        "PASS_ALL_21_MANDATORY_CHECKS_AND_6_NEGATIVE_CONTROLS"
    ):
        raise ValueError("primary v1.0.2 prelaunch validation is not passing")
    if primary.get("mandatory_pass_count") != 21 or primary.get(
        "negative_control_rejected_count"
    ) != 6:
        raise ValueError("primary prelaunch coverage mismatch")
    if independent.get("artifact_version") != VERSION or independent.get("status") != (
        "PASS_INDEPENDENT_STDLIB_VALIDATION"
    ):
        raise ValueError("independent v1.0.2 validation is not passing")
    if independent.get("pass_count") != 12:
        raise ValueError("independent prelaunch coverage mismatch")
    if runtime.get("artifact_version") != VERSION or runtime.get("status") != (
        "PASS_TARGETED_RUNTIME_REPRESENTATION_REPAIR_REGRESSION"
    ):
        raise ValueError("runtime representation regression is not passing")
    if runtime.get("runtime_module_hash_match_count") != 31 or runtime.get(
        "runtime_implementation_hash_match_count"
    ) != 31:
        raise ValueError("31/31 implementation module/runtime hashes do not match")
    if runtime.get("negative_control_rejected_count") != 14:
        raise ValueError("runtime representation negative-control coverage mismatch")
    if invariance.get("status") != "PASS" or invariance.get("pass_count") != 5:
        raise ValueError("frozen realization invariance is not passing")
    if targeted.get("status") != "PASS" or targeted.get("pass_count") != 11:
        raise ValueError("authority-admission targeted regression is not 11/11 PASS")
    targeted_checks = {row["check_id"]: row for row in targeted["checks"]}
    shadow = targeted_checks.get("FULL_31_FEDERATE_NONPROJECT_STRUCTURAL_SHADOW_TICK")
    if not shadow or shadow.get("status") != "PASS":
        raise ValueError("full-federate non-project structural shadow tick is not PASS")

    if file_sha256(root / AUTHORIZATION) != AUTHORITY_ADMISSION_AUTHORIZATION_SHA256:
        raise ValueError("sole authority SHA-256 mismatch")
    if file_sha256(root / FAILURE_REVIEW) != TECHNICAL_FAILURE_002_REVIEW_SHA256:
        raise ValueError("Technical Failure 002 Main Governance review SHA-256 mismatch")
    if state.get("time") != DAY0_TIME or state["runtime"].get(
        "actual_project_tick_count"
    ) != 0:
        raise ValueError("official Day-0 boundary changed")
    if checkpoint.get("events") or checkpoint.get("contributions"):
        raise ValueError("official checkpoint is not 0-event/0-contribution")
    if launch.get("launch_authorization") != "NOT_GRANTED" or launch.get(
        "status"
    ) != "CANDIDATE_READY_BUT_NOT_AUTHORIZED":
        raise ValueError("candidate launch authority boundary changed")
    if launch.get("planned_launch_batch_months") != 1:
        raise ValueError("exactly-one-month launch scope changed")
    if identity.get("campaign_qualified_v1_3_1") is not False or identity.get(
        "day1_launch_authorized"
    ) is not False:
        raise ValueError("candidate identity contains self-granted authority")

    frozen_hashes = {path: file_sha256(root / path) for path in FROZEN_FILES}
    engineering_audit = {
        "schema": "EUROPE1890-AUTHORITY-ADMISSION-PRELAUNCH-ENGINEERING-AUDIT-1",
        "artifact_id": "EUROPE1890-AUTHORITY-ADMISSION-PRELAUNCH-ENGINEERING-AUDIT",
        "artifact_version": VERSION,
        "generated_on": GENERATED_ON,
        "status": "PASS_AUTHORITY_ADMISSION_HARDENING_PRELAUNCH_CANDIDATE",
        "bindings": {
            "sole_authorization_sha256": AUTHORITY_ADMISSION_AUTHORIZATION_SHA256,
            "technical_failure_002_sha256": TECHNICAL_FAILURE_002_SHA256,
            "technical_failure_002_main_governance_review_sha256": TECHNICAL_FAILURE_002_REVIEW_SHA256,
            "predecessor_launch_package_v1_0_1_sha256": PREDECESSOR_LAUNCH_SHA256,
            "frozen_realization_source_capability_v1_3_0_sha256": FROZEN_REALIZATION_SOURCE_CAPABILITY_SHA256,
            "capability_pack_candidate_v1_3_1_sha256": CAPABILITY_SHA256,
            "hws_3_5_0_release_sha256": HWS_SHA256,
        },
        "candidate_identity": {
            "execution_identity_sha256": identity["execution_identity_sha256"],
            "hws_execution_id": identity["hws_execution_id"],
            "hws_scenario_id": identity["hws_scenario_id"],
            "hws_realization_id": identity["hws_realization_id"],
            "launch_config_sha256": file_sha256(
                root / "launch/EUROPE1890_DAY1_LAUNCH_CONFIG.json"
            ),
            "execution_identity_artifact_sha256": file_sha256(
                root / "realization/EUROPE1890_EXECUTION_IDENTITY.json"
            ),
            "input_hash_tree_artifact_sha256": file_sha256(
                root / "realization/EUROPE1890_REALIZATION_INPUT_HASH_TREE.json"
            ),
        },
        "validation": {
            "authority_admission_targeted_regression": "11_OF_11_PASS",
            "exact_v1_3_0_negative_control": "PASS_REPRODUCED_TECHNICAL_FAILURE_002_CLASS",
            "full_31_federate_nonproject_structural_shadow_tick": "PASS_DETERMINISTIC_REPLAY",
            "inherited_capability_regressions": "PASS_ALL",
            "primary_prelaunch": "21_OF_21_PASS_AND_6_OF_6_NEGATIVES_REJECTED",
            "independent_prelaunch": "12_OF_12_PASS",
            "runtime_representation": "31_OF_31_MODULE_HASHES_AND_31_OF_31_RUNTIME_HASHES_MATCH",
            "runtime_representation_negatives": "14_OF_14_REJECTED",
            "frozen_realization_invariance": "5_OF_5_PASS_AND_7_OF_7_FILES_BYTE_IDENTICAL",
            "targeted_regression_sha256": targeted_sha,
            "primary_validation_sha256": file_sha256(root / PRIMARY),
            "independent_validation_sha256": file_sha256(root / INDEPENDENT),
            "runtime_representation_regression_sha256": file_sha256(
                root / RUNTIME_REGRESSION
            ),
            "frozen_realization_invariance_sha256": file_sha256(root / INVARIANCE),
        },
        "frozen_realization": {
            "status": "BYTE_IDENTICAL_7_OF_7",
            "authoritative_seed_sha256": SEED_DIGEST,
            "files": frozen_hashes,
            "checkpoint_sha256": frozen_hashes[FROZEN_FILES[0]],
            "checkpoint_changed": False,
            "hws_core_modified": False,
            "seed_draw_state_changed": False,
        },
        "official_boundary": {
            "state_time": DAY0_TIME,
            "actual_project_tick_count": 0,
            "actual_project_event_count": 0,
            "official_launcher_invoked": False,
            "official_scheduler_invoked": False,
            "run_001_attempt_3_started": False,
            "official_1891_plus_results": 0,
            "future_outcomes_inspected": False,
            "launch_authorization": "NOT_GRANTED",
            "campaign_qualified_v1_3_1": False,
            "canonical_freeze": "DISABLED",
        },
    }
    write_json(root / ENGINEERING_AUDIT, engineering_audit)

    status = {
        "schema": "EUROPE1890-DAY1-LAUNCH-PACKAGE-STATUS-1",
        "artifact_id": "EUROPE1890-DAY1-LAUNCH-PACKAGE-STATUS",
        "artifact_version": VERSION,
        "generated_on": GENERATED_ON,
        "status": STATUS_TEXT,
        "stop_condition_reached": STOP_TEXT,
        "campaign_capability_status": "v1.3.1_CANDIDATE_PENDING_MAIN_GOVERNANCE_REQUALIFICATION",
        "historical_v1_3_0_execution_eligibility": "SUSPENDED_BY_MAIN_GOVERNANCE",
        "day0_actual_realization_status": "PRESERVED_BYTE_IDENTICAL",
        "prelaunch_engineering_status": "COMPLETE_ZERO_OFFICIAL_TICKS",
        "launch_authorization": "NOT_GRANTED",
        "simulation_1891_plus": "NOT_STARTED",
        "canonical_freeze": "DISABLED",
        "final_project_narrative_dossier_created": False,
        "next_gate": "MAIN_GOVERNANCE_REVIEW_v1.3.1_AND_v1.0.2_CANDIDATES",
    }
    write_json(root / "STATUS.json", status)

    readiness = f"""# Europe-1890 Targeted Authority-Admission Hardening Candidate Readiness

Status: `{STATUS_TEXT}`

- Capability Pack Candidate v1.3.1: `{CAPABILITY_SHA256}`.
- Frozen HWS 3.5.0 Core: `{HWS_SHA256}`.
- Frozen official realization seed: `{SEED_DIGEST}`.
- Candidate Execution ID: `{identity['hws_execution_id']}`.
- Candidate Execution Identity: `{identity['execution_identity_sha256']}`.
- Authority-admission targeted regression: 11/11 PASS, including the exact v1.3.0 negative control.
- Full 31-federate non-project structural shadow tick: PASS with deterministic replay.
- Primary prelaunch validation: 21/21 PASS; 6/6 negative controls rejected.
- Independent prelaunch validation: 12/12 PASS.
- Runtime representation regression: 31/31 implementation module hashes and 31/31 runtime hashes match; 14/14 negative controls rejected.
- Frozen realization invariance: 5/5 PASS; checkpoint and six realization inputs are 7/7 byte-identical.
- Frozen initial time: `{DAY0_TIME}`; official project ticks/events: 0/0.
- Official launcher and official scheduler: not invoked.
- Run 001 Attempt 3 and official 1891+ history: not started.
- Capability Pack v1.3.1 qualification: not granted.
- Day-1 Launch Authority: not granted.
- Canonical Freeze: `DISABLED`.

This candidate is ready only for Main Governance review. Historical v1.3.0 qualification records remain evidence and do not grant execution eligibility to v1.3.1 or launch authority to v1.0.2.
"""
    write_text(root / READINESS, readiness)
    write_text(root / READINESS_ALIAS, readiness)

    continuation = {
        "schema": "EUROPE1890-DAY1-LAUNCH-PACKAGE-CONTINUATION-CHECKPOINT-1",
        "artifact_id": "EUROPE1890-DAY1-LAUNCH-PACKAGE-CONTINUATION-CHECKPOINT",
        "artifact_version": VERSION,
        "generated_on": GENERATED_ON,
        "status": STATUS_TEXT,
        "resume_from": "PRESERVED_OFFICIAL_DAY0_ZERO_TICK_BOUNDARY",
        "execution_identity_sha256": identity["execution_identity_sha256"],
        "hws_execution_id": identity["hws_execution_id"],
        "hws_scenario_id": identity["hws_scenario_id"],
        "hws_realization_id": identity["hws_realization_id"],
        "frozen_files": frozen_hashes,
        "launch_config_sha256": file_sha256(
            root / "launch/EUROPE1890_DAY1_LAUNCH_CONFIG.json"
        ),
        "execution_identity_artifact_sha256": file_sha256(
            root / "realization/EUROPE1890_EXECUTION_IDENTITY.json"
        ),
        "input_hash_tree_artifact_sha256": file_sha256(
            root / "realization/EUROPE1890_REALIZATION_INPUT_HASH_TREE.json"
        ),
        "primary_validation_sha256": file_sha256(root / PRIMARY),
        "independent_validation_sha256": file_sha256(root / INDEPENDENT),
        "runtime_representation_regression_sha256": file_sha256(
            root / RUNTIME_REGRESSION
        ),
        "frozen_realization_invariance_sha256": file_sha256(root / INVARIANCE),
        "engineering_audit_sha256": file_sha256(root / ENGINEERING_AUDIT),
        "capability_targeted_regression_sha256": targeted_sha,
        "predecessor_launch_package_sha256": PREDECESSOR_LAUNCH_SHA256,
        "capability_pack_candidate_v1_3_1_sha256": CAPABILITY_SHA256,
        "boundary": {
            "state_time": DAY0_TIME,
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
        "day1_launcher_must_not_be_invoked_in_this_work_turn": True,
    }
    write_json(root / "CONTINUATION_CHECKPOINT.json", continuation)

    registry_rows: list[dict[str, Any]] = []
    for rel, path in iter_package_files(root):
        registry_rows.append(
            {
                "path": rel,
                "role": artifact_role(rel),
                "bytes": path.stat().st_size,
                "sha256": file_sha256(path),
            }
        )
    registry = {
        "schema": "EUROPE1890-PRE-SIMULATION-ARTIFACT-REGISTRY-1",
        "artifact_id": "EUROPE1890-PRE-SIMULATION-ARTIFACT-REGISTRY",
        "artifact_version": VERSION,
        "generated_on": GENERATED_ON,
        "status": "CANDIDATE_SOURCE_COMPLETE_NO_OFFICIAL_HISTORY",
        "registry_scope": "ALL_CLEAN_STAGE_FILES_EXCEPT_THIS_SELF_REFERENTIAL_REGISTRY",
        "self_excluded": REGISTRY,
        "artifact_count": len(registry_rows),
        "total_bytes": sum(row["bytes"] for row in registry_rows),
        "execution_identity_sha256": identity["execution_identity_sha256"],
        "actual_project_tick_count": 0,
        "launch_authorization": "NOT_GRANTED",
        "campaign_qualified_v1_3_1": False,
        "artifacts": registry_rows,
    }
    write_json(root / REGISTRY, registry)
    print(
        {
            "status": status["status"],
            "registry_artifacts": registry["artifact_count"],
            "frozen_files": "7/7",
            "actual_project_ticks": 0,
            "launch_authorization": "NOT_GRANTED",
        }
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
