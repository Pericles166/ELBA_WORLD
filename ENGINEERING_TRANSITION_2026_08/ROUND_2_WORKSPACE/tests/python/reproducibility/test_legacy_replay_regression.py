from __future__ import annotations

import pytest

from elba_world_runtime.adapters.hws35.checkpoint_bridge import import_development_fixture
from elba_world_runtime.canonical_json import canonical_sha256


pytestmark = pytest.mark.reproducibility


def test_hash_bound_legacy_fixture_replay_is_deterministic_and_nonofficial():
    legacy = {
        "hws_version": "3.5.0",
        "checkpoint_id": "legacy-fixture-1891-01",
        "countries": {"FRA": {"population": 38_000_000}},
    }
    source_hash = canonical_sha256(legacy)
    left = import_development_fixture(legacy, source_hash)
    right = import_development_fixture(dict(reversed(tuple(legacy.items()))), source_hash)
    assert left.v3_checkpoint_sha256 == right.v3_checkpoint_sha256
    assert left.projection["authority"] == "DERIVED_NONOFFICIAL"
    assert left.lane == "DIAGNOSTIC"

    mutated = {**legacy, "checkpoint_id": "silently-reinterpreted"}
    with pytest.raises(ValueError, match="CONTENT_MISMATCH"):
        import_development_fixture(mutated, source_hash)
