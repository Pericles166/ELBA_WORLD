"""WP03 legacy migration safety, coverage, and reproducibility tests."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from migrate_ehs_v1_to_v3 import DEFAULT_PLAN as EHS_PLAN
from migrate_ehs_v1_to_v3 import migrate as migrate_ehs
from migrate_europe1890_hws35_to_v3 import DEFAULT_PLAN as WORLD_PLAN
from migrate_europe1890_hws35_to_v3 import migrate as migrate_world
from migration_common import MigrationFailure, WORKSPACE_ROOT, canonical_sha256, require_nonofficial_output
from validate_migration_roundtrip import content_identity, validate_ehs, validate_world


@pytest.mark.migration
def test_world_migration_is_deterministic_complete_and_nonofficial() -> None:
    first = migrate_world(WORLD_PLAN)
    second = migrate_world(WORLD_PLAN)
    assert canonical_sha256(first) == canonical_sha256(second)
    assert first["official"] is False
    assert first["field_coverage"]["unaccounted_top_level_keys"] == []
    assert first["field_coverage"]["entity_count"] == 64
    assert first["field_coverage"]["agency_episode_count"] == 233
    assert first["coverage"]["outside_legacy_boundary"] == "LATENT_UNKNOWN"
    assert first["content_identity"] == content_identity(first)
    assert validate_world(first)["status"] == "PASS"


@pytest.mark.migration
def test_ehs_migration_preserves_all_inventory_objects_without_promotion() -> None:
    migrated = migrate_ehs(EHS_PLAN)
    assert migrated["object_count"] == 105
    assert migrated["official"] is False
    assert migrated["publication_authorized"] is False
    assert migrated["review_independence_inherited"] is False
    assert validate_ehs(migrated)["status"] == "PASS"


@pytest.mark.migration
def test_output_boundary_rejects_outside_and_authority_looking_paths() -> None:
    with pytest.raises(MigrationFailure):
        require_nonofficial_output(WORKSPACE_ROOT.parent / "outside.json")
    with pytest.raises(MigrationFailure):
        require_nonofficial_output(WORKSPACE_ROOT / "runtime/scratch/official_runs/result.json")
    with pytest.raises(MigrationFailure):
        require_nonofficial_output(WORKSPACE_ROOT / "runtime/scratch/Canon/result.json")


@pytest.mark.migration
@pytest.mark.parametrize(
    "tool,plan",
    [
        ("migrate_europe1890_hws35_to_v3.py", WORLD_PLAN),
        ("migrate_ehs_v1_to_v3.py", EHS_PLAN),
    ],
)
def test_official_flag_is_rejected(tool: str, plan: Path) -> None:
    result = subprocess.run(
        [
            sys.executable,
            "-B",
            str(WORKSPACE_ROOT / "tools" / tool),
            "--plan",
            str(plan),
            "--output",
            str(WORKSPACE_ROOT / "runtime/scratch/rejected/result.json"),
            "--official",
        ],
        cwd=WORKSPACE_ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert "not implemented or authorized" in result.stderr
