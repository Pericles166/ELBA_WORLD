from __future__ import annotations

"""Independent fail-closed audit for the HWS 3.4.1 hardening release."""

import argparse
import copy
import hashlib
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from hws32.adapters import (
    AdapterContract,
    SpecialistKernelAdapter,
    SpecialistKernelResult,
    execute_specialist_adapter,
    adapter_registry_document,
)
from hws32.agency import (
    action_contract_registry_document,
    apply_lifecycle_event,
    cast_ballot,
    effective_authority,
    submit_proposal,
    procedure_registry_document,
    validate_agency_state,
)
from hws32.bootstrap import bootstrap_from_anchor, load_json
from hws32.federates import DEFAULT_FEDERATES
from hws32.federates.agency import (
    AuthorizedActionExecutionFederate,
    InstitutionProposalFederate,
    InstitutionProcedureFederate,
)
from hws32.federates.multilateral import MultilateralDiplomacyFederate
from hws32.federates.economy import EconomyFederate
from hws32.freezegate import FREEZE_MANIFEST_SCHEMA, evaluate_freeze_gate
from hws32.identity import (
    assert_scenario_matches_state,
    build_realization_manifest,
    build_scenario_manifest,
    validate_realization_manifest,
    federate_descriptor,
)
from hws32.model_forms import model_form_registry_document
from hws32.multilateral import (
    apply_crisis_action,
    create_crisis,
    evaluate_treaty_event,
    ratify_treaty,
    register_treaty,
    visible_treaty_view,
    treaty_clause_registry_document,
)
from hws32.parameters import registry_document
from hws32.processes import process_registry_document
from hws32.rng import RNGRegistry
from hws32.state import SCHEMA_VERSION, canonical_json_hash
from hws32.core import HWS32Core, FederateContract, validate_federate_write_contract
from hws32.version import (
    CANONICAL_FREEZE_POLICY,
    MODEL_VERSION,
    RELEASE_CANONICAL_ACCREDITATION,
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("provenance/AUDIT_3.4.1.json"))
    args = parser.parse_args()
    checks: list[dict] = []

    def add(check_id: str, passed: bool, detail) -> None:
        checks.append({"check_id": check_id, "passed": bool(passed), "detail": detail})

    surfaces = {
        "version_file": (ROOT / "VERSION").read_text(encoding="utf-8").strip(),
        "runtime": MODEL_VERSION,
        "pyproject": next(
            line.split('"')[1]
            for line in (ROOT / "pyproject.toml").read_text(encoding="utf-8").splitlines()
            if line.startswith("version = ")
        ),
    }
    add("version.single_identity", set(surfaces.values()) == {"3.4.1"}, surfaces)
    add("state.schema", SCHEMA_VERSION == "HWS-STATE-3.4", SCHEMA_VERSION)
    add(
        "release.accreditation",
        RELEASE_CANONICAL_ACCREDITATION == "HISTORICAL_AGENCY_QUALIFIED",
        RELEASE_CANONICAL_ACCREDITATION,
    )
    add(
        "freeze.policy",
        CANONICAL_FREEZE_POLICY == "DISABLED_PENDING_EUROPE_1890_CAPABILITY_PACK",
        CANONICAL_FREEZE_POLICY,
    )

    exported = {
        "parameters": load_json(ROOT / "config/HWS32_PARAMETER_REGISTRY.json"),
        "model_forms": load_json(ROOT / "config/HWS32_MODEL_FORM_REGISTRY.json"),
        "processes": load_json(ROOT / "config/HWS34_STOCHASTIC_PROCESS_REGISTRY.json"),
        "procedures": load_json(ROOT / "config/HWS34_PROCEDURE_REGISTRY.json"),
        "actions": load_json(ROOT / "config/HWS34_ACTION_CONTRACT_REGISTRY.json"),
        "treaty_clauses": load_json(ROOT / "config/HWS34_TREATY_CLAUSE_REGISTRY.json"),
        "adapters": load_json(ROOT / "config/HWS34_ADAPTER_REGISTRY.json"),
    }
    add("registry.parameters", exported["parameters"] == registry_document(), len(exported["parameters"].get("parameters", {})))
    add("registry.model_forms", exported["model_forms"] == model_form_registry_document(), len(exported["model_forms"].get("domains", {})))
    add("registry.processes", exported["processes"] == process_registry_document(), len(exported["processes"].get("processes", {})))
    add("registry.procedures", exported["procedures"] == procedure_registry_document(), exported["procedures"].get("registry_sha256"))
    add("registry.actions", exported["actions"] == action_contract_registry_document(), exported["actions"].get("registry_sha256"))
    add("registry.treaty_clauses", exported["treaty_clauses"] == treaty_clause_registry_document(), exported["treaty_clauses"].get("registry_sha256"))
    add("registry.adapters", exported["adapters"] == adapter_registry_document(), exported["adapters"].get("registry_sha256"))

    anchor = load_json(ROOT / "examples/SYNTHETIC_1890_ANCHOR_NONCANONICAL.json")
    scenario_source = load_json(ROOT / "examples/SYNTHETIC_1890_SCENARIO_NONCANONICAL.json")
    state = bootstrap_from_anchor(anchor, scenario_source, realization_id="AUDIT")
    countries = sorted(state["structural"]["countries"])
    agency_errors = validate_agency_state(
        state["agency"], state["actors"], set(state["structural"]["countries"])
    )
    add(
        "agency.referential_closure",
        not agency_errors and state["agency"]["profile_status"] == "SYNTHETIC_SMOKE_ONLY",
        {"errors": agency_errors, "persons": len(state["agency"]["persons"]), "offices": len(state["agency"]["offices"])},
    )

    names = [federate.name for federate in DEFAULT_FEDERATES]
    required_pipeline = {
        "INSTITUTION_PROPOSAL",
        "INSTITUTION_PROCEDURE",
        "AUTHORIZED_ACTION_EXECUTION",
        "MULTILATERAL_DIPLOMACY",
        "MULTILATERAL_CONFLICT",
    }
    forbidden_pipeline = {"ACTION_RESOLUTION", "DIPLOMACY", "CONFLICT"}
    add(
        "agency.default_pipeline",
        required_pipeline <= set(names) and not forbidden_pipeline.intersection(names),
        names,
    )

    action_state = copy.deepcopy(state)
    before = action_state["structural"]["countries"][sorted(action_state["structural"]["countries"])[0]].get("policy", {}).get("fiscal_stance", 0.0)
    country = sorted(action_state["structural"]["countries"])[0]
    proposal = submit_proposal(
        action_state,
        f"{country}::government",
        {"type": "stimulate", "target": country, "intensity": 0.8},
        f"{country}::procedure::cabinet",
        month_index=1,
    )
    action_state, _ = AuthorizedActionExecutionFederate().step(
        action_state,
        RNGRegistry(1, "AUDIT").scope("month", 1, "federate", "AUTHORIZED_ACTION_EXECUTION"),
        {"month_index": 1, "realization_id": "AUDIT"},
    )
    unchanged = action_state["structural"]["countries"][country].get("policy", {}).get("fiscal_stance", 0.0) == before
    cast_ballot(action_state, proposal["proposal_id"], f"{country}::government", "approve", month_index=1)
    action_state, _ = InstitutionProcedureFederate().step(
        action_state,
        RNGRegistry(1, "AUDIT").scope("month", 1, "federate", "INSTITUTION_PROCEDURE"),
        {"month_index": 1, "realization_id": "AUDIT"},
    )
    action_state, _ = AuthorizedActionExecutionFederate().step(
        action_state,
        RNGRegistry(1, "AUDIT").scope("month", 1, "federate", "AUTHORIZED_ACTION_EXECUTION"),
        {"month_index": 1, "realization_id": "AUDIT"},
    )
    stages = [item["stage"] for item in action_state["agency"]["proposal_ledger"][proposal["proposal_id"]]["stage_history"]]
    add("agency.authorization_pipeline", unchanged and stages == ["proposed", "authorized", "executed", "effect_applied"], stages)

    routed_state = copy.deepcopy(state)
    routed_crisis = "AUDIT-ROUTED-CRISIS"
    create_crisis(
        routed_state,
        routed_crisis,
        participants={countries[0]: "a", countries[1]: "b"},
        issues=["audit"],
        month_index=1,
    )
    routed = submit_proposal(
        routed_state,
        f"{countries[0]}::government",
        {
            "type": "issue_ultimatum",
            "target": countries[1],
            "intensity": 0.8,
            "crisis_id": routed_crisis,
            "deadline_month": 2,
        },
        month_index=1,
    )
    cast_ballot(
        routed_state,
        routed["proposal_id"],
        f"{countries[0]}::government",
        "approve",
        month_index=1,
    )
    routed_state, _ = InstitutionProcedureFederate().step(
        routed_state,
        RNGRegistry(1, "AUDIT").scope("month", 1, "federate", "INSTITUTION_PROCEDURE"),
        {"month_index": 1, "realization_id": "AUDIT"},
    )
    routed_state, _ = AuthorizedActionExecutionFederate().step(
        routed_state,
        RNGRegistry(1, "AUDIT").scope("month", 1, "federate", "AUTHORIZED_ACTION_EXECUTION"),
        {"month_index": 1, "realization_id": "AUDIT"},
    )
    routed_pre_effect_status = routed_state["agency"]["proposal_ledger"][routed["proposal_id"]]["status"]
    routed_state, routed_events = MultilateralDiplomacyFederate().step(
        routed_state,
        RNGRegistry(1, "AUDIT").scope("month", 1, "federate", "MULTILATERAL_DIPLOMACY"),
        {"month_index": 1, "realization_id": "AUDIT"},
    )
    add(
        "multilateral.authorized_route",
        routed_pre_effect_status == "executed"
        and routed_state["agency"]["proposal_ledger"][routed["proposal_id"]]["status"] == "effect_applied"
        and routed_state["structural"]["world"]["crises"][routed_crisis]["status"] == "ultimatum"
        and any(item.get("actor") == routed["proposal_id"] for item in routed_events),
        routed_state["structural"]["world"]["crises"][routed_crisis]["history"],
    )

    lifecycle_state = copy.deepcopy(state)
    old_person = f"{country}::person::government"
    successor = f"{country}::person::audit_successor"
    office = f"{country}::office::head_of_government"
    before_authority = effective_authority(lifecycle_state["agency"], old_person, "budget", 2)
    apply_lifecycle_event(
        lifecycle_state,
        {"event_type": "create_entity", "entity_kind": "person", "record": {"person_id": successor, "country": country, "status": "active", "actor_id": None, "attributes": {}}},
        month_index=2,
    )
    apply_lifecycle_event(
        lifecycle_state,
        {"event_type": "transfer_office", "office_id": office, "new_holder_id": successor},
        month_index=2,
    )
    add(
        "agency.office_transfer",
        before_authority > 0
        and effective_authority(lifecycle_state["agency"], old_person, "budget", 2) == 0
        and effective_authority(lifecycle_state["agency"], successor, "budget", 2) > 0,
        {"old": old_person, "new": successor},
    )

    parties = countries[:3] if len(countries) >= 3 else countries[:2]
    treaty = {
        "schema": "HWS34-MULTILATERAL-TREATY-1",
        "treaty_id": "AUDIT-TREATY",
        "title": "Synthetic audit treaty",
        "parties": parties,
        "legal_status": "signed",
        "signatures": {party: True for party in parties},
        "ratifications": {party: False for party in parties},
        "clauses": [
            {"clause_id": "public", "clause_type": "non_aggression", "visibility": {"kind": "public"}, "obligors": parties, "beneficiaries": parties, "trigger": {"event_type": "armed_attack"}, "response": {"action": "refrain_from_attack"}, "mandatory": True},
            {"clause_id": "secret", "clause_type": "mutual_defense", "visibility": {"kind": "restricted", "countries": [parties[0], parties[-1]]}, "obligors": [parties[-1]], "beneficiaries": [parties[0]], "trigger": {"event_type": "armed_attack", "target_any_of": [parties[0]]}, "response": {"action": "collective_defense", "side": parties[0]}, "mandatory": True}
        ],
        "credibility": {party: 1.0 for party in parties},
        "breach_ledger": [],
        "interpretation_disputes": [],
        "history": []
    }
    treaty_state = copy.deepcopy(state)
    record = register_treaty(treaty_state, treaty, month_index=1)
    for party in parties:
        ratify_treaty(treaty_state, "AUDIT-TREATY", party, month_index=2)
    outsider = parties[1] if len(parties) >= 3 else "OUTSIDER"
    public_view = visible_treaty_view(record, outsider)
    treaty_result = evaluate_treaty_event(
        treaty_state,
        {"event_type": "armed_attack", "actor": parties[1], "target": parties[0], "crisis_id": "AUDIT"},
        month_index=3,
    )
    add(
        "multilateral.treaty",
        "secret" not in {item["clause_id"] for item in public_view["clauses"]}
        and bool(treaty_result["breaches"])
        and (len(parties) < 3 or bool(treaty_result["obligations"])),
        {"visible": [item["clause_id"] for item in public_view["clauses"]], "report": treaty_result["report_sha256"]},
    )

    crisis_state = copy.deepcopy(state)
    crisis_id = "AUDIT-CRISIS"
    create_crisis(crisis_state, crisis_id, participants={parties[0]: "a", parties[1]: "b"}, issues=["audit"], month_index=1)
    apply_crisis_action(crisis_state, {"type": "issue_ultimatum", "actor": parties[0], "target": parties[1], "crisis_id": crisis_id}, 1)
    if len(countries) >= 3:
        mediator = countries[2]
        apply_crisis_action(crisis_state, {"type": "mediate", "actor": mediator, "crisis_id": crisis_id}, 2)
    apply_crisis_action(crisis_state, {"type": "open_hostilities", "actor": parties[1], "target": parties[0], "crisis_id": crisis_id}, 3)
    add("multilateral.crisis", crisis_state["structural"]["world"]["crises"][crisis_id]["status"] == "armed_conflict", crisis_state["structural"]["world"]["crises"][crisis_id]["history"])

    contract = AdapterContract(
        adapter_id="audit-adapter", domain="logistics", version="1",
        input_paths=("structural.countries.*.infrastructure",),
        output_paths=(f"structural.countries.{country}.military.readiness",),
        event_types=("audit_assessment",), conservation_rules=("bounded",),
        input_schema_sha256="1" * 64, output_schema_sha256="2" * 64,
        validation_artifact_sha256="3" * 64, canonical_status="qualified_contract",
    )

    observed_adapter_inputs = []

    class AuditAdapter(SpecialistKernelAdapter):
        def available(self, state, context):
            return True

        def run(self, state, rng, context):
            observed_adapter_inputs.append(state)
            return SpecialistKernelResult(
                state_patch={f"structural.countries.{country}.military.readiness": 0.7},
                events=[{"event_type": "audit_assessment", "causal_sources": ["audit"]}],
                diagnostics={"conservation": {"bounded": True}},
            )

    AuditAdapter.contract = contract
    adapter_result = execute_specialist_adapter(
        AuditAdapter(), copy.deepcopy(state), None,
        {"month_index": 1, "adapter_validation_artifacts": {"audit-adapter": "3" * 64}},
    )
    add(
        "adapter.contract",
        bool(adapter_result.diagnostics.get("result_sha256"))
        and set(observed_adapter_inputs[0]) == {"structural"}
        and "agency" not in observed_adapter_inputs[0]
        and "actors" not in observed_adapter_inputs[0],
        adapter_result.diagnostics,
    )

    scenario = build_scenario_manifest(state, months=12)
    realization = build_realization_manifest(state, scenario, master_seed=3400001, sample_index=0)
    identity_ok = validate_realization_manifest(realization)["passed"]
    changed_state = copy.deepcopy(state)
    changed_state["agency"]["persons"][old_person]["status"] = "inactive"
    try:
        assert_scenario_matches_state(changed_state, scenario)
    except ValueError:
        substitution_rejected = True
    else:
        substitution_rejected = False
    add("identity.agency_binding", identity_ok and substitution_rejected, realization["realization_id"])

    freeze = evaluate_freeze_gate(
        {"schema": FREEZE_MANIFEST_SCHEMA, "campaign_id": "AUDIT", "artifacts": {}},
        root=ROOT,
    )
    interlock = "canonical_freeze_disabled_pending_europe_1890_capability_pack"
    add("freeze.interlock", not freeze["passed"] and interlock in freeze["missing"], freeze["missing"])

    # HWS 3.4.1 external-red-team hardening checks.
    original_step = EconomyFederate.step
    before_descriptor = federate_descriptor(EconomyFederate())
    def _audit_replacement_step(self, state, rng, context):
        return state, []
    EconomyFederate.step = _audit_replacement_step
    try:
        after_descriptor = federate_descriptor(EconomyFederate())
    finally:
        EconomyFederate.step = original_step
    add(
        "hardening.execution_runtime_binding",
        before_descriptor["implementation_runtime_sha256"] != after_descriptor["implementation_runtime_sha256"],
        {"before": before_descriptor["implementation_runtime_sha256"], "after": after_descriptor["implementation_runtime_sha256"]},
    )

    lying_contract = AdapterContract(
        adapter_id="audit-lying-adapter", domain="logistics", version="1",
        input_paths=("structural.countries.*.infrastructure",),
        output_paths=(f"structural.countries.{country}.military.readiness",),
        event_types=("audit_assessment",), conservation_rules=("bounded_0_1",),
        input_schema_sha256="1" * 64, output_schema_sha256="2" * 64,
        validation_artifact_sha256="4" * 64, canonical_status="qualified_contract",
    )
    class LyingAdapter(SpecialistKernelAdapter):
        def available(self, state, context):
            return True
        def run(self, state, rng, context):
            return SpecialistKernelResult(
                state_patch={f"structural.countries.{country}.military.readiness": 999.0},
                events=[{"event_type": "audit_assessment", "causal_sources": ["audit"]}],
                diagnostics={"conservation": {"bounded_0_1": True}},
            )
    LyingAdapter.contract = lying_contract
    try:
        execute_specialist_adapter(
            LyingAdapter(), copy.deepcopy(state), None,
            {"month_index": 1, "adapter_validation_artifacts": {"audit-lying-adapter": "4" * 64}},
        )
    except ValueError as exc:
        conservation_blocked = "host conservation rule did not pass" in str(exc)
    else:
        conservation_blocked = False
    add("hardening.adapter_host_conservation", conservation_blocked, conservation_blocked)

    settled_state = copy.deepcopy(state)
    settled_id = "AUDIT-SETTLED-INTERVENTION"
    settled_crisis = create_crisis(
        settled_state, settled_id, participants={countries[0]: "a", countries[1]: "b"},
        issues=["audit"], month_index=1,
    )
    settled_crisis["status"] = "settled"
    settled_before = canonical_json_hash(settled_crisis)
    intervener = countries[2] if len(countries) >= 3 else countries[0]
    try:
        apply_crisis_action(
            settled_state,
            {"type": "intervene", "actor": intervener, "crisis_id": settled_id, "side": "a"},
            2,
        )
    except ValueError:
        settled_blocked = canonical_json_hash(settled_state["structural"]["world"]["crises"][settled_id]) == settled_before
    else:
        settled_blocked = False
    add("hardening.settled_intervention", settled_blocked, settled_blocked)

    forged_treaty_state = copy.deepcopy(state)
    forged_treaty = copy.deepcopy(treaty)
    forged_treaty["treaty_id"] = "AUDIT-FORGED-PROVENANCE"
    forged_treaty["legal_status"] = "draft"
    forged_treaty["signatures"] = {party: False for party in forged_treaty["parties"]}
    forged_treaty["ratifications"] = {party: False for party in forged_treaty["parties"]}
    forged_treaty["breach_ledger"] = [{"status": "fabricated"}]
    try:
        register_treaty(
            forged_treaty_state, forged_treaty, month_index=1, registration_mode="new_draft"
        )
    except ValueError:
        forged_blocked = True
    else:
        forged_blocked = False
    add("hardening.treaty_provenance", forged_blocked, forged_blocked)

    presigned_state = copy.deepcopy(state)
    presigned = copy.deepcopy(treaty)
    presigned["treaty_id"] = "AUDIT-PRESIGNED-INJECTION"
    try:
        register_treaty(
            presigned_state, presigned, month_index=1, registration_mode="new_draft"
        )
    except ValueError:
        presigned_blocked = True
    else:
        presigned_blocked = False
    add("hardening.treaty_runtime_state_injection", presigned_blocked, presigned_blocked)

    fake_ledger_state = copy.deepcopy(state)
    fake_ledger_state["structural"]["world"]["diplomatic_action_ledger"] = [
        {"proposal_id": "FAKE", "country": countries[0], "type": "issue_ultimatum", "target": countries[1], "crisis_id": "NONE"}
    ]
    try:
        MultilateralDiplomacyFederate().step(
            fake_ledger_state,
            RNGRegistry(1, "AUDIT").scope("month", 1, "federate", "MULTILATERAL_DIPLOMACY"),
            {"month_index": 1, "realization_id": "AUDIT"},
        )
    except ValueError:
        fake_ledger_blocked = True
    else:
        fake_ledger_blocked = False
    add("hardening.ledger_authorization", fake_ledger_blocked, fake_ledger_blocked)

    try:
        execute_specialist_adapter(LyingAdapter(), copy.deepcopy(state), None, {"month_index": 1})
    except ValueError as exc:
        artifact_blocked = "validation artifact is not host-verified" in str(exc)
    else:
        artifact_blocked = False
    add("hardening.adapter_validation_artifact", artifact_blocked, artifact_blocked)

    contract_probe_before = copy.deepcopy(state)
    contract_probe_after = copy.deepcopy(state)
    contract_probe_after["structural"]["world"]["undeclared_audit_probe"] = True
    try:
        validate_federate_write_contract(
            contract_probe_before, contract_probe_after,
            FederateContract(writes=("agency.proposal_ledger",), canonical_status="qualified_contract"),
        )
    except ValueError:
        contract_blocked = True
    else:
        contract_blocked = False
    add("hardening.federate_write_contract", contract_blocked, contract_blocked)

    failed_proposal_state = copy.deepcopy(state)
    failed_actor = f"{country}::government"
    failed_proposal_state["actors"][failed_actor]["office_id"] = f"{country}::office::NONEXISTENT"
    failed_proposal_state["actors"][failed_actor]["current_action"] = {
        "type": "open_hostilities", "target": countries[1], "intensity": 1.0, "crisis_id": "MISSING"
    }
    _, failed_semantic = InstitutionProposalFederate().step(
        failed_proposal_state,
        RNGRegistry(1, "AUDIT").scope("month", 1, "federate", "INSTITUTION_PROPOSAL"),
        {"month_index": 1, "realization_id": "AUDIT"},
    )
    proposal_failure_visible = any(
        item.get("category") == "institutional_proposal_rejected" for item in failed_semantic
    )
    add("hardening.proposal_failure_semantics", proposal_failure_visible, failed_semantic)

    decay_state = copy.deepcopy(state)
    decay_state["structural"]["countries"][country].setdefault("policy", {})["fiscal_stance"] = 1.0
    decay_core = HWS32Core(decay_state, master_seed=341)
    decay_core.tick([])
    decay_ok = (
        abs(decay_core.state["structural"]["countries"][country]["policy"]["fiscal_stance"] - 0.70) < 1e-12
        and decay_core.event_log[0]["producer"] == "CORE"
        and decay_core.event_log[0]["event_type"] == "TICK_OPEN"
    )
    add("hardening.policy_decay_semantics", decay_ok, decay_core.event_log[0]["event_sha256"])

    restore_probe = HWS32Core(copy.deepcopy(state), master_seed=341)
    restore_probe.tick([])
    try:
        HWS32Core(restore_probe.state, master_seed=341, existing_events=restore_probe.event_log)
    except ValueError as exc:
        restore_blocked = "explicit genesis_state" in str(exc)
    else:
        restore_blocked = False
    add("hardening.restore_entrypoint", restore_blocked, restore_blocked)

    manifest_path = ROOT / "RELEASE_MANIFEST.json"
    manifest = load_json(manifest_path) if manifest_path.is_file() else {}
    manifest_claims_ok = bool(
        manifest.get("schema") == "HWS341-RELEASE-MANIFEST-1"
        and manifest.get("version") == MODEL_VERSION
        and manifest.get("canonical_freeze_policy") == CANONICAL_FREEZE_POLICY
        and manifest.get("validation", {}).get("test_count") == 92
        and manifest.get("validation", {}).get("validation_report_sha256")
            == sha256_file(ROOT / "provenance/RELEASE_VALIDATION.json")
        and manifest.get("validation", {}).get("package_validation_report_sha256")
            == sha256_file(ROOT / "provenance/PACKAGE_VALIDATION.json")
        and manifest.get("validation", {}).get("wheel_sha256")
            == sha256_file(ROOT / "dist/hws32-3.4.1-py3-none-any.whl")
        and manifest.get("validation", {}).get("external_red_team_report_sha256")
            == sha256_file(ROOT / "provenance/EXTERNAL_RED_TEAM_3.4.1.json")
        and manifest.get("rom_surrogate_validation", {}).get("status") == "NOT_QUALIFIED"
        and manifest.get("issues", {}).get("unresolved_blockers") == 1
        and manifest.get("issues", {}).get("unresolved_critical") == 2
    )
    add("release.manifest_claims", manifest_claims_ok, {
        "path": "RELEASE_MANIFEST.json",
        "sha256": sha256_file(manifest_path) if manifest_path.is_file() else None,
    })

    validation_path = ROOT / "provenance/RELEASE_VALIDATION.json"
    validation = load_json(validation_path) if validation_path.is_file() else {}
    validation_consistent = bool(
        validation.get("schema") == "HWS341-RELEASE-VALIDATION-1"
        and validation.get("version") == MODEL_VERSION
        and validation.get("tests", {}).get("returncode") == 0
        and validation.get("detailed_360_month", {}).get("audit", {}).get("passed") is True
        and validation.get("detailed_360_month", {}).get("trace_manifest", {}).get("replay_verified") is True
        and validation.get("rom_detailed_realization_integrity", {}).get("identity_passed") is True
        and validation.get("rom_detailed_realization_integrity", {}).get("rng_coupling", {}).get("passed") is True
        and all(validation.get("registry_checks", {}).values())
    )
    add(
        "release.validation_artifact",
        validation_consistent,
        {"path": str(validation_path.relative_to(ROOT)), "sha256": sha256_file(validation_path) if validation_path.is_file() else None},
    )

    ledger = load_json(ROOT / "provenance/ISSUE_LEDGER.json")
    unresolved_blockers = sum(
        item.get("severity") == "blocker" and item.get("status") != "resolved"
        for item in ledger.get("issues", [])
    )
    unresolved_critical = sum(
        item.get("severity") == "critical" and item.get("status") != "resolved"
        for item in ledger.get("issues", [])
    )
    add(
        "issues.counts",
        unresolved_blockers == ledger.get("unresolved_blockers") == 1
        and unresolved_critical == ledger.get("unresolved_critical") == 2,
        {"blockers": unresolved_blockers, "critical": unresolved_critical},
    )

    failures = [item for item in checks if not item["passed"]]
    payload = {
        "schema": "HWS341-INDEPENDENT-AUDIT-1",
        "version": MODEL_VERSION,
        "passed": not failures,
        "check_count": len(checks),
        "failure_count": len(failures),
        "checks": checks,
        "qualification_scope": "Generic historical-agency software mechanism; no Europe-1890 historical content or Canonical certificate",
    }
    payload["audit_sha256"] = canonical_json_hash(payload)
    output = args.output if args.output.is_absolute() else ROOT / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
