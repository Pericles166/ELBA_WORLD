from __future__ import annotations

from dataclasses import replace

from elba_control.adapters.tranchectl import LEGACY_TRANCHE_EVIDENCE
from elba_control.commands.tranche_admission import (
    AdmissionEvidenceRegistry,
    evaluate_successor_tranche_admission,
    qualification_gate,
)
from elba_control.commands.operations import OperationsCommandGateway
from elba_control.protocol.errors import ControlError
from elba_world_runtime.canonical_json import canonical_sha256

from ._admission import ref, valid_bundle


def test_ehs_source_ecology_and_publication_have_no_grant_or_veto_effect():
    registry, base = valid_bundle()
    variants = (
        {},
        {"EHS": "ABSENT", "SOURCE_ECOLOGY": "ABSENT"},
        {"EHS": "UNAVAILABLE", "SOURCE_ECOLOGY": "STALE"},
        {"EHS": "HASH_DIFFERENT", "SOURCE_ECOLOGY": "HASH_DIFFERENT", "PUBLICATION": "DENIED"},
    )
    decisions = [
        evaluate_successor_tranche_admission(replace(base, non_execution_observations=value), registry)
        for value in variants
    ]
    assert all(item.decision == "ALLOW" for item in decisions)
    assert len({item.binding_sha256 for item in decisions}) == 1


def test_each_required_registry_reference_denies_independently():
    registry, base = valid_bundle()
    for field in (
        "execution_authority_ref", "controller_runtime_ref", "simulation_qualification_ref",
        "branch_ref", "run_profile_ref", "input_checkpoint_ref",
    ):
        decision = evaluate_successor_tranche_admission(replace(base, **{field: ref(f"urn:elba:unresolved:{field}")}), registry)
        assert decision.decision == "DENY"
        assert any("UNRESOLVED" in reason for reason in decision.reason_keys)


def test_wire_shape_has_refs_not_validity_booleans():
    registry, base = valid_bundle()
    wire = {
        "execution_authority_ref": base.execution_authority_ref.to_dict(),
        "controller_runtime_ref": base.controller_runtime_ref.to_dict(),
        "simulation_qualification_ref": base.simulation_qualification_ref.to_dict(),
        "branch_ref": base.branch_ref.to_dict(),
        "run_profile_ref": base.run_profile_ref.to_dict(),
        "input_checkpoint_ref": base.input_checkpoint_ref.to_dict(),
        "non_execution_observations": {"EHS": "READY"},
    }
    parsed = type(base).from_dict(wire)
    assert evaluate_successor_tranche_admission(parsed, registry).decision == "ALLOW"
    for name in tuple(wire):
        if name.endswith("_ref"):
            wire[name] = {"identity": name, "sha256": "0" * 64, "valid": True}
            break
    try:
        type(base).from_dict(wire)
    except Exception:
        pass
    else:
        raise AssertionError("self-attested admission boolean was accepted")


def test_nonexecution_qualification_cannot_veto_progression():
    registry, base = valid_bundle()
    allowed, reasons = qualification_gate(
        simulation_qualification_ref=base.simulation_qualification_ref,
        registry=registry,
        non_execution_profiles={
            "Historical World": "SUSPENDED", "Causal Model": "FAILED",
            "EHS": "MISSING", "Historiographical Product": "EXPIRED",
        },
    )
    assert allowed
    assert len(reasons) == 4
    missing, _ = qualification_gate(
        simulation_qualification_ref=ref("urn:elba:missing:simulation"),
        registry=AdmissionEvidenceRegistry(),
        non_execution_profiles={},
    )
    assert not missing


def test_exact_legacy_evidence_hashes_are_preserved():
    assert LEGACY_TRANCHE_EVIDENCE["tranchectl"][1] == "3b446f98512ae828b973193ea70ba814f49a98c0b87d7bd1cf7f7fce11aa5253"
    assert LEGACY_TRANCHE_EVIDENCE["parent_authority"][1] == "0a454f3cc5d9239737b57af63d92debaab196cd6eebe9a1925e91234bc3c890f"


def test_world_start_dry_run_has_exact_successor_store_plan_and_commit_recomputes_it():
    registry, inputs = valid_bundle()

    class Runtime:
        calls = 0

        def submit_execution(self, request):
            self.calls += 1
            return {"execution_ref": ref("urn:elba:test:execution").to_dict()}

    runtime = Runtime()
    gateway = OperationsCommandGateway(runtime, admission_registry=registry)
    request = {"admission": {name + "_ref": item.to_dict() for name, item in inputs.references().items()}}
    target = ref("urn:elba:test:successor-subject").to_dict()
    dry = gateway.start(inputs, request, target_subject_ref=target, dry_run=True)
    assert dry["write_plan"]["boundary_id"] == "SUCCESSOR_EXECUTION_STORE"
    assert dry["write_plan_hash"] == canonical_sha256(dry["write_plan"])
    try:
        gateway.start(inputs, request, target_subject_ref=target, dry_run=False, confirmed_write_plan_hash="0" * 64)
    except ControlError as exc:
        assert exc.descriptor.reason_key == "WRITE_PLAN_CHANGED"
    else:
        raise AssertionError("changed successor plan was accepted")
    assert runtime.calls == 0
    committed = gateway.start(
        inputs,
        request,
        target_subject_ref=target,
        dry_run=False,
        confirmed_write_plan_hash=dry["write_plan_hash"],
    )
    assert committed["status"] == "ACCEPTED"
    assert runtime.calls == 1
