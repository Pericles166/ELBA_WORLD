from __future__ import annotations

import pytest

from elba_world_runtime.resolution import InformationLossEntry,ResolutionEngine,ResolutionProfile
from .test_resolution_evidence_ceiling import vector
from .helpers import instant


def detailed(budget=2):return ResolutionProfile("p","entity",vector(2),vector(2),vector(0),{"actor":{"archive":"archive:actor"}},30,.75,.25,frozenset({"identity","lineage"}),budget,True,instant().normalized_ordinal)


def test_resolution_roundtrip_and_loss_ledger():
    loss=(InformationLossEntry("actor","aggregate","count","wider",("claim",),"archive:actor",True,1),)
    low,down=ResolutionEngine().evaluate(detailed(),vector(1),trigger_score=0,at=instant("1891-03-01T00:00:00"),transition_id="down",loss_ledger=loss)
    assert down.transition_type=="DEMOTE" and low.current.actor==1
    high,up=ResolutionEngine().evaluate(low,vector(2),trigger_score=1,at=instant("1891-06-01T00:00:00"),transition_id="up")
    assert high.current.actor==2 and up.preserved_invariants==frozenset({"identity","lineage"})


def test_loss_budget_and_archive_enforced():
    excessive=(InformationLossEntry("actor","drop",None,"unknown",(),"archive",True,3),)
    with pytest.raises(ValueError,match="LOSS_BUDGET"):ResolutionEngine().evaluate(detailed(2),vector(1),trigger_score=0,at=instant("1891-03-01T00:00:00"),transition_id="d",loss_ledger=excessive)
    missing_archive=(InformationLossEntry("actor","drop",None,"unknown",(),None,False,1),)
    with pytest.raises(ValueError,match="archived"):ResolutionEngine().evaluate(detailed(),vector(1),trigger_score=0,at=instant("1891-03-01T00:00:00"),transition_id="d",loss_ledger=missing_archive)
