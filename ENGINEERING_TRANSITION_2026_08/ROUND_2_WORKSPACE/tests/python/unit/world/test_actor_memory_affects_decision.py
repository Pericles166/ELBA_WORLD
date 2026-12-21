from __future__ import annotations

from elba_world_runtime.agency import AgencyEpisode, BeliefState, DecisionEngine, DecisionOption
from elba_world_runtime.memory import MemoryItem, MemoryState
from elba_world_runtime.state import ValidInterval
from .helpers import instant, ref


def build(memory_value):
    at=instant("1892-01-01T00:00:00"); memory=MemoryState("m","actor",1,(MemoryItem("memory","prior-outcome",memory_value,instant(),instant(),None,1.0),))
    return AgencyEpisode("agency","actor","government",ValidInterval(instant()),frozenset({"act"}),{},BeliefState("belief",1,{}),memory,{},("cautious","bold"),"policy",provenance_refs=(ref("p"),))


def test_actor_memory_affects_decision():
    options=(DecisionOption("cautious",1,belief_weights={},memory_subject_weights={"prior-outcome":-1}),DecisionOption("bold",0,belief_weights={},memory_subject_weights={"prior-outcome":1}))
    engine=DecisionEngine(); at=instant("1892-01-01T00:00:00")
    positive=engine.decide(decision_id="d1",episode=build(2),at=at,cutoff=at,options=options,authorization_ref=ref("auth"))
    negative=engine.decide(decision_id="d2",episode=build(-2),at=at,cutoff=at,options=options,authorization_ref=ref("auth"))
    assert positive.selected_action_id=="bold" and negative.selected_action_id=="cautious"
    assert positive.memory_input_ids==("memory",)
