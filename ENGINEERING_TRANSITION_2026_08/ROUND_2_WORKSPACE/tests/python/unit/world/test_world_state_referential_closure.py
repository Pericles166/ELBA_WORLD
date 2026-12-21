from __future__ import annotations

import pytest

from elba_world_runtime.entity_store import RelationRecord
from elba_world_runtime.state import WorldState
from .helpers import instant, ref


def world(**extra):
    fields=dict(world_id="w",schema_version="3.0.0",baseline_id="b",branch_id="br",lane="DIAGNOSTIC",valid_time=instant(),transaction_time="2026-08-25T00:00:00Z",foundational_canon_anchor_ref=ref("canon"),entity_ids=frozenset({"a"}))
    fields.update(extra); return WorldState(**fields)


def test_world_state_referential_closure():
    relation=RelationRecord("r","recognizes","a","missing",__import__("elba_world_runtime.state",fromlist=["ValidInterval"]).ValidInterval(instant()),provenance_refs=(ref("p"),))
    with pytest.raises(ValueError,match="unresolved relation endpoint"): world(relations=(relation,))


def test_world_lane_separation():
    with pytest.raises(ValueError): world(lane="CANON")
