from __future__ import annotations

import pytest

from migrate_europe1890_hws35_to_v3 import DEFAULT_PLAN, migrate
from migration_common import imported_file, load_json


@pytest.mark.migration
def test_every_legacy_top_level_and_country_path_is_preserved_or_accounted() -> None:
    migrated = migrate(DEFAULT_PLAN)
    source_path, _ = imported_file("latest-actual-state")
    source = load_json(source_path)
    assert set(migrated["field_coverage"]["accounted_top_level_keys"]) == set(source)
    assert migrated["field_coverage"]["unaccounted_top_level_keys"] == []
    by_alias = {entity["legacy_aliases"][0]: entity for entity in migrated["entities"]}
    for legacy_id, value in source["structural"]["countries"].items():
        assert by_alias[legacy_id]["legacy_state_vector"] == value
        assert by_alias[legacy_id]["source_ref"] == migrated["parent"]["legacy_state_file_sha256"]
