from __future__ import annotations

import pytest

from elba_world_runtime.resolution import ResolutionEngine,ResolutionProfile,ResolutionVector
from .helpers import instant


def vector(actor=1):return ResolutionVector(1,1,actor,1,1,1,1,1)
def profile():return ResolutionProfile("p","entity",vector(),vector(2),vector(0),{"actor":{"latent":True}},30,0.75,0.25,frozenset({"identity","lineage"}),2.0,True,instant().normalized_ordinal)


def test_resolution_evidence_ceiling():
    with pytest.raises(ValueError,match="EVIDENCE_CEILING"):ResolutionEngine().evaluate(profile(),vector(3),trigger_score=1,at=instant("1891-03-01T00:00:00"),transition_id="t")
    successor,transition=ResolutionEngine().evaluate(profile(),vector(2),trigger_score=1,at=instant("1891-03-01T00:00:00"),transition_id="t")
    assert successor.current.actor==2 and transition.transition_type=="PROMOTE"


def test_promotion_without_backing_requires_epistemic_realization():
    p=profile();p=ResolutionProfile(p.profile_id,p.target_id,p.current,p.evidence_ceiling,p.causal_floor,{},p.minimum_dwell_days,p.promotion_threshold,p.demotion_threshold,p.retained_invariants,p.information_loss_budget,p.reversible,p.last_transition_ordinal)
    with pytest.raises(ValueError,match="epistemic"):ResolutionEngine().evaluate(p,vector(2),trigger_score=1,at=instant("1891-03-01T00:00:00"),transition_id="t")
