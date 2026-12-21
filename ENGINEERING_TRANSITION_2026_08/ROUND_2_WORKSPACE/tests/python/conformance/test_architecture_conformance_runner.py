from __future__ import annotations

import json
import re
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import architecture_conformance as conformance
import pytest

from architecture_conformance import (
    ARCHITECTURE_RECORDS,
    FAMILY_TITLES,
    REQUIRED_TESTS,
    SCOPES,
    UNBOUND_GENERATED_DIRECTORY_NAMES,
    ConformanceError,
    _expand_paths,
    _validate_evidence_document,
    build_invalidation_graph,
    build_profiles,
    build_subject_manifest,
    build_outputs,
    DotnetTestRun,
    TestRun as ConformanceTestRun,
    run_dotnet_tests,
    qualification_scope_reconciliation,
    validate_definitions,
)


def test_exact_subject_expansion_excludes_generated_build_and_cache_trees() -> None:
    artifacts = _expand_paths(("src/dotnet/ElbaWorld.ControlCenter", "src/python/elba_world_runtime"))
    assert artifacts
    for artifact in artifacts:
        relative_parts = {part.casefold() for part in artifact.relative_to(conformance.ROOT).parts}
        assert not (relative_parts & UNBOUND_GENERATED_DIRECTORY_NAMES)
        assert artifact.suffix.lower() not in {".pyc", ".pdb", ".dll", ".exe"}


def test_evidence_status_and_authority_effects_fail_closed(monkeypatch) -> None:
    monkeypatch.setattr(
        Path,
        "read_text",
        lambda self, **kwargs: json.dumps({"status": "FAIL"}),
    )
    with pytest.raises(ConformanceError, match="evidence status mismatch"):
        _validate_evidence_document(conformance.ROOT / "evidence/conformance/fail-closed-fixture.json")

    monkeypatch.setattr(
        Path,
        "read_text",
        lambda self, **kwargs: json.dumps({
            "status": "PASS_I4_INTEGRATION_ACCEPTED_NONOFFICIAL",
            "nested": {"Official_Execution_Authorized": True},
        }),
    )
    with pytest.raises(ConformanceError, match="unauthorized authority effects"):
        _validate_evidence_document(conformance.ROOT / "evidence/tests/nonofficial-e2e-summary.json")


def test_legacy_drift_migration_and_replay_evidence_is_semantically_bound() -> None:
    for relative in (
        "evidence/migrations/controller-drift-binding.json",
        "evidence/migrations/europe1890-hws35-mapping-preflight.json",
        "evidence/migrations/legacy-replay-regression.json",
    ):
        assert _validate_evidence_document(conformance.ROOT / relative)["status"]


@pytest.mark.parametrize(
    ("relative", "field_path", "replacement", "error_fragment"),
    (
        (
            "evidence/migrations/controller-drift-binding.json",
            ("counts", "modified"),
            3,
            "exact 41-to-40 non-successor finding",
        ),
        (
            "evidence/migrations/europe1890-hws35-mapping-preflight.json",
            ("integrated_migration_accepted",),
            True,
            "exact nonofficial path-preservation preflight",
        ),
        (
            "evidence/migrations/legacy-replay-regression.json",
            ("legacy_execution_performed_by_round2",),
            True,
            "exact bound preexisting PASS/nonexecution record",
        ),
    ),
)
def test_legacy_evidence_semantic_drift_fails_closed(
    monkeypatch,
    relative: str,
    field_path: tuple[str, ...],
    replacement,
    error_fragment: str,
) -> None:
    target = (conformance.ROOT / relative).resolve()
    original_read_text = Path.read_text

    def with_semantic_drift(path: Path, *args, **kwargs) -> str:
        text = original_read_text(path, *args, **kwargs)
        if path.resolve() != target:
            return text
        document = json.loads(text)
        cursor = document
        for field in field_path[:-1]:
            cursor = cursor[field]
        cursor[field_path[-1]] = replacement
        return json.dumps(document)

    monkeypatch.setattr(Path, "read_text", with_semantic_drift)
    with pytest.raises(ConformanceError, match=error_fragment):
        _validate_evidence_document(conformance.ROOT / relative)


def test_wp15_control_plane_evidence_is_independently_content_and_semantically_bound() -> None:
    for relative in conformance.CONTROL_PLANE_EVIDENCE_PATHS:
        document = _validate_evidence_document(conformance.ROOT / relative)
        assert document["status"] == "PASS_NONOFFICIAL_CONFORMANCE"
        assert document["authority_effect"] == "NONE"
        assert document["qualification_effect"] == "NONE"
        assert document["official_execution_effect"] == "NONE"

    mapped_evidence = {
        evidence
        for record in ARCHITECTURE_RECORDS
        for evidence in record.evidence_paths
    }
    assert set(conformance.CONTROL_PLANE_EVIDENCE_PATHS) <= mapped_evidence
    control_scope = next(
        scope
        for scope in SCOPES
        if scope.scope_id == "simulation.control-plane-gui-live-conformance"
    )
    assert set(conformance.CONTROL_PLANE_EVIDENCE_PATHS) <= set(control_scope.evidence_paths)


def test_historical_wp03_and_wp15_1_evidence_are_exact_tag_snapshots() -> None:
    migration_path = "evidence/migrations/europe1890-hws35-mapping-preflight.json"
    assert (conformance.ROOT / migration_path).read_bytes() == conformance._git_blob(
        conformance.WP03_COMMIT,
        migration_path,
    )
    assert _validate_evidence_document(conformance.ROOT / migration_path)["status"].startswith("PASS_")
    for relative in conformance.CONTROL_PLANE_EVIDENCE_PATHS:
        assert (conformance.ROOT / relative).read_bytes() == conformance._git_blob(
            conformance.WP15_1_COMMIT,
            relative,
        )
        assert _validate_evidence_document(conformance.ROOT / relative)["work_package"] == "WP15.1"


def test_wp16_control_center_acceptance_evidence_is_closed_and_tag_bound() -> None:
    conformance._validate_wp16_evidence_closure.cache_clear()
    conformance._validate_wp16_evidence_closure()
    for relative in conformance.WP16_CONTROL_CENTER_EVIDENCE_PATHS:
        assert (conformance.ROOT / relative).read_bytes() == conformance._git_blob(
            conformance.WP16_ACCEPTANCE_COMMIT,
            relative,
        )
    control_scope = next(
        scope for scope in SCOPES
        if scope.scope_id == "simulation.control-plane-gui-live-conformance"
    )
    assert set(conformance.WP16_CONTROL_CENTER_EVIDENCE_PATHS) <= set(control_scope.evidence_paths)


def test_placeholder_detector_lexicon_is_not_an_implementation_placeholder(monkeypatch) -> None:
    marker_a = "TO" + "DO"
    marker_b = "FIX" + "ME"
    not_implemented = "NotImplemented" + "Error"
    forbidden = re.compile(
        rf"(?im)(?:\b{marker_a}\b|\b{marker_b}\b|{not_implemented}|"
        r"pytest\.(?:skip|xfail)|pytest\.mark\.(?:skip|xfail)|"
        r"unittest\.(?:skip|expectedFailure))"
    )
    capture_runner = conformance.ROOT / (
        "src/dotnet/ElbaWorld.ControlCenter/src/ElbaWorld.ControlCenter/"
        "Services/Diagnostics/PrincipalViewCaptureRunner.cs"
    )
    assert conformance._contains_forbidden_marker(capture_runner, forbidden) is False
    original_read = Path.read_text

    def append_real_placeholder(path: Path, *args, **kwargs) -> str:
        text = original_read(path, *args, **kwargs)
        return text + f"\n// {marker_a}: real implementation gap\n" if path.resolve() == capture_runner.resolve() else text

    monkeypatch.setattr(Path, "read_text", append_real_placeholder)
    assert conformance._contains_forbidden_marker(capture_runner, forbidden) is True


def test_generation_source_binding_uses_exact_commit_tree_and_commit_time() -> None:
    binding = conformance.generation_source_binding(require_clean=False)
    assert binding["commit"] == conformance._git("rev-parse", "HEAD")
    assert binding["tree"] == conformance._git("rev-parse", "HEAD^{tree}")
    assert binding["commit_time_utc"].endswith("Z")
    assert binding["relevant_pathspec"] == list(conformance.RELEVANT_SOURCE_PATHS)


def test_recorded_wp18_ref_rejects_any_noncanonical_ref() -> None:
    with pytest.raises(ConformanceError, match="only the immutable WP18 checkpoint"):
        conformance.verify_recorded_wp18_ref("HEAD")


def test_git_blob_uses_plumbing_without_worktree_path_dwim(monkeypatch) -> None:
    ref = "a" * 40
    relative = (
        "evidence/qualification-candidates/"
        "candidate-simulation-scheduler-composition-implementation-conformance-569234e0469e86a6.json"
    )
    observed: list[str] = []

    def fake_run(command, *, cwd, capture_output, check):
        observed.extend(command)
        assert cwd == conformance.ROOT
        assert capture_output is True
        assert check is False
        return SimpleNamespace(returncode=0, stdout=b"immutable-blob", stderr=b"")

    conformance._git_blob.cache_clear()
    monkeypatch.setattr(conformance.subprocess, "run", fake_run)
    try:
        assert conformance._git_blob(ref, relative) == b"immutable-blob"
    finally:
        conformance._git_blob.cache_clear()
    assert observed[-3:] == ["cat-file", "blob", f"{ref}:{relative}"]
    assert "show" not in observed


def test_recorded_wp18_index_recomputes_every_historical_entry(monkeypatch) -> None:
    payloads = {
        relative: (json.dumps({"path": relative, "status": "PASS"}, sort_keys=True) + "\n").encode("utf-8")
        for relative in conformance.WP18_EVIDENCE_REQUIRED_FIXED_PATHS
    }
    source_relative, target_relative = sorted(payloads)[:2]
    payloads[source_relative] = (json.dumps({
        "artifact_ref": {
            "artifact_path_hint": target_relative,
            "sha256": conformance._sha256_bytes(payloads[target_relative]),
        },
        "status": "PASS",
    }, sort_keys=True) + "\n").encode("utf-8")
    entries = [
        conformance._recorded_evidence_entry(relative, payload)
        for relative, payload in sorted(payloads.items(), key=lambda item: item[0].casefold())
    ]
    content_root = conformance._evidence_index_canonical_sha256([
        {"path": row["path"], "sha256": row["sha256"]}
        for row in entries
    ])
    document = {
        "authority_disclaimer": {
            "implementation_evidence_grants_activation": False,
            "implementation_evidence_grants_canon": False,
            "implementation_evidence_grants_official_execution": False,
            "implementation_evidence_grants_publication": False,
            "implementation_evidence_grants_qualification": False,
        },
        "completion_basis": {
            "candidate_artifact_count": 23,
            "fixed_artifact_paths": sorted(conformance.WP18_EVIDENCE_REQUIRED_FIXED_PATHS),
            "primary_profile_artifact_count": 5,
            "release_artifact_count": 0,
            "status": "EXACT_PHASE_COMPLETION_CONTRACT_SATISFIED",
        },
        "completion_phase": "WP18",
        "content_root_sha256": content_root,
        "entries": entries,
        "entry_count": len(entries),
        "preterminal_content_root_sha256": content_root,
        "schema": "ELBA-V3-EVIDENCE-INDEX-2",
        "status": "COMPLETE",
        "terminal_layer": {
            "included_paths": [],
            "status": "NO_TERMINAL_RELEASE_LAYER_IN_WP18",
        },
        "version": "2.0.0",
    }

    monkeypatch.setattr(conformance, "_git_blob", lambda commit, relative: payloads[relative])
    conformance._validate_recorded_wp18_evidence_index(document, "recorded-commit", ())
    document["entries"][0]["sha256"] = "0" * 64
    with pytest.raises(ConformanceError, match="entry is stale or inexact"):
        conformance._validate_recorded_wp18_evidence_index(document, "recorded-commit", ())

    malicious_payloads = dict(payloads)
    malicious_payloads[source_relative] = (json.dumps({
        "artifact_ref": {
            "artifact_path_hint": target_relative,
            "sha256": "0" * 64,
        },
        "status": "PASS",
    }, sort_keys=True) + "\n").encode("utf-8")
    malicious_entries = [
        conformance._recorded_evidence_entry(relative, payload)
        for relative, payload in sorted(malicious_payloads.items(), key=lambda item: item[0].casefold())
    ]
    malicious_root = conformance._evidence_index_canonical_sha256([
        {"path": row["path"], "sha256": row["sha256"]}
        for row in malicious_entries
    ])
    malicious_document = {
        **document,
        "content_root_sha256": malicious_root,
        "entries": malicious_entries,
        "preterminal_content_root_sha256": malicious_root,
    }
    monkeypatch.setattr(conformance, "_git_blob", lambda commit, relative: malicious_payloads[relative])
    with pytest.raises(ConformanceError, match="recorded evidence reference drift"):
        conformance._validate_recorded_wp18_evidence_index(malicious_document, "recorded-commit", ())


@pytest.mark.parametrize(
    ("relative", "field_path", "replacement", "error_fragment"),
    (
        (
            "evidence/conformance/control-plane-authority.json",
            ("independent_frontier_count",),
            7,
            "control-plane authority evidence",
        ),
        (
            "evidence/conformance/successor-tranche-admission.json",
            ("ehs_veto_effect",),
            "QUALIFICATION_GATE",
            "successor-tranche admission evidence",
        ),
        (
            "evidence/conformance/legacy-tranche-hash-projection.json",
            ("reusable_authority",),
            True,
            "legacy-tranche projection evidence",
        ),
        (
            "evidence/conformance/control-command-permission-matrix.json",
            ("matrix", 0, "default_decision"),
            "ALLOW",
            "control-command permission evidence",
        ),
        (
            "evidence/conformance/control-rejection-receipts.json",
            ("zero_domain_writes",),
            False,
            "rejection-receipt evidence",
        ),
    ),
)
def test_wp15_control_plane_semantic_drift_fails_closed_even_with_rebound_payload(
    monkeypatch,
    relative: str,
    field_path: tuple[str | int, ...],
    replacement,
    error_fragment: str,
) -> None:
    target = (conformance.ROOT / relative).resolve()
    original_read_text = Path.read_text

    def with_semantic_drift(path: Path, *args, **kwargs) -> str:
        text = original_read_text(path, *args, **kwargs)
        if path.resolve() != target:
            return text
        document = json.loads(text)
        cursor = document
        for field in field_path[:-1]:
            cursor = cursor[field]
        cursor[field_path[-1]] = replacement
        payload = dict(document)
        payload.pop("content_binding")
        document["content_binding"] = {
            "algorithm": "SHA-256/RFC8785",
            "payload_sha256": conformance.canonical_sha256(payload),
        }
        return json.dumps(document)

    monkeypatch.setattr(Path, "read_text", with_semantic_drift)
    with pytest.raises(ConformanceError, match=error_fragment):
        _validate_evidence_document(conformance.ROOT / relative)


def test_architecture_matrix_covers_meta_and_dec_001_through_017() -> None:
    validate_definitions()
    expected = {"META-ARCH-001"} | {f"DEC-ARCH-{index:03d}" for index in range(1, 18)}
    assert {record.record_id for record in ARCHITECTURE_RECORDS} == expected
    assert all(record.implementation_paths and record.test_ids and record.evidence_paths for record in ARCHITECTURE_RECORDS)


def test_section_22_mapping_is_exact_and_executable() -> None:
    assert len(REQUIRED_TESTS) == 51
    assert len({binding.canonical_id for binding in REQUIRED_TESTS}) == 51
    assert all(binding.selectors for binding in REQUIRED_TESTS)
    assert len(conformance.SUPPLEMENTAL_EXECUTION_SELECTORS) == 14
    assert "release" not in conformance.COMPLETE_IMPLEMENTATION_ROOTS
    assert "tests/python/release" not in conformance._all_test_paths()
    assert not any(
        selector.startswith("tests/python/release/")
        for selector in conformance.SUPPLEMENTAL_EXECUTION_SELECTORS
    )
    assert (
        "tests/python/conformance/test_architecture_conformance_runner.py::"
        "test_wp19_release_handoff_contract_binds_exact_roots_without_creating_release_files"
    ) in conformance.SUPPLEMENTAL_EXECUTION_SELECTORS


def test_five_primary_families_and_23_reconciled_named_scopes_are_exact() -> None:
    expected_counts = {
        "simulation": 3,
        "historical-world": 6,
        "causal-model": 5,
        "ehs": 4,
        "historiographical-product": 5,
    }
    assert set(FAMILY_TITLES) == set(expected_counts)
    assert {family: sum(scope.family_id == family for scope in SCOPES) for family in FAMILY_TITLES} == expected_counts
    assert len({scope.scope_id for scope in SCOPES}) == len(SCOPES) == 23


def test_authoritative_named_scope_sets_reconcile_as_strict_union_without_authority_inference() -> None:
    reconciliation = qualification_scope_reconciliation()
    final_spec = set(reconciliation["final_spec_named_scope_ids"])
    blueprint = set(reconciliation["blueprint_named_scope_ids"])
    observed = {scope.scope_id for scope in SCOPES}
    common_expected = {
        "simulation.runtime-kernel",
        "simulation.scheduler-composition-implementation-conformance",
        "simulation.control-plane-gui-live-conformance",
        "historical-world.global-causal-coverage",
        "historical-world.dynamic-resolution",
        "historical-world.entity-lifecycle-lineage",
        "historical-world.semantic-continuity",
        "historical-world.harm-preserving-retention",
        "causal-model.cross-model-composition",
        "causal-model.global-boundary-closure",
        "causal-model.uncertainty-sensitivity",
        "causal-model.resolution-dependent-causal-validity",
        "causal-model.branch-comparability",
        "ehs.evidence-integrity",
        "ehs.structural-independent-review",
        "ehs.agent-model-tool-assurance",
        "historiographical-product.claim-evidence-uncertainty-language",
        "historiographical-product.citation-rendering",
        "historiographical-product.independent-harm-review",
        "historiographical-product.revision-status",
        "historiographical-product.publication-canon-separation",
    }
    assert final_spec == common_expected | {"ehs.incident-suspend-correct-propagation"}
    assert blueprint == common_expected | {"historical-world.long-horizon-evolution"}
    assert reconciliation["final_spec_named_scope_count"] == len(final_spec) == 22
    assert reconciliation["blueprint_named_scope_count"] == len(blueprint) == 22
    assert reconciliation["final_spec_only_scope_ids"] == ["ehs.incident-suspend-correct-propagation"]
    assert reconciliation["blueprint_only_scope_ids"] == ["historical-world.long-horizon-evolution"]
    assert observed == final_spec | blueprint
    assert reconciliation["reconciled_scope_ids"] == sorted(observed)
    assert reconciliation["reconciled_scope_count"] == len(observed) == 23
    assert reconciliation["reconciliation_rule"] == "STRICT_UNION_NO_SCOPE_COLLAPSED_NO_NEW_PRIMARY_FAMILY"
    assert reconciliation["new_primary_family_created"] is False
    assert reconciliation["authority_inference"] == "NONE"
    assert reconciliation["final_spec_source"]["sha256"] == conformance.AUTHORITATIVE_SOURCE_HASHES[conformance.SPEC]
    assert reconciliation["blueprint_source"]["sha256"] == conformance.AUTHORITATIVE_SOURCE_HASHES[conformance.BLUEPRINT]


@pytest.mark.parametrize(
    ("source", "required_fragment", "error_fragment"),
    (
        (
            conformance.SPEC,
            "incident/suspend/correct propagation",
            "Final Specification qualification named-scope text is absent or changed",
        ),
        (
            conformance.BLUEPRINT,
            "semantic continuity, long-horizon and harm-preservation scopes",
            "Round-2 Blueprint qualification named-scope text is absent or changed",
        ),
    ),
)
def test_scope_reconciliation_fails_closed_if_either_authoritative_named_scope_surface_is_absent(
    monkeypatch,
    source: Path,
    required_fragment: str,
    error_fragment: str,
) -> None:
    original_read_text = Path.read_text

    def without_required_fragment(path: Path, *args, **kwargs) -> str:
        text = original_read_text(path, *args, **kwargs)
        if path.resolve() == source.resolve():
            assert required_fragment in text
            return text.replace(required_fragment, "REMOVED_BY_NEGATIVE_FIXTURE", 1)
        return text

    monkeypatch.setattr(Path, "read_text", without_required_fragment)
    with pytest.raises(ConformanceError, match=error_fragment):
        qualification_scope_reconciliation()


def test_profiles_are_candidate_only_and_nonexecution_failure_never_blocks_progression() -> None:
    manifest = build_subject_manifest()
    profiles = build_profiles(manifest)
    assert len(profiles) == 5
    assert all(profile["status"] == "CANDIDATE" for profile in profiles)
    assert {tuple(profile["primary_family"]) for profile in profiles} == {(title,) for title in FAMILY_TITLES.values()}
    for profile in profiles:
        identity_payload = {key: value for key, value in profile.items() if key != "profile_revision"}
        assert profile["profile_revision"] == conformance.canonical_sha256(identity_payload)
        is_simulation = profile["primary_family"] == ["Simulation Qualification"]
        blocking = [effect for effect in profile["failure_effects"] if effect["progression_blocking"]]
        if is_simulation:
            assert [effect["finding_class"] for effect in blocking] == ["EXECUTION_INVALID_TECHNICAL_INTEGRITY_OR_STATE_CORRUPTION"]
        else:
            assert blocking == []


def test_external_release_signing_gate_does_not_become_a_signed_or_deployment_claim() -> None:
    assert conformance.RELEASE_ACCEPTANCE_GATE == "BLOCKED_EXTERNAL_SIGNING_IDENTITY_AND_TOOL_REQUIRED"
    assert conformance.release_boundary_record() == {
        "a0_activation_gate": "A0_ACTIVATION_AUTHORIZED",
        "a0_activation_status": "NOT_AUTHORIZED_IN_CURRENT_ROUND",
        "activation_authorized": False,
        "deployment_ready": False,
        "external_authority_reconciliation": "EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED",
        "external_signing_identity_status": "NOT_AVAILABLE",
        "external_signing_tool_status": "NOT_AVAILABLE",
        "production_install_authorized": False,
        "production_pointer_switch_authorized": False,
        "release_acceptance": "BLOCKED_EXTERNAL_SIGNING_IDENTITY_AND_TOOL_REQUIRED",
        "signed_build_release_provenance_complete": False,
        "signed_release_candidate_available": False,
        "signing_implementation_status": "IMPLEMENTED",
    }
    assert conformance.release_acceptance_contract() == {
        "activation_requires_exact_a0": True,
        "deployment_ready_requires_signed_release_candidate": True,
        "engineering_completion_is_release_acceptance": False,
        "isolated_rehearsal_is_activation_authority": False,
        "production_install_requires_exact_a0": True,
        "production_pointer_switch_requires_exact_a0": True,
        "signed_build_release_provenance_required": True,
        "signing_pipeline_implementation_is_signed_provenance": False,
    }
    for scope in SCOPES:
        assert any(
            "No signed release, deployment readiness" in claim
            for claim in scope.claims_excluded
        )
    control_scope = next(
        scope
        for scope in SCOPES
        if scope.scope_id == "simulation.control-plane-gui-live-conformance"
    )
    assert "evidence/builds/control-center-build.json" in control_scope.evidence_paths
    assert "evidence/builds/control-center-install-rehearsal.json" in control_scope.evidence_paths
    assert conformance.WP19_RELEASE_OUTPUT_PATHS == {
        "activation_gate_matrix": "evidence/release/ELBA_WORLD_V3_ACTIVATION_GATE_MATRIX.json",
        "clean_build_receipt": "evidence/release/ELBA_WORLD_V3_CLEAN_BUILD_RECEIPT.json",
        "release_candidate_manifest": "evidence/release/ELBA_WORLD_V3_RELEASE_CANDIDATE_MANIFEST.json",
        "rollback_rehearsal": "evidence/release/ELBA_WORLD_V3_ROLLBACK_REHEARSAL.json",
        "sbom": "evidence/release/ELBA_WORLD_V3_SBOM.spdx.json",
    }


def test_wp19_release_handoff_contract_binds_exact_roots_without_creating_release_files(monkeypatch) -> None:
    fallback = "evidence/conformance/meta-authority-state-conformance.json"

    def available(path: str) -> str:
        return path if (conformance.ROOT / path).is_file() else fallback

    monkeypatch.setattr(
        conformance,
        "ARCHITECTURE_RECORDS",
        tuple(
            replace(record, evidence_paths=tuple(available(path) for path in record.evidence_paths))
            for record in ARCHITECTURE_RECORDS
        ),
    )
    monkeypatch.setattr(
        conformance,
        "SCOPES",
        tuple(
            replace(scope, evidence_paths=tuple(available(path) for path in scope.evidence_paths))
            for scope in SCOPES
        ),
    )
    implementation = conformance._complete_implementation_source_artifacts()
    python_tests = conformance._complete_python_test_source_artifacts()
    dotnet_tests = conformance._complete_dotnet_test_source_artifacts()
    architecture = {
        "complete_implementation_source": {
            "source_count": len(implementation),
            "source_root_sha256": conformance._artifact_set_root(implementation),
        },
        "complete_python_test_suite": {
            "source_count": len(python_tests),
            "source_root_sha256": conformance._artifact_set_root(python_tests),
        },
        "dotnet_test_suite": {
            "source_count": len(dotnet_tests),
            "source_root_sha256": conformance._artifact_set_root(dotnet_tests),
        },
    }
    subject_manifest = {"environment": conformance._environment_record()}
    release_output_presence_before = {
        path: (conformance.ROOT / path).exists()
        for path in conformance.WP19_RELEASE_OUTPUT_PATHS.values()
    }
    handoff = conformance.build_wp19_release_handoff(architecture, subject_manifest)
    conformance.validate_wp19_release_handoff(handoff, architecture, subject_manifest)
    assert handoff["release_acceptance_contract"] == conformance.release_acceptance_contract()
    assert {
        path: (conformance.ROOT / path).exists()
        for path in conformance.WP19_RELEASE_OUTPUT_PATHS.values()
    } == release_output_presence_before

    tampered = json.loads(json.dumps(handoff))
    tampered["binding_roots"]["contract_root"]["root_sha256"] = "0" * 64
    with pytest.raises(ConformanceError, match="root manifest is not exact"):
        conformance.validate_wp19_release_handoff(tampered, architecture, subject_manifest)

    for pointer, unauthorized_value in (
        (("external_gates", "signed_release_candidate_available"), True),
        (("external_gates", "deployment_ready"), True),
        (("external_gates", "activation_authorized"), True),
        (("external_gates", "production_install_authorized"), True),
        (("external_gates", "production_pointer_switch_authorized"), True),
        (("release_acceptance_contract", "engineering_completion_is_release_acceptance"), True),
        (("release_acceptance_contract", "signing_pipeline_implementation_is_signed_provenance"), True),
    ):
        tampered = json.loads(json.dumps(handoff))
        tampered[pointer[0]][pointer[1]] = unauthorized_value
        with pytest.raises(ConformanceError, match="schema, root set or external gates are inexact"):
            conformance.validate_wp19_release_handoff(tampered, architecture, subject_manifest)


def test_scope_specific_dependency_graph_has_no_candidate_inheritance() -> None:
    manifest = build_subject_manifest()
    minimal_candidates = []
    paths = []
    for index, scope in enumerate(SCOPES):
        subject = manifest["subjects"][index]
        subject_ref = {
            "object_id": subject["subject_id"],
            "sha256": subject["subject_sha256"],
        }
        environment_ref = {
            "object_id": manifest["environment"]["environment_id"],
            "sha256": manifest["environment"]["identity_sha256"],
        }
        minimal_candidates.append({
            "candidate_id": f"urn:test:candidate:{scope.scope_id}",
            "scope": {"family_id": scope.family_id, "scope_id": scope.scope_id},
            "subject_ref": subject_ref,
            "environment_ref": environment_ref,
            "profile_ref": {
                "object_id": f"urn:test:profile:{scope.family_id}",
                "sha256": "4" * 64,
            },
            "authority_ref": {
                "object_id": "urn:test:authority:external-unresolved",
                "sha256": "5" * 64,
            },
            "intended_use": {
                "candidate_only": True,
                "description": scope.intended_use,
            },
            "dependency_refs": [],
        })
        paths.append(f"candidate-{index}.json")
    graph = build_invalidation_graph(minimal_candidates, paths, manifest)
    assert graph["non_transitive"] is True
    assert graph["requalification_performed"] is False
    environment_edges = [
        edge for edge in graph["reverse_dependency_edges"]
        if edge["changed_object_id"] == manifest["environment"]["environment_id"]
    ]
    assert len(environment_edges) == 1
    assert len(environment_edges[0]["affected_candidate_ids"]) == 23
    first_subject = manifest["subjects"][0]
    subject_edges = [
        edge for edge in graph["reverse_dependency_edges"]
        if edge["changed_object_id"] == first_subject["subject_id"]
    ]
    assert len(subject_edges) == 1
    assert subject_edges[0]["affected_candidate_ids"] == ["urn:test:candidate:simulation.runtime-kernel"]
    simulation_profile_edges = [
        edge for edge in graph["reverse_dependency_edges"]
        if edge["changed_object_id"] == "urn:test:profile:simulation"
    ]
    assert len(simulation_profile_edges) == 1
    assert len(simulation_profile_edges[0]["affected_candidate_ids"]) == 3
    local_intended_use_edges = [
        edge for edge in graph["reverse_dependency_edges"]
        if edge["changed_object_id"] == "urn:elba:v3:qualification-binding:simulation.runtime-kernel:intended_use"
    ]
    assert len(local_intended_use_edges) == 1
    assert local_intended_use_edges[0]["affected_candidate_ids"] == ["urn:test:candidate:simulation.runtime-kernel"]
    assert all(
        "qualification-candidate" not in edge["changed_object_id"]
        for edge in graph["reverse_dependency_edges"]
    )


def test_four_dotnet_harnesses_require_exact_completion_markers(monkeypatch) -> None:
    monkeypatch.setattr(conformance.shutil, "which", lambda executable: "dotnet.exe")
    outputs = iter(
        SimpleNamespace(returncode=0, stdout=f"PASS: substantive assertion\n{marker}\n", stderr="")
        for _, marker in conformance.DOTNET_HARNESS_LEDGER
    )
    monkeypatch.setattr(conformance.subprocess, "run", lambda *args, **kwargs: next(outputs))
    result = run_dotnet_tests()
    assert result.status == "PASS"
    assert result.harnesses_passed == 4
    assert result.harnesses_failed == 0
    assert result.assertions_passed == 4
    assert result.completion_markers == tuple(marker for _, marker in conformance.DOTNET_HARNESS_LEDGER)

    missing_marker = SimpleNamespace(returncode=0, stdout="PASS: assertion only\n", stderr="")
    monkeypatch.setattr(conformance.subprocess, "run", lambda *args, **kwargs: missing_marker)
    with pytest.raises(ConformanceError, match="omitted its exact completion marker"):
        run_dotnet_tests()


def test_pytest_execution_binding_requires_exact_module_and_test_identity(monkeypatch, tmp_path) -> None:
    junit = tmp_path / "junit.xml"
    junit.write_text(
        """<?xml version="1.0" encoding="utf-8"?>
<testsuites><testsuite errors="0" failures="0" skipped="0" tests="1">
<testcase classname="tests.python.wrong_module" name="test_baseline_hash_binding" />
</testsuite></testsuites>
""",
        encoding="utf-8",
    )
    monkeypatch.setattr(conformance.tempfile, "mkdtemp", lambda **kwargs: str(tmp_path))
    monkeypatch.setattr(
        conformance.subprocess,
        "run",
        lambda *args, **kwargs: SimpleNamespace(returncode=0, stdout="", stderr=""),
    )
    monkeypatch.setattr(
        conformance,
        "REQUIRED_TESTS",
        (
            conformance.TestBinding(
                "test_baseline_hash_binding",
                (
                    "tests/python/conformance/test_required_named_conformance.py::test_baseline_hash_binding",
                ),
            ),
        ),
    )
    monkeypatch.setattr(conformance, "SUPPLEMENTAL_EXECUTION_SELECTORS", ())
    with pytest.raises(ConformanceError, match="mapped pytest selectors were not executed"):
        conformance.run_mapped_tests()


def test_pytest_execution_binding_accepts_exact_unittest_class_identity(monkeypatch, tmp_path) -> None:
    junit = tmp_path / "junit.xml"
    junit.write_text(
        """<?xml version="1.0" encoding="utf-8"?>
<testsuites><testsuite errors="0" failures="0" skipped="0" tests="1">
<testcase classname="tests.python.integration.test_control_plane_end_to_end.ControlPlaneEndToEndTests" name="test_control_api_idempotency_and_stale_revision" />
</testsuite></testsuites>
""",
        encoding="utf-8",
    )
    monkeypatch.setattr(conformance.tempfile, "mkdtemp", lambda **kwargs: str(tmp_path))
    monkeypatch.setattr(
        conformance.subprocess,
        "run",
        lambda *args, **kwargs: SimpleNamespace(returncode=0, stdout="", stderr=""),
    )
    monkeypatch.setattr(
        conformance,
        "REQUIRED_TESTS",
        (
            conformance.TestBinding(
                "test_control_api_idempotency_and_stale_revision",
                (
                    "tests/python/integration/test_control_plane_end_to_end.py::"
                    "test_control_api_idempotency_and_stale_revision",
                ),
            ),
        ),
    )
    monkeypatch.setattr(conformance, "SUPPLEMENTAL_EXECUTION_SELECTORS", ())
    result = conformance.run_mapped_tests()
    assert result.status == "PASS"
    assert result.passed == 1
    assert result.skipped == 0


def test_candidate_environment_binds_all_locks_and_python_base_runtime() -> None:
    manifest = build_subject_manifest()
    environment_paths = {item["path"] for item in manifest["environment"]["artifacts"]}
    assert {
        "uv.lock",
        "pyproject.toml",
        "global.json",
        "Directory.Packages.props",
        "Directory.Build.props",
        "toolchain/python-executable",
        "toolchain/python-base-executable",
        "toolchain/dotnet-executable",
    } <= environment_paths
    assert manifest["environment"]["platform_boundary"] == "WINDOWS_X64_ROUND2_LOCKED_BUILD"


def test_in_memory_candidate_generation_is_schema_valid_and_deterministic(monkeypatch) -> None:
    fallback = "evidence/conformance/meta-authority-state-conformance.json"

    def available(path: str) -> str:
        return path if (conformance.ROOT / path).is_file() else fallback

    monkeypatch.setattr(
        conformance,
        "ARCHITECTURE_RECORDS",
        tuple(replace(record, evidence_paths=tuple(available(path) for path in record.evidence_paths)) for record in ARCHITECTURE_RECORDS),
    )
    monkeypatch.setattr(
        conformance,
        "SCOPES",
        tuple(replace(scope, evidence_paths=tuple(available(path) for path in scope.evidence_paths)) for scope in SCOPES),
    )
    tag_chain = tuple(
        {"commit": str(index) * 40, "tag": tag, "tag_type": "annotated", "work_package": work_package}
        for index, (work_package, tag, _) in enumerate(conformance.WP_TAG_LEDGER, start=1)
    )
    test_run = ConformanceTestRun("PASS", 51, 0, 0, 0, ("tests/python/conformance",), "synthetic-unit-binding")
    dotnet_test_run = DotnetTestRun(
        "PASS",
        4,
        0,
        4,
        tuple(project for project, _ in conformance.DOTNET_HARNESS_LEDGER),
        tuple(marker for _, marker in conformance.DOTNET_HARNESS_LEDGER),
        "synthetic-dotnet-binding",
    )
    generation_source = {
        **conformance.generation_source_binding(require_clean=False),
        "relevant_worktree_clean": True,
    }
    first = build_outputs(tag_chain, test_run, dotnet_test_run, generation_source)
    second = build_outputs(tag_chain, test_run, dotnet_test_run, generation_source)
    assert first == second
    assert len(first) == 33
    architecture = json.loads(first[conformance.CONFORMANCE_PATH])
    assert architecture["complete_implementation_source"]["source_count"] > 0
    assert len(architecture["complete_implementation_source"]["source_root_sha256"]) == 64
    assert all(
        ".egg-info" not in item["path"].casefold()
        for item in architecture["complete_implementation_source"]["artifacts"]
    )
    gate = architecture["authority_gate"]
    assert gate["q1_qualification_granted"] == "NOT_AUTHORIZED_IN_CURRENT_ROUND"
    assert gate["external_authority_reconciliation"] == "EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED"
    assert gate["qualification_performed"] is False
    assert gate["signed_qualification_envelope_issued"] is False
    assert gate["release_acceptance"] == "BLOCKED_EXTERNAL_SIGNING_IDENTITY_AND_TOOL_REQUIRED"
    assert gate["signed_release_candidate_available"] is False
    assert gate["deployment_ready"] is False
    assert architecture["release_boundary"] == {
        "a0_activation_gate": "A0_ACTIVATION_AUTHORIZED",
        "a0_activation_status": "NOT_AUTHORIZED_IN_CURRENT_ROUND",
        "activation_authorized": False,
        "deployment_ready": False,
        "external_authority_reconciliation": "EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED",
        "external_signing_identity_status": "NOT_AVAILABLE",
        "external_signing_tool_status": "NOT_AVAILABLE",
        "production_install_authorized": False,
        "production_pointer_switch_authorized": False,
        "release_acceptance": "BLOCKED_EXTERNAL_SIGNING_IDENTITY_AND_TOOL_REQUIRED",
        "signed_build_release_provenance_complete": False,
        "signed_release_candidate_available": False,
        "signing_implementation_status": "IMPLEMENTED",
    }
    reconciliation = architecture["qualification_scope_reconciliation"]
    assert reconciliation["reconciled_scope_count"] == 23
    assert reconciliation["authority_inference"] == "NONE"
    index = json.loads(first[conformance.QUALIFICATION_INDEX_PATH])
    assert index["status"] == "Q0_QUALIFICATION_READY_CANDIDATE_ONLY"
    assert index["candidate_only"] is True
    assert index["external_authority_reconciliation"] == "EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED"
    assert index["qualification_authority_inference"] == "NONE"
    assert index["qualification_performed"] is False
    assert index["requalification_performed"] is False
    assert index["release_acceptance"] == "BLOCKED_EXTERNAL_SIGNING_IDENTITY_AND_TOOL_REQUIRED"
    assert index["signed_release_candidate_available"] is False
    assert index["deployment_ready"] is False
    release_handoff = index["wp19_release_handoff"]
    assert release_handoff["schema"] == "ELBA-V3-WP18-TO-WP19-RELEASE-HANDOFF-1"
    assert release_handoff["handoff_status"] == "WP19_INPUT_CONTRACT_READY_RELEASE_BLOCKED_EXTERNAL_SIGNER_AND_A0"
    assert release_handoff["external_gates"] == conformance.release_boundary_record()
    assert release_handoff["release_acceptance_contract"] == conformance.release_acceptance_contract()
    assert set(release_handoff["binding_roots"]) == {
        "configuration_root",
        "contract_root",
        "dependency_root",
        "dotnet_test_root",
        "environment_root",
        "gui_root",
        "migration_root",
        "model_root",
        "python_test_root",
        "source_root",
        "validated_input_evidence_root",
    }
    for binding in release_handoff["binding_roots"].values():
        assert binding["artifact_count"] > 0
        assert len(binding["root_sha256"]) == 64
    assert {
        name: item["path"]
        for name, item in release_handoff["expected_wp19_outputs"].items()
    } == dict(conformance.WP19_RELEASE_OUTPUT_PATHS)
    assert all(
        item["status"] == "EXPECTED_WP19_OUTPUT_NOT_CREATED_BY_WP18"
        and item["creation_authority"] == "WP19_ONLY"
        for item in release_handoff["expected_wp19_outputs"].values()
    )
    assert len(index["primary_profiles"]) == 5
    assert len(index["candidates"]) == 23
    assert index["qualification_scope_reconciliation"] == reconciliation
    invalidation = json.loads(first[conformance.INVALIDATION_GRAPH_PATH])
    changed_object_ids = {item["changed_object_id"] for item in invalidation["reverse_dependency_edges"]}
    assert "urn:elba:v3:qualification-binding:simulation.runtime-kernel:assessor" in changed_object_ids
    assert "urn:elba:v3:qualification-binding:simulation.runtime-kernel:known_limitations" in changed_object_ids
    assert "urn:elba:v3:qualification-binding:simulation.runtime-kernel:issued_at" in changed_object_ids
    reproducibility = json.loads(first[conformance.REPRODUCIBILITY_PATH])
    assert reproducibility["explicit_horizons_years"] == [10, 50, 101]
    assert set(reproducibility["long_horizon_dimension_coverage"]) == {
        "archives",
        "entity_ecology",
        "formation",
        "migrations",
        "process_persistence",
        "resolution",
        "semantic_change",
        "split_merge_dissolution",
        "stale_products",
        "succession",
    }
    assert {
        selector
        for selectors in reproducibility["long_horizon_dimension_coverage"].values()
        for selector in selectors
    } <= set(reproducibility["long_horizon_test_refs"])
    expected_test_source_count = len({
        path.resolve()
        for relative in conformance._all_test_paths()
        for path in (conformance.ROOT / relative).rglob("*.py")
        if path.is_file() and "__pycache__" not in path.parts
    })
    assert len(reproducibility["complete_python_test_source_artifacts"]) == expected_test_source_count
    assert expected_test_source_count >= len(REQUIRED_TESTS)
    assert len(reproducibility["complete_python_test_source_root_sha256"]) == 64
    assert reproducibility["complete_implementation_source_root_sha256"] == architecture["complete_implementation_source"]["source_root_sha256"]
    assert reproducibility["wp19_release_handoff_sha256"] == conformance.canonical_sha256(release_handoff)
    assert len(reproducibility["dotnet_test_source_root_sha256"]) == 64
    assert reproducibility["dotnet_test_execution"]["harnesses_passed"] == 4
    assert all(len(item["sha256"]) == 64 for item in reproducibility["test_source_artifacts"])
    for item in index["candidates"]:
        assert item["status"] == "CANDIDATE"
        candidate = json.loads(first[item["artifact"]["path"]])
        assert candidate["status"] == "CANDIDATE"
        assert candidate["intended_use"]["official_use_authorized"] is False
        scope_refs = [
            ref for ref in candidate["dependency_refs"]
            if ref["object_id"].startswith("urn:elba:v3:evidence:wp18:scope-conformance:")
        ]
        assert len(scope_refs) == 1
        assert scope_refs[0]["object_id"].endswith(candidate["scope"]["scope_id"])
        assert scope_refs[0]["selector"].startswith("/scope_conformance/")
        assert all(
            ref["object_id"] != "urn:elba:v3:evidence:wp18:architecture-conformance"
            for ref in candidate["dependency_refs"] + candidate["evidence_refs"]
        )
        assert any(
            "No signed release, deployment readiness" in claim
            for claim in candidate["claims_excluded"]
        )
        if candidate["scope"]["scope_id"] == "simulation.control-plane-gui-live-conformance":
            assert any(
                "no external signing identity/tool is available" in limitation
                for limitation in candidate["known_limitations"]
            )
            assert [
                ref["object_id"]
                for ref in candidate["dependency_refs"]
                if ref["object_id"] == "urn:elba:v3:release-boundary:external-signing-and-activation:unresolved"
            ] == ["urn:elba:v3:release-boundary:external-signing-and-activation:unresolved"]
        else:
            assert all(
                ref["object_id"] != "urn:elba:v3:release-boundary:external-signing-and-activation:unresolved"
                for ref in candidate["dependency_refs"]
            )
        reconciliation_assumption = next(
            assumption
            for assumption in candidate["assumptions"]
            if assumption["assumption_id"] == "round1-authority-named-scope-reconciliation"
        )
        assert reconciliation_assumption["reconciled_scope_count"] == 23
        assert reconciliation_assumption["authority_inference"] == "NONE"
        authority_source_ids = [
            ref["object_id"]
            for ref in candidate["acceptance_criteria"][0]["authority_source_refs"]
        ]
        if candidate["scope"]["scope_id"] == "historical-world.long-horizon-evolution":
            assert authority_source_ids == ["urn:elba:v3:specification:round2-implementation-blueprint:v1"]
        elif candidate["scope"]["scope_id"] == "ehs.incident-suspend-correct-propagation":
            assert authority_source_ids == ["urn:elba:v3:specification:final-engineering:v1"]
        else:
            assert authority_source_ids == [
                "urn:elba:v3:specification:final-engineering:v1",
                "urn:elba:v3:specification:round2-implementation-blueprint:v1",
            ]
        assert candidate["requalification_triggers"][0]["trigger_condition"]["any_exact_binding_changed"] == list(
            conformance.CANDIDATE_EXACT_BINDING_DIMENSIONS
        )
        identity_payload = {
            key: value
            for key, value in candidate.items()
            if key not in {"candidate_id", "revision_id"}
        }
        assert candidate["revision_id"] == conformance.canonical_sha256(identity_payload)
        assert candidate["candidate_id"].endswith(candidate["revision_id"])
