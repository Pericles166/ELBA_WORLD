from __future__ import annotations

from dataclasses import replace

import pytest

from elba_world_runtime.entity_store import EntityStore, RelationRecord
from elba_world_runtime.lifecycle import LifecycleEngine, LifecycleEvent
from elba_world_runtime.lineage import AllocationDisposition, ContinuityItem, LineageAllocation, LineageGraph
from .helpers import entity, instant, ref, store


def event(allocations):
    return LifecycleEvent("split-1","SPLIT",instant("1892-01-01T00:00:00"),"2026-08-25T00:00:00Z",("old",),("left","right"),(ContinuityItem("treasury","asset","old",100,"currency"),),allocations,provenance_refs=(ref("p"),))


def command(event_type, sources, targets, *, name=None, items=(), allocations=()):
    return LifecycleEvent(name or event_type.casefold(),event_type,instant("1892-01-01T00:00:00"),"2026-08-25T00:00:00Z",tuple(sources),tuple(targets),tuple(items),tuple(allocations),provenance_refs=(ref("p"),))


def test_entity_lifecycle_atomicity():
    registry_store=store(entity("old"),entity("neighbor"))
    relation=RelationRecord("relation","connected","old","neighbor",__import__("elba_world_runtime.state",fromlist=["ValidInterval"]).ValidInterval(instant()),provenance_refs=(ref("p"),))
    original=EntityStore(registry_store.kind_registry,registry_store.entities,{"relation":relation}); lineage=LineageGraph(); targets={"left":entity("left",start="1892-01-01T00:00:00"),"right":entity("right",start="1892-01-01T00:00:00")}
    with pytest.raises(ValueError,match="INCOMPLETE_ALLOCATION"): LifecycleEngine().apply(original,lineage,event(()),targets)
    assert original.entities["old"].lifecycle_status=="ACTIVE" and not lineage.edges
    allocation=LineageAllocation("treasury",AllocationDisposition.DIVIDED,{"left":60,"right":40})
    result=LifecycleEngine().apply(original,lineage,event((allocation,)),targets)
    assert result.store.entities["old"].lifecycle_status=="ABSORBED"
    assert result.lineage.successors("old")==('left','right')
    assert result.store.relations["relation"].valid_interval.end==instant("1892-01-01T00:00:00")

    engine=LifecycleEngine(); at="1892-01-01T00:00:00"
    formed=engine.apply(store(),LineageGraph(),command("FORM",(),("formed",)),{"formed":entity("formed",status="FORMING",start=at)})
    assert formed.store.entities["formed"].lifecycle_status=="FORMING"
    activated=engine.apply(store(entity("latent",status="LATENT")),LineageGraph(),command("ACTIVATE",("latent",),()))
    assert activated.store.entities["latent"].lifecycle_status=="ACTIVE"
    dissolved=engine.apply(store(entity("obsolete")),LineageGraph(),command("DISSOLVE",("obsolete",),()))
    assert dissolved.store.entities["obsolete"].lifecycle_status=="DISSOLVED"
    seceded=engine.apply(store(entity("parent")),LineageGraph(),command("SECEDE",("parent",),("child",)),{"child":entity("child",start=at)})
    assert seceded.store.entities["parent"].lifecycle_status=="ACTIVE" and seceded.lineage.predecessors("child")==('parent',)
    succeeded=engine.apply(store(entity("prior")),LineageGraph(),command("SUCCEED",("prior",),("successor",)),{"successor":entity("successor",start=at)})
    assert succeeded.store.entities["prior"].lifecycle_status=="ABSORBED"
    annexed=engine.apply(store(entity("annexed"),entity("annexer")),LineageGraph(),command("ANNEX",("annexed",),("annexer",)))
    assert annexed.store.entities["annexed"].lifecycle_status=="ABSORBED" and annexed.lineage.predecessors("annexer")==('annexed',)

    base=entity("continuing")
    transformed=engine.apply(store(base),LineageGraph(),command("TRANSFORM",("continuing",),("continuing",)),{"continuing":replace(base,representation_ids=("representation:new",))})
    assert transformed.store.entities["continuing"].representation_ids==("representation:new",)
    territory=ContinuityItem("territory","territory","giver",1,"share")
    transfer=engine.apply(store(entity("giver"),entity("receiver")),LineageGraph(),command("TRANSFER_TERRITORY",("giver",),("receiver",),items=(territory,),allocations=(LineageAllocation("territory",AllocationDisposition.INHERITED,{"receiver":1}),)))
    assert transfer.store.entities["giver"].lifecycle_status=="ACTIVE" and not transfer.lineage.edges

    gained=engine.apply(store(base),LineageGraph(),command("GAIN_AGENCY",("continuing",),("continuing",)),{"continuing":replace(base,agency_episode_ids=("agency:1",))})
    lost=engine.apply(gained.store,LineageGraph(),command("LOSE_AGENCY",("continuing",),("continuing",),name="lose"),{"continuing":replace(gained.store.entities["continuing"],agency_episode_ids=())})
    changed=engine.apply(lost.store,LineageGraph(),command("CHANGE_REPRESENTATION",("continuing",),("continuing",),name="representation"),{"continuing":replace(lost.store.entities["continuing"],representation_ids=("representation:2",))})
    assert changed.store.entities["continuing"].agency_episode_ids==() and changed.store.entities["continuing"].representation_ids==("representation:2",)
