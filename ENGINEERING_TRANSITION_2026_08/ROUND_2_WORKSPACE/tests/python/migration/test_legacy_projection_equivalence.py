from __future__ import annotations

import pytest

from migrate_europe1890_hws35_to_v3 import DEFAULT_PLAN, migrate
from migration_common import imported_file, load_json


@pytest.mark.migration
def test_legacy_world_actor_and_agency_projections_are_semantically_equal() -> None:
    migrated = migrate(DEFAULT_PLAN)
    source_path, _ = imported_file("latest-actual-state")
    source = load_json(source_path)
    assert migrated["relations"] == source["structural"]["world"]
    assert migrated["legacy_extensions"]["agency"] == source["agency"]
    by_legacy_actor = {episode["legacy_actor_id"]: episode for episode in migrated["agency_episodes"]}
    for legacy_id, value in source["actors"].items():
        assert by_legacy_actor[legacy_id]["legacy_projection"] == value
        assert by_legacy_actor[legacy_id]["full_evolving_agent_claimed"] is False
