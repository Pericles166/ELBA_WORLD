"""WP00 acceptance tests for protected dependency identity and import records."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from import_protected_artifacts import (
    SUBJECT_SET,
    load_json,
    sha256_file,
    validate_copy,
    verify_file,
    verify_manifest_directory,
)
from workspace_guard import (
    BoundaryViolation,
    PROJECT_ROOT,
    WORKSPACE_ROOT,
    require_protected_source,
    require_workspace_destination,
)


def subjects() -> tuple[dict[str, object], list[dict[str, object]]]:
    configuration = load_json(SUBJECT_SET)
    return configuration, configuration["subjects"]


@pytest.mark.migration
def test_every_declared_protected_source_matches_its_expected_identity() -> None:
    configuration, declared = subjects()
    source_root = Path(configuration["source_root"])
    assert len(declared) == 36
    for subject in declared:
        if subject["kind"] == "file":
            verified = verify_file(subject, source_root)
            assert verified["content_sha256"] == subject["sha256"]
        else:
            verified = verify_manifest_directory(subject, source_root)
            assert len(verified["files"]) == subject["member_count"]


@pytest.mark.migration
def test_tracked_import_records_bind_every_declared_subject() -> None:
    _, declared = subjects()
    summary = load_json(WORKSPACE_ROOT / "evidence/imports/import-summary.json")
    assert summary["status"] == "VERIFIED_AND_COPIED"
    assert summary["subject_count"] == len(declared)
    assert {item["id"] for item in summary["subjects"]} == {
        item["id"] for item in declared
    }
    for subject in declared:
        record_path = WORKSPACE_ROOT / f"migrations/import-manifests/{subject['id']}.json"
        record = load_json(record_path)
        assert record["subject_id"] == subject["id"]
        assert record["copy"]["performed"] is True
        assert record["copy"]["tracked"] is False
        assert record["license"]["status"] == "UNKNOWN"
        assert record["provenance"]["subject_set_sha256"] == sha256_file(SUBJECT_SET)


@pytest.mark.migration
def test_runtime_scratch_is_git_ignored() -> None:
    result = subprocess.run(
        [
            "git",
            "-c",
            f"safe.directory={WORKSPACE_ROOT.as_posix()}",
            "check-ignore",
            "runtime/scratch/protected-imports/probe",
        ],
        cwd=WORKSPACE_ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr


@pytest.mark.migration
def test_write_and_read_boundaries_fail_closed() -> None:
    with pytest.raises(BoundaryViolation):
        require_workspace_destination(PROJECT_ROOT / "HWS/forbidden")
    with pytest.raises(BoundaryViolation):
        require_workspace_destination(PROJECT_ROOT / "outside-round2.txt")
    with pytest.raises(BoundaryViolation):
        require_protected_source(WORKSPACE_ROOT / "README.md")


@pytest.mark.migration
def test_copy_validation_detects_tamper_and_partial_copy(tmp_path_factory) -> None:
    configuration, declared = subjects()
    subject = next(item for item in declared if item["id"] == "active-controller-config")
    verified = verify_file(subject, Path(configuration["source_root"]))

    # tmp_path is used only as an isolated validation fixture; no protected path
    # is written and the production importer still enforces its workspace bound.
    destination = tmp_path_factory.mktemp("wp00-copy-validation")
    copied = destination / verified["source"].name
    copied.write_bytes(verified["source"].read_bytes())
    validate_copy(destination, verified, "file")

    copied.write_bytes(copied.read_bytes() + b"tamper")
    with pytest.raises(Exception, match="failed verification"):
        validate_copy(destination, verified, "file")
    copied.unlink()
    with pytest.raises(Exception, match="failed verification"):
        validate_copy(destination, verified, "file")
