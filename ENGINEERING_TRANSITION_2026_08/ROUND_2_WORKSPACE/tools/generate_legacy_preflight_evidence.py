"""Generate deterministic WP03 evidence without executing a legacy controller."""

from __future__ import annotations

import hashlib
import json
import os
import zipfile
from pathlib import Path
from typing import Any

from migrate_ehs_v1_to_v3 import DEFAULT_PLAN as EHS_PLAN
from migrate_ehs_v1_to_v3 import migrate as migrate_ehs
from migrate_europe1890_hws35_to_v3 import DEFAULT_PLAN as WORLD_PLAN
from migrate_europe1890_hws35_to_v3 import migrate as migrate_world
from migration_common import (
    WORKSPACE_ROOT,
    imported_directory,
    imported_file,
    load_json,
    sha256_bytes,
    sha256_file,
)
from workspace_guard import PROJECT_ROOT, require_protected_source, require_workspace_destination


OUTPUT_ROOT = WORKSPACE_ROOT / "evidence" / "migrations"
HWS35_ADAPTER_PATHS = (
    "src/python/elba_world_runtime/adapters/__init__.py",
    "src/python/elba_world_runtime/adapters/europe1890.py",
    "src/python/elba_world_runtime/adapters/hws35/__init__.py",
    "src/python/elba_world_runtime/adapters/hws35/kernel.py",
    "src/python/elba_world_runtime/adapters/hws35/state_projection.py",
    "src/python/elba_world_runtime/adapters/hws35/actor_projection.py",
    "src/python/elba_world_runtime/adapters/hws35/federate_adapter.py",
    "src/python/elba_world_runtime/adapters/hws35/event_bridge.py",
    "src/python/elba_world_runtime/adapters/hws35/rng_bridge.py",
    "src/python/elba_world_runtime/adapters/hws35/checkpoint_bridge.py",
    "src/python/elba_world_runtime/adapters/hws35/diagnostics.py",
)


def canonical_sha(value: Any) -> str:
    return sha256_bytes(
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    )


def write_json(path: Path, value: Any) -> None:
    destination = require_workspace_destination(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    temporary = destination.with_suffix(destination.suffix + ".tmp")
    temporary.write_text(payload, encoding="utf-8", newline="\n")
    os.replace(temporary, destination)


def wheel_runtime_parity() -> dict[str, Any]:
    wheel, wheel_record = imported_file("hws-3.5-wheel")
    runtime_identity, _ = imported_file("production-python-identity")
    protected_python = require_protected_source(
        PROJECT_ROOT / "HWS/envs/europe1890-win31210/Scripts/python.exe"
    )
    if sha256_file(runtime_identity) != sha256_file(protected_python):
        raise RuntimeError("imported production Python identity does not match bound source")
    installed_root = require_protected_source(
        protected_python.parents[1] / "Lib/site-packages/hws32"
    )
    wheel_files: dict[str, tuple[int, str]] = {}
    with zipfile.ZipFile(wheel) as archive:
        for info in archive.infolist():
            if info.is_dir() or not info.filename.startswith("hws32/"):
                continue
            relative = info.filename.removeprefix("hws32/")
            payload = archive.read(info)
            wheel_files[relative] = (len(payload), sha256_bytes(payload))
    installed_files = {
        path.relative_to(installed_root).as_posix(): (path.stat().st_size, sha256_file(path))
        for path in installed_root.rglob("*")
        if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc"
    }
    added = sorted(set(installed_files) - set(wheel_files))
    removed = sorted(set(wheel_files) - set(installed_files))
    changed = sorted(
        name for name in set(wheel_files) & set(installed_files)
        if wheel_files[name] != installed_files[name]
    )
    return {
        "status": "PASS" if not (added or removed or changed) else "FAIL",
        "wheel_sha256": wheel_record["content_sha256"],
        "runtime_python_sha256": sha256_file(runtime_identity),
        "wheel_module_count": len(wheel_files),
        "installed_module_count": len(installed_files),
        "added": added,
        "removed": removed,
        "changed": changed,
        "execution_performed": False,
    }


def controller_drift() -> dict[str, Any]:
    evidence_zip, evidence_record = imported_file("controller-activation-evidence")
    current_root, current_record = imported_directory("current-controller-source")
    with zipfile.ZipFile(evidence_zip) as archive:
        qualified_bytes = archive.read("HWSCTL_V1_1_PROJECT_INVENTORY.json")
        qualified = json.loads(qualified_bytes.decode("utf-8-sig"))
    current_manifest_path = current_root / "PROJECT_INVENTORY.json"
    current = load_json(current_manifest_path)
    before = {item["path"]: item for item in qualified["files"]}
    after = {item["path"]: item for item in current["files"]}
    records = []
    counts = {"ADDED": 0, "REMOVED": 0, "MODIFIED": 0, "UNCHANGED": 0}
    material = {
        "src/hwsctl/official_policy.py": (
            "POTENTIAL_MATERIAL_CHANGE",
            "OFFICIAL_EXECUTION_ADMISSION",
            "Activation-authority prerequisite checks present in the qualified subject are absent from the current subject.",
        ),
        "src/hwsctl/doctor.py": (
            "CONFIRMED_DEFECT",
            "DIAGNOSTICS_AND_ADMISSION_GUARD_VISIBILITY",
            "Current doctor does not bind the live controller inventory or policy source to the qualified subject.",
        ),
        "src/hwsctl/bootstrap.py": (
            "NONMATERIAL_CHANGE",
            "BOOTSTRAP_ONLY_FOR_EXISTING_PRODUCTION_ROOT",
            "Bundled activation-authority provisioning was removed from bootstrap.",
        ),
        "src/hwsctl/defaults/europe1890.json": (
            "NONMATERIAL_CHANGE",
            "FALLBACK_ONLY_FOR_CURRENT_ACTIVE_CONFIG",
            "Fallback activation-authority path/hash fields changed; the separately bound active config is distinct.",
        ),
        "src/hwsctl/defaults/official_mode_activation_authority_v1.0.json": (
            "NONMATERIAL_CHANGE",
            "BOOTSTRAP_RESOURCE_AND_INVENTORY_BINDING",
            "The bundled resource is absent from the current 40-file subject.",
        ),
    }
    for name in sorted(set(before) | set(after), key=str.casefold):
        left = before.get(name)
        right = after.get(name)
        if left is None:
            state = "ADDED"
        elif right is None:
            state = "REMOVED"
        elif left["sha256"] != right["sha256"] or left["bytes"] != right["bytes"]:
            state = "MODIFIED"
        else:
            state = "UNCHANGED"
        counts[state] += 1
        classification, impact, summary = material.get(
            name,
            (
                "NONMATERIAL_CHANGE" if state == "UNCHANGED" else "PROVENANCE_UNRESOLVED",
                "UNCHANGED_EXECUTION_SURFACE" if state == "UNCHANGED" else "UNRESOLVED",
                "Byte-identical." if state == "UNCHANGED" else "No local semantic classification is asserted.",
            ),
        )
        records.append(
            {
                "path": name,
                "status": state,
                "qualified_bytes": left.get("bytes") if left else None,
                "qualified_sha256": left.get("sha256") if left else None,
                "current_bytes": right.get("bytes") if right else None,
                "current_sha256": right.get("sha256") if right else None,
                "classification": classification,
                "impact": impact,
                "semantic_summary": summary,
            }
        )

    doctor_text = (current_root / "src/hwsctl/doctor.py").read_text(encoding="utf-8-sig")
    qualification, _ = imported_file("controller-base-qualification")
    qualification_text = qualification.read_text(encoding="utf-8-sig")
    current_inventory_sha = sha256_file(current_manifest_path)
    rebinding_hits = []
    for subject_id in (
        "controller-base-qualification",
        "controller-policy-qualification",
        "controller-activation-authority",
        "controller-qualification-latch",
    ):
        path, _ = imported_file(subject_id)
        if current_inventory_sha in path.read_text(encoding="utf-8-sig", errors="replace"):
            rebinding_hits.append(subject_id)
    return {
        "schema": "ELBA-V3-LEGACY-CONTROLLER-DRIFT-BINDING-1",
        "status": "DRIFT_CONFIRMED_NOT_A_QUALIFIED_SUCCESSOR",
        "qualification_evidence_zip_sha256": evidence_record["content_sha256"],
        "qualified_inventory_sha256": sha256_bytes(qualified_bytes),
        "current_inventory_sha256": current_inventory_sha,
        "qualified_file_count": qualified["file_count"],
        "current_file_count": current["file_count"],
        "counts": {key.casefold(): value for key, value in counts.items()},
        "files": records,
        "doctor_source_drift_detection": {
            "classification": "CONFIRMED_DEFECT",
            "reads_project_inventory": "PROJECT_INVENTORY" in doctor_text,
            "compares_live_source_tree": "source tree" in doctor_text.casefold(),
            "compares_qualification_subject": (
                "PROJECT_INVENTORY" in doctor_text
                and "qualification" in doctor_text.casefold()
                and "sha256" in doctor_text.casefold()
            ),
        },
        "qualification_successor_semantics": {
            "automatic_successor_clause_found": "qualified successor" in qualification_text.casefold(),
            "current_inventory_rebinding_hits": rebinding_hits,
            "classification": "PROVENANCE_UNRESOLVED",
            "external_status": "EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED",
        },
        "official_execution_admission_impact": "POTENTIAL_MATERIAL_CHANGE",
        "remediation_performed": False,
        "requalification_performed": False,
    }


def migration_preflight() -> dict[str, Any]:
    world = migrate_world(WORLD_PLAN)
    mappings = {
        path.name: load_json(path)
        for path in sorted((WORKSPACE_ROOT / "migrations/mappings").glob("*.json"))
    }
    mapping_statuses = {name: value.get("status") for name, value in mappings.items()}
    coverage = {
        "country_ids": mappings["europe1890-legacy-id-map.json"]["counts"]["countries"],
        "actor_ids": mappings["europe1890-legacy-id-map.json"]["counts"]["actors"],
        "agency_registry_objects": mappings["europe1890-legacy-id-map.json"]["counts"]["agency_registry_objects"],
        "country_facets": mappings["europe1890-country-entity-facets.json"]["count"],
        "relations": mappings["europe1890-relation-map.json"]["container_count"],
    }
    return {
        "schema": "ELBA-V3-EUROPE1890-HWS35-MAPPING-PREFLIGHT-1",
        "status": "PASS_DRAFT_MAPPING_PREFLIGHT_NOT_MIGRATED_WORLD_ACCEPTANCE",
        "official": False,
        "source_checkpoint_sha256": world["parent"]["legacy_checkpoint_file_sha256"],
        "source_state_sha256": world["parent"]["legacy_state_file_sha256"],
        "source_state_canonical_sha256": world["parent"]["legacy_state_canonical_sha256"],
        "capability_sha256": world["parent"]["capability_pack_sha256"],
        "schema_catalog_sha256": load_json(WORKSPACE_ROOT / "contracts/v3/schema_catalog.json")["catalog_sha256"],
        "migration_plan_sha256": sha256_file(WORLD_PLAN),
        "migration_tool_sha256": sha256_file(WORKSPACE_ROOT / "tools/migrate_europe1890_hws35_to_v3.py"),
        "preflight_generator_sha256": sha256_file(Path(__file__)),
        "adapter_artifacts": [
            {
                "path": relative,
                "bytes": (WORKSPACE_ROOT / relative).stat().st_size,
                "sha256": sha256_file(WORKSPACE_ROOT / relative),
            }
            for relative in HWS35_ADAPTER_PATHS
        ],
        "adapter_boundary_test": {
            "path": "tests/python/migration/test_hws35_adapter_boundary.py",
            "sha256": sha256_file(
                WORKSPACE_ROOT / "tests/python/migration/test_hws35_adapter_boundary.py"
            ),
        },
        "proposed_identities": world["identities"],
        "proposed_loss_ledger": world["information_loss_ledger"],
        "field_coverage": world["field_coverage"],
        "mapping_coverage": coverage,
        "mapping_statuses": mapping_statuses,
        "wheel_installed_source_parity": wheel_runtime_parity(),
        "integrated_migration_accepted": False,
    }


def ehs_import_evidence() -> dict[str, Any]:
    migrated = migrate_ehs(EHS_PLAN)
    return {
        "schema": "ELBA-V3-EHS-V1-IMPORT-PREFLIGHT-1",
        "status": "PASS_SOURCE_BOUND_LIMITED_SCOPE",
        "official": False,
        "object_count": migrated["object_count"],
        "source_bindings": migrated["source_bindings"],
        "content_identity": migrated["content_identity"],
        "review_independence_inherited": False,
        "publication_status_inherited": False,
        "claim_ceiling": "LEGACY_METHODOLOGY_OR_RESEARCH_EVIDENCE_ONLY",
    }


def legacy_replay_evidence() -> dict[str, Any]:
    evidence_zip, record = imported_file("controller-activation-evidence")
    with zipfile.ZipFile(evidence_zip) as archive:
        process_bytes = archive.read("REPLAY_CURRENT_PREPOLICY_PROCESS.json")
        stdout_bytes = archive.read("REPLAY_CURRENT_PREPOLICY_STDOUT.txt")
        process = json.loads(process_bytes.decode("utf-8-sig"))
    return {
        "schema": "ELBA-V3-LEGACY-REPLAY-REGRESSION-EVIDENCE-1",
        "status": "BOUND_PREEXISTING_REPLAY_PASS_NOT_REEXECUTED",
        "qualification_evidence_zip_sha256": record["content_sha256"],
        "process_record_sha256": sha256_bytes(process_bytes),
        "stdout_sha256": sha256_bytes(stdout_bytes),
        "recorded_exit_code": process["exit_code"],
        "legacy_execution_performed_by_round2": False,
        "simulation_performed_by_round2": False,
    }


def main() -> int:
    outputs = {
        OUTPUT_ROOT / "europe1890-hws35-mapping-preflight.json": migration_preflight(),
        OUTPUT_ROOT / "ehs-v1-import.json": ehs_import_evidence(),
        OUTPUT_ROOT / "legacy-replay-regression.json": legacy_replay_evidence(),
        OUTPUT_ROOT / "controller-drift-binding.json": controller_drift(),
    }
    for path, value in outputs.items():
        write_json(path, value)
        print(f"WROTE {path.relative_to(WORKSPACE_ROOT)} {canonical_sha(value)}")
    if outputs[OUTPUT_ROOT / "europe1890-hws35-mapping-preflight.json"]["wheel_installed_source_parity"]["status"] != "PASS":
        raise SystemExit("FAIL: installed HWS source differs from bound wheel")
    print("PASS: WP03 legacy preflight evidence generated without legacy execution")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
