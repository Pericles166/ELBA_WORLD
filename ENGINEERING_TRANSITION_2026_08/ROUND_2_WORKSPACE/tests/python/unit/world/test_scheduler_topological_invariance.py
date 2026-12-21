from __future__ import annotations

import pytest

from elba_world_runtime.scheduler import ComponentContract, EffectProposal, RuntimeComponent, Scheduler, SchedulerError
from .helpers import instant


def component(identity,deps,selector,value):
    contract=ComponentContract(identity,"1.0.0",frozenset(),frozenset({selector}),frozenset(deps),"EVENT")
    return RuntimeComponent(contract,lambda projection,due,at:(EffectProposal(at,1,0 if not deps else 1,identity,"effect:"+identity,selector,"SET",value,identity),))


def test_scheduler_topological_invariance():
    a=component("a",(),"x",1);b=component("b",(),"y",2);c=component("c",("a","b"),"z",3)
    left=Scheduler((a,b,c));right=Scheduler((c,b,a));at=instant()
    lp=left.plan((),at);rp=right.plan((),at)
    assert lp.layers==rp.layers==(("a","b"),("c",)) and lp.manifest_hash==rp.manifest_hash
    assert left.execute(lp,{},"0"*64).content_hash==right.execute(rp,{},"0"*64).content_hash
    writer=component("writer",(),"x",2)
    reader_contract=ComponentContract("reader","1.0.0",frozenset({"x"}),frozenset({"y"}),frozenset(),"DAILY")
    reader=RuntimeComponent(reader_contract,lambda projection,due,at:(EffectProposal(at,1,1,"reader","effect:reader","y","SET",projection.get("x")+3,"reader"),))
    staged=Scheduler((reader,writer));candidate=staged.execute(staged.plan(("monthly-legacy","event-v3"),at),{},"0"*64)
    assert staged.plan((),at).layers == (("writer",), ("reader",))
    assert staged.plan((),at).execution_manifest["components"][0]["access_dependencies"] == ["writer"]
    assert candidate.resulting_values["y"]==5

    late_writer=RuntimeComponent(writer.contract,lambda projection,due,at:(EffectProposal(at,2,0,"writer","effect:writer","x","SET",2,"writer"),))
    early_reader=RuntimeComponent(reader.contract,lambda projection,due,at:(EffectProposal(at,1,1,"reader","effect:reader","y","SET",projection.get("x")+3,"reader"),))
    reversed_phase=Scheduler((late_writer,early_reader));plan=reversed_phase.plan((),at)
    with pytest.raises(SchedulerError,match="phase reverses dependency order"):
        reversed_phase.execute(plan,{},"0"*64)


def test_scheduler_accepts_component_generator_once():
    generated=(item for item in (component("a",(),"x",1),component("b",(),"y",2)))
    assert Scheduler(generated).plan((),instant()).layers==(("a","b"),)
