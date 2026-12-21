from __future__ import annotations

import pytest

from elba_control.commands.operations import OperationsCommandGateway


def test_operations_gateway_rejects_boolean_gate_self_attestation():
    with pytest.raises(TypeError):
        OperationsCommandGateway(activation_gate_verified=True, execution_gate_verified=True)
