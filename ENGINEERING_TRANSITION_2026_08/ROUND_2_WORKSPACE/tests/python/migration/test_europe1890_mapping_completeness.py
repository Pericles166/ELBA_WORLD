from __future__ import annotations

import json
from pathlib import Path

import pytest

from migration_common import WORKSPACE_ROOT, imported_file, sha256_file


@pytest.mark.migration
def test_all_legacy_country_actor_agency_and_relation_ids_are_mapped() -> None:
    source_path, source_record = imported_file("day0-realization")
    source = json.loads(source_path.read_text(encoding="utf-8-sig"))
    mapping_root = WORKSPACE_ROOT / "migrations/mappings"
    ids = json.loads((mapping_root / "europe1890-legacy-id-map.json").read_text())
    facets = json.loads((mapping_root / "europe1890-country-entity-facets.json").read_text())
    relations = json.loads((mapping_root / "europe1890-relation-map.json").read_text())
    assert ids["source_sha256"] == source_record["content_sha256"]
    assert {row["legacy_id"] for row in ids["country_ids"]} == set(source["structural"]["countries"])
    assert {row["legacy_id"] for row in ids["actor_ids"]} == set(source["actors"])
    assert {row["legacy_id"] for row in facets["entries"]} == set(source["structural"]["countries"])
    assert {row["legacy_pointer"].rsplit("/", 1)[-1] for row in relations["containers"]} == set(source["structural"]["world"])
