#!/usr/bin/env python3
from __future__ import annotations

"""Classify all material uncertainty and freeze the no-peek realization policy.

This program does not materialize any official realization draw.
"""

import argparse
import hashlib
from collections import Counter
from pathlib import Path
from typing import Any

from common import (
    ACCEPTANCE_SHA256,
    AUTHORIZATION_SHA256,
    CAPABILITY_ARCHIVE,
    CAPABILITY_AUDIT_SHA256,
    CAPABILITY_MANIFEST,
    CAPABILITY_MANIFEST_SHA256,
    CAPABILITY_SHA256,
    DAY0_TIME,
    DAY1_BOUNDARY,
    GENERATED_ON,
    GOVERNANCE_REVIEW_SHA256,
    HWS_SHA256,
    PRELAUNCH_RNG_SCHEMA,
    REALIZATION_SEMANTICS_VERSION,
    SEED_DIGEST,
    SEED_INTEGER,
    SEED_MATERIAL,
    canonical_hash,
    extracted_baseline,
    file_sha256,
    imported_hws,
    load_json,
    package_root,
    verify_seed_authority,
    write_json,
    write_text,
)


CLASSIFICATION_FILE = "realization/DAY0_ACTUAL_REALIZATION_CLASSIFICATION.json"
PRECOMMIT_FILE = "realization/DAY0_ACTUAL_REALIZATION_POLICY_PRECOMMIT.json"
PRECOMMIT_SUM = "realization/DAY0_ACTUAL_REALIZATION_POLICY_PRECOMMIT.sha256"


def scan_seed_draw_occurrences(value: Any, path: str = "$") -> list[str]:
    found: list[str] = []
    if isinstance(value, dict):
        for key, item in value.items():
            child = f"{path}.{key}"
            lowered = str(key).lower()
            if "seed" in lowered or "draw" in lowered or "random" in lowered:
                found.append(child)
            found.extend(scan_seed_draw_occurrences(item, child))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            found.extend(scan_seed_draw_occurrences(item, f"{path}[{index}]"))
    return found


def seed_artifact_class(path: str) -> str:
    if path in {
        "initialization/DAY0_REALIZATION_SEED.json",
        "initialization/DAY0_INITIALIZATION_DRAW_TRACE.json",
    }:
        return "STATIC_INITIALIZATION_EVIDENCE"
    if path.startswith("qualification/") or path.startswith("audit/"):
        return "SYNTHETIC_BENCHMARK"
    if path.startswith("initialization/"):
        return "QUALIFICATION_CONSTRUCTION"
    if path.startswith("docs/authority/"):
        return "PROJECT_AUTHORITY_REFERENCE"
    return "QUALIFICATION_OR_VALIDATION_SUPPORT"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=package_root())
    args = parser.parse_args()
    root = args.root.resolve()
    verify_seed_authority()

    exact_inputs = {
        "capability_pack_archive_sha256": CAPABILITY_SHA256,
        "capability_pack_manifest_sha256": CAPABILITY_MANIFEST_SHA256,
        "capability_pack_packaging_audit_sha256": CAPABILITY_AUDIT_SHA256,
        "campaign_qualification_acceptance_sha256": ACCEPTANCE_SHA256,
        "day0_preparation_authorization_sha256": AUTHORIZATION_SHA256,
        "main_governance_review_sha256": GOVERNANCE_REVIEW_SHA256,
        "hws_3_5_0_release_sha256": HWS_SHA256,
    }
    local_checks = {
        "capability_pack_archive_sha256": file_sha256(
            root / "baseline" / CAPABILITY_ARCHIVE
        ),
        "capability_pack_manifest_sha256": file_sha256(
            root / "baseline" / CAPABILITY_MANIFEST
        ),
        "capability_pack_packaging_audit_sha256": file_sha256(
            root
            / "baseline"
            / "EUROPE_1890_DYNAMIC_CAMPAIGN_HARDENED_CANDIDATE_PACKAGING_AUDIT_1.3.0.json"
        ),
        "campaign_qualification_acceptance_sha256": file_sha256(
            root
            / "docs/authority/EUROPE_1890_CAMPAIGN_QUALIFICATION_ACCEPTANCE_v1.3.0.json"
        ),
        "day0_preparation_authorization_sha256": file_sha256(
            root
            / "docs/authority/EUROPE_1890_DAY0_ACTUAL_REALIZATION_PREPARATION_AUTHORIZATION.md"
        ),
        "main_governance_review_sha256": file_sha256(
            root
            / "docs/authority/EUROPE_1890_DYNAMIC_CAMPAIGN_HARDENED_CANDIDATE_v1.3.0_GOVERNANCE_REVIEW.json"
        ),
    }
    failures = [
        key for key, actual in local_checks.items() if actual != exact_inputs[key]
    ]
    if failures:
        raise ValueError("authoritative input mismatch: " + ", ".join(failures))

    with extracted_baseline(root) as paths, imported_hws(paths):
        capability = paths["capability"]
        manifest = load_json(root / "baseline" / CAPABILITY_MANIFEST)
        base_state_path = capability / "initialization/DAY0_HWS35_STATIC_STATE.json"
        base_state = load_json(base_state_path)
        parameterq_path = (
            capability
            / "qualification/HWS35_EUROPE1890_PARAMETER_QUALIFICATION.json"
        )
        modelq_path = (
            capability
            / "qualification/HWS35_EUROPE1890_MODEL_FORM_QUALIFICATION.json"
        )
        agencyq_path = (
            capability
            / "qualification/EUROPE1890_HWS35_AGENCY_PARAMETERIZATION_v1.3.json"
        )
        perception_path = (
            capability
            / "qualification/EUROPE1890_DAY0_ACTOR_PERCEPTION_STATE.json"
        )
        overlay_path = (
            capability
            / "initialization/DAY0_HWS35_DYNAMIC_QUALIFICATION_OVERLAY_v1.3.0.json"
        )
        parameterq = load_json(parameterq_path)
        modelq = load_json(modelq_path)
        agencyq = load_json(agencyq_path)
        perceptionq = load_json(perception_path)
        overlay = load_json(overlay_path)
        from hws32.processes import process_registry_document

        if file_sha256(capability / "hws/HWS_3.5.0_RELEASE.zip") != HWS_SHA256:
            raise ValueError("HWS 3.5.0 SHA mismatch after extraction")
        if base_state.get("time") != DAY0_TIME:
            raise ValueError("qualified hard state is not at frozen Day 0")

        seed_records = []
        for member in manifest["files"]:
            rel = member["path"]
            if not rel.endswith(".json"):
                continue
            try:
                document = load_json(capability / rel)
            except (OSError, ValueError):
                continue
            occurrences = scan_seed_draw_occurrences(document)
            if occurrences:
                seed_records.append(
                    {
                        "path": rel,
                        "sha256": member["sha256"],
                        "classification": seed_artifact_class(rel),
                        "seed_or_draw_key_occurrence_count": len(occurrences),
                        "sample_paths": occurrences[:12],
                        "authoritative_actual_project_seed": False,
                    }
                )
        seed_audit = {
            "schema": "EUROPE1890-EXISTING-SEED-DRAW-AUDIT-1",
            "artifact_id": "EUROPE1890-EXISTING-SEED-DRAW-AUDIT",
            "artifact_version": "1.0.0",
            "generated_on": GENERATED_ON,
            "status": "PASS_ALL_PREEXISTING_SEEDS_NONAUTHORITATIVE_FOR_ACTUAL_PROJECT",
            "source_capability_pack_sha256": CAPABILITY_SHA256,
            "authoritative_actual_project_seed_sha256": SEED_DIGEST,
            "record_count": len(seed_records),
            "records": seed_records,
            "explicit_legacy_findings": [
                {
                    "path": "initialization/DAY0_REALIZATION_SEED.json",
                    "legacy_seed_sha256": load_json(
                        capability / "initialization/DAY0_REALIZATION_SEED.json"
                    )["seed_sha256"],
                    "classification": "STATIC_INITIALIZATION_EVIDENCE",
                    "actual_project_seed": False,
                },
                {
                    "path": "initialization/DAY0_INITIALIZATION_DRAW_TRACE.json",
                    "legacy_seed_sha256": load_json(
                        capability
                        / "initialization/DAY0_INITIALIZATION_DRAW_TRACE.json"
                    )["seed_sha256"],
                    "classification": "STATIC_INITIALIZATION_EVIDENCE",
                    "frozen_values_redrawn": False,
                    "actual_project_seed": False,
                },
            ],
        }
        write_json(root / "audit/EUROPE1890_EXISTING_SEED_DRAW_AUDIT.json", seed_audit)

        records: list[dict[str, Any]] = []

        def add(
            item_id: str,
            classification: str,
            source: str,
            **detail: Any,
        ) -> None:
            records.append(
                {
                    "item_id": item_id,
                    "classification": classification,
                    "source": source,
                    **detail,
                }
            )

        for member in manifest["files"]:
            rel = member["path"]
            if (
                "FOUNDATIONAL_CANON" in rel
                or rel.endswith("AUTHORIAL_WORLD_STRUCTURE_RESOLUTION_1890_v1.0.md")
            ):
                add(
                    f"AUTHORITY::{rel}",
                    "FIXED_FOUNDATIONAL_CANON",
                    rel,
                    sha256=member["sha256"],
                    realization_action="BIND_HASH_ONLY",
                )
        add(
            "AUTHORITY::CAMPAIGN_QUALIFICATION_ACCEPTANCE",
            "FIXED_PROJECT_AUTHORITY",
            "docs/authority/EUROPE_1890_CAMPAIGN_QUALIFICATION_ACCEPTANCE_v1.3.0.json",
            sha256=ACCEPTANCE_SHA256,
            realization_action="BIND_HASH_ONLY",
        )
        add(
            "AUTHORITY::DAY0_PREPARATION_AUTHORIZATION",
            "FIXED_PROJECT_AUTHORITY",
            "docs/authority/EUROPE_1890_DAY0_ACTUAL_REALIZATION_PREPARATION_AUTHORIZATION.md",
            sha256=AUTHORIZATION_SHA256,
            realization_action="BIND_HASH_ONLY",
        )
        add(
            "DAY0::QUALIFIED_HARD_STATE",
            "FIXED_QUALIFIED_DAY0_HARD_STATE",
            "initialization/DAY0_HWS35_STATIC_STATE.json",
            sha256=file_sha256(base_state_path),
            frozen_time=DAY0_TIME,
            realization_action="PRESERVE_BYTES_AND_REFERENCE_AS_BASE",
        )
        old_draws = load_json(
            capability / "initialization/DAY0_INITIALIZATION_DRAW_TRACE.json"
        )
        for draw in old_draws["records"]:
            add(
                f"FROZEN_STATIC_DRAW::{draw['draw_id']}",
                "FIXED_QUALIFIED_DAY0_HARD_STATE",
                "initialization/DAY0_INITIALIZATION_DRAW_TRACE.json",
                actor_id=draw["actor_id"],
                field=draw["hws_field"],
                frozen_value=draw["drawn_value"],
                old_seed_sha256=draw["seed_sha256"],
                realization_action="DO_NOT_REDRAW",
            )
        for parameter in parameterq["parameters"]:
            add(
                f"PARAMETER::{parameter['parameter_id']}",
                "DRAW_ONCE_GLOBAL_LATENT",
                "qualification/HWS35_EUROPE1890_PARAMETER_QUALIFICATION.json",
                parameter_id=parameter["parameter_id"],
                distribution=parameter["qualified_distribution"],
                correlation_group_ids=[
                    group["group_id"]
                    for group in parameterq["correlation_groups"]
                    if parameter["parameter_id"] in group["parameters"]
                ],
                realization_action="MATERIALIZE_ONCE_AT_DAY0",
            )
        for domain in modelq["domains"]:
            add(
                f"MODEL_FORM::{domain['domain']}",
                "DRAW_ONCE_MODEL_FORM_SELECTION",
                "qualification/HWS35_EUROPE1890_MODEL_FORM_QUALIFICATION.json",
                domain=domain["domain"],
                retained_forms=domain["retained_forms"],
                selection_semantics=domain["selection_semantics"],
                realization_action="WEIGHTED_EPISTEMIC_DRAW_ONCE",
            )
        for actor in agencyq["actors"]:
            fixed_class = (
                "FIXED_PROJECT_AUTHORITY"
                if actor["qualification_class"] == "PROJECT_AUTHORITY_BOUND"
                else "FIXED_QUALIFIED_DAY0_HARD_STATE"
            )
            add(
                f"ACTOR_STRUCTURE::{actor['actor_id']}",
                fixed_class,
                "qualification/EUROPE1890_HWS35_AGENCY_PARAMETERIZATION_v1.3.json",
                actor_id=actor["actor_id"],
                role=actor["role"],
                structural_identity_fixed=True,
                modal_profile_redrawn=False,
            )
            for field, distribution in sorted(
                actor["qualified_fields"]["behavior_parameter_uncertainty"].items()
            ):
                add(
                    f"ACTOR_RESIDUAL::{actor['actor_id']}::{field}",
                    "DRAW_ONCE_ACTOR_RESIDUAL",
                    "qualification/EUROPE1890_HWS35_AGENCY_PARAMETERIZATION_v1.3.json",
                    actor_id=actor["actor_id"],
                    field=field,
                    distribution=distribution,
                    modal_value=actor["qualified_fields"][field],
                    realization_action="ZERO_MEAN_EXCHANGEABLE_BOUNDED_DRAW_ONCE",
                )
        all_overlay_actors = dict(overlay["actor_patch"])
        all_overlay_actors.update(overlay["actor_additions"])
        pair_count = 0
        for actor_id, actor in sorted(all_overlay_actors.items()):
            binding = actor["day0_epistemic_binding"]
            add(
                f"EPISTEMIC_DOMESTIC::{actor_id}",
                "RETAIN_AS_ACTOR_EPISTEMIC_STATE",
                "initialization/DAY0_HWS35_DYNAMIC_QUALIFICATION_OVERLAY_v1.3.0.json",
                actor_id=actor_id,
                scope="DOMESTIC_ACTOR_LOCAL_STATE",
                realization_action="PRESERVE_WITHOUT_TRUE_STATE_SUBSTITUTION",
            )
            for target, pair in sorted(binding["pair_classifications"].items()):
                pair_count += 1
                add(
                    f"EPISTEMIC_FOREIGN::{actor_id}::{target}",
                    "RETAIN_AS_ACTOR_EPISTEMIC_STATE",
                    "initialization/DAY0_HWS35_DYNAMIC_QUALIFICATION_OVERLAY_v1.3.0.json",
                    actor_id=actor_id,
                    target_actor_id=target,
                    epistemic_class=pair["epistemic_class"],
                    initial_belief_sha256=pair.get("initial_belief_sha256"),
                    realization_action="PRESERVE_ACTOR_LOCAL_BELIEF_OR_ABSENCE",
                )
        if pair_count != 14679 or pair_count != perceptionq[
            "classified_foreign_actor_target_pair_count"
        ]:
            raise ValueError("actor-target epistemic classification count mismatch")
        process_registry = process_registry_document()
        for process_id, process in sorted(process_registry["processes"].items()):
            add(
                f"RUNTIME_PROCESS::{process_id}",
                "RUNTIME_STOCHASTIC_PROCESS_NOT_PREDRAWN",
                "HWS_3.5.0_RELEASE.zip::hws32/processes.py",
                process_id=process_id,
                process_version=process["version"],
                primitive=process["primitive"],
                required_when=process["required_when"],
                realization_action="FREEZE_ADDRESS_RULE_ONLY_NO_FUTURE_DRAW",
            )
        for row in seed_records:
            add(
                f"LEGACY_SEED_DRAW_ARTIFACT::{row['path']}",
                "NON_CAMPAIGN_MATERIAL",
                row["path"],
                sha256=row["sha256"],
                previous_classification=row["classification"],
                realization_action="AUDIT_ONLY_NOT_ACTUAL_PROJECT_SEED",
            )
        records.sort(key=lambda row: row["item_id"])
        counts = Counter(row["classification"] for row in records)
        allowed_classes = {
            "FIXED_FOUNDATIONAL_CANON",
            "FIXED_QUALIFIED_DAY0_HARD_STATE",
            "FIXED_PROJECT_AUTHORITY",
            "DRAW_ONCE_GLOBAL_LATENT",
            "DRAW_ONCE_ACTOR_RESIDUAL",
            "DRAW_ONCE_MODEL_FORM_SELECTION",
            "RETAIN_AS_ACTOR_EPISTEMIC_STATE",
            "RUNTIME_STOCHASTIC_PROCESS_NOT_PREDRAWN",
            "NON_CAMPAIGN_MATERIAL",
            "BLOCKED",
        }
        if set(counts) - allowed_classes:
            raise ValueError("unknown realization classification")
        classification = {
            "schema": "EUROPE1890-DAY0-ACTUAL-REALIZATION-CLASSIFICATION-1",
            "artifact_id": "EUROPE1890-DAY0-ACTUAL-REALIZATION-CLASSIFICATION",
            "artifact_version": "1.0.0",
            "generated_on": GENERATED_ON,
            "status": "PASS_COMPLETE_NO_BLOCKED_ITEMS",
            "source_capability_pack_sha256": CAPABILITY_SHA256,
            "classification_classes": sorted(allowed_classes),
            "record_count": len(records),
            "counts_by_class": dict(sorted(counts.items())),
            "blocked_count": counts.get("BLOCKED", 0),
            "campaign_material_parameter_count": 77,
            "campaign_material_model_form_count": 10,
            "campaign_material_actor_residual_count": 585,
            "actor_local_foreign_pair_count": pair_count,
            "runtime_process_count": len(process_registry["processes"]),
            "records": records,
        }
        classification_path = root / CLASSIFICATION_FILE
        write_json(classification_path, classification)
        classification_sha = file_sha256(classification_path)

        preflight = {
            "schema": "EUROPE1890-DAY0-ACTUAL-REALIZATION-INPUT-PREFLIGHT-1",
            "artifact_id": "EUROPE1890-DAY0-ACTUAL-REALIZATION-INPUT-PREFLIGHT",
            "artifact_version": "1.0.0",
            "generated_on": GENERATED_ON,
            "status": "PASS_INPUT_CONFORMANT",
            "exact_input_hashes": exact_inputs,
            "recomputed_local_hashes": local_checks,
            "capability_manifest_member_count": len(manifest["files"]),
            "capability_manifest_member_verification": "319_OF_319_PASS",
            "hws_release_sha256_recomputed": file_sha256(
                capability / "hws/HWS_3.5.0_RELEASE.zip"
            ),
            "campaign_qualification_status": "CAMPAIGN_QUALIFIED",
            "day0_hard_state_sha256": file_sha256(base_state_path),
            "day0_hard_state_time": base_state["time"],
            "simulation_1891_plus_started": False,
            "canonical_freeze": "DISABLED",
            "future_peek_performed": False,
        }
        write_json(root / "audit/EUROPE1890_DAY0_INPUT_PREFLIGHT.json", preflight)

        policy = {
            "schema": "EUROPE1890-DAY0-ACTUAL-REALIZATION-POLICY-PRECOMMIT-1",
            "artifact_id": "EUROPE1890-DAY0-ACTUAL-REALIZATION-POLICY-PRECOMMIT",
            "artifact_version": "1.0.0",
            "generated_on": GENERATED_ON,
            "status": "FROZEN_PRECOMMIT_BEFORE_REALIZATION_MATERIALIZATION",
            "realization_semantics_version": REALIZATION_SEMANTICS_VERSION,
            "exact_input_hashes": {
                **exact_inputs,
                "day0_hard_state_sha256": file_sha256(base_state_path),
                "dynamic_campaign_overlay_sha256": file_sha256(overlay_path),
                "parameter_qualification_sha256": file_sha256(parameterq_path),
                "model_form_qualification_sha256": file_sha256(modelq_path),
                "agency_qualification_sha256": file_sha256(agencyq_path),
                "actor_perception_state_sha256": file_sha256(perception_path),
                "classification_sha256": classification_sha,
                "existing_seed_draw_audit_sha256": file_sha256(
                    root / "audit/EUROPE1890_EXISTING_SEED_DRAW_AUDIT.json"
                ),
            },
            "classification_rules": {
                "artifact": CLASSIFICATION_FILE,
                "artifact_sha256": classification_sha,
                "blocked_count": 0,
                "fixed_day0_redraw_prohibited": True,
                "actor_epistemic_truth_substitution_prohibited": True,
                "runtime_future_process_predraw_prohibited": True,
            },
            "authoritative_seed": {
                "utf8_material": SEED_MATERIAL,
                "sha256": SEED_DIGEST,
                "integer_rule": "FULL_256_BIT_BIG_ENDIAN_INTEGER",
                "integer_decimal": str(SEED_INTEGER),
                "truncated": False,
                "sample_index": 0,
                "seed_shopping_permitted": False,
            },
            "prelaunch_rng": {
                "address_schema": PRELAUNCH_RNG_SCHEMA,
                "address_payload_fields": [
                    "schema",
                    "realization_semantics_version",
                    "top_level_seed_sha256",
                    "kind",
                    "parts",
                ],
                "address_serialization": "UTF8_CANONICAL_JSON_SORTED_KEYS_NO_WHITESPACE",
                "digest": "SHA256",
                "uniform_mapping": "(BIG_ENDIAN_UINT256(digest)+0.5)/2^256",
                "digest_truncation": False,
                "roster_order_dependency": False,
                "file_traversal_order_dependency": False,
                "process_scheduling_dependency": False,
            },
            "distribution_sampling": {
                "triangular": "ANALYTIC_INVERSE_CDF_MINIMUM_MODE_MAXIMUM",
                "bounds_inclusive": True,
                "rounding": "NO_POLICY_ROUNDING_IEEE754_BINARY64_SERIALIZED_BY_JSON",
            },
            "correlation_handling": {
                "positive_rank": "ONE_SEMANTIC_GROUP_LATENT_QUANTILE_SHARED_BY_DECLARED_GROUP",
                "ordered_constraints": "SHARED_GROUP_LATENT_THEN_QUALIFIED_CONFLICT_MARGIN_REPAIR",
                "conflict_margin_rule": {
                    "deescalation_max": "crisis_threshold - 0.05",
                    "war_min": "crisis_threshold + 0.05",
                },
                "undeclared_dependence": "NONE",
            },
            "model_form_selection": {
                "rule": "ONE_WEIGHTED_CATEGORICAL_EPISTEMIC_DRAW_PER_DOMAIN",
                "order": "DECLARED_RETAINED_FORMS_ORDER",
                "weights": "DECLARED_EPISTEMIC_WEIGHT_NORMALIZED",
                "outcome_selection": False,
            },
            "actor_residual_semantics": {
                "rule": "ONE_BOUNDED_TRIANGULAR_DRAW_PER_STABLE_ACTOR_ID_AND_FIELD",
                "address_fields": ["actor_id", "field"],
                "modal_roster_index_dependency": False,
                "actor_insertion_order_dependency": False,
                "special_authority_actor_structure_redrawn": False,
            },
            "epistemic_state_preservation": {
                "rule": "PRESERVE_QUALIFIED_ACTOR_LOCAL_DAY0_STATE_EXACTLY",
                "foreign_pair_count": 14679,
                "inaccessible_value_substitution": "PROHIBITED",
                "omniscient_truth_copy": "PROHIBITED",
            },
            "future_runtime_rng": {
                "implementation": "FROZEN_HWS_3_5_0_RANDOM_GATEWAY",
                "address_schema": "HWS-RNG-ADDRESS-1",
                "master_seed": "FULL_256_BIT_BIG_ENDIAN_INTEGER",
                "process_registry_sha256": process_registry["registry_sha256"],
                "process_count": len(process_registry["processes"]),
                "future_draws_materialized_now": False,
            },
            "serialization": {
                "semantic_hash_serialization": "UTF8_CANONICAL_JSON_SORTED_KEYS_NO_WHITESPACE",
                "artifact_serialization": "UTF8_JSON_SORTED_KEYS_INDENT_2_FINAL_NEWLINE",
                "nonfinite_numbers": "PROHIBITED",
            },
            "forbidden_operations": [
                "ACTUAL_PROJECT_SCHEDULER_TICK",
                "ACTUAL_PROJECT_EVENT_AT_OR_AFTER_1891_01_01",
                "OFFICIAL_FUTURE_OUTCOME_INSPECTION",
                "SEED_SHOPPING",
                "PARAMETER_SHOPPING",
                "MODEL_FORM_SHOPPING",
                "CANONICAL_FREEZE",
                "CANONICAL_TIMELINE_GENERATION",
                "DAY1_AUTHORIZATION_SELF_GRANT",
            ],
            "boundary": {
                "state_time": DAY0_TIME,
                "prohibited_effective_time_at_or_after": DAY1_BOUNDARY,
                "actual_tick_count": 0,
                "launch_authorization": "NOT_GRANTED",
                "canonical_freeze": "DISABLED",
            },
            "failure_semantics": {
                "missing_campaign_material_prior": "FAIL_QUALIFICATION_REGRESSION",
                "input_hash_mismatch": "FAIL_INPUT_NONCONFORMANT",
                "unknown_classification": "FAIL_CLOSED",
                "blocked_item": "FAIL_CLOSED",
                "policy_hash_mismatch": "FAIL_CLOSED",
                "future_peek_attempt": "FAIL_CLOSED_AND_RECORD",
                "seed_change": "FAIL_CLOSED_NO_RESELECTION",
            },
            "materialization_state": "NOT_STARTED_AT_PRECOMMIT",
            "post_day0_outcomes_consulted": False,
        }
        precommit_path = root / PRECOMMIT_FILE
        write_json(precommit_path, policy)
        precommit_sha = file_sha256(precommit_path)
        write_text(
            root / PRECOMMIT_SUM,
            f"{precommit_sha}  {Path(PRECOMMIT_FILE).name}\n",
        )

    print(
        {
            "status": "PRECOMMIT_FROZEN",
            "classification_records": classification["record_count"],
            "classification_sha256": classification_sha,
            "precommit_sha256": precommit_sha,
            "draws_materialized": 0,
            "actual_project_ticks": 0,
        }
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
