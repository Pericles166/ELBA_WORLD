from __future__ import annotations

import json
import base64
import copy
import io
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[3]
TOOLS = ROOT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import release_candidate as release  # noqa: E402
import generate_evidence_index as indexer  # noqa: E402
import verify_release_candidate as release_verifier  # noqa: E402


def _row(path: str, marker: str) -> dict[str, object]:
    payload = marker.encode("utf-8")
    return {
        "git_blob": release.sha256_bytes(payload)[:40],
        "path": path,
        "sha256": release.sha256_bytes(payload),
        "size": len(payload),
    }


def _surface_rows() -> list[dict[str, object]]:
    return [
        _row("pyproject.toml", "config-dependency"),
        _row("uv.lock", "dependency"),
        _row("contracts/v3/schema_catalog.json", "contract-model"),
        _row("src/python/elba_world_runtime/resources/global_world_v1/world.json", "model"),
        _row("src/dotnet/ElbaWorld.ControlCenter/App.cs", "gui"),
        _row("packaging/windows/build_installer.ps1", "gui-packaging"),
        _row("migrations/plans/migration.json", "migration"),
        _row("tools/rehearse_migration.py", "migration-tool"),
        _row("tests/python/release/test_release_candidate_contract.py", "test"),
        _row("release/procedures/ROLLBACK.md", "procedure"),
        _row("release/registers/ELBA_WORLD_V3_CLAIM_REGISTER.json", "register"),
    ]


def _wheel_bytes(*, module_payload: bytes = b"VALUE = 1\n", stale_record: bool = False) -> bytes:
    dist = "elba_world_v3-3.0.0.dist-info"
    members = {
        "elba_world_runtime/__init__.py": module_payload,
        f"{dist}/METADATA": b"Metadata-Version: 2.1\nName: elba-world-v3\nVersion: 3.0.0\n",
        f"{dist}/WHEEL": b"Wheel-Version: 1.0\nGenerator: test\nRoot-Is-Purelib: true\nTag: py3-none-any\n",
    }
    rows = []
    for name, payload in sorted(members.items()):
        hashed_payload = b"VALUE = 1\n" if stale_record and name.endswith("__init__.py") else payload
        digest = base64.urlsafe_b64encode(bytes.fromhex(release.sha256_bytes(hashed_payload))).decode().rstrip("=")
        rows.append(f"{name},sha256={digest},{len(hashed_payload)}")
    record_name = f"{dist}/RECORD"
    rows.append(f"{record_name},,")
    members[record_name] = ("\n".join(rows) + "\n").encode()
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        for name, payload in sorted(members.items()):
            archive.writestr(name, payload)
    return output.getvalue()


def test_one_byte_mutation_matrix_rejects_every_bound_category() -> None:
    payloads = {
        "configuration": b"configuration",
        "contract": b"contract",
        "dependency": b"dependency",
        "gui_package": b"gui-package",
        "model": b"model",
        "source": b"source",
    }
    results = release.one_byte_mutation_matrix(payloads)
    assert [item["category"] for item in results] == sorted(payloads)
    assert all(item["detection"] == "PASS_REJECTED_HASH_MISMATCH" for item in results)
    assert all(item["expected_sha256"] != item["mutated_sha256"] for item in results)


def test_source_surfaces_bind_all_release_dimensions() -> None:
    surfaces = release.source_surfaces(_surface_rows())
    assert set(surfaces) == {
        "complete_source",
        "configuration",
        "contracts",
        "dependencies",
        "dependencies_handoff",
        "gui",
        "migration",
        "migration_handoff",
        "models",
        "procedures_and_registers",
        "tests",
    }
    assert all(item["artifact_count"] > 0 for item in surfaces.values())
    original = surfaces["complete_source"]["root_sha256"]
    changed = _surface_rows()
    changed[0] = {**changed[0], "sha256": "f" * 64}
    assert release.source_surfaces(changed)["complete_source"]["root_sha256"] != original


def test_one_byte_surface_mutation_changes_every_release_root(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    rows = _surface_rows()
    payload_by_blob: dict[str, bytes] = {}
    for row in rows:
        path = tmp_path / str(row["path"])
        path.parent.mkdir(parents=True, exist_ok=True)
        marker = {
            "pyproject.toml": "config-dependency",
            "uv.lock": "dependency",
            "contracts/v3/schema_catalog.json": "contract-model",
            "src/python/elba_world_runtime/resources/global_world_v1/world.json": "model",
            "src/dotnet/ElbaWorld.ControlCenter/App.cs": "gui",
            "packaging/windows/build_installer.ps1": "gui-packaging",
            "migrations/plans/migration.json": "migration",
            "tools/rehearse_migration.py": "migration-tool",
            "tests/python/release/test_release_candidate_contract.py": "test",
            "release/procedures/ROLLBACK.md": "procedure",
            "release/registers/ELBA_WORLD_V3_CLAIM_REGISTER.json": "register",
        }[str(row["path"])]
        path.write_text(marker, encoding="utf-8")
        payload_by_blob[str(row["git_blob"])] = marker.encode("utf-8")
    candidate = tmp_path / "runtime/scratch/candidate.zip"
    candidate.parent.mkdir(parents=True)
    candidate.write_bytes(b"candidate")
    control = {
        "candidate": {
            "path": "runtime/scratch/candidate.zip",
            "sha256": release.sha256_file(candidate),
        },
        "_candidate_payload_bytes": candidate.read_bytes(),
    }
    original_git = release._git

    def fake_git(root: Path, *args: str, binary: bool = False) -> bytes | str:
        if args[:2] == ("cat-file", "blob"):
            return payload_by_blob[args[2]]
        return original_git(root, *args, binary=binary)

    monkeypatch.setattr(release, "_git", fake_git)
    surfaces = release.source_surfaces(rows)
    release.verify_release_admission_inputs(surfaces, control)
    results = release.one_byte_surface_mutation_matrix(
        tmp_path,
        surfaces,
        control,
    )
    assert {item["category"] for item in results} == {
        "configuration",
        "contract",
        "dependency",
        "gui_package",
        "model",
        "source",
    }
    assert all(
        item["detection"] == "PASS_ADMISSION_VERIFIER_REJECTED_ONE_BYTE_MUTATION"
        and "release admission" in item["verifier_error"]
        for item in results
    )


def test_wp18_historical_checkout_projection_is_explicit_and_fail_closed() -> None:
    committed = b"first\nsecond\n"
    recorded = committed.replace(b"\n", b"\r\n")
    record = {
        "bytes": len(recorded),
        "path": "uv.lock",
        "sha256": release.sha256_bytes(recorded),
    }
    assert (
        release._validate_recorded_checkout_projection(record, committed, "fixture")
        == "GIT_TEXT_CRLF_CHECKOUT_PROJECTION"
    )
    exact = {**record, "bytes": len(committed), "sha256": release.sha256_bytes(committed)}
    assert (
        release._validate_recorded_checkout_projection(exact, committed, "fixture")
        == "EXACT_GIT_BLOB_BYTES"
    )
    with pytest.raises(release.ReleaseError):
        release._validate_recorded_checkout_projection(
            {**record, "sha256": "0" * 64}, committed, "fixture"
        )
    with pytest.raises(release.ReleaseError, match="allowed historical checkout projection"):
        release._validate_recorded_checkout_projection(
            {**record, "path": "contracts/v3/binary.dat"}, committed, "fixture"
        )


def test_layered_evidence_projection_has_no_self_hash_cycle(tmp_path: Path) -> None:
    evidence = tmp_path / "evidence"
    evidence.mkdir()
    base = {"schema": "BASE", "status": "PASS", "official": False}
    (evidence / "base.json").write_bytes(release.pretty_json_bytes(base))
    (evidence / "EVIDENCE_INDEX.json").write_text("ignored", encoding="utf-8")
    virtual = {
        "evidence/release/COMPONENT.json": release.pretty_json_bytes({"status": "PASS"}),
        release.RELEASE_OUTPUTS["release_candidate_manifest"]: release.pretty_json_bytes(
            {"status": "CANDIDATE"}
        ),
    }
    projection = release.evidence_projection(tmp_path, virtual)
    projected_paths = {item["path"] for item in projection["artifact_manifest"]}
    assert projected_paths == {"evidence/base.json", "evidence/release/COMPONENT.json"}
    final_index = release.expected_final_evidence_index(tmp_path, virtual)
    final_paths = {item["path"] for item in final_index["entries"]}
    assert release.RELEASE_OUTPUTS["release_candidate_manifest"] in final_paths
    assert "evidence/EVIDENCE_INDEX.json" not in final_paths


def test_wp19_index_projection_is_byte_contract_compatible(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    evidence = tmp_path / "evidence"
    release_root = evidence / "release"
    release_root.mkdir(parents=True)
    (evidence / "base.bin").write_bytes(b"base")
    component_path = "evidence/release/COMPONENT.json"
    component_bytes = release.pretty_json_bytes({"schema": "COMPONENT", "status": "PASS"})
    projection = release.evidence_projection(tmp_path, {component_path: component_bytes})
    manifest = {
        "schema": "RELEASE",
        "status": "CANDIDATE",
        "evidence_preterminal_content_root_sha256": projection["root_sha256"],
    }
    (tmp_path / component_path).write_bytes(component_bytes)
    manifest_path = tmp_path / release.RELEASE_OUTPUTS["release_candidate_manifest"]
    manifest_path.write_bytes(release.pretty_json_bytes(manifest))
    monkeypatch.setattr(indexer, "ROOT", tmp_path)
    monkeypatch.setattr(indexer, "EVIDENCE_ROOT", evidence)
    monkeypatch.setattr(indexer, "INDEX", evidence / "EVIDENCE_INDEX.json")
    monkeypatch.setattr(indexer, "WP19_RELEASE_MANIFEST", manifest_path)
    monkeypatch.setattr(
        indexer,
        "_validate_phase_completion",
        lambda phase, paths: {
            "candidate_artifact_count": 23,
            "fixed_artifact_paths": sorted(release.WP18_REQUIRED_FIXED_PATHS),
            "primary_profile_artifact_count": 5,
            "release_artifact_count": 2,
            "status": "EXACT_PHASE_COMPLETION_CONTRACT_SATISFIED",
        },
    )
    assert release.expected_final_evidence_index(tmp_path) == indexer.build("WP19")


def test_clean_build_receipt_requires_two_distinct_equal_runs(tmp_path: Path) -> None:
    receipt_path = tmp_path / "runtime" / "scratch" / "clean.json"
    receipt_path.parent.mkdir(parents=True)
    source = {"commit": "a" * 40, "tree": "b" * 40}
    selected_root = tmp_path / "runtime/scratch/selected"
    selected_root.mkdir()
    selected_names = {
        "candidate": "candidate.zip",
        "clean_checkout_snapshot": "snapshot.json",
        "control_center_build_receipt": "build.json",
        "control_center_rehearsal_receipt": "rehearsal.json",
        "installer_security_result": "security.json",
        "migration_dry_run_input": "migration.json",
        "python_wheel": "elba_world_v3-3.0.0-py3-none-any.whl",
    }
    for filename in selected_names.values():
        (selected_root / filename).write_bytes(filename.encode("utf-8"))
    snapshot_projection = {"fixture": "clean-clone"}
    snapshot_document = {
        "schema": "ELBA-V3-WP19-CLEAN-CHECKOUT-SNAPSHOT-1",
        "status": "PASS_REHYDRATED_CANDIDATE",
        "snapshot": snapshot_projection,
        "snapshot_sha256": release.canonical_sha256(snapshot_projection),
        "official": False,
        "authority_effect": "NONE",
    }
    (selected_root / "snapshot.json").write_bytes(release.pretty_json_bytes(snapshot_document))
    candidate_sha256 = release.sha256_file(selected_root / "candidate.zip")
    run = {
        "status": "PASS",
        "source_commit": source["commit"],
        "source_tree": source["tree"],
        "git_clean_before_build": True,
        "protected_before_after_equal": True,
        "test_status": "PASS",
        "snapshot_sha256": snapshot_document["snapshot_sha256"],
        "snapshot_file_sha256": release.sha256_file(selected_root / "snapshot.json"),
        "candidate_sha256": candidate_sha256,
        "wheel_sha256": release.sha256_file(
            selected_root / "elba_world_v3-3.0.0-py3-none-any.whl"
        ),
        "rollback_sha256": "d" * 64,
    }
    document = {
        "schema": "ELBA-V3-WP19-CLEAN-BUILD-INPUT-2",
        "status": "PASS_TWO_CLEAN_CHECKOUT_BUILD_PRODUCTS_REPRODUCED",
        "source_commit": source["commit"],
        "source_tree": source["tree"],
        "wp18_predecessor_commit": "e" * 40,
        "wp18_predecessor_tag": release.WP18_TAG,
        "snapshot_reproduction_equal": True,
        "candidate_reproduction_equal": True,
        "wheel_reproduction_equal": True,
        "rollback_reproduction_equal": True,
        "protected_roots_unchanged": True,
        "all_tests_passed": True,
        "rehydration_toolchain": {
            "dotnet_executable_sha256": "1" * 64,
            "python_executable_sha256": "2" * 64,
            "uv_executable_sha256": "3" * 64,
            "uv_version": "uv 1.0.0",
        },
        "runs": [
            {**run, "run_id": "clean-clone-a"},
            {**run, "run_id": "clean-clone-b"},
        ],
        "selected_release_inputs": {
            name: f"runtime/scratch/selected/{filename}"
            for name, filename in selected_names.items()
        },
        "official": False,
        "production_installation": False,
        "authority_effect": "NONE",
    }
    receipt_path.write_bytes(release.pretty_json_bytes(document))
    subject = {"source": source, "predecessor": {"commit": "e" * 40}}
    validated = release.validate_clean_build_input(receipt_path, tmp_path, subject)
    assert validated["authority_effect"] == "NONE"
    document["activation_authorized"] = True
    receipt_path.write_bytes(release.pretty_json_bytes(document))
    with pytest.raises(release.ReleaseError):
        release.validate_clean_build_input(receipt_path, tmp_path, subject)
    del document["activation_authorized"]
    document["release_manifest_reproduction_equal"] = True
    receipt_path.write_bytes(release.pretty_json_bytes(document))
    with pytest.raises(release.ReleaseError, match="cannot predict"):
        release.validate_clean_build_input(receipt_path, tmp_path, subject)
    del document["release_manifest_reproduction_equal"]
    document["runs"][1]["candidate_sha256"] = "f" * 64
    receipt_path.write_bytes(release.pretty_json_bytes(document))
    with pytest.raises(release.ReleaseError):
        release.validate_clean_build_input(receipt_path, tmp_path, subject)


def test_stable_release_verifier_recovers_exact_frozen_inputs(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    release_manifest = tmp_path / "release.json"
    clean_receipt = tmp_path / "clean.json"
    source_commit = "a" * 40
    selected = {
        "control_center_build_receipt": {"path": "runtime/scratch/selected/build.json"},
        "control_center_rehearsal_receipt": {
            "path": "runtime/scratch/selected/rehearsal.json"
        },
        "installer_security_result": {"path": "runtime/scratch/selected/security.json"},
        "migration_dry_run_input": {"path": "runtime/scratch/selected/migration.json"},
        "python_wheel": {"path": "runtime/scratch/selected/package.whl"},
    }
    release_manifest.write_bytes(
        release.pretty_json_bytes(
            {
                "schema": "ELBA-V3-WP19-RELEASE-CANDIDATE-MANIFEST-1",
                "subject": {"source": {"commit": source_commit}},
            }
        )
    )
    clean_receipt.write_bytes(
        release.pretty_json_bytes(
            {
                "schema": "ELBA-V3-WP19-CLEAN-BUILD-RECEIPT-2",
                "clean_checkout_verification": {
                    "selected_release_inputs": selected,
                    "input_receipt": {"path": "runtime/scratch/clean.json"},
                },
            }
        )
    )
    monkeypatch.setattr(release_verifier, "RELEASE_MANIFEST", release_manifest)
    monkeypatch.setattr(release_verifier, "CLEAN_RECEIPT", clean_receipt)
    reproduction = Path("runtime/scratch/reproduction.json")
    arguments = release_verifier.verification_arguments(
        release_reproduction_input=reproduction,
        require_final_tag=True,
    )
    assert arguments[:3] == ["--check", "--source-commit", source_commit]
    assert arguments[-1] == "--require-final-tag"
    assert "runtime/scratch/clean.json" in arguments
    assert str(reproduction) in arguments


def _full_release_payloads(marker: str = "base") -> dict[str, bytes]:
    payloads = {
        path: release.pretty_json_bytes(
            {"schema": "FIXTURE", "status": "PASS", "marker": marker, "path": path}
        )
        for path in release.RELEASE_OUTPUTS.values()
    }
    payloads[release.RELEASE_OUTPUTS["release_candidate_manifest"]] = (
        release.pretty_json_bytes(
            {
                "schema": "ELBA-V3-WP19-RELEASE-CANDIDATE-MANIFEST-1",
                "status": "READY_FOR_SEPARATELY_GOVERNED_RELEASE_REVIEW",
                "release_content_root_sha256": "a" * 64,
            }
        )
    )
    payloads["evidence/EVIDENCE_INDEX.json"] = release.pretty_json_bytes(
        {
            "schema": "ELBA-V3-EVIDENCE-INDEX-2",
            "status": "COMPLETE",
            "completion_phase": "WP19",
            "content_root_sha256": "b" * 64,
        }
    )
    return payloads


def _full_reproduction_witness(
    identity: dict[str, object],
    clean_input: dict[str, object],
) -> dict[str, object]:
    return {
        "schema": "ELBA-V3-WP19-FULL-RELEASE-REPRODUCIBILITY-1",
        "status": "PASS_TWO_CLEAN_CHECKOUT_FULL_RELEASE_EVIDENCE_REPRODUCED",
        "source_commit": "a" * 40,
        "source_tree": "b" * 40,
        "clean_build_input": clean_input,
        "runs": [
            {"run_id": "clean-clone-a", "release_identity": identity},
            {"run_id": "clean-clone-b", "release_identity": copy.deepcopy(identity)},
        ],
        "exact_release_document_set_equal": True,
        "release_manifest_equal": True,
        "sbom_equal": True,
        "evidence_index_equal": True,
        "release_content_root_equal": True,
        "official": False,
        "authority_effect": "NONE",
    }


def test_full_release_reproduction_accepts_exact_two_run_identity(tmp_path: Path) -> None:
    clean_path = tmp_path / "runtime/scratch/clean.json"
    clean_path.parent.mkdir(parents=True)
    clean_path.write_bytes(b"clean-input\n")
    clean_input = release._artifact_row(clean_path, root=tmp_path)
    identity = release.full_release_identity_from_payloads(_full_release_payloads())
    witness_path = tmp_path / "runtime/scratch/reproduction.json"
    witness_path.write_bytes(
        release.pretty_json_bytes(_full_reproduction_witness(identity, clean_input))
    )
    validated = release.validate_full_release_reproduction_input(
        witness_path,
        tmp_path,
        {
            "source": {"commit": "a" * 40, "tree": "b" * 40},
            "predecessor": {"commit": "c" * 40},
        },
        clean_input,
        identity,
    )
    assert validated["runs"][0]["release_identity"] == identity
    assert validated["runs"][1]["release_identity"] == identity
    tag_projection = release.release_reproduction_tag_projection(validated)
    assert "input_artifact" not in tag_projection
    assert tag_projection["runs"] == validated["runs"]
    witness = _full_reproduction_witness(identity, clean_input)
    witness["activation_authorized"] = True
    witness_path.write_bytes(release.pretty_json_bytes(witness))
    with pytest.raises(release.ReleaseError):
        release.validate_full_release_reproduction_input(
            witness_path,
            tmp_path,
            {
                "source": {"commit": "a" * 40, "tree": "b" * 40},
                "predecessor": {"commit": "c" * 40},
            },
            clean_input,
            identity,
        )


@pytest.mark.parametrize("drift", ["internal", "cross_run", "current"])
def test_full_release_reproduction_rejects_identity_drift(
    tmp_path: Path,
    drift: str,
) -> None:
    clean_path = tmp_path / "runtime/scratch/clean.json"
    clean_path.parent.mkdir(parents=True)
    clean_path.write_bytes(b"clean-input\n")
    clean_input = release._artifact_row(clean_path, root=tmp_path)
    identity = release.full_release_identity_from_payloads(_full_release_payloads())
    alternate = release.full_release_identity_from_payloads(
        _full_release_payloads("alternate")
    )
    witness = _full_reproduction_witness(identity, clean_input)
    runs = witness["runs"]
    assert isinstance(runs, list)
    if drift == "internal":
        runs[0]["release_identity"]["artifact_manifest"][0]["sha256"] = "f" * 64
    elif drift == "cross_run":
        runs[1]["release_identity"] = alternate
    else:
        runs[0]["release_identity"] = alternate
        runs[1]["release_identity"] = copy.deepcopy(alternate)
    witness_path = tmp_path / "runtime/scratch/reproduction.json"
    witness_path.write_bytes(release.pretty_json_bytes(witness))
    with pytest.raises(release.ReleaseError):
        release.validate_full_release_reproduction_input(
            witness_path,
            tmp_path,
            {
                "source": {"commit": "a" * 40, "tree": "b" * 40},
                "predecessor": {"commit": "c" * 40},
            },
            clean_input,
            identity,
        )


def test_release_document_set_binds_preterminal_root(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    (tmp_path / "evidence").mkdir()
    (tmp_path / "evidence/base.json").write_bytes(
        release.pretty_json_bytes({"schema": "BASE", "status": "PASS"})
    )
    for relative in release.PROCEDURE_PATHS:
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(relative, encoding="utf-8")
    constraint = tmp_path / "release/build-constraints.txt"
    constraint.write_text(
        (ROOT / "release/build-constraints.txt").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    candidate = tmp_path / "runtime/scratch/candidate.zip"
    candidate.parent.mkdir(parents=True)
    candidate.write_bytes(b"candidate")
    rows = _surface_rows()
    surfaces = release.source_surfaces(rows)
    subject = {
        "branch": "engineering/v3-complete-implementation",
        "predecessor": {"tag": release.WP18_TAG, "commit": "1" * 40},
        "source": {
            "commit": "2" * 40,
            "commit_timestamp": "2026-08-30T00:00:00Z",
            "tree": "3" * 40,
        },
    }
    environment = {"identity_sha256": "4" * 64, "artifacts": [], "toolchain": {}}
    handoff = {
        "binding_roots": {"source_root": {"root_sha256": "5" * 64}},
        "environment": environment,
        "current_environment": environment,
        "handoff_sha256": "6" * 64,
        "historical_validation": {},
        "successor": {"source_delta_sha256": "7" * 64},
    }
    control = {
        "component_acceptance_tag": "round2/wp16-control-center-complete",
        "candidate": {
            "path": "runtime/scratch/candidate.zip",
            "sha256": release.sha256_file(candidate),
            "size": candidate.stat().st_size,
        },
        "candidate_id": "candidate-id",
        "component_manifest": {"version": "3.0.0"},
        "candidate_manifest_sha256": "7" * 64,
        "candidate_payload_sha256": "8" * 64,
        "internal_runtime_manifest": {"runtime": "APP_LOCAL"},
        "internal_runtime_manifest_sha256": "9" * 64,
        "internal_sbom_sha256": "a" * 64,
        "internal_source_manifest_sha256": "b" * 64,
        "internal_rollback_metadata_sha256": "c" * 64,
        "build_receipt": {"path": "runtime/scratch/build.json", "sha256": "d" * 64, "size": 1},
        "rehearsal_receipt": {"path": "runtime/scratch/rehearsal.json", "sha256": "e" * 64, "size": 1},
        "security_receipt": {"path": "runtime/scratch/security.json", "sha256": "f" * 64, "size": 1},
        "rehearsal": {"install": "PASS", "rollback": "PASS", "uninstall": "PASS"},
    }
    migration = {
        "archive_path": "runtime/scratch/migration.zip",
        "archive_sha256": "1" * 64,
        "archive_size": 10,
    }
    python_wheel = {
        "path": "runtime/scratch/elba_world_v3-3.0.0-py3-none-any.whl",
        "sha256": "2" * 64,
        "size": 11,
        "member_root_sha256": "3" * 64,
        "metadata": {"name": "elba-world-v3", "version": "3.0.0"},
    }
    rollback = {
        "archive_path": "runtime/scratch/rollback.zip",
        "archive_sha256": "4" * 64,
        "archive_size": 12,
        "member_root_sha256": "5" * 64,
    }
    migration_receipt = {
        "schema": "ELBA-V3-WP19-MIGRATION-DRY-RUN-RECEIPT-1",
        "status": "PASS_NONOFFICIAL_DRY_RUN",
        "normalized_result_sha256": "2" * 64,
    }
    registers = {
        "claim_register": {"schema": "CLAIMS", "authority_effect": "NONE"},
        "limitations_register": {"schema": "LIMITS", "authority_effect": "NONE"},
        "ungranted_authority_list": {"schema": "AUTH", "authority_effect": "NONE"},
    }
    mutation = release.one_byte_mutation_matrix(
        {
            "configuration": b"1",
            "contract": b"2",
            "dependency": b"3",
            "gui_package": b"4",
            "model": b"5",
            "source": b"6",
        }
    )
    monkeypatch.setattr(release, "_uv_packages", lambda root: [])
    monkeypatch.setattr(release, "_nuget_packages", lambda root: [])
    documents = release.build_release_documents(
        tmp_path,
        subject,
        rows,
        surfaces,
        {
            "handoff_sha256": "6" * 64,
            "input_root_sha256": "7" * 64,
            "pre_wp19_evidence_baseline": {"root_sha256": "8" * 64},
        },
        handoff,
        control,
        migration,
        python_wheel,
        rollback,
        migration_receipt,
        {"status": "PASS"},
        registers,
        mutation,
    )
    assert set(documents) == set(release.RELEASE_OUTPUTS.values())
    manifest = json.loads(
        documents[release.RELEASE_OUTPUTS["release_candidate_manifest"]].decode("utf-8")
    )
    assert manifest["evidence_preterminal_content_root_sha256"] == manifest[
        "layered_evidence_binding"
    ]["pre_manifest_projection"]["root_sha256"]
    assert manifest["qualification_granted"] is False
    assert manifest["activation_authorized"] is False
    source_manifest = json.loads(
        documents[release.RELEASE_OUTPUTS["source_manifest"]].decode("utf-8")
    )
    assert source_manifest["working_source_git_clean"] is True
    assert (
        source_manifest["source_identity_basis"]
        == "COMMITTED_GIT_BLOBS_WITH_GIT_CLEAN_WORKTREE"
    )
    assert "working_source_equals_commit" not in source_manifest
    assert source_manifest["wp18_to_wp19_successor_reconciliation"] == handoff["successor"]


def test_procedures_and_runner_preserve_authority_and_write_boundaries() -> None:
    procedure_text = "\n".join(
        (ROOT / relative).read_text(encoding="utf-8") for relative in release.PROCEDURE_PATHS
    )
    runner = (ROOT / "tools/run_clean_release_verification.ps1").read_text(encoding="utf-8")
    installer = (ROOT / "packaging/windows/build_installer.ps1").read_text(encoding="utf-8")
    verifier = (ROOT / "packaging/windows/verify_installer.ps1").read_text(encoding="utf-8")
    security = (ROOT / "packaging/windows/test_installer_security.ps1").read_text(encoding="utf-8")
    release_source = (ROOT / "tools/release_candidate.py").read_text(encoding="utf-8")
    release_verifier = (ROOT / "tools/verify_release_candidate.py").read_text(encoding="utf-8")
    assert "runtime/scratch" in procedure_text.replace("\\", "/")
    assert "A0_ACTIVATION_AUTHORIZED" in procedure_text
    assert "$candidateWorkspace = (Resolve-Path -LiteralPath" in procedure_text
    assert "$reproductionWitness = [IO.Path]::GetFullPath(" in procedure_text
    assert "--no-hardlinks" in runner
    assert "PASS_TWO_CLEAN_CHECKOUT_BUILD_PRODUCTS_REPRODUCED" in runner
    assert "PASS_TWO_CLEAN_CHECKOUT_FULL_RELEASE_EVIDENCE_REPRODUCED" in runner
    assert "release_candidate.py','--write'" in runner
    assert "tools/verify_release_candidate.py" in runner
    assert "verification_arguments" in release_verifier
    assert "--require-final-tag" in release_verifier
    assert "TWO_CLEAN_CHECKOUT_RELEASE_DOCUMENT_BYTES_DIVERGED" in runner
    assert "test_installer_security.ps1" in runner
    assert "rehearse_installer.ps1" in runner
    assert "verify_protected_paths.py" in runner
    assert runner.index("'restore',$solution") < runner.index("architecture_conformance.py")
    assert "[IO.Directory]::Move($checkout, $retainedA)" in runner
    assert "--verify-recorded-ref',$Wp18Tag" in runner
    assert "'config','core.longpaths','true'" in runner
    assert "$env:TEMP = [IO.Path]::Combine($hostTempRoot, 'e3'" in runner
    assert "$pytestRoot = [IO.Path]::Combine($env:TEMP, 'pt')" in runner
    assert "sys.path.insert(0,str(Path.cwd()))" in runner
    assert "pytest.main(sys.argv[1:])" in runner
    assert "$env:UV_CACHE_DIR = [IO.Path]::Combine($env:TEMP, 'uv')" in runner
    assert runner.index("[IO.Directory]::CreateDirectory($env:TEMP)") < runner.index(
        "[IO.File]::WriteAllText($env:UV_CONFIG_FILE"
    )
    assert "$wheelSource = [IO.Path]::Combine($env:TEMP, 'ws')" in runner
    assert "[string]$WorkRoot = 'runtime\\scratch\\w19v'" in runner
    assert "$checkout = [IO.Path]::Combine($work, 'c')" in runner
    assert "$retainedA = [IO.Path]::Combine($work, 'a')" in runner
    assert "SOURCE_WORKTREE_TRACKED_CHANGES_PRESENT" in runner
    assert "function Select-ExactStructuredResult" in runner
    assert "$value -is [Collections.IDictionary]" in runner
    assert "$value.Keys | ForEach-Object { [string]$_ }" in runner
    assert "$actualName.Equals($name, [StringComparison]::Ordinal)" in runner
    assert "$ExactProperties -and $actualProperties.Count -ne $RequiredProperties.Count" in runner
    assert "WP16_COMPONENT_BUILD_RESULT_INEXACT" in runner
    assert "WP16_INSTALLER_SECURITY_RESULT_INEXACT" in runner
    assert "WP16_REHEARSAL_RESULT_INEXACT" in runner
    assert "$runA = Select-ExactStructuredResult $runAValues" in runner
    assert "$runB = Select-ExactStructuredResult $runBValues" in runner
    assert "$releaseA = Select-ExactStructuredResult $releaseAValues" in runner
    assert "$releaseB = Select-ExactStructuredResult $releaseBValues" in runner
    assert runner.count("-ExactProperties") == 4
    assert "CLEAN_RECEIPT_RUN_SET_INEXACT" in runner
    assert "WP19_FULL_RELEASE_REPRODUCTION_ADMISSION_FAILED' | Out-Host" in runner
    assert "-BuildStateRoot ([IO.Path]::Combine($Clone, 'runtime', 'scratch', 'i'))" in runner
    assert "[string]$BuildStateRoot" in installer
    assert "[string]$PythonRuntimeExecutable" in installer
    assert "PACKAGED_PYTHON_EXECUTABLE_HASH_MISMATCH" in installer
    assert "EVIDENCE_BACKUP_CLEANUP_FAILED" in installer
    assert "BUILD_STATE_ROOTS_MUST_BE_DISJOINT" in installer
    assert "python_runtime_executable_sha256" in installer
    assert "python_runtime_executable_sha256" in verifier
    assert "CANDIDATE_SOURCE_DIFFERS_FROM_CURRENT_VERIFIER_SURFACE" in verifier
    assert "function ConvertTo-ExtendedLengthPath" in verifier
    assert "function ConvertTo-ExtendedLengthPath" in security
    assert "ConvertTo-ExtendedLengthPath $temporary" in security
    assert "ConvertTo-ExtendedLengthPath $sidecar" in security
    assert '"s-$([Guid]::NewGuid().ToString(\'N\')).tmp"' in security
    assert "function Test-NativePathExists" in verifier
    assert "function Get-NativePathAttributes" in verifier
    assert "[IO.Directory]::CreateDirectory((ConvertTo-ExtendedLengthPath $Path))" in verifier
    assert "[IO.DirectoryInfo]::new((ConvertTo-ExtendedLengthPath $directory))" in verifier
    assert "$ioDestination = ConvertTo-ExtendedLengthPath $destination" in verifier
    assert "Get-StreamSha256Hex $verificationStream" in verifier
    assert "[IO.Directory]::Delete((ConvertTo-ExtendedLengthPath $deleteTarget), $true)" in verifier
    assert '[IO.Path]::Combine($candidateRoot, "z-$([Guid]::NewGuid().ToString(\'N\')).tmp")' in installer
    assert "Assert-SafeBoundaryPath $scratch $buildRoot 'BUILD_BOUNDARY_INVALID' -Strict" in installer
    assert "[IO.Path]::Combine($buildRoot,'fobj')" in installer
    direct_git_lines = [line for line in installer.splitlines() if "& git -c" in line]
    assert direct_git_lines
    assert all("-C $workspace" in line for line in direct_git_lines)
    verifier_git_lines = [line for line in verifier.splitlines() if "& git -c" in line]
    assert verifier_git_lines
    assert all("-C $workspace" in line for line in verifier_git_lines)
    assert ". ([ScriptBlock]::Create($corehostTraceProjectionSource))" in installer
    assert ". ([ScriptBlock]::Create($corehostTraceProjectionSource))" in verifier
    assert installer.index("SOURCE_WORKTREE_NOT_COMMITTED_AND_CLEAN") < installer.index(
        ". ([ScriptBlock]::Create($corehostTraceProjectionSource))"
    )
    assert verifier.index("SOURCE_MANIFEST_GIT_COMMIT_CONTENT_MISMATCH") < verifier.index(
        ". ([ScriptBlock]::Create($corehostTraceProjectionSource))"
    )
    assert (
        "$runtimeBundle.python.source_python_sha256 -ne "
        "$manifest.python_runtime_executable_sha256"
    ) in verifier
    assert "$stateRoot = [IO.Path]::Combine($work, 's')" in runner
    assert "[IO.Directory]::Move($stateRoot, $retainedStateA)" in runner
    assert "Invoke-CleanRun $checkout 'clean-clone-b'" in runner
    assert "-PythonRuntimeExecutable $pythonRuntime" in runner
    assert "$candidateRoot = [IO.Path]::Combine($Clone, 'runtime', 'scratch', 'o')" in runner
    assert "-RehearsalRoot ([IO.Path]::Combine($Clone, 'runtime', 'scratch', 'r'))" in runner
    assert (
        "$inputRoot = [IO.Path]::Combine($Clone, 'runtime', 'scratch', "
        "'wp19-release-inputs', $SourceCommit)"
    ) in runner
    assert (
        "$selected = [IO.Path]::Combine($workspace, 'runtime', 'scratch', "
        "'wp19-release-inputs', $SourceCommit)"
    ) in runner
    assert 'environment_hashes.get("toolchain/python-base-executable")' in release_source
    assert "$env:UV_LINK_MODE = 'copy'" in runner
    assert "PROCESS_TEMP_ROOT_INSIDE_WORKSPACE" in runner
    assert "import_protected_artifacts.py','--rehydrate'" in runner
    assert "--no-install-project" not in runner
    assert "uv" in runner
    assert release.WP18_TAG_OBJECT in runner
    assert release.WP18_COMMIT in runner
    assert release.WP18_TAG_OBJECT == "df8875b4768b6e636e74cb49862cc41548771ffe"
    assert release.WP18_COMMIT == "aeafe085262de3b0f3b2009132847a21f04a1c78"


def test_wp19_gui_successor_allowlist_exactly_binds_release_packaging_changes() -> None:
    expected = {
        "packaging/windows/build_installer.ps1": "M",
        "packaging/windows/corehost_trace_projection.ps1": "A",
        "packaging/windows/test_installer_security.ps1": "M",
        "packaging/windows/verify_installer.ps1": "M",
    }
    assert release.WP19_ALLOWED_GUI_SUCCESSOR_PATHS == frozenset(expected)
    assert release.WP19_EXPECTED_GUI_SUCCESSOR_STATUS == expected


def test_corehost_trace_projection_removes_only_ephemeral_identity() -> None:
    powershell = shutil.which("powershell.exe")
    assert powershell is not None
    helper = ROOT / "packaging/windows/corehost_trace_projection.ps1"
    first_root = r"C:\one\package"
    second_root = r"D:\two\package"
    first = (
        "Tracing enabled @ Mon Aug 31 01:02:03 2026 GMT\r\n"
        "--- Invoked dotnet [version: 10.0.11]\r\n"
        "Tracing enabled @ Mon Aug 31 01:02:03 2026 GMT\r\n"
        f"Host path: [{first_root}\\runtime\\dotnet\\dotnet.exe]\r\n"
        "Tracing enabled @ Mon Aug 31 01:02:04 2026 GMT\r\n"
        "Reading from host interface version: [0x16041101:248]\r\n"
        "Property HOST_RUNTIME_CONTRACT = 0x1234abcd\r\n"
        "Execute managed assembly exit code: 0x0\r\n"
    )
    second = (
        "Tracing enabled @ Mon Aug 31 08:09:10 2026 GMT\n"
        "--- Invoked dotnet [version: 10.0.11]\n"
        "Tracing enabled @ Mon Aug 31 08:09:10 2026 GMT\n"
        f"Host path: [{second_root}\\runtime\\dotnet\\dotnet.exe]\n"
        "Tracing enabled @ Mon Aug 31 08:09:11 2026 GMT\n"
        "Reading from host interface version: [0x16041101:248]\n"
        "Property HOST_RUNTIME_CONTRACT = 0xfeed9876\n"
        "Execute managed assembly exit code: 0x0\n"
    )
    semantic_change = second.replace("version: 10.0.11", "version: 10.0.12")
    interface_change = second.replace("0x16041101:248", "0x16041102:248")
    exit_change = second.replace("exit code: 0x0", "exit code: 0x1")
    encoded = [
        base64.b64encode(value.encode()).decode()
        for value in (first, second, semantic_change, interface_change, exit_change)
    ]
    helper_literal = str(helper).replace("'", "''")
    command = (
        f". '{helper_literal}'; "
        f"$a=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('{encoded[0]}')); "
        f"$b=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('{encoded[1]}')); "
        f"$c=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('{encoded[2]}')); "
        f"$d=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('{encoded[3]}')); "
        f"$e=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('{encoded[4]}')); "
        f"$ha=Get-CorehostTraceProjectionSha256 -TraceText $a -PackageRoot '{first_root}'; "
        f"$hb=Get-CorehostTraceProjectionSha256 -TraceText $b -PackageRoot '{second_root}'; "
        f"$hc=Get-CorehostTraceProjectionSha256 -TraceText $c -PackageRoot '{second_root}'; "
        f"$hd=Get-CorehostTraceProjectionSha256 -TraceText $d -PackageRoot '{second_root}'; "
        f"$he=Get-CorehostTraceProjectionSha256 -TraceText $e -PackageRoot '{second_root}'; "
        "[Console]::Out.Write(\"$ha`n$hb`n$hc`n$hd`n$he\")"
    )
    result = subprocess.run(
        [
            powershell,
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-Command",
            command,
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    hashes = result.stdout.splitlines()
    assert len(hashes) == 5
    assert hashes[0] == hashes[1]
    assert all(hashes[0] != item for item in hashes[2:])

    invalid = [
        second.replace("Tracing enabled @ Mon Aug 31 08:09:10 2026 GMT\n", "", 1),
        "Tracing enabled @ Mon Aug 31 08:09:09 2026 GMT\n" + second,
        second.replace("Tracing enabled @ Mon Aug 31 08:09:10 2026 GMT", "Tracing enabled @ malformed", 1),
        second.replace("Property HOST_RUNTIME_CONTRACT = 0xfeed9876\n", ""),
        second.replace(
            "Property HOST_RUNTIME_CONTRACT = 0xfeed9876\n",
            "Property HOST_RUNTIME_CONTRACT = 0xfeed9876\nProperty HOST_RUNTIME_CONTRACT = 0x12345678\n",
        ),
        second.replace(second_root, r"E:\foreign\package"),
        second.replace("Execute managed", r"Foreign path: [E:\escape\file.dll]" + "\nExecute managed"),
        second.replace("Execute managed", "process id = 1234\nExecute managed"),
        second + "\n",
    ]
    invalid_encoded = [base64.b64encode(value.encode()).decode() for value in invalid]
    values = ",".join(f"'{value}'" for value in invalid_encoded)
    rejection_command = (
        f". '{helper_literal}'; $values=@({values}); $results=@(); "
        "foreach($value in $values){$trace=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($value)); "
        f"try{{Get-CorehostTraceProjectionSha256 -TraceText $trace -PackageRoot '{second_root}' | Out-Null; $results+='NO_THROW'}}"
        "catch{$results+='THROW'}}; [Console]::Out.Write(($results -join \"`n\"))"
    )
    rejected = subprocess.run(
        [powershell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", rejection_command],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert rejected.returncode == 0, rejected.stderr
    assert rejected.stdout.splitlines() == ["THROW"] * len(invalid)


def test_final_release_cleanliness_is_scoped_to_governed_surfaces(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[tuple[str, ...]] = []

    def clean_status(root: Path, *arguments: str, binary: bool = False) -> str:
        assert root == tmp_path
        assert binary is False
        calls.append(arguments)
        return ""

    monkeypatch.setattr(release, "_git", clean_status)
    release._require_final_release_surfaces_clean(tmp_path)
    assert calls == [
        (
            "status",
            "--porcelain=v1",
            "--untracked-files=all",
            "--",
            *release.SOURCE_SCOPES,
            "evidence",
        )
    ]


def test_final_release_cleanliness_rejects_governed_drift(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        release,
        "_git",
        lambda root, *arguments, binary=False: "?? evidence/release/EXTRA.json",
    )
    with pytest.raises(release.ReleaseError, match="clean release-governed surfaces"):
        release._require_final_release_surfaces_clean(tmp_path)


def test_governed_release_registers_are_explicit_and_fail_closed() -> None:
    registers = release.load_registers(ROOT)
    assert set(registers) == {
        "claim_register",
        "limitations_register",
        "ungranted_authority_list",
    }
    assert all(value["authority_effect"] == "NONE" for value in registers.values())
    assert registers["ungranted_authority_list"]["status"] == "NOT_AUTHORIZED_IN_CURRENT_ROUND"


def test_python_wheel_record_and_identity_are_exact(tmp_path: Path) -> None:
    for package_name in ("elba_control", "elba_ehs"):
        package = tmp_path / "src/python" / package_name
        package.mkdir(parents=True)
        # Empty packages are represented by no wheel member in this minimal fixture.
    source_package = tmp_path / "src/python/elba_world_runtime"
    source_package.mkdir(parents=True)
    (source_package / "__init__.py").write_bytes(b"VALUE = 1\n")
    wheel = tmp_path / "runtime/scratch/elba_world_v3-3.0.0-py3-none-any.whl"
    wheel.parent.mkdir(parents=True)
    wheel.write_bytes(_wheel_bytes())
    subject = {"source": {"commit": "1" * 40, "tree": "2" * 40}}
    validated = release.validate_python_wheel(wheel, tmp_path, subject)
    assert validated["metadata"] == {"name": "elba-world-v3", "version": "3.0.0"}
    assert validated["member_count"] == 4
    wheel.write_bytes(_wheel_bytes(module_payload=b"VALUE = 2\n", stale_record=True))
    (source_package / "__init__.py").write_bytes(b"VALUE = 2\n")
    with pytest.raises(release.ReleaseError, match="RECORD content mismatch"):
        release.validate_python_wheel(wheel, tmp_path, subject)


def test_rollback_package_binds_subject_procedures_and_lifecycle(tmp_path: Path) -> None:
    for name in ("ROLLBACK.md", "UNINSTALL.md"):
        path = tmp_path / "release/procedures" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(name, encoding="utf-8")
    rehearsal = tmp_path / "runtime/scratch/rehearsal.json"
    rehearsal.parent.mkdir(parents=True)
    rehearsal.write_text('{"status":"PASS"}\n', encoding="utf-8")
    metadata = b'{"schema":"ROLLBACK"}\n'
    control = {
        "candidate": {"sha256": "3" * 64},
        "internal_rollback_metadata_bytes": metadata,
        "rehearsal_receipt": {
            "path": "runtime/scratch/rehearsal.json",
            "sha256": release.sha256_file(rehearsal),
        },
    }
    subject = {
        "source": {"commit": "1" * 40, "tree": "2" * 40},
        "predecessor": {"tag": release.WP18_TAG, "commit": "4" * 40},
    }
    migration = {"archive_sha256": "5" * 64}
    package = tmp_path / "runtime/scratch/rollback.zip"
    first = release.rollback_package(tmp_path, subject, control, migration, package, write=True)
    second = release.rollback_package(tmp_path, subject, control, migration, package, write=False)
    assert first == second
    with zipfile.ZipFile(package) as archive:
        assert set(archive.namelist()) == {
            "ELBA_WORLD_V3_ROLLBACK_SUBJECT.json",
            "procedures/ROLLBACK.md",
            "procedures/UNINSTALL.md",
            "receipts/CONTROL_CENTER_INSTALL_ROLLBACK_UNINSTALL.json",
            "release-metadata/CONTROL_CENTER_ROLLBACK_METADATA.json",
        }


def test_spdx_dependencies_use_actual_locked_distribution_hashes() -> None:
    packages = release._uv_packages(ROOT)
    lock_text = (ROOT / "uv.lock").read_text(encoding="utf-8")
    assert packages
    assert all(item["comment"] == "EXACT_LOCKED_DISTRIBUTION_SHA256" for item in packages)
    assert all(item["downloadLocation"].startswith("https://") for item in packages)
    assert all(
        checksum["algorithm"] == "SHA256"
        and len(checksum["checksumValue"]) == 64
        and checksum["checksumValue"] in lock_text
        for item in packages
        for checksum in item["checksums"]
    )
    assert release._nuget_packages(ROOT) == []


def test_pre_wp19_evidence_baseline_rejects_any_extra_or_changed_file(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    evidence = tmp_path / "evidence"
    evidence.mkdir()
    payload = b'{"status":"PASS"}\n'
    (evidence / "base.json").write_bytes(payload)
    tree = b"100644 blob " + (b"1" * 40) + b"\tevidence/base.json\0"

    monkeypatch.setattr(release, "_git_success", lambda *args, **kwargs: True)

    def fake_git(root: Path, *args: str, binary: bool = False) -> bytes | str:
        if args[:3] == ("ls-tree", "-r", "-z"):
            return tree
        if args[:2] == ("cat-file", "blob"):
            return payload
        if args[0] == "status":
            if (evidence / "base.json").read_bytes() != payload:
                return b" M evidence/base.json\n"
            return b""
        if args[0] == "ls-files":
            return b"H evidence/base.json\0"
        raise AssertionError(args)

    monkeypatch.setattr(release, "_git", fake_git)
    baseline = release.committed_pre_wp19_evidence(tmp_path, "2" * 40, "3" * 40)
    assert baseline["artifact_count"] == 1
    (evidence / "injected-authority.json").write_text("{}\n", encoding="utf-8")
    with pytest.raises(release.ReleaseError, match="working pre-WP19 evidence"):
        release.committed_pre_wp19_evidence(tmp_path, "2" * 40, "3" * 40)


def test_pre_wp19_status_preserves_allowed_unstaged_index_prefix(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    evidence = tmp_path / "evidence"
    release_dir = evidence / "release"
    release_dir.mkdir(parents=True)
    payload = b'{"status":"PASS"}\n'
    (evidence / "base.json").write_bytes(payload)
    (evidence / "EVIDENCE_INDEX.json").write_text("{}\n", encoding="utf-8")
    (release_dir / "generated.json").write_text("{}\n", encoding="utf-8")
    tree = b"100644 blob " + (b"1" * 40) + b"\tevidence/base.json\0"

    monkeypatch.setattr(release, "_git_success", lambda *args, **kwargs: True)

    def fake_git(root: Path, *args: str, binary: bool = False) -> bytes | str:
        if args[:3] == ("ls-tree", "-r", "-z"):
            return tree
        if args[:2] == ("cat-file", "blob"):
            return payload
        if args[0] == "status":
            assert binary is True
            return (
                b" M evidence/EVIDENCE_INDEX.json\n"
                b"?? evidence/release/generated.json\n"
            )
        if args[0] == "ls-files":
            return b"H evidence/base.json\0"
        raise AssertionError(args)

    monkeypatch.setattr(release, "_git", fake_git)
    baseline = release.committed_pre_wp19_evidence(tmp_path, "2" * 40, "3" * 40)
    assert baseline["artifact_count"] == 1
