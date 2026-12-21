from __future__ import annotations

import pytest

from elba_world_runtime.agency import AgencyEpisode, BeliefState, office_succession
from elba_world_runtime.memory import MemoryState
from elba_world_runtime.state import ValidInterval
from .helpers import instant


def episode(identity,entity,start="1891-01-01T00:00:00",office="office:head"):
    return AgencyEpisode(identity,entity,entity,ValidInterval(instant(start)),frozenset({"decide"}),{},BeliefState("b:"+identity,1,{}),MemoryState("m:"+identity,entity,1),{},("wait",),"policy",office)


def test_office_succession_actor_rebinding():
    old=episode("old-episode","old-holder"); at=instant("1892-01-01T00:00:00"); new=episode("new-episode","new-holder","1892-01-01T00:00:00")
    values=office_succession({old.agency_episode_id:old},office_id="office:head",predecessor_episode_id="old-episode",successor=new,at=at)
    assert not values["old-episode"].active and values["old-episode"].valid_interval.end==at and values["new-episode"].active
    with pytest.raises(ValueError,match="mismatch"): office_succession({old.agency_episode_id:old},office_id="other",predecessor_episode_id="old-episode",successor=new,at=at)
