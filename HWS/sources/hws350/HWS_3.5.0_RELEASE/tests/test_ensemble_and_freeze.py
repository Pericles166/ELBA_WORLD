from __future__ import annotations

import copy
import json
from pathlib import Path

import numpy as np

from hws32.audit import audit_report
from hws32.canonical import select_joint_canonical
from hws32.ensemble import (
    ReducedOrderEnsemble,
    detailed_state_to_rom_initial,
    lift_realization_plan,
    replay_rom_candidate,
    replay_realization_plan,
)
from hws32.federates.economy import EconomyFederate
from hws32.federates.finance import FinanceFederate
from hws32.federates.fiscal import FiscalFederate
from hws32.freezegate import (
    FreezeEvidence,
    FreezeGateError,
    artifact_descriptor,
    evaluate_freeze_gate,
    freeze_certificate,
)
from hws32.integrity import partial_plan_coverage
from hws32.replay import replay_events
from hws32.state import canonical_json_hash


def test_rom_is_deterministic_and_features_preserve_country_identity(base_state):
    initial = detailed_state_to_rom_initial(base_state)
    scenario_hash = base_state["provenance"]["scenario_sha256"]
    first = ReducedOrderEnsemble(initial, initial, 300, seed=9, scenario_sha256=scenario_hash).run(12)
    second = ReducedOrderEnsemble(initial, initial, 300, seed=9, scenario_sha256=scenario_hash).run(12)
    assert np.array_equal(first.feature_matrix(), second.feature_matrix())

    swapped = copy.deepcopy(initial)
    swapped["A"]["real_gdp"], swapped["B"]["real_gdp"] = (
        swapped["B"]["real_gdp"],
        swapped["A"]["real_gdp"],
    )
    swapped_ensemble = ReducedOrderEnsemble(swapped, swapped, 1, seed=9, scenario_sha256=scenario_hash)
    assert not np.array_equal(first.feature_matrix()[0], swapped_ensemble.feature_matrix()[0])
    assert "country:A:real_gdp" in first.feature_names()


def test_selector_and_realization_plan_bind_actual_sample(base_state):
    initial = detailed_state_to_rom_initial(base_state)
    ensemble = ReducedOrderEnsemble(
        initial,
        initial,
        500,
        seed=12,
        scenario_sha256=base_state["provenance"]["scenario_sha256"],
    ).run(18)
    selector = select_joint_canonical(
        ensemble.feature_matrix(),
        ensemble.macrostate(),
        n_clusters=8,
        seed=12,
        feature_names=ensemble.feature_names(),
    )
    assert selector["actual_realization"] is True
    plan = ensemble.realization_plan(selector["sample_index"])
    document = plan.to_dict()
    assert document["schema"] == "HWS321-PARTIAL-ROM-PLAN-1"
    assert document["sample_index"] == selector["sample_index"]
    assert document["terminal_reference"] == ensemble.sample_state(selector["sample_index"])
    assert document["coverage"]["qualification_status"] == "NOT_QUALIFIED"
    assert document["coverage"]["parameters"]["registered_count"] == 77
    assert document["coverage"]["parameters"]["explicit_count"] == 6
    assert document["coverage"]["model_forms"]["registered_domain_count"] == 10
    assert document["coverage"]["model_forms"]["explicit_domain_count"] == 1
    base_state["epistemic"]["parameter_draw"]["actors.observation_noise"] = 0.123
    base_state["epistemic"]["model_forms"]["politics"] = "structural_pressure"
    prior_politics_form = base_state["epistemic"]["model_forms"]["politics"]
    lifted = lift_realization_plan(base_state, document)
    assert lifted["runtime"]["realization_id"] == document["realization_id"]
    assert lifted["runtime"]["realization_identity_scope"] == "PARTIAL_ROM_CANDIDATE"
    assert lifted["epistemic"]["parameter_draw"]["actors.observation_noise"] == 0.123
    assert lifted["epistemic"]["model_forms"]["politics"] == prior_politics_form
    assert all(
        lifted["epistemic"]["parameter_draw"][key] == value
        for key, value in document["parameter_draw"].items()
    )


def test_rom_candidate_replays_same_plan_through_detailed_engine(base_state):
    initial = detailed_state_to_rom_initial(base_state)
    ensemble = ReducedOrderEnsemble(
        initial,
        initial,
        80,
        seed=22,
        scenario_sha256=base_state["provenance"]["scenario_sha256"],
    ).run(6)
    plan = ensemble.realization_plan(7)
    core, report = replay_realization_plan(
        base_state,
        plan,
        [EconomyFederate(), FinanceFederate(), FiscalFederate()],
    )
    assert not report["passed"]
    assert report["noncanonical_execution_complete"]
    assert report["realization_integrity_status"] == "NOT_QUALIFIED"
    assert "same_counter_shock_addressing" not in report
    assert report["coverage"] == plan.to_dict()["coverage"]
    assert core.verify_full_replay()


def test_partial_plan_rejects_forged_coverage_claim(base_state):
    initial = detailed_state_to_rom_initial(base_state)
    plan = ReducedOrderEnsemble(
        initial,
        initial,
        4,
        seed=23,
        scenario_sha256=base_state["provenance"]["scenario_sha256"],
    ).run(1).realization_plan(0).to_dict()
    unsigned = {key: copy.deepcopy(value) for key, value in plan.items() if key != "plan_sha256"}
    unsigned["coverage"]["qualification_status"] = "QUALIFIED"
    unsigned["plan_sha256"] = canonical_json_hash(unsigned)
    with np.testing.assert_raises_regex(ValueError, "machine-computed coverage"):
        lift_realization_plan(base_state, unsigned)


def _write(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, sort_keys=True), encoding="utf-8")


def _valid_freeze_fixture(root: Path, base_state):
    initial = detailed_state_to_rom_initial(base_state)
    ensemble = ReducedOrderEnsemble(
        initial,
        initial,
        8,
        seed=31,
        scenario_sha256=base_state["provenance"]["scenario_sha256"],
        base_state=base_state,
    ).run(1)
    candidate = ensemble.rom_candidate(3)
    core, integrity = replay_rom_candidate(
        base_state,
        candidate,
        [EconomyFederate(), FinanceFederate(), FiscalFederate()],
    )
    assert integrity["identity_passed"]
    trace_bundle = {
        "schema": "HWS35-DETAILED-TRACE-BUNDLE-1",
        "scenario_manifest": candidate["realization_manifest"]["scenario"],
        "realization_manifest": candidate["realization_manifest"],
        "execution_manifest": integrity["execution_manifest"],
        "genesis_state": core.genesis_state,
        "state": core.state,
        "events": core.event_log,
        "contributions": core.contribution_log,
        "trace_manifest": core.trace_manifest(),
        "rng_access_trace": core.rng_access_trace.to_document(),
        "audit": audit_report(core.state, core._anchor_hash),
    }
    artifacts = {
        "release_manifest": {
            "version": "3.5.0",
            "canonical_accreditation": "TECHNICALLY_QUALIFIED_CANDIDATE_PENDING_GOVERNANCE",
        },
        "campaign_manifest": {"campaign_id": "C1", "status": "COMPLETE", "candidate_sample_index": 3},
        "scenario_state": base_state,
        "rom_candidate": candidate,
        "detailed_trace_bundle": trace_bundle,
        "evidence_coverage_report": {"fraction": 1.0, "missing": [], "registry_sha256": "1" * 64},
        "model_form_report": {"passed": True, "cases": 3},
        "epistemic_report": {"passed": True, "draws": 20},
        "rdm_report": {"passed": True, "cases": 20},
        "confidence_report": {
            "all_outputs_assigned": True,
            "model_internal_frequencies_labeled": True,
            "outputs": [{"id": "timeline", "historical_confidence": "HC-C"}],
        },
        "issue_ledger": {"issues": []},
    }
    descriptors = {}
    for artifact_id, content in artifacts.items():
        path = root / f"{artifact_id}.json"
        _write(path, content)
        descriptors[artifact_id] = artifact_descriptor(path, root)
    manifest = {
        "schema": "HWS35-FREEZE-MANIFEST-1",
        "campaign_id": "C1",
        "candidate": {
            "sample_index": 3,
            "realization_id": candidate["realization_id"],
        },
        "artifacts": descriptors,
        "approvals": [
            {"role": "simulation_owner", "approver": "owner", "decision": "approve", "timestamp": "2026-01-01T00:00:00Z"},
            {"role": "independent_reviewer", "approver": "reviewer", "decision": "approve", "timestamp": "2026-01-01T00:00:00Z"},
        ],
    }
    manifest_path = root / "freeze_manifest.json"
    _write(manifest_path, manifest)
    return manifest_path, descriptors


def test_freeze_gate_rejects_legacy_booleans_and_blocks_verified_artifacts(base_state, tmp_path):
    legacy = FreezeEvidence(*([True] * 10))
    assert not evaluate_freeze_gate(legacy)["passed"]
    manifest_path, _ = _valid_freeze_fixture(tmp_path, base_state)
    result = evaluate_freeze_gate(manifest_path)
    assert not result["passed"]
    assert result["missing"] == [
        "canonical_freeze_disabled_pending_europe_1890_capability_pack"
    ]


def test_freeze_gate_detects_artifact_tampering(base_state, tmp_path):
    manifest_path, descriptors = _valid_freeze_fixture(tmp_path, base_state)
    target = tmp_path / descriptors["detailed_trace_bundle"]["path"]
    target.write_text('{"passed": false}', encoding="utf-8")
    result = evaluate_freeze_gate(manifest_path)
    assert not result["passed"]
    assert any("hash mismatch" in item for item in result["missing"])


def test_certificate_issuance_rejects_forged_passed_result():
    with np.testing.assert_raises_regex(FreezeGateError, "cannot issue"):
        freeze_certificate({"passed": True, "campaign_id": "FORGED"})


def test_selector_records_deterministic_algorithm_and_dependency_provenance(base_state):
    initial = detailed_state_to_rom_initial(base_state)
    ensemble = ReducedOrderEnsemble(
        initial,
        initial,
        500,
        seed=341,
        scenario_sha256=base_state["provenance"]["scenario_sha256"],
    ).run(18)
    kwargs = dict(
        n_clusters=8,
        seed=341,
        feature_names=ensemble.feature_names(),
    )
    first = select_joint_canonical(ensemble.feature_matrix(), ensemble.macrostate(), **kwargs)
    second = select_joint_canonical(ensemble.feature_matrix(), ensemble.macrostate(), **kwargs)
    assert first["sample_index"] == second["sample_index"]
    assert first["selector_algorithm_sha256"] == second["selector_algorithm_sha256"]
    assert set(first["selector_environment"]) == {"numpy", "scikit_learn"}
