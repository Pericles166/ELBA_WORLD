from __future__ import annotations

import pytest

from elba_world_runtime.identity import HistoricalInstant
from elba_world_runtime.scheduler import ComponentContract, EffectProposal, RuntimeComponent, Scheduler, SchedulerError
from .helpers import instant


def test_federate_write_ownership():
    contract=ComponentContract("c","1",frozenset(),frozenset({"owned"}),frozenset(),"EVENT")
    component=RuntimeComponent(contract,lambda projection,due,at:(EffectProposal(at,1,0,"c","e","foreign","SET",1,"s"),))
    scheduler=Scheduler((component,)); plan=scheduler.plan((),instant())
    with pytest.raises(SchedulerError) as caught:scheduler.execute(plan,{},"0"*64)
    assert caught.value.code=="EW-SCHED-403-UNDECLARED_WRITE"
