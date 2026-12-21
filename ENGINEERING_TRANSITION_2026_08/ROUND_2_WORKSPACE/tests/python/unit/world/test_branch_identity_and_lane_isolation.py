from __future__ import annotations

from pathlib import Path

import pytest

from elba_world_runtime.branches import BranchManifest,BranchRegistry
from elba_world_runtime.contracts import SchemaRegistry
from .helpers import instant,ref


def branch(identity,lane,parent=None,realization="r",claims=(),intervention=None):
    return BranchManifest(identity,lane,parent,ref("checkpoint"),instant(),intervention,realization,"1"*64,ref("rng-policy"),"3","3","3","test",claims,(),ref("authority"))


def test_branch_identity_and_lane_isolation():
    actual=branch("actual","ACTUAL",claims=("most probable historical realization",));registry=BranchRegistry((actual,));counter=branch("cf","COUNTERFACTUAL","actual","cf-r")
    registry.add(counter);assert registry.get("cf").lane=="COUNTERFACTUAL"
    with pytest.raises(ValueError,match="immutable"):registry.add(counter)
    schemas=SchemaRegistry(Path(__file__).resolve().parents[4]/"contracts"/"v3")
    schemas.validate("https://schemas.elba.world/v3/world/branch-manifest.schema.json",actual.to_dict())
    assert actual.to_dict()["fork_time"]["uncertainty"] == {}
    assert not registry.claim_allowed("actual","most probable historical realization")
    assert registry.claim_allowed("actual","most probable historical realization",calibration_ref=ref("calibration"))
    ensemble=branch("ensemble","ENSEMBLE","actual","ensemble-r",("calibrated historical probability",))
    registry.add(ensemble)
    assert not registry.claim_allowed("ensemble","calibrated historical probability")
    assert registry.claim_allowed("ensemble","calibrated historical probability",calibration_ref=ref("calibration"))
    for lane in ("BENCHMARK","SENSITIVITY"):
        registry.add(branch(lane.casefold(),lane,"actual",f"{lane.casefold()}-r"))
    intervention=branch("intervention","INTERVENTION","actual","intervention-r",intervention=ref("intervention"))
    registry.add(intervention)
    assert {item.lane for item in registry.manifests.values()} == {"ACTUAL","ENSEMBLE","COUNTERFACTUAL","BENCHMARK","SENSITIVITY","INTERVENTION"}
    with pytest.raises(ValueError,match="parent branch unresolved"):
        BranchRegistry((branch("orphan","COUNTERFACTUAL","missing","orphan-r"),))
    with pytest.raises(ValueError,match="intervention record"):
        branch("intervention","INTERVENTION","actual","intervention-r")


def test_actual_rerun_nonreplacement():
    registry=BranchRegistry((branch("actual","ACTUAL"),))
    with pytest.raises(ValueError,match="Actual rerun"):registry.add(branch("actual-rerun","ACTUAL",realization="r"))
