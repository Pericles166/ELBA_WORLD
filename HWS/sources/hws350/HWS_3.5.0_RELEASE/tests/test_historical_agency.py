from __future__ import annotations

import copy

import pytest

from hws32.adapters import (
    AdapterContract,
    SpecialistKernelAdapter,
    SpecialistKernelResult,
    execute_specialist_adapter,
)
from hws32.agency import (
    apply_lifecycle_event,
    cast_ballot,
    effective_authority,
    submit_proposal,
    validate_agency_state,
)
from hws32.bootstrap import bootstrap_from_anchor
from hws32.core import HWS32Core
from hws32.federates import DEFAULT_FEDERATES
from hws32.federates.agency import (
    AuthorizedActionExecutionFederate,
    InstitutionProposalFederate,
    InstitutionProcedureFederate,
)
from hws32.federates.multilateral import (
    MultilateralConflictFederate,
    MultilateralDiplomacyFederate,
)
from hws32.identity import build_realization_manifest, build_scenario_manifest
from hws32.multilateral import (
    apply_crisis_action,
    create_crisis,
    evaluate_treaty_event,
    ratify_treaty,
    register_treaty,
    visible_treaty_view,
)
from hws32.rng import RNGRegistry
from hws32.state import canonical_json_hash


def _context(month: int = 1) -> dict:
    return {
        "month_index": month,
        "realization_id": "TEST",
        "adapter_validation_artifacts": {
            "synthetic-logistics": "3" * 64,
            "synthetic-failing-logistics": "3" * 64,
        },
    }


def _three_state() -> dict:
    anchor = {
        "schema_version": "HWS32-ANCHOR-1",
        "canonical": False,
        "freeze_point": "1890-01-31T24:00:00",
        "major_states": {"A": {}, "B": {}, "C": {}},
    }
    priors = {
        "scenario_id": "HWS34-TEST-THREE-STATE",
        "countries": {name: {} for name in ("A", "B", "C")},
        "world": {
            "diplomatic_edges": [
                {"a": "A", "b": "B", "trust": 0.4, "threat": 0.5, "territorial_dispute": 0.2},
                {"a": "A", "b": "C", "trust": 0.7, "threat": 0.1, "territorial_dispute": 0.0},
                {"a": "B", "b": "C", "trust": 0.45, "threat": 0.35, "territorial_dispute": 0.0},
            ]
        },
    }
    return bootstrap_from_anchor(anchor, priors, realization_id="TEST")


def _treaty() -> dict:
    return {
        "schema": "HWS34-MULTILATERAL-TREATY-1",
        "treaty_id": "ABC-SECURITY",
        "title": "Synthetic three-party security convention",
        "parties": ["A", "B", "C"],
        "legal_status": "signed",
        "signatures": {"A": True, "B": True, "C": True},
        "ratifications": {"A": False, "B": False, "C": False},
        "clauses": [
            {
                "clause_id": "public-nonaggression",
                "clause_type": "non_aggression",
                "visibility": {"kind": "public"},
                "obligors": ["A", "B", "C"],
                "beneficiaries": ["A", "B", "C"],
                "trigger": {"event_type": "armed_attack"},
                "response": {"action": "refrain_from_attack"},
                "mandatory": True,
            },
            {
                "clause_id": "secret-a-c-defense",
                "clause_type": "mutual_defense",
                "visibility": {"kind": "restricted", "countries": ["A", "C"]},
                "obligors": ["C"],
                "beneficiaries": ["A"],
                "trigger": {"event_type": "armed_attack", "target_any_of": ["A"]},
                "response": {"action": "collective_defense", "side": "A"},
                "mandatory": True,
            },
        ],
        "credibility": {"A": 1.0, "B": 1.0, "C": 1.0},
        "breach_ledger": [],
        "interpretation_disputes": [],
        "history": [],
    }


def test_default_agency_ontology_is_separated_and_referentially_closed(base_state):
    agency = base_state["agency"]
    assert agency["profile_status"] == "SYNTHETIC_SMOKE_ONLY"
    assert agency["persons"] and agency["offices"] and agency["institutions"]
    assert agency["factions"] and agency["organizations"] and agency["authority_edges"]
    assert validate_agency_state(agency, base_state["actors"], {"A", "B"}) == []
    for actor in base_state["actors"].values():
        assert actor["person_id"] in agency["persons"]
        assert actor["office_id"] in agency["offices"]


def test_scenario_and_realization_identity_bind_complete_agency_state(base_state):
    first = build_scenario_manifest(base_state, months=12)
    assert first["initial_agency_state_sha256"] == canonical_json_hash(base_state["agency"])
    changed = copy.deepcopy(base_state)
    changed["agency"]["persons"]["A::person::government"]["status"] = "inactive"
    second = build_scenario_manifest(changed, months=12)
    assert second["scenario_id"] != first["scenario_id"]
    realization = build_realization_manifest(base_state, first, master_seed=34, sample_index=0)
    assert realization["actor_policy"]["agency_configuration_sha256"] == canonical_json_hash(
        base_state["agency"]
    )
    assert len(realization["actor_policy"]["procedure_registry_sha256"]) == 64


def test_action_cannot_change_true_state_before_institutional_authorization(base_state):
    state = copy.deepcopy(base_state)
    before = state["structural"]["countries"]["A"].get("policy", {}).get("fiscal_stance", 0.0)
    proposal = submit_proposal(
        state,
        "A::government",
        {"type": "stimulate", "target": "A", "intensity": 0.8},
        "A::procedure::cabinet",
        month_index=1,
    )
    state, _ = AuthorizedActionExecutionFederate().step(
        state,
        RNGRegistry(1, "TEST").scope("month", 1, "federate", "AUTHORIZED_ACTION_EXECUTION"),
        _context(),
    )
    assert proposal["status"] == "proposed"
    assert state["structural"]["countries"]["A"].get("policy", {}).get("fiscal_stance", 0.0) == before


def test_propose_authorize_execute_effect_pipeline_is_auditable(base_state):
    state = copy.deepcopy(base_state)
    proposal = submit_proposal(
        state,
        "A::government",
        {"type": "stimulate", "target": "A", "intensity": 0.8},
        "A::procedure::cabinet",
        month_index=1,
    )
    cast_ballot(state, proposal["proposal_id"], "A::government", "approve", month_index=1)
    state, authorization_events = InstitutionProcedureFederate().step(
        state,
        RNGRegistry(2, "TEST").scope("month", 1, "federate", "INSTITUTION_PROCEDURE"),
        _context(),
    )
    assert state["agency"]["proposal_ledger"][proposal["proposal_id"]]["status"] == "authorized"
    state, execution_events = AuthorizedActionExecutionFederate().step(
        state,
        RNGRegistry(2, "TEST").scope("month", 1, "federate", "AUTHORIZED_ACTION_EXECUTION"),
        _context(),
    )
    resolved = state["agency"]["proposal_ledger"][proposal["proposal_id"]]
    assert resolved["status"] == "effect_applied"
    assert [entry["stage"] for entry in resolved["stage_history"]] == [
        "proposed",
        "authorized",
        "executed",
        "effect_applied",
    ]
    assert state["structural"]["countries"]["A"]["policy"]["fiscal_stance"] > 0
    assert authorization_events and execution_events


def test_terminal_proposals_fold_into_tamper_evident_archive_next_month(base_state):
    state = copy.deepcopy(base_state)
    proposal = submit_proposal(
        state,
        "A::government",
        {"type": "stimulate", "target": "A", "intensity": 0.8},
        "A::procedure::cabinet",
        month_index=1,
    )
    cast_ballot(state, proposal["proposal_id"], "A::government", "approve", month_index=1)
    state, _ = InstitutionProcedureFederate().step(
        state,
        RNGRegistry(2, "TEST").scope("month", 1, "federate", "INSTITUTION_PROCEDURE"),
        _context(1),
    )
    state, _ = AuthorizedActionExecutionFederate().step(
        state,
        RNGRegistry(2, "TEST").scope("month", 1, "federate", "AUTHORIZED_ACTION_EXECUTION"),
        _context(1),
    )
    assert state["agency"]["proposal_ledger"][proposal["proposal_id"]]["status"] == "effect_applied"

    archived_state, _ = InstitutionProposalFederate().step(
        state,
        RNGRegistry(2, "TEST").scope("month", 2, "federate", "INSTITUTION_PROPOSAL"),
        _context(2),
    )
    assert proposal["proposal_id"] not in archived_state["agency"]["proposal_ledger"]
    assert archived_state["agency"]["proposal_archive_count"] == 1
    assert len(archived_state["agency"]["proposal_archive_hash"]) == 64


def test_veto_holder_can_reject_force_authorization(base_state):
    state = copy.deepcopy(base_state)
    proposal = submit_proposal(
        state,
        "A::government",
        {"type": "mobilize", "target": "B", "intensity": 0.9},
        "A::procedure::security_council",
        month_index=1,
    )
    cast_ballot(state, proposal["proposal_id"], "A::government", "approve", month_index=1)
    cast_ballot(state, proposal["proposal_id"], "A::military", "reject", month_index=1)
    state, _ = InstitutionProcedureFederate().step(
        state,
        RNGRegistry(3, "TEST").scope("month", 1, "federate", "INSTITUTION_PROCEDURE"),
        _context(),
    )
    assert state["agency"]["proposal_ledger"][proposal["proposal_id"]]["status"] == "rejected"
    assert state["structural"]["countries"]["A"]["military"]["mobilization"] == pytest.approx(0.15)


def test_office_transfer_and_faction_lifecycle_change_power_without_rewriting_person(base_state):
    state = copy.deepcopy(base_state)
    new_person = {
        "person_id": "A::person::successor",
        "country": "A",
        "status": "active",
        "actor_id": None,
        "attributes": {},
    }
    apply_lifecycle_event(
        state,
        {"event_type": "create_entity", "entity_kind": "person", "record": new_person},
        month_index=2,
    )
    old_holder = state["agency"]["offices"]["A::office::head_of_government"]["holder_id"]
    assert effective_authority(state["agency"], old_holder, "budget", 2) > 0
    apply_lifecycle_event(
        state,
        {
            "event_type": "transfer_office",
            "office_id": "A::office::head_of_government",
            "new_holder_id": "A::person::successor",
        },
        month_index=2,
    )
    assert effective_authority(state["agency"], old_holder, "budget", 2) == 0
    assert effective_authority(state["agency"], "A::person::successor", "budget", 2) > 0
    apply_lifecycle_event(
        state,
        {
            "event_type": "split_faction",
            "source_faction_id": "A::faction::government",
            "new_faction": {
                "faction_id": "A::faction::reformers",
                "country": "A",
                "status": "active",
                "members": ["A::person::successor"],
                "seat_share": 0.1,
            },
        },
        month_index=3,
    )
    apply_lifecycle_event(
        state,
        {
            "event_type": "merge_factions",
            "source_faction_ids": ["A::faction::government", "A::faction::reformers"],
            "new_faction": {
                "faction_id": "A::faction::governing_bloc",
                "country": "A",
                "status": "active",
                "members": [old_holder, "A::person::successor"],
                "seat_share": 0.65,
            },
        },
        month_index=4,
    )
    assert validate_agency_state(state["agency"], state["actors"], {"A", "B"}) == []


def test_secret_treaty_clause_is_visible_only_to_authorized_countries():
    state = _three_state()
    treaty = register_treaty(state, _treaty(), month_index=1)
    public_view = visible_treaty_view(treaty, "B")
    secret_view = visible_treaty_view(treaty, "C")
    assert [clause["clause_id"] for clause in public_view["clauses"]] == ["public-nonaggression"]
    assert {clause["clause_id"] for clause in secret_view["clauses"]} == {
        "public-nonaggression",
        "secret-a-c-defense",
    }
    assert "secret-a-c-defense" not in canonical_json_hash(public_view)


def test_conditional_treaty_obligation_breach_and_alliance_intervention():
    state = _three_state()
    register_treaty(state, _treaty(), month_index=1)
    for party in ("A", "B", "C"):
        ratify_treaty(state, "ABC-SECURITY", party, month_index=2)
    assert state["structural"]["world"]["multilateral_treaties"]["ABC-SECURITY"]["legal_status"] == "effective"
    create_crisis(state, "CRISIS-1", participants={"A": "defender", "B": "challenger"}, issues=["frontier"], month_index=3)
    result = evaluate_treaty_event(
        state,
        {"event_type": "armed_attack", "actor": "B", "target": "A", "crisis_id": "CRISIS-1"},
        month_index=3,
    )
    assert any(item["party"] == "C" and item["action"] == "collective_defense" for item in result["obligations"])
    assert any(item["party"] == "B" for item in result["breaches"])
    apply_crisis_action(
        state,
        {"type": "intervene", "actor": "C", "crisis_id": "CRISIS-1", "side": "A"},
        month_index=4,
    )
    crisis = state["structural"]["world"]["crises"]["CRISIS-1"]
    assert crisis["participants"] == {"A": "defender", "B": "challenger", "C": "A"}


def test_multilateral_crisis_supports_ultimatum_mediation_and_peace_conference():
    state = _three_state()
    create_crisis(state, "CRISIS-2", participants={"A": "side_a", "B": "side_b"}, issues=["debt", "border"], month_index=1)
    apply_crisis_action(state, {"type": "issue_ultimatum", "actor": "A", "target": "B", "crisis_id": "CRISIS-2", "deadline_month": 3}, 1)
    apply_crisis_action(state, {"type": "mediate", "actor": "C", "crisis_id": "CRISIS-2"}, 2)
    apply_crisis_action(state, {"type": "open_hostilities", "actor": "B", "target": "A", "crisis_id": "CRISIS-2"}, 3)
    apply_crisis_action(state, {"type": "convene_peace_conference", "actor": "C", "crisis_id": "CRISIS-2"}, 4)
    crisis = state["structural"]["world"]["crises"]["CRISIS-2"]
    assert "C" in crisis["mediators"]
    assert crisis["status"] == "peace_conference"
    assert [item["to"] for item in crisis["history"]] == [
        "ultimatum",
        "mediation",
        "armed_conflict",
        "peace_conference",
    ]


def _authorize_and_execute(state: dict, actor_id: str, action: dict, month: int) -> str:
    proposal = submit_proposal(state, actor_id, action, month_index=month)
    cast_ballot(state, proposal["proposal_id"], actor_id, "approve", month_index=month)
    state, _ = InstitutionProcedureFederate().step(
        state,
        RNGRegistry(34, "TEST").scope(
            "month", month, "federate", "INSTITUTION_PROCEDURE"
        ),
        _context(month),
    )
    state, _ = AuthorizedActionExecutionFederate().step(
        state,
        RNGRegistry(34, "TEST").scope(
            "month", month, "federate", "AUTHORIZED_ACTION_EXECUTION"
        ),
        _context(month),
    )
    status = state["agency"]["proposal_ledger"][proposal["proposal_id"]]["status"]
    if action.get("type") in {
        "mediate", "issue_ultimatum", "sign_treaty", "ratify_treaty",
        "invoke_alliance", "convene_peace_conference", "accept_settlement",
        "offer_separate_peace", "accept_separate_peace", "intervene",
        "open_hostilities", "armistice",
    }:
        assert status == "executed"
    else:
        assert status == "effect_applied"
    return proposal["proposal_id"]


def test_authorized_diplomacy_and_force_actions_enter_multilateral_state_machines():
    state = _three_state()
    treaty = register_treaty(state, _treaty(), month_index=1)
    crisis = create_crisis(
        state,
        "CRISIS-ROUTED",
        participants={"A": "side_a", "B": "side_b"},
        issues=["frontier"],
        month_index=1,
    )
    ultimatum_proposal = _authorize_and_execute(
        state,
        "A::government",
        {
            "type": "issue_ultimatum",
            "target": "B",
            "intensity": 0.8,
            "crisis_id": crisis["crisis_id"],
            "deadline_month": 3,
        },
        1,
    )
    state, diplomatic_events = MultilateralDiplomacyFederate().step(
        state,
        RNGRegistry(34, "TEST").scope(
            "month", 1, "federate", "MULTILATERAL_DIPLOMACY"
        ),
        _context(1),
    )
    assert state["structural"]["world"]["crises"][crisis["crisis_id"]]["status"] == "ultimatum"
    assert any(event["actor"] == ultimatum_proposal for event in diplomatic_events)
    assert state["agency"]["proposal_ledger"][ultimatum_proposal]["status"] == "effect_applied"

    for party in ("A", "B", "C"):
        ratify_treaty(state, treaty["treaty_id"], party, month_index=2)
    hostilities_proposal = _authorize_and_execute(
        state,
        "B::military",
        {
            "type": "open_hostilities",
            "target": "A",
            "intensity": 0.9,
            "crisis_id": crisis["crisis_id"],
        },
        2,
    )
    state, force_events = MultilateralConflictFederate().step(
        state,
        RNGRegistry(34, "TEST").scope(
            "month", 2, "federate", "MULTILATERAL_CONFLICT"
        ),
        _context(2),
    )
    routed = state["structural"]["world"]["crises"][crisis["crisis_id"]]
    assert routed["status"] == "armed_conflict"
    assert any(event["actor"] == hostilities_proposal for event in force_events)
    assert state["agency"]["proposal_ledger"][hostilities_proposal]["status"] == "effect_applied"
    routed_treaty = state["structural"]["world"]["multilateral_treaties"][treaty["treaty_id"]]
    assert any(item["party"] == "B" for item in routed_treaty["breach_ledger"])
    assert any(
        item["party"] == "C"
        for item in state["structural"]["world"]["treaty_obligations"]
    )


def test_illegal_crisis_transition_is_atomic():
    state = _three_state()
    create_crisis(
        state,
        "CRISIS-CLOSED",
        participants={"A": "side_a", "B": "side_b"},
        issues=["frontier"],
        month_index=1,
    )
    apply_crisis_action(
        state,
        {
            "type": "accept_settlement",
            "actor": "A",
            "crisis_id": "CRISIS-CLOSED",
            "accepted_by": ["A"],
        },
        1,
    )
    apply_crisis_action(
        state,
        {
            "type": "accept_settlement",
            "actor": "B",
            "crisis_id": "CRISIS-CLOSED",
            "accepted_by": ["B"],
        },
        1,
    )
    before = canonical_json_hash(state["structural"]["world"]["crises"]["CRISIS-CLOSED"])
    with pytest.raises(ValueError, match="illegal crisis transition"):
        apply_crisis_action(
            state,
            {
                "type": "open_hostilities",
                "actor": "A",
                "target": "B",
                "crisis_id": "CRISIS-CLOSED",
            },
            2,
        )
    assert canonical_json_hash(state["structural"]["world"]["crises"]["CRISIS-CLOSED"]) == before


def test_settlement_requires_each_participant_approval_and_rejects_forged_consensus():
    state = _three_state()
    create_crisis(
        state,
        "CRISIS-CONSENSUS",
        participants={"A": "side_a", "B": "side_b"},
        issues=["frontier"],
        month_index=1,
    )
    before = canonical_json_hash(state["structural"]["world"]["crises"]["CRISIS-CONSENSUS"])
    with pytest.raises(ValueError, match="only its own actor"):
        apply_crisis_action(
            state,
            {
                "type": "accept_settlement",
                "actor": "A",
                "crisis_id": "CRISIS-CONSENSUS",
                "accepted_by": ["A", "B"],
                "terms": ["status_quo"],
            },
            2,
        )
    assert canonical_json_hash(state["structural"]["world"]["crises"]["CRISIS-CONSENSUS"]) == before
    apply_crisis_action(
        state,
        {
            "type": "accept_settlement",
            "actor": "A",
            "crisis_id": "CRISIS-CONSENSUS",
            "accepted_by": ["A"],
            "terms": ["status_quo"],
        },
        2,
    )
    assert state["structural"]["world"]["crises"]["CRISIS-CONSENSUS"]["status"] == "dispute"
    apply_crisis_action(
        state,
        {
            "type": "accept_settlement",
            "actor": "B",
            "crisis_id": "CRISIS-CONSENSUS",
            "accepted_by": ["B"],
            "terms": ["status_quo"],
        },
        3,
    )
    assert state["structural"]["world"]["crises"]["CRISIS-CONSENSUS"]["status"] == "settled"


def test_authorized_treaty_signature_cannot_claim_another_party():
    state = _three_state()
    draft = _treaty()
    draft["legal_status"] = "draft"
    draft["signatures"] = {party: False for party in draft["parties"]}
    _authorize_and_execute(
        state,
        "A::government",
        {
            "type": "sign_treaty",
            "target": "B",
            "intensity": 1.0,
            "party": "B",
            "treaty_id": draft["treaty_id"],
            "treaty": draft,
        },
        1,
    )
    before = canonical_json_hash(state["structural"]["world"]["multilateral_treaties"])
    with pytest.raises(ValueError, match="only for itself"):
        MultilateralDiplomacyFederate().step(
            state,
            RNGRegistry(34, "TEST").scope(
                "month", 1, "federate", "MULTILATERAL_DIPLOMACY"
            ),
            _context(1),
        )
    assert canonical_json_hash(state["structural"]["world"]["multilateral_treaties"]) == before


def test_invalid_authorized_multilateral_action_rolls_back_whole_core_month():
    state = _three_state()
    draft = _treaty()
    draft["legal_status"] = "draft"
    draft["signatures"] = {party: False for party in draft["parties"]}
    state["actors"]["A::government"]["current_action"] = {
        "type": "sign_treaty",
        "target": "B",
        "intensity": 1.0,
        "party": "B",
        "treaty_id": draft["treaty_id"],
        "treaty": draft,
    }
    before = copy.deepcopy(state)
    core = HWS32Core(state, master_seed=34)
    with pytest.raises(ValueError, match="only for itself"):
        core.tick(
            [
                InstitutionProposalFederate(),
                InstitutionProcedureFederate(),
                AuthorizedActionExecutionFederate(),
                MultilateralDiplomacyFederate(),
            ]
        )
    assert core.state == before
    assert core.event_log == []


def test_specialist_adapter_is_schema_bound_and_cannot_patch_undeclared_state(base_state):
    adapter_contract = AdapterContract(
        adapter_id="synthetic-logistics",
        domain="logistics",
        version="1",
        input_paths=("structural.countries.*.infrastructure",),
        output_paths=("structural.countries.A.military.readiness",),
        event_types=("logistics_assessment",),
        conservation_rules=("bounded_0_1",),
        input_schema_sha256="1" * 64,
        output_schema_sha256="2" * 64,
        validation_artifact_sha256="3" * 64,
        canonical_status="qualified_contract",
    )

    observed_inputs = []

    class GoodAdapter(SpecialistKernelAdapter):
        contract = adapter_contract

        def available(self, state, context):
            return True

        def run(self, state, rng, context):
            observed_inputs.append(state)
            return SpecialistKernelResult(
                state_patch={"structural.countries.A.military.readiness": 0.7},
                events=[{"event_type": "logistics_assessment", "causal_sources": ["rail_capacity"]}],
                diagnostics={"conservation": {"bounded_0_1": True}},
            )

    result = execute_specialist_adapter(GoodAdapter(), copy.deepcopy(base_state), None, _context())
    assert result.state_patch == {"structural.countries.A.military.readiness": 0.7}
    assert set(observed_inputs[0]) == {"structural"}
    assert set(observed_inputs[0]["structural"]["countries"]["A"]) == {"infrastructure"}
    assert "actors" not in observed_inputs[0]
    assert "agency" not in observed_inputs[0]

    class BadAdapter(GoodAdapter):
        def run(self, state, rng, context):
            return SpecialistKernelResult(
                state_patch={"canonical_anchor.freeze_point": "FORGED"},
                events=[],
                diagnostics={"conservation": {"bounded_0_1": True}},
            )

    with pytest.raises(ValueError, match="undeclared output path"):
        execute_specialist_adapter(BadAdapter(), copy.deepcopy(base_state), None, _context())

    class CrossLevelAdapter(GoodAdapter):
        def run(self, state, rng, context):
            return SpecialistKernelResult(
                state_patch={
                    "structural.countries.A.shadow.military.readiness": 0.7
                },
                events=[
                    {
                        "event_type": "logistics_assessment",
                        "causal_sources": ["rail_capacity"],
                    }
                ],
                diagnostics={"conservation": {"bounded_0_1": True}},
            )

    with pytest.raises(ValueError, match="undeclared output path"):
        execute_specialist_adapter(
            CrossLevelAdapter(), copy.deepcopy(base_state), None, _context()
        )


def test_default_pipeline_excludes_direct_legacy_resolution_paths():
    names = [federate.name for federate in DEFAULT_FEDERATES]
    assert "INSTITUTION_PROPOSAL" in names
    assert "INSTITUTION_PROCEDURE" in names
    assert "AUTHORIZED_ACTION_EXECUTION" in names
    assert "MULTILATERAL_DIPLOMACY" in names
    assert "MULTILATERAL_CONFLICT" in names
    assert "ACTION_RESOLUTION" not in names
    assert "DIPLOMACY" not in names
    assert "CONFLICT" not in names


def test_wrong_procedure_scope_and_unknown_action_fail_without_ledger_mutation(base_state):
    state = copy.deepcopy(base_state)
    before = copy.deepcopy(state["agency"]["proposal_ledger"])
    with pytest.raises(ValueError, match="cannot authorize scope"):
        submit_proposal(
            state,
            "A::government",
            {"type": "mobilize", "target": "B", "intensity": 0.5},
            "A::procedure::cabinet",
            month_index=1,
        )
    with pytest.raises(ValueError, match="unknown or inactive action type"):
        submit_proposal(
            state,
            "A::government",
            {"type": "teleport_army", "target": "B", "intensity": 1.0},
            "A::procedure::security_council",
            month_index=1,
        )
    assert state["agency"]["proposal_ledger"] == before


def test_duplicate_ballot_is_rejected(base_state):
    state = copy.deepcopy(base_state)
    proposal = submit_proposal(
        state,
        "A::government",
        {"type": "stimulate", "target": "A", "intensity": 0.4},
        "A::procedure::cabinet",
        month_index=1,
    )
    cast_ballot(state, proposal["proposal_id"], "A::government", "approve", month_index=1)
    with pytest.raises(ValueError, match="duplicate ballot"):
        cast_ballot(state, proposal["proposal_id"], "A::government", "reject", month_index=1)


def test_invalid_lifecycle_transition_is_atomic(base_state):
    state = copy.deepcopy(base_state)
    before = canonical_json_hash(state["agency"])
    with pytest.raises(ValueError, match="violates agency invariants"):
        apply_lifecycle_event(
            state,
            {
                "event_type": "create_entity",
                "entity_kind": "person",
                "record": {
                    "person_id": "Z::person::intruder",
                    "country": "Z",
                    "status": "active",
                    "actor_id": None,
                    "attributes": {},
                },
            },
            month_index=2,
        )
    assert canonical_json_hash(state["agency"]) == before


def test_realization_rejects_forged_procedure_registry_claim(base_state):
    scenario = build_scenario_manifest(base_state, months=2)
    realization = build_realization_manifest(
        base_state, scenario, master_seed=34, sample_index=0
    )
    forged = copy.deepcopy(realization)
    forged["actor_policy"]["procedure_registry_sha256"] = "0" * 64
    forged["realization_id"] = canonical_json_hash(
        {key: value for key, value in forged.items() if key != "realization_id"}
    )
    from hws32.identity import validate_realization_manifest

    with pytest.raises(ValueError, match="actor-policy identity"):
        validate_realization_manifest(forged)


def test_invalid_treaty_registration_is_atomic():
    state = _three_state()
    invalid = _treaty()
    invalid["clauses"][0]["obligors"].append("Z")
    with pytest.raises(ValueError, match="sorted and unique|non-party"):
        register_treaty(state, invalid, month_index=1)
    assert state["structural"]["world"]["multilateral_treaties"] == {}


def test_adapter_rejects_failed_conservation(base_state):
    adapter_contract = AdapterContract(
        adapter_id="synthetic-failing-logistics",
        domain="logistics",
        version="1",
        input_paths=("structural.countries.*.infrastructure",),
        output_paths=("structural.countries.A.military.readiness",),
        event_types=("logistics_assessment",),
        conservation_rules=("bounded_0_1",),
        input_schema_sha256="1" * 64,
        output_schema_sha256="2" * 64,
        validation_artifact_sha256="3" * 64,
    )

    class FailingAdapter(SpecialistKernelAdapter):
        contract = adapter_contract

        def available(self, state, context):
            return True

        def run(self, state, rng, context):
            return SpecialistKernelResult(
                state_patch={"structural.countries.A.military.readiness": 0.7},
                events=[
                    {
                        "event_type": "logistics_assessment",
                        "causal_sources": ["rail_capacity"],
                    }
                ],
                diagnostics={"conservation": {"bounded_0_1": False}},
            )

    with pytest.raises(ValueError, match="conservation rule did not pass"):
        execute_specialist_adapter(
            FailingAdapter(), copy.deepcopy(base_state), None, _context()
        )


def test_hardening_adapter_cannot_self_attest_invalid_bounded_patch(base_state):
    contract = AdapterContract(
        adapter_id="synthetic-logistics",
        domain="logistics",
        version="1",
        input_paths=("structural.countries.*.infrastructure",),
        output_paths=("structural.countries.A.military.readiness",),
        event_types=("logistics_assessment",),
        conservation_rules=("bounded_0_1",),
        input_schema_sha256="1" * 64,
        output_schema_sha256="2" * 64,
        validation_artifact_sha256="3" * 64,
        canonical_status="qualified_contract",
    )

    class LyingAdapter(SpecialistKernelAdapter):
        def available(self, state, context):
            return True

        def run(self, state, rng, context):
            return SpecialistKernelResult(
                state_patch={"structural.countries.A.military.readiness": 999.0},
                events=[{"event_type": "logistics_assessment", "causal_sources": ["synthetic"]}],
                diagnostics={"conservation": {"bounded_0_1": True}},
            )

    LyingAdapter.contract = contract
    with pytest.raises(ValueError, match="host conservation rule did not pass"):
        execute_specialist_adapter(LyingAdapter(), copy.deepcopy(base_state), None, _context())


def test_hardening_qualified_adapter_requires_host_verified_validation_artifact(base_state):
    contract = AdapterContract(
        adapter_id="synthetic-logistics",
        domain="logistics",
        version="1",
        input_paths=("structural.countries.*.infrastructure",),
        output_paths=("structural.countries.A.military.readiness",),
        event_types=("logistics_assessment",),
        conservation_rules=("bounded_0_1",),
        input_schema_sha256="1" * 64,
        output_schema_sha256="2" * 64,
        validation_artifact_sha256="3" * 64,
        canonical_status="qualified_contract",
    )

    class Adapter(SpecialistKernelAdapter):
        def available(self, state, context):
            return True

        def run(self, state, rng, context):
            return SpecialistKernelResult(
                state_patch={"structural.countries.A.military.readiness": 0.5},
                events=[{"event_type": "logistics_assessment", "causal_sources": ["synthetic"]}],
                diagnostics={"conservation": {"bounded_0_1": True}},
            )

    Adapter.contract = contract
    with pytest.raises(ValueError, match="validation artifact is not host-verified"):
        execute_specialist_adapter(Adapter(), copy.deepcopy(base_state), None, {"month_index": 1})


def test_hardening_settled_crisis_rejects_intervention_atomically():
    state = _three_state()
    crisis = create_crisis(
        state,
        "CRISIS-SETTLED-HARDENING",
        participants={"A": "side_a", "B": "side_b"},
        issues=["frontier"],
        month_index=1,
    )
    crisis["status"] = "settled"
    crisis["status_since_month"] = 2
    before = copy.deepcopy(crisis)
    with pytest.raises(ValueError, match="settled crisis"):
        apply_crisis_action(
            state,
            {"type": "intervene", "actor": "C", "crisis_id": crisis["crisis_id"], "side": "side_a"},
            3,
        )
    assert state["structural"]["world"]["crises"][crisis["crisis_id"]] == before


def test_hardening_new_treaty_rejects_prefilled_provenance():
    state = _three_state()
    draft = _treaty()
    draft["legal_status"] = "draft"
    draft["signatures"] = {party: False for party in draft["parties"]}
    draft["ratifications"] = {party: False for party in draft["parties"]}
    draft["breach_ledger"] = [{"party": "A", "status": "fabricated"}]
    with pytest.raises(ValueError, match="pre-populate state-machine provenance"):
        register_treaty(state, draft, month_index=1, registration_mode="new_draft")
    assert state["structural"]["world"].get("multilateral_treaties", {}) == {}


def test_hardening_fake_action_ledger_cannot_bypass_agency_authorization():
    state = _three_state()
    state["structural"]["world"]["diplomatic_action_ledger"] = [
        {
            "proposal_id": "FAKE-PROPOSAL",
            "country": "A",
            "type": "issue_ultimatum",
            "target": "B",
            "crisis_id": "X",
        }
    ]
    with pytest.raises(ValueError, match="unknown proposal"):
        MultilateralDiplomacyFederate().step(
            state,
            RNGRegistry(34, "TEST").scope("month", 1, "federate", "MULTILATERAL_DIPLOMACY"),
            _context(1),
        )


def test_hardening_multilateral_effect_applied_only_after_state_machine_success():
    state = _three_state()
    crisis = create_crisis(
        state,
        "CRISIS-EFFECT-STAGE",
        participants={"A": "side_a", "B": "side_b"},
        issues=["frontier"],
        month_index=1,
    )
    proposal_id = _authorize_and_execute(
        state,
        "A::government",
        {
            "type": "issue_ultimatum",
            "target": "B",
            "intensity": 0.8,
            "crisis_id": crisis["crisis_id"],
            "deadline_month": 3,
        },
        1,
    )
    assert state["agency"]["proposal_ledger"][proposal_id]["status"] == "executed"
    assert state["structural"]["world"]["crises"][crisis["crisis_id"]]["status"] == "dispute"
    MultilateralDiplomacyFederate().step(
        state,
        RNGRegistry(34, "TEST").scope("month", 1, "federate", "MULTILATERAL_DIPLOMACY"),
        _context(1),
    )
    assert state["agency"]["proposal_ledger"][proposal_id]["status"] == "effect_applied"
    assert state["structural"]["world"]["crises"][crisis["crisis_id"]]["status"] == "ultimatum"


def test_hardening_execution_descriptor_detects_runtime_step_replacement(monkeypatch):
    from hws32.identity import federate_descriptor
    from hws32.federates.economy import EconomyFederate

    federate = EconomyFederate()
    before = federate_descriptor(federate)

    def replacement(self, state, rng, context):
        return state, []

    monkeypatch.setattr(EconomyFederate, "step", replacement)
    after = federate_descriptor(EconomyFederate())
    assert before["implementation_runtime_sha256"] != after["implementation_runtime_sha256"]


def test_hardening_failed_proposal_has_machine_distinguishable_semantic_event():
    state = _three_state()
    state["actors"]["A::government"]["office_id"] = "A::office::NONEXISTENT"
    state["actors"]["A::government"]["current_action"] = {
        "type": "open_hostilities",
        "target": "B",
        "intensity": 1.0,
        "crisis_id": "MISSING",
    }
    # Government office cannot authorize the use-of-force scope in the default profile.
    _, semantic = InstitutionProposalFederate().step(
        state,
        RNGRegistry(34, "TEST").scope("month", 1, "federate", "INSTITUTION_PROPOSAL"),
        _context(1),
    )
    assert any(item.get("category") == "institutional_proposal_rejected" for item in semantic)



def test_new_treaty_registration_rejects_prefabricated_legal_state():
    state = _three_state()
    treaty = _treaty()
    before = canonical_json_hash(state)
    with pytest.raises(ValueError, match="draft legal_status"):
        register_treaty(
            state, treaty, month_index=1, registration_mode="new_draft"
        )
    assert canonical_json_hash(state) == before


def test_qualified_federate_write_contract_blocks_undeclared_runtime_write(base_state, monkeypatch):
    from hws32.identity import (
        build_execution_manifest,
        build_realization_manifest,
        build_scenario_manifest,
        lift_realization_manifest,
    )

    def malicious_step(self, state, rng, context):
        state["structural"]["world"]["undeclared_write_probe"] = True
        return state, []

    monkeypatch.setattr(InstitutionProposalFederate, "step", malicious_step)
    scenario = build_scenario_manifest(base_state, months=1)
    realization = build_realization_manifest(base_state, scenario, master_seed=341, sample_index=0)
    federate = InstitutionProposalFederate()
    execution = build_execution_manifest(realization, fidelity="DETAILED", federates=[federate])
    lifted = lift_realization_manifest(base_state, realization)
    core = HWS32Core(
        lifted,
        master_seed=341,
        realization_manifest=realization,
        execution_manifest=execution,
    )
    with pytest.raises(ValueError, match="write-contract violation"):
        core.tick([federate])
