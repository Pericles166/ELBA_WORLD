from __future__ import annotations

from dataclasses import replace

import pytest

from elba_world_runtime.branches import RngAddress,SemanticRng
from .helpers import instant,ref


def address(entity):return RngAddress("baseline","branch","realization","component",entity,"process","variable",instant(),"choice",0)


def test_rng_address_stability_under_roster_change():
    left=SemanticRng("1"*64,ref("rng-policy"));expected=left.uniform(address("actor-a"))
    right=SemanticRng("1"*64,ref("rng-policy"));right.uniform(address("unrelated-new-actor"));observed=right.uniform(address("actor-a"))
    assert expected==observed
    with pytest.raises(ValueError,match="draw index"):
        replace(address("actor-a"),draw_index=-1)


def test_rng_replay_trace_is_address_bound():
    rng=SemanticRng("2"*64,ref("rng-policy"));value=rng.uniform(address("actor"));entry=rng.trace[0]
    assert entry.value==value and entry.address.semantic_entity_id=="actor" and len(entry.digest_hex)==64
    replay=SemanticRng("2"*64,ref("rng-policy"))
    assert replay.verify_replay((entry,)) == (value,)
    with pytest.raises(ValueError,match="consumed twice"):
        rng.uniform(address("actor"))
    tampered=replace(entry,value=entry.value+1e-12)
    with pytest.raises(ValueError,match="address/value mismatch"):
        SemanticRng("2"*64,ref("rng-policy")).verify_replay((tampered,))
    with pytest.raises(ValueError,match="algorithm/profile/policy mismatch"):
        SemanticRng("2"*64,ref("other-policy")).verify_replay((entry,))
