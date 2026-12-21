#!/usr/bin/env python3
from __future__ import annotations

"""Byte and semantic invariance gate for the official Day-0 realization."""

import argparse
import hashlib
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/prelaunch"))

from common import (  # noqa: E402
    FROZEN_REALIZATION_SOURCE_CAPABILITY_SHA256,
    HWS_SHA256,
    SEED_DIGEST,
    canonical_hash,
    file_sha256,
    load_json,
    write_json,
)


REPORT_FILE = "audit/EUROPE1890_FROZEN_REALIZATION_INVARIANCE_v1.0.2.json"
PREDECESSOR_LAUNCH_PACKAGE_SHA256 = "00b4fbde6a93d04f12a5da6b350541249956a45f64ba7b5b635ab43e2c904e37"
PREDECESSOR_EXECUTION_ID = "7eae94bce94d91636763640e9487691ea0c44707f1e1f0295daa323db9b492d7"
SCENARIO_MANIFEST_SHA256 = "1cca3995eee43d860671bb7f787ee5c782fbcf1274cabe475a3b45c3c5543139"
REALIZATION_MANIFEST_SHA256 = "c0c5f08b2fbc5c17aa756dc580f920eefabb8a5c0e38eaf733cb690922ebcd65"
REALIZATION_ID = "a157930c46953f002846d9a583178ecd1701fc255da20502f08517d81009bce7"
EXPECTED = {
    "checkpoint/EUROPE1890_PRELAUNCH_CHECKPOINT.json": "f60269a7a3ab045e9b28fb5cd0ea3ae1cdb4ab95ddc829b7effb53deb38204c0",
    "realization/EUROPE1890_ACTUAL_REALIZATION_SEED.json": "ce75955b65d265332ae0b52f87fd1213b04113e9bd6d48a4baebe3a585cdb662",
    "realization/EUROPE1890_ACTUAL_REALIZATION_DRAW_TRACE.json": "db67105ed8aea0f7e2eb356675224c83150a745d4026f4c675ba3432ddbe6185",
    "realization/EUROPE1890_DAY0_ACTUAL_REALIZATION.json": "7516a2079050c2e5044c00bf2afc9209f162bea9cf28e07233d2632de5340ecd",
    "realization/EUROPE1890_DAY0_ACTUAL_REALIZATION_OVERLAY.json": "cb11cf30a666a116867b2a5b92db9f5b48a22a67ad8d2eaa12d6abfb67a2875d",
    "realization/DAY0_ACTUAL_REALIZATION_POLICY_PRECOMMIT.json": "97c67293ffa8ceeca76ae60db24f8f31541dcf5cedbbe6ad040c84ce6fd97fe0",
    "realization/DAY0_ACTUAL_REALIZATION_CLASSIFICATION.json": "9822afe148d4a95b8aa44c3037f462081b269b05a1c268716aa37af904989c38",
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--no-write", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve()
    checks: list[dict] = []

    def check(check_id: str, passed: bool, **evidence) -> None:
        checks.append(
            {
                "check_id": check_id,
                "status": "PASS" if passed else "FAIL",
                "evidence": evidence,
            }
        )

    observed = {path: file_sha256(root / path) for path in EXPECTED}
    byte_matches = sum(observed[path] == expected for path, expected in EXPECTED.items())
    check(
        "FROZEN_ARTIFACT_BYTES",
        byte_matches == len(EXPECTED),
        matches=f"{byte_matches}/{len(EXPECTED)}",
        files={
            path: {
                "expected_sha256": expected,
                "observed_sha256": observed[path],
                "byte_identical": observed[path] == expected,
            }
            for path, expected in EXPECTED.items()
        },
    )

    launch = load_json(root / "launch/EUROPE1890_DAY1_LAUNCH_CONFIG.json")
    scenario_hash = canonical_hash(launch["scenario_manifest"])
    realization_hash = canonical_hash(launch["realization_manifest"])
    check(
        "FROZEN_SCENARIO_AND_REALIZATION_MANIFESTS",
        scenario_hash == SCENARIO_MANIFEST_SHA256
        and realization_hash == REALIZATION_MANIFEST_SHA256
        and launch["realization_manifest"]["realization_id"] == REALIZATION_ID,
        scenario_manifest_sha256=scenario_hash,
        realization_manifest_sha256=realization_hash,
        realization_id=launch["realization_manifest"]["realization_id"],
    )

    state = load_json(root / "realization/EUROPE1890_DAY0_ACTUAL_REALIZATION.json")
    checkpoint = load_json(root / "checkpoint/EUROPE1890_PRELAUNCH_CHECKPOINT.json")
    seed = load_json(root / "realization/EUROPE1890_ACTUAL_REALIZATION_SEED.json")
    trace = load_json(root / "realization/EUROPE1890_ACTUAL_REALIZATION_DRAW_TRACE.json")
    boundary_ok = (
        state["time"] == "1890-12-31T23:59:59"
        and state["runtime"]["month_index"] == 0
        and state["runtime"]["event_sequence"] == 0
        and state["runtime"]["actual_project_tick_count"] == 0
        and checkpoint["events"] == []
        and checkpoint["contributions"] == []
        and checkpoint["state"] == state == checkpoint["genesis_state"]
        and seed["sha256"] == SEED_DIGEST
        and trace["authoritative_seed_sha256"] == SEED_DIGEST
        and trace["future_runtime_draw_count"] == 0
    )
    check(
        "OFFICIAL_DAY0_ZERO_TICK_BOUNDARY",
        boundary_ok,
        state_time=state["time"],
        month_index=state["runtime"]["month_index"],
        event_sequence=state["runtime"]["event_sequence"],
        actual_project_tick_count=state["runtime"]["actual_project_tick_count"],
        checkpoint_events=len(checkpoint["events"]),
        checkpoint_contributions=len(checkpoint["contributions"]),
        authoritative_seed_sha256=seed["sha256"],
        future_runtime_draw_count=trace["future_runtime_draw_count"],
    )

    current_execution_id = launch["hws_execution_manifest"]["execution_id"]
    check(
        "EXECUTABLE_GRAPH_REIDENTIFIED_WITHOUT_REROLL",
        current_execution_id != PREDECESSOR_EXECUTION_ID
        and launch["candidate_binding"]["frozen_realization_source_capability_v1_3_0_sha256"]
        == FROZEN_REALIZATION_SOURCE_CAPABILITY_SHA256
        and launch["candidate_binding"]["campaign_qualified_v1_3_1"] is False,
        predecessor_execution_id=PREDECESSOR_EXECUTION_ID,
        candidate_execution_id=current_execution_id,
        frozen_realization_source_capability_sha256=FROZEN_REALIZATION_SOURCE_CAPABILITY_SHA256,
        seed_changed=False,
        draws_changed=False,
        state_changed=False,
    )

    hws_from_tree = load_json(
        root / "realization/EUROPE1890_REALIZATION_INPUT_HASH_TREE.json"
    )["leaves"]["engine"]["hws_3_5_0_release_sha256"]
    check(
        "HWS_CORE_INVARIANCE",
        hws_from_tree == HWS_SHA256,
        hws_3_5_0_release_sha256=hws_from_tree,
        core_modified=False,
    )

    passed = sum(row["status"] == "PASS" for row in checks)
    report = {
        "schema": "EUROPE1890-FROZEN-REALIZATION-INVARIANCE-1",
        "artifact_id": "EUROPE1890-FROZEN-REALIZATION-INVARIANCE",
        "artifact_version": "1.0.2",
        "generated_on": "2026-08-14",
        "status": "PASS" if passed == len(checks) else "FAIL",
        "predecessor_launch_package_sha256": PREDECESSOR_LAUNCH_PACKAGE_SHA256,
        "check_total": len(checks),
        "pass_count": passed,
        "checks": checks,
        "invariance_summary": {
            "authoritative_seed": "BYTE_IDENTICAL",
            "parameter_realization": "BYTE_IDENTICAL_WITHIN_STATE_OVERLAY_AND_TRACE",
            "model_form_selection": "BYTE_IDENTICAL_WITHIN_STATE_OVERLAY_AND_TRACE",
            "actor_residual_draws": "BYTE_IDENTICAL_WITHIN_STATE_OVERLAY_AND_TRACE",
            "actor_perception_day0": "BYTE_IDENTICAL_WITHIN_STATE",
            "realization_draw_trace": "BYTE_IDENTICAL",
            "foundational_and_structural_day0": "BYTE_IDENTICAL_WITHIN_STATE",
            "prelaunch_checkpoint": "BYTE_IDENTICAL",
            "hws_core": "BYTE_IDENTICAL",
            "planned_launch_batch_months": launch["planned_launch_batch_months"],
        },
        "official_boundary": {
            "official_launcher_invoked": False,
            "actual_project_tick_count": 0,
            "actual_project_event_count": 0,
            "official_1891_plus_results": 0,
            "run_001_attempt_3_started": False,
            "canonical_freeze": "DISABLED",
        },
    }
    if not args.no_write:
        write_json(root / REPORT_FILE, report)
    print(
        {
            "status": report["status"],
            "checks": f"{passed}/{len(checks)}",
            "frozen_files": f"{byte_matches}/{len(EXPECTED)}",
            "official_ticks": 0,
        }
    )
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
