"""Deterministic, read-only conversion of the allowlisted HWS Day-0 sources.

The converter never writes to HWS, Canon, or engineering-transition roots.  It
verifies exact bytes, reconciles distinct entity namespaces, and emits only
workspace-owned nonofficial candidate artifacts.
"""

from __future__ import annotations

import hashlib
import json
import math
import stat
import zipfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any, Final, Mapping, Sequence

from .sr7_world_state import (
    RECONCILIATION_CLASSIFICATION,
    RECONCILIATION_SCHEMA,
    RECONCILIATION_VERSION,
    RUNTIME_PROJECTION_SCHEMA,
    WORLD_STATE_CLASSIFICATION,
    WORLD_STATE_SCHEMA,
    WORLD_STATE_VERSION,
    EntityReconciliation,
    SR7WorldState,
    canonical_json_bytes,
    canonical_sha256,
    parse_json_bytes,
)


CONVERTER_ID: Final = "ELBA-SR7-HWS35-DETERMINISTIC-CONVERTER/1"
CONVERTER_VERSION: Final = "1.0.0"
DAY0_TIME: Final = "1890-12-31T23:59:59"
NEXT_RUNTIME_DATE: Final = "1891-01-01"

CAPABILITY_ARCHIVE_SHA256: Final = (
    "f0ac5c258612ae2cdbb14ef8febcd6e33649f7eb557250836ffe7aa9bdd0880d"
)
CAPABILITY_MANIFEST_SHA256: Final = (
    "0e5770054558893585913baacc95b856d13420134197608095c1649df588ba77"
)
LAUNCH_ARCHIVE_SHA256: Final = (
    "46882cbd2ac5af02fde48b4d623765fbd3cf2b367a871eab208a5686b78bbc8c"
)
LAUNCH_MANIFEST_SHA256: Final = (
    "4965f61fa9263eb60ccbcf8bae4d886d86dcdd7d04700b9f49a1b93caddd05c4"
)
DAY0_SHA256: Final = (
    "7516a2079050c2e5044c00bf2afc9209f162bea9cf28e07233d2632de5340ecd"
)
LAUNCH_CONFIG_SHA256: Final = (
    "2065414c2b2b23393e8369b422e5503e23a178dd8f551c3162ffd982545a838f"
)
V3_MAP_SHA256: Final = (
    "bf1d9114b954c8c29b9e5decf21e4896a21c949c5c8a5f34d67e9264b81e5a1d"
)
HWS_RELEASE_SHA256: Final = (
    "75a1eb96b2d0f3443e969dd1689abb960b4f925bcc16d34c99e41340c3f723af"
)

CAPABILITY_ARCHIVE_PATH: Final = (
    "HWS/sources/day1_launch_v1.0.2/baseline/"
    "ELBA_WORLD_EUROPE_1890_CAPABILITY_PACK_DYNAMIC_CAMPAIGN_HARDENED_CANDIDATE_v1.3.1.zip"
)
CAPABILITY_MANIFEST_PATH: Final = (
    "HWS/sources/day1_launch_v1.0.2/baseline/"
    "EUROPE_1890_DYNAMIC_CAMPAIGN_HARDENED_CANDIDATE_MANIFEST_1.3.1.json"
)
LAUNCH_ARCHIVE_PATH: Final = (
    "HWS/authoritative/sealed/ELBA_WORLD_EUROPE_1890_DAY1_LAUNCH_PACKAGE_v1.0.2.zip"
)
LAUNCH_MANIFEST_PATH: Final = (
    "HWS/sources/run001_attempt3/01_IDENTITIES/"
    "EUROPE_1890_DAY1_LAUNCH_PACKAGE_MANIFEST_1.0.2.json"
)
DAY0_PATH: Final = (
    "HWS/sources/day1_launch_v1.0.2/realization/"
    "EUROPE1890_DAY0_ACTUAL_REALIZATION.json"
)
LAUNCH_CONFIG_PATH: Final = (
    "HWS/sources/day1_launch_v1.0.2/launch/EUROPE1890_DAY1_LAUNCH_CONFIG.json"
)
V3_MAP_PATH: Final = (
    "ENGINEERING_TRANSITION_2026_08/ROUND_2_WORKSPACE/migrations/mappings/"
    "europe1890-legacy-id-map.json"
)
HWS_RELEASE_PATH: Final = "HWS/authoritative/sealed/HWS_3.5.0_RELEASE.zip"

DIRECT_JSON_SPECS: Final = {
    "baseline-acceptance": (
        "HWS/sources/run001_attempt3/00_AUTHORITY/"
        "ELBA_WORLD_PRE_SIMULATION_BASELINE_ACCEPTANCE_v1.0.json",
        "c12e2708996803193ecd213281adabd1dfddb807958c3846ce913ca12eff40c6",
        "DETACHED_BASELINE_ACCEPTANCE_NOT_CANON_GRANT",
    ),
    "baseline-corrective-addendum": (
        "HWS/sources/run001_attempt3/00_AUTHORITY/"
        "ELBA_WORLD_PRE_SIMULATION_BASELINE_CORRECTIVE_ADDENDUM_v1.0.1.json",
        "81c4312664a1bd91831b0246b1d9be86a9b103b6aa2bc07d433e053b8cf25a27",
        "DETACHED_APPEND_ONLY_AUTHORITY_CORRECTION",
    ),
    "capability-acceptance": (
        "HWS/sources/run001_attempt3/00_AUTHORITY/"
        "EUROPE_1890_CAMPAIGN_QUALIFICATION_ACCEPTANCE_v1.3.1.json",
        "7d640de0bd13fa1742080aacd22023c3aebce67a20b50ca978698eaaa4370b8b",
        "CAMPAIGN_QUALIFICATION_ONLY_NOT_CANON",
    ),
    "launch-governance-review": (
        "HWS/sources/run001_attempt3/00_AUTHORITY/"
        "EUROPE_1890_DAY1_LAUNCH_PACKAGE_v1.0.2_MAIN_GOVERNANCE_REVIEW.json",
        "2553a8e517dd4c2d99adfe286798d6589aecbcd549feed2f8ed54291f1da87b4",
        "DETACHED_LAUNCH_REVIEW_NOT_RUNTIME_OFFICIAL",
    ),
    "launch-authority": (
        "HWS/sources/run001_attempt3/00_AUTHORITY/"
        "EUROPE_1890_DAY1_LAUNCH_AUTHORITY_v1.0.2.json",
        "203e0568b96319518c744c269af14cd705f419014ad0e913c57ebd4d2b02336a",
        "DETACHED_HWS_LAUNCH_AUTHORITY_NOT_CANON",
    ),
    "realization-classification": (
        "HWS/sources/day1_launch_v1.0.2/realization/"
        "DAY0_ACTUAL_REALIZATION_CLASSIFICATION.json",
        "9822afe148d4a95b8aa44c3037f462081b269b05a1c268716aa37af904989c38",
        "ACTUAL_MODEL_REALIZATION_CLASSIFICATION_NOT_CANON",
    ),
    "realization-policy": (
        "HWS/sources/day1_launch_v1.0.2/realization/"
        "DAY0_ACTUAL_REALIZATION_POLICY_PRECOMMIT.json",
        "97c67293ffa8ceeca76ae60db24f8f31541dcf5cedbbe6ad040c84ce6fd97fe0",
        "PRECOMMITTED_REALIZATION_POLICY_NOT_CANON",
    ),
}

CAPABILITY_MEMBERS: Final = {
    "actor-identity-mapping": (
        "mappings/ACTOR_IDENTITY_MAPPING.json",
        "235fd7ce852c3aac008b1e6db9fa4b8f74ecbe78c434c79e604b3464120c58df",
        "QUALIFIED_MECHANICAL_IDENTITY_MAPPING",
    ),
    "canon-boundary": (
        "docs/authority/FOUNDATIONAL_CANON_1890_BOUNDARY_STATE_v1.0.json",
        "f1f8c840843ca1e25ae7531ae6e59b4b0f188d749d258ebe74e8f2ba961144e1",
        "FIXED_FOUNDATIONAL_CANON",
    ),
    "composite-country-policy": (
        "mappings/COMPOSITE_ACTOR_HWS35_COUNTRY_POLICY.json",
        "04a5be294d88ec50d586b4fcd1dc44fce7dc447b38bd212812e5f15bb6265036",
        "QUALIFIED_NO_DOUBLE_COUNT_POLICY",
    ),
    "composite-runtime-binding": (
        "mappings/EUROPE1890_HWS35_COMPOSITE_RUNTIME_BINDING.json",
        "540abed33f7204f371967acf8f770e756111dd998b8dd2309b9db49d2acd7f49",
        "QUALIFIED_TECHNICAL_RUNTIME_BINDING",
    ),
    "identity-registry": (
        "registries/entities/entity_identity_registry.json",
        "e9e55c32a6c1bfde692a9951b5c62f0238cd9d9aec062deaefc86c6ba6195076",
        "QUALIFIED_ENGINEERING_IDENTITY_REGISTRY",
    ),
    "initialization-requirements": (
        "initialization/DAY0_CAMPAIGN_INITIALIZATION_REQUIREMENTS_MATRIX.json",
        "9cb40b1227f281203a68a2d3fe7e78b92b6e36ec311485a849f018434723c080",
        "QUALIFIED_INITIALIZATION_REQUIREMENTS",
    ),
    "ontology-actors": (
        "registries/ontology/actors.json",
        "ef01b2ef0c7e43dbaf83b5c95fd752106fe0a35e39be92faf586e10581a2dd96",
        "QUALIFIED_ONTOLOGY_NOT_HISTORICAL_FACT",
    ),
    "ontology-institutions": (
        "registries/ontology/institutions.json",
        "ba820edc8f43e5f568a61e54fcfbb1aace3dd1d6394562c1cbe50eaf39449ed3",
        "QUALIFIED_ONTOLOGY_NOT_HISTORICAL_FACT",
    ),
    "technical-actors-runtime": (
        "mappings/EUROPE1890_HWS35_TECHNICAL_ACTORS_RUNTIME_v1.1.0.json",
        "0447535379f0cb657e6b6d2877c51802734aec2d94df47556f9fb4ecf0d96222",
        "QUALIFIED_TECHNICAL_ACTORS_NOT_HISTORICAL_PERSONS",
    ),
    "ontology-appointments": (
        "registries/ontology/appointments.json",
        "5527e40154edd6fb6ee8937c2d35324a897f24bec83fbe209a66906944c1a99e",
        "QUALIFIED_ONTOLOGY_NOT_HISTORICAL_FACT",
    ),
    "ontology-authority-edges": (
        "registries/ontology/authority_edges.json",
        "78ac74a2f2fc194ed2b70c378147a730443337ec03e22bcf46e2e3aa7b183070",
        "QUALIFIED_ONTOLOGY_NOT_HISTORICAL_FACT",
    ),
    "ontology-factions": (
        "registries/ontology/factions.json",
        "631d602aa584cf29e6a1683e34e01d348f5f6c2b20bca311103d969b9b1e63e3",
        "QUALIFIED_ONTOLOGY_NOT_HISTORICAL_FACT",
    ),
    "ontology-membership-edges": (
        "registries/ontology/membership_edges.json",
        "85f38f3c9d5d12cf610b46f0958fac026fc15d1d51a7e1798c63621667009646",
        "QUALIFIED_ONTOLOGY_NOT_HISTORICAL_FACT",
    ),
    "ontology-offices": (
        "registries/ontology/offices.json",
        "05e69fb4a122c2449197b529fd22ab7d8fa264bcf1921ec9b13788df3c2b4de3",
        "QUALIFIED_ONTOLOGY_NOT_HISTORICAL_FACT",
    ),
    "ontology-organizations": (
        "registries/ontology/organizations.json",
        "102f9cfbee0dae5acee623d400bee398209b2c8ce28679acb31a7c805bb36fb1",
        "QUALIFIED_ONTOLOGY_NOT_HISTORICAL_FACT",
    ),
    "ontology-persons": (
        "registries/ontology/persons.json",
        "332c13970b59a4108375e9234e6ed432cdbafd3b78c55f3413c0a0f6cc83279c",
        "QUALIFIED_ONTOLOGY_NOT_HISTORICAL_FACT",
    ),
    "ontology-procedures": (
        "registries/ontology/procedures.json",
        "129b01f7b9e308a284f52aa9006cbdaefff63830573129079688e6d4ab3e7ca5",
        "QUALIFIED_ONTOLOGY_NOT_HISTORICAL_FACT",
    ),
    "ontology-succession-rules": (
        "registries/ontology/succession_rules.json",
        "cb5c09e88a88f6f7f5ea62b75ec81a3be4918f43654e5f1f3ba3b276793e323a",
        "QUALIFIED_ONTOLOGY_NOT_HISTORICAL_FACT",
    ),
    "ontology-vote-weight-schedules": (
        "registries/ontology/vote_weight_schedules.json",
        "91499cee99443beede52e45a7225c0246dc0a154c3d979d18891cfa0d38acff1",
        "QUALIFIED_ONTOLOGY_NOT_HISTORICAL_FACT",
    ),
}

ONTOLOGY_AUXILIARY_IDS: Final = tuple(
    source_id
    for source_id in CAPABILITY_MEMBERS
    if source_id.startswith("ontology-")
    and source_id not in {"ontology-actors", "ontology-institutions"}
)


@dataclass(frozen=True, slots=True)
class VerifiedSourceBundle:
    """Parsed bytes that passed all SR-7 source-identity gates."""

    elba_root: Path
    source_assets: tuple[Mapping[str, Any], ...]
    day0: Mapping[str, Any]
    launch_config: Mapping[str, Any]
    v3_map: Mapping[str, Any]
    members: Mapping[str, Mapping[str, Any]]
    direct_documents: Mapping[str, Mapping[str, Any]]


@dataclass(frozen=True, slots=True)
class ConversionResult:
    reconciliation: Mapping[str, Any]
    world_state: Mapping[str, Any]


def _read_exact(path: Path, expected_sha256: str, label: str) -> bytes:
    if not path.is_file():
        raise FileNotFoundError(f"missing SR-7 source {label}: {path}")
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != expected_sha256:
        raise ValueError(f"SR-7 source hash mismatch for {label}")
    return raw


def _safe_archive_name(name: str) -> bool:
    if not name or "\\" in name or name.startswith("/") or ":" in name:
        return False
    parts = PurePosixPath(name).parts
    return bool(parts) and all(part not in {"", ".", ".."} for part in parts)


def _verify_archive_inventory(
    archive_path: Path,
    archive_sha256: str,
    manifest_path: Path,
    manifest_sha256: str,
    label: str,
) -> tuple[bytes, Mapping[str, Any]]:
    archive_raw = _read_exact(archive_path, archive_sha256, f"{label} archive")
    manifest_raw = _read_exact(manifest_path, manifest_sha256, f"{label} manifest")
    manifest = parse_json_bytes(manifest_raw, str(manifest_path))
    declared = manifest.get("files")
    if not isinstance(declared, list):
        raise TypeError(f"{label} manifest files must be an array")
    declared_map: dict[str, tuple[int, str]] = {}
    for entry in declared:
        if not isinstance(entry, Mapping):
            raise TypeError(f"{label} manifest file entry must be an object")
        path = entry.get("path")
        size = entry.get("bytes")
        digest = entry.get("sha256")
        if not isinstance(path, str) or not _safe_archive_name(path):
            raise ValueError(f"unsafe {label} manifest path")
        if path in declared_map or path.casefold() in {key.casefold() for key in declared_map}:
            raise ValueError(f"duplicate/case-colliding {label} manifest path")
        if isinstance(size, bool) or not isinstance(size, int) or size < 0:
            raise ValueError(f"invalid {label} member size")
        if (
            not isinstance(digest, str)
            or len(digest) != 64
            or any(character not in "0123456789abcdef" for character in digest)
        ):
            raise ValueError(f"invalid {label} member digest")
        declared_map[path] = (size, digest)
    if manifest.get("file_count") != len(declared_map):
        raise ValueError(f"{label} manifest count mismatch")

    import io

    with zipfile.ZipFile(io.BytesIO(archive_raw), "r") as archive:
        infos = archive.infolist()
        names = [info.filename for info in infos]
        if len(names) != len(set(names)) or len({name.casefold() for name in names}) != len(names):
            raise ValueError(f"duplicate/case-colliding {label} archive member")
        if set(names) != set(declared_map):
            raise ValueError(f"{label} archive member inventory mismatch")
        total_size = 0
        for info in infos:
            if not _safe_archive_name(info.filename):
                raise ValueError(f"unsafe {label} archive member path")
            if info.flag_bits & 0x1:
                raise ValueError(f"encrypted {label} archive member is prohibited")
            file_type = (info.external_attr >> 16) & 0o170000
            if file_type == stat.S_IFLNK:
                raise ValueError(f"symlink is prohibited in {label} archive")
            if info.is_dir() or file_type not in {0, stat.S_IFREG}:
                raise ValueError(f"unsupported {label} archive member type")
            expected_size, expected_digest = declared_map[info.filename]
            if info.file_size != expected_size:
                raise ValueError(f"{label} archive member size mismatch: {info.filename}")
            total_size += info.file_size
            if total_size > 150_000_000:
                raise ValueError(f"{label} archive exceeds the extraction-size limit")
            if info.file_size and info.compress_size == 0:
                raise ValueError(f"invalid {label} archive compression metadata")
            if info.compress_size and info.file_size / info.compress_size > 2000:
                raise ValueError(f"{label} archive member compression ratio is unsafe")
            raw = archive.read(info)
            if hashlib.sha256(raw).hexdigest() != expected_digest:
                raise ValueError(f"{label} archive member hash mismatch: {info.filename}")
        if manifest.get("total_uncompressed_bytes") != total_size:
            raise ValueError(f"{label} total uncompressed size mismatch")
    return archive_raw, manifest


def _source_asset(
    source_id: str,
    source_kind: str,
    logical_path: str,
    artifact_sha256: str,
    classification: str,
    *,
    member_path: str | None = None,
    member_sha256: str | None = None,
    schema_id: str = "JSON",
) -> dict[str, Any]:
    return {
        "source_id": source_id,
        "source_kind": source_kind,
        "logical_path": logical_path,
        "artifact_sha256": artifact_sha256,
        "member_path": member_path,
        "member_sha256": member_sha256,
        "schema_id": schema_id,
        "authority_classification": classification,
    }


def _records(value: Mapping[str, Any], label: str) -> list[Mapping[str, Any]]:
    records = value.get("records")
    if not isinstance(records, list):
        raise TypeError(f"{label}.records must be an array")
    declared = value.get("record_count")
    if declared is not None and declared != len(records):
        raise ValueError(f"{label} declared record_count mismatch")
    return records


def _unique_ids(records: Sequence[Mapping[str, Any]], field: str, label: str) -> list[str]:
    ids: list[str] = []
    for record in records:
        value = record.get(field)
        if not isinstance(value, str) or not value:
            raise ValueError(f"{label} has an invalid {field}")
        ids.append(value)
    if len(ids) != len(set(ids)):
        raise ValueError(f"{label} contains duplicate {field} values")
    return ids


def _extract_member_documents(archive_raw: bytes) -> dict[str, Mapping[str, Any]]:
    import io

    documents: dict[str, Mapping[str, Any]] = {}
    with zipfile.ZipFile(io.BytesIO(archive_raw), "r") as archive:
        for source_id, (member_path, member_sha256, _classification) in CAPABILITY_MEMBERS.items():
            raw = archive.read(member_path)
            if hashlib.sha256(raw).hexdigest() != member_sha256:
                raise ValueError(f"selected capability member hash mismatch: {source_id}")
            documents[source_id] = parse_json_bytes(raw, f"capability!/{member_path}")
    return documents


def _validate_source_relations(
    day0: Mapping[str, Any],
    launch_config: Mapping[str, Any],
    v3_map: Mapping[str, Any],
    members: Mapping[str, Mapping[str, Any]],
) -> None:
    expected_top = {
        "actors",
        "agency",
        "canonical_anchor",
        "canonical_anchor_sha256",
        "epistemic",
        "model_version",
        "provenance",
        "runtime",
        "schema_version",
        "structural",
        "time",
    }
    if set(day0) != expected_top:
        raise ValueError("Day-0 realization top-level schema drift")
    if day0["schema_version"] != "HWS-STATE-3.5" or day0["model_version"] != "3.5.0":
        raise ValueError("Day-0 realization schema/model version mismatch")
    if day0["time"] != DAY0_TIME:
        raise ValueError("Day-0 realization time mismatch")
    structural = day0.get("structural")
    if not isinstance(structural, Mapping) or set(structural) != {"countries", "world"}:
        raise ValueError("Day-0 structural state shape mismatch")
    countries = structural["countries"]
    actors = day0.get("actors")
    agency = day0.get("agency")
    anchor = day0.get("canonical_anchor")
    if not all(isinstance(value, Mapping) for value in (countries, actors, agency, anchor)):
        raise TypeError("Day-0 entity containers must be objects")
    country_ids = list(countries)
    actor_ids = list(actors)
    anchor_ids = anchor.get("structural_country_ids")
    launch_ids = launch_config.get("scenario_manifest", {}).get("country_names")
    v3_country_records = v3_map.get("country_ids")
    if not isinstance(anchor_ids, list) or not isinstance(launch_ids, list) or not isinstance(v3_country_records, list):
        raise TypeError("country rosters must be arrays")
    v3_country_ids = [entry.get("legacy_id") for entry in v3_country_records]
    if not (country_ids == anchor_ids == launch_ids == v3_country_ids) or len(country_ids) != 64:
        raise ValueError("the four 64-country rosters are not byte-exact and order-identical")
    domains = [set(country) for country in countries.values()]
    if not domains or any(domain != domains[0] for domain in domains) or len(domains[0]) != 18:
        raise ValueError("Day-0 countries do not share the exact 18-domain shape")
    if len(actor_ids) != 233:
        raise ValueError("Day-0 realization must contain 233 runtime actors")
    v3_actor_records = v3_map.get("actor_ids")
    if not isinstance(v3_actor_records, list) or [entry.get("legacy_id") for entry in v3_actor_records] != actor_ids:
        raise ValueError("V3 map must bind the exact ordered 233-actor roster")

    ontology_actor_records = _records(members["ontology-actors"], "ontology actors")
    ontology_actor_ids = _unique_ids(ontology_actor_records, "actor_id", "ontology actors")
    if set(ontology_actor_ids) != set(country_ids) | {"ARG", "BIH_PROT", "GER_CONF", "ITA_CONF"}:
        raise ValueError("ontology/structural actor reconciliation changed")
    identity_records = _records(members["identity-registry"], "identity registry")
    identity_ids = _unique_ids(identity_records, "entity_id", "identity registry")
    if len(identity_ids) != 248:
        raise ValueError("identity registry must contain 248 records")
    identity_actor_ids = {
        record["entity_id"] for record in identity_records if record.get("entity_type") == "ACTOR"
    }
    if len(identity_actor_ids) != 117 or not set(ontology_actor_ids) <= identity_actor_ids:
        raise ValueError("ontology actors are not closed by the ACTOR identity universe")
    ontology_institutions = _records(members["ontology-institutions"], "ontology institutions")
    _unique_ids(ontology_institutions, "institution_id", "ontology institutions")
    if len(ontology_institutions) != 45:
        raise ValueError("ontology institution count mismatch")
    if not isinstance(agency.get("institutions"), Mapping) or len(agency["institutions"]) != 193:
        raise ValueError("Day-0 agency institution count mismatch")

    mapping_records = _records(members["actor-identity-mapping"], "actor identity mapping")
    if len(mapping_records) != 68 or any(
        record.get("mapping_status") != "QUALIFIED_IDENTITY_ONLY"
        or record.get("domain_value_implied") is not False
        for record in mapping_records
    ):
        raise ValueError("actor identity mapping authority ceiling changed")
    mapped_ids = [record.get("source_actor_id") for record in mapping_records]
    if mapped_ids != ontology_actor_ids:
        raise ValueError("actor identity mapping does not match ontology actor order")

    composite_policy = members["composite-country-policy"]
    policy_records = composite_policy.get("records")
    if not isinstance(policy_records, list):
        raise TypeError("composite country policy records must be an array")
    excluded_composites = {
        record.get("actor_id")
        for record in policy_records
        if record.get("hws_country_state") == "EXCLUDED"
    }
    if excluded_composites != {"GER_CONF", "ITA_CONF"} or excluded_composites & set(country_ids):
        raise ValueError("procedure-only composite country exclusion changed")
    technical = members["technical-actors-runtime"].get("actors")
    if not isinstance(technical, Mapping) or len(technical) != 38:
        raise ValueError("composite technical actor mapping must contain 38 actors")
    composite_actor_ids = {
        actor_id
        for actor_id in actor_ids
        if actor_id.startswith(("GER_CONF::", "ITA_CONF::"))
    }
    if set(technical) != composite_actor_ids:
        raise ValueError("composite technical actor roster differs from Day-0")
    composite_bindings = members["composite-runtime-binding"].get("bindings")
    if not isinstance(composite_bindings, list) or len(composite_bindings) != 2:
        raise ValueError("composite runtime binding must contain exactly two records")
    binding_index = {
        binding.get("composite_actor_id"): binding
        for binding in composite_bindings
        if isinstance(binding, Mapping)
    }
    if set(binding_index) != {"GER_CONF", "ITA_CONF"}:
        raise ValueError("composite runtime binding actor set changed")
    for composite_id, expected_count in (("GER_CONF", 33), ("ITA_CONF", 5)):
        binding = binding_index[composite_id]
        host = binding.get("runtime_host_country")
        if (
            binding.get("structural_country_created") is not False
            or binding.get("technical_actor_count") != expected_count
            or host not in countries
            or not str(binding.get("host_semantics", "")).startswith(
                "ADMINISTRATIVE_ONLY"
            )
            or sum(
                actor_id.startswith(f"{composite_id}::")
                for actor_id in technical
            )
            != expected_count
        ):
            raise ValueError("composite runtime binding semantics changed")

    for actor_id, actor in actors.items():
        if not isinstance(actor, Mapping) or actor.get("actor_id") != actor_id:
            raise ValueError("runtime actor key/id mismatch")
        country_id = actor.get("country")
        person_id = actor.get("person_id")
        office_id = actor.get("office_id")
        if country_id not in countries:
            raise ValueError("runtime actor has a dangling country reference")
        if person_id not in agency.get("persons", {}):
            raise ValueError("runtime actor has a dangling person reference")
        if office_id not in agency.get("offices", {}):
            raise ValueError("runtime actor has a dangling office reference")
        person = agency["persons"][person_id]
        office = agency["offices"][office_id]
        if person.get("actor_id") != actor_id or office.get("holder_id") != person_id:
            raise ValueError("runtime actor/person/office binding is inconsistent")
        if office.get("institution_id") not in agency["institutions"]:
            raise ValueError("runtime office has a dangling institution reference")


def verify_sr7_sources(elba_root: str | Path) -> VerifiedSourceBundle:
    """Hash and parse the exact read-only source set used by SR-7 conversion."""

    root = Path(elba_root).resolve()
    capability_raw, _ = _verify_archive_inventory(
        root / CAPABILITY_ARCHIVE_PATH,
        CAPABILITY_ARCHIVE_SHA256,
        root / CAPABILITY_MANIFEST_PATH,
        CAPABILITY_MANIFEST_SHA256,
        "capability",
    )
    launch_raw, _ = _verify_archive_inventory(
        root / LAUNCH_ARCHIVE_PATH,
        LAUNCH_ARCHIVE_SHA256,
        root / LAUNCH_MANIFEST_PATH,
        LAUNCH_MANIFEST_SHA256,
        "launch",
    )
    _read_exact(root / HWS_RELEASE_PATH, HWS_RELEASE_SHA256, "HWS 3.5 release")

    day0_raw = _read_exact(root / DAY0_PATH, DAY0_SHA256, "Day-0 realization")
    launch_config_raw = _read_exact(
        root / LAUNCH_CONFIG_PATH, LAUNCH_CONFIG_SHA256, "launch config"
    )
    v3_raw = _read_exact(root / V3_MAP_PATH, V3_MAP_SHA256, "V3 identity map")
    day0 = parse_json_bytes(day0_raw, DAY0_PATH)
    launch_config = parse_json_bytes(launch_config_raw, LAUNCH_CONFIG_PATH)
    v3_map = parse_json_bytes(v3_raw, V3_MAP_PATH)
    members = _extract_member_documents(capability_raw)

    direct_documents: dict[str, Mapping[str, Any]] = {}
    for source_id, (logical_path, digest, _classification) in DIRECT_JSON_SPECS.items():
        direct_documents[source_id] = parse_json_bytes(
            _read_exact(root / logical_path, digest, source_id), logical_path
        )

    capability_acceptance = direct_documents["capability-acceptance"]
    if (
        capability_acceptance.get("status") != "CAMPAIGN_QUALIFIED"
        or capability_acceptance.get("qualified_artifact", {}).get("sha256")
        != CAPABILITY_ARCHIVE_SHA256
        or capability_acceptance.get("qualified_artifact", {}).get("manifest_sha256")
        != CAPABILITY_MANIFEST_SHA256
    ):
        raise ValueError("detached capability qualification binding mismatch")
    launch_authority = direct_documents["launch-authority"]
    if (
        launch_authority.get("decision") != "DAY-1 LAUNCH AUTHORIZED"
        or launch_authority.get("launch_package", {}).get("sha256")
        != LAUNCH_ARCHIVE_SHA256
        or launch_authority.get("launch_config_sha256")
        != LAUNCH_CONFIG_SHA256
        or launch_authority.get("scope", {}).get("canonical_timeline_promotion")
        is not False
    ):
        raise ValueError("detached HWS launch authority binding mismatch")
    corrective = direct_documents["baseline-corrective-addendum"]
    overlay = corrective.get("current_execution_overlay", {})
    if (
        overlay.get("hws_3_5_0_release_sha256") != HWS_RELEASE_SHA256
        or overlay.get("campaign_capability_pack", {}).get("sha256")
        != CAPABILITY_ARCHIVE_SHA256
        or overlay.get("day1_launch_package", {}).get("sha256")
        != LAUNCH_ARCHIVE_SHA256
        or overlay.get("launch_config_sha256") != LAUNCH_CONFIG_SHA256
    ):
        raise ValueError("append-only authority overlay binding mismatch")
    if (
        day0.get("canonical_anchor", {}).get("canonical") is not False
        or day0.get("runtime", {}).get("launch_authorization") != "NOT_GRANTED"
        or day0.get("provenance", {}).get("unknown_to_exact_promotion_permitted")
        is not False
    ):
        raise ValueError("embedded Day-0 candidate/unknown authority ceiling changed")

    # Direct launch inputs must be byte-identical to their sealed launch members.
    import io

    with zipfile.ZipFile(io.BytesIO(launch_raw), "r") as launch_archive:
        if launch_archive.read("realization/EUROPE1890_DAY0_ACTUAL_REALIZATION.json") != day0_raw:
            raise ValueError("direct Day-0 realization differs from sealed launch member")
        if launch_archive.read("launch/EUROPE1890_DAY1_LAUNCH_CONFIG.json") != launch_config_raw:
            raise ValueError("direct launch config differs from sealed launch member")

    _validate_source_relations(day0, launch_config, v3_map, members)

    assets: list[dict[str, Any]] = [
        _source_asset(
            "capability-archive",
            "ZIP_ARTIFACT",
            CAPABILITY_ARCHIVE_PATH,
            CAPABILITY_ARCHIVE_SHA256,
            "CAMPAIGN_QUALIFIED_ENGINEERING_CAPABILITY_NOT_CANON",
            schema_id="ZIP/328-MEMBER-DETERMINISTIC-INVENTORY",
        ),
        _source_asset(
            "capability-inventory",
            "JSON_ARTIFACT",
            CAPABILITY_MANIFEST_PATH,
            CAPABILITY_MANIFEST_SHA256,
            "INTEGRITY_INVENTORY_NOT_HISTORICAL_AUTHORITY",
            schema_id="EUROPE1890-DYNAMIC-CAMPAIGN-HARDENED-CANDIDATE-DETACHED-MANIFEST-1",
        ),
        _source_asset(
            "day0-realization",
            "JSON_ARTIFACT",
            DAY0_PATH,
            DAY0_SHA256,
            "FROZEN_ACTUAL_MODEL_REALIZATION_NOT_CANON",
            schema_id="HWS-STATE-3.5",
        ),
        _source_asset(
            "hws35-release",
            "ZIP_ARTIFACT",
            HWS_RELEASE_PATH,
            HWS_RELEASE_SHA256,
            "FROZEN_MECHANISM_CORE_NOT_HISTORICAL_FACT_AUTHORITY",
            schema_id="HWS-RELEASE-3.5.0",
        ),
        _source_asset(
            "launch-config",
            "JSON_ARTIFACT",
            LAUNCH_CONFIG_PATH,
            LAUNCH_CONFIG_SHA256,
            "BOUND_LAUNCH_CONFIGURATION_NOT_HISTORICAL_FACT",
            schema_id="EUROPE1890-DAY1-LAUNCH-CONFIG/1.0.2",
        ),
        _source_asset(
            "launch-package",
            "ZIP_ARTIFACT",
            LAUNCH_ARCHIVE_PATH,
            LAUNCH_ARCHIVE_SHA256,
            "ACCEPTED_HWS_EXECUTION_PACKAGE_NOT_CANON",
            schema_id="ZIP/59-MEMBER-DETERMINISTIC-INVENTORY",
        ),
        _source_asset(
            "launch-package-inventory",
            "JSON_ARTIFACT",
            LAUNCH_MANIFEST_PATH,
            LAUNCH_MANIFEST_SHA256,
            "INTEGRITY_INVENTORY_NOT_HISTORICAL_AUTHORITY",
            schema_id="EUROPE1890-DAY1-LAUNCH-PACKAGE-DETACHED-MANIFEST/1.0.2",
        ),
        _source_asset(
            "v3-legacy-id-map",
            "JSON_ARTIFACT",
            V3_MAP_PATH,
            V3_MAP_SHA256,
            "MECHANICAL_IMPORT_BINDING_NOT_HISTORICAL_ASSERTION",
            schema_id="ELBA-V3-EUROPE1890-LEGACY-ID-MAP-1",
        ),
    ]
    for source_id, (logical_path, digest, classification) in DIRECT_JSON_SPECS.items():
        assets.append(
            _source_asset(
                source_id,
                "JSON_ARTIFACT",
                logical_path,
                digest,
                classification,
                schema_id=str(direct_documents[source_id].get("schema", "JSON")),
            )
        )
    for source_id, (member_path, member_digest, classification) in CAPABILITY_MEMBERS.items():
        document = members[source_id]
        assets.append(
            _source_asset(
                source_id,
                "ARCHIVE_MEMBER",
                CAPABILITY_ARCHIVE_PATH,
                CAPABILITY_ARCHIVE_SHA256,
                classification,
                member_path=member_path,
                member_sha256=member_digest,
                schema_id=str(
                    document.get("schema")
                    or document.get("artifact_id")
                    or "JSON"
                ),
            )
        )
    assets.sort(key=lambda item: item["source_id"])
    return VerifiedSourceBundle(
        elba_root=root,
        source_assets=tuple(assets),
        day0=day0,
        launch_config=launch_config,
        v3_map=v3_map,
        members=members,
        direct_documents=direct_documents,
    )


def _pointer_escape(value: str) -> str:
    return value.replace("~", "~0").replace("/", "~1")


def _pointer_join(base: str, part: str | int) -> str:
    encoded = _pointer_escape(str(part))
    return f"{base}/{encoded}" if base else f"/{encoded}"


def _leaf_count(value: Any) -> int:
    if isinstance(value, Mapping):
        if not value:
            return 1
        return sum(_leaf_count(item) for item in value.values())
    if isinstance(value, list):
        if not value:
            return 1
        return sum(_leaf_count(item) for item in value)
    return 1


def _unknown_status(value: Any) -> str:
    if value is None:
        return "EXPLICIT_NULL"
    if value is False:
        return "EXPLICIT_FALSE_MODEL_VALUE"
    if isinstance(value, (int, float)) and not isinstance(value, bool) and value == 0:
        return "EXPLICIT_ZERO_MODEL_VALUE"
    if value == {} or value == []:
        return "EXPLICIT_EMPTY"
    if isinstance(value, str):
        upper = value.upper()
        if "OPEN_EVIDENCE" in upper:
            return "OPEN_EVIDENCE"
        if "UNKNOWN" in upper or "INACCESSIBLE" in upper:
            return "DECLARED_UNKNOWN"
        if "PENDING" in upper or "PROVISIONAL" in upper:
            return "PENDING_VALIDATION"
    return "KNOWN_MODEL_VALUE"


def _cell(
    path: str,
    value: Any,
    source_pointers: Sequence[Mapping[str, str]],
    transform_id: str,
    classification: str,
    *,
    unknown_status: str | None = None,
) -> dict[str, Any]:
    return {
        "path": path,
        "value": value,
        "source_pointers": [dict(pointer) for pointer in source_pointers],
        "transform_id": transform_id,
        "classification": classification,
        "unknown_status": unknown_status or _unknown_status(value),
    }


def _flatten_cells(
    value: Any,
    *,
    source_id: str,
    source_pointer: str,
    output_path: str = "",
    transform_id: str = "IDENTITY_COPY_V1",
    classification: str = "HWS35_MODEL_VALUE_NOT_CANON",
    classifier: Any = None,
) -> list[dict[str, Any]]:
    cells: list[dict[str, Any]] = []

    def visit(item: Any, pointer: str, path: str) -> None:
        if isinstance(item, Mapping) and item:
            for key in sorted(item):
                visit(item[key], _pointer_join(pointer, key), _pointer_join(path, key))
            return
        if isinstance(item, list) and item:
            for index, child in enumerate(item):
                visit(child, _pointer_join(pointer, index), _pointer_join(path, index))
            return
        effective_classification = classification
        pointers: list[Mapping[str, str]] = [
            {"source_id": source_id, "json_pointer": pointer}
        ]
        effective_status: str | None = None
        if classifier is not None:
            classified = classifier(pointer, item)
            if classified is not None:
                effective_classification, extra_pointer, effective_status = classified
                if extra_pointer is not None:
                    pointers.append(extra_pointer)
        cells.append(
            _cell(
                path or "/value",
                item,
                pointers,
                transform_id,
                effective_classification,
                unknown_status=effective_status,
            )
        )

    visit(value, source_pointer, output_path)
    cells.sort(key=lambda item: item["path"])
    return cells


def _source_assets(bundle: VerifiedSourceBundle) -> list[dict[str, Any]]:
    return [dict(asset) for asset in bundle.source_assets]


def _source_pointer(source_id: str, pointer: str) -> dict[str, str]:
    return {"source_id": source_id, "json_pointer": pointer}


def resolve_json_pointer(document: Any, pointer: str) -> Any:
    """Resolve one strict RFC 6901 pointer, rejecting non-canonical indexes."""

    if pointer == "":
        return document
    if not isinstance(pointer, str) or not pointer.startswith("/"):
        raise ValueError("JSON pointer must be empty or begin with /")
    current = document
    for encoded in pointer[1:].split("/"):
        index = 0
        decoded_parts: list[str] = []
        while index < len(encoded):
            character = encoded[index]
            if character != "~":
                decoded_parts.append(character)
                index += 1
                continue
            if index + 1 >= len(encoded) or encoded[index + 1] not in {"0", "1"}:
                raise ValueError("JSON pointer contains an invalid escape")
            decoded_parts.append("~" if encoded[index + 1] == "0" else "/")
            index += 2
        token = "".join(decoded_parts)
        if isinstance(current, Mapping):
            if token not in current:
                raise ValueError(f"JSON pointer key is absent: {pointer}")
            current = current[token]
        elif isinstance(current, list):
            if not token.isdigit() or (token != "0" and token.startswith("0")):
                raise ValueError(f"JSON pointer has a non-canonical array index: {pointer}")
            array_index = int(token)
            if array_index >= len(current):
                raise ValueError(f"JSON pointer array index is absent: {pointer}")
            current = current[array_index]
        else:
            raise ValueError(f"JSON pointer traverses a scalar: {pointer}")
    return current


def validate_provenance_closure(
    bundle: VerifiedSourceBundle,
    artifact: Mapping[str, Any],
) -> None:
    """Prove every emitted source pointer resolves in an exact verified input."""

    source_documents: dict[str, Mapping[str, Any]] = {
        "day0-realization": bundle.day0,
        "launch-config": bundle.launch_config,
        "v3-legacy-id-map": bundle.v3_map,
        **bundle.members,
        **bundle.direct_documents,
    }
    referenced = 0

    def visit(value: Any) -> None:
        nonlocal referenced
        if isinstance(value, Mapping):
            if set(value) == {"source_id", "json_pointer"}:
                source_id = value["source_id"]
                pointer = value["json_pointer"]
                if source_id not in source_documents:
                    raise ValueError(f"unresolved provenance source: {source_id}")
                if not isinstance(pointer, str):
                    raise TypeError("provenance JSON pointer must be a string")
                resolve_json_pointer(source_documents[source_id], pointer)
                referenced += 1
                return
            for child in value.values():
                visit(child)
        elif isinstance(value, list):
            for child in value:
                visit(child)

    visit(artifact)
    if referenced == 0:
        raise ValueError("SR-7 artifact has no resolvable source provenance")


def _node_id(namespace: str, layer: str, source_identifier: str) -> str:
    return f"{namespace}/{layer}/{source_identifier}"


def _node_unknown_status(classification: object) -> str:
    if isinstance(classification, str):
        upper = classification.upper()
        if "OPEN_EVIDENCE" in upper:
            return "OPEN_EVIDENCE"
        if "UNKNOWN" in upper:
            return "DECLARED_UNKNOWN"
        if "PENDING" in upper or "PROVISIONAL" in upper:
            return "PENDING_VALIDATION"
        if "NOT_APPLICABLE" in upper or "EXCLUDED" in upper:
            return "NOT_APPLICABLE_BY_POLICY"
    return "KNOWN_MODEL_VALUE"


def build_entity_reconciliation(bundle: VerifiedSourceBundle) -> dict[str, Any]:
    """Build a no-merge/no-drop registry over seven distinct source universes."""

    day0 = bundle.day0
    members = bundle.members
    countries = day0["structural"]["countries"]
    runtime_actors = day0["actors"]
    runtime_institutions = day0["agency"]["institutions"]
    canon_actors = members["canon-boundary"]["actors"]
    ontology_actor_records = _records(members["ontology-actors"], "ontology actors")
    identity_records = _records(members["identity-registry"], "identity registry")
    ontology_institution_records = _records(
        members["ontology-institutions"], "ontology institutions"
    )
    mapping_records = _records(
        members["actor-identity-mapping"], "actor identity mapping"
    )

    nodes: list[dict[str, Any]] = []

    def add_node(
        namespace: str,
        layer: str,
        source_identifier: str,
        source_id: str,
        pointer: str,
        role: str,
        authority: str,
    ) -> None:
        nodes.append(
            {
                "node_id": _node_id(namespace, layer, source_identifier),
                "namespace": namespace,
                "layer": layer,
                "source_identifier": source_identifier,
                "source_pointer": _source_pointer(source_id, pointer),
                "role_classification": role,
                "authority_classification": authority,
                "unknown_status": _node_unknown_status(authority),
            }
        )

    for actor_id in sorted(canon_actors):
        record = canon_actors[actor_id]
        add_node(
            "CANON_ACTOR",
            "BOUNDARY",
            actor_id,
            "canon-boundary",
            f"/actors/{_pointer_escape(actor_id)}",
            str(record.get("type", "CANON_BOUNDARY_ACTOR")),
            str(record.get("status", "FIXED_FOUNDATIONAL_CANON")),
        )
    for index, record in enumerate(ontology_actor_records):
        add_node(
            "ONTOLOGY_ACTOR",
            "ONTOLOGY_REGISTRY",
            str(record["actor_id"]),
            "ontology-actors",
            f"/records/{index}",
            str(record.get("actor_kind", "ONTOLOGY_ACTOR")),
            str(record.get("canon_status", "QUALIFIED_ONTOLOGY")),
        )
    for country_id in sorted(countries):
        add_node(
            "RUNTIME_COUNTRY",
            "DAY0_STATE",
            country_id,
            "day0-realization",
            f"/structural/countries/{_pointer_escape(country_id)}",
            "HWS35_STRUCTURAL_COUNTRY_STATE",
            "ACTUAL_MODEL_REALIZATION_NOT_CANON",
        )
    for actor_id in sorted(runtime_actors):
        record = runtime_actors[actor_id]
        add_node(
            "RUNTIME_ACTOR",
            "DAY0_STATE",
            actor_id,
            "day0-realization",
            f"/actors/{_pointer_escape(actor_id)}",
            str(record.get("role", "RUNTIME_ACTOR")),
            str(record.get("qualification_class", "HWS35_RUNTIME_ACTOR")),
        )
    for index, record in enumerate(identity_records):
        add_node(
            "IDENTITY",
            "IDENTITY_REGISTRY",
            str(record["entity_id"]),
            "identity-registry",
            f"/records/{index}",
            str(record.get("entity_type", "IDENTITY")),
            str(record.get("canon_status", "IDENTITY_REGISTRY")),
        )
    for index, record in enumerate(ontology_institution_records):
        add_node(
            "ONTOLOGY_INSTITUTION",
            "ONTOLOGY_REGISTRY",
            str(record["institution_id"]),
            "ontology-institutions",
            f"/records/{index}",
            str(record.get("institution_type", "ONTOLOGY_INSTITUTION")),
            str(record.get("structure_state", "QUALIFIED_ONTOLOGY")),
        )
    for institution_id in sorted(runtime_institutions):
        record = runtime_institutions[institution_id]
        authority = (
            "HWS35_GENERIC_TECHNICAL_SHELL_NOT_HISTORICAL_EVIDENCE"
            if record.get("technical_shell") is True
            else str(record.get("qualification_semantics", "HWS35_RUNTIME_INSTITUTION"))
        )
        add_node(
            "RUNTIME_INSTITUTION",
            "DAY0_AGENCY",
            institution_id,
            "day0-realization",
            f"/agency/institutions/{_pointer_escape(institution_id)}",
            str(record.get("institution_type", "RUNTIME_INSTITUTION")),
            authority,
        )
    nodes.sort(key=lambda item: item["node_id"])
    if len(nodes) != 873:
        raise AssertionError("SR-7 reconciliation construction lost a source node")
    node_set = {node["node_id"] for node in nodes}

    links_raw: list[dict[str, Any]] = []

    def add_link(
        from_node: str,
        to_node: str,
        relation: str,
        basis: str,
        pointers: Sequence[Mapping[str, str]],
        transform_id: str,
        classification: str = "MECHANICAL_CORRESPONDENCE_NOT_OBJECT_MERGE",
        cardinality: str = "ONE_TO_ONE",
    ) -> None:
        if from_node not in node_set or to_node not in node_set:
            raise ValueError("attempted to create a dangling reconciliation link")
        links_raw.append(
            {
                "from_node": from_node,
                "to_node": to_node,
                "relation": relation,
                "mapping_basis": basis,
                "cardinality": cardinality,
                "source_pointers": [dict(pointer) for pointer in pointers],
                "transform_id": transform_id,
                "classification": classification,
                "unknown_status": "KNOWN_MODEL_VALUE",
            }
        )

    ontology_actor_index = {
        record["actor_id"]: index for index, record in enumerate(ontology_actor_records)
    }
    identity_index = {
        record["entity_id"]: index for index, record in enumerate(identity_records)
    }
    ontology_institution_index = {
        record["institution_id"]: index
        for index, record in enumerate(ontology_institution_records)
    }
    mapping_index = {
        record["source_actor_id"]: index for index, record in enumerate(mapping_records)
    }

    for actor_id in sorted(canon_actors):
        add_link(
            _node_id("CANON_ACTOR", "BOUNDARY", actor_id),
            _node_id("ONTOLOGY_ACTOR", "ONTOLOGY_REGISTRY", actor_id),
            "EXPLICIT_BOUNDARY_TO_ONTOLOGY_ID_CORRESPONDENCE",
            "BYTE_EXACT_IDENTIFIER_WITH_QUALIFIED_REGISTRY_RECORD",
            (
                _source_pointer("canon-boundary", f"/actors/{_pointer_escape(actor_id)}"),
                _source_pointer("ontology-actors", f"/records/{ontology_actor_index[actor_id]}"),
            ),
            "SR7_CANON_ONTOLOGY_EXACT_ID_LINK_V1",
        )
    for record in mapping_records:
        actor_id = str(record["source_actor_id"])
        mapping_pointer = f"/records/{mapping_index[actor_id]}"
        add_link(
            _node_id("ONTOLOGY_ACTOR", "ONTOLOGY_REGISTRY", actor_id),
            _node_id("IDENTITY", "IDENTITY_REGISTRY", actor_id),
            "EXPLICIT_IDENTITY_MAPPING",
            "ACTOR_IDENTITY_MAPPING_QUALIFIED_IDENTITY_ONLY",
            (_source_pointer("actor-identity-mapping", mapping_pointer),),
            "SR7_EXPLICIT_ACTOR_IDENTITY_LINK_V1",
        )
        if actor_id in countries:
            add_link(
                _node_id("ONTOLOGY_ACTOR", "ONTOLOGY_REGISTRY", actor_id),
                _node_id("RUNTIME_COUNTRY", "DAY0_STATE", actor_id),
                "MATERIALIZES_AS_STRUCTURAL_COUNTRY",
                "EXPLICIT_MAPPING_PLUS_FOUR_ROSTER_CLOSURE",
                (
                    _source_pointer("actor-identity-mapping", mapping_pointer),
                    _source_pointer(
                        "day0-realization",
                        f"/structural/countries/{_pointer_escape(actor_id)}",
                    ),
                ),
                "SR7_STRUCTURAL_COUNTRY_ADMISSION_V1",
            )
    for ontology_index, record in enumerate(ontology_actor_records):
        actor_id = str(record["actor_id"])
        prohibited_templates = record.get("prohibited_template_ids", [])
        if not isinstance(prohibited_templates, list):
            raise TypeError("ontology prohibited_template_ids must be an array")
        for template_index, template_id in enumerate(prohibited_templates):
            target = _node_id(
                "IDENTITY", "IDENTITY_REGISTRY", str(template_id)
            )
            add_link(
                _node_id("ONTOLOGY_ACTOR", "ONTOLOGY_REGISTRY", actor_id),
                target,
                "PROHIBITED_TEMPLATE_FOR",
                "EXPLICIT_ONTOLOGY_NEGATIVE_TEMPLATE_CONSTRAINT",
                (
                    _source_pointer(
                        "ontology-actors",
                        (
                            f"/records/{ontology_index}/prohibited_template_ids/"
                            f"{template_index}"
                        ),
                    ),
                ),
                "SR7_PROHIBITED_TEMPLATE_CONSTRAINT_V1",
                "NEGATIVE_TEMPLATE_CONSTRAINT_NO_MERGE",
                cardinality="MANY_TO_ONE",
            )
    for actor_id in sorted(runtime_actors):
        country_id = str(runtime_actors[actor_id]["country"])
        add_link(
            _node_id("RUNTIME_ACTOR", "DAY0_STATE", actor_id),
            _node_id("RUNTIME_COUNTRY", "DAY0_STATE", country_id),
            "RUNTIME_AGENT_OF_COUNTRY",
            "EXPLICIT_DAY0_ACTOR_COUNTRY_FIELD",
            (
                _source_pointer(
                    "day0-realization", f"/actors/{_pointer_escape(actor_id)}/country"
                ),
            ),
            "SR7_RUNTIME_ACTOR_COUNTRY_REFERENCE_V1",
        )
        office_id = str(runtime_actors[actor_id]["office_id"])
        institution_id = str(day0["agency"]["offices"][office_id]["institution_id"])
        add_link(
            _node_id("RUNTIME_ACTOR", "DAY0_STATE", actor_id),
            _node_id("RUNTIME_INSTITUTION", "DAY0_AGENCY", institution_id),
            "RUNTIME_ACTOR_USES_INSTITUTION",
            "EXPLICIT_DAY0_ACTOR_OFFICE_INSTITUTION_CHAIN",
            (
                _source_pointer(
                    "day0-realization",
                    f"/actors/{_pointer_escape(actor_id)}/office_id",
                ),
                _source_pointer(
                    "day0-realization",
                    (
                        f"/agency/offices/{_pointer_escape(office_id)}"
                        "/institution_id"
                    ),
                ),
            ),
            "SR7_RUNTIME_ACTOR_INSTITUTION_REFERENCE_V1",
            cardinality="MANY_TO_ONE",
        )
    composite_bindings = members["composite-runtime-binding"]["bindings"]
    composite_binding_index = {
        str(binding["composite_actor_id"]): index
        for index, binding in enumerate(composite_bindings)
    }
    technical_actors = members["technical-actors-runtime"]["actors"]
    for actor_id in sorted(technical_actors):
        composite_id = actor_id.split("::", 1)[0]
        binding_position = composite_binding_index[composite_id]
        add_link(
            _node_id("RUNTIME_ACTOR", "DAY0_STATE", actor_id),
            _node_id("ONTOLOGY_ACTOR", "ONTOLOGY_REGISTRY", composite_id),
            "COMPOSITE_PROCEDURE_AGENT_FOR",
            "EXPLICIT_TECHNICAL_ACTOR_AND_COMPOSITE_RUNTIME_BINDING",
            (
                _source_pointer(
                    "technical-actors-runtime",
                    f"/actors/{_pointer_escape(actor_id)}",
                ),
                _source_pointer(
                    "composite-runtime-binding",
                    f"/bindings/{binding_position}",
                ),
            ),
            "SR7_COMPOSITE_PROCEDURE_AGENT_LINK_V1",
            "QUALIFIED_PROCEDURE_RELATION_NOT_IDENTITY_MERGE",
            cardinality="MANY_TO_ONE",
        )
    for composite_id in sorted(composite_binding_index):
        binding_position = composite_binding_index[composite_id]
        binding = composite_bindings[binding_position]
        host_country = str(binding["runtime_host_country"])
        add_link(
            _node_id("ONTOLOGY_ACTOR", "ONTOLOGY_REGISTRY", composite_id),
            _node_id("RUNTIME_COUNTRY", "DAY0_STATE", host_country),
            "ADMINISTRATIVE_HOST_ONLY",
            "EXPLICIT_COMPOSITE_RUNTIME_BINDING",
            (
                _source_pointer(
                    "composite-runtime-binding",
                    f"/bindings/{binding_position}",
                ),
            ),
            "SR7_COMPOSITE_ADMINISTRATIVE_HOST_LINK_V1",
            "ADMINISTRATIVE_HOST_WITHOUT_SOVEREIGNTY_OR_NUMERIC_OWNERSHIP",
        )
    identity_institutions = {
        record["entity_id"]
        for record in identity_records
        if record.get("entity_type") == "INSTITUTION"
    }
    for institution_id in sorted(set(ontology_institution_index) & identity_institutions):
        add_link(
            _node_id("ONTOLOGY_INSTITUTION", "ONTOLOGY_REGISTRY", institution_id),
            _node_id("IDENTITY", "IDENTITY_REGISTRY", institution_id),
            "BYTE_EXACT_INSTITUTION_ID_CORRESPONDENCE",
            "CROSS_REGISTRY_EXACT_ID_REFERENCE_ONLY",
            (
                _source_pointer(
                    "ontology-institutions",
                    f"/records/{ontology_institution_index[institution_id]}",
                ),
                _source_pointer(
                    "identity-registry", f"/records/{identity_index[institution_id]}"
                ),
            ),
            "SR7_INSTITUTION_EXACT_ID_REFERENCE_V1",
        )
    for institution_id in sorted(set(runtime_institutions) & set(ontology_institution_index)):
        add_link(
            _node_id("RUNTIME_INSTITUTION", "DAY0_AGENCY", institution_id),
            _node_id("ONTOLOGY_INSTITUTION", "ONTOLOGY_REGISTRY", institution_id),
            "BYTE_EXACT_RUNTIME_ONTOLOGY_INSTITUTION_CORRESPONDENCE",
            "EXACT_ID_REFERENCE_ONLY_NO_OBJECT_MERGE",
            (
                _source_pointer(
                    "day0-realization",
                    f"/agency/institutions/{_pointer_escape(institution_id)}",
                ),
                _source_pointer(
                    "ontology-institutions",
                    f"/records/{ontology_institution_index[institution_id]}",
                ),
            ),
            "SR7_RUNTIME_ONTOLOGY_INSTITUTION_REFERENCE_V1",
        )
    for index, record in enumerate(identity_records):
        source_node = _node_id("IDENTITY", "IDENTITY_REGISTRY", str(record["entity_id"]))
        for target in record.get("not_same_as_entity_ids", []):
            target_node = _node_id("IDENTITY", "IDENTITY_REGISTRY", str(target))
            if target_node in node_set:
                add_link(
                    source_node,
                    target_node,
                    "NOT_SAME_AS",
                    "EXPLICIT_NEGATIVE_IDENTITY_ASSERTION",
                    (_source_pointer("identity-registry", f"/records/{index}"),),
                    "SR7_NEGATIVE_IDENTITY_CONSTRAINT_V1",
                    "NEGATIVE_IDENTITY_CONSTRAINT_NO_MERGE",
                )
        for target in record.get("supersedes_entity_ids", []):
            target_node = _node_id("IDENTITY", "IDENTITY_REGISTRY", str(target))
            if target_node in node_set:
                add_link(
                    source_node,
                    target_node,
                    "SUPERSEDES_REFERENCE",
                    "EXPLICIT_IDENTITY_REGISTRY_SUPERSESSION",
                    (_source_pointer("identity-registry", f"/records/{index}"),),
                    "SR7_IDENTITY_SUPERSESSION_REFERENCE_V1",
                )

    links_raw.sort(
        key=lambda item: (
            item["relation"],
            item["from_node"],
            item["to_node"],
        )
    )
    links = [
        {"link_id": f"LINK-{index:04d}", **link}
        for index, link in enumerate(links_raw, 1)
    ]

    dispositions: list[dict[str, str]] = []
    for node in nodes:
        namespace = node["namespace"]
        identifier = node["source_identifier"]
        authority = node["authority_classification"]
        if namespace == "RUNTIME_COUNTRY":
            disposition = "MATERIALIZED"
            reason = "The exact Day-0 structural country is represented in the SR-7 world state."
        elif namespace == "RUNTIME_ACTOR" and identifier.endswith("::government"):
            disposition = "MATERIALIZED_RUNTIME_EXECUTABLE"
            reason = "The exact country-government actor has complete SR2 calibration inputs."
        elif namespace in {"RUNTIME_ACTOR", "RUNTIME_INSTITUTION", "ONTOLOGY_INSTITUTION"}:
            disposition = "PRESERVED_NONEXECUTABLE"
            reason = "The source entity is retained but is not admitted to the current tick engine."
        elif "INVALID_TEMPLATE" in authority:
            disposition = "EXCLUDED_BY_EXPLICIT_POLICY"
            reason = "The source registry explicitly marks this identity as an invalid template."
        elif "SUPERSEDED" in authority or "RETIRED" in authority:
            disposition = "SUPERSEDED_REFERENCE_ONLY"
            reason = "The source record is retained as a superseded reference and is not merged."
        else:
            disposition = "PRESERVED_EVIDENCE_ONLY"
            reason = "The source-layer identity is retained distinctly with its authority ceiling."
        dispositions.append(
            {"node_id": node["node_id"], "disposition": disposition, "reason": reason}
        )

    document: dict[str, Any] = {
        "schema": RECONCILIATION_SCHEMA,
        "schema_version": RECONCILIATION_VERSION,
        "registry_id": "urn:elba:sr7:entity-reconciliation:europe-1890-candidate",
        "classification": RECONCILIATION_CLASSIFICATION,
        "official": False,
        "authority": {
            "actual": False,
            "canon": False,
            "publication": False,
            "grants": [],
        },
        "source_assets": _source_assets(bundle),
        "namespaces": sorted(
            (
                "CANON_ACTOR",
                "ONTOLOGY_ACTOR",
                "RUNTIME_COUNTRY",
                "RUNTIME_ACTOR",
                "IDENTITY",
                "ONTOLOGY_INSTITUTION",
                "RUNTIME_INSTITUTION",
            )
        ),
        "nodes": nodes,
        "links": links,
        "dispositions": dispositions,
        "coverage": {
            "node_count": 873,
            "disposition_count": 873,
            "canon_to_ontology": 22,
            "canon_to_structural_country": 19,
            "ontology_to_identity": 68,
            "ontology_to_structural_country": 64,
            "runtime_actor_reference_closure": 233,
            "runtime_actor_to_institution": 233,
            "composite_procedure_actor_to_ontology": 38,
            "composite_administrative_host": 2,
            "ontology_prohibited_template_constraints": 34,
            "ontology_institution_to_identity_exact": 22,
            "runtime_institution_to_ontology_exact": 9,
            "unresolved_blocking_count": 0,
        },
        "unresolved": [],
        "invariants": [
            "SOURCE_NAMESPACES_REMAIN_DISTINCT",
            "NO_SILENT_ENTITY_MERGE",
            "NO_SILENT_ENTITY_DROP",
            "NO_UNKNOWN_TO_ZERO",
            "GER_CONF_AND_ITA_CONF_HAVE_NO_STRUCTURAL_COUNTRY_STATE",
            "HUN_KINGDOM_REMAINS_A_DISJOINT_OPERATIONAL_PARTITION",
            "DISPLAY_NAMES_NEVER_ESTABLISH_IDENTITY",
        ],
        "warnings": [
            "Exact-ID links record correspondence only; they do not merge source objects.",
            "Runtime actors and institutions are technical HWS entities, not automatically historical persons or Canon institutions.",
        ],
    }
    document["digest"] = canonical_sha256(document)
    validate_provenance_closure(bundle, document)
    EntityReconciliation.from_mapping(document)
    return document


def _finite_number(value: object, label: str) -> int | float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{label} must be numeric")
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError(f"{label} must be finite")
    return value


def _projection_cell(
    field: str,
    value: int | float,
    pointers: Sequence[Mapping[str, str]],
    transform_id: str,
    *,
    sentinel: bool = False,
) -> dict[str, Any]:
    status = (
        "INITIALIZATION_SENTINEL_NOT_OBSERVATION"
        if sentinel
        else "DERIVED_MODEL_VALUE"
    )
    return _cell(
        f"/{field}",
        value,
        pointers,
        transform_id,
        "DERIVED_NONOFFICIAL_HWS35_MODEL_PROJECTION",
        unknown_status=status,
    )


def _runtime_projection(bundle: VerifiedSourceBundle) -> dict[str, Any]:
    day0 = bundle.day0
    countries: Mapping[str, Mapping[str, Any]] = day0["structural"]["countries"]
    actors: Mapping[str, Mapping[str, Any]] = day0["actors"]
    country_ids = sorted(countries)

    world_specs = {
        "economic_activity": ("economy", "real_gdp"),
        "external_pressure": ("diplomacy", "threat_mean"),
        "institutional_capacity": ("politics", "state_capacity"),
        "resource_pressure": ("finance", "stress"),
        "social_tension": ("politics", "mass_grievance"),
        "stability": ("politics", "legitimacy"),
        "tension": ("politics", "crisis_score"),
        "trade_connectivity": ("trade", "openness"),
    }
    world: list[dict[str, Any]] = []
    for field, (domain, source_field) in sorted(world_specs.items()):
        inputs = [
            _finite_number(
                countries[country_id][domain][source_field],
                f"{country_id}.{domain}.{source_field}",
            )
            for country_id in country_ids
        ]
        value = math.fsum(inputs) / len(inputs)
        pointers = [
            _source_pointer(
                "day0-realization",
                f"/structural/countries/{_pointer_escape(country_id)}/{domain}/{source_field}",
            )
            for country_id in country_ids
        ]
        world.append(
            _projection_cell(
                field,
                value,
                pointers,
                "ARITHMETIC_MEAN_SORTED_COUNTRY_UNIVERSE_V1",
            )
        )
    event_sequence = _finite_number(day0["runtime"]["event_sequence"], "event_sequence")
    world.append(
        _projection_cell(
            "last_event_count",
            event_sequence,
            (_source_pointer("day0-realization", "/runtime/event_sequence"),),
            "IDENTITY_ALIAS_V1",
        )
    )
    world.sort(key=lambda item: item["path"])

    projected_actors: list[dict[str, Any]] = []
    excluded: list[dict[str, str]] = []
    for actor_id in sorted(actors):
        actor = actors[actor_id]
        country_id = str(actor["country"])
        if actor_id != f"{country_id}::government" or actor.get("role") != "government":
            role = str(actor.get("role", "unknown"))
            if actor_id.startswith(("GER_CONF::", "ITA_CONF::")):
                reason = "RETAINED_NON_EXECUTABLE_COMPOSITE_PROCEDURE_AGENT"
            elif role in {"crown", "senate"}:
                reason = "RETAINED_NON_EXECUTABLE_UNSUPPORTED_ROLE"
            else:
                reason = "RETAINED_NON_EXECUTABLE_MISSING_SR2_CALIBRATION"
            excluded.append({"actor_id": actor_id, "reason": reason})
            continue
        goals = actor.get("goals")
        memory = actor.get("memory")
        if not isinstance(goals, Mapping) or set(goals) != {
            "fiscal_stability",
            "growth",
            "legitimacy",
            "peace",
            "security",
        }:
            raise ValueError(f"government actor lacks exact goal inputs: {actor_id}")
        if memory != {}:
            raise ValueError(f"SR-7 empty-memory sentinel is not valid for {actor_id}")
        country = countries[country_id]
        actor_base = f"/actors/{_pointer_escape(actor_id)}"
        country_base = f"/structural/countries/{_pointer_escape(country_id)}"
        values: dict[str, tuple[int | float, list[dict[str, str]], str, bool]] = {
            "influence": (
                _finite_number(actor["authority"], f"{actor_id}.authority"),
                [_source_pointer("day0-realization", f"{actor_base}/authority")],
                "IDENTITY_ALIAS_V1",
                False,
            ),
            "readiness": (
                _finite_number(country["military"]["readiness"], f"{country_id}.readiness"),
                [_source_pointer("day0-realization", f"{country_base}/military/readiness")],
                "IDENTITY_ALIAS_V1",
                False,
            ),
            "resources": (
                _finite_number(country["economy"]["real_gdp"], f"{country_id}.real_gdp"),
                [_source_pointer("day0-realization", f"{country_base}/economy/real_gdp")],
                "IDENTITY_ALIAS_V1",
                False,
            ),
            "risk_tolerance": (
                _finite_number(actor["risk_tolerance"], f"{actor_id}.risk_tolerance"),
                [_source_pointer("day0-realization", f"{actor_base}/risk_tolerance")],
                "IDENTITY_ALIAS_V1",
                False,
            ),
            "sensitivity": (
                1.0
                - _finite_number(
                    actor["information_quality"], f"{actor_id}.information_quality"
                ),
                [_source_pointer("day0-realization", f"{actor_base}/information_quality")],
                "ONE_MINUS_V1",
                False,
            ),
            "calibration_version": (
                1.0,
                [_source_pointer("day0-realization", "/schema_version")],
                "ELBA_SR2_SCHEMA_VERSION_1_0",
                False,
            ),
            "goal_security": (
                _finite_number(goals["security"], f"{actor_id}.goals.security"),
                [_source_pointer("day0-realization", f"{actor_base}/goals/security")],
                "IDENTITY_ALIAS_V1",
                False,
            ),
            "goal_stability": (
                _finite_number(
                    goals["fiscal_stability"], f"{actor_id}.goals.fiscal_stability"
                ),
                [
                    _source_pointer(
                        "day0-realization", f"{actor_base}/goals/fiscal_stability"
                    )
                ],
                "FISCAL_STABILITY_COMPATIBILITY_ALIAS_V1",
                False,
            ),
            "goal_growth": (
                _finite_number(goals["growth"], f"{actor_id}.goals.growth"),
                [_source_pointer("day0-realization", f"{actor_base}/goals/growth")],
                "IDENTITY_ALIAS_V1",
                False,
            ),
            "goal_legitimacy": (
                _finite_number(goals["legitimacy"], f"{actor_id}.goals.legitimacy"),
                [_source_pointer("day0-realization", f"{actor_base}/goals/legitimacy")],
                "IDENTITY_ALIAS_V1",
                False,
            ),
            "goal_peace": (
                _finite_number(goals["peace"], f"{actor_id}.goals.peace"),
                [_source_pointer("day0-realization", f"{actor_base}/goals/peace")],
                "IDENTITY_ALIAS_V1",
                False,
            ),
            "constraint_authority": (
                _finite_number(
                    country["politics"]["state_capacity"], f"{country_id}.state_capacity"
                ),
                [
                    _source_pointer(
                        "day0-realization", f"{country_base}/politics/state_capacity"
                    )
                ],
                "STATE_CAPACITY_PROXY_V1",
                False,
            ),
            "constraint_resources": (
                1.0
                - _finite_number(country["finance"]["stress"], f"{country_id}.finance.stress"),
                [_source_pointer("day0-realization", f"{country_base}/finance/stress")],
                "ONE_MINUS_FINANCE_STRESS_PROXY_V1",
                False,
            ),
            "constraint_escalation": (
                1.0
                - _finite_number(actor["risk_tolerance"], f"{actor_id}.risk_tolerance"),
                [_source_pointer("day0-realization", f"{actor_base}/risk_tolerance")],
                "ONE_MINUS_RISK_TOLERANCE_PROXY_V1",
                False,
            ),
            "political_tendency": (
                _finite_number(goals["security"], f"{actor_id}.goals.security")
                - _finite_number(goals["peace"], f"{actor_id}.goals.peace"),
                [
                    _source_pointer("day0-realization", f"{actor_base}/goals/security"),
                    _source_pointer("day0-realization", f"{actor_base}/goals/peace"),
                ],
                "SECURITY_MINUS_PEACE_ORIENTATION_PROXY_V1",
                False,
            ),
            "diplomatic_memory_threat": (
                0.0,
                [_source_pointer("day0-realization", f"{actor_base}/memory")],
                "EMPTY_MEMORY_SENTINEL_ZERO_V1",
                True,
            ),
            "diplomatic_memory_trust": (
                0.0,
                [_source_pointer("day0-realization", f"{actor_base}/memory")],
                "EMPTY_MEMORY_SENTINEL_ZERO_V1",
                True,
            ),
            "military_posture_readiness": (
                _finite_number(country["military"]["readiness"], f"{country_id}.readiness"),
                [_source_pointer("day0-realization", f"{country_base}/military/readiness")],
                "IDENTITY_ALIAS_V1",
                False,
            ),
            "military_posture_mobilization": (
                _finite_number(
                    country["military"]["mobilization"], f"{country_id}.mobilization"
                ),
                [
                    _source_pointer(
                        "day0-realization", f"{country_base}/military/mobilization"
                    )
                ],
                "IDENTITY_ALIAS_V1",
                False,
            ),
            "military_posture_threat": (
                _finite_number(country["military"]["threat"], f"{country_id}.threat"),
                [_source_pointer("day0-realization", f"{country_base}/military/threat")],
                "IDENTITY_ALIAS_V1",
                False,
            ),
            "military_posture_war_exhaustion": (
                _finite_number(
                    country["military"]["war_exhaustion"], f"{country_id}.war_exhaustion"
                ),
                [
                    _source_pointer(
                        "day0-realization", f"{country_base}/military/war_exhaustion"
                    )
                ],
                "IDENTITY_ALIAS_V1",
                False,
            ),
        }
        cells = [
            _projection_cell(field, value, pointers, transform, sentinel=sentinel)
            for field, (value, pointers, transform, sentinel) in sorted(values.items())
        ]
        projected_actors.append({"actor_id": actor_id, "fields": cells})

    transforms = [
        (
            "ARITHMETIC_MEAN_SORTED_COUNTRY_UNIVERSE_V1",
            "math.fsum of values in lexicographically sorted 64-country universe divided by 64",
        ),
        (
            "ELBA_SR2_SCHEMA_VERSION_1_0",
            "emit the numeric protocol literal 1.0 after HWS-STATE-3.5 validation",
        ),
        (
            "EMPTY_MEMORY_SENTINEL_ZERO_V1",
            "emit 0.0 only after validating that the exact source memory object is empty",
        ),
        ("FISCAL_STABILITY_COMPATIBILITY_ALIAS_V1", "identity alias from fiscal_stability"),
        ("IDENTITY_ALIAS_V1", "copy one validated numeric source value"),
        ("ONE_MINUS_FINANCE_STRESS_PROXY_V1", "compute 1.0 minus finance stress"),
        ("ONE_MINUS_RISK_TOLERANCE_PROXY_V1", "compute 1.0 minus risk tolerance"),
        ("ONE_MINUS_V1", "compute 1.0 minus one validated numeric input"),
        (
            "SECURITY_MINUS_PEACE_ORIENTATION_PROXY_V1",
            "compute security goal minus peace goal",
        ),
        ("STATE_CAPACITY_PROXY_V1", "identity proxy from structural state capacity"),
    ]
    projection: dict[str, Any] = {
        "schema": RUNTIME_PROJECTION_SCHEMA,
        "classification": "DERIVED_NONOFFICIAL_MODEL_ENCODING",
        "world": world,
        "actors": projected_actors,
        "excluded_actors": excluded,
        "transform_registry": [
            {
                "transform_id": transform_id,
                "operation": operation,
                "authority_effect": "NONE",
                "unknown_policy": "FAIL_CLOSED_NO_UNKNOWN_TO_ZERO",
            }
            for transform_id, operation in sorted(transforms)
        ],
    }
    projection["digest"] = canonical_sha256(projection)
    return projection


def build_world_state(
    bundle: VerifiedSourceBundle,
    reconciliation: Mapping[str, Any],
) -> dict[str, Any]:
    """Build the full provenance state and a narrow executable projection."""

    EntityReconciliation.from_mapping(reconciliation)
    day0 = bundle.day0
    members = bundle.members
    countries_source: Mapping[str, Mapping[str, Any]] = day0["structural"]["countries"]
    actors_source: Mapping[str, Mapping[str, Any]] = day0["actors"]

    requirement_records = _records(
        members["initialization-requirements"], "initialization requirements"
    )
    requirement_lookup = {
        record["hws_field"]: (index, record)
        for index, record in enumerate(requirement_records)
        if isinstance(record.get("hws_field"), str)
    }

    def country_classifier(
        pointer: str, value: Any
    ) -> tuple[str, dict[str, str] | None, str | None] | None:
        parts = pointer.removeprefix("/structural/countries/").split("/")
        decoded = [part.replace("~1", "/").replace("~0", "~") for part in parts]
        hws_field = "structural.countries." + ".".join(decoded)
        matched = requirement_lookup.get(hws_field)
        if matched is None:
            return None
        index, record = matched
        if record.get("historical_fact_created") is not False:
            raise ValueError("initialization requirement attempted to create a historical fact")
        if record.get("hidden_default_used") is not False:
            raise ValueError("hidden initialization default is prohibited")
        execution_class = str(record.get("execution_class", "QUALIFIED_MODEL_VALUE"))
        realization_stage = (
            "DIRECT_REQUIREMENT_REALIZATION"
            if record.get("realized_value") == value
            else "POST_REQUIREMENT_DETERMINISTIC_RECALIBRATION"
        )
        return (
            f"HWS35_{execution_class}_{realization_stage}_NONCANONICAL_DAY0",
            _source_pointer("initialization-requirements", f"/records/{index}"),
            _unknown_status(value),
        )

    v3_country_index = {
        record["legacy_id"]: (index, record)
        for index, record in enumerate(bundle.v3_map["country_ids"])
    }
    countries: list[dict[str, Any]] = []
    for country_id in sorted(countries_source):
        pointer = f"/structural/countries/{_pointer_escape(country_id)}"
        fields = _flatten_cells(
            countries_source[country_id],
            source_id="day0-realization",
            source_pointer=pointer,
            classifier=country_classifier,
            classification="HWS35_ACTUAL_MODEL_VALUE_NOT_CANON",
        )
        v3_index, v3_record = v3_country_index[country_id]
        fields.append(
            _cell(
                "/v3_entity_id",
                v3_record["v3_entity_id"],
                (
                    _source_pointer(
                        "v3-legacy-id-map", f"/country_ids/{v3_index}/v3_entity_id"
                    ),
                ),
                "EXPLICIT_V3_LEGACY_ID_MAP_V1",
                "MECHANICAL_RUNTIME_IDENTITY_BINDING_NOT_HISTORICAL_ASSERTION",
            )
        )
        fields.sort(key=lambda item: item["path"])
        countries.append(
            {"record_id": country_id, "layer": "DAY0_STRUCTURAL_COUNTRY", "fields": fields}
        )

    v3_actor_index = {
        record["legacy_id"]: (index, record)
        for index, record in enumerate(bundle.v3_map["actor_ids"])
    }
    actors: list[dict[str, Any]] = []
    deferred_leaf_count = 0
    for actor_id in sorted(actors_source):
        source = actors_source[actor_id]
        pointer = f"/actors/{_pointer_escape(actor_id)}"
        retained = {
            key: value
            for key, value in source.items()
            if key not in {"perceptions", "day0_epistemic_binding"}
        }
        fields = _flatten_cells(
            retained,
            source_id="day0-realization",
            source_pointer=pointer,
            classification=(
                "HWS35_ACTUAL_RUNTIME_ACTOR_MODEL_VALUE_NOT_HISTORICAL_PERSON"
            ),
        )
        v3_index, v3_record = v3_actor_index[actor_id]
        for output_name in ("v3_actor_id", "v3_entity_id"):
            fields.append(
                _cell(
                    f"/{output_name}",
                    v3_record[output_name],
                    (
                        _source_pointer(
                            "v3-legacy-id-map",
                            f"/actor_ids/{v3_index}/{output_name}",
                        ),
                    ),
                    "EXPLICIT_V3_LEGACY_ID_MAP_V1",
                    "MECHANICAL_RUNTIME_IDENTITY_BINDING_NOT_HISTORICAL_ASSERTION",
                )
            )
        opaque_subtrees: list[dict[str, Any]] = []
        for field_name in ("day0_epistemic_binding", "perceptions"):
            if field_name not in source:
                continue
            opaque_value = source[field_name]
            leaf_count = _leaf_count(opaque_value)
            deferred_leaf_count += leaf_count
            subtree_pointer = f"{pointer}/{field_name}"
            subtree_digest = canonical_sha256(opaque_value)
            opaque_subtrees.append(
                {
                    "path": f"/{field_name}",
                    "source_pointer": _source_pointer(
                        "day0-realization", subtree_pointer
                    ),
                    "content_sha256": subtree_digest,
                    "leaf_count": leaf_count,
                    "classification": (
                        "OPAQUE_HWS35_ACTOR_EPISTEMIC_STATE_NOT_RUNTIME_EXPOSED"
                    ),
                    "unknown_status": "RETAINED_BY_HASH_NOT_EXECUTED",
                }
            )
            fields.append(
                _cell(
                    f"/{field_name}",
                    {"content_sha256": subtree_digest, "leaf_count": leaf_count},
                    (_source_pointer("day0-realization", subtree_pointer),),
                    "OPAQUE_SUBTREE_CONTENT_BINDING_V1",
                    "OPAQUE_HWS35_ACTOR_EPISTEMIC_STATE_NOT_RUNTIME_EXPOSED",
                    unknown_status="RETAINED_BY_HASH_NOT_EXECUTED",
                )
            )
        fields.sort(key=lambda item: item["path"])
        country_id = str(source["country"])
        executable = (
            actor_id == f"{country_id}::government"
            and source.get("role") == "government"
        )
        if executable:
            disposition = "EXECUTABLE_SR2_CALIBRATED_V1"
        elif actor_id.startswith(("GER_CONF::", "ITA_CONF::")):
            disposition = "RETAINED_NON_EXECUTABLE_COMPOSITE_PROCEDURE_AGENT"
        elif source.get("role") in {"crown", "senate"}:
            disposition = "RETAINED_NON_EXECUTABLE_UNSUPPORTED_ROLE"
        else:
            disposition = "RETAINED_NON_EXECUTABLE_MISSING_SR2_CALIBRATION"
        actors.append(
            {
                "record_id": actor_id,
                "layer": "DAY0_RUNTIME_ACTOR",
                "country_id": country_id,
                "role": str(source["role"]),
                "execution_disposition": disposition,
                "fields": fields,
                "opaque_subtrees": opaque_subtrees,
            }
        )

    ontology_actor_records = _records(members["ontology-actors"], "ontology actors")
    ontology_actors = [
        {
            "record_id": str(record["actor_id"]),
            "layer": "ONTOLOGY_ACTOR_REGISTRY",
            "fields": _flatten_cells(
                record,
                source_id="ontology-actors",
                source_pointer=f"/records/{index}",
                classification="QUALIFIED_ONTOLOGY_RECORD_NOT_HISTORICAL_FACT",
            ),
        }
        for index, record in enumerate(ontology_actor_records)
    ]
    ontology_actors.sort(key=lambda item: item["record_id"])

    identity_records = _records(members["identity-registry"], "identity registry")
    identities = [
        {
            "record_id": str(record["entity_id"]),
            "layer": "IDENTITY_REGISTRY",
            "fields": _flatten_cells(
                record,
                source_id="identity-registry",
                source_pointer=f"/records/{index}",
                classification="QUALIFIED_IDENTITY_RECORD_NOT_RUNTIME_OBJECT",
            ),
        }
        for index, record in enumerate(identity_records)
    ]
    identities.sort(key=lambda item: item["record_id"])

    institutions: list[dict[str, Any]] = []
    for index, record in enumerate(
        _records(members["ontology-institutions"], "ontology institutions")
    ):
        institutions.append(
            {
                "record_id": f"ontology::{record['institution_id']}",
                "layer": "ONTOLOGY_INSTITUTION_REGISTRY",
                "institution_kind": "ONTOLOGY_INSTITUTION",
                "fields": _flatten_cells(
                    record,
                    source_id="ontology-institutions",
                    source_pointer=f"/records/{index}",
                    classification=(
                        "QUALIFIED_ONTOLOGY_INSTITUTION_NOT_RUNTIME_OBJECT"
                    ),
                ),
            }
        )
    for index, record in enumerate(identity_records):
        if record.get("entity_type") != "INSTITUTION":
            continue
        institutions.append(
            {
                "record_id": f"identity::{record['entity_id']}",
                "layer": "IDENTITY_INSTITUTION_REGISTRY",
                "institution_kind": "IDENTITY_INSTITUTION",
                "fields": _flatten_cells(
                    record,
                    source_id="identity-registry",
                    source_pointer=f"/records/{index}",
                    classification=(
                        "QUALIFIED_INSTITUTION_IDENTITY_NOT_RUNTIME_OBJECT"
                    ),
                ),
            }
        )
    for institution_id in sorted(day0["agency"]["institutions"]):
        record = day0["agency"]["institutions"][institution_id]
        classification = (
            "HWS35_GENERIC_TECHNICAL_INSTITUTION_SHELL_NOT_HISTORICAL_EVIDENCE"
            if record.get("technical_shell") is True
            else "HWS35_ACTUAL_RUNTIME_INSTITUTION_NOT_CANON"
        )
        institutions.append(
            {
                "record_id": f"runtime::{institution_id}",
                "layer": "DAY0_AGENCY_INSTITUTION",
                "institution_kind": "RUNTIME_INSTITUTION",
                "fields": _flatten_cells(
                    record,
                    source_id="day0-realization",
                    source_pointer=(
                        f"/agency/institutions/{_pointer_escape(institution_id)}"
                    ),
                    classification=classification,
                ),
            }
        )
    institutions.sort(key=lambda item: item["record_id"])

    structural_world = {
        "record_id": "WORLD",
        "layer": "DAY0_STRUCTURAL_WORLD",
        "fields": _flatten_cells(
            day0["structural"]["world"],
            source_id="day0-realization",
            source_pointer="/structural/world",
            classification=(
                "HWS35_ACTUAL_STRUCTURAL_WORLD_MODEL_VALUE_NOT_CANON"
            ),
        ),
    }

    agency_without_institutions = {
        key: value for key, value in day0["agency"].items() if key != "institutions"
    }
    agency_fields = _flatten_cells(
        agency_without_institutions,
        source_id="day0-realization",
        source_pointer="/agency",
        classification="HWS35_ACTUAL_AGENCY_MODEL_VALUE_NOT_CANON",
    )
    for source_id in ONTOLOGY_AUXILIARY_IDS:
        agency_fields.extend(
            _flatten_cells(
                members[source_id],
                source_id=source_id,
                source_pointer="",
                output_path=f"/ontology/{source_id}",
                classification=(
                    "QUALIFIED_ONTOLOGY_EXTENSION_NOT_HISTORICAL_FACT"
                ),
            )
        )
    agency_fields.sort(key=lambda item: item["path"])
    agency = {
        "record_id": "AGENCY",
        "layer": "DAY0_AGENCY_PLUS_QUALIFIED_ONTOLOGY",
        "fields": agency_fields,
    }

    source_metadata_fields: list[dict[str, Any]] = []
    for key in sorted(
        {
            "canonical_anchor",
            "canonical_anchor_sha256",
            "epistemic",
            "model_version",
            "provenance",
            "runtime",
            "schema_version",
            "time",
        }
    ):
        source_metadata_fields.extend(
            _flatten_cells(
                day0[key],
                source_id="day0-realization",
                source_pointer=f"/{key}",
                output_path=f"/day0/{key}",
                classification="HWS35_REALIZATION_METADATA_NOT_CANON",
            )
        )
    for source_id in sorted(bundle.direct_documents):
        document = bundle.direct_documents[source_id]
        if source_id == "realization-classification":
            summary = {key: value for key, value in document.items() if key != "records"}
            source_metadata_fields.extend(
                _flatten_cells(
                    summary,
                    source_id=source_id,
                    source_pointer="",
                    output_path=f"/authority_chain/{source_id}",
                    classification=(
                        "DETACHED_SOURCE_STATUS_RETAINED_WITHOUT_AUTHORITY_INHERITANCE"
                    ),
                )
            )
            classification_records = document["records"]
            classification_leaf_count = _leaf_count(classification_records)
            deferred_leaf_count += classification_leaf_count
            source_metadata_fields.append(
                _cell(
                    f"/authority_chain/{source_id}/records",
                    {
                        "content_sha256": canonical_sha256(classification_records),
                        "leaf_count": classification_leaf_count,
                        "record_count": len(classification_records),
                    },
                    (_source_pointer(source_id, "/records"),),
                    "OPAQUE_SUBTREE_CONTENT_BINDING_V1",
                    "OPAQUE_REALIZATION_CLASSIFICATION_LEDGER_NOT_RUNTIME_STATE",
                    unknown_status="RETAINED_BY_HASH_NOT_EXECUTED",
                )
            )
        else:
            source_metadata_fields.extend(
                _flatten_cells(
                    document,
                    source_id=source_id,
                    source_pointer="",
                    output_path=f"/authority_chain/{source_id}",
                    classification=(
                        "DETACHED_SOURCE_STATUS_RETAINED_WITHOUT_AUTHORITY_INHERITANCE"
                    ),
                )
            )
    for source_id in (
        "actor-identity-mapping",
        "composite-country-policy",
        "composite-runtime-binding",
        "technical-actors-runtime",
    ):
        source_metadata_fields.extend(
            _flatten_cells(
                members[source_id],
                source_id=source_id,
                source_pointer="",
                output_path=f"/conversion_inputs/{source_id}",
                classification=(
                    "QUALIFIED_CONVERSION_CONTROL_NOT_HISTORICAL_FACT"
                ),
            )
        )
    launch_selections = (
        (
            "candidate_binding",
            bundle.launch_config["candidate_binding"],
            "/candidate_binding",
        ),
        (
            "scenario_boundary",
            bundle.launch_config["scenario_manifest"]["boundary"],
            "/scenario_manifest/boundary",
        ),
        (
            "scenario_country_names",
            bundle.launch_config["scenario_manifest"]["country_names"],
            "/scenario_manifest/country_names",
        ),
        (
            "realization_id",
            bundle.launch_config["realization_manifest"]["realization_id"],
            "/realization_manifest/realization_id",
        ),
    )
    for name, selected_value, selected_pointer in launch_selections:
        source_metadata_fields.extend(
            _flatten_cells(
                selected_value,
                source_id="launch-config",
                source_pointer=selected_pointer,
                output_path=f"/launch_config/{name}",
                classification="BOUND_LAUNCH_CONFIGURATION_NOT_AUTHORITY_GRANT",
            )
        )
    source_metadata_fields.sort(key=lambda item: item["path"])
    source_metadata = {
        "record_id": "SOURCE-METADATA",
        "layer": "VERIFIED_SOURCE_CONTROL",
        "fields": source_metadata_fields,
    }

    runtime_projection = _runtime_projection(bundle)
    mapped_cell_count = sum(len(record["fields"]) for record in countries)
    mapped_cell_count += sum(len(record["fields"]) for record in actors)
    mapped_cell_count += sum(len(record["fields"]) for record in institutions)
    mapped_cell_count += sum(len(record["fields"]) for record in ontology_actors)
    mapped_cell_count += sum(len(record["fields"]) for record in identities)
    mapped_cell_count += len(structural_world["fields"])
    mapped_cell_count += len(agency["fields"])
    mapped_cell_count += len(source_metadata["fields"])

    field_dispositions = [
        {
            "source_path": "/actors/*/(except perceptions and day0_epistemic_binding)",
            "disposition": "MAPPED",
            "target": "/actors/*/fields",
            "reason": (
                "Runtime actor state and identity fields are converted to "
                "provenance cells."
            ),
        },
        {
            "source_path": "/actors/*/day0_epistemic_binding",
            "disposition": "EXPLICITLY_DEFERRED_BY_HASH",
            "target": "/actors/*/opaque_subtrees",
            "reason": (
                "Private actor epistemic matrices are content-bound but not "
                "copied into runtime state."
            ),
        },
        {
            "source_path": "/actors/*/perceptions",
            "disposition": "EXPLICITLY_DEFERRED_BY_HASH",
            "target": "/actors/*/opaque_subtrees",
            "reason": (
                "Private actor perceptions are content-bound but not exposed "
                "to the current engine."
            ),
        },
        {
            "source_path": "/agency/*",
            "disposition": "MAPPED",
            "target": "/agency and /institutions",
            "reason": (
                "Agency registries are converted without admitting "
                "institutions as behavior actors."
            ),
        },
        {
            "source_path": "/structural/countries/*",
            "disposition": "MAPPED",
            "target": "/countries",
            "reason": (
                "All 64 countries and all 18 uniform domains are converted."
            ),
        },
        {
            "source_path": "/structural/world",
            "disposition": "MAPPED",
            "target": "/structural_world",
            "reason": (
                "Global diplomacy, trade, crises, treaties, ledgers, and "
                "constraints are preserved."
            ),
        },
        {
            "source_path": (
                "capability!/registries/entities/"
                "entity_identity_registry.json"
            ),
            "disposition": "PRESERVED_EXTENSION",
            "target": "/identities and /institutions",
            "reason": (
                "All identity records remain distinct from runtime actors "
                "and institutions."
            ),
        },
        {
            "source_path": "capability!/registries/ontology/*",
            "disposition": "PRESERVED_EXTENSION",
            "target": "/ontology_actors, /institutions, and /agency",
            "reason": (
                "Qualified ontology records are retained as a separate "
                "engineering layer."
            ),
        },
        {
            "source_path": "realization-classification!/records",
            "disposition": "EXPLICITLY_DEFERRED_BY_HASH",
            "target": "/source_metadata/fields/authority_chain/realization-classification/records",
            "reason": (
                "The large detached classification ledger is content-bound "
                "with its source pointer, canonical hash, record count, and "
                "leaf count; it is authority evidence rather than runtime state."
            ),
        },
    ]
    field_dispositions.sort(key=lambda item: item["source_path"])

    world_state: dict[str, Any] = {
        "schema": WORLD_STATE_SCHEMA,
        "schema_version": WORLD_STATE_VERSION,
        "world_state_id": (
            "urn:elba:sr7:world-state:"
            "europe-1890-12-31-full-candidate"
        ),
        "title": (
            "ELBA WORLD 1890-12-31 Full Historical World Candidate "
            "(Nonofficial)"
        ),
        "valid_time": DAY0_TIME,
        "next_runtime_date": NEXT_RUNTIME_DATE,
        "classification": WORLD_STATE_CLASSIFICATION,
        "official": False,
        "authority": {
            "actual": False,
            "canon": False,
            "publication": False,
            "grants": [],
        },
        "source_assets": _source_assets(bundle),
        "temporal_guard": {
            "source_cutoff": DAY0_TIME,
            "boundary_lift_only": True,
            "post_day0_outcomes_consulted": False,
            "later_canon_used_as_initial_state": False,
        },
        "country_domains": sorted(next(iter(countries_source.values())).keys()),
        "countries": countries,
        "actors": actors,
        "institutions": institutions,
        "ontology_actors": ontology_actors,
        "identities": identities,
        "structural_world": structural_world,
        "agency": agency,
        "source_metadata": source_metadata,
        "runtime_projection": runtime_projection,
        "reconciliation_sha256": str(reconciliation["digest"]),
        "field_dispositions": field_dispositions,
        "coverage": {
            "structural_countries_represented": 64,
            "runtime_actors_represented": 233,
            "runtime_actors_executable": 64,
            "runtime_actors_non_executable": 169,
            "ontology_actors_represented": 68,
            "identity_records_represented": 248,
            "institutions_represented": 262,
            "country_domains_represented": 18,
            "source_leaf_cells_mapped": mapped_cell_count,
            "source_leaf_cells_deferred_by_hash": deferred_leaf_count,
        },
        "warnings": [
            (
                "This is a deterministic nonofficial conversion of an HWS "
                "Actual/model realization; it is not Canon or historical truth."
            ),
            (
                "Model values may originate in qualified unknown evidence; "
                "numeric realization does not promote evidence status."
            ),
            (
                "Only 64 exact COUNTRY::government actors enter the current "
                "tick engine; 169 actors and all institutions remain explicit "
                "non-executable state."
            ),
            (
                "Private actor perception and epistemic subtrees are retained "
                "by per-actor canonical hashes and are not exposed to writers."
            ),
        ],
    }
    world_state["digest"] = canonical_sha256(world_state)
    validate_provenance_closure(bundle, world_state)
    SR7WorldState.from_mapping(world_state)
    return world_state


def convert_sr7(elba_root: str | Path) -> ConversionResult:
    """Verify all inputs and deterministically convert both SR-7 components."""

    bundle = verify_sr7_sources(elba_root)
    reconciliation = build_entity_reconciliation(bundle)
    world_state = build_world_state(bundle, reconciliation)
    return ConversionResult(
        reconciliation=reconciliation,
        world_state=world_state,
    )


def write_conversion_result(
    result: ConversionResult,
    workspace_root: str | Path,
) -> tuple[Path, Path]:
    """Write canonical component bytes under an explicitly supplied workspace."""

    root = Path(workspace_root).resolve()
    world_path = (
        root
        / "src"
        / "elba_simulation_runtime"
        / "resources"
        / "world_states"
        / "europe-1890-12-31-full-candidate.json"
    )
    reconciliation_path = (
        root
        / "src"
        / "elba_simulation_runtime"
        / "resources"
        / "reconciliation"
        / "europe-1890-entity-reconciliation-candidate.json"
    )
    allowed_root = (
        root / "src" / "elba_simulation_runtime" / "resources"
    ).resolve()
    for path in (world_path, reconciliation_path):
        resolved = path.resolve()
        try:
            resolved.relative_to(allowed_root)
        except ValueError as exc:
            raise ValueError("SR-7 output escaped the runtime resource root") from exc
        resolved.parent.mkdir(parents=True, exist_ok=True)
    world_path.write_bytes(canonical_json_bytes(result.world_state) + b"\n")
    reconciliation_path.write_bytes(
        canonical_json_bytes(result.reconciliation) + b"\n"
    )
    return world_path, reconciliation_path


__all__ = [
    "CAPABILITY_ARCHIVE_SHA256",
    "CONVERTER_ID",
    "CONVERTER_VERSION",
    "ConversionResult",
    "DAY0_SHA256",
    "HWS_RELEASE_SHA256",
    "LAUNCH_ARCHIVE_SHA256",
    "V3_MAP_SHA256",
    "VerifiedSourceBundle",
    "build_entity_reconciliation",
    "build_world_state",
    "convert_sr7",
    "verify_sr7_sources",
    "validate_provenance_closure",
    "resolve_json_pointer",
    "write_conversion_result",
]
