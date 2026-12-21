from __future__ import annotations

"""Independent fail-closed audit for the HWS 3.5.0 Core candidate."""

import argparse
import copy
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from hws32.agency import (
    PROCEDURE_SEMANTICS_COMPOUND,
    PROCEDURE_SEMANTICS_LEGACY,
    apply_authorized_action,
    cast_ballot,
    cast_member_consent,
    evaluate_proposal,
    submit_proposal,
)
from hws32.bootstrap import bootstrap_from_anchor, load_json
from hws32.checkpoint import restore_core, write_checkpoint
from hws32.core import HWS32Core
from hws32.federates.agency import (
    AuthorizedActionExecutionFederate,
    InstitutionProcedureFederate,
)
from hws32.freezegate import FreezeGateError, freeze_certificate
from hws32.migration import migrate_hws341_state
from hws32.state import canonical_json_hash
from hws32.temporal import add_exact_days
from hws32.version import (
    CANONICAL_FREEZE_POLICY,
    MODEL_VERSION,
    RELEASE_CANONICAL_ACCREDITATION,
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _ratio(numerator: int, denominator: int) -> dict:
    return {"numerator": numerator, "denominator": denominator}


def _base_state() -> dict:
    anchor = {
        "schema_version": "HWS32-ANCHOR-1",
        "canonical": False,
        "freeze_point": "1890-01-31T24:00:00",
        "major_states": {"A": {}, "B": {}},
    }
    priors = {
        "scenario_id": "HWS350-INDEPENDENT-AUDIT-FIXTURE",
        "countries": {
            "A": {
                "demography": {
                    "population": 1_000_000,
                    "age_cohorts": {
                        "0-14": 300_000,
                        "15-64": 630_000,
                        "65+": 70_000,
                    },
                },
                "economy": {"real_gdp": 100.0, "capital_stock": 250.0},
            },
            "B": {
                "demography": {
                    "population": 1_200_000,
                    "age_cohorts": {
                        "0-14": 360_000,
                        "15-64": 756_000,
                        "65+": 84_000,
                    },
                },
                "economy": {"real_gdp": 92.0, "capital_stock": 225.0},
            },
        },
        "world": {
            "diplomatic_edges": [
                {
                    "a": "A",
                    "b": "B",
                    "trust": 0.52,
                    "threat": 0.25,
                    "territorial_dispute": 0.05,
                }
            ],
            "trade_edges": [
                {
                    "a": "A",
                    "b": "B",
                    "distance": 500,
                    "relation": 0.72,
                    "openness": 0.80,
                    "scale": 0.03,
                }
            ],
            "migration_edges": [
                {"from": "B", "to": "A", "distance": 500, "openness": 0.5}
            ],
        },
    }
    return bootstrap_from_anchor(anchor, priors, realization_id="AUDIT-HWS350")


def _install_compound(
    state: dict,
    *,
    procedure_id: str = "A::procedure::audit_compound",
    lifecycle_days: int | None = None,
    consent: bool = False,
    duplicate_first_member: bool = False,
) -> tuple[str, list[str]]:
    agency = state["agency"]
    actor_ids = ["A::government", "A::military", "A::opposition"]
    office_ids = [state["actors"][actor]["office_id"] for actor in actor_ids]
    delegate = copy.deepcopy(state["actors"]["A::government"])
    delegate.update(
        {
            "actor_id": "A::audit_delegate_four",
            "role": "delegate",
            "person_id": "A::person::audit_delegate_four",
            "office_id": "A::office::audit_delegate_four",
        }
    )
    state["actors"][delegate["actor_id"]] = delegate
    agency["persons"][delegate["person_id"]] = {
        "person_id": delegate["person_id"],
        "country": "A",
        "status": "active",
        "actor_id": delegate["actor_id"],
        "attributes": {},
    }
    agency["offices"][delegate["office_id"]] = {
        "office_id": delegate["office_id"],
        "country": "A",
        "status": "active",
        "institution_id": "A::institution::legislature",
        "holder_id": delegate["person_id"],
        "history": [{"month_index": 0, "holder_id": delegate["person_id"]}],
    }
    actor_ids.append(delegate["actor_id"])
    office_ids.append(delegate["office_id"])
    member_ids = ["AUDIT-MEMBER-1", "AUDIT-MEMBER-2", "AUDIT-MEMBER-3", "AUDIT-MEMBER-4"]
    office_member = dict(zip(office_ids, member_ids, strict=True))
    if duplicate_first_member:
        duplicate = copy.deepcopy(delegate)
        duplicate.update(
            {
                "actor_id": "A::audit_delegate_one_b",
                "person_id": "A::person::audit_delegate_one_b",
                "office_id": "A::office::audit_delegate_one_b",
            }
        )
        state["actors"][duplicate["actor_id"]] = duplicate
        agency["persons"][duplicate["person_id"]] = {
            "person_id": duplicate["person_id"],
            "country": "A",
            "status": "active",
            "actor_id": duplicate["actor_id"],
            "attributes": {},
        }
        agency["offices"][duplicate["office_id"]] = {
            "office_id": duplicate["office_id"],
            "country": "A",
            "status": "active",
            "institution_id": "A::institution::legislature",
            "holder_id": duplicate["person_id"],
            "history": [{"month_index": 0, "holder_id": duplicate["person_id"]}],
        }
        actor_ids.append(duplicate["actor_id"])
        office_ids.append(duplicate["office_id"])
        office_member[duplicate["office_id"]] = member_ids[0]
    agency["members"] = {
        member_id: {
            "member_id": member_id,
            "country": "A",
            "status": "active",
            "offices": sorted(
                office for office, resolved in office_member.items() if resolved == member_id
            ),
            "consent_offices": sorted(
                office for office, resolved in office_member.items() if resolved == member_id
            ),
        }
        for member_id in member_ids
    }
    procedure = {
        "procedure_id": procedure_id,
        "country": "A",
        "status": "active",
        "institution_id": "A::institution::legislature",
        "family": "parliamentary_vote",
        "procedure_semantics": PROCEDURE_SEMANTICS_COMPOUND,
        "conjunction": "ALL",
        "eligible_offices": office_ids,
        "eligible_members": member_ids,
        "member_identity_by_office": office_member,
        "member_vote_weights": {
            member_ids[0]: _ratio(2, 5),
            member_ids[1]: _ratio(3, 10),
            member_ids[2]: _ratio(1, 5),
            member_ids[3]: _ratio(1, 10),
        },
        "threshold_clauses": [
            {
                "clause_id": "AUDIT-WEIGHT-2-3",
                "basis": "APPROVAL_WEIGHT",
                "denominator": "ELIGIBLE",
                "threshold": _ratio(2, 3),
            },
            {
                "clause_id": "AUDIT-COUNT-2-3",
                "basis": "APPROVING_MEMBER_COUNT",
                "denominator": "ELIGIBLE",
                "threshold": _ratio(2, 3),
            },
        ],
        "authorized_scopes": ["legislation"],
    }
    if consent:
        procedure["affected_member_consent"] = {
            "mode": "REQUIRED",
            "conjunction": "ALL",
            "protected_target_types": ["generic_protected_change"],
        }
    if lifecycle_days is not None:
        procedure["authorization_lifecycle"] = {
            "mode": "TEMPORARY",
            "validity": {"unit": "DAY", "value": lifecycle_days},
            "ratification_procedure_id": "A::procedure::audit_normal",
            "tie_break": "EXPIRY_BEFORE_RATIFICATION_AT_EQUAL_INSTANT",
        }
    agency["procedures"][procedure_id] = procedure
    return procedure_id, actor_ids


def _proposal(state: dict, procedure_id: str, actors: list[str], decisions: list[str], action=None):
    record = submit_proposal(
        state,
        "A::government",
        action or {"type": "reform", "target": "A", "intensity": 0.2},
        procedure_id,
        month_index=int(state["runtime"]["month_index"]),
    )
    for actor_id, decision in zip(actors, decisions, strict=False):
        cast_ballot(
            state,
            record["proposal_id"],
            actor_id,
            decision,
            month_index=int(state["runtime"]["month_index"]),
        )
    return record


def _case(decisions: list[str]) -> dict:
    state = _base_state()
    procedure_id, actors = _install_compound(state)
    proposal = _proposal(state, procedure_id, actors, decisions)
    return evaluate_proposal(state, proposal["proposal_id"], month_index=0)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "provenance" / "AUDIT_3.5.0.json",
    )
    args = parser.parse_args()
    checks: list[dict] = []

    def add(check_id: str, passed: bool, evidence) -> None:
        checks.append({"check_id": check_id, "passed": bool(passed), "evidence": evidence})

    surfaces = {
        "VERSION": (ROOT / "VERSION").read_text(encoding="utf-8").strip(),
        "runtime": MODEL_VERSION,
        "pyproject": next(
            line.split('"')[1]
            for line in (ROOT / "pyproject.toml").read_text(encoding="utf-8").splitlines()
            if line.startswith("version = ")
        ),
    }
    add("identity.single_version", set(surfaces.values()) == {"3.5.0"}, surfaces)
    add(
        "status.candidate_not_authoritative",
        RELEASE_CANONICAL_ACCREDITATION
        == "TECHNICALLY_QUALIFIED_CANDIDATE_PENDING_GOVERNANCE",
        RELEASE_CANONICAL_ACCREDITATION,
    )
    add(
        "freeze.disabled",
        CANONICAL_FREEZE_POLICY == "DISABLED_PENDING_EUROPE_1890_CAPABILITY_PACK",
        CANONICAL_FREEZE_POLICY,
    )
    try:
        freeze_certificate({})
        freeze_blocked = False
        freeze_detail = "certificate unexpectedly issued"
    except FreezeGateError as exc:
        freeze_blocked = True
        freeze_detail = str(exc)
    add("freeze.certificate_impossible", freeze_blocked, freeze_detail)

    weight_only = _case(["approve", "approve"])
    add(
        "compound.weight_pass_count_fail_rejects",
        [item["passed"] for item in weight_only["threshold_clauses"]] == [True, False]
        and weight_only["decision"] == "rejected",
        weight_only,
    )
    count_only = _case(["reject", "approve", "approve", "approve"])
    add(
        "compound.count_pass_weight_fail_rejects",
        [item["passed"] for item in count_only["threshold_clauses"]] == [False, True]
        and count_only["decision"] == "rejected",
        count_only,
    )
    both = _case(["approve", "approve", "approve", "reject"])
    add(
        "compound.all_axes_pass_authorizes",
        all(item["passed"] for item in both["threshold_clauses"])
        and both["decision"] == "authorized",
        both,
    )

    malformed_state = _base_state()
    malformed_id, malformed_actors = _install_compound(malformed_state)
    malformed_state["agency"]["procedures"][malformed_id]["threshold_clauses"][0][
        "threshold"
    ] = _ratio(4, 6)
    malformed = _proposal(
        malformed_state, malformed_id, malformed_actors, ["approve", "approve", "approve"]
    )
    malformed_report = evaluate_proposal(
        malformed_state, malformed["proposal_id"], month_index=0
    )
    add(
        "compound.noncanonical_ratio_fails_closed",
        malformed_report["final_authorization_state"] == "FAIL_CLOSED"
        and "coprime" in malformed_report["fail_closed_reason"],
        malformed_report,
    )

    duplicate_state = _base_state()
    duplicate_id, duplicate_actors = _install_compound(
        duplicate_state, duplicate_first_member=True
    )
    duplicate = _proposal(
        duplicate_state,
        duplicate_id,
        duplicate_actors,
        ["approve", "reject", "reject", "reject", "approve"],
    )
    duplicate_report = evaluate_proposal(
        duplicate_state, duplicate["proposal_id"], month_index=0
    )
    add(
        "compound.stable_member_deduplication",
        duplicate_report["stable_member_count_identities"]["approving"]
        == ["AUDIT-MEMBER-1"]
        and duplicate_report["approval_weight_exact"]["canonical"] == "2/5",
        duplicate_report["stable_member_count_identities"],
    )

    consent_state = _base_state()
    consent_id, consent_actors = _install_compound(consent_state, consent=True)
    consent_state["agency"]["protected_target_registry"]["AUDIT-TARGET"] = {
        "target_id": "AUDIT-TARGET",
        "target_type": "generic_protected_change",
        "affected_member_ids": ["AUDIT-MEMBER-4"],
        "status": "active",
    }
    consent_proposal = _proposal(
        consent_state,
        consent_id,
        consent_actors,
        ["approve", "approve", "approve", "reject"],
        action={
            "type": "reform",
            "target": "A",
            "intensity": 0.2,
            "protected_targets": [
                {"target_id": "AUDIT-TARGET", "target_type": "generic_protected_change"}
            ],
        },
    )
    missing_consent = evaluate_proposal(
        consent_state, consent_proposal["proposal_id"], month_index=0
    )
    add(
        "consent.missing_rejects",
        missing_consent["decision"] == "rejected"
        and missing_consent["required_consents"][0]["decision"] == "missing",
        missing_consent["required_consents"],
    )

    positive_state = _base_state()
    positive_id, positive_actors = _install_compound(positive_state, consent=True)
    positive_state["agency"]["protected_target_registry"]["AUDIT-TARGET"] = copy.deepcopy(
        consent_state["agency"]["protected_target_registry"]["AUDIT-TARGET"]
    )
    positive_proposal = _proposal(
        positive_state,
        positive_id,
        positive_actors,
        ["approve", "approve", "approve", "reject"],
        action={
            "type": "reform",
            "target": "A",
            "intensity": 0.2,
            "protected_targets": [
                {"target_id": "AUDIT-TARGET", "target_type": "generic_protected_change"}
            ],
        },
    )
    cast_member_consent(
        positive_state,
        positive_proposal["proposal_id"],
        positive_actors[3],
        "approve",
        month_index=0,
    )
    positive_consent = evaluate_proposal(
        positive_state, positive_proposal["proposal_id"], month_index=0
    )
    add(
        "consent.affirmative_authorizes",
        positive_consent["decision"] == "authorized"
        and positive_consent["required_consents"][0]["passed"] is True,
        positive_consent["required_consents"],
    )

    temporal_state = _base_state()
    normal_id, temporal_actors = _install_compound(
        temporal_state, procedure_id="A::procedure::audit_normal"
    )
    temporary_id, _ = _install_compound(
        temporal_state,
        procedure_id="A::procedure::audit_temporary",
        lifecycle_days=30,
    )
    temporary_proposal = _proposal(
        temporal_state,
        temporary_id,
        temporal_actors,
        ["approve", "approve", "approve", "reject"],
    )
    temporary_report = evaluate_proposal(
        temporal_state, temporary_proposal["proposal_id"], month_index=0
    )
    apply_authorized_action(temporal_state, temporary_proposal["proposal_id"], month_index=0)
    authorization_id = temporary_report["temporary_authorization_id"]
    expected_deadline = add_exact_days(temporal_state["time"], 30)
    core = HWS32Core(temporal_state, master_seed=35)
    core.tick([])
    with tempfile.TemporaryDirectory(prefix="hws350-audit-checkpoint-") as temp_name:
        checkpoint = Path(temp_name) / "pending.json"
        write_checkpoint(
            core.state,
            core.event_log,
            core.contribution_log,
            checkpoint,
            master_seed=core.master_seed,
            genesis_state=core.genesis_state,
        )
        restored = restore_core(checkpoint)
        core.tick([])
        restored.tick([])
    authorization = core.state["agency"]["temporary_authorizations"][authorization_id]
    deadline_events = [
        event for event in core.event_log if event["event_type"] == "AUTHORIZATION_DEADLINE"
    ]
    add(
        "temporal.exact_day_deadline",
        expected_deadline == "1890-03-03T00:00:00"
        and authorization["status"] == "EXPIRED"
        and authorization["expired_at"] == expected_deadline,
        {"expected": expected_deadline, "authorization": authorization},
    )
    add(
        "temporal.deadline_replay_checkpoint",
        restored.state == core.state
        and restored.event_log == core.event_log
        and core.verify_full_replay()
        and [event["time"] for event in deadline_events] == [expected_deadline],
        {"deadline_event_count": len(deadline_events), "replay_verified": core.verify_full_replay()},
    )
    add("temporal.ratification_dependency_recorded", normal_id == temporary_report["ratification_dependency"], normal_id)

    legacy = _base_state()
    legacy["schema_version"] = "HWS-STATE-3.4"
    legacy["model_version"] = "3.4.1"
    legacy["agency"]["schema"] = "HWS34-AGENCY-1"
    for field in (
        "members",
        "protected_target_registry",
        "temporary_authorizations",
        "deadline_queue",
        "authorization_lifecycle_history",
    ):
        legacy["agency"].pop(field, None)
    for procedure in legacy["agency"]["procedures"].values():
        procedure.pop("procedure_semantics", None)
    legacy["agency"]["action_contracts"].pop("ratify_temporary_authorization", None)
    migrated, migration = migrate_hws341_state(legacy)
    add(
        "migration.legacy_semantics_explicit",
        migration["validation_passed"]
        and migration["legacy_semantics_preserved"]
        and all(
            procedure["procedure_semantics"] == PROCEDURE_SEMANTICS_LEGACY
            for procedure in migrated["agency"]["procedures"].values()
        )
        and migration["binary_checkpoint_compatibility"] == "NOT_CLAIMED",
        migration,
    )

    schema_results = {}
    for path in sorted((ROOT / "schemas").glob("hws35_*.schema.json")):
        try:
            Draft202012Validator.check_schema(load_json(path))
            schema_results[path.name] = True
        except Exception as exc:  # audit must capture a schema failure, not abort silently
            schema_results[path.name] = str(exc)
    add(
        "schemas.draft_2020_12_valid",
        len(schema_results) >= 10 and all(value is True for value in schema_results.values()),
        schema_results,
    )

    exact_probe = (
        ROOT / "provenance" / "consumer_contract" / "HWS_STATIC_CAPABILITY_PROBE.py"
    )
    with tempfile.TemporaryDirectory(prefix="hws350-audit-probe-") as temp_name:
        probe = Path(temp_name) / exact_probe.name
        shutil.copy2(exact_probe, probe)
        environment = dict(os.environ)
        environment["PYTHONPATH"] = str(ROOT)
        environment["PYTHONDONTWRITEBYTECODE"] = "1"
        probe_run = subprocess.run(
            [sys.executable, str(probe)],
            cwd=temp_name,
            env=environment,
            check=False,
            capture_output=True,
            text=True,
        )
        probe_result_path = Path(temp_name) / "HWS_DUAL_THRESHOLD_STATIC_TEST.json"
        probe_result = load_json(probe_result_path) if probe_result_path.is_file() else {}
    add(
        "consumer.ep7_exact_probe_fail_closed",
        _sha256(exact_probe)
        == "aa0da44c838204b7f1cab6099e19f696ef874f976be273127ecc3dd6f49ca401"
        and probe_run.returncode == 0
        and probe_result.get("hws_authorized") is False
        and probe_result.get("semantic_mismatch_reproduced") is False
        and probe_result.get("member_count_threshold_field_ignored_by_current_evaluator") is False
        and probe_result.get("hws_report", {}).get("final_authorization_state") == "FAIL_CLOSED",
        {
            "probe_sha256": _sha256(exact_probe),
            "returncode": probe_run.returncode,
            "result": probe_result,
        },
    )

    forbidden = ("GER_CONF", "Austria-Hungary", "EP7::", "EUROPE_1890_EP7")
    scanned = [
        ROOT / "hws32" / "agency.py",
        ROOT / "hws32" / "core.py",
        ROOT / "hws32" / "temporal.py",
    ]
    findings = {
        path.relative_to(ROOT).as_posix(): [token for token in forbidden if token in path.read_text()]
        for path in scanned
    }
    add(
        "generic.no_consumer_specific_semantics",
        not any(findings.values()),
        findings,
    )

    mutation = load_json(ROOT / "provenance" / "MUTATION_REVIEW_3.5.0.json")
    add(
        "mutation.targeted_semantic_guards",
        mutation.get("passed") is True
        and mutation.get("mutation_count") == 7
        and mutation.get("survived_count") == 0,
        {
            "mutation_count": mutation.get("mutation_count"),
            "killed_count": mutation.get("killed_count"),
            "survived_count": mutation.get("survived_count"),
        },
    )

    failed = [check["check_id"] for check in checks if not check["passed"]]
    report = {
        "schema": "HWS350-INDEPENDENT-AUDIT-1",
        "version": MODEL_VERSION,
        "generated_on": "2026-08-13",
        "candidate_status": "TECHNICALLY_QUALIFIED_CANDIDATE / PENDING_GOVERNANCE_ACCEPTANCE",
        "authoritative_predecessor": "HWS 3.4.1 = FROZEN AUTHORITATIVE CORE",
        "consumer_pack_status": "Europe-1890 Pack = NOT_QUALIFIED / BLOCKED_AT_EP7",
        "canonical_freeze": "DISABLED",
        "check_count": len(checks),
        "failed_checks": failed,
        "checks": checks,
        "passed": not failed,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "passed": report["passed"],
                "check_count": report["check_count"],
                "failed_checks": report["failed_checks"],
            },
            indent=2,
        )
    )
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
