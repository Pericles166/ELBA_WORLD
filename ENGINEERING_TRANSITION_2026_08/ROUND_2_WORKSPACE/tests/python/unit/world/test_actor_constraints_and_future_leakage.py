from __future__ import annotations

import pytest

from elba_world_runtime.agency import AgencyEpisode, BeliefState, DecisionEngine, DecisionOption, TruthAccessDenied
from elba_world_runtime.memory import MemoryItem, MemoryState
from elba_world_runtime.state import ValidInterval

from .helpers import instant, ref


def _episode() -> AgencyEpisode:
    memory = MemoryState(
        "memory",
        "actor",
        1,
        (
            MemoryItem(
                "future-memory",
                "future-outcome",
                100,
                instant("1892-01-01T00:00:00"),
                instant("1892-01-01T00:00:00"),
                None,
                1.0,
            ),
            MemoryItem(
                "suppressed-memory",
                "future-outcome",
                100,
                instant("1891-01-01T00:00:00"),
                instant("1891-01-01T00:00:00"),
                None,
                1.0,
                suppressed=True,
            ),
        ),
    )
    return AgencyEpisode(
        "agency",
        "actor",
        "government",
        ValidInterval(instant("1891-01-01T00:00:00")),
        frozenset({"decide"}),
        {"institutional_constraint": "limited"},
        BeliefState("belief", 1, {}),
        memory,
        {},
        ("wait",),
        "policy",
        provenance_refs=(ref("provenance"),),
    )


def test_action_repertoire_and_memory_cutoff_constrain_decision():
    engine = DecisionEngine()
    at = instant("1891-06-01T00:00:00")
    options = (
        DecisionOption("forbidden", 1000, required_capabilities=frozenset({"decide"})),
        DecisionOption("wait", 1, memory_subject_weights={"future-outcome": 100}),
    )
    trace = engine.decide(
        decision_id="decision",
        episode=_episode(),
        at=at,
        cutoff=at,
        options=options,
        authorization_ref=ref("authorization"),
    )
    assert trace.selected_action_id == "wait"
    assert trace.perceived_option_ids == ("wait",)
    assert trace.memory_input_ids == ()
    assert _episode().projection(at).memory_state.items == ()


def test_decision_rejects_information_cutoff_after_decision_time():
    with pytest.raises(TruthAccessDenied):
        DecisionEngine().decide(
            decision_id="future-leak",
            episode=_episode(),
            at=instant("1891-06-01T00:00:00"),
            cutoff=instant("1892-06-01T00:00:00"),
            options=(DecisionOption("wait", 1),),
            authorization_ref=ref("authorization"),
        )
