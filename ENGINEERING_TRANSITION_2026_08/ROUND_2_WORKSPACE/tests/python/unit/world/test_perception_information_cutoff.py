from __future__ import annotations

from elba_world_runtime.agency import AgencyEpisode, Belief, BeliefState
from elba_world_runtime.memory import MemoryState
from elba_world_runtime.state import ValidInterval
from .helpers import instant, ref


def test_perception_information_cutoff():
    old=Belief("foreign-policy",1,1.0,instant("1891-01-01T00:00:00"),(ref("obs1"),)); future=Belief("future-secret",9,1.0,instant("1892-01-01T00:00:00"),(ref("obs2"),))
    episode=AgencyEpisode("a","actor","rep",ValidInterval(instant()),frozenset(),{},BeliefState("b",1,{"foreign-policy":old,"future-secret":future}),MemoryState("m","actor",1),{},(),"p")
    projection=episode.projection(instant("1891-06-01T00:00:00"))
    assert set(projection.belief_state.beliefs)=={"foreign-policy"}
