from __future__ import annotations

import pytest

from elba_world_runtime.assertions import SemanticAssertion
from elba_world_runtime.populations import DiasporaNetwork,MigrationFlow,PopulationCommunity,aggregate_populations
from elba_world_runtime.state import ValidInterval
from .helpers import instant,ref


def assertion(identity,self_description,term="term",perspective="perspective",start="1891-01-01T00:00:00",end=None):return SemanticAssertion(identity,term,"vocab","rev",perspective,self_description,ValidInterval(instant(start),instant(end) if end else None),"2026-08-25T00:00:00Z",.7,provenance_refs=(ref("p"),))


def test_overlapping_self_and_model_categories_are_distinct():
    languages=(assertion("language:old",True,"language:old",start="1891-01-01T00:00:00",end="1892-01-01T00:00:00"),assertion("language:new",True,"language:new",start="1892-01-01T00:00:00"))
    categories=(assertion("model",False,perspective="model"),assertion("model:contested",False,perspective="community"))
    population=PopulationCommunity("pop",ValidInterval(instant()),(ref("territory"),),(assertion("self",True),),categories,languages,provenance_refs=(ref("p"),))
    assert population.self_description_assertions[0].assertion_id!="model"
    assert tuple(item.term_id for item in population.language_assertions)==("language:old","language:new")
    assert aggregate_populations((population,),{"pop"})["affected_population_ids"]==("pop",)
    flow=MigrationFlow("flow","pop","region:a","region:b",ValidInterval(instant()),10,"persons","ESTIMATED",(ref("cause"),),(ref("market"),),(ref("institution"),),(ref("harm"),),(ref("uncertainty"),))
    diaspora=DiasporaNetwork("diaspora",(ref("population"),),(ref("region:a"),ref("region:b")),(ref("institution"),),(ref("flow"),))
    assert flow.source_population_id=="pop" and diaspora.flow_refs==(ref("flow"),)


def test_affected_population_cannot_disappear():
    population=PopulationCommunity("pop",ValidInterval(instant()),(),(),(),(),provenance_refs=(ref("p"),))
    with pytest.raises(ValueError,match="lost"):aggregate_populations((population,),{"missing"})
    with pytest.raises(ValueError,match="duplicated"):aggregate_populations((population,population),set())
    with pytest.raises(ValueError,match="finite"):
        MigrationFlow("flow","pop","a","b",ValidInterval(instant()),float("nan"),"persons","ESTIMATED",(ref("cause"),),(ref("market"),),(ref("institution"),),(ref("harm"),),(ref("uncertainty"),))
