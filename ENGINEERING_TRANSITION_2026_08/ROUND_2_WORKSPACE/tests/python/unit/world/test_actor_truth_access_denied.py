from __future__ import annotations

import pytest

from elba_world_runtime.agency import ActorProjection, BeliefState, TruthAccessDenied
from elba_world_runtime.memory import MemoryState
from .helpers import instant


def test_actor_truth_access_denied():
    view=ActorProjection("actor",BeliefState("b",1,{}),MemoryState("m","actor",1),{},(),instant())
    with pytest.raises(TruthAccessDenied) as caught: _=view.world_truth
    assert caught.value.code=="EW-OBS-403-TRUTH_ACCESS_DENIED"
