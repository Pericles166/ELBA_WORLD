from __future__ import annotations

import pytest

from elba_world_runtime.branches import BranchManifest, BranchRegistry

from .helpers import instant, ref


def _actual(branch_id: str, realization_id: str = "actual-realization-1") -> BranchManifest:
    return BranchManifest(
        branch_id,
        "ACTUAL",
        None,
        ref("parent-checkpoint"),
        instant(),
        None,
        realization_id,
        "1" * 64,
        ref("semantic-address-policy"),
        "3.0.0",
        "3.0.0",
        "3.0.0",
        "actual lane identity test",
        ("descriptive historical claim",),
        ("replacement of prior Actual",),
        ref("authority"),
    )


def test_actual_rerun_creates_no_replacement_identity():
    registry = BranchRegistry((_actual("actual-1"),))
    with pytest.raises(ValueError, match="Actual rerun cannot replace"):
        registry.add(_actual("actual-rerun"))
    assert registry.get("actual-1").realization_id == "actual-realization-1"
    with pytest.raises(ValueError, match="Actual rerun cannot replace"):
        BranchRegistry((_actual("actual-1"), _actual("actual-2")))
