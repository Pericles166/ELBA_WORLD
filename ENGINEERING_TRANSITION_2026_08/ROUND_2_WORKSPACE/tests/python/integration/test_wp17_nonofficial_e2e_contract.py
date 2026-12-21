"""Static/unit acceptance for the WP17 nonofficial E2E candidate.

These tests deliberately do not call ``run_integrated_scenario`` with live
dependencies and do not generate final WP17 evidence.  The complete workflow
is gated on the exact WP16 tag by the runner itself.
"""

from __future__ import annotations

import hashlib
import json
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

import import_protected_artifacts as importer
import nonofficial_e2e_scenario as scenario
import run_nonofficial_e2e as runner
from elba_control.contracts import typed_ref_document
from elba_control.protocol.messages import CommandEnvelope, requested_action_for
from elba_control.protocol.routes import RouteCatalog
from migration_common import MigrationFailure


def _json_file(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def _rehydration_fixture(monkeypatch, tmp_path: Path) -> dict[str, object]:
    workspace = tmp_path / "workspace"
    protected = tmp_path / "protected"
    manifest_dir = workspace / "migrations" / "import-manifests"
    summary_path = workspace / "evidence" / "imports" / "import-summary.json"
    scratch_root = workspace / "runtime" / "scratch" / "protected-imports"
    subject_set_path = manifest_dir / "import-subjects.json"

    single_source = protected / "single" / "input.bin"
    single_source.parent.mkdir(parents=True)
    single_source.write_bytes(b"exact-protected-input")
    directory_source = protected / "catalog"
    member_source = directory_source / "nested" / "member.txt"
    member_source.parent.mkdir(parents=True)
    member_source.write_text("catalog-member\n", encoding="utf-8", newline="\n")
    member_sha = hashlib.sha256(member_source.read_bytes()).hexdigest()
    inventory_path = directory_source / "INVENTORY.json"
    _json_file(
        inventory_path,
        {
            "file_count": 1,
            "files": [
                {
                    "path": "nested/member.txt",
                    "bytes": member_source.stat().st_size,
                    "sha256": member_sha,
                }
            ],
        },
    )

    subjects = [
        {
            "id": "single",
            "kind": "file",
            "path": "single/input.bin",
            "sha256": hashlib.sha256(single_source.read_bytes()).hexdigest(),
            "role": "test protected file",
        },
        {
            "id": "catalog",
            "kind": "manifest_directory",
            "path": "catalog",
            "manifest": "INVENTORY.json",
            "manifest_sha256": hashlib.sha256(inventory_path.read_bytes()).hexdigest(),
            "member_count": 1,
            "role": "test protected inventory",
        },
    ]
    license_default = {"status": "UNKNOWN", "reason": "test fixture"}
    configuration = {
        "schema": "ELBA-V3-PROTECTED-IMPORT-SUBJECTS-1",
        "source_root": str(protected),
        "license_default": license_default,
        "subjects": subjects,
    }
    _json_file(subject_set_path, configuration)

    monkeypatch.setattr(importer, "WORKSPACE_ROOT", workspace)
    monkeypatch.setattr(importer, "SUBJECT_SET", subject_set_path)
    monkeypatch.setattr(importer, "MANIFEST_DIR", manifest_dir)
    monkeypatch.setattr(importer, "SUMMARY_PATH", summary_path)
    monkeypatch.setattr(importer, "SCRATCH_ROOT", scratch_root)
    monkeypatch.setattr(
        importer, "require_protected_source", lambda path: path.resolve(strict=True)
    )
    monkeypatch.setattr(
        importer,
        "require_workspace_destination",
        lambda path: path.resolve(strict=False),
    )
    subject_set_sha = importer.sha256_file(subject_set_path)
    records: list[dict[str, object]] = []
    record_paths: list[Path] = []
    for subject in subjects:
        verified = (
            importer.verify_file(subject, protected)
            if subject["kind"] == "file"
            else importer.verify_manifest_directory(subject, protected)
        )
        destination = scratch_root / str(subject["id"]) / verified["content_sha256"]
        record = {
            "schema": "ELBA-V3-IMPORTED-DEPENDENCY-RECORD-1",
            "version": "1.0.0",
            "subject_id": subject["id"],
            "kind": subject["kind"],
            "role": subject["role"],
            "source": str(verified["source"]),
            "source_relative": subject["path"],
            "content_sha256": verified["content_sha256"],
            "bytes": verified["bytes"],
            "manifest": verified["manifest"],
            "files": verified["files"],
            "canonical_state_sha256": None,
            "license": license_default,
            "provenance": {
                "subject_set": "migrations/import-manifests/import-subjects.json",
                "subject_set_sha256": subject_set_sha,
                "round1_authority": ["fixture-authority"],
                "workspace_git_commit": "0" * 40,
                "import_tool": "tools/import_protected_artifacts.py@1.0.0",
                "verified_at_utc": "2026-08-25T00:00:00Z",
            },
            "copy": {
                "performed": True,
                "destination": destination.relative_to(workspace).as_posix(),
                "tracked": False,
            },
        }
        record_path = manifest_dir / f"{subject['id']}.json"
        _json_file(record_path, record)
        records.append(record)
        record_paths.append(record_path)

    _json_file(
        summary_path,
        {
            "schema": "ELBA-V3-PROTECTED-IMPORT-SUMMARY-1",
            "version": "1.0.0",
            "status": "VERIFIED_AND_COPIED",
            "generated_at_utc": "2026-08-25T00:00:00Z",
            "subject_set_sha256": subject_set_sha,
            "workspace_git_commit": "0" * 40,
            "subject_count": len(records),
            "subjects": [
                {
                    "id": record["subject_id"],
                    "kind": record["kind"],
                    "content_sha256": record["content_sha256"],
                    "bytes": record["bytes"],
                    "record": f"migrations/import-manifests/{record['subject_id']}.json",
                    "copy_destination": record["copy"]["destination"],
                }
                for record in records
            ],
        },
    )
    return {
        "workspace": workspace,
        "protected": protected,
        "scratch_root": scratch_root,
        "subject_set": subject_set_path,
        "summary": summary_path,
        "record_paths": record_paths,
        "records": records,
        "single_source": single_source,
    }


def _valid_acceptance_surface() -> dict:
    digest = "a" * 64
    return {
        "imports": {
            "status": "PASS_EXACT_CONTENT_ADDRESSED_IMPORTS",
            "records": [{"qualification_inherited": False}],
        },
        "migration_candidate": {
            "official": False,
            "status": "DERIVED_NONOFFICIAL_MIGRATION_CANDIDATE",
        },
        "coverage": {
            "status": "PASS_ALL_DOMAIN_BOUNDARIES_EXPLICIT",
            "domains": [
                "diplomacy",
                "disease",
                "environment",
                "finance",
                "information-media",
                "infrastructure-technology",
                "migration",
                "resources",
                "security",
                "trade",
                "transnational",
            ],
            "silent_zero_permitted": False,
        },
        "world": {
            "lifecycle": {"event_type": "SUCCEED", "lineage_successors": ["successor"]},
            "agency": {
                "world_truth_accessed": False,
                "observation_refs": [{"sha256": digest}],
                "memory_input_ids": ["memory:1"],
            },
            "causal_process": {
                "external_asia_trade_influence": 1.0,
                "final_finance_external_pressure": 1.0,
            },
            "resolution": {
                "promotion_and_demotion_complete": True,
                "transitions": [{"type": "PROMOTE"}, {"type": "DEMOTE"}],
            },
            "branches": {
                "distinct_branch_identities": True,
                "uncertainty_sha256": digest,
            },
            "checkpoint": {
                "resume_equivalent": True,
                "uninterrupted_candidate_sha256": digest,
                "resumed_candidate_sha256": digest,
                "manifest_reloaded_from_repository": True,
                "state_reloaded_from_checkpoint_payload": True,
                "process_queue_reconstructed_from_payload": True,
                "scheduler_reconstructed_from_persisted_binding": True,
                "transaction_engine_reconstructed": True,
            },
            "observation_boundary": {
                "ehs_truth_store_access": False,
                "trace_sha256": digest,
                "source_content_sha256": digest,
                "access_result_sha256": digest,
                "observation_sha256": digest,
            },
        },
        "ehs": {
            "chain_complete": True,
            "initial_review": {"revision_required": True},
            "final_review": {"revision_required": False},
            "world_truth_objects_stored": 0,
            "input_boundary": "EhsObservationEvidenceInput",
            "world_mapping_received": False,
            "world_repository_handle_received": False,
            "simulation_control_capability": False,
            "publication_performed": False,
        },
        "control": {
            "route_count": 150,
            "query_route_count": 81,
            "command_route_count": 69,
            "frontiers_independent": True,
            "current_month_field_present": False,
            "world_lane": "DERIVED_NONOFFICIAL_MIGRATION",
            "ehs_query_integrity": "WP14_CANONICAL_EHS_LEDGER",
            "ehs_query_source_refs_exact": True,
            "diagnostic": {
                "status": "COMPLETED",
                "outcome": "NO_OP",
                "error_code": None,
                "changed_destinations": [],
                "receipt_kinds": [
                    "authorization.decision",
                    "control.write-plan.validated",
                    "command.completed",
                ],
                "exact_capability_grant_applied": True,
            },
            "default_deny_probe": {
                "status": "REJECTED",
                "error_code": "EW-AUTH-403-ACCESS_DENIED",
                "changed_destinations": [],
                "receipt_kinds": ["authorization.decision", "command.rejected"],
            },
            "official_execution_command_invoked": False,
            "actual_write": False,
            "canon_write": False,
            "qualification_grant": False,
            "publication": False,
        },
        "determinism": {"comparisons": {"world": True, "migration": True}},
    }


def test_diagnostic_command_is_exact_signed_default_deny_candidate() -> None:
    now = datetime.now(timezone.utc)
    document, verifier = scenario.build_diagnostic_command(
        snapshot_id="snapshot:wp17",
        branch_id="urn:elba:branch:wp17",
        checkpoint_sha256="b" * 64,
        requested_at=now,
    )
    envelope = CommandEnvelope.from_dict(document)
    verified = verifier.verify(envelope)
    assert envelope.requested_action == requested_action_for("diagnostics_bundle.export")
    assert envelope.expected_revision == 0
    assert envelope.target_lane == "DIAGNOSTIC"
    assert envelope.dry_run is True
    assert envelope.write_plan_hash is None and envelope.confirmation_token is None
    assert verified.principal_id == envelope.principal_ref["object_id"]
    for field in (
        envelope.target_subject_ref,
        envelope.branch_ref,
        envelope.realization_ref,
        envelope.principal_ref,
        envelope.session_ref,
        envelope.permission_context_ref,
        *envelope.input_refs,
    ):
        typed_ref_document(field)


def test_route_catalog_is_exact_81_query_69_command_surface() -> None:
    catalog = RouteCatalog.load(
        runner.WORKSPACE_ROOT / "contracts" / "v3" / "protocol" / "route-catalog.json"
    )
    assert len(catalog.entries) == 150
    assert sum(entry.kind == "query" for entry in catalog.entries) == 81
    assert sum(entry.kind == "command" for entry in catalog.entries) == 69


def test_predecessor_chain_requires_exact_wp15_and_head_at_wp16(monkeypatch) -> None:
    wp16 = "1" * 40

    def value(*arguments: str) -> str:
        if arguments == ("rev-parse", "HEAD"):
            return wp16
        if arguments[-1] == runner.WP15_TAG:
            return runner.WP15_COMMIT
        raise AssertionError(arguments)

    monkeypatch.setattr(runner, "_git_value", value)

    def git_bytes(*arguments: str, **_kwargs):
        if arguments == ("rev-list", "-n", "1", runner.WP16_TAG):
            return SimpleNamespace(returncode=0, stdout=wp16.encode(), stderr=b"")
        if arguments[:2] == ("merge-base", "--is-ancestor"):
            return SimpleNamespace(returncode=0, stdout=b"", stderr=b"")
        raise AssertionError(arguments)

    monkeypatch.setattr(runner, "_git_bytes", git_bytes)
    binding = runner.verify_predecessor_chain()
    assert binding["wp15"]["commit"] == runner.WP15_COMMIT
    assert binding["wp15"]["work_package"] == "WP15.1"
    assert binding["wp16"]["commit"] == binding["head_commit"]


def test_predecessor_chain_rejects_head_not_at_wp16(monkeypatch) -> None:
    values = iter(("2" * 40, runner.WP15_COMMIT))
    monkeypatch.setattr(runner, "_git_value", lambda *args: next(values))

    def git_bytes(*arguments: str, **_kwargs):
        assert arguments == ("rev-list", "-n", "1", runner.WP16_TAG)
        return SimpleNamespace(returncode=0, stdout=("3" * 40).encode(), stderr=b"")

    monkeypatch.setattr(runner, "_git_bytes", git_bytes)
    with pytest.raises(MigrationFailure, match="exact round2/wp16-control-center-complete"):
        runner.verify_predecessor_chain()


def test_predecessor_chain_reports_unresolved_wp16_tag(monkeypatch) -> None:
    values = iter((runner.WP15_COMMIT, runner.WP15_COMMIT))
    monkeypatch.setattr(runner, "_git_value", lambda *args: next(values))
    monkeypatch.setattr(
        runner,
        "_git_bytes",
        lambda *args, **kwargs: SimpleNamespace(
            returncode=128, stdout=b"", stderr=b"unknown revision"
        ),
    )
    with pytest.raises(MigrationFailure, match="WP16_PREDECESSOR_UNRESOLVED"):
        runner.verify_predecessor_chain()


def test_output_boundary_is_control_plane_contained_and_fresh() -> None:
    accepted = runner.CONTROL_SCRATCH_ROOT / "wp17-static-contract-candidate"
    assert not accepted.exists()
    assert runner.validate_output_root(accepted) == accepted.resolve()
    with pytest.raises(MigrationFailure, match="control-plane"):
        runner.validate_output_root(
            runner.WORKSPACE_ROOT / "runtime" / "scratch" / "wp17-outside-control"
        )


def test_integrated_repeat_runs_migration_twice_and_compares_distinct_payloads(
    monkeypatch, tmp_path: Path
) -> None:
    migrated = {
        "content_identity": "a" * 64,
        "status": "DERIVED_NONOFFICIAL_MIGRATION_CANDIDATE",
        "official": False,
    }
    calls: list[int] = []

    def migrate(_plan):
        calls.append(1)
        return deepcopy(migrated)

    world = {
        "content_sha256": "b" * 64,
        "checkpoint": {"final_manifest_sha256": "c" * 64},
        "observation_boundary": {"trace_sha256": "d" * 64, "observation_sha256": "e" * 64},
    }
    ehs = {"product_ref": {"sha256": "f" * 64}}
    graph = {"graph_sha256": "1" * 64}
    monkeypatch.setattr(scenario, "migrate", migrate)
    monkeypatch.setattr(scenario, "verify_import_catalog", lambda: {"records": []})
    monkeypatch.setattr(scenario, "exercise_legacy_adapter", lambda value: {"status": "PASS"})
    monkeypatch.setattr(scenario, "load_global_coverage", lambda: ((), {"domains": []}))
    monkeypatch.setattr(
        scenario, "run_world_scenario", lambda *args: (deepcopy(world), object())
    )
    monkeypatch.setattr(scenario, "run_ehs_scenario", lambda *args: (deepcopy(ehs), object()))
    monkeypatch.setattr(scenario, "run_control_scenario", lambda *args: {"status": "PASS"})
    monkeypatch.setattr(scenario, "build_identity_graph", lambda *args: deepcopy(graph))

    result = scenario.run_integrated_scenario(tmp_path / "candidate")
    assert len(calls) == 2
    assert result["determinism"]["comparisons"]["migration_payload_sha256_equal"] is True
    assert result["determinism"]["comparisons"]["migration_content_identity_equal"] is True


def test_integrated_repeat_rejects_changed_second_migration(monkeypatch, tmp_path: Path) -> None:
    first = {"content_identity": "a" * 64, "value": 1}
    second = {"content_identity": "a" * 64, "value": 2}
    values = iter((first, second))
    monkeypatch.setattr(scenario, "verify_import_catalog", lambda: {"records": []})
    monkeypatch.setattr(scenario, "migrate", lambda _plan: next(values))
    with pytest.raises(AssertionError, match="migration payload"):
        scenario.run_integrated_scenario(tmp_path / "candidate")


def test_acceptance_validator_requires_every_material_boundary() -> None:
    valid = _valid_acceptance_surface()
    runner._validate_scenario_acceptance(valid)
    invalid = deepcopy(valid)
    invalid["control"]["ehs_query_integrity"] = "FIXTURE"
    with pytest.raises(MigrationFailure, match="control_typed_ehs"):
        runner._validate_scenario_acceptance(invalid)


def test_protected_comparison_detects_mtime_only_drift() -> None:
    before = {"files": [{"path": "protected/a", "bytes": 1, "sha256": "a" * 64, "mtime_ns": 1}]}
    after = {"files": [{"path": "protected/a", "bytes": 1, "sha256": "a" * 64, "mtime_ns": 2}]}
    comparison = runner._compare_snapshots(before, after)
    assert comparison["hash_and_size_equal"] is True
    assert comparison["mtime_equal"] is False
    assert comparison["status"] == "FAIL_PROTECTED_ROOT_DRIFT"


def test_failure_receipt_never_claims_acceptance_or_authority() -> None:
    receipt = runner._failure_receipt(
        RuntimeError("bounded"),
        output_root=runner.DEFAULT_OUTPUT,
        predecessor=None,
        source=None,
        before=None,
        after=None,
    )
    assert receipt["status"] == "FAILED_BOUNDED_NONOFFICIAL"
    assert receipt["authority_effect"] == "NONE"
    assert receipt["rollback"]["final_acceptance_evidence_written"] is False
    assert receipt["qualification_granted"] is False


def test_required_pytest_suites_reject_any_skip() -> None:
    with pytest.raises(MigrationFailure, match="invalid counts"):
        runner._require_passing_pytest_counts(
            "no-skips", {"tests": 1, "failures": 0, "errors": 0, "skipped": 1}
        )


def test_pytest_suite_creates_nested_basetemp_parent(monkeypatch, tmp_path: Path) -> None:
    output_root = tmp_path / "bounded-output"
    pytest_root = tmp_path / "short-pytest-root"
    monkeypatch.setattr(runner, "PYTEST_SCRATCH_ROOT", pytest_root)
    monkeypatch.setattr(
        runner,
        "require_workspace_destination",
        lambda path: path.resolve(strict=False),
    )

    def fake_run_process_suite(**kwargs):
        assert pytest_root.is_dir()
        command = kwargs["command"]
        basetemp = Path(command[command.index("--basetemp") + 1])
        assert basetemp.parent.parent == pytest_root
        report = Path(command[command.index("--junitxml") + 1])
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text("<testsuites/>", encoding="utf-8", newline="\n")
        return {"status": "PASS", "label": kwargs["label"]}

    monkeypatch.setattr(runner, "_run_process_suite", fake_run_process_suite)
    monkeypatch.setattr(
        runner,
        "_pytest_counts",
        lambda _path: {"tests": 1, "failures": 0, "errors": 0, "skipped": 0},
    )

    receipt = runner._run_pytest_suite("bounded-suite", "tests/example", output_root)

    assert receipt["status"] == "PASS"
    assert pytest_root.is_dir()


def test_dotnet_build_scratch_is_separate_from_long_evidence_path() -> None:
    source = (runner.WORKSPACE_ROOT / "tools" / "run_nonofficial_e2e.py").read_text(
        encoding="utf-8"
    )
    assert 'DOTNET_SCRATCH_ROOT = WORKSPACE_ROOT / "runtime" / "scratch" / "dotnet"' in source
    assert "DOTNET_SCRATCH_ROOT / output_identity" in source
    assert "_single_release_harness(dotnet_root, assembly_name)" in source


def test_import_rehearsal_hardening_uses_long_path_io_and_post_replace_validation() -> None:
    source = (runner.WORKSPACE_ROOT / "tools" / "import_protected_artifacts.py").read_text(
        encoding="utf-8"
    )
    assert 'with io_path(path).open("rb")' in source
    replacement = "os.replace(io_path(temporary), io_path(destination))"
    final_validation = 'validate_copy(destination, verified, str(subject["kind"]))'
    assert source.index(final_validation, source.index(replacement)) > source.index(replacement)


def test_clean_clone_rehydrates_exact_cache_without_rewriting_tracked_records(
    monkeypatch, tmp_path: Path
) -> None:
    fixture = _rehydration_fixture(monkeypatch, tmp_path)
    tracked = [
        fixture["subject_set"],
        *fixture["record_paths"],
        fixture["summary"],
    ]
    before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in tracked}

    receipt = importer.rehydrate_tracked_copies()

    assert receipt["status"] == "PASS_EXACT_TRACKED_RECORD_REHYDRATION"
    assert receipt["subject_count"] == 2
    assert receipt["rehydrated_count"] == 2
    assert receipt["verified_existing_count"] == 0
    assert receipt["tracked_records_rewritten"] is False
    assert receipt["receipt_sha256"] == importer.canonical_sha256(
        {key: value for key, value in receipt.items() if key != "receipt_sha256"}
    )
    assert before == {
        path: hashlib.sha256(path.read_bytes()).hexdigest() for path in tracked
    }
    for record in fixture["records"]:
        destination = fixture["workspace"] / record["copy"]["destination"]
        assert importer.io_path(destination).is_dir()

    repeated = importer.rehydrate_tracked_copies()
    assert repeated["rehydrated_count"] == 0
    assert repeated["verified_existing_count"] == 2


def test_rehydration_rejects_tampered_protected_source_without_publishing_cache(
    monkeypatch, tmp_path: Path
) -> None:
    fixture = _rehydration_fixture(monkeypatch, tmp_path)
    fixture["single_source"].write_bytes(b"tampered-protected-input")

    with pytest.raises(importer.ImportFailure, match="SHA-256 mismatch"):
        importer.rehydrate_tracked_copies()

    assert not fixture["scratch_root"].exists()


@pytest.mark.parametrize("defect", ["partial", "extra"])
def test_rehydration_rejects_partial_or_extra_cache_members(
    monkeypatch, tmp_path: Path, defect: str
) -> None:
    fixture = _rehydration_fixture(monkeypatch, tmp_path)
    first_record = fixture["records"][0]
    destination = fixture["workspace"] / first_record["copy"]["destination"]
    if defect == "partial":
        importer.io_path(destination).mkdir(parents=True)
    else:
        importer.rehydrate_tracked_copies()
        importer.io_path(destination / "unbound-extra.bin").write_bytes(b"extra")

    with pytest.raises(importer.ImportFailure, match="copied cache closure mismatch"):
        importer.rehydrate_tracked_copies()


def test_rehydration_rejects_record_drift_instead_of_rewriting_it(
    monkeypatch, tmp_path: Path
) -> None:
    fixture = _rehydration_fixture(monkeypatch, tmp_path)
    record_path = fixture["record_paths"][0]
    record = json.loads(record_path.read_text(encoding="utf-8"))
    record["content_sha256"] = "f" * 64
    _json_file(record_path, record)

    with pytest.raises(importer.ImportFailure, match="differs from protected source"):
        importer.rehydrate_tracked_copies()

    assert record_path.read_text(encoding="utf-8") == (
        json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    )


def test_runner_orders_protected_snapshot_before_rehydration_and_binds_receipt() -> None:
    source = (runner.WORKSPACE_ROOT / "tools" / "run_nonofficial_e2e.py").read_text(
        encoding="utf-8"
    )
    before = "before = _protected_snapshot()"
    rehydrate = "import_rehydration = rehydrate_tracked_copies()"
    after = "after = _protected_snapshot()"
    assert source.index(before) < source.index(rehydrate) < source.index(after)

    digest = "a" * 64
    candidate = _valid_acceptance_surface()
    candidate["legacy_adapter"] = {"status": "PASS"}
    candidate["world"]["checkpoint"]["final_manifest_sha256"] = digest
    candidate["ehs"]["product_ref"] = {"sha256": digest}
    candidate["identity_graph"] = {"graph_sha256": digest}
    candidate["determinism"]["surface"] = {"surface_sha256": digest}
    receipt_body = {
        "schema": "ELBA-V3-WP17-PROTECTED-IMPORT-REHYDRATION-1",
        "status": "PASS_EXACT_TRACKED_RECORD_REHYDRATION",
        "tracked_records_rewritten": False,
    }
    receipt = {
        **receipt_body,
        "receipt_sha256": runner._canonical_sha256(receipt_body),
    }
    summary = runner._compact_summary(
        candidate,
        predecessor={},
        wp16={},
        source={},
        environment_identity={"identity_sha256": digest},
        import_rehydration=receipt,
        test_suites={},
        wp00={},
        comparison={"status": "PASS_HASH_SIZE_AND_MTIME_EQUAL"},
        before_manifest_sha256=digest,
        after_manifest_sha256=digest,
    )
    assert summary["protected_import_rehydration"] == receipt
    assert summary["final_hashes"]["protected_import_rehydration_sha256"] == receipt[
        "receipt_sha256"
    ]


def test_wp17_source_manifest_binds_predecessor_and_exact_owned_delta(monkeypatch) -> None:
    predecessor_path = "tools/migration_common.py"
    tagged = {
        predecessor_path: (runner.WORKSPACE_ROOT / predecessor_path).read_bytes(),
    }
    monkeypatch.setattr(runner, "_tagged_execution_files", lambda _tag: tagged)
    monkeypatch.setattr(
        runner,
        "_current_execution_paths",
        lambda: set(tagged) | set(runner.WP17_OWNED_FILES),
    )
    manifest = runner.source_manifest(
        {"wp16": {"tag": runner.WP16_TAG, "commit": "f" * 40}}
    )
    paths = {item["path"] for item in manifest["files"]}
    assert paths == set(runner.WP17_OWNED_FILES) | {predecessor_path}
    bindings = {item["path"]: item["binding"] for item in manifest["files"]}
    assert bindings[predecessor_path] == "WP16_TAG_BYTE_IDENTICAL"
    assert all(
        bindings[path] == "WP17_EXACT_ALLOWED_DELTA" for path in runner.WP17_OWNED_FILES
    )
    assert manifest["file_count"] == len(runner.WP17_OWNED_FILES) + 1
    assert len(manifest["manifest_sha256"]) == 64


def test_wp17_source_manifest_includes_executed_pytest_conftest() -> None:
    assert "tests/python/conftest.py" in runner.PREDECESSOR_TOOL_FILES


def test_python_execution_identity_matches_frozen_uv_environment() -> None:
    identity = runner._python_lock_identity()
    assert identity["status"] == "PASS_EXACT_UV_LOCK_AND_INSTALLED_DISTRIBUTIONS"
    assert identity["project"] == {"name": "elba-world-v3", "version": "3.0.0"}
    assert identity["package_count"] >= 2
    assert identity["gui_control_host_interpreter"] == runner._gui_host_python_identity()
    assert identity["gui_control_host_interpreter"]["status"] == (
        "PASS_EXACT_BASE_INTERPRETER_GUI_HOST_BINDING"
    )
    assert len(identity["identity_sha256"]) == 64


def test_dotnet_execution_identity_binds_all_projects_and_locks() -> None:
    files = []
    for project in runner.DOTNET_ROOT.rglob("*.csproj"):
        for path in (project, project.with_name("packages.lock.json")):
            files.append(
                {
                    "path": path.relative_to(runner.WORKSPACE_ROOT).as_posix(),
                    "binding": "WP16_TAG_BYTE_IDENTICAL",
                }
            )
    identity = runner._dotnet_lock_identity(
        {"manifest_sha256": "d" * 64, "files": files}
    )
    assert identity["status"] == "PASS_EXACT_GLOBAL_JSON_PROJECT_AND_PACKAGE_LOCK_BINDING"
    assert identity["selected_sdk"] == "10.0.400"
    assert identity["project_count"] == 5
    assert len(identity["identity_sha256"]) == 64
