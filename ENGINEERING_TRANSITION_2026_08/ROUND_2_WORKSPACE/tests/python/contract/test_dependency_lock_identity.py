"""Dependency identity is rejected when locks are stale, missing, or untracked."""

from __future__ import annotations

import copy
import tomllib
from pathlib import Path

import pytest

import verify_dependency_locks as lock_verifier


@pytest.mark.contract
def test_workspace_dependency_identity_is_complete_and_tracked() -> None:
    report = lock_verifier.verify(lock_verifier.ROOT, check_uv=False)
    assert report["status"] == "PASS", report["errors"]
    assert report["dotnet_project_count"] == report["dotnet_lock_count"]
    assert report["python_lock_semantics"] == "STRUCTURAL_PASS"


@pytest.mark.contract
def test_structurally_stale_uv_lock_fails_without_uv_executable() -> None:
    project = tomllib.loads((lock_verifier.ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    lock = tomllib.loads((lock_verifier.ROOT / "uv.lock").read_text(encoding="utf-8"))
    stale = copy.deepcopy(lock)
    root_package = next(item for item in stale["package"] if item["name"] == project["project"]["name"])
    root_package["version"] = "999.0.0"

    errors = lock_verifier._python_document_errors(project, stale)
    assert "uv.lock root version does not match pyproject.toml" in errors


@pytest.mark.contract
def test_structurally_stale_extra_version_fails_without_uv_executable() -> None:
    project = tomllib.loads((lock_verifier.ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    lock = tomllib.loads((lock_verifier.ROOT / "uv.lock").read_text(encoding="utf-8"))
    stale = copy.deepcopy(lock)
    pytest_package = next(item for item in stale["package"] if item["name"] == "pytest")
    pytest_package["version"] = "0.0.0"

    errors = lock_verifier._python_document_errors(project, stale)
    assert "uv.lock exact version differs for pytest in extra: test" in errors


@pytest.mark.contract
def test_untracked_uv_lock_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    real_is_tracked = lock_verifier._is_tracked

    def selective_tracking(root: Path, path: Path) -> bool:
        if path.name == "uv.lock":
            return False
        return real_is_tracked(root, path)

    monkeypatch.setattr(lock_verifier, "_is_tracked", selective_tracking)
    report = lock_verifier.verify(lock_verifier.ROOT, check_uv=False)
    assert report["status"] == "FAIL"
    assert "dependency identity file is untracked: uv.lock" in report["errors"]


@pytest.mark.contract
def test_missing_core_lock_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    real_is_file = Path.is_file
    missing = (lock_verifier.ROOT / "uv.lock").resolve()

    def selective_existence(path: Path) -> bool:
        if path.resolve() == missing:
            return False
        return real_is_file(path)

    monkeypatch.setattr(Path, "is_file", selective_existence)
    report = lock_verifier.verify(lock_verifier.ROOT, check_uv=False)
    assert report["status"] == "FAIL"
    assert "missing required dependency identity file: uv.lock" in report["errors"]


@pytest.mark.contract
def test_missing_project_lock_and_orphan_lock_fail() -> None:
    root = lock_verifier.ROOT
    project = root / "src/dotnet/Synthetic/Synthetic.csproj"
    orphan = root / "src/dotnet/Orphan/packages.lock.json"
    errors = lock_verifier._dotnet_inventory_errors(
        root,
        [project],
        [orphan],
        exists=lambda _path: False,
    )
    assert any("missing lock for .NET project" in error for error in errors)
    assert any("orphan or ambiguous .NET lock" in error for error in errors)
