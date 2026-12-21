from __future__ import annotations

import pytest

from elba_world_runtime.resolution import ResolutionEngine
from .test_resolution_evidence_ceiling import profile,vector
from .helpers import instant


def test_resolution_hysteresis():
    engine=ResolutionEngine();p=profile()
    with pytest.raises(ValueError,match="threshold"):engine.evaluate(p,vector(2),trigger_score=.7,at=instant("1891-03-01T00:00:00"),transition_id="t")
    with pytest.raises(ValueError,match="dwell"):engine.evaluate(p,vector(2),trigger_score=1,at=instant("1891-01-10T00:00:00"),transition_id="t")


def test_profile_rejects_no_hysteresis_band():
    p=profile()
    with pytest.raises(ValueError,match="hysteresis"):type(p)(p.profile_id,p.target_id,p.current,p.evidence_ceiling,p.causal_floor,p.latent_backing,30,.5,.5,p.retained_invariants,2,True,p.last_transition_ordinal)
