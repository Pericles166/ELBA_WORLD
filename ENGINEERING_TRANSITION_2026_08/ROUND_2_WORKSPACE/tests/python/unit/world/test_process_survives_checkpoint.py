from __future__ import annotations

import json

import pytest

from elba_world_runtime.canonical_json import canonical_bytes, canonical_sha256
from elba_world_runtime.causality import CausalEdge, CausalGraph
from elba_world_runtime.processes import CausalProcess, ProcessQueue, ScheduledTransition
from .helpers import instant


def test_process_survives_checkpoint():
    transition=ScheduledTransition(instant("1891-12-01T00:00:00").normalized_ordinal,"delayed","process","component",{"effect":5})
    late=ScheduledTransition(instant("1891-12-01T00:00:00").normalized_ordinal,"late","process","component",{"effect":6},0.75)
    process=CausalProcess("process","delayed-effect",(),(),(),instant(),{"stage":"active"},(late,transition))
    queue=ProcessQueue((process,)); payload=canonical_bytes(queue.content()); restored=json.loads(payload)
    assert canonical_sha256(queue.content())==canonical_sha256(restored)
    noon=instant("1891-12-01T12:00:00")
    assert [item.transition_id for item in queue.due(noon)] == ["delayed"]
    assert queue.due(instant("1892-01-01T00:00:00"))[0].transition_id=="delayed"
    with pytest.raises(ValueError,match="duplicate process identity"):
        ProcessQueue((process,process))
    edge=CausalEdge("edge","source","target","mechanism",30.0,0.5)
    assert CausalGraph((edge,)).effects_of("source") == (edge,)
    with pytest.raises(ValueError,match="finite and nonnegative"):
        CausalEdge("invalid","source","target","mechanism",-1.0,0.5)
