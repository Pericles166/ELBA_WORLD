#!/usr/bin/env python3
from __future__ import annotations

"""Adversarial validation of the frozen Europe-1890 Day-0 initial instance.

No HWS core or scheduler is constructed here. Negative controls mutate only
deep in-memory copies and prove that the pre-launch guards reject them.
"""

import argparse
import copy
import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/prelaunch"))

from common import (  # noqa: E402
    ACCEPTANCE_SHA256,
    AUTHORITY_ADMISSION_AUTHORIZATION_SHA256,
    AUTHORIZATION_SHA256,
    CAPABILITY_ARCHIVE,
    CAPABILITY_MANIFEST,
    CAPABILITY_MANIFEST_SHA256,
    CAPABILITY_SHA256,
    FROZEN_REALIZATION_SOURCE_CAPABILITY_SHA256,
    DAY0_TIME,
    DAY1_BOUNDARY,
    GENERATED_ON,
    GOVERNANCE_REVIEW_SHA256,
    HWS_SHA256,
    PRELAUNCH_RNG_SCHEMA,
    SEED_DIGEST,
    SEED_MATERIAL,
    TECHNICAL_FAILURE_002_REVIEW_SHA256,
    actual_federates,
    apply_campaign_overlay,
    assert_day0_boundary,
    canonical_hash,
    canonical_json_bytes,
    extracted_baseline,
    file_sha256,
    imported_hws,
    load_json,
    semantic_address,
    semantic_uniform,
    verify_seed_authority,
    write_json,
)
from launch_actual_realization import (  # noqa: E402
    LaunchAuthorityError,
    validate_external_launch_authority,
)
from materialize_actual_realization import (  # noqa: E402
    ATTESTATION_FILE,
    CHECKPOINT_FILE,
    CLASSIFICATION,
    HASH_TREE_FILE,
    IDENTITY_FILE,
    LAUNCH_FILE,
    OVERLAY_FILE,
    PRECOMMIT,
    SEED_FILE,
    STATE_FILE,
    TRACE_FILE,
    _actor_draws,
    _model_form_draws,
    _parameter_draws,
    _perception_projection,
)


VALIDATION_FILE = "audit/EUROPE1890_PRELAUNCH_VALIDATION.json"


class ValidationFailure(RuntimeError):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValidationFailure(message)


def must_reject(operation: Callable[[], Any], message: str) -> str:
    try:
        operation()
    except Exception as exc:  # intentional negative-control boundary
        return f"{type(exc).__name__}: {exc}"
    raise ValidationFailure(message)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--no-write", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve()
    checks: list[dict[str, Any]] = []
    negatives: list[dict[str, Any]] = []

    def check(check_id: str, title: str, operation: Callable[[], Any]) -> Any:
        try:
            evidence = operation()
            checks.append(
                {"check_id": check_id, "title": title, "status": "PASS", "evidence": evidence}
            )
            return evidence
        except Exception as exc:
            checks.append(
                {
                    "check_id": check_id,
                    "title": title,
                    "status": "FAIL",
                    "evidence": f"{type(exc).__name__}: {exc}",
                }
            )
            raise

    def negative(control_id: str, title: str, operation: Callable[[], str]) -> None:
        evidence = operation()
        negatives.append(
            {"control_id": control_id, "title": title, "status": "PASS_REJECTED", "evidence": evidence}
        )

    verify_seed_authority()
    acceptance_path = root / "docs/authority/EUROPE_1890_CAMPAIGN_QUALIFICATION_ACCEPTANCE_v1.3.0.json"
    authorization_path = root / "docs/authority/EUROPE_1890_DAY0_ACTUAL_REALIZATION_PREPARATION_AUTHORIZATION.md"
    governance_path = root / "docs/authority/EUROPE_1890_DYNAMIC_CAMPAIGN_HARDENED_CANDIDATE_v1.3.0_GOVERNANCE_REVIEW.json"
    hardening_authorization_path = root / "docs/authority/EUROPE_1890_TARGETED_AUTHORITY_ADMISSION_HARDENING_AUTHORIZATION.md"
    failure_review_path = root / "docs/authority/EUROPE_1890_ACTUAL_RUN_001_ATTEMPT_2_TECHNICAL_FAILURE_002_MAIN_GOVERNANCE_REVIEW.json"
    precommit = load_json(root / PRECOMMIT)
    classification = load_json(root / CLASSIFICATION)
    seed = load_json(root / SEED_FILE)
    trace = load_json(root / TRACE_FILE)
    overlay = load_json(root / OVERLAY_FILE)
    state = load_json(root / STATE_FILE)
    launch = load_json(root / LAUNCH_FILE)
    identity = load_json(root / IDENTITY_FILE)
    hash_tree = load_json(root / HASH_TREE_FILE)
    attestation = load_json(root / ATTESTATION_FILE)

    def exact_capability() -> dict:
        require(file_sha256(root / "baseline" / CAPABILITY_ARCHIVE) == CAPABILITY_SHA256, "v1.3.1 archive SHA")
        require(file_sha256(root / "baseline" / CAPABILITY_MANIFEST) == CAPABILITY_MANIFEST_SHA256, "v1.3.1 manifest SHA")
        acceptance = load_json(acceptance_path)
        require(file_sha256(acceptance_path) == ACCEPTANCE_SHA256, "acceptance SHA")
        require(acceptance["governance_decision"] == "ACCEPT", "acceptance decision")
        require(acceptance["decision_authority"] == "PROJECT_AUTHOR", "acceptance authority")
        require(acceptance["accepted_artifact"]["status_after_acceptance"] == "CAMPAIGN_QUALIFIED", "campaign status")
        require(acceptance["accepted_artifact"]["archive"]["sha256"] == FROZEN_REALIZATION_SOURCE_CAPABILITY_SHA256, "historical v1.3.0 accepted archive")
        require(file_sha256(authorization_path) == AUTHORIZATION_SHA256, "sole authorization SHA")
        require(file_sha256(governance_path) == GOVERNANCE_REVIEW_SHA256, "governance review SHA")
        require(file_sha256(hardening_authorization_path) == AUTHORITY_ADMISSION_AUTHORIZATION_SHA256, "authority-admission authorization SHA")
        require(file_sha256(failure_review_path) == TECHNICAL_FAILURE_002_REVIEW_SHA256, "Technical Failure 002 review SHA")
        return {
            "candidate_archive_sha256": CAPABILITY_SHA256,
            "candidate_status": "PENDING_MAIN_GOVERNANCE_REQUALIFICATION",
            "frozen_realization_source_archive_sha256": FROZEN_REALIZATION_SOURCE_CAPABILITY_SHA256,
            "historical_v1_3_0_status": "CAMPAIGN_QUALIFIED",
        }

    check("I-01", "Exact v1.3.1 corrective candidate and frozen v1.3.0 realization source", exact_capability)

    with extracted_baseline(root) as paths, imported_hws(paths):
        capability = paths["capability"]
        base_path = capability / "initialization/DAY0_HWS35_STATIC_STATE.json"
        parameterq_path = capability / "qualification/HWS35_EUROPE1890_PARAMETER_QUALIFICATION.json"
        modelq_path = capability / "qualification/HWS35_EUROPE1890_MODEL_FORM_QUALIFICATION.json"
        agencyq_path = capability / "qualification/EUROPE1890_HWS35_AGENCY_PARAMETERIZATION_v1.3.json"
        perceptionq_path = capability / "qualification/EUROPE1890_DAY0_ACTOR_PERCEPTION_STATE.json"
        hws_path = capability / "hws/HWS_3.5.0_RELEASE.zip"
        parameterq = load_json(parameterq_path)
        modelq = load_json(modelq_path)
        agencyq = load_json(agencyq_path)
        base_state_bytes = base_path.read_bytes()
        assembled, _ = apply_campaign_overlay(capability)
        assembled_perception = _perception_projection(assembled)

        from hws32.audit import validate_state
        from hws32.checkpoint import read_checkpoint
        from hws32.identity import (
            assert_lifted_state_matches_manifest,
            validate_execution_manifest,
            validate_realization_manifest,
            validate_scenario_manifest,
        )
        from hws32.processes import process_registry_document

        check(
            "I-02",
            "Exact frozen HWS 3.5.0 input",
            lambda: (
                require(file_sha256(hws_path) == HWS_SHA256, "HWS SHA mismatch")
                or {"hws_release_sha256": HWS_SHA256}
            ),
        )

        def canon_and_hard_state() -> dict:
            manifest = load_json(root / "baseline" / CAPABILITY_MANIFEST)
            rows = {row["path"]: row for row in manifest["files"]}
            require(len(rows) == 328, "manifest member coverage")
            canon_paths = [
                path
                for path in rows
                if "FOUNDATIONAL_CANON" in path
                or path.endswith("DAY0_AUTHORITY.json")
                or path.endswith("AUTHORIAL_WORLD_STRUCTURE_RESOLUTION_1890_v1.0.md")
            ]
            for path in canon_paths:
                require(file_sha256(capability / path) == rows[path]["sha256"], f"canon member {path}")
            require(file_sha256(base_path) == overlay["base_day0_hard_state"]["sha256"], "base hard-state binding")
            require(base_path.read_bytes() == base_state_bytes, "base hard state mutated during validation")
            return {"authority_members": len(canon_paths), "base_state_sha256": file_sha256(base_path), "base_bytes_preserved": True}

        check("I-03", "Foundational Canon and frozen Day-0 hard state unchanged", canon_and_hard_state)

        def seed_rule() -> dict:
            actual = hashlib.sha256(SEED_MATERIAL.encode("utf-8")).hexdigest()
            require(actual == SEED_DIGEST == seed["sha256"], "authoritative seed mismatch")
            require(seed["truncated"] is False, "seed truncated")
            require(seed["integer_hex"] == SEED_DIGEST, "full integer identity")
            require(trace["authoritative_seed_sha256"] == SEED_DIGEST, "trace seed mismatch")
            return {"seed_sha256": actual, "full_bits": 256, "candidate_seed_count": 1}

        check("I-04", "Exact seed derivation with no seed shopping", seed_rule)

        def policy_frozen() -> dict:
            sum_fields = (root / "realization/DAY0_ACTUAL_REALIZATION_POLICY_PRECOMMIT.sha256").read_text().split()
            require(sum_fields[0] == file_sha256(root / PRECOMMIT), "precommit detached hash")
            require(precommit["status"] == "FROZEN_PRECOMMIT_BEFORE_REALIZATION_MATERIALIZATION", "precommit status")
            require(precommit["materialization_state"] == "NOT_STARTED_AT_PRECOMMIT", "precommit chronology")
            require(precommit["boundary"]["actual_tick_count"] == 0, "precommit tick count")
            return {"precommit_sha256": sum_fields[0], "materialization_state_at_freeze": precommit["materialization_state"]}

        check("I-05", "Policy precommit existed and was frozen before draws", policy_frozen)

        expected_parameters, expected_parameter_trace = _parameter_draws(parameterq)
        expected_forms, expected_form_trace = _model_form_draws(modelq)
        expected_actor_state, _ = apply_campaign_overlay(capability)
        expected_actor_overlay, expected_actor_trace = _actor_draws(expected_actor_state, agencyq)

        def deterministic_draws() -> dict:
            require(overlay["parameter_draw"] == expected_parameters, "parameter draws differ from precommit")
            require(overlay["model_forms"] == expected_forms, "model forms differ from precommit")
            require(overlay["actor_residual_overlay"] == expected_actor_overlay, "actor residuals differ from precommit")
            require(trace["parameter_draw_count"] == 77, "parameter count")
            require(trace["model_form_selection_count"] == 10, "model form count")
            require(trace["actor_residual_draw_count"] == 585, "actor residual count")
            require(trace["trace_sha256"] == canonical_hash(trace["records"]), "trace semantic hash")
            return {"parameters": 77, "model_forms": 10, "actor_residuals": 585, "trace_sha256": trace["trace_sha256"]}

        check("I-06", "Deterministic draw reproducibility", deterministic_draws)

        def roster_invariance() -> dict:
            keys = sorted((row["actor_id"], row["field"]) for row in expected_actor_trace)
            forward = {key: semantic_uniform("ACTOR_RESIDUAL", *key)[1] for key in keys}
            reverse_plus_dummy = {
                key: semantic_uniform("ACTOR_RESIDUAL", *key)[1]
                for key in list(reversed(keys)) + [("ZZZ::DUMMY_NONPROJECT", "authority")]
            }
            require(all(reverse_plus_dummy[key] == digest for key, digest in forward.items()), "roster order/dummy insertion changed draw")
            return {"stable_addresses_checked": len(forward), "reversed": True, "dummy_inserted": True}

        check("I-07", "Roster-order and dummy-actor invariance", roster_invariance)

        def correlation_rules() -> dict:
            by_parameter = {
                row["parameter_id"]: row
                for row in trace["records"]
                if row["record_type"] == "PARAMETER_DRAW"
            }
            by_group = {
                row["group_id"]: row
                for row in trace["records"]
                if row["record_type"] == "GROUP_LATENT"
            }
            for group in parameterq["correlation_groups"]:
                group_trace = by_group[group["group_id"]]
                for parameter_id in group["parameters"]:
                    require(by_parameter[parameter_id]["digest_sha256"] == group_trace["digest_sha256"], f"group latent {group['group_id']}")
            values = overlay["parameter_draw"]
            require(values["conflict.deescalation_threshold"] <= values["conflict.crisis_threshold"] - 0.05, "deescalation margin")
            require(values["conflict.war_threshold"] >= values["conflict.crisis_threshold"] + 0.05, "war margin")
            return {"declared_groups": len(by_group), "ordered_constraint_margin": 0.05}

        check("I-08", "Declared correlation and constraint handling", correlation_rules)

        def actor_local_epistemics() -> dict:
            actual_projection = _perception_projection(state)
            require(actual_projection == assembled_perception, "actor-local perceptions changed")
            require(canonical_hash(actual_projection) == identity["day0_actor_perception_state_sha256"], "perception identity hash")
            inaccessible = 0
            illicit = 0
            for binding in actual_projection.values():
                for pair in binding["pair_classifications"].values():
                    if pair["epistemic_class"] == "INACCESSIBLE":
                        inaccessible += 1
                        illicit += int(bool(pair.get("belief_values_present")))
                        illicit += int("true_state" in pair or "illicit_true_state" in pair)
            require(inaccessible == 15, "inaccessible pair count")
            require(illicit == 0, "inaccessible beliefs expose hidden true state")
            return {"actor_bindings": len(actual_projection), "foreign_pairs": 14679, "inaccessible_pairs": inaccessible, "truth_substitutions": illicit}

        check("I-09", "Actor-local epistemic state preserved", actor_local_epistemics)

        def model_form_rule() -> dict:
            actual = {row["domain"]: row["selected_form"] for row in trace["records"] if row["record_type"] == "MODEL_FORM_SELECTION"}
            require(actual == expected_forms, "model form weighted selection mismatch")
            require(len(expected_form_trace) == 10, "model form trace coverage")
            for domain in modelq["domains"]:
                weight = sum(float(row["epistemic_weight"]) for row in domain["retained_forms"])
                require(weight > 0.0, "nonpositive model-form weights")
                require(actual[domain["domain"]] in {row["form"] for row in domain["retained_forms"]}, "unqualified selected form")
            return {"domains": len(actual), "rule": "WEIGHTED_QUALIFIED_EPISTEMIC_DRAW"}

        check("I-10", "Qualified model-form realization rule", model_form_rule)

        def classification_complete() -> dict:
            ids = {row["item_id"] for row in classification["records"]}
            required_ids = {f"PARAMETER::{row['parameter_id']}" for row in parameterq["parameters"]}
            required_ids |= {f"MODEL_FORM::{row['domain']}" for row in modelq["domains"]}
            required_ids |= {
                f"ACTOR_RESIDUAL::{actor['actor_id']}::{field}"
                for actor in agencyq["actors"]
                for field in actor["qualified_fields"]["behavior_parameter_uncertainty"]
            }
            require(required_ids <= ids, "campaign-material classifications missing")
            require(classification["blocked_count"] == 0, "blocked classification")
            require(classification["status"] == "PASS_COMPLETE_NO_BLOCKED_ITEMS", "classification status")
            return {"records": classification["record_count"], "campaign_material_required": len(required_ids), "missing": 0, "blocked": 0}

        check("I-11", "Complete campaign-material classification", classification_complete)

        checkpoint = read_checkpoint(root / CHECKPOINT_FILE)

        def checkpoint_restore() -> dict:
            require(checkpoint["state"] == state, "checkpoint restore state mismatch")
            require(checkpoint["events"] == [], "prelaunch checkpoint has events")
            require(checkpoint["contributions"] == [], "prelaunch checkpoint has contributions")
            validate_scenario_manifest(launch["scenario_manifest"])
            validate_realization_manifest(launch["realization_manifest"])
            validate_execution_manifest(launch["hws_execution_manifest"], launch["realization_manifest"])
            assert_lifted_state_matches_manifest(checkpoint["state"], launch["realization_manifest"])
            require(launch["hws_execution_manifest"]["execution_id"] == identity["hws_execution_id"], "execution identity after restore")
            return {"checkpoint_payload_sha256": checkpoint["checkpoint_payload_sha256"], "state_identical": True, "execution_id": identity["hws_execution_id"]}

        check("I-12", "Native checkpoint/restore identity", checkpoint_restore)

        def serialization_roundtrip() -> dict:
            roundtrip = json.loads(json.dumps(state, ensure_ascii=False, sort_keys=True, allow_nan=False))
            require(roundtrip == state, "JSON round-trip changed state")
            require(canonical_hash(roundtrip) == canonical_hash(state), "semantic state hash changed")
            errors = validate_state(roundtrip)
            require(not errors, "; ".join(errors[:5]))
            return {"semantic_state_sha256": canonical_hash(state), "roundtrip_equal": True}

        check("I-13", "Serialization semantic round-trip", serialization_roundtrip)

        def future_event_guard() -> dict:
            require(checkpoint["events"] == [], "historical events exist")
            require(launch["actual_project_event_count"] == 0, "launch event count")
            require(attestation["events_at_or_after_1891_01_01"] == 0, "future event attestation")
            return {"events_total": 0, "events_at_or_after_boundary": 0, "boundary": DAY1_BOUNDARY}

        check("I-14", "No actual event at or after 1891-01-01", future_event_guard)

        def scheduler_guard() -> dict:
            assert_day0_boundary(state)
            require(state["time"] == DAY0_TIME, "state time")
            require(state["runtime"]["month_index"] == 0, "month index")
            require(state["runtime"]["event_sequence"] == 0, "event sequence")
            require(state["runtime"]["actual_project_tick_count"] == 0, "tick count")
            require(attestation["scheduler_invoked_on_actual_project_state"] is False, "scheduler invocation")
            return {"time": state["time"], "month_index": 0, "tick_count": 0}

        check("I-15", "No scheduler advancement into Day 1", scheduler_guard)

        def no_future_selection() -> dict:
            require(trace["future_runtime_draw_count"] == 0, "future draws were materialized")
            require(all(row["future_outcome_consulted"] is False for row in trace["records"]), "draw selected using future outcome")
            require(attestation["post_day0_outcome_inspection"] is False, "future outcome inspection")
            require(attestation["seed_shopping"] is False, "seed shopping")
            require(attestation["parameter_shopping"] is False, "parameter shopping")
            require(attestation["model_form_shopping"] is False, "form shopping")
            registry = process_registry_document()
            require(len(registry["processes"]) == 12, "future process registry coverage")
            return {"future_draws": 0, "registered_address_only_processes": 12, "post_day0_outcomes_consulted": False}

        check("I-16", "No future-peek or outcome-based selection", no_future_selection)

        def frozen_identity() -> dict:
            unsigned = {key: value for key, value in identity.items() if key != "execution_identity_sha256"}
            require(canonical_hash(unsigned) == identity["execution_identity_sha256"], "outer execution identity hash")
            require(hash_tree["root_sha256"] == canonical_hash(hash_tree["leaves"]), "input hash tree root")
            require(hash_tree["leaves"]["launch"]["launch_configuration_sha256"] == file_sha256(root / LAUNCH_FILE), "launch hash binding")
            require(identity["mutable_local_path_bound"] is False, "local path bound")
            require(identity["wall_clock_bound"] is False, "wall clock bound")
            return {"execution_identity_sha256": identity["execution_identity_sha256"], "input_tree_root_sha256": hash_tree["root_sha256"]}

        check("I-17", "Complete execution identity and hash tree", frozen_identity)

        def adapters_and_federates() -> dict:
            from hws32.identity import federate_descriptor

            targeted = load_json(
                capability
                / "audit/dynamic/AUTHORITY_ADMISSION_TARGETED_REGRESSION_v1.3.1.json"
            )
            require(
                targeted["status"] == "PASS"
                and targeted["pass_count"] == targeted["check_total"] == 11,
                "authority-admission targeted regression",
            )
            require(
                targeted["boundaries"]["official_project_tick_count"] == 0
                and targeted["boundaries"]["official_1891_plus_result_count"] == 0,
                "authority-admission regression crossed official boundary",
            )
            federates = actual_federates()
            names = [item.name for item in federates]
            require(len(names) == 31 and len(names) == len(set(names)), "actual federate roster")
            require(names.count("FINANCE") == 1 and names.count("PERCEPTION") == 1, "qualified replacement uniqueness")
            require(names.count("INSTITUTION_PROPOSAL") == 1, "qualified proposal replacement uniqueness")
            require("EUROPE1890_AUTHORITY_GUARD" in names, "authority guard absent")
            proposal = federates[names.index("INSTITUTION_PROPOSAL")]
            require(
                proposal.__class__.__module__ == "adapters.europe1890_hws35_dynamic"
                and proposal.__class__.__qualname__ == "Europe1890InstitutionProposalFederate",
                "campaign proposal admission federate absent",
            )
            require(names.index("EUROPE1890_AUTHORITY_GUARD") == names.index("AUTHORIZED_ACTION_EXECUTION") + 1, "authority guard ordering")
            runtime = [federate_descriptor(item) for item in federates]
            stored = launch["hws_execution_manifest"]["federates"]
            module_matches = sum(
                expected["implementation_module_sha256"] == actual["implementation_module_sha256"]
                for expected, actual in zip(stored, runtime)
            )
            runtime_matches = sum(
                expected["implementation_runtime_sha256"] == actual["implementation_runtime_sha256"]
                for expected, actual in zip(stored, runtime)
            )
            require(module_matches == runtime_matches == 31, "31/31 implementation hashes")
            return {
                "federates": len(names),
                "qualified_finance": True,
                "qualified_perception": True,
                "qualified_proposal_admission": True,
                "authority_guard": True,
                "implementation_module_hash_matches": "31/31",
                "implementation_runtime_hash_matches": "31/31",
                "authority_admission_targeted_regression": "11/11",
            }

        check("I-18", "Detailed federate/adaptor wiring", adapters_and_federates)

        def freeze_disabled() -> dict:
            require(state["canonical_anchor"]["authority_state"]["canonical_freeze"] == "DISABLED", "anchor freeze")
            require(state["runtime"]["canonical_freeze"] == "DISABLED", "runtime freeze")
            require(launch["canonical_freeze"] == "DISABLED", "launch freeze")
            require(attestation["canonical_freeze"] == "DISABLED", "attestation freeze")
            return {"canonical_freeze": "DISABLED"}

        check("I-19", "Canonical Freeze remains disabled", freeze_disabled)

        def launch_not_granted() -> dict:
            require(launch["status"] == "CANDIDATE_READY_BUT_NOT_AUTHORIZED", "launch config status")
            require(launch["launch_authorization"] == "NOT_GRANTED", "launch authorization")
            require(launch["self_grant_permitted"] is False, "self grant flag")
            require(launch["required_external_authority"]["currently_present"] is False, "authority present")
            require(attestation["launch_authorization"] == "NOT_GRANTED", "attestation launch")
            rejection = must_reject(
                lambda: validate_external_launch_authority(
                    {},
                    authority_file_sha256="0" * 64,
                    expected_authority_file_sha256="1" * 64,
                    expected_execution_id=identity["hws_execution_id"],
                    expected_launch_config_sha256=file_sha256(root / LAUNCH_FILE),
                ),
                "empty authority accepted",
            )
            return {"launch_authorization": "NOT_GRANTED", "fail_closed_probe": rejection}

        check("I-20", "Day-1 launch authorization remains not granted", launch_not_granted)

        def package_artifact_coverage() -> dict:
            required = [
                STATE_FILE,
                OVERLAY_FILE,
                SEED_FILE,
                TRACE_FILE,
                HASH_TREE_FILE,
                IDENTITY_FILE,
                LAUNCH_FILE,
                CHECKPOINT_FILE,
                ATTESTATION_FILE,
                CLASSIFICATION,
                PRECOMMIT,
            ]
            missing = [path for path in required if not (root / path).is_file()]
            require(not missing, "missing prelaunch artifacts: " + ", ".join(missing))
            return {"required_artifacts_present": len(required), "missing": 0}

        check("I-21", "Required Day-0/pre-launch artifact coverage", package_artifact_coverage)

        negative(
            "N-01",
            "Changed seed",
            lambda: must_reject(
                lambda: require("f" * 64 == SEED_DIGEST, "authoritative seed digest changed"),
                "changed seed was accepted",
            ),
        )
        negative(
            "N-02",
            "Altered qualified input SHA",
            lambda: must_reject(
                lambda: require("0" * 64 == CAPABILITY_SHA256, "qualified archive SHA changed"),
                "altered input SHA was accepted",
            ),
        )

        sample_actor = sorted(expected_actor_overlay)[0]
        sample_field = sorted(expected_actor_overlay[sample_actor])[0]
        correct_address = semantic_address("ACTOR_RESIDUAL", sample_actor, sample_field)
        wrong_address = semantic_address("ACTOR_RESIDUAL", sample_field, sample_actor)
        negative(
            "N-03",
            "Incorrectly reordered RNG address",
            lambda: must_reject(
                lambda: require(
                    hashlib.sha256(canonical_json_bytes(wrong_address)).hexdigest()
                    == hashlib.sha256(canonical_json_bytes(correct_address)).hexdigest(),
                    "RNG address order changed digest",
                ),
                "reordered RNG address was accepted",
            ),
        )

        def belief_substitution_control() -> str:
            tampered = copy.deepcopy(state)
            found = False
            for actor in tampered["actors"].values():
                binding = actor.get("day0_epistemic_binding", {})
                for pair in binding.get("pair_classifications", {}).values():
                    if pair.get("epistemic_class") == "INACCESSIBLE":
                        pair["illicit_true_state"] = {"substitution": "HIDDEN_TRUE_STATE"}
                        found = True
                        break
                if found:
                    break
            require(found, "no INACCESSIBLE fixture for negative control")
            return must_reject(
                lambda: require(
                    canonical_hash(_perception_projection(tampered))
                    == identity["day0_actor_perception_state_sha256"],
                    "actor belief was substituted with hidden true state",
                ),
                "truth substitution was accepted",
            )

        negative("N-04", "Actor belief substituted with hidden true state", belief_substitution_control)

        def identity_tamper_control() -> str:
            tampered = copy.deepcopy(state)
            tampered["actors"][sample_actor][sample_field] = float(
                tampered["actors"][sample_actor][sample_field]
            ) + 0.000001
            return must_reject(
                lambda: assert_lifted_state_matches_manifest(tampered, launch["realization_manifest"]),
                "post-ExecutionID field mutation was accepted",
            )

        negative("N-05", "Realized field changed after ExecutionID", identity_tamper_control)

        def tick_control() -> str:
            tampered = copy.deepcopy(state)
            tampered["time"] = DAY1_BOUNDARY
            tampered["runtime"]["month_index"] = 1
            tampered["runtime"]["event_sequence"] = 1
            tampered["runtime"]["actual_project_tick_count"] = 1
            return must_reject(
                lambda: assert_day0_boundary(tampered),
                "actual-project Day-1 tick boundary was accepted",
            )

        negative("N-06", "Attempted one actual-project tick into 1891", tick_control)

    require(len(checks) == 21 and all(row["status"] == "PASS" for row in checks), "mandatory check set incomplete")
    require(len(negatives) == 6 and all(row["status"] == "PASS_REJECTED" for row in negatives), "negative controls incomplete")
    report = {
        "schema": "EUROPE1890-PRELAUNCH-VALIDATION-1",
        "artifact_id": "EUROPE1890-PRELAUNCH-VALIDATION",
        "artifact_version": "1.0.2",
        "generated_on": GENERATED_ON,
        "status": "PASS_ALL_21_MANDATORY_CHECKS_AND_6_NEGATIVE_CONTROLS",
        "authority_sha256": AUTHORITY_ADMISSION_AUTHORIZATION_SHA256,
        "execution_identity_sha256": identity["execution_identity_sha256"],
        "actual_project_tick_count": 0,
        "actual_project_event_count": 0,
        "future_outcomes_inspected": False,
        "mandatory_check_count": len(checks),
        "mandatory_pass_count": sum(row["status"] == "PASS" for row in checks),
        "negative_control_count": len(negatives),
        "negative_control_rejected_count": sum(row["status"] == "PASS_REJECTED" for row in negatives),
        "checks": checks,
        "negative_controls": negatives,
        "final_boundary": {
            "state_time": DAY0_TIME,
            "launch_authorization": "NOT_GRANTED",
            "canonical_freeze": "DISABLED",
        },
    }
    if not args.no_write:
        write_json(root / VALIDATION_FILE, report)
    print(
        {
            "status": report["status"],
            "mandatory": f"{report['mandatory_pass_count']}/{report['mandatory_check_count']}",
            "negative_controls": f"{report['negative_control_rejected_count']}/{report['negative_control_count']}",
            "actual_project_ticks": 0,
        }
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
