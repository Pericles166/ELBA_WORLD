"""Create a derived, nonofficial V3 checkpoint from the bound August state."""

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
    imported_file,
    load_json,
    require_nonofficial_output,
    sha256_file,
    write_json_atomic,
)


DEFAULT_PLAN = WORKSPACE_ROOT / "migrations/plans/europe1890-hws35-to-world-v3.json"


def migrate(plan_path: Path) -> dict[str, Any]:
    plan = load_json(plan_path)
    if plan.get("official_output_forbidden") is not True:
        raise MigrationFailure("migration plan must explicitly forbid official output")
    source_path, source_record = imported_file("latest-actual-state")
    checkpoint_path, checkpoint_record = imported_file("latest-actual-checkpoint")
    capability_path, capability_record = imported_file("europe1890-capability")
    source = load_json(source_path)
    source_canonical_sha = canonical_sha256(source)
    expected_canonical_sha = source_record.get("canonical_state_sha256")
    if source_canonical_sha != expected_canonical_sha:
        raise MigrationFailure(
            f"legacy canonical state mismatch: {source_canonical_sha} != {expected_canonical_sha}"
        )

    plan_sha = sha256_file(plan_path)
    migration_id = deterministic_id(
        "migration", plan_sha, source_record["content_sha256"], source_canonical_sha
    )
    world_id = deterministic_id("world", migration_id, "global-world-v1")
    branch_id = deterministic_id("branch", migration_id, "derived-nonofficial")
    baseline_id = deterministic_id("baseline", migration_id, capability_record["content_sha256"])
    checkpoint_id = deterministic_id("checkpoint", branch_id, str(source.get("time")))

    countries = source.get("structural", {}).get("countries", {})
    actors = source.get("actors", {})
    if not isinstance(countries, dict) or not isinstance(actors, dict):
        raise MigrationFailure("legacy state country/actor containers are malformed")

    entities = []
    political_orders = []
    state_fact_count = 0
    for legacy_id, record in sorted(countries.items()):
        if not isinstance(record, dict):
            raise MigrationFailure(f"legacy country vector is not an object: {legacy_id}")
        entity = {
            "entity_id": f"urn:elba:v3:entity:europe1890:{legacy_id.casefold()}",
            "legacy_aliases": [legacy_id],
            "entity_kind": "POLITY_STATE_LIKE",
            "facets": ["POLITY", "STATE_CONTEXT", "TERRITORIAL_CONTEXT"],
            "lifecycle_status": "ACTIVE_AT_MIGRATION_INSTANT",
            "valid_time": {"at": source.get("time")},
            "legacy_state_vector": record,
            "source_ref": source_record["content_sha256"],
            "resolution": "LEGACY_EUROPE1890_FULL_VECTOR",
        }
        entities.append(entity)
        state_fact_count += sum(
            len(domain) if isinstance(domain, dict) else 1 for domain in record.values()
        )
        political_orders.append(
            {
                "entity_id": entity["entity_id"],
                "polity_facet": "PRESERVED_LEGACY_COUNTRY_ALIAS",
                "state_facet": "PRESERVED_LEGACY_COUNTRY_VECTOR",
                "government_facet": record.get("politics", {}).get(
                    "government_status", "UNKNOWN_NOT_PRESENT"
                ),
                "regime_facet": record.get("politics", {}).get(
                    "regime_type", "UNKNOWN_NOT_PRESENT"
                ),
                "sovereignty_facet": "OMITTED_UNRESOLVED",
                "territorial_facet": "PRESERVED_IN_LEGACY_WORLD_TERRITORIAL_OWNER",
                "recognition_facet": "OMITTED_UNRESOLVED",
            }
        )

    agency_episodes = []
    for legacy_actor_id, record in sorted(actors.items()):
        if not isinstance(record, dict):
            raise MigrationFailure(f"legacy actor slot is not an object: {legacy_actor_id}")
        country_alias = str(record.get("country", legacy_actor_id.split("::", 1)[0]))
        agency_episodes.append(
            {
                "episode_id": deterministic_id("agency-episode", migration_id, legacy_actor_id),
                "actor_id": f"urn:elba:v3:actor:europe1890:{legacy_actor_id.casefold()}",
                "legacy_actor_id": legacy_actor_id,
                "entity_context_id": f"urn:elba:v3:entity:europe1890:{country_alias.casefold()}",
                "valid_time": {"at": source.get("time")},
                "episode_status": "IMPORTED_TIME_BOUNDED_LEGACY_SLOT",
                "full_evolving_agent_claimed": False,
                "truth_access": "ACTOR_LOCAL_EPISTEMIC_PROJECTION_ONLY",
                "legacy_projection": record,
            }
        )

    accounted = {
        "actors": "/agency_episodes",
        "agency": "/legacy_extensions/agency",
        "canonical_anchor": "/legacy_extensions/canonical_anchor",
        "canonical_anchor_sha256": "/legacy_extensions/canonical_anchor_sha256",
        "epistemic": "/legacy_extensions/epistemic",
        "model_version": "/legacy_extensions/model_version",
        "provenance": "/legacy_extensions/provenance",
        "runtime": "/legacy_extensions/runtime",
        "schema_version": "/legacy_extensions/schema_version",
        "structural": "/entities,/political_orders,/legacy_extensions/world",
        "time": "/historical_time",
    }
    missing_accounting = sorted(set(source) - set(accounted))
    if missing_accounting:
        raise MigrationFailure(f"silent top-level field loss would occur: {missing_accounting}")

    result = {
        "schema": "ELBA-WORLD-V3-DERIVED-CHECKPOINT-1",
        "version": "3.0.0",
        "status": "DERIVED_NONOFFICIAL_MIGRATION_CANDIDATE",
        "official": False,
        "identities": {
            "migration_id": migration_id,
            "world_id": world_id,
            "branch_id": branch_id,
            "baseline_id": baseline_id,
            "checkpoint_id": checkpoint_id,
            "lane": "DERIVED_NONOFFICIAL_MIGRATION",
        },
        "historical_time": source.get("time"),
        "parent": {
            "legacy_state_file_sha256": source_record["content_sha256"],
            "legacy_state_canonical_sha256": source_canonical_sha,
            "legacy_checkpoint_file_sha256": checkpoint_record["content_sha256"],
            "legacy_checkpoint_filename": checkpoint_path.name,
            "capability_pack_sha256": capability_record["content_sha256"],
            "capability_pack_filename": capability_path.name,
            "migration_plan_sha256": plan_sha,
        },
        "entities": entities,
        "political_orders": political_orders,
        "agency_episodes": agency_episodes,
        "relations": source.get("structural", {}).get("world", {}),
        "coverage": {
            "legacy_europe1890": "PRESERVED_AT_LEGACY_RESOLUTION",
            "outside_legacy_boundary": "LATENT_UNKNOWN",
            "global_history_before_migration": "OMITTED_UNRESOLVED",
            "new_global_capability_claimed": False,
        },
        "legacy_extensions": {
            "agency": source.get("agency"),
            "canonical_anchor": source.get("canonical_anchor"),
            "canonical_anchor_sha256": source.get("canonical_anchor_sha256"),
            "epistemic": source.get("epistemic"),
            "model_version": source.get("model_version"),
            "provenance": source.get("provenance"),
            "runtime": source.get("runtime"),
            "schema_version": source.get("schema_version"),
            "world": source.get("structural", {}).get("world"),
        },
        "field_coverage": {
            "source_top_level_keys": sorted(source),
            "accounted_top_level_keys": accounted,
            "unaccounted_top_level_keys": [],
            "country_count": len(countries),
            "entity_count": len(entities),
            "actor_count": len(actors),
            "agency_episode_count": len(agency_episodes),
            "legacy_state_fact_leaf_groups": state_fact_count,
        },
        "information_loss_ledger": [
            {
                "scope": "PRE_MIGRATION_GLOBAL_HISTORY_OUTSIDE_EUROPE1890",
                "classification": "LATENT_UNKNOWN",
                "reason": "The source capability did not represent a closed global historical world.",
            },
            {
                "scope": "LEGACY_ACTOR_EVOLUTION_BEFORE_MIGRATION",
                "classification": "OMITTED_UNRESOLVED",
                "reason": "A fixed legacy actor slot is not retroactively claimed as a V3 evolving agent.",
            },
            {
                "scope": "POLITY_STATE_GOVERNMENT_REGIME_SOVEREIGNTY_RECOGNITION_SEPARATION",
                "classification": "PARTIALLY_PRESERVED_WITH_EXPLICIT_UNRESOLVED_FACETS",
                "reason": "The legacy country vector does not prove all V3 facet distinctions.",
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
        raise MigrationFailure("official migration is not implemented or authorized")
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
