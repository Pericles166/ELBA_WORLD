from __future__ import annotations

import pytest

from migrate_ehs_v1_to_v3 import DEFAULT_PLAN as EHS_PLAN
from migrate_ehs_v1_to_v3 import migrate as migrate_ehs
from migrate_europe1890_hws35_to_v3 import DEFAULT_PLAN as WORLD_PLAN
from migrate_europe1890_hws35_to_v3 import migrate as migrate_world
from migration_common import canonical_sha256, imported_file, sha256_file


@pytest.mark.migration
def test_forward_migration_is_repeatable_and_rollback_selects_immutable_parent() -> None:
    parent_path, parent_record = imported_file("latest-actual-state")
    before = sha256_file(parent_path)
    first_world = migrate_world(WORLD_PLAN)
    first_ehs = migrate_ehs(EHS_PLAN)
    second_world = migrate_world(WORLD_PLAN)
    second_ehs = migrate_ehs(EHS_PLAN)
    assert canonical_sha256(first_world) == canonical_sha256(second_world)
    assert canonical_sha256(first_ehs) == canonical_sha256(second_ehs)
    assert first_world["parent"]["legacy_state_file_sha256"] == parent_record["content_sha256"]
    assert sha256_file(parent_path) == before
    assert first_world["official"] is False and first_ehs["official"] is False
    # Rollback is an identity selection of the immutable parent, never a reverse write.
    rollback_selection = first_world["parent"]["legacy_state_file_sha256"]
    assert rollback_selection == before
