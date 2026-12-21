#!/usr/bin/env python3
from __future__ import annotations

"""Materialize the one governance-precommitted Europe-1890 Day-0 realization.

This program deliberately contains no scheduler/core construction or run call.
It may assemble, sample Day-0 configuration, identify, serialize, and checkpoint
the frozen initial instance only.
"""

import argparse
import copy
from pathlib import Path
from typing import Any

from common import (
    ACCEPTANCE_SHA256,
    AUTHORIZATION_SHA256,
    CAPABILITY_ARCHIVE,
    CAPABILITY_MANIFEST,
    CAPABILITY_SHA256,
    DAY0_TIME,
    DAY1_BOUNDARY,
    GENERATED_ON,
    GOVERNANCE_REVIEW_SHA256,
    HWS_SHA256,
    PACKAGE_VERSION,
    PRELAUNCH_RNG_SCHEMA,
    REALIZATION_SEMANTICS_VERSION,
    SEED_DIGEST,
    SEED_INTEGER,
    SEED_MATERIAL,
    actual_federates,
    adapter_descriptors,
    apply_campaign_overlay,
    assert_day0_boundary,
    canonical_hash,
    extracted_baseline,
    file_sha256,
    imported_hws,
    load_json,
    package_root,
    semantic_uniform,
    triangular_quantile,
    verify_seed_authority,
    weighted_choice,
    write_json,
)


PRECOMMIT = "realization/DAY0_ACTUAL_REALIZATION_POLICY_PRECOMMIT.json"
PRECOMMIT_SUM = "realization/DAY0_ACTUAL_REALIZATION_POLICY_PRECOMMIT.sha256"
CLASSIFICATION = "realization/DAY0_ACTUAL_REALIZATION_CLASSIFICATION.json"
SEED_FILE = "realization/EUROPE1890_ACTUAL_REALIZATION_SEED.json"
TRACE_FILE = "realization/EUROPE1890_ACTUAL_REALIZATION_DRAW_TRACE.json"
OVERLAY_FILE = "realization/EUROPE1890_DAY0_ACTUAL_REALIZATION_OVERLAY.json"
STATE_FILE = "realization/EUROPE1890_DAY0_ACTUAL_REALIZATION.json"
HASH_TREE_FILE = "realization/EUROPE1890_REALIZATION_INPUT_HASH_TREE.json"
IDENTITY_FILE = "realization/EUROPE1890_EXECUTION_IDENTITY.json"
LAUNCH_FILE = "launch/EUROPE1890_DAY1_LAUNCH_CONFIG.json"
CHECKPOINT_FILE = "checkpoint/EUROPE1890_PRELAUNCH_CHECKPOINT.json"
ATTESTATION_FILE = "audit/EUROPE1890_NO_FUTURE_PEEK_ATTESTATION.json"


def _qualified_paths(capability: Path) -> dict[str, Path]:
    return {
        "base_state": capability / "initialization/DAY0_HWS35_STATIC_STATE.json",
        "dynamic_overlay": capability
        / "initialization/DAY0_HWS35_DYNAMIC_QUALIFICATION_OVERLAY_v1.3.0.json",
        "parameters": capability
        / "qualification/HWS35_EUROPE1890_PARAMETER_QUALIFICATION.json",
        "model_forms": capability
        / "qualification/HWS35_EUROPE1890_MODEL_FORM_QUALIFICATION.json",
        "agency": capability
        / "qualification/EUROPE1890_HWS35_AGENCY_PARAMETERIZATION_v1.3.json",
        "perceptions": capability
        / "qualification/EUROPE1890_DAY0_ACTOR_PERCEPTION_STATE.json",
        "canon": capability / "canon/FOUNDATIONAL_CANON.json",
        "day0_authority": capability / "canon/DAY0_AUTHORITY.json",
        "runtime_binding": capability
        / "mappings/EUROPE1890_HWS35_COMPOSITE_RUNTIME_BINDING.json",
        "adapter_source": capability / "adapters/europe1890_hws35_dynamic.py",
    }


def _precommit_sha(root: Path) -> str:
    checksum_line = (root / PRECOMMIT_SUM).read_text(encoding="utf-8").strip()
    fields = checksum_line.split()
    if len(fields) != 2 or fields[1] != Path(PRECOMMIT).name:
        raise ValueError("malformed policy-precommit detached checksum")
    actual = file_sha256(root / PRECOMMIT)
    if fields[0] != actual:
        raise ValueError("policy-precommit hash changed after freeze")
    policy = load_json(root / PRECOMMIT)
    if policy.get("status") != "FROZEN_PRECOMMIT_BEFORE_REALIZATION_MATERIALIZATION":
        raise ValueError("policy-precommit is not frozen")
    if policy.get("authoritative_seed", {}).get("sha256") != SEED_DIGEST:
        raise ValueError("policy-precommit seed differs from authority")
    if policy.get("materialization_state") != "NOT_STARTED_AT_PRECOMMIT":
        raise ValueError("policy-precommit was retroactively modified")
    return actual


def _parameter_draws(parameterq: dict[str, Any]) -> tuple[dict[str, float], list[dict]]:
    membership: dict[str, dict] = {}
    group_latents: dict[str, tuple[float, str, dict]] = {}
    records: list[dict] = []
    for group in sorted(parameterq["correlation_groups"], key=lambda row: row["group_id"]):
        group_id = group["group_id"]
        q, digest, address = semantic_uniform("PARAMETER_GROUP_LATENT", group_id)
        group_latents[group_id] = (q, digest, address)
        records.append(
            {
                "record_type": "GROUP_LATENT",
                "group_id": group_id,
                "constraint": group["constraint"],
                "address": address,
                "digest_sha256": digest,
                "uniform_quantile": q,
                "future_outcome_consulted": False,
            }
        )
        for parameter_id in group["parameters"]:
            if parameter_id in membership:
                raise ValueError(f"parameter belongs to multiple groups: {parameter_id}")
            membership[parameter_id] = group

    values: dict[str, float] = {}
    parameter_records: dict[str, dict] = {}
    for parameter in sorted(parameterq["parameters"], key=lambda row: row["parameter_id"]):
        parameter_id = parameter["parameter_id"]
        distribution = parameter["qualified_distribution"]
        if distribution.get("family") != "triangular":
            raise ValueError(f"unsupported qualified distribution: {parameter_id}")
        group = membership.get(parameter_id)
        if group:
            q, digest, address = group_latents[group["group_id"]]
            address_source = {
                "kind": "SHARED_DECLARED_GROUP_LATENT",
                "group_id": group["group_id"],
                "constraint": group["constraint"],
            }
        else:
            q, digest, address = semantic_uniform("PARAMETER", parameter_id)
            address_source = {"kind": "PARAMETER_LOCAL"}
        value = triangular_quantile(distribution, q)
        values[parameter_id] = value
        parameter_records[parameter_id] = {
            "record_type": "PARAMETER_DRAW",
            "parameter_id": parameter_id,
            "classification": "DRAW_ONCE_GLOBAL_LATENT",
            "qualified_distribution": distribution,
            "address_source": address_source,
            "address": address,
            "digest_sha256": digest,
            "uniform_quantile": q,
            "raw_drawn_value": value,
            "realized_value": value,
            "constraint_repair": None,
            "future_outcome_consulted": False,
        }

    threshold_ids = {
        "deescalation": "conflict.deescalation_threshold",
        "crisis": "conflict.crisis_threshold",
        "war": "conflict.war_threshold",
    }
    before = {name: values[parameter_id] for name, parameter_id in threshold_ids.items()}
    values[threshold_ids["deescalation"]] = min(
        values[threshold_ids["deescalation"]], values[threshold_ids["crisis"]] - 0.05
    )
    values[threshold_ids["war"]] = max(
        values[threshold_ids["war"]], values[threshold_ids["crisis"]] + 0.05
    )
    after = {name: values[parameter_id] for name, parameter_id in threshold_ids.items()}
    if not (after["deescalation"] <= after["crisis"] - 0.05):
        raise ValueError("deescalation/crisis ordering repair failed")
    if not (after["war"] >= after["crisis"] + 0.05):
        raise ValueError("crisis/war ordering repair failed")
    for name, parameter_id in threshold_ids.items():
        parameter_records[parameter_id]["realized_value"] = values[parameter_id]
        parameter_records[parameter_id]["constraint_repair"] = {
            "rule": "PRECOMMITTED_CONFLICT_MARGIN_0_05",
            "before": before,
            "after": after,
            "changed": before[name] != after[name],
        }
    records.extend(parameter_records[key] for key in sorted(parameter_records))
    if len(values) != 77:
        raise ValueError(f"qualified parameter coverage mismatch: {len(values)}")
    return dict(sorted(values.items())), records


def _model_form_draws(modelq: dict[str, Any]) -> tuple[dict[str, str], list[dict]]:
    values: dict[str, str] = {}
    records = []
    for domain in sorted(modelq["domains"], key=lambda row: row["domain"]):
        domain_id = domain["domain"]
        q, digest, address = semantic_uniform("MODEL_FORM", domain_id)
        selected, intervals = weighted_choice(domain["retained_forms"], q)
        values[domain_id] = selected
        records.append(
            {
                "record_type": "MODEL_FORM_SELECTION",
                "domain": domain_id,
                "classification": "DRAW_ONCE_MODEL_FORM_SELECTION",
                "selection_semantics": domain["selection_semantics"],
                "qualified_forms": intervals,
                "address": address,
                "digest_sha256": digest,
                "uniform_quantile": q,
                "selected_form": selected,
                "future_outcome_consulted": False,
            }
        )
    if len(values) != 10:
        raise ValueError(f"qualified model-form coverage mismatch: {len(values)}")
    return dict(sorted(values.items())), records


def _actor_draws(state: dict[str, Any], agencyq: dict[str, Any]) -> tuple[dict, list[dict]]:
    overlay: dict[str, dict[str, float]] = {}
    records = []
    for actor in sorted(agencyq["actors"], key=lambda row: row["actor_id"]):
        actor_id = actor["actor_id"]
        if actor_id not in state["actors"]:
            raise ValueError(f"qualified actor missing from assembled state: {actor_id}")
        realized = {}
        uncertainties = actor["qualified_fields"]["behavior_parameter_uncertainty"]
        for field, distribution in sorted(uncertainties.items()):
            if distribution.get("family") != "triangular":
                raise ValueError(f"unsupported actor distribution: {actor_id}/{field}")
            q, digest, address = semantic_uniform("ACTOR_RESIDUAL", actor_id, field)
            value = triangular_quantile(distribution, q)
            realized[field] = value
            state["actors"][actor_id][field] = value
            records.append(
                {
                    "record_type": "ACTOR_RESIDUAL_DRAW",
                    "actor_id": actor_id,
                    "field": field,
                    "classification": "DRAW_ONCE_ACTOR_RESIDUAL",
                    "qualified_distribution": distribution,
                    "qualified_modal_value": actor["qualified_fields"][field],
                    "address": address,
                    "digest_sha256": digest,
                    "uniform_quantile": q,
                    "realized_value": value,
                    "future_outcome_consulted": False,
                }
            )
        overlay[actor_id] = dict(sorted(realized.items()))
    if len(records) != 585 or len(overlay) != 195:
        raise ValueError(
            f"qualified actor realization coverage mismatch: {len(overlay)}/{len(records)}"
        )
    return dict(sorted(overlay.items())), records


def _perception_projection(state: dict[str, Any]) -> dict[str, Any]:
    return {
        actor_id: copy.deepcopy(actor["day0_epistemic_binding"])
        for actor_id, actor in sorted(state["actors"].items())
        if "day0_epistemic_binding" in actor
    }


def _foundational_hashes(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    result = []
    for row in manifest["files"]:
        path = row["path"]
        if (
            "FOUNDATIONAL_CANON" in path
            or path.endswith("DAY0_AUTHORITY.json")
            or path.endswith("AUTHORIAL_WORLD_STRUCTURE_RESOLUTION_1890_v1.0.md")
        ):
            result.append({"path": path, "bytes": row["bytes"], "sha256": row["sha256"]})
    return sorted(result, key=lambda row: row["path"])


def main() -> int:
    if PACKAGE_VERSION == "1.0.2":
        raise RuntimeError(
            "v1.0.2 preserves the sealed official realization byte-for-byte; "
            "rematerialization is prohibited. Use the zero-tick execution rebind only."
        )
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=package_root())
    args = parser.parse_args()
    root = args.root.resolve()
    verify_seed_authority()
    precommit_sha = _precommit_sha(root)
    classification = load_json(root / CLASSIFICATION)
    if classification.get("blocked_count") != 0:
        raise ValueError("classification contains blocked items")

    with extracted_baseline(root) as paths, imported_hws(paths):
        capability = paths["capability"]
        qualified = _qualified_paths(capability)
        manifest = load_json(root / "baseline" / CAPABILITY_MANIFEST)
        parameterq = load_json(qualified["parameters"])
        modelq = load_json(qualified["model_forms"])
        agencyq = load_json(qualified["agency"])
        state, campaign_overlay = apply_campaign_overlay(capability)
        assert_day0_boundary(state)
        base_state_sha = file_sha256(qualified["base_state"])
        base_perception = _perception_projection(state)
        perception_sha_before = canonical_hash(base_perception)

        parameters, parameter_trace = _parameter_draws(parameterq)
        model_forms, model_trace = _model_form_draws(modelq)
        actor_overlay, actor_trace = _actor_draws(state, agencyq)
        perception_sha_after = canonical_hash(_perception_projection(state))
        if perception_sha_after != perception_sha_before:
            raise ValueError("actor-local Day-0 perception state changed during realization")

        realized_overlay = {
            "schema": "EUROPE1890-DAY0-ACTUAL-REALIZATION-OVERLAY-1",
            "artifact_id": "EUROPE1890-DAY0-ACTUAL-REALIZATION-OVERLAY",
            "artifact_version": "1.0.0",
            "generated_on": GENERATED_ON,
            "status": "MATERIALIZED_AT_FROZEN_DAY0",
            "base_day0_hard_state": {
                "path": "initialization/DAY0_HWS35_STATIC_STATE.json",
                "sha256": base_state_sha,
                "modified": False,
            },
            "qualified_campaign_overlay_sha256": file_sha256(qualified["dynamic_overlay"]),
            "parameter_draw": parameters,
            "model_forms": model_forms,
            "actor_residual_overlay": actor_overlay,
            "actor_residual_count": len(actor_trace),
            "actor_count": len(actor_overlay),
            "day0_actor_perception_state_sha256_before": perception_sha_before,
            "day0_actor_perception_state_sha256_after": perception_sha_after,
            "perception_state_changed": False,
            "runtime_future_processes_predrawn": False,
            "actual_project_tick_count": 0,
            "post_day0_outcomes_consulted": False,
        }
        write_json(root / OVERLAY_FILE, realized_overlay)
        overlay_sha = file_sha256(root / OVERLAY_FILE)

        from hws32.audit import validate_state
        from hws32.checkpoint import read_checkpoint, write_checkpoint
        from hws32.identity import (
            assert_lifted_state_matches_manifest,
            build_execution_manifest,
            build_realization_manifest,
            build_scenario_manifest,
            lift_realization_manifest,
            validate_execution_manifest,
            validate_realization_manifest,
            validate_scenario_manifest,
        )
        from hws32.processes import process_registry_document

        datasets = [
            {"id": "EUROPE1890_CAPABILITY_PACK_V1_3_0", "sha256": CAPABILITY_SHA256},
            {"id": "EUROPE1890_QUALIFIED_DAY0_HARD_STATE", "sha256": base_state_sha},
            {
                "id": "EUROPE1890_DAY0_ACTOR_PERCEPTION_STATE",
                "sha256": file_sha256(qualified["perceptions"]),
            },
        ]
        scenario = build_scenario_manifest(
            state,
            months=1,
            datasets=datasets,
            boundary={
                "calendar_step": "month",
                "world_scope": "EUROPE1890_DECLARED_STATE",
                "frozen_prelaunch_time": DAY0_TIME,
                "first_prohibited_without_separate_authorization": DAY1_BOUNDARY,
                "planned_launch_batch_months": 1,
                "launch_authorization": "NOT_GRANTED",
            },
        )
        policy_descriptors = [
            {"id": "DAY0_ACTUAL_REALIZATION_POLICY_PRECOMMIT", "sha256": precommit_sha},
            {
                "id": "DAY0_ACTUAL_REALIZATION_CLASSIFICATION",
                "sha256": file_sha256(root / CLASSIFICATION),
            },
            {"id": "CAMPAIGN_QUALIFICATION_ACCEPTANCE", "sha256": ACCEPTANCE_SHA256},
        ]
        realization_manifest = build_realization_manifest(
            state,
            scenario,
            master_seed=SEED_INTEGER,
            sample_index=0,
            parameter_overrides=parameters,
            model_form_overrides=model_forms,
            exogenous_inputs=adapter_descriptors(capability),
            policy_descriptors=policy_descriptors,
        )
        validate_scenario_manifest(scenario)
        validate_realization_manifest(realization_manifest)
        state = lift_realization_manifest(state, realization_manifest)
        state["provenance"]["actual_realization_overlay_sha256"] = overlay_sha
        state["provenance"]["actual_realization_seed_sha256"] = SEED_DIGEST
        state["provenance"]["realization_policy_precommit_sha256"] = precommit_sha
        state["provenance"]["campaign_qualification_acceptance_sha256"] = ACCEPTANCE_SHA256
        state["runtime"]["actual_project_tick_count"] = 0
        state["runtime"]["launch_authorization"] = "NOT_GRANTED"
        state["runtime"]["canonical_freeze"] = "DISABLED"
        state["runtime"]["post_day0_outcomes_consulted"] = False
        assert_day0_boundary(state)
        assert_lifted_state_matches_manifest(state, realization_manifest)
        state_errors = validate_state(state)
        if state_errors:
            raise ValueError("materialized Day-0 state validation failed: " + "; ".join(state_errors[:8]))

        federates = actual_federates()
        execution_manifest = build_execution_manifest(
            realization_manifest,
            fidelity="DETAILED",
            federates=federates,
            adapters=adapter_descriptors(capability),
            numerical_settings={
                "time_step": "1 month",
                "float_semantics": "IEEE-754 binary64",
                "prelaunch_actual_ticks_executed": 0,
            },
            environment={
                "profile": "PORTABLE_FROZEN_SEMANTICS",
                "mutable_host_identity_bound": False,
                "wall_clock_identity_bound": False,
                "required_runtime": "CPython 3.11+ with NumPy and frozen HWS 3.5.0 source",
            },
        )
        validate_execution_manifest(execution_manifest, realization_manifest)

        launch_config = {
            "schema": "EUROPE1890-DAY1-LAUNCH-CONFIG-1",
            "artifact_id": "EUROPE1890-DAY1-LAUNCH-CONFIG",
            "artifact_version": "1.0.0",
            "generated_on": GENERATED_ON,
            "status": "READY_BUT_NOT_AUTHORIZED",
            "execution_mode": "HWS_3_5_0_DETAILED",
            "scenario_manifest": scenario,
            "realization_manifest": realization_manifest,
            "hws_execution_manifest": execution_manifest,
            "initial_state_path": STATE_FILE,
            "checkpoint_path": CHECKPOINT_FILE,
            "planned_launch_batch_months": 1,
            "launch_entrypoint": "tools/prelaunch/launch_actual_realization.py",
            "required_external_authority": {
                "decision": "DAY-1 LAUNCH AUTHORIZED",
                "authority": "PROJECT_AUTHOR_OR_MAIN_GOVERNANCE_AS_DELEGATED",
                "must_bind_execution_id": execution_manifest["execution_id"],
                "currently_present": False,
            },
            "launch_authorization": "NOT_GRANTED",
            "self_grant_permitted": False,
            "actual_project_tick_count": 0,
            "actual_project_event_count": 0,
            "canonical_freeze": "DISABLED",
        }
        write_json(root / LAUNCH_FILE, launch_config)
        launch_sha = file_sha256(root / LAUNCH_FILE)

        foundational = _foundational_hashes(manifest)
        input_tree = {
            "schema": "EUROPE1890-REALIZATION-INPUT-HASH-TREE-1",
            "artifact_id": "EUROPE1890-REALIZATION-INPUT-HASH-TREE",
            "artifact_version": "1.0.0",
            "generated_on": GENERATED_ON,
            "leaves": {
                "engine": {"hws_3_5_0_release_sha256": HWS_SHA256},
                "qualified_baseline": {
                    "capability_pack_sha256": CAPABILITY_SHA256,
                    "capability_manifest_sha256": file_sha256(root / "baseline" / CAPABILITY_MANIFEST),
                    "day0_hard_state_sha256": base_state_sha,
                    "foundational_and_day0_authority": foundational,
                },
                "project_authority": {
                    "campaign_qualification_acceptance_sha256": ACCEPTANCE_SHA256,
                    "day0_preparation_authorization_sha256": AUTHORIZATION_SHA256,
                    "governance_review_sha256": GOVERNANCE_REVIEW_SHA256,
                },
                "precommit": {
                    "policy_sha256": precommit_sha,
                    "classification_sha256": file_sha256(root / CLASSIFICATION),
                },
                "realization": {
                    "authoritative_seed_sha256": SEED_DIGEST,
                    "realized_overlay_sha256": overlay_sha,
                    "day0_actor_perception_semantic_sha256": perception_sha_after,
                },
                "launch": {"launch_configuration_sha256": launch_sha},
                "adapters": adapter_descriptors(capability),
                "rng_contract": {
                    "prelaunch_address_schema": PRELAUNCH_RNG_SCHEMA,
                    "future_hws_address_schema": realization_manifest["stochastic_root"]["address_schema"],
                    "process_registry_sha256": realization_manifest["stochastic_root"]["process_registry_sha256"],
                },
            },
        }
        input_tree["root_sha256"] = canonical_hash(input_tree["leaves"])
        write_json(root / HASH_TREE_FILE, input_tree)

        identity_payload = {
            "schema": "EUROPE1890-EXECUTION-IDENTITY-1",
            "artifact_id": "EUROPE1890-EXECUTION-IDENTITY",
            "artifact_version": "1.0.0",
            "generated_on": GENERATED_ON,
            "status": "FROZEN_PRELAUNCH_IDENTITY",
            "hws_scenario_id": scenario["scenario_id"],
            "hws_realization_id": realization_manifest["realization_id"],
            "hws_execution_id": execution_manifest["execution_id"],
            "input_hash_tree_root_sha256": input_tree["root_sha256"],
            "input_hash_tree_artifact_sha256": file_sha256(root / HASH_TREE_FILE),
            "hws_3_5_0_release_sha256": HWS_SHA256,
            "capability_pack_v1_3_0_sha256": CAPABILITY_SHA256,
            "campaign_qualification_acceptance_sha256": ACCEPTANCE_SHA256,
            "day0_preparation_authorization_sha256": AUTHORIZATION_SHA256,
            "realization_policy_precommit_sha256": precommit_sha,
            "authoritative_realization_seed_sha256": SEED_DIGEST,
            "realized_overlay_sha256": overlay_sha,
            "day0_actor_perception_state_sha256": perception_sha_after,
            "launch_configuration_sha256": launch_sha,
            "campaign_adapters": adapter_descriptors(capability),
            "prelaunch_rng_address_schema": PRELAUNCH_RNG_SCHEMA,
            "future_rng_address_schema": realization_manifest["stochastic_root"]["address_schema"],
            "mutable_local_path_bound": False,
            "wall_clock_bound": False,
            "account_or_hostname_bound": False,
        }
        identity_payload["execution_identity_sha256"] = canonical_hash(
            {key: value for key, value in identity_payload.items() if key != "execution_identity_sha256"}
        )
        write_json(root / IDENTITY_FILE, identity_payload)

        seed_artifact = {
            "schema": "EUROPE1890-ACTUAL-REALIZATION-SEED-1",
            "artifact_id": "EUROPE1890-ACTUAL-REALIZATION-SEED",
            "artifact_version": "1.0.0",
            "generated_on": GENERATED_ON,
            "status": "AUTHORITATIVE_ACTUAL_PROJECT_REALIZATION_SEED",
            "utf8_material": SEED_MATERIAL,
            "sha256": SEED_DIGEST,
            "integer_rule": "FULL_256_BIT_BIG_ENDIAN_INTEGER",
            "integer_decimal": str(SEED_INTEGER),
            "integer_hex": SEED_DIGEST,
            "truncated": False,
            "sample_index": 0,
            "prelaunch_address_schema": PRELAUNCH_RNG_SCHEMA,
            "future_runtime_address_schema": realization_manifest["stochastic_root"]["address_schema"],
            "seed_or_parameter_shopping": False,
            "post_day0_outcomes_consulted": False,
        }
        write_json(root / SEED_FILE, seed_artifact)

        trace_records = parameter_trace + model_trace + actor_trace
        trace = {
            "schema": "EUROPE1890-ACTUAL-REALIZATION-DRAW-TRACE-1",
            "artifact_id": "EUROPE1890-ACTUAL-REALIZATION-DRAW-TRACE",
            "artifact_version": "1.0.0",
            "generated_on": GENERATED_ON,
            "status": "COMPLETE_PRECOMMITTED_DAY0_DRAWS_ONLY",
            "authoritative_seed_sha256": SEED_DIGEST,
            "policy_precommit_sha256": precommit_sha,
            "address_schema": PRELAUNCH_RNG_SCHEMA,
            "group_latent_count": sum(r["record_type"] == "GROUP_LATENT" for r in trace_records),
            "parameter_draw_count": sum(r["record_type"] == "PARAMETER_DRAW" for r in trace_records),
            "model_form_selection_count": sum(r["record_type"] == "MODEL_FORM_SELECTION" for r in trace_records),
            "actor_residual_draw_count": sum(r["record_type"] == "ACTOR_RESIDUAL_DRAW" for r in trace_records),
            "future_runtime_draw_count": 0,
            "records": trace_records,
            "post_day0_outcomes_consulted": False,
        }
        trace["trace_sha256"] = canonical_hash(trace["records"])
        write_json(root / TRACE_FILE, trace)

        write_json(root / STATE_FILE, state)
        state_file_sha = file_sha256(root / STATE_FILE)
        checkpoint_path = root / CHECKPOINT_FILE
        checkpoint_sha = write_checkpoint(
            state,
            [],
            [],
            checkpoint_path,
            master_seed=SEED_INTEGER,
            genesis_state=state,
        )
        restored = read_checkpoint(checkpoint_path)
        if restored["state"] != state or restored["events"] or restored["contributions"]:
            raise ValueError("native checkpoint did not restore identical frozen Day-0 state")

        attestation = {
            "schema": "EUROPE1890-NO-FUTURE-PEEK-ATTESTATION-1",
            "artifact_id": "EUROPE1890-NO-FUTURE-PEEK-ATTESTATION",
            "artifact_version": "1.0.0",
            "generated_on": GENERATED_ON,
            "status": "ATTESTED_NO_FUTURE_PEEK",
            "actual_project_state_time": state["time"],
            "actual_project_tick_count": 0,
            "actual_project_event_count": 0,
            "events_at_or_after_1891_01_01": 0,
            "future_runtime_draw_count": 0,
            "official_candidate_seed_count": 1,
            "selected_seed_sha256": SEED_DIGEST,
            "seed_shopping": False,
            "parameter_shopping": False,
            "model_form_shopping": False,
            "post_day0_outcome_inspection": False,
            "scheduler_invoked_on_actual_project_state": False,
            "checkpoint_restore_only": True,
            "canonical_freeze": "DISABLED",
            "launch_authorization": "NOT_GRANTED",
            "authority_boundary_sha256": AUTHORIZATION_SHA256,
        }
        write_json(root / ATTESTATION_FILE, attestation)

        process_registry = process_registry_document()
        result = {
            "status": "DAY0_ACTUAL_REALIZATION_MATERIALIZED",
            "parameters": len(parameters),
            "model_forms": len(model_forms),
            "actor_residuals": len(actor_trace),
            "future_processes_predrawn": 0,
            "registered_future_processes": len(process_registry["processes"]),
            "state_sha256": state_file_sha,
            "checkpoint_sha256": checkpoint_sha,
            "hws_execution_id": execution_manifest["execution_id"],
            "execution_identity_sha256": identity_payload["execution_identity_sha256"],
            "actual_project_ticks": 0,
            "launch_authorization": "NOT_GRANTED",
        }
        print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
