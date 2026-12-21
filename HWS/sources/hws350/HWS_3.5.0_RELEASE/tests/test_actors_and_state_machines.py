from __future__ import annotations

import copy

from hws32.core import HWS32Core
from hws32.federates.conflict import ConflictFederate
from hws32.federates.decision import ActorDecisionFederate
from hws32.federates.diplomacy import DiplomacyFederate
from hws32.federates.peace import PeaceImplementationFederate
from hws32.federates.perception import PerceptionFederate
from hws32.federates.political_transition import PoliticalTransitionFederate
from hws32.federates.politics import PoliticsFederate
from hws32.rng import RNGRegistry


def test_true_state_is_not_exposed_to_actor_and_perception_is_noisy(base_state):
    state = copy.deepcopy(base_state)
    output, _ = PerceptionFederate().step(
        state,
        RNGRegistry(5, "TEST").scope("month", 1, "federate", "PERCEPTION"),
        {"month_index": 1},
    )
    actor = output["actors"]["A::government"]
    assert "true_state" not in actor["perceptions"]
    assert "structural" not in actor["perceptions"]
    observed = actor["perceptions"]["domestic"]["economy.unemployment"]
    true_value = output["structural"]["countries"]["A"]["economy"]["unemployment"]
    assert observed != true_value
    assert actor["perceptions"]["uncertainty"]["domestic.economy.unemployment"] > 0


def test_independent_actor_roles_generate_auditable_decisions(base_state):
    state, _ = PerceptionFederate().step(
        copy.deepcopy(base_state),
        RNGRegistry(7, "TEST").scope("month", 1, "federate", "PERCEPTION"),
        {"month_index": 1},
    )
    state, semantic = ActorDecisionFederate().step(
        state,
        RNGRegistry(7, "TEST").scope("month", 1, "federate", "ACTOR_DECISIONS"),
        {"month_index": 1},
    )
    ledger = state["structural"]["world"]["action_ledger"]
    assert len(ledger) == len(state["actors"])
    assert {state["actors"][entry["actor_id"]]["role"] for entry in ledger} == {
        "government",
        "military",
        "opposition",
    }
    assert all(state["actors"][entry["actor_id"]]["decision_history"] for entry in ledger)


def test_political_crisis_is_resolved_by_state_machine(base_state):
    state = copy.deepcopy(base_state)
    politics = state["structural"]["countries"]["A"]["politics"]
    politics.update(
        {
            "legitimacy": 0.08,
            "state_capacity": 0.15,
            "mass_grievance": 0.95,
            "elite_competition": 0.90,
            "mass_mobilization": 0.90,
        }
    )
    state["epistemic"]["model_forms"]["politics"] = "structural_pressure"
    core = HWS32Core(state, master_seed=17)
    core.run([PoliticsFederate(), PoliticalTransitionFederate()], 20)
    result = core.state["structural"]["countries"]["A"]["politics"]
    assert result.get("transition_history")
    assert result["government_status"] == "stable"
    assert result["transition_cooldown_remaining"] > 0


def test_endogenous_conflict_can_enter_crisis_and_war(base_state):
    state = copy.deepcopy(base_state)
    edge = state["structural"]["world"]["diplomatic_edges"][0]
    edge.update({"trust": 0.0, "threat": 1.0, "territorial_dispute": 1.0})
    for country, other in (("A", "B"), ("B", "A")):
        state["actors"][f"{country}::government"]["risk_tolerance"] = 0.95
        state["actors"][f"{country}::government"]["current_action"] = {
            "type": "deter",
            "target": other,
            "intensity": 1.0,
        }
        state["actors"][f"{country}::military"]["current_action"] = {
            "type": "arm",
            "target": other,
            "intensity": 1.0,
        }
    core = HWS32Core(state, master_seed=2)
    core.run([ConflictFederate()], 3)
    conflict = core.state["structural"]["world"]["conflicts"]["A::B"]
    assert any(item["to"] == "crisis" for item in conflict["history"])
    assert conflict["status"] == "war"
    assert core.state["structural"]["countries"]["A"]["military"]["conflict_intensity"] > 0


def test_reciprocal_negotiation_advances_distinct_legal_states(base_state):
    state = copy.deepcopy(base_state)
    edge = state["structural"]["world"]["diplomatic_edges"][0]
    edge.update({"trust": 0.85, "threat": 0.05})
    for country, other in (("A", "B"), ("B", "A")):
        state["actors"][f"{country}::government"]["current_action"] = {
            "type": "conciliate",
            "target": other,
            "intensity": 0.8,
        }
    core = HWS32Core(state, master_seed=4)
    core.run([DiplomacyFederate()], 5)
    treaty = core.state["structural"]["world"]["treaties"]["A::B"]
    assert treaty["legal_status"] == "effective"
    assert treaty["signed_month"] < treaty["ratified_month"] < treaty["effective_month"]


def test_demobilization_closes_and_stops_above_force_floor(base_state):
    state = copy.deepcopy(base_state)
    country = state["structural"]["countries"]["A"]
    country["peace"].update(
        {
            "treaty_execution_active": True,
            "implementation_gap": 0.01,
            "demobilization_gap": 0.01,
            "demobilization_capacity_monthly": 1_000_000,
        }
    )
    country["military"]["personnel"] = 200_000
    core = HWS32Core(state, master_seed=1)
    core.run([PeaceImplementationFederate()], 1)
    after = core.state["structural"]["countries"]["A"]
    floor = after["military"]["personnel"]
    assert floor > 0
    assert after["peace"]["treaty_execution_active"] is False
    core.run([PeaceImplementationFederate()], 6)
    assert core.state["structural"]["countries"]["A"]["military"]["personnel"] == floor
