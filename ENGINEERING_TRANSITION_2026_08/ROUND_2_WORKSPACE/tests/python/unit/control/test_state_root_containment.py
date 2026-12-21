from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from elba_control.composition import ControlPlaneConfiguration, _discover_project_root
from workspace_guard import PROJECT_ROOT


WORKSPACE = Path(__file__).resolve().parents[4]


def test_nested_verification_checkout_discovers_declared_project_root():
    nested = WORKSPACE / "runtime" / "scratch" / "wp19-clean" / "canonical-checkout"
    assert _discover_project_root(nested) == PROJECT_ROOT


def test_workspace_state_is_limited_to_named_runtime_control_boundary():
    accepted = ControlPlaneConfiguration.load(
        workspace_root=WORKSPACE,
        state_root=WORKSPACE / "runtime" / "scratch" / "control-plane" / "unit-test",
    )
    assert accepted.state_boundary_kind == "WORKSPACE_CONTROL_STATE"

    with pytest.raises(ValueError):
        ControlPlaneConfiguration.load(workspace_root=WORKSPACE, state_root=WORKSPACE / "contracts")


def test_external_local_state_requires_explicit_flag_and_os_temp_containment(tmp_path):
    local_state_root = (
        Path(tempfile.gettempdir())
        / f"elba-control-state-{tmp_path.name}"
        / "control-plane"
    )
    with pytest.raises(ValueError):
        ControlPlaneConfiguration.load(workspace_root=WORKSPACE, state_root=local_state_root)

    accepted = ControlPlaneConfiguration.load(
        workspace_root=WORKSPACE,
        state_root=local_state_root,
        allow_local_state_root=True,
    )
    assert accepted.state_boundary_kind == "EXPLICIT_LOCAL_TEMP_CONTROL_STATE"
    assert len(accepted.state_root_binding_sha256) == 64

    outside = WORKSPACE.parent / "not-a-control-state-root"
    with pytest.raises(ValueError):
        ControlPlaneConfiguration.load(
            workspace_root=WORKSPACE,
            state_root=outside,
            allow_local_state_root=True,
        )
