"""Generate deterministic, non-authoritative V3 compatibility mappings.

The mappings preserve legacy identifiers and projection shapes.  They do not
assert new historical facts, merge identities, or confer V3 authority.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import uuid
from pathlib import Path
from typing import Any

from workspace_guard import PROJECT_ROOT, WORKSPACE_ROOT, require_protected_source


SOURCE = require_protected_source(
    PROJECT_ROOT
    / "HWS/sources/day1_launch_v1.0.2/realization/EUROPE1890_DAY0_ACTUAL_REALIZATION.json"
)
EHS_MANIFEST = require_protected_source(PROJECT_ROOT / "EHS/v1.0.0/MANIFEST.json")
OUTPUT = WORKSPACE_ROOT / "migrations" / "mappings"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    digest.update(path.read_bytes())
    return digest.hexdigest()


def slug(value: str) -> str:
    normalized = re.sub(r"[^a-z0-9]+", "-", value.casefold()).strip("-")
    return normalized or hashlib.sha256(value.encode("utf-8")).hexdigest()[:16]


def entity_id(legacy_id: str) -> str:
    return f"urn:elba:v3:entity:europe1890:{slug(legacy_id)}"


def actor_id(legacy_id: str) -> str:
    return f"urn:elba:v3:actor:europe1890:{slug(legacy_id)}"


def write_json(name: str, value: Any) -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    destination = OUTPUT / name
    temporary = destination.with_name(f".{name}.partial-{uuid.uuid4().hex}")
    temporary.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    os.replace(temporary, destination)


def base(schema: str) -> dict[str, Any]:
    return {
        "schema": schema,
        "version": "1.0.0",
        "status": "MECHANICAL_IMPORT_BINDING_NOT_HISTORICAL_ASSERTION",
        "source": str(SOURCE),
        "source_sha256": sha256_file(SOURCE),
        "rules": [
            "legacy identifiers remain immutable aliases",
            "mapping does not merge or split historical identity",
            "mapping does not confer qualification, activation, Canon, or Actual status",
            "unknown legacy semantics remain explicitly unresolved",
        ],
    }


def classify_ehs(path: str) -> str:
    upper = path.upper()
    if "SOURCE" in upper or "BIBLIO" in upper:
        return "SOURCE_CATALOG_ARTIFACT"
    if "CLAIM" in upper:
        return "CLAIM_OR_CLAIM_POLICY_ARTIFACT"
    if "REVIEW" in upper or "QUALIFICATION" in upper:
        return "REVIEW_OR_QUALIFICATION_ARTIFACT"
    if "EVIDENCE" in upper or "EHRP" in upper:
        return "EVIDENCE_RESEARCH_ARTIFACT"
    if "MANIFEST" in upper or "INVENTORY" in upper:
        return "MANIFEST_ARTIFACT"
    return "LEGACY_EHS_ARTIFACT_UNRESOLVED_SUBTYPE"


def main() -> int:
    day0 = json.loads(SOURCE.read_text(encoding="utf-8-sig"))
    countries = day0["structural"]["countries"]
    actors = day0["actors"]
    agency = day0["agency"]

    identifier_map = base("ELBA-V3-EUROPE1890-LEGACY-ID-MAP-1")
    identifier_map["country_ids"] = [
        {
            "legacy_id": legacy_id,
            "v3_entity_id": entity_id(legacy_id),
            "legacy_container": f"/structural/countries/{legacy_id}",
        }
        for legacy_id in sorted(countries)
    ]
    identifier_map["actor_ids"] = [
        {
            "legacy_id": legacy_id,
            "v3_actor_id": actor_id(legacy_id),
            "country_alias": record.get("country"),
            "v3_entity_id": entity_id(record.get("country", legacy_id.split("::", 1)[0])),
        }
        for legacy_id, record in sorted(actors.items())
    ]
    identifier_map["agency_registry_ids"] = {
        registry: [
            {
                "legacy_id": legacy_id,
                "v3_entity_id": entity_id(f"{registry}:{legacy_id}"),
            }
            for legacy_id in sorted(values)
        ]
        for registry, values in sorted(agency.items())
        if registry in {"factions", "institutions", "members", "offices", "organizations", "persons"}
        and isinstance(values, dict)
    }
    identifier_map["counts"] = {
        "countries": len(identifier_map["country_ids"]),
        "actors": len(identifier_map["actor_ids"]),
        "agency_registry_objects": sum(
            len(values) for values in identifier_map["agency_registry_ids"].values()
        ),
    }
    write_json("europe1890-legacy-id-map.json", identifier_map)

    facets = base("ELBA-V3-EUROPE1890-COUNTRY-ENTITY-FACET-MAP-1")
    facets["entries"] = [
        {
            "legacy_id": legacy_id,
            "v3_entity_id": entity_id(legacy_id),
            "legacy_projection_kind": "COUNTRY_STATE_VECTOR",
            "compatibility_facets": ["POLITY_STATE_LIKE", "TERRITORIAL_CONTEXT"],
            "political_order_hint": record.get("politics", {}).get("regime_type", "UNKNOWN"),
            "identity_resolution": "PRESERVED_LEGACY_ALIAS_PENDING_EVIDENCE_BOUND_ADJUDICATION",
        }
        for legacy_id, record in sorted(countries.items())
    ]
    facets["count"] = len(facets["entries"])
    write_json("europe1890-country-entity-facets.json", facets)

    agency_map = base("ELBA-V3-EUROPE1890-ACTOR-AGENCY-MAP-1")
    agency_map["actors"] = [
        {
            "legacy_actor_id": legacy_id,
            "v3_actor_id": actor_id(legacy_id),
            "v3_entity_id": entity_id(record.get("country", legacy_id.split("::", 1)[0])),
            "role_token": legacy_id.split("::", 1)[1] if "::" in legacy_id else "UNRESOLVED",
            "adapter_identity_semantics": record.get(
                "adapter_identity_semantics", "UNKNOWN_NOT_PRESENT"
            ),
            "truth_access": "LEGACY_ACTOR_LOCAL_EPISTEMIC_PROJECTION_ONLY",
        }
        for legacy_id, record in sorted(actors.items())
    ]
    agency_map["agency_registries"] = {
        key: {
            "legacy_pointer": f"/agency/{key}",
            "record_count": len(value),
            "v3_projection": key.upper(),
        }
        for key, value in sorted(agency.items())
        if isinstance(value, (dict, list))
    }
    agency_map["actor_count"] = len(agency_map["actors"])
    write_json("europe1890-actor-agency-map.json", agency_map)

    world = day0["structural"]["world"]
    relation_map = base("ELBA-V3-EUROPE1890-RELATION-MAP-1")
    relation_map["containers"] = [
        {
            "legacy_pointer": f"/structural/world/{name}",
            "legacy_shape": type(value).__name__.upper(),
            "record_count": len(value) if hasattr(value, "__len__") else None,
            "v3_projection": {
                "trade_edges": "CAUSAL_RELATION_TRADE",
                "migration_edges": "CAUSAL_RELATION_MIGRATION",
                "diplomatic_edges": "CAUSAL_RELATION_DIPLOMACY",
                "treaties": "INSTITUTIONAL_RELATION_TREATY",
                "treaty_obligations": "INSTITUTIONAL_RELATION_OBLIGATION",
                "multilateral_treaties": "INSTITUTIONAL_RELATION_MULTILATERAL_TREATY",
                "territorial_owner": "TERRITORIAL_CONTROL_ASSERTION",
                "conflicts": "CAUSAL_PROCESS_CONFLICT",
                "crises": "CAUSAL_PROCESS_CRISIS",
            }.get(name, "LEGACY_WORLD_RELATION_OR_CATALOG_UNRESOLVED_SUBTYPE"),
        }
        for name, value in sorted(world.items())
    ]
    relation_map["container_count"] = len(relation_map["containers"])
    write_json("europe1890-relation-map.json", relation_map)

    ehs_manifest = json.loads(EHS_MANIFEST.read_text(encoding="utf-8-sig"))
    ehs_map = {
        "schema": "ELBA-V3-EHS-V1-OBJECT-MAP-1",
        "version": "1.0.0",
        "status": "MECHANICAL_IMPORT_BINDING_NOT_RESEARCH_ADJUDICATION",
        "source_manifest": str(EHS_MANIFEST),
        "source_manifest_sha256": sha256_file(EHS_MANIFEST),
        "entries": [
            {
                "legacy_path": record["path"],
                "legacy_sha256": record["sha256"],
                "legacy_bytes": record["bytes"],
                "v3_object_id": f"urn:elba:v3:ehs-import:{slug(record['path'])}",
                "projection_kind": classify_ehs(record["path"]),
                "authority_semantics": "IMPORTED_EVIDENCE_ONLY_NO_PUBLICATION_AUTHORITY",
            }
            for record in sorted(ehs_manifest["files"], key=lambda item: item["path"].casefold())
        ],
    }
    ehs_map["count"] = len(ehs_map["entries"])
    write_json("ehs-v1-object-map.json", ehs_map)
    print("PASS: generated five deterministic legacy mapping artifacts")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
