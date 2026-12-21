"""Run the complete nonofficial legacy migration rehearsal, never an official run."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from migrate_ehs_v1_to_v3 import migrate as migrate_ehs
from migrate_europe1890_hws35_to_v3 import migrate as migrate_world
from migration_common import (
    MigrationFailure,
    WORKSPACE_ROOT,
    load_json,
    require_nonofficial_output,
    sha256_file,
    write_json_atomic,
)
from validate_migration_roundtrip import validate
from verify_protected_paths import collect


PROTECTED_BASELINE = WORKSPACE_ROOT / "evidence/imports/protected-input-baseline.json"
EHS_PLAN = WORKSPACE_ROOT / "migrations/plans/ehs-v1-to-ehs-v3.json"


def integrity_against_baseline() -> dict[str, Any]:
    baseline = load_json(PROTECTED_BASELINE)
    expected = {row["path"]: (row["bytes"], row["sha256"]) for row in baseline["files"]}
    current_rows = collect()
    current = {row["path"]: (row["bytes"], row["sha256"]) for row in current_rows}
    added = sorted(set(current) - set(expected))
    removed = sorted(set(expected) - set(current))
    changed = sorted(key for key in set(expected) & set(current) if expected[key] != current[key])
    return {
        "status": "PASS" if not (added or removed or changed) else "FAIL",
        "baseline_sha256": sha256_file(PROTECTED_BASELINE),
        "file_count": len(current),
        "added": added,
        "removed": removed,
        "changed": changed,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--official", action="store_true")
    args = parser.parse_args()
    if args.official:
        raise MigrationFailure("official migration/run is not implemented or authorized")
    output_root = require_nonofficial_output(args.output)
    plan_path = args.plan.resolve(strict=True)
    before = integrity_against_baseline()
    if before["status"] != "PASS":
        raise MigrationFailure("protected roots differ from the WP00 baseline before rehearsal")

    world_path = output_root / "world-v3-derived-checkpoint.json"
    ehs_path = output_root / "ehs-v3-legacy-import.json"
    repeat_world_path = output_root / "repeat/world-v3-derived-checkpoint.json"
    repeat_ehs_path = output_root / "repeat/ehs-v3-legacy-import.json"
    write_json_atomic(world_path, migrate_world(plan_path))
    write_json_atomic(ehs_path, migrate_ehs(EHS_PLAN))
    write_json_atomic(repeat_world_path, migrate_world(plan_path))
    write_json_atomic(repeat_ehs_path, migrate_ehs(EHS_PLAN))

    validation = validate(world_path, ehs_path)
    reproducible = {
        "world_bitwise_equal": sha256_file(world_path) == sha256_file(repeat_world_path),
        "ehs_bitwise_equal": sha256_file(ehs_path) == sha256_file(repeat_ehs_path),
    }
    after = integrity_against_baseline()
    ok = (
        validation["status"] == "PASS"
        and all(reproducible.values())
        and before["status"] == "PASS"
        and after["status"] == "PASS"
    )
    receipt = {
        "schema": "ELBA-V3-NONOFFICIAL-MIGRATION-REHEARSAL-1",
        "status": "PASS" if ok else "FAIL",
        "official": False,
        "output_root": str(output_root),
        "world_output_sha256": sha256_file(world_path),
        "ehs_output_sha256": sha256_file(ehs_path),
        "validation": validation,
        "reproducibility": reproducible,
        "protected_before": before,
        "protected_after": after,
    }
    write_json_atomic(output_root / "migration-rehearsal-receipt.json", receipt)
    print(json.dumps(receipt, ensure_ascii=False, indent=2))
    return 0 if ok else 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (MigrationFailure, OSError, KeyError, ValueError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        raise SystemExit(2) from exc
