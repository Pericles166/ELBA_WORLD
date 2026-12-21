from __future__ import annotations

import pytest

from elba_world_runtime.lineage import AllocationDisposition, ContinuityItem, LineageAllocation, LineageEdge, LineageGraph


def test_lineage_and_inheritance_balance():
    item=ContinuityItem("population","population","old",1000,"persons")
    LineageAllocation("population",AllocationDisposition.DIVIDED,{"a":400,"b":600}).validate(item,{"a","b"})
    with pytest.raises(ValueError,match="unbalanced"): LineageAllocation("population",AllocationDisposition.DIVIDED,{"a":400,"b":500}).validate(item,{"a","b"})
    with pytest.raises(ValueError,match="nonnegative"): LineageAllocation("population",AllocationDisposition.DIVIDED,{"a":1100,"b":-100}).validate(item,{"a","b"})
    graph=LineageGraph().append(LineageEdge("old","a","e1","split",1))
    with pytest.raises(ValueError,match="cycle"): graph.append(LineageEdge("a","old","e2","merge",2))
