from __future__ import annotations

import copy

import pytest

from hws32.core import Federate, HWS32Core
from hws32.ensemble import ReducedOrderEnsemble, detailed_state_to_rom_initial, replay_rom_candidate
from hws32.federates.economy import EconomyFederate
from hws32.federates.finance import FinanceFederate
from hws32.federates.fiscal import FiscalFederate
from hws32.identity import (
    build_execution_manifest,
    build_realization_manifest,
    build_scenario_manifest,
    lift_realization_manifest,
    validate_execution_manifest,
    validate_realization_manifest,
    validate_scenario_manifest,
)
from hws32.rng import (
    DuplicateRandomAccessError,
    RNGAccessTrace,
    RandomGateway,
    UnregisteredRandomProcessError,
    validate_rng_access_trace,
)
from hws32.state import canonical_json_hash


def test_scenario_and_realization_id_cover_complete_world_inputs(base_state):
    scenario = build_scenario_manifest(base_state, months=12)
    manifest = build_realization_manifest(
        base_state,
        scenario,
        master_seed=33,
        sample_index=4,
    )
    assert manifest["schema"] == "HWS35-REALIZATION-MANIFEST-1"
    assert len(manifest["parameters"]) == 77
    assert len(manifest["model_forms"]) == 10
    assert manifest["coverage"]["complete"] is True
    assert validate_realization_manifest(manifest)["passed"]

    changed = build_realization_manifest(
        base_state,
        scenario,
        master_seed=33,
        sample_index=4,
        parameter_overrides={"economy.output_adjustment": 0.51},
    )
    assert changed["realization_id"] != manifest["realization_id"]

    changed_state = copy.deepcopy(base_state)
    changed_state["structural"]["countries"]["A"]["economy"]["real_gdp"] += 1.0
    assert build_scenario_manifest(changed_state, months=12)["scenario_id"] != scenario["scenario_id"]
    assert build_scenario_manifest(base_state, months=13)["scenario_id"] != scenario["scenario_id"]


def test_manifest_rejects_omission_unknown_form_and_hash_tamper(base_state):
    scenario = build_scenario_manifest(base_state, months=2)
    manifest = build_realization_manifest(base_state, scenario, master_seed=1, sample_index=0)

    missing = copy.deepcopy(manifest)
    missing["parameters"].pop("economy.output_adjustment")
    with pytest.raises(ValueError, match="parameter coverage"):
        validate_realization_manifest(missing)

    unknown_form = copy.deepcopy(manifest)
    unknown_form["model_forms"]["economy"] = "invented_form"
    with pytest.raises(ValueError, match="model form"):
        validate_realization_manifest(unknown_form)

    tampered = copy.deepcopy(manifest)
    tampered["parameters"]["economy.output_adjustment"] = 0.51
    with pytest.raises(ValueError, match="realization_id"):
        validate_realization_manifest(tampered)

    semantic_tamper = copy.deepcopy(manifest)
    semantic_tamper["actor_policy"]["actor_configuration_sha256"] = "0" * 64
    unsigned = {
        key: value for key, value in semantic_tamper.items() if key != "realization_id"
    }
    semantic_tamper["realization_id"] = canonical_json_hash(unsigned)
    with pytest.raises(ValueError, match="actor-policy"):
        validate_realization_manifest(semantic_tamper)

    injected_claim = copy.deepcopy(manifest)
    injected_claim["canonical"] = True
    unsigned = {
        key: value for key, value in injected_claim.items() if key != "realization_id"
    }
    injected_claim["realization_id"] = canonical_json_hash(unsigned)
    with pytest.raises(ValueError, match="field coverage"):
        validate_realization_manifest(injected_claim)


def test_execution_ids_differ_by_fidelity_but_share_realization(base_state):
    scenario = build_scenario_manifest(base_state, months=6)
    manifest = build_realization_manifest(base_state, scenario, master_seed=8, sample_index=2)
    rom = build_execution_manifest(manifest, fidelity="ROM", federates=["REDUCED_ORDER_ENSEMBLE"])
    detailed = build_execution_manifest(
        manifest,
        fidelity="DETAILED",
        federates=[EconomyFederate(), FinanceFederate(), FiscalFederate()],
    )
    assert rom["realization_id"] == detailed["realization_id"] == manifest["realization_id"]
    assert rom["execution_id"] != detailed["execution_id"]


@pytest.mark.parametrize(
    "field",
    [
        "agency_semantics_registry_sha256",
        "action_semantics_registry_sha256",
        "treaty_clause_registry_sha256",
        "adapter_registry_sha256",
    ],
)
def test_scenario_rejects_forged_historical_agency_registry_identity(base_state, field):
    scenario = build_scenario_manifest(base_state, months=2)
    scenario[field] = "0" * 64
    scenario["scenario_id"] = canonical_json_hash(
        {key: value for key, value in scenario.items() if key != "scenario_id"}
    )
    with pytest.raises(ValueError, match="semantics-registry identity"):
        validate_scenario_manifest(scenario)


def test_execution_rejects_forged_historical_agency_engine_semantics(base_state):
    scenario = build_scenario_manifest(base_state, months=2)
    realization = build_realization_manifest(
        base_state, scenario, master_seed=34, sample_index=0
    )
    execution = build_execution_manifest(
        realization, fidelity="DETAILED", federates=[EconomyFederate()]
    )
    execution["engine_semantics"]["treaty_clause_registry_sha256"] = "0" * 64
    execution["execution_id"] = canonical_json_hash(
        {key: value for key, value in execution.items() if key != "execution_id"}
    )
    with pytest.raises(ValueError, match="engine-semantics identity"):
        validate_execution_manifest(execution, realization)


def test_lifting_installs_complete_epistemic_identity(base_state):
    scenario = build_scenario_manifest(base_state, months=3)
    manifest = build_realization_manifest(
        base_state,
        scenario,
        master_seed=9,
        sample_index=1,
        parameter_overrides={"actors.observation_noise": 0.123},
        model_form_overrides={"politics": "structural_pressure"},
    )
    lifted = lift_realization_manifest(base_state, manifest)
    assert lifted["runtime"]["realization_id"] == manifest["realization_id"]
    assert lifted["runtime"]["realization_identity_scope"] == "COMPLETE"
    assert lifted["epistemic"]["parameter_draw"] == manifest["parameters"]
    assert lifted["epistemic"]["model_forms"] == manifest["model_forms"]


def test_semantic_rng_is_random_access_traced_and_fail_closed(base_state):
    scenario = build_scenario_manifest(base_state, months=2)
    manifest = build_realization_manifest(base_state, scenario, master_seed=10, sample_index=3)
    first_trace = RNGAccessTrace("DETAILED", manifest["realization_id"])
    first = RandomGateway(manifest, 1, "ECONOMY", first_trace)
    value_a = first.for_entity("A", "output").normal(0.0, 0.1)

    second_trace = RNGAccessTrace("DETAILED", manifest["realization_id"])
    second = RandomGateway(manifest, 1, "ECONOMY", second_trace)
    value_b = second.for_entity("A", "output").normal(0.0, 0.1)
    assert value_a == value_b
    assert first_trace.to_document()["accesses"] == second_trace.to_document()["accesses"]

    unrelated = RandomGateway(manifest, 1, "FINANCE", first_trace)
    unrelated.for_entity("B", "stress").normal(0.0, 0.1)
    transition = RandomGateway(manifest, 1, "POLITICAL_TRANSITION", first_trace)
    assert transition.for_entity("A", "transition_outcome").choice(2, p=[0.4, 0.6]) in {0, 1}
    contingency = RandomGateway(manifest, 1, "CONTINGENCY", first_trace)
    assert 0.0 < contingency.for_entity("event-1", "hazard").random() < 1.0
    third = RandomGateway(manifest, 1, "ECONOMY", RNGAccessTrace("DETAILED", manifest["realization_id"]))
    assert third.for_entity("A", "output").normal(0.0, 0.1) == value_a

    with pytest.raises(UnregisteredRandomProcessError):
        RandomGateway(manifest, 1, "UNKNOWN", first_trace).for_entity("A", "x")

    validate_rng_access_trace(first_trace.to_document(), realization_id=manifest["realization_id"])
    duplicate_gateway = RandomGateway(manifest, 1, "ECONOMY", first_trace)
    with pytest.raises(DuplicateRandomAccessError):
        duplicate_gateway.for_entity("A", "output").normal()

    tampered_trace = copy.deepcopy(first_trace.to_document())
    tampered_trace["accesses"][0]["primitive_value_sha256"] = "0" * 64
    with pytest.raises(ValueError, match="trace hash"):
        validate_rng_access_trace(tampered_trace)


def test_rom_candidate_and_detailed_share_full_identity_and_exact_primitives(base_state):
    initial = detailed_state_to_rom_initial(base_state)
    ensemble = ReducedOrderEnsemble(
        initial,
        initial,
        40,
        seed=22,
        scenario_sha256=base_state["provenance"]["scenario_sha256"],
        base_state=base_state,
    ).run(6)
    candidate = ensemble.rom_candidate(7)
    assert candidate["realization_manifest"]["coverage"]["complete"] is True
    core, report = replay_rom_candidate(
        base_state,
        candidate,
        [EconomyFederate(), FinanceFederate(), FiscalFederate()],
    )
    assert report["passed"], report
    assert report["same_realization_id"]
    assert report["same_parameter_values"]
    assert report["same_model_forms"]
    assert report["rng_coupling"]["passed"]
    assert report["rng_coupling"]["shared_access_count"] == 24
    assert core.trace_manifest()["execution_id"] == report["execution_manifest"]["execution_id"]
    assert len(core.trace_manifest()["trace_id"]) == 64

    forged = copy.deepcopy(candidate)
    forged["terminal_reference"]["A"]["real_gdp"] += 1.0
    unsigned = {key: value for key, value in forged.items() if key != "candidate_sha256"}
    forged["candidate_sha256"] = canonical_json_hash(unsigned)
    from hws32.ensemble import validate_rom_candidate

    with pytest.raises(ValueError, match="selected ensemble row"):
        validate_rom_candidate(forged, base_state=base_state)


def test_manifest_bound_core_rejects_state_and_execution_substitution(base_state):
    scenario = build_scenario_manifest(base_state, months=1)
    manifest = build_realization_manifest(base_state, scenario, master_seed=17, sample_index=0)
    lifted = lift_realization_manifest(base_state, manifest)
    execution = build_execution_manifest(
        manifest,
        fidelity="DETAILED",
        federates=[EconomyFederate(), FinanceFederate()],
    )

    changed = copy.deepcopy(lifted)
    changed["structural"]["countries"]["A"]["economy"]["real_gdp"] += 1.0
    with pytest.raises(ValueError, match="lifted state"):
        HWS32Core(
            changed,
            master_seed=17,
            realization_manifest=manifest,
            execution_manifest=execution,
        )

    with pytest.raises(ValueError, match="master seed"):
        HWS32Core(
            lifted,
            master_seed=18,
            realization_manifest=manifest,
            execution_manifest=execution,
        )

    core = HWS32Core(
        lifted,
        master_seed=17,
        realization_manifest=manifest,
        execution_manifest=execution,
    )
    with pytest.raises(ValueError, match="executed federates"):
        core.run([EconomyFederate()], 1)


def test_rng_trace_rolls_back_with_failed_month_transaction(base_state):
    class FailingEconomy(Federate):
        name = "ECONOMY"
        domain = "economy"

        def step(self, state, rng, context):
            rng.for_entity("A", "output").normal()
            raise RuntimeError("deliberate failure")

    scenario = build_scenario_manifest(base_state, months=1)
    manifest = build_realization_manifest(base_state, scenario, master_seed=19, sample_index=0)
    lifted = lift_realization_manifest(base_state, manifest)
    federates = [FailingEconomy()]
    execution = build_execution_manifest(
        manifest,
        fidelity="DETAILED",
        federates=federates,
    )
    core = HWS32Core(
        lifted,
        master_seed=19,
        realization_manifest=manifest,
        execution_manifest=execution,
    )
    with pytest.raises(RuntimeError, match="deliberate failure"):
        core.run(federates, 1)
    assert core.event_log == []
    assert core.rng_access_trace.to_document()["accesses"] == []
