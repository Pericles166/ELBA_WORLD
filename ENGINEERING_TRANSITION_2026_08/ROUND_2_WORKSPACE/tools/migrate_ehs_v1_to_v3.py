"""Import EHS v1 inventories as content-bound, non-published V3 legacy objects."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from migration_common import (
    MigrationFailure,
    WORKSPACE_ROOT,
    canonical_sha256,
    deterministic_id,
    imported_directory,
    load_json,
    require_nonofficial_output,
    sha256_file,
    write_json_atomic,
)


DEFAULT_PLAN = WORKSPACE_ROOT / "migrations/plans/ehs-v1-to-ehs-v3.json"
MAPPING = WORKSPACE_ROOT / "migrations/mappings/ehs-v1-object-map.json"


def migrate(plan_path: Path) -> dict[str, Any]:
    plan = load_json(plan_path)
    if plan.get("official_output_forbidden") is not True:
        raise MigrationFailure("EHS migration plan must explicitly forbid official output")
    mapping = load_json(MAPPING)
    mapping_by_path = {entry["legacy_path"]: entry for entry in mapping["entries"]}
    objects: list[dict[str, Any]] = []
    subject_bindings: list[dict[str, Any]] = []
    for subject_id in ("ehs-v1", "source-ecology-v1", "ehrp-v1"):
        directory, record = imported_directory(subject_id)
        subject_bindings.append(
            {
                "subject_id": subject_id,
                "content_sha256": record["content_sha256"],
                "manifest_sha256": record["manifest"]["sha256"],
            }
        )
        for member in record["files"]:
            path = directory / Path(member["path"])
            ehs_mapping = mapping_by_path.get(member["path"]) if subject_id == "ehs-v1" else None
            objects.append(
                {
                    "object_id": (
                        ehs_mapping["v3_object_id"]
                        if ehs_mapping
                        else deterministic_id("ehs-import-object", subject_id, member["path"], member["sha256"])
                    ),
                    "source_subject_id": subject_id,
                    "legacy_path": member["path"],
                    "content_sha256": sha256_file(path),
                    "bytes": path.stat().st_size,
                    "projection_kind": (
                        ehs_mapping["projection_kind"]
                        if ehs_mapping
                        else "SOURCE_BOUND_LEGACY_RESEARCH_OBJECT"
                    ),
                    "claim_scope": "LEGACY_METHODOLOGY_OR_RESEARCH_EVIDENCE_ONLY",
                    "review_independence_inherited": False,
                    "publication_status_inherited": False,
                    "payload_retention": "VERIFIED_SCRATCH_COPY_BY_REFERENCE",
                }
            )
    objects.sort(key=lambda item: (item["source_subject_id"], item["legacy_path"].casefold()))
    result = {
        "schema": "ELBA-EHS-V3-LEGACY-IMPORT-CATALOG-1",
        "version": "3.0.0",
        "status": "DERIVED_NONOFFICIAL_EHS_IMPORT",
        "official": False,
        "publication_authorized": False,
        "review_independence_inherited": False,
        "migration_id": deterministic_id(
            "ehs-migration", sha256_file(plan_path), canonical_sha256(subject_bindings)
        ),
        "migration_plan_sha256": sha256_file(plan_path),
        "source_bindings": subject_bindings,
        "objects": objects,
        "object_count": len(objects),
        "information_loss_ledger": [
            {
                "scope": "RETROACTIVE_V3_REVIEWER_INDEPENDENCE",
                "classification": "NOT_INHERITED",
            },
            {
                "scope": "RETROACTIVE_V3_PUBLICATION_AUTHORITY",
                "classification": "NOT_INHERITED",
            },
            {
                "scope": "LEGACY_FILE_INTERNAL_SEMANTIC_NORMALIZATION",
                "classification": "PRESERVED_AS_CONTENT_BOUND_OBJECT_PENDING_EXPLICIT_ADMISSION",
            },
        ],
    }
    result["content_identity"] = canonical_sha256(result)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, default=DEFAULT_PLAN)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--official", action="store_true")
    args = parser.parse_args()
    if args.official:
        raise MigrationFailure("official EHS migration is not implemented or authorized")
    output = require_nonofficial_output(args.output)
    result = migrate(args.plan.resolve(strict=True))
    file_sha = write_json_atomic(output, result)
    print(json.dumps({"status": "PASS", "output": str(output), "sha256": file_sha, "content_identity": result["content_identity"]}, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (MigrationFailure, OSError, KeyError, ValueError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        raise SystemExit(2) from exc
