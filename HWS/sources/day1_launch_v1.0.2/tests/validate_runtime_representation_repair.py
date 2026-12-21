#!/usr/bin/env python3
from __future__ import annotations

"""Zero-tick regression of the sealed launcher representation bridge."""

import argparse
import copy
import json
import platform
import sys
from pathlib import Path
from typing import Any, Callable


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/prelaunch"))

from common import (  # noqa: E402
    actual_federates,
    canonical_json_bytes,
    extracted_baseline,
    file_sha256,
    imported_hws,
    load_json,
    write_json,
)
from launch_actual_realization import (  # noqa: E402
    RuntimeRepresentationError,
    build_runtime_compatible_execution_manifest,
)


GENERATED_ON = "2026-08-14"
REPORT_FILE = (
    "audit/EUROPE1890_DAY1_LAUNCH_RUNTIME_REPRESENTATION_"
    "REPAIR_REGRESSION_1.0.2.json"
)
LAUNCH_FILE = "launch/EUROPE1890_DAY1_LAUNCH_CONFIG.json"
STATE_FILE = "realization/EUROPE1890_DAY0_ACTUAL_REALIZATION.json"
CHECKPOINT_FILE = "checkpoint/EUROPE1890_PRELAUNCH_CHECKPOINT.json"
PREDECESSOR_PACKAGE_SHA256 = "00b4fbde6a93d04f12a5da6b350541249956a45f64ba7b5b635ab43e2c904e37"
FAILURE_EVIDENCE_SHA256 = "24ef8fd3922928fe0ff45560956021ed745ffce86f094405cbfa5e974082873d"
REPAIR_AUTHORIZATION_SHA256 = "f08b6cbea1f34bf0d492b930587eb7ee176af016c0d9c82ff6b494cb51ce4514"
FROZEN_LAUNCH_CONFIG_SHA256 = "2065414c2b2b23393e8369b422e5503e23a178dd8f551c3162ffd982545a838f"


class RegressionFailure(RuntimeError):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RegressionFailure(message)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--no-write", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve()

    launch_path = root / LAUNCH_FILE
    state_path = root / STATE_FILE
    checkpoint_path = root / CHECKPOINT_FILE
    launch = load_json(launch_path)
    state = load_json(state_path)
    checkpoint = load_json(checkpoint_path)
    before_hashes = {
        "launch_config": file_sha256(launch_path),
        "day0_state": file_sha256(state_path),
        "checkpoint": file_sha256(checkpoint_path),
    }
    require(before_hashes["launch_config"] == FROZEN_LAUNCH_CONFIG_SHA256, "Launch Config changed")
    require(state["time"] == "1890-12-31T23:59:59", "Day-0 state time changed")
    require(state["runtime"]["month_index"] == 0, "official month index advanced")
    require(state["runtime"]["event_sequence"] == 0, "official event sequence advanced")
    require(state["runtime"]["actual_project_tick_count"] == 0, "official tick count advanced")
    require(checkpoint["events"] == [], "checkpoint contains historical events")
    require(checkpoint["contributions"] == [], "checkpoint contains contributions")

    negative_controls: list[dict[str, Any]] = []

    with extracted_baseline(root) as paths, imported_hws(paths):
        import numpy
        from hws32.core import federate_descriptor

        federates = actual_federates()
        runtime_descriptors = [federate_descriptor(federate) for federate in federates]
        stored_manifest = launch["hws_execution_manifest"]
        stored_descriptors = stored_manifest["federates"]
        require(len(stored_descriptors) == len(runtime_descriptors) == 31, "federate count")
        require(stored_descriptors != runtime_descriptors, "raw list/tuple defect not reproduced")

        compatible, bridge = build_runtime_compatible_execution_manifest(
            stored_manifest, runtime_descriptors
        )
        require(bridge["raw_representation_mismatch_detected"] is True, "raw mismatch classification")
        require(bridge["normalized_path_count"] == 62, "normalized path coverage")
        require(compatible["federates"] == runtime_descriptors, "runtime manifest equality")
        require(
            canonical_json_bytes(compatible) == canonical_json_bytes(stored_manifest),
            "canonical JSON equivalence",
        )
        require(
            compatible["execution_id"] == stored_manifest["execution_id"],
            "Execution ID changed",
        )

        implementation_hashes = []
        for expected, actual in zip(stored_descriptors, runtime_descriptors):
            row = {
                "name": expected["name"],
                "module_sha256_expected": expected["implementation_module_sha256"],
                "module_sha256_runtime": actual["implementation_module_sha256"],
                "runtime_sha256_expected": expected["implementation_runtime_sha256"],
                "runtime_sha256_runtime": actual["implementation_runtime_sha256"],
            }
            row["module_hash_match"] = (
                row["module_sha256_expected"] == row["module_sha256_runtime"]
            )
            row["runtime_hash_match"] = (
                row["runtime_sha256_expected"] == row["runtime_sha256_runtime"]
            )
            require(row["module_hash_match"], f"module hash mismatch: {row['name']}")
            require(row["runtime_hash_match"], f"runtime hash mismatch: {row['name']}")
            implementation_hashes.append(row)

        def rejected(
            control_id: str,
            title: str,
            mutation: Callable[[list[dict[str, Any]]], None],
        ) -> None:
            candidate = copy.deepcopy(runtime_descriptors)
            mutation(candidate)
            try:
                build_runtime_compatible_execution_manifest(stored_manifest, candidate)
            except RuntimeRepresentationError as exc:
                negative_controls.append(
                    {
                        "control_id": control_id,
                        "title": title,
                        "status": "PASS_REJECTED",
                        "evidence": f"{type(exc).__name__}: {exc}",
                    }
                )
                return
            raise RegressionFailure(f"negative control accepted: {control_id} {title}")

        def alter_field(index: int, field: str, value: Any):
            return lambda rows: rows[index].__setitem__(field, value)

        nonempty_reads = next(
            index for index, row in enumerate(runtime_descriptors) if row["contract"]["reads"]
        )
        nonempty_writes = next(
            index for index, row in enumerate(runtime_descriptors) if row["contract"]["writes"]
        )

        rejected("R-N01", "federate name changed", alter_field(0, "name", "TAMPERED_NAME"))
        rejected("R-N02", "federate order changed", lambda rows: rows.__setitem__(slice(0, 2), [rows[1], rows[0]]))
        rejected(
            "R-N03",
            "cadence changed",
            alter_field(0, "cadence_months", runtime_descriptors[0]["cadence_months"] + 1),
        )
        rejected("R-N04", "module changed", alter_field(0, "module", "tampered.module"))
        rejected("R-N05", "class changed", alter_field(0, "class", "TamperedClass"))
        rejected(
            "R-N06",
            "implementation module hash changed",
            alter_field(0, "implementation_module_sha256", "0" * 64),
        )
        rejected(
            "R-N07",
            "implementation runtime hash changed",
            alter_field(0, "implementation_runtime_sha256", "0" * 64),
        )
        rejected(
            "R-N08",
            "reads member changed",
            lambda rows: rows[nonempty_reads]["contract"].__setitem__("reads", ("tampered.read",)),
        )
        rejected(
            "R-N09",
            "writes member changed",
            lambda rows: rows[nonempty_writes]["contract"].__setitem__("writes", ("tampered.write",)),
        )
        rejected(
            "R-N10",
            "reads member added",
            lambda rows: rows[nonempty_reads]["contract"].__setitem__(
                "reads", rows[nonempty_reads]["contract"]["reads"] + ("tampered.added",)
            ),
        )
        rejected(
            "R-N11",
            "writes member removed",
            lambda rows: rows[nonempty_writes]["contract"].__setitem__(
                "writes", rows[nonempty_writes]["contract"]["writes"][:-1]
            ),
        )
        rejected(
            "R-N12",
            "stochastic_entities changed",
            lambda rows: rows[0]["contract"].__setitem__("stochastic_entities", "tampered"),
        )
        rejected(
            "R-N13",
            "canonical_status changed",
            lambda rows: rows[0]["contract"].__setitem__("canonical_status", "tampered"),
        )
        rejected(
            "R-N14",
            "unapproved runtime list container",
            lambda rows: rows[0]["contract"].__setitem__(
                "reads", list(rows[0]["contract"]["reads"])
            ),
        )

        environment = {
            "python_implementation": platform.python_implementation(),
            "python_version": platform.python_version(),
            "python_version_full": sys.version,
            "numpy_version": numpy.__version__,
            "operating_platform": platform.platform(),
            "machine": platform.machine(),
            "processor": platform.processor(),
        }
        require(environment["python_implementation"] == "CPython", "runtime is not CPython")
        require(sys.version_info >= (3, 11), "runtime is older than CPython 3.11")

    after_hashes = {
        "launch_config": file_sha256(launch_path),
        "day0_state": file_sha256(state_path),
        "checkpoint": file_sha256(checkpoint_path),
    }
    require(after_hashes == before_hashes, "frozen official inputs changed during regression")
    require(len(negative_controls) == 14, "negative-control coverage")
    require(all(row["status"] == "PASS_REJECTED" for row in negative_controls), "negative control")

    report = {
        "schema": "EUROPE1890-DAY1-LAUNCH-RUNTIME-REPRESENTATION-REPAIR-REGRESSION-1",
        "artifact_id": "EUROPE1890-DAY1-LAUNCH-RUNTIME-REPRESENTATION-REPAIR-REGRESSION",
        "artifact_version": "1.0.2",
        "generated_on": GENERATED_ON,
        "status": "PASS_TARGETED_RUNTIME_REPRESENTATION_REPAIR_REGRESSION",
        "repair_scope": "V1_3_1_AUTHORITY_ADMISSION_RUNTIME_GRAPH_PLUS_PRESERVED_JSON_LIST_TO_RUNTIME_TUPLE_BRIDGE",
        "predecessor_launch_package_sha256": PREDECESSOR_PACKAGE_SHA256,
        "technical_failure_evidence_sha256": FAILURE_EVIDENCE_SHA256,
        "repair_authorization_sha256": REPAIR_AUTHORIZATION_SHA256,
        "launch_config_sha256": before_hashes["launch_config"],
        "hws_execution_id": launch["hws_execution_manifest"]["execution_id"],
        "environment": environment,
        "runtime_implementation_hashes": implementation_hashes,
        "runtime_implementation_hash_match_count": sum(
            row["runtime_hash_match"] for row in implementation_hashes
        ),
        "runtime_module_hash_match_count": sum(
            row["module_hash_match"] for row in implementation_hashes
        ),
        "bridge": bridge,
        "positive_checks": {
            "descriptor_count": 31,
            "all_descriptors_pass": True,
            "raw_list_tuple_mismatch_detected_and_classified": True,
            "canonical_json_byte_and_semantic_equivalence": True,
            "execution_id_unchanged": True,
            "stored_descriptors_not_replaced_wholesale": True,
        },
        "negative_control_count": len(negative_controls),
        "negative_control_rejected_count": sum(
            row["status"] == "PASS_REJECTED" for row in negative_controls
        ),
        "negative_controls": negative_controls,
        "official_boundary": {
            "state_time": state["time"],
            "actual_project_tick_count": 0,
            "actual_project_event_count": 0,
            "checkpoint_event_count": 0,
            "scheduler_constructed": False,
            "scheduler_invoked": False,
            "historical_events_generated": 0,
            "simulation_1891_plus": "NOT_STARTED",
            "canonical_freeze": "DISABLED",
        },
        "frozen_input_hashes_before": before_hashes,
        "frozen_input_hashes_after": after_hashes,
    }
    if not args.no_write:
        write_json(root / REPORT_FILE, report)
    print(
        {
            "status": report["status"],
            "descriptors": "31/31",
            "runtime_hashes": "31/31",
            "negative_controls": f"{len(negative_controls)}/{len(negative_controls)}",
            "actual_project_ticks": 0,
            "historical_events": 0,
        }
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
