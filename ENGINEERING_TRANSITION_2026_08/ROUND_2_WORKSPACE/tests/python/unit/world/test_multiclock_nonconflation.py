from __future__ import annotations

from elba_world_runtime.clocks import MultiClockSet
from .helpers import instant


def test_multiclock_nonconflation():
    clocks=MultiClockSet(instant("1891-01-01T00:00:00"),instant("1890-12-31T00:00:00"),"2026-01-01T00:00:00Z","2026-02-01T00:00:00Z","2026-03-01T00:00:00Z","2026-04-01T00:00:00Z","2026-05-01T00:00:00Z","2026-06-01T00:00:00Z")
    values=clocks.as_dict();assert len(values)==8 and "current_month" not in values
    assert values["occurrence_time"]!=values["actor_knowledge_time"]


def test_legacy_24_hour_boundary_orders_equivalently():
    assert instant("1891-08-31T24:00:00")==instant("1891-09-01T00:00:00")
    assert instant("1891-08-31T24:00:00").original_label=="1891-08-31T24:00:00"
