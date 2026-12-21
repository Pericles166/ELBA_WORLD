#!/usr/bin/env python3
from __future__ import annotations

"""Rebind the byte-preserved official realization to candidate runtime v1.0.2.

This utility constructs no HWS Core or scheduler.  It changes only the launch
configuration, execution manifest/identity, and their hash-tree metadata.
The official seed, draw trace, state and prelaunch checkpoint are immutable
inputs and are hash-checked both before and after the rebind.
"""

import argparse
import copy
from pathlib import Path

from common import (
    ACCEPTANCE_SHA256,
    AUTHORITY_ADMISSION_AUTHORIZATION_SHA256,
    AUTHORIZATION_SHA256,
    CAPABILITY_MANIFEST_SHA256,
    CAPABILITY_SHA256,
    FROZEN_REALIZATION_SOURCE_CAPABILITY_SHA256,
    GENERATED_ON,
    GOVERNANCE_REVIEW_SHA256,
    HWS_SHA256,
    PRELAUNCH_RNG_SCHEMA,
    SEED_DIGEST,
    TECHNICAL_FAILURE_002_REVIEW_SHA256,
    actual_federates,
    adapter_descriptors,
    canonical_hash,
    extracted_baseline,
    file_sha256,
    imported_hws,
    load_json,
    package_root,
    write_json,
)


LAUNCH_FILE = "launch/EUROPE1890_DAY1_LAUNCH_CONFIG.json"
TREE_FILE = "realization/EUROPE1890_REALIZATION_INPUT_HASH_TREE.json"
IDENTITY_FILE = "realization/EUROPE1890_EXECUTION_IDENTITY.json"
FROZEN_FILES = {
    "checkpoint/EUROPE1890_PRELAUNCH_CHECKPOINT.json": "f60269a7a3ab045e9b28fb5cd0ea3ae1cdb4ab95ddc829b7effb53deb38204c0",
    "realization/EUROPE1890_ACTUAL_REALIZATION_SEED.json": "ce75955b65d265332ae0b52f87fd1213b04113e9bd6d48a4baebe3a585cdb662",
    "realization/EUROPE1890_ACTUAL_REALIZATION_DRAW_TRACE.json": "db67105ed8aea0f7e2eb356675224c83150a745d4026f4c675ba3432ddbe6185",
    "realization/EUROPE1890_DAY0_ACTUAL_REALIZATION.json": "7516a2079050c2e5044c00bf2afc9209f162bea9cf28e07233d2632de5340ecd",
    "realization/EUROPE1890_DAY0_ACTUAL_REALIZATION_OVERLAY.json": "cb11cf30a666a116867b2a5b92db9f5b48a22a67ad8d2eaa12d6abfb67a2875d",
    "realization/DAY0_ACTUAL_REALIZATION_POLICY_PRECOMMIT.json": "97c67293ffa8ceeca76ae60db24f8f31541dcf5cedbbe6ad040c84ce6fd97fe0",
    "realization/DAY0_ACTUAL_REALIZATION_CLASSIFICATION.json": "9822afe148d4a95b8aa44c3037f462081b269b05a1c268716aa37af904989c38",
}


def assert_frozen(root: Path) -> dict[str, str]:
    observed = {relative: file_sha256(root / relative) for relative in FROZEN_FILES}
    mismatches = [
        relative
        for relative, expected in FROZEN_FILES.items()
        if observed[relative] != expected
    ]
    if mismatches:
        raise ValueError(
            "frozen realization/checkpoint byte change required: "
            + ", ".join(mismatches)
        )
    checkpoint = load_json(root / "checkpoint/EUROPE1890_PRELAUNCH_CHECKPOINT.json")
    state = load_json(root / "realization/EUROPE1890_DAY0_ACTUAL_REALIZATION.json")
    if (
        state.get("time") != "1890-12-31T23:59:59"
        or state.get("runtime", {}).get("month_index") != 0
        or state.get("runtime", {}).get("event_sequence") != 0
        or state.get("runtime", {}).get("actual_project_tick_count") != 0
        or checkpoint.get("events") != []
        or checkpoint.get("contributions") != []
    ):
        raise ValueError("official Day-0 boundary is not the sealed 0-tick state")
    return observed


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=package_root())
    args = parser.parse_args()
    root = args.root.resolve()
    before = assert_frozen(root)
    launch_path = root / LAUNCH_FILE
    prior_launch = load_json(launch_path)

    with extracted_baseline(root) as paths, imported_hws(paths):
        from hws32.identity import build_execution_manifest, validate_execution_manifest

        federates = actual_federates()
        adapters = adapter_descriptors(paths["capability"])
        realization_manifest = copy.deepcopy(prior_launch["realization_manifest"])
        execution_manifest = build_execution_manifest(
            realization_manifest,
            fidelity="DETAILED",
            federates=federates,
            adapters=adapters,
            numerical_settings=copy.deepcopy(
                prior_launch["hws_execution_manifest"]["numerical_settings"]
            ),
            environment=copy.deepcopy(
                prior_launch["hws_execution_manifest"]["environment"]
            ),
        )
        validate_execution_manifest(execution_manifest, realization_manifest)

    launch = copy.deepcopy(prior_launch)
    launch["artifact_version"] = "1.0.2"
    launch["generated_on"] = GENERATED_ON
    launch["status"] = "CANDIDATE_READY_BUT_NOT_AUTHORIZED"
    launch["hws_execution_manifest"] = execution_manifest
    launch["required_external_authority"]["must_bind_execution_id"] = (
        execution_manifest["execution_id"]
    )
    launch["required_external_authority"]["currently_present"] = False
    launch["launch_authorization"] = "NOT_GRANTED"
    launch["self_grant_permitted"] = False
    launch["actual_project_tick_count"] = 0
    launch["actual_project_event_count"] = 0
    launch["canonical_freeze"] = "DISABLED"
    launch["candidate_binding"] = {
        "capability_pack_v1_3_1_sha256": CAPABILITY_SHA256,
        "frozen_realization_source_capability_v1_3_0_sha256": FROZEN_REALIZATION_SOURCE_CAPABILITY_SHA256,
        "authority_admission_authorization_sha256": AUTHORITY_ADMISSION_AUTHORIZATION_SHA256,
        "technical_failure_002_review_sha256": TECHNICAL_FAILURE_002_REVIEW_SHA256,
        "campaign_qualified_v1_3_1": False,
        "day1_authorized": False,
    }
    write_json(launch_path, launch)
    launch_sha = file_sha256(launch_path)

    prior_tree = load_json(root / TREE_FILE)
    tree = copy.deepcopy(prior_tree)
    tree["artifact_version"] = "1.0.2"
    tree["generated_on"] = GENERATED_ON
    qualified = tree["leaves"]["qualified_baseline"]
    qualified["capability_pack_sha256"] = CAPABILITY_SHA256
    qualified["capability_manifest_sha256"] = CAPABILITY_MANIFEST_SHA256
    qualified["frozen_realization_source_capability_pack_sha256"] = (
        FROZEN_REALIZATION_SOURCE_CAPABILITY_SHA256
    )
    authority = tree["leaves"]["project_authority"]
    authority["campaign_qualification_acceptance_sha256"] = ACCEPTANCE_SHA256
    authority["day0_preparation_authorization_sha256"] = AUTHORIZATION_SHA256
    authority["governance_review_sha256"] = GOVERNANCE_REVIEW_SHA256
    authority["authority_admission_hardening_authorization_sha256"] = (
        AUTHORITY_ADMISSION_AUTHORIZATION_SHA256
    )
    authority["technical_failure_002_main_governance_review_sha256"] = (
        TECHNICAL_FAILURE_002_REVIEW_SHA256
    )
    tree["leaves"]["launch"]["launch_configuration_sha256"] = launch_sha
    tree["leaves"]["adapters"] = adapters
    tree["root_sha256"] = canonical_hash(tree["leaves"])
    write_json(root / TREE_FILE, tree)

    identity = {
        "schema": "EUROPE1890-EXECUTION-IDENTITY-1",
        "artifact_id": "EUROPE1890-EXECUTION-IDENTITY",
        "artifact_version": "1.0.2",
        "generated_on": GENERATED_ON,
        "status": "CANDIDATE_PRELAUNCH_IDENTITY_PENDING_MAIN_GOVERNANCE",
        "hws_scenario_id": launch["scenario_manifest"]["scenario_id"],
        "hws_realization_id": realization_manifest["realization_id"],
        "hws_execution_id": execution_manifest["execution_id"],
        "input_hash_tree_root_sha256": tree["root_sha256"],
        "input_hash_tree_artifact_sha256": file_sha256(root / TREE_FILE),
        "hws_3_5_0_release_sha256": HWS_SHA256,
        "capability_pack_v1_3_1_sha256": CAPABILITY_SHA256,
        "frozen_realization_source_capability_v1_3_0_sha256": FROZEN_REALIZATION_SOURCE_CAPABILITY_SHA256,
        "campaign_qualification_acceptance_sha256": ACCEPTANCE_SHA256,
        "day0_preparation_authorization_sha256": AUTHORIZATION_SHA256,
        "authority_admission_hardening_authorization_sha256": AUTHORITY_ADMISSION_AUTHORIZATION_SHA256,
        "technical_failure_002_main_governance_review_sha256": TECHNICAL_FAILURE_002_REVIEW_SHA256,
        "realization_policy_precommit_sha256": file_sha256(
            root / "realization/DAY0_ACTUAL_REALIZATION_POLICY_PRECOMMIT.json"
        ),
        "authoritative_realization_seed_sha256": SEED_DIGEST,
        "realized_overlay_sha256": file_sha256(
            root / "realization/EUROPE1890_DAY0_ACTUAL_REALIZATION_OVERLAY.json"
        ),
        "day0_actor_perception_state_sha256": prior_tree["leaves"]["realization"][
            "day0_actor_perception_semantic_sha256"
        ],
        "launch_configuration_sha256": launch_sha,
        "campaign_adapters": adapters,
        "prelaunch_rng_address_schema": PRELAUNCH_RNG_SCHEMA,
        "future_rng_address_schema": realization_manifest["stochastic_root"][
            "address_schema"
        ],
        "mutable_local_path_bound": False,
        "wall_clock_bound": False,
        "account_or_hostname_bound": False,
        "campaign_qualified_v1_3_1": False,
        "day1_launch_authorized": False,
    }
    identity["execution_identity_sha256"] = canonical_hash(identity)
    write_json(root / IDENTITY_FILE, identity)

    after = assert_frozen(root)
    if after != before:
        raise ValueError("frozen realization bytes changed during execution rebind")
    if execution_manifest["execution_id"] == prior_launch["hws_execution_manifest"]["execution_id"]:
        raise ValueError("changed executable graph retained the predecessor Execution ID")
    print(
        {
            "status": "PASS_ZERO_TICK_EXECUTION_REBIND",
            "old_execution_id": prior_launch["hws_execution_manifest"]["execution_id"],
            "new_execution_id": execution_manifest["execution_id"],
            "execution_identity_sha256": identity["execution_identity_sha256"],
            "frozen_files_byte_identical": f"{len(before)}/{len(before)}",
            "official_ticks": 0,
        }
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
