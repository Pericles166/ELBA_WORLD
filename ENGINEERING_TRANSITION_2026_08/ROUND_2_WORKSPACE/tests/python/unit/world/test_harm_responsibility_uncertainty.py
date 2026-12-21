from __future__ import annotations

from elba_world_runtime.harm import HarmProcess,ResponsibilityAssertion,aggregate_harm
from elba_world_runtime.state import ValidInterval
from .helpers import instant,ref


def test_harm_responsibility_uncertainty():
    responsibility=ResponsibilityAssertion("r",ref("actor"),"CONTESTED",ref("perspective"),ValidInterval(instant()),.4,(ref("evidence"),),(ref("opposition"),))
    process=HarmProcess("h","displacement",(ref("event"),),(ref("population"),),(responsibility,),ValidInterval(instant()),{"displacement":{"status":"UNKNOWN"}},(ref("uncertainty"),),(ref("source"),),(ref("silence"),),(ref("memory"),),("No unqualified count",),ref("owner"),ref("review"))
    result=aggregate_harm((process,));assert result["contested_responsibility_assertions"]==("r",) and result["scoring_or_reward"] is None


def test_harm_aggregation_preserves_affected_population():
    responsibility=ResponsibilityAssertion("r",ref("actor"),"UNKNOWN",ref("p"),ValidInterval(instant()),0,(ref("e"),))
    process=HarmProcess("h","harm",(),(ref("affected"),),(responsibility,),ValidInterval(instant()),{},(),(),(),(),(),ref("owner"),ref("review"))
    assert aggregate_harm((process,))["affected_population_bindings"][0][0]=="urn:test:affected"
