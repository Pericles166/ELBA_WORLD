from __future__ import annotations

import hashlib
from dataclasses import replace

from elba_control.commands.tranche_admission import bind_verified_admission_evidence
from elba_world_runtime.identity import TypedRef


def ref(identity: str) -> TypedRef:
    return TypedRef("object", hashlib.sha256(identity.encode()).hexdigest(), identity, "1")


def valid_bundle(observations=None, statuses=None):
    names = (
        "execution_authority", "controller_runtime", "simulation_qualification",
        "branch", "run_profile", "input_checkpoint",
    )
    registry, inputs = bind_verified_admission_evidence(
        {name: ref(f"urn:elba:test:{name}") for name in names},
        verification_receipt_ref=ref("urn:elba:test:verification-receipt"),
        statuses=statuses,
    )
    return registry, replace(inputs, non_execution_observations=observations or {})
