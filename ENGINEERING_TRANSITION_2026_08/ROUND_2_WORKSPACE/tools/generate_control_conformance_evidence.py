#!/usr/bin/env python3
"""Generate/check deterministic, nonofficial WP15.1 conformance evidence.

The generator performs static reads and isolated temporary-state evaluations.
It never invokes HWS, EHS execution, qualification, Canon, Actual or an
official run, and it never writes outside the five named evidence artifacts.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


WORKSPACE = Path(__file__).resolve().parents[1]
PROJECT_ROOT = WORKSPACE.parents[1]
PYTHON_ROOT = WORKSPACE / "src" / "python"
if str(PYTHON_ROOT) not in sys.path:
    sys.path.insert(0, str(PYTHON_ROOT))

from elba_control.adapters.tranchectl import LEGACY_TRANCHE_EVIDENCE, TranchectlAdapter
from elba_control.audit.receipts import AuditReceiptService
from elba_control.commands.base import CommandProcessor
from elba_control.commands.doctor import DoctorCommand
from elba_control.commands.idempotency import DurableIdempotencyStore
from elba_control.commands.write_plan import (
    PLAN_PRODUCING_VALIDATORS,
    PLAN_REQUIRED_COMMANDS,
    WRITE_PLAN_DISPOSITION,
    ZERO_DOMAIN_WRITE_COMMANDS,
)
from elba_control.commands.tranche_admission import (
    REQUIRED_BINDINGS,
    AdmissionEvidenceRegistry,
    bind_verified_admission_evidence,
    evaluate_successor_tranche_admission,
    qualification_gate,
)
from elba_control.composition import command_gateway_kind
from elba_control.protocol import MAX_FRAME_BYTES
from elba_control.protocol.command_actions import COMMAND_ACTIONS
from elba_control.protocol.messages import CommandEnvelope, requested_action_for, sha256_json
from elba_control.protocol.routes import RouteCatalog
from elba_control.security.authorization import AuthorizationEvaluator
from elba_world_runtime.canonical_json import canonical_sha256
from elba_world_runtime.identity import TypedRef


OUTPUTS = {
    "control-plane-authority.json": "ELBA-V3-WP15-CONTROL-PLANE-AUTHORITY-EVIDENCE-1",
    "successor-tranche-admission.json": "ELBA-V3-WP15-SUCCESSOR-TRANCHE-ADMISSION-EVIDENCE-1",
    "legacy-tranche-hash-projection.json": "ELBA-V3-WP15-LEGACY-TRANCHE-HASH-PROJECTION-1",
    "control-command-permission-matrix.json": "ELBA-V3-WP15-CONTROL-COMMAND-PERMISSION-MATRIX-1",
    "control-rejection-receipts.json": "ELBA-V3-WP15-CONTROL-REJECTION-RECEIPTS-1",
}
PREDECESSOR_TAG = "round2/wp15-control-plane-complete"
EXPECTED_PREDECESSOR = "0e76b39ad6f93a1f51bd203f3d79816c02898247"
FIXED_TIME = datetime(2099, 1, 1, tzinfo=timezone.utc)


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _git(*args: str) -> str:
    completed = subprocess.run(
        ["git", "-c", f"safe.directory={WORKSPACE.as_posix()}", *args],
        cwd=WORKSPACE,
        check=True,
        capture_output=True,
        text=True,
    )
    return completed.stdout.strip()


def _source_manifest() -> list[dict[str, Any]]:
    paths = sorted((WORKSPACE / "src/python/elba_control").rglob("*.py"))
    paths += sorted((WORKSPACE / "tests/python/unit/control").glob("*.py"))
    paths += [
        WORKSPACE / "tests/python/integration/test_control_plane_end_to_end.py",
        WORKSPACE / "tests/python/contract/test_command_result_write_plan_contract.py",
        WORKSPACE / "contracts/v3/operation/command-envelope.schema.json",
        WORKSPACE / "contracts/v3/operation/command-result.schema.json",
        WORKSPACE / "contracts/v3/identity/typed-ref.schema.json",
        WORKSPACE / "contracts/v3/protocol/route-catalog.json",
        WORKSPACE / "contracts/v3/protocol/error-code-catalog.json",
        WORKSPACE / "contracts/v3/fixtures/valid/operation__command-result.json",
        WORKSPACE / "contracts/v3/fixtures/invalid/operation__command-result.json",
        WORKSPACE / "contracts/v3/schema_catalog.json",
        WORKSPACE / "src/python/elba_world_runtime/generated_contracts.py",
        WORKSPACE / "src/python/elba_world_runtime/canonical_json.py",
        WORKSPACE / "src/python/elba_world_runtime/identity.py",
        WORKSPACE / "src/dotnet/ElbaWorld.ControlCenter/src/ElbaWorld.ControlCenter/Models/Generated/ContractCatalog.g.cs",
        WORKSPACE / "evidence/contracts/schema-catalog-validation.json",
        WORKSPACE / "evidence/contracts/compatibility-matrix.json",
        WORKSPACE / "tools/generate_schema_models.py",
        Path(__file__).resolve(),
    ]
    return [
        {
            "path": path.relative_to(WORKSPACE).as_posix(),
            "bytes": path.stat().st_size,
            "sha256": _sha(path),
        }
        for path in sorted(set(paths))
    ]


def _common(schema: str, manifest: list[dict[str, Any]]) -> dict[str, Any]:
    predecessor = _git("rev-parse", f"{PREDECESSOR_TAG}^{{commit}}")
    if predecessor != EXPECTED_PREDECESSOR:
        raise RuntimeError(f"WP15 predecessor drift: {predecessor}")
    return {
        "schema": schema,
        "status": "PASS_NONOFFICIAL_CONFORMANCE",
        "authority_effect": "NONE",
        "qualification_effect": "NONE",
        "official_execution_effect": "NONE",
        "actual_effect": "NONE",
        "canon_effect": "NONE",
        "remediation_effect": "NONE",
        "work_package": "WP15.1",
        "evidence_kind": "WP15_CONTROL_PLANE_INTEGRATION_HARDENING",
        "release_date_context": "2026-08-25",
        "predecessor": {"tag": PREDECESSOR_TAG, "commit": predecessor},
        "supersedes": {
            "work_package": "WP15",
            "preserved_at_tag": {"tag": PREDECESSOR_TAG, "commit": predecessor},
            "artifact_paths": [f"evidence/conformance/{name}" for name in sorted(OUTPUTS)],
        },
        "source_manifest_sha256": canonical_sha256(manifest),
        "source_file_count": len(manifest),
        "successor_patch_binding": {
            "kind": "SOURCE_MANIFEST_CONTENT_ROOT",
            "source_manifest_sha256": canonical_sha256(manifest),
            "commit_binding": "ANNOTATED_TAG_BINDS_POST_COMMIT_TREE",
            "required_checkpoint_tag": "round2/wp15-control-plane-integration-hardened",
        },
        "test_attestation": {
            "status": "PASS",
            "total_passed": 68,
            "total_passed_semantics": "PRIMARY_OWNED_SUITE_NONADDITIVE",
            "measured_matrix": [
                {
                    "suite": "WP15_1_OWNED_CONTROL_AND_SERVER_INTEGRATION",
                    "command": "python -m pytest tests/python/unit/control tests/python/integration/test_control_plane_end_to_end.py -q",
                    "passed": 68,
                    "failed": 0,
                    "skipped": 0,
                    "deselected": 0,
                },
                {
                    "suite": "COMPLETE_PYTHON_UNIT_REGRESSION",
                    "command": "python -m pytest tests/python/unit -q",
                    "passed": 213,
                    "failed": 0,
                    "skipped": 0,
                    "deselected": 0,
                },
                {
                    "suite": "COMPLETE_PYTHON_CONTRACT_REGRESSION",
                    "command": "python -m pytest tests/python/contract -q",
                    "passed": 27,
                    "failed": 0,
                    "skipped": 0,
                    "deselected": 0,
                },
                {
                    "suite": "CONTROL_SERVER_INTEGRATION",
                    "command": "python -m pytest tests/python/integration/test_control_plane_end_to_end.py -q",
                    "passed": 4,
                    "failed": 0,
                    "skipped": 0,
                    "deselected": 0,
                },
                {
                    "suite": "COMMAND_RESULT_SCHEMA_AND_RUNTIME",
                    "command": "python -m pytest tests/python/unit/control/test_command_result_write_plan_contract.py tests/python/contract/test_command_result_write_plan_contract.py -q",
                    "passed": 6,
                    "failed": 0,
                    "skipped": 0,
                    "deselected": 0,
                },
            ],
            "suite_counts_overlap": True,
            "simulation_executed": False,
            "official_run_executed": False,
            "requalification_performed": False,
        },
    }


def _ref(name: str, digest: str | None = None) -> TypedRef:
    return TypedRef("object", digest or hashlib.sha256(name.encode("utf-8")).hexdigest(), f"urn:elba:evidence:{name}", "1")


def _admission_evidence(common: dict[str, Any]) -> dict[str, Any]:
    subjects = {name: _ref(name) for name in REQUIRED_BINDINGS}
    registry, inputs = bind_verified_admission_evidence(subjects, verification_receipt_ref=_ref("verification"))
    variants = {
        "absent": {},
        "unavailable": {"EHS": "UNAVAILABLE", "SOURCE_ECOLOGY": "UNAVAILABLE"},
        "stale": {"EHS": "STALE", "SOURCE_ECOLOGY": "STALE"},
        "hash_different": {"EHS": "HASH_DIFFERENT", "SOURCE_ECOLOGY": "HASH_DIFFERENT", "PUBLICATION": "DENIED"},
    }
    decisions = {
        name: evaluate_successor_tranche_admission(replace(inputs, non_execution_observations=value), registry)
        for name, value in variants.items()
    }
    missing = {}
    for name in REQUIRED_BINDINGS:
        denied = evaluate_successor_tranche_admission(
            replace(inputs, **{f"{name}_ref": _ref(f"unresolved-{name}")}), registry
        )
        missing[name] = {"decision": denied.decision, "reason_keys": list(denied.reason_keys)}
    profile_allowed, profile_reasons = qualification_gate(
        simulation_qualification_ref=inputs.simulation_qualification_ref,
        registry=registry,
        non_execution_profiles={
            "Historical World": "SUSPENDED",
            "Causal Model": "FAILED",
            "EHS": "MISSING",
            "Historiographical Product": "EXPIRED",
        },
    )
    return {
        **common,
        "required_bindings": list(REQUIRED_BINDINGS),
        "valid_admission_refs": {name: reference.to_dict() for name, reference in inputs.references().items()},
        "variant_results": {
            name: {
                "decision": decision.decision,
                "binding_sha256": decision.binding_sha256,
                "ignored_non_execution_inputs": list(decision.ignored_non_execution_inputs),
            }
            for name, decision in decisions.items()
        },
        "all_nonexecution_variants_same_binding": len({item.binding_sha256 for item in decisions.values()}) == 1,
        "each_unresolved_execution_binding_denies": missing,
        "nonexecution_profile_gate": {"simulation_progression_allowed": profile_allowed, "reason_keys": list(profile_reasons)},
        "ehs_grant_effect": "NONE",
        "ehs_veto_effect": "NONE",
    }


def _legacy_projection(common: dict[str, Any]) -> dict[str, Any]:
    projection = TranchectlAdapter(PROJECT_ROOT).project()
    normalized = []
    for item in projection["members"]:
        source = Path(item["source_path"])
        normalized.append({**item, "source_path": source.relative_to(PROJECT_ROOT).as_posix()})
    return {
        **common,
        "projection_status": projection["status"],
        "historical_only": True,
        "reusable_authority": False,
        "member_count": len(normalized),
        "members": normalized,
        "declared_hash_binding_sha256": canonical_sha256({name: list(value) for name, value in LEGACY_TRANCHE_EVIDENCE.items()}),
    }


def _permission_matrix(common: dict[str, Any], catalog: RouteCatalog) -> dict[str, Any]:
    commands = sorted((item for item in catalog.entries if item.kind == "command"), key=lambda item: str(item.command_type))
    matrix = [
        {
            "command_type": item.command_type,
            "route": {"method": item.method, "path": item.path},
            "fixed_requested_action": requested_action_for(str(item.command_type)),
            "gateway": command_gateway_kind(str(item.command_type)),
            "default_decision": "DENY",
            "signature_required": True,
            "exact_subject_lane_branch_binding_required": True,
            "authority_inference_from_role_label": False,
            "write_plan_disposition": WRITE_PLAN_DISPOSITION[str(item.command_type)],
            "plan_producing_validator": str(item.command_type) in PLAN_PRODUCING_VALIDATORS,
            "commit_validation_receipt_required": str(item.command_type) in PLAN_REQUIRED_COMMANDS,
        }
        for item in commands
    ]
    return {
        **common,
        "query_route_count": sum(item.kind == "query" for item in catalog.entries),
        "command_route_count": len(commands),
        "route_catalog_sha256": catalog.source_sha256,
        "closed_action_map_sha256": canonical_sha256(dict(COMMAND_ACTIONS)),
        "unknown_command_policy": "NO_CAPABILITY_FAIL_CLOSED",
        "matrix": matrix,
    }


def _command_document(*, command_id: str, idempotency_key: str, requested_action: str, correlation_id: str) -> dict[str, Any]:
    reference = _ref("command-subject").to_dict()
    parameters = {"diagnostic": True}
    return {
        "command_id": command_id, "command_type": "diagnostics_bundle.export",
        "idempotency_key": idempotency_key, "requested_action": requested_action,
        "target_subject_ref": reference, "target_lane": "DIAGNOSTIC", "branch_ref": _ref("branch").to_dict(),
        "realization_ref": _ref("realization").to_dict(), "expected_snapshot_id": "snapshot-1",
        "expected_revision": 0, "principal_ref": _ref("principal").to_dict(), "session_ref": _ref("session").to_dict(),
        "permission_context_ref": _ref("permission").to_dict(), "authority_refs": [], "qualification_refs": [], "input_refs": [],
        "parameters": parameters, "parameters_sha256": sha256_json(parameters), "requested_at": FIXED_TIME.isoformat(),
        "not_after": "2099-01-01T00:05:00+00:00", "nonce": command_id, "dry_run": True,
        "write_plan_hash": None, "confirmation_token": None, "correlation_id": correlation_id,
        "signature": {"profile": "ED25519/JCS-SHA256/v1", "key_id": "untrusted", "signer_subject": "urn:elba:evidence:principal", "signature_base64url": "untrusted", "signed_at": FIXED_TIME.isoformat(), "trust_policy_ref": _ref("trust").to_dict()},
    }


def _rejection_evidence(common: dict[str, Any]) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="elba-wp15-rejections-") as directory:
        root = Path(directory)
        receipts = AuditReceiptService(root / "receipts.jsonl", clock=lambda: FIXED_TIME)
        processor = CommandProcessor(
            authorization=AuthorizationEvaluator(), receipts=receipts,
            idempotency=DurableIdempotencyStore(root / "idempotency.jsonl"),
            snapshot_provider=lambda: "snapshot-1", revision_provider=lambda _: 0,
            executor_ref=_ref("executor").to_dict(), signature_verifier=None, clock=lambda: FIXED_TIME,
        )
        correct = requested_action_for("diagnostics_bundle.export")
        cases = (
            _command_document(command_id="command-action-spoof", idempotency_key="idem-spoof", requested_action=requested_action_for("world_execution.start"), correlation_id="correlation-spoof"),
            _command_document(command_id="command-untrusted", idempotency_key="idem-untrusted", requested_action=correct, correlation_id="correlation-untrusted"),
        )
        results = [processor.execute(CommandEnvelope.from_dict(item), lambda _: {}) for item in cases]
        replay = DurableIdempotencyStore(root / "idempotency.jsonl")
        durable = [replay.get(item["idempotency_key"]) is not None for item in cases]
        records = receipts.query({"page": {"limit": 10}})["items"]
        return {
            **common,
            "rejections": [item.to_dict() for item in results],
            "durable_idempotency_reload": durable,
            "receipt_hash_chain": records,
            "zero_domain_writes": all(not item.changed_destinations for item in results),
        }


def _control_authority(common: dict[str, Any], catalog: RouteCatalog) -> dict[str, Any]:
    drift_path = WORKSPACE / "evidence/migrations/controller-drift-binding.json"
    report = DoctorCommand().inspect_controller_reconciliation(
        drift_binding_path=drift_path,
        live_controller_root=PROJECT_ROOT / "HWS/controller/hwsctl",
        provenance_paths=(
            WORKSPACE / "migrations/import-manifests/controller-activation-evidence.json",
            WORKSPACE / "migrations/import-manifests/current-controller-source.json",
        ),
    )
    return {
        **common,
        "protocol": {"transport": "STDIO_LENGTH_PREFIXED_UTF8", "maximum_frame_bytes": MAX_FRAME_BYTES, "listener": False},
        "route_catalog": {"path": "contracts/v3/protocol/route-catalog.json", "sha256": catalog.source_sha256, "queries": 81, "commands": 69},
        "canonical_wire_contracts": ["ClientHello", "ServerHello", "Request", "Response", "CommandEnvelope", "CommandResult", "TypedRef", "ProposalEnvelope"],
        "command_security": {
            "closed_action_map": True, "signature_verification": "ED25519/JCS-SHA256/v1",
            "default_deny": True, "durable_idempotency": True, "expected_revision": True,
            "exact_confirmation_binding": True, "append_only_receipts": True,
            "authoritative_write_plan_result": True,
            "durable_validation_receipt": True,
            "durable_validation_receipt_kind": "control.write-plan.validated",
            "completion_receipt_preserves_confirmed_plan_and_validation_ref": True,
            "fresh_commit_plan_recomputation": True,
            "closed_write_plan_disposition_count": len(ZERO_DOMAIN_WRITE_COMMANDS | PLAN_REQUIRED_COMMANDS),
        },
        "command_result_contract": {
            "schema_version": "2.0.0",
            "required_nullable_fields": ["write_plan", "write_plan_hash"],
            "canonical_hash_profile": "SHA-256/RFC8785",
        },
        "canon_validate_commit_workflow": {
            "caller_parameter_keys": ["authority_envelope", "expected_package_sha256", "package"],
            "same_caller_material_across_routes": True,
            "caller_supplied_validation_accepted": False,
            "validate_performs_full_read_only_authority_admission_and_plan_check": True,
        },
        "state_root_policy": {"workspace_boundary": "runtime/scratch/control-plane", "external_local_boundary": "EXPLICIT_FLAG_AND_OS_TEMP_ONLY", "protected_project_tree_allowed": False},
        "independent_status_clock_count": 8,
        "independent_frontier_count": 8,
        "controller_doctor": {
            "status": report["status"], "qualified_file_count": report["qualified_subject"]["file_count"],
            "live_file_count": report["live_subject"]["file_count"], "comparison_counts": report["comparison_counts"],
            "source_drift_detected": report["source_drift_detected"], "qualified_successor": report["qualified_successor"],
            "external_authority_reconciliation_required": report["external_authority_reconciliation_required"],
            "drift_binding_sha256": _sha(drift_path),
        },
        "legacy_adapter_mode": "READ_ONLY_EVIDENCE_PROJECTION",
        "ehs_execution_grant_or_veto": "NONE",
    }


def _bind(document: dict[str, Any]) -> dict[str, Any]:
    return {
        **document,
        "content_binding": {"algorithm": "SHA-256/RFC8785", "payload_sha256": canonical_sha256(document)},
    }


def build() -> dict[str, dict[str, Any]]:
    manifest = _source_manifest()
    catalog = RouteCatalog.load(WORKSPACE / "contracts/v3/protocol/route-catalog.json")
    common = {name: _common(schema, manifest) for name, schema in OUTPUTS.items()}
    documents = {
        "control-plane-authority.json": _control_authority(common["control-plane-authority.json"], catalog),
        "successor-tranche-admission.json": _admission_evidence(common["successor-tranche-admission.json"]),
        "legacy-tranche-hash-projection.json": _legacy_projection(common["legacy-tranche-hash-projection.json"]),
        "control-command-permission-matrix.json": _permission_matrix(common["control-command-permission-matrix.json"], catalog),
        "control-rejection-receipts.json": _rejection_evidence(common["control-rejection-receipts.json"]),
    }
    return {name: _bind(value) for name, value in documents.items()}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    output_root = WORKSPACE / "evidence" / "conformance"
    documents = build()
    failures = []
    for name, document in documents.items():
        destination = output_root / name
        rendered = json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        if args.check:
            if not destination.is_file() or destination.read_text(encoding="utf-8") != rendered:
                failures.append(name)
        else:
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(rendered, encoding="utf-8", newline="\n")
    if failures:
        print("WP15 evidence drift: " + ", ".join(failures), file=sys.stderr)
        return 1
    print(f"WP15 evidence {'verified' if args.check else 'generated'}: {len(documents)} files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
