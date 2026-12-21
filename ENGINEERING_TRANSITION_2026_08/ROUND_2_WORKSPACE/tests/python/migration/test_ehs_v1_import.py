from __future__ import annotations

import pytest

from migrate_ehs_v1_to_v3 import DEFAULT_PLAN, migrate
from migration_common import imported_directory


@pytest.mark.migration
def test_ehs_v1_source_ecology_and_ehrp_import_exactly_without_status_promotion() -> None:
    migrated = migrate(DEFAULT_PLAN)
    expected = set()
    for subject in ("ehs-v1", "source-ecology-v1", "ehrp-v1"):
        _, record = imported_directory(subject)
        expected.update((subject, item["path"], item["sha256"]) for item in record["files"])
    actual = {
        (item["source_subject_id"], item["legacy_path"], item["content_sha256"])
        for item in migrated["objects"]
    }
    assert actual == expected
    assert migrated["review_independence_inherited"] is False
    assert migrated["publication_authorized"] is False
    assert all(item["claim_scope"].endswith("ONLY") for item in migrated["objects"])
