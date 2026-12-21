from __future__ import annotations

import pytest

from elba_world_runtime.political import PoliticalFacet,PoliticalOrderState,assert_cross_facet_consistency
from elba_world_runtime.state import ValidInterval
from .helpers import instant,ref


def facet(identity,kind,start="1891-01-01T00:00:00",perspective="model",status="ASSERTED"):return PoliticalFacet(identity,"country",kind,ref(identity),ValidInterval(instant(start)),perspective,status,provenance_refs=(ref("p"),))


def test_government_replacement_without_state_dissolution():
    state=PoliticalOrderState({"polity":facet("polity","polity"),"state":facet("state","state"),"old-gov":facet("old-gov","government")})
    candidate=state.apply_bundle((facet("new-gov","government","1892-01-01T00:00:00"),),("old-gov",))
    assert candidate.facets["state"]==state.facets["state"] and candidate.facets["new-gov"].facet_type=="government"
    assert candidate.facets["old-gov"].status=="SUPERSEDED"
    assert candidate.facets["old-gov"].valid_interval.end==instant("1892-01-01T00:00:00")
    regime_state=PoliticalOrderState({"polity":facet("polity","polity"),"state":facet("state","state"),"old-regime":facet("old-regime","regime")})
    regime_candidate=regime_state.apply_bundle((facet("new-regime","regime","1892-01-01T00:00:00"),),("old-regime",))
    assert regime_candidate.facets["state"]==regime_state.facets["state"]
    with pytest.raises(ValueError,match="one effective time"):
        regime_state.apply_bundle((facet("new-regime","regime","1892-01-01T00:00:00"),facet("recognition","recognition","1893-01-01T00:00:00")),("old-regime",))


def test_government_cannot_collapse_missing_polity():
    with pytest.raises(ValueError,match="polity"):assert_cross_facet_consistency(PoliticalOrderState({"gov":facet("gov","government")}),{"country"})
    base=PoliticalOrderState({
        "polity":facet("polity","polity"),
        "sovereignty:model":facet("sovereignty:model","sovereignty",perspective="model",status="CONTESTED"),
        "sovereignty:claimant":facet("sovereignty:claimant","sovereignty",perspective="claimant",status="CONTESTED"),
        "territory":facet("territory","territory"),
        "control":facet("control","control"),
        "recognition":facet("recognition","recognition"),
    })
    assert len(base.for_subject("country","sovereignty"))==2
    assert base.facets["territory"].value_ref!=base.facets["sovereignty:model"].value_ref
    changed=base.apply_bundle((facet("recognition:new","recognition","1892-01-01T00:00:00"),),("recognition",))
    assert changed.facets["recognition"].status=="SUPERSEDED"
    with pytest.raises(ValueError,match="continuity conflict"):
        base.apply_bundle((facet("territory:new","territory","1892-01-01T00:00:00"),))
