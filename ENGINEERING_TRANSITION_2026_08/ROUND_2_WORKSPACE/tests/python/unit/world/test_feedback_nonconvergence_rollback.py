from __future__ import annotations

import pytest

from elba_world_runtime.scheduler import ComponentContract,EffectProposal,FeedbackGroup,RuntimeComponent,Scheduler,SchedulerError
from .helpers import instant


def metric(a,b):return abs(float(a["x"])-float(b["x"]))


def test_feedback_nonconvergence_rollback():
    group=FeedbackGroup("g",frozenset(),0.001,4,metric);initial={"x":0.0}
    with pytest.raises(SchedulerError) as caught:Scheduler.solve_feedback(group,initial,lambda state:{"x":1.0-state["x"]})
    assert caught.value.code=="EW-SCHED-422-FEEDBACK_NONCONVERGENCE" and initial=={"x":0.0}


def test_feedback_converges():
    group=FeedbackGroup("g",frozenset(),0.001,20,metric)
    result=Scheduler.solve_feedback(group,{"x":0.0},lambda state:{"x":0.5*(float(state["x"])+1.0)})
    assert result["x"]>0.999


def cycle_scheduler(oscillating=False):
    def make(identity,dependency,read,write):
        contract=ComponentContract(identity,"1",frozenset({read}),frozenset({write}),frozenset({dependency}),"EVENT","g")
        def evaluate(projection,due,at):
            prior=float(projection.get(read,0.0));value=(1-prior) if oscillating else ((prior+1)/2)
            return (EffectProposal(at,1,0,identity,"effect:"+identity,write,"SET",value,identity),)
        return RuntimeComponent(contract,evaluate)
    group=FeedbackGroup("g",frozenset({"a","b"}),1e-6,30,lambda old,new:max(abs(float(new.get("x",0))-float(old.get("x",0))),abs(float(new.get("y",0))-float(old.get("y",0)))))
    return Scheduler((make("a","b","y","x"),make("b","a","x","y")),(group,))


def test_declared_feedback_cycle_is_iteratively_solved():
    scheduler=cycle_scheduler();plan=scheduler.plan((),instant());assert plan.feedback_layer_ids==("g",)
    result=scheduler.execute(plan,{"x":0.0,"y":0.0},"0"*64)
    assert result.resulting_values["x"]>.999 and result.resulting_values["y"]>.999
    downstream_contract=ComponentContract("downstream","1",frozenset({"x"}),frozenset({"z"}),frozenset({"a"}),"EVENT")
    downstream=RuntimeComponent(downstream_contract,lambda projection,due,at:(EffectProposal(at,1,1,"downstream","effect:downstream","z","SET",projection.get("x"),"downstream"),))
    base=cycle_scheduler();extended=Scheduler(tuple(base.components.values())+(downstream,),tuple(base.feedback_groups.values()))
    extended_plan=extended.plan((),instant());assert extended_plan.layers==(("a","b"),("downstream",))
    assert extended.execute(extended_plan,{"x":0.0,"y":0.0},"0"*64).resulting_values["z"]>.999


def test_declared_nonconvergent_cycle_has_zero_writes():
    scheduler=cycle_scheduler(True);plan=scheduler.plan((),instant());snapshot={"x":0.0,"y":0.0}
    with pytest.raises(SchedulerError) as caught:scheduler.execute(plan,snapshot,"0"*64)
    assert caught.value.code=="EW-SCHED-422-FEEDBACK_NONCONVERGENCE" and snapshot=={"x":0.0,"y":0.0}
