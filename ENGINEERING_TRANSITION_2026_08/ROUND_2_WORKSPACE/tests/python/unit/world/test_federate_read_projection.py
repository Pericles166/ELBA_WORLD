from __future__ import annotations

import pytest

from elba_world_runtime.scheduler import ReadProjection, SchedulerError


def test_federate_read_projection():
    source = {"allowed": {"nested": [1]}, "secret": 2}
    projection=ReadProjection(source,frozenset({"allowed"}))
    allowed = projection.get("allowed")
    with pytest.raises(TypeError):
        allowed["nested"] = (2,)
    assert source == {"allowed": {"nested": [1]}, "secret": 2}
    with pytest.raises(SchedulerError) as caught: projection.get("secret")
    assert caught.value.code=="EW-SCHED-403-UNDECLARED_READ"
