from __future__ import annotations

import pytest

from elba_world_runtime.federates.global_flows import GlobalFlowFederate

from .test_global_boundary_no_silent_zero import manifest
from .helpers import instant


def test_external_region_flow_emits_equal_reciprocal_effects():
    federate=GlobalFlowFederate(manifest())
    effects=federate.reciprocal_effects({"edge":17.5},instant(),0)
    assert len(effects)==2
    assert sum(effect.value for effect in effects)==0
    assert {effect.selector for effect in effects}=={"flow/asia/trade","flow/europe/trade"}
    assert {effect.resolver_id for effect in effects}=={"reciprocal"}


def test_external_region_flow_cannot_be_omitted_or_nonfinite():
    federate=GlobalFlowFederate(manifest())
    with pytest.raises(ValueError,match="SILENT_BOUNDARY"):federate.reciprocal_effects({},instant(),0)
    with pytest.raises(ValueError,match="finite"):federate.reciprocal_effects({"edge":float("nan")},instant(),0)
