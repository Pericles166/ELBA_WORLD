from __future__ import annotations

import hashlib

import pytest

from elba_world_runtime.adapters.hws35 import Hws35KernelAdapter, LegacyKernelIdentity
from elba_world_runtime.adapters.hws35.checkpoint_bridge import import_development_fixture
from elba_world_runtime.adapters.hws35.diagnostics import compare_inventory


pytestmark = pytest.mark.migration


def test_hws35_adapter_imports_without_accepting_successor_world_packages() -> None:
    # WP03 is accepted before the successor world/runtime work packages.  Its
    # modules therefore delay imports of those typed ports until invocation.
    from elba_world_runtime.adapters.hws35 import actor_projection
    from elba_world_runtime.adapters.hws35 import event_bridge
    from elba_world_runtime.adapters.hws35 import federate_adapter
    from elba_world_runtime.adapters.hws35 import rng_bridge
    from elba_world_runtime.adapters.hws35 import state_projection

    assert all(
        module.__name__.startswith("elba_world_runtime.adapters.hws35.")
        for module in (
            actor_projection,
            event_bridge,
            federate_adapter,
            rng_bridge,
            state_projection,
        )
    )


def test_hws35_kernel_identity_never_inherits_qualification() -> None:
    with pytest.raises(ValueError, match="without qualification inheritance"):
        LegacyKernelIdentity("3.5.0", "a" * 64, "b" * 64, True)

    identity = LegacyKernelIdentity("3.5.0", "a" * 64, "b" * 64)
    adapter = Hws35KernelAdapter(identity, lambda value: {**value, "transitioned": True})
    result = adapter.invoke({"projection_authority": "DERIVED_NONAUTHORITATIVE"})
    assert result["transitioned"] is True


def test_hws35_development_checkpoint_and_diagnostics_are_hash_bound(tmp_path) -> None:
    legacy = {"schema_version": "1", "value": 7}
    digest = hashlib.sha256(
        b'{"schema_version":"1","value":7}'
    ).hexdigest()
    projected = import_development_fixture(legacy, digest)
    assert projected.lane == "DIAGNOSTIC"
    assert projected.projection["authority"] == "DERIVED_NONOFFICIAL"

    source = tmp_path / "controller.py"
    source.write_bytes(b"qualified")
    expected = {"controller.py": hashlib.sha256(b"qualified").hexdigest()}
    assert compare_inventory(tmp_path, expected)["status"] == "MATCH"
    source.write_bytes(b"drifted")
    report = compare_inventory(tmp_path, expected)
    assert report["status"] == "DRIFT"
    assert report["modified"] == ["controller.py"]
    assert report["qualification_inherited"] is False
