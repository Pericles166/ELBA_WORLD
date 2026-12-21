"""Validate that legacy-to-V3 migration preserved every declared source object."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from migration_common import (
    MigrationFailure,
    canonical_sha256,
    imported_directory,
    imported_file,
    load_json,
    require_nonofficial_output,
    sha256_file,
    write_json_atomic,
)


def content_identity(document: dict[str, Any]) -> str:
    payload = dict(document)
    payload.pop("content_identity", None)
    return canonical_sha256(payload)


def validate_world(migrated: dict[str, Any]) -> dict[str, Any]:
    source_path, source_record = imported_file("latest-actual-state")
    source = load_json(source_path)
    errors: list[str] = []
    if migrated.get("official") is not False:
        errors.append("world migration is not explicitly nonofficial")
    if migrated.get("content_identity") != content_identity(migrated):
        errors.append("world content identity mismatch")
    if migrated.get("parent", {}).get("legacy_state_file_sha256") != source_record["content_sha256"]:
        errors.append("world parent file hash mismatch")
    if migrated.get("parent", {}).get("legacy_state_canonical_sha256") != canonical_sha256(source):
        errors.append("world parent canonical hash mismatch")
    if migrated.get("field_coverage", {}).get("unaccounted_top_level_keys") != []:
        errors.append("world migration reports unaccounted top-level fields")
    accounted = set(migrated.get("field_coverage", {}).get("accounted_top_level_keys", {}))
    if accounted != set(source):
        errors.append("world top-level field accounting is incomplete")

    legacy_countries = source["structural"]["countries"]
    aliases = {
        alias
        for entity in migrated.get("entities", [])
        for alias in entity.get("legacy_aliases", [])
    }
    if aliases != set(legacy_countries):
        errors.append("country/entity alias coverage mismatch")
    legacy_actors = source["actors"]
    migrated_actor_ids = {
        item.get("legacy_actor_id") for item in migrated.get("agency_episodes", [])
    }
    if migrated_actor_ids != set(legacy_actors):
        errors.append("actor/agency-episode coverage mismatch")
    if migrated.get("relations") != source["structural"]["world"]:
        errors.append("legacy world relation container changed")

    extensions = migrated.get("legacy_extensions", {})
    for key in (
        "agency",
        "canonical_anchor",
        "canonical_anchor_sha256",
        "epistemic",
        "model_version",
        "provenance",
        "runtime",
        "schema_version",
    ):
        if extensions.get(key) != source.get(key):
            errors.append(f"legacy extension changed or missing: {key}")
    return {
        "status": "PASS" if not errors else "FAIL",
        "errors": errors,
        "source_sha256": source_record["content_sha256"],
        "source_canonical_sha256": canonical_sha256(source),
        "country_count": len(legacy_countries),
        "actor_count": len(legacy_actors),
    }


def validate_ehs(migrated: dict[str, Any]) -> dict[str, Any]:
    expected: set[tuple[str, str, str, int]] = set()
    for subject_id in ("ehs-v1", "source-ecology-v1", "ehrp-v1"):
        _, record = imported_directory(subject_id)
        expected.update(
            (subject_id, item["path"], item["sha256"], item["bytes"])
            for item in record["files"]
        )
    actual = {
        (
            item.get("source_subject_id"),
            item.get("legacy_path"),
            item.get("content_sha256"),
            item.get("bytes"),
        )
        for item in migrated.get("objects", [])
    }
    errors: list[str] = []
    if migrated.get("official") is not False:
        errors.append("EHS migration is not explicitly nonofficial")
    if migrated.get("publication_authorized") is not False:
        errors.append("EHS migration inherited publication authority")
    if migrated.get("review_independence_inherited") is not False:
        errors.append("EHS migration inherited reviewer independence")
    if migrated.get("content_identity") != content_identity(migrated):
        errors.append("EHS content identity mismatch")
    if expected != actual:
        errors.append("EHS inventory/object coverage mismatch")
    return {
        "status": "PASS" if not errors else "FAIL",
        "errors": errors,
        "expected_object_count": len(expected),
        "actual_object_count": len(actual),
    }


def validate(world_path: Path, ehs_path: Path) -> dict[str, Any]:
    world = validate_world(load_json(world_path))
    ehs = validate_ehs(load_json(ehs_path))
    ok = world["status"] == "PASS" and ehs["status"] == "PASS"
    return {
        "schema": "ELBA-V3-MIGRATION-ROUNDTRIP-VALIDATION-1",
        "status": "PASS" if ok else "FAIL",
        "world": world,
        "ehs": ehs,
        "world_output_sha256": sha256_file(world_path),
        "ehs_output_sha256": sha256_file(ehs_path),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--world", type=Path, required=True)
    parser.add_argument("--ehs", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = validate(args.world.resolve(strict=True), args.ehs.resolve(strict=True))
    if args.output:
        write_json_atomic(require_nonofficial_output(args.output), result)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "PASS" else 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (MigrationFailure, OSError, KeyError, ValueError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        raise SystemExit(2) from exc
