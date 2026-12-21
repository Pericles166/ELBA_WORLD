from __future__ import annotations

import copy

import pytest

from hws32.audit import AuditError, assert_valid_state, validate_state
from hws32.core import HWS32Core
from hws32.federates import DEFAULT_FEDERATES
from hws32.federates.economy import EconomyFederate
from hws32.rng import RNGRegistry


def test_structural_schema_holes_are_rejected(base_state):
    for mutation in ("countries", "world"):
        state = copy.deepcopy(base_state)
        del state["structural"][mutation]
        with pytest.raises(AuditError):
            assert_valid_state(state)


@pytest.mark.parametrize(
    "field",
    [
        "multilateral_treaties",
        "treaty_obligations",
        "crises",
        "diplomatic_action_ledger",
        "force_action_ledger",
    ],
)
def test_historical_agency_world_schema_holes_are_rejected(base_state, field):
    state = copy.deepcopy(base_state)
    del state["structural"]["world"][field]
    assert any(field in error for error in validate_state(state))


def test_orphan_treaty_obligation_and_action_ledger_are_rejected(base_state):
    state = copy.deepcopy(base_state)
    state["structural"]["world"]["treaty_obligations"].append(
        {
            "obligation_id": "orphan",
            "treaty_id": "missing",
            "clause_id": "missing",
            "party": "A",
            "beneficiary": "B",
            "status": "pending",
        }
    )
    state["structural"]["world"]["force_action_ledger"].append(
        {"proposal_id": "missing"}
    )
    errors = validate_state(state)
    assert any("unknown treaty" in error for error in errors)
    assert any("effect-applied proposal" in error for error in errors)


@pytest.mark.parametrize(
    "path,value,needle",
    [
        (("fiscal", "debt_ratio"), -9, "debt_ratio"),
        (("fiscal", "debt_ratio"), 1e12, "debt_ratio"),
        (("military", "personnel"), -1, "personnel"),
    ],
)
def test_invalid_economic_and_force_states_are_rejected(base_state, path, value, needle):
    state = copy.deepcopy(base_state)
    state["structural"]["countries"]["A"][path[0]][path[1]] = value
    assert any(needle in error for error in validate_state(state))


def test_zero_personnel_nonzero_mobilization_is_rejected(base_state):
    state = copy.deepcopy(base_state)
    state["structural"]["countries"]["A"]["military"].update(
        {"personnel": 0.0, "mobilization": 0.2}
    )
    assert any("zero personnel" in error for error in validate_state(state))


def test_country_dictionary_order_is_not_causal(base_state):
    reversed_state = copy.deepcopy(base_state)
    reversed_state["structural"]["countries"] = dict(
        reversed(list(reversed_state["structural"]["countries"].items()))
    )
    reversed_state["actors"] = dict(reversed(list(reversed_state["actors"].items())))
    first = HWS32Core(base_state, master_seed=123)
    second = HWS32Core(reversed_state, master_seed=123)
    first.run(DEFAULT_FEDERATES, 6)
    second.run(DEFAULT_FEDERATES, 6)
    assert first.state == second.state
    assert first.event_log == second.event_log


def test_entity_random_stream_is_independent_of_other_entities():
    scope = RNGRegistry(99, "R").scope("month", 1, "federate", "X")
    a_before = scope.for_entity("A", "weather").normal(size=8)
    _ = scope.for_entity("NEW_COUNTRY", "weather").normal(size=100)
    a_after = scope.for_entity("A", "weather").normal(size=8)
    assert (a_before == a_after).all()


def test_capital_stock_has_real_causal_effect(base_state):
    high = copy.deepcopy(base_state)
    high["structural"]["countries"]["A"]["economy"]["capital_stock"] *= 100
    rng_a = RNGRegistry(10, "R").scope("month", 1, "federate", "ECONOMY")
    rng_b = RNGRegistry(10, "R").scope("month", 1, "federate", "ECONOMY")
    low_out, _ = EconomyFederate().step(copy.deepcopy(base_state), rng_a, {"month_index": 1})
    high_out, _ = EconomyFederate().step(high, rng_b, {"month_index": 1})
    low_gdp = low_out["structural"]["countries"]["A"]["economy"]["real_gdp"]
    high_gdp = high_out["structural"]["countries"]["A"]["economy"]["real_gdp"]
    assert high_gdp > low_gdp
