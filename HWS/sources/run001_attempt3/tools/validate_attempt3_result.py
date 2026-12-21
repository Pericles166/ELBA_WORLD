#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


EXPECTED = {
    "03_RAW_OUTPUT/EUROPE1890_DAY1_POST_BATCH_STATE.json": "27325d3450d635adfd363b2578381899e40f4dd6705e7cca4555b674288d48e3",
    "03_RAW_OUTPUT/EUROPE1890_DAY1_POST_BATCH_EVENTS.json": "711542537891908d900db1039533466ac3531bbf4859b0d1f81adf327214e3a3",
    "03_RAW_OUTPUT/EUROPE1890_DAY1_POST_BATCH_CHECKPOINT.json": "882b2473a6ce3fff21b7fbc1feb0c9613439ea95eaee519ea56a4eaf244f72af",
    "00_AUTHORITY/EUROPE_1890_DAY1_LAUNCH_AUTHORITY_v1.0.2.json": "203e0568b96319518c744c269af14cd705f419014ad0e913c57ebd4d2b02336a",
    "00_AUTHORITY/EUROPE_1890_ACTUAL_RUN_001_ATTEMPT_3_AUTHORIZATION.md": "28540993203bdbfebf56fb3bbbbd5affa5f876a8e92065d6fc732de445450227",
    "00_AUTHORITY/EUROPE_1890_CAMPAIGN_QUALIFICATION_ACCEPTANCE_v1.3.1.json": "7d640de0bd13fa1742080aacd22023c3aebce67a20b50ca978698eaaa4370b8b",
    "00_AUTHORITY/ELBA_WORLD_PRE_SIMULATION_BASELINE_CORRECTIVE_ADDENDUM_v1.0.1.json": "81c4312664a1bd91831b0246b1d9be86a9b103b6aa2bc07d433e053b8cf25a27",
    "01_IDENTITIES/EUROPE1890_DAY1_LAUNCH_CONFIG.json": "2065414c2b2b23393e8369b422e5503e23a178dd8f551c3162ffd982545a838f",
    "02_PREFLIGHT/AUTHORITY_ADMISSION_TARGETED_REGRESSION_v1.3.1_FRESH.json": "ee91a2486331bfd43ec2ac9b772b42c65e3159d7999a09402dd6421314f48200",
}


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")


def canonical_hash(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    checks: list[dict[str, Any]] = []

    def check(check_id: str, passed: bool, **evidence: Any) -> None:
        checks.append(
            {
                "check_id": check_id,
                "status": "PASS" if passed else "FAIL",
                "evidence": evidence,
            }
        )

    json_failures = []
    for path in sorted(root.rglob("*.json")):
        try:
            load(path)
        except Exception as exc:  # pragma: no cover - fail-closed evidence
            json_failures.append(
                {"path": path.relative_to(root).as_posix(), "error": str(exc)}
            )
    check(
        "JSON_PARSE",
        not json_failures,
        json_file_count=len(list(root.rglob("*.json"))),
        failures=json_failures,
    )

    observed = {
        relative: file_hash(root / relative) for relative in sorted(EXPECTED)
    }
    check(
        "FIXED_IDENTITY_AND_RAW_HASHES",
        all(observed[path] == digest for path, digest in EXPECTED.items()),
        files={
            path: {
                "expected_sha256": digest,
                "observed_sha256": observed[path],
                "match": observed[path] == digest,
            }
            for path, digest in sorted(EXPECTED.items())
        },
    )

    state = load(root / "03_RAW_OUTPUT/EUROPE1890_DAY1_POST_BATCH_STATE.json")
    events = load(root / "03_RAW_OUTPUT/EUROPE1890_DAY1_POST_BATCH_EVENTS.json")
    checkpoint = load(
        root / "03_RAW_OUTPUT/EUROPE1890_DAY1_POST_BATCH_CHECKPOINT.json"
    )
    unsigned_checkpoint = {
        key: value
        for key, value in checkpoint.items()
        if key != "checkpoint_payload_sha256"
    }
    checkpoint_ok = all(
        (
            checkpoint["checkpoint_payload_sha256"]
            == canonical_hash(unsigned_checkpoint),
            checkpoint["genesis_state_sha256"]
            == canonical_hash(checkpoint["genesis_state"]),
            checkpoint["state_sha256"] == canonical_hash(checkpoint["state"]),
            checkpoint["state"] == state,
            checkpoint["events"] == events,
        )
    )
    check(
        "CHECKPOINT_INTERNAL_INTEGRITY",
        checkpoint_ok,
        checkpoint_payload_sha256=checkpoint["checkpoint_payload_sha256"],
        state_sha256=checkpoint["state_sha256"],
        genesis_state_sha256=checkpoint["genesis_state_sha256"],
    )

    event_record_hashes = all(
        event["event_sha256"]
        == canonical_hash(
            {key: value for key, value in event.items() if key != "event_sha256"}
        )
        for event in events
    )
    sequence_ok = [event["sequence"] for event in events] == list(
        range(1, len(events) + 1)
    )
    event_hash_chain = all(
        event["previous_event_sha256"]
        == ("GENESIS" if index == 0 else events[index - 1]["event_sha256"])
        for index, event in enumerate(events)
    )
    state_hash_chain = all(
        event["before_state_sha256"]
        == (
            checkpoint["genesis_state_sha256"]
            if index == 0
            else events[index - 1]["after_state_sha256"]
        )
        for index, event in enumerate(events)
    )
    final_links = (
        events[-1]["event_sha256"] == checkpoint["final_event_sha256"]
        and events[-1]["after_state_sha256"] == checkpoint["state_sha256"]
    )
    check(
        "EVENT_TRACE_INTEGRITY",
        event_record_hashes
        and sequence_ok
        and event_hash_chain
        and state_hash_chain
        and final_links,
        event_count=len(events),
        event_record_hashes=event_record_hashes,
        sequence_contiguous=sequence_ok,
        event_hash_chain=event_hash_chain,
        state_hash_chain=state_hash_chain,
        final_links=final_links,
    )

    boundary_ok = all(
        (
            checkpoint["genesis_state"]["time"] == "1890-12-31T23:59:59",
            state["time"] == "1891-01-31T24:00:00",
            state["runtime"]["month_index"] == 1,
            state["runtime"]["event_sequence"] == len(events) == 22,
            len(checkpoint["contributions"]) == 21,
            state["runtime"]["canonical_freeze"] == "DISABLED",
            not state["time"].startswith("1891-02"),
        )
    )
    check(
        "ONE_MONTH_BOUNDARY",
        boundary_ok,
        start_time=checkpoint["genesis_state"]["time"],
        postbatch_time=state["time"],
        committed_tick_count=1,
        committed_event_count=len(events),
        contribution_count=len(checkpoint["contributions"]),
        raw_runtime_actual_project_tick_count=state["runtime"].get(
            "actual_project_tick_count"
        ),
        raw_runtime_launch_authorization=state["runtime"].get(
            "launch_authorization"
        ),
    )

    contributions = load(root / "04_TRACE/EUROPE1890_DAY1_CONTRIBUTIONS.json")
    detailed = load(root / "04_TRACE/EUROPE1890_DAY1_DETAILED_TRACE.json")
    trace_audit = load(root / "04_TRACE/EUROPE1890_DAY1_TRACE_LINK_AUDIT.json")
    event_hashes = {event["event_sha256"] for event in events}
    trace_ok = all(
        (
            contributions == checkpoint["contributions"],
            detailed["events"] == events,
            detailed["contributions"] == contributions,
            detailed["committed_tick_count"] == 1,
            detailed["committed_event_count"] == 22,
            detailed["contribution_count"] == 21,
            all(
                contribution["transition_event_sha256"] in event_hashes
                for contribution in contributions
            ),
            trace_audit["status"] == "PASS",
            all(trace_audit["checks"].values()),
        )
    )
    check(
        "DETAILED_TRACE_AND_CONTRIBUTIONS",
        trace_ok,
        event_count=len(events),
        contribution_count=len(contributions),
        trace_link_checks=trace_audit["checks"],
    )

    targeted = load(
        root
        / "02_PREFLIGHT/AUTHORITY_ADMISSION_TARGETED_REGRESSION_v1.3.1_FRESH.json"
    )
    preflight_texts = {
        "mandatory": (
            root / "02_PREFLIGHT/final_validate_prelaunch.txt"
        ).read_text(encoding="utf-8"),
        "independent": (
            root / "02_PREFLIGHT/final_validate_prelaunch_independent.txt"
        ).read_text(encoding="utf-8"),
        "representation": (
            root
            / "02_PREFLIGHT/final_validate_runtime_representation_repair.txt"
        ).read_text(encoding="utf-8"),
        "invariance": (
            root
            / "02_PREFLIGHT/final_validate_frozen_realization_invariance.txt"
        ).read_text(encoding="utf-8"),
        "immediate": (
            root / "02_PREFLIGHT/FINAL_IMMEDIATE_PRELAUNCH_BOUNDARY.txt"
        ).read_text(encoding="utf-8"),
    }
    preflight_ok = all(
        (
            "21/21" in preflight_texts["mandatory"],
            "6/6" in preflight_texts["mandatory"],
            "12/12" in preflight_texts["independent"],
            "31/31" in preflight_texts["representation"],
            "14/14" in preflight_texts["representation"],
            "7/7" in preflight_texts["invariance"],
            "RESULT=PASS checks=17/17" in preflight_texts["immediate"],
            targeted["status"] == "PASS",
            targeted["pass_count"] == targeted["check_total"] == 11,
            targeted["boundaries"]["official_launcher_invoked"] is False,
            targeted["boundaries"]["official_seed_used"] is False,
        )
    )
    check(
        "PREFLIGHT_EVIDENCE",
        preflight_ok,
        targeted=f"{targeted['pass_count']}/{targeted['check_total']}",
    )

    invocation = load(
        root
        / "05_AUDIT/EUROPE1890_RUN001_ATTEMPT3_INVOCATION_RECORD_v1.0.0.json"
    )
    status = load(root / "STATUS.json")
    invocation_ok = all(
        (
            invocation["invocation_count_total"] == 1,
            invocation["exit_code"] == 0,
            invocation["authorized_batch_months"] == 1,
            invocation["retry_performed"] is False,
            invocation["second_invocation_performed"] is False,
            (root / "05_AUDIT/LAUNCHER_STDOUT.txt").stat().st_size == 0,
            (root / "05_AUDIT/LAUNCHER_STDERR.txt").stat().st_size == 0,
            status["committed_tick_count"] == 1,
            status["committed_event_count"] == 22,
            status["second_month_executed"] is False,
            status["canonical_freeze"] == "DISABLED",
        )
    )
    check("INVOCATION_AND_STATUS", invocation_ok)

    for name in ("INPUT", "OUTPUT"):
        tree = load(
            root
            / f"05_AUDIT/EUROPE1890_RUN001_ATTEMPT3_{name}_HASH_TREE_v1.0.0.json"
        )
        leaves = tree["leaves"]
        leaves_ok = True
        if name == "OUTPUT":
            leaves_ok = all(
                (root / leaf["path"]).stat().st_size == leaf["bytes"]
                and file_hash(root / leaf["path"]) == leaf["sha256"]
                for leaf in leaves
            )
        check(
            f"{name}_HASH_TREE",
            tree["root_sha256"] == canonical_hash(leaves) and leaves_ok,
            leaf_count=len(leaves),
            root_sha256=tree["root_sha256"],
        )

    if args.manifest:
        manifest = load(args.manifest.resolve())
        expected_files = {
            row["path"]: (row["bytes"], row["sha256"])
            for row in manifest["files"]
        }
        actual_files = {
            path.relative_to(root).as_posix(): path
            for path in root.rglob("*")
            if path.is_file()
        }
        missing = sorted(set(expected_files) - set(actual_files))
        extra = sorted(set(actual_files) - set(expected_files))
        mismatches = []
        for relative, (size, digest) in sorted(expected_files.items()):
            if relative not in actual_files:
                continue
            path = actual_files[relative]
            if path.stat().st_size != size or file_hash(path) != digest:
                mismatches.append(relative)
        check(
            "DETACHED_MANIFEST_CONFORMANCE",
            not missing
            and not extra
            and not mismatches
            and manifest["file_count"] == len(actual_files),
            expected_count=manifest["file_count"],
            actual_count=len(actual_files),
            missing=missing,
            extra=extra,
            mismatches=mismatches,
        )

    passed = sum(row["status"] == "PASS" for row in checks)
    report = {
        "schema": "EUROPE1890-RUN001-ATTEMPT3-RESULT-VALIDATION-1",
        "artifact_id": "EUROPE1890-RUN001-ATTEMPT3-RESULT-VALIDATION",
        "artifact_version": "1.0.0",
        "run_id": "EUROPE1890-ACTUAL-RUN-001",
        "attempt": 3,
        "status": "PASS" if passed == len(checks) else "FAIL",
        "check_count": len(checks),
        "pass_count": passed,
        "checks": checks,
    }
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(
            json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
            encoding="utf-8",
        )
    print(
        json.dumps(
            {
                "status": report["status"],
                "checks": f"{passed}/{len(checks)}",
                "manifest_checked": bool(args.manifest),
            },
            sort_keys=True,
        )
    )
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
