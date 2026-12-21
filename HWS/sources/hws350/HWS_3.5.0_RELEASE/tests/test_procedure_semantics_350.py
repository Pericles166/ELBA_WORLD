from __future__ import annotations

import copy

import pytest
from jsonschema import Draft202012Validator

from hws32.agency import (
    PROCEDURE_SEMANTICS_COMPOUND,
    apply_authorized_action,
    cast_ballot,
    cast_member_consent,
    evaluate_proposal,
    submit_proposal,
)
from hws32.checkpoint import restore_core, write_checkpoint
from hws32.core import HWS32Core
from hws32.federates.agency import (
    AuthorizedActionExecutionFederate,
    InstitutionProcedureFederate,
)
from hws32.state import canonical_json_hash
from hws32.audit import validate_state
from hws32.temporal import add_exact_days


def ratio(numerator: int, denominator: int) -> dict:
    return {"numerator": numerator, "denominator": denominator}


def install_compound_procedure(
    state: dict,
    *,
    weights: tuple[tuple[int, int], ...] = ((2, 5), (3, 10), (1, 5), (1, 10)),
    denominators: tuple[str, str] = ("ELIGIBLE", "ELIGIBLE"),
    procedure_id: str = "A::procedure::compound",
    lifecycle_days: int | None = None,
    consent: bool = False,
    duplicate_first_member: bool = False,
) -> tuple[str, list[str]]:
    agency = state["agency"]
    actor_ids = ["A::government", "A::military", "A::opposition"]
    office_ids = [
        state["actors"][actor_id]["office_id"]
        for actor_id in actor_ids
    ]

    delegate_actor = copy.deepcopy(state["actors"]["A::government"])
    delegate_actor.update(
        {
            "actor_id": "A::delegate_four",
            "role": "delegate",
            "person_id": "A::person::delegate_four",
            "office_id": "A::office::delegate_four",
            "current_action": {"type": "hold", "target": "A", "intensity": 0.0},
        }
    )
    state["actors"][delegate_actor["actor_id"]] = delegate_actor
    agency["persons"][delegate_actor["person_id"]] = {
        "person_id": delegate_actor["person_id"],
        "country": "A",
        "status": "active",
        "actor_id": delegate_actor["actor_id"],
        "attributes": {},
    }
    agency["offices"][delegate_actor["office_id"]] = {
        "office_id": delegate_actor["office_id"],
        "country": "A",
        "status": "active",
        "institution_id": "A::institution::legislature",
        "holder_id": delegate_actor["person_id"],
        "history": [{"month_index": 0, "holder_id": delegate_actor["person_id"]}],
    }
    actor_ids.append(delegate_actor["actor_id"])
    office_ids.append(delegate_actor["office_id"])

    member_ids = ["MEMBER-1", "MEMBER-2", "MEMBER-3", "MEMBER-4"]
    office_member = dict(zip(office_ids, member_ids, strict=True))
    if duplicate_first_member:
        duplicate_actor = copy.deepcopy(delegate_actor)
        duplicate_actor.update(
            {
                "actor_id": "A::delegate_one_b",
                "person_id": "A::person::delegate_one_b",
                "office_id": "A::office::delegate_one_b",
            }
        )
        state["actors"][duplicate_actor["actor_id"]] = duplicate_actor
        agency["persons"][duplicate_actor["person_id"]] = {
            "person_id": duplicate_actor["person_id"],
            "country": "A",
            "status": "active",
            "actor_id": duplicate_actor["actor_id"],
            "attributes": {},
        }
        agency["offices"][duplicate_actor["office_id"]] = {
            "office_id": duplicate_actor["office_id"],
            "country": "A",
            "status": "active",
            "institution_id": "A::institution::legislature",
            "holder_id": duplicate_actor["person_id"],
            "history": [{"month_index": 0, "holder_id": duplicate_actor["person_id"]}],
        }
        actor_ids.append(duplicate_actor["actor_id"])
        office_ids.append(duplicate_actor["office_id"])
        office_member[duplicate_actor["office_id"]] = "MEMBER-1"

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
            member_id: ratio(*weight)
            for member_id, weight in zip(member_ids, weights, strict=True)
        },
        "threshold_clauses": [
            {
                "clause_id": "WEIGHT-2-3",
                "basis": "APPROVAL_WEIGHT",
                "denominator": denominators[0],
                "threshold": ratio(2, 3),
            },
            {
                "clause_id": "COUNT-2-3",
                "basis": "APPROVING_MEMBER_COUNT",
                "denominator": denominators[1],
                "threshold": ratio(2, 3),
            },
        ],
        "authorized_scopes": ["legislation"],
    }
    if consent:
        procedure["affected_member_consent"] = {
            "mode": "REQUIRED",
            "conjunction": "ALL",
            "protected_target_types": [
                "territory_transfer",
                "sovereignty_change",
                "dynastic_status_change",
                "permanent_compulsory_burden",
            ],
        }
    if lifecycle_days is not None:
        procedure["authorization_lifecycle"] = {
            "mode": "TEMPORARY",
            "validity": {"unit": "DAY", "value": lifecycle_days},
            "ratification_procedure_id": "A::procedure::compound_normal",
            "tie_break": "EXPIRY_BEFORE_RATIFICATION_AT_EQUAL_INSTANT",
        }
    agency["procedures"][procedure_id] = procedure
    return procedure_id, actor_ids


def propose_and_vote(
    state: dict,
    procedure_id: str,
    actor_ids: list[str],
    decisions: tuple[str, ...],
    *,
    action: dict | None = None,
) -> dict:
    proposal = submit_proposal(
        state,
        "A::government",
        action or {"type": "reform", "target": "A", "intensity": 0.2},
        procedure_id,
        month_index=int(state["runtime"]["month_index"]),
    )
    for actor_id, decision in zip(actor_ids, decisions, strict=False):
        cast_ballot(
            state,
            proposal["proposal_id"],
            actor_id,
            decision,
            month_index=int(state["runtime"]["month_index"]),
        )
    return proposal


def authorize_temporary(state: dict, *, validity_days: int = 30) -> tuple[str, str, list[str]]:
    normal_id, actor_ids = install_compound_procedure(
        state, procedure_id="A::procedure::compound_normal"
    )
    temporary_id, _ = install_compound_procedure(
        state,
        procedure_id="A::procedure::compound_temporary",
        lifecycle_days=validity_days,
    )
    proposal = propose_and_vote(
        state,
        temporary_id,
        actor_ids,
        ("approve", "approve", "approve", "reject"),
    )
    report = evaluate_proposal(state, proposal["proposal_id"], month_index=0)
    assert report["decision"] == "authorized"
    apply_authorized_action(state, proposal["proposal_id"], month_index=0)
    return report["temporary_authorization_id"], normal_id, actor_ids


def test_two_of_four_with_seventy_percent_weight_rejects(base_state):
    state = copy.deepcopy(base_state)
    procedure_id, actors = install_compound_procedure(state)
    proposal = propose_and_vote(state, procedure_id, actors, ("approve", "approve"))
    report = evaluate_proposal(state, proposal["proposal_id"], month_index=0)
    assert report["threshold_clauses"][0]["passed"] is True
    assert report["threshold_clauses"][1]["passed"] is False
    assert report["decision"] == "rejected"


def test_member_count_passes_but_weight_fails(base_state):
    state = copy.deepcopy(base_state)
    procedure_id, actors = install_compound_procedure(state)
    proposal = propose_and_vote(
        state, procedure_id, actors, ("reject", "approve", "approve", "approve")
    )
    report = evaluate_proposal(state, proposal["proposal_id"], month_index=0)
    assert [item["passed"] for item in report["threshold_clauses"]] == [False, True]
    assert report["decision"] == "rejected"


def test_weight_and_member_count_both_pass_authorizes(base_state):
    state = copy.deepcopy(base_state)
    procedure_id, actors = install_compound_procedure(state)
    proposal = propose_and_vote(
        state, procedure_id, actors, ("approve", "approve", "approve", "reject")
    )
    report = evaluate_proposal(state, proposal["proposal_id"], month_index=0)
    assert [item["passed"] for item in report["threshold_clauses"]] == [True, True]
    assert report["decision"] == "authorized"


@pytest.mark.parametrize(
    ("decisions", "expected"),
    [
        (("approve", "approve", "reject", "reject"), (True, False)),
        (("reject", "approve", "approve", "approve"), (False, True)),
    ],
)
def test_no_cross_axis_compensation(base_state, decisions, expected):
    state = copy.deepcopy(base_state)
    procedure_id, actors = install_compound_procedure(state)
    proposal = propose_and_vote(state, procedure_id, actors, decisions)
    report = evaluate_proposal(state, proposal["proposal_id"], month_index=0)
    assert tuple(item["passed"] for item in report["threshold_clauses"]) == expected
    assert report["decision"] == "rejected"


def test_exact_two_thirds_boundary_uses_rational_comparison(base_state):
    state = copy.deepcopy(base_state)
    procedure_id, actors = install_compound_procedure(
        state, weights=((1, 3), (1, 3), (1, 3), (1, 3))
    )
    procedure = state["agency"]["procedures"][procedure_id]
    procedure["eligible_members"] = procedure["eligible_members"][:3]
    procedure["eligible_offices"] = procedure["eligible_offices"][:3]
    procedure["member_identity_by_office"] = {
        key: value
        for key, value in procedure["member_identity_by_office"].items()
        if value in procedure["eligible_members"]
    }
    procedure["member_vote_weights"] = {
        key: value
        for key, value in procedure["member_vote_weights"].items()
        if key in procedure["eligible_members"]
    }
    proposal = propose_and_vote(state, procedure_id, actors[:3], ("approve", "approve", "reject"))
    report = evaluate_proposal(state, proposal["proposal_id"], month_index=0)
    assert report["threshold_clauses"][0]["numerator"]["canonical"] == "2/3"
    assert all(item["passed"] for item in report["threshold_clauses"])


def test_abstention_under_eligible_denominator_fails(base_state):
    state = copy.deepcopy(base_state)
    procedure_id, actors = install_compound_procedure(state)
    proposal = propose_and_vote(
        state, procedure_id, actors, ("approve", "approve", "abstain", "reject")
    )
    report = evaluate_proposal(state, proposal["proposal_id"], month_index=0)
    assert report["decision"] == "rejected"


def test_abstention_under_participating_denominator_passes(base_state):
    state = copy.deepcopy(base_state)
    procedure_id, actors = install_compound_procedure(
        state,
        weights=((1, 4), (1, 4), (1, 4), (1, 4)),
        denominators=("PARTICIPATING", "PARTICIPATING"),
    )
    proposal = propose_and_vote(
        state, procedure_id, actors, ("approve", "approve", "reject", "abstain")
    )
    report = evaluate_proposal(state, proposal["proposal_id"], month_index=0)
    assert all(item["passed"] for item in report["threshold_clauses"])
    assert report["decision"] == "authorized"


def test_duplicate_offices_do_not_duplicate_member_count_or_weight(base_state):
    state = copy.deepcopy(base_state)
    procedure_id, actors = install_compound_procedure(state, duplicate_first_member=True)
    proposal = propose_and_vote(
        state,
        procedure_id,
        actors,
        ("approve", "reject", "reject", "reject", "approve"),
    )
    report = evaluate_proposal(state, proposal["proposal_id"], month_index=0)
    assert report["stable_member_count_identities"]["approving"] == ["MEMBER-1"]
    assert report["approval_weight_exact"]["canonical"] == "2/5"


def test_conflicting_duplicate_office_ballots_fail_closed(base_state):
    state = copy.deepcopy(base_state)
    procedure_id, actors = install_compound_procedure(state, duplicate_first_member=True)
    proposal = propose_and_vote(
        state,
        procedure_id,
        actors,
        ("approve", "reject", "reject", "reject", "reject"),
    )
    report = evaluate_proposal(state, proposal["proposal_id"], month_index=0)
    assert report["decision"] == "rejected"
    assert report["final_authorization_state"] == "FAIL_CLOSED"


def test_required_affected_member_negative_consent_rejects(base_state):
    state = copy.deepcopy(base_state)
    procedure_id, actors = install_compound_procedure(state, consent=True)
    state["agency"]["protected_target_registry"]["TARGET-1"] = {
        "target_id": "TARGET-1",
        "target_type": "territory_transfer",
        "affected_member_ids": ["MEMBER-4"],
        "status": "active",
    }
    proposal = propose_and_vote(
        state,
        procedure_id,
        actors,
        ("approve", "approve", "approve", "reject"),
        action={
            "type": "reform",
            "target": "A",
            "intensity": 0.2,
            "protected_targets": [
                {"target_id": "TARGET-1", "target_type": "territory_transfer"}
            ],
        },
    )
    cast_member_consent(state, proposal["proposal_id"], actors[3], "reject", month_index=0)
    report = evaluate_proposal(state, proposal["proposal_id"], month_index=0)
    assert all(item["passed"] for item in report["threshold_clauses"])
    assert report["required_consents"][0]["decision"] == "reject"
    assert report["decision"] == "rejected"


def test_multiple_affected_members_one_negative_rejects(base_state):
    state = copy.deepcopy(base_state)
    procedure_id, actors = install_compound_procedure(state, consent=True)
    state["agency"]["protected_target_registry"]["TARGET-2"] = {
        "target_id": "TARGET-2",
        "target_type": "sovereignty_change",
        "affected_member_ids": ["MEMBER-3", "MEMBER-4"],
        "status": "active",
    }
    proposal = propose_and_vote(
        state,
        procedure_id,
        actors,
        ("approve", "approve", "approve", "reject"),
        action={
            "type": "reform", "target": "A", "intensity": 0.2,
            "protected_targets": [
                {"target_id": "TARGET-2", "target_type": "sovereignty_change"}
            ],
        },
    )
    cast_member_consent(state, proposal["proposal_id"], actors[2], "approve", month_index=0)
    cast_member_consent(state, proposal["proposal_id"], actors[3], "reject", month_index=0)
    report = evaluate_proposal(state, proposal["proposal_id"], month_index=0)
    assert report["decision"] == "rejected"


def test_missing_mandatory_target_resolution_fails_closed(base_state):
    state = copy.deepcopy(base_state)
    procedure_id, actors = install_compound_procedure(state, consent=True)
    proposal = propose_and_vote(
        state,
        procedure_id,
        actors,
        ("approve", "approve", "approve", "reject"),
        action={
            "type": "reform", "target": "A", "intensity": 0.2,
            "protected_targets": [
                {"target_id": "UNKNOWN", "target_type": "territory_transfer"}
            ],
        },
    )
    report = evaluate_proposal(state, proposal["proposal_id"], month_index=0)
    assert report["final_authorization_state"] == "FAIL_CLOSED"
    assert report["decision"] == "rejected"
    assert [item["passed"] for item in report["threshold_clauses"]] == [True, True]


def test_all_affected_members_affirmatively_consent_authorizes(base_state):
    state = copy.deepcopy(base_state)
    procedure_id, actors = install_compound_procedure(state, consent=True)
    state["agency"]["protected_target_registry"]["TARGET-3"] = {
        "target_id": "TARGET-3",
        "target_type": "permanent_compulsory_burden",
        "affected_member_ids": ["MEMBER-4"],
        "status": "active",
    }
    proposal = propose_and_vote(
        state,
        procedure_id,
        actors,
        ("approve", "approve", "approve", "reject"),
        action={
            "type": "reform", "target": "A", "intensity": 0.2,
            "protected_targets": [
                {"target_id": "TARGET-3", "target_type": "permanent_compulsory_burden"}
            ],
        },
    )
    cast_member_consent(state, proposal["proposal_id"], actors[3], "approve", month_index=0)
    report = evaluate_proposal(state, proposal["proposal_id"], month_index=0)
    assert report["decision"] == "authorized"


def test_missing_required_affected_member_consent_rejects(base_state):
    state = copy.deepcopy(base_state)
    procedure_id, actors = install_compound_procedure(state, consent=True)
    state["agency"]["protected_target_registry"]["TARGET-MISSING-CONSENT"] = {
        "target_id": "TARGET-MISSING-CONSENT",
        "target_type": "territory_transfer",
        "affected_member_ids": ["MEMBER-4"],
        "status": "active",
    }
    proposal = propose_and_vote(
        state,
        procedure_id,
        actors,
        ("approve", "approve", "approve", "reject"),
        action={
            "type": "reform", "target": "A", "intensity": 0.2,
            "protected_targets": [
                {"target_id": "TARGET-MISSING-CONSENT", "target_type": "territory_transfer"}
            ],
        },
    )
    report = evaluate_proposal(state, proposal["proposal_id"], month_index=0)
    assert report["required_consents"] == [
        {"member_id": "MEMBER-4", "decision": "missing", "consent_sha256": None, "passed": False}
    ]
    assert report["decision"] == "rejected"


def test_noncanonical_exact_ratio_is_rejected_fail_closed(base_state):
    state = copy.deepcopy(base_state)
    procedure_id, actors = install_compound_procedure(state)
    state["agency"]["procedures"][procedure_id]["threshold_clauses"][0]["threshold"] = ratio(4, 6)
    proposal = propose_and_vote(
        state, procedure_id, actors, ("approve", "approve", "approve", "reject")
    )
    report = evaluate_proposal(state, proposal["proposal_id"], month_index=0)
    assert report["final_authorization_state"] == "FAIL_CLOSED"
    assert "coprime" in report["fail_closed_reason"]


def test_wrong_initiating_office_is_rejected_before_ledger_mutation(base_state):
    state = copy.deepcopy(base_state)
    procedure_id, _ = install_compound_procedure(state)
    procedure = state["agency"]["procedures"][procedure_id]
    procedure["initiation_constraints"] = {
        "initiator_offices": [state["actors"]["A::military"]["office_id"]],
        "precondition_clauses": [],
    }
    before = copy.deepcopy(state["agency"]["proposal_ledger"])
    with pytest.raises(ValueError, match="initiator"):
        submit_proposal(
            state,
            "A::government",
            {"type": "reform", "target": "A", "intensity": 0.2},
            procedure_id,
            month_index=0,
        )
    assert state["agency"]["proposal_ledger"] == before


def test_temporary_authorization_is_created_once_and_effect_applied_once(base_state):
    state = copy.deepcopy(base_state)
    authorization_id, _, _ = authorize_temporary(state)
    record = state["agency"]["temporary_authorizations"][authorization_id]
    assert record["status"] == "TEMPORARY_ACTIVE"
    assert record["effect_application_id"] is not None
    proposal = state["agency"]["proposal_ledger"][record["source_proposal_id"]]
    before = copy.deepcopy(state["structural"]["countries"]["A"]["policy"])
    with pytest.raises(ValueError, match="only authorized proposals"):
        apply_authorized_action(state, proposal["proposal_id"], month_index=0)
    assert state["structural"]["countries"]["A"]["policy"] == before
    assert len(state["agency"]["temporary_authorizations"]) == 1


def test_no_ratification_expires_at_exact_day_30(base_state):
    state = copy.deepcopy(base_state)
    authorization_id, _, _ = authorize_temporary(state)
    expected = add_exact_days(state["time"], 30)
    assert expected == "1890-03-03T00:00:00"
    core = HWS32Core(state, master_seed=5)
    core.tick([])
    assert core.state["agency"]["temporary_authorizations"][authorization_id]["status"] == "TEMPORARY_ACTIVE"
    core.tick([])
    record = core.state["agency"]["temporary_authorizations"][authorization_id]
    assert record["status"] == "EXPIRED"
    assert record["expired_at"] == expected
    deadline_events = [event for event in core.event_log if event["event_type"] == "AUTHORIZATION_DEADLINE"]
    assert [event["time"] for event in deadline_events] == [expected]


def test_timely_ratification_transitions_without_reapplying_effect(base_state):
    state = copy.deepcopy(base_state)
    authorization_id, normal_id, actors = authorize_temporary(state)
    original = state["agency"]["temporary_authorizations"][authorization_id]
    policy_before = copy.deepcopy(state["structural"]["countries"]["A"]["policy"])
    proposal = propose_and_vote(
        state,
        normal_id,
        actors,
        ("approve", "approve", "approve", "reject"),
        action={
            "type": "ratify_temporary_authorization",
            "target": authorization_id,
            "intensity": 1.0,
            "temporary_authorization_id": authorization_id,
        },
    )
    assert evaluate_proposal(state, proposal["proposal_id"], month_index=0)["decision"] == "authorized"
    report = apply_authorized_action(state, proposal["proposal_id"], month_index=0)
    assert report["lifecycle_transition"] == "RATIFIED"
    assert original["status"] == "RATIFIED"
    assert state["structural"]["countries"]["A"]["policy"] == policy_before


def test_late_ratification_is_explicit_and_cannot_resurrect(base_state):
    state = copy.deepcopy(base_state)
    authorization_id, normal_id, actors = authorize_temporary(state)
    core = HWS32Core(state, master_seed=7)
    core.tick([])
    core.tick([])
    expired = core.state
    proposal = propose_and_vote(
        expired,
        normal_id,
        actors,
        ("approve", "approve", "approve", "reject"),
        action={
            "type": "ratify_temporary_authorization",
            "target": authorization_id,
            "intensity": 1.0,
            "temporary_authorization_id": authorization_id,
        },
    )
    evaluate_proposal(expired, proposal["proposal_id"], month_index=2)
    report = apply_authorized_action(expired, proposal["proposal_id"], month_index=2)
    assert report["lifecycle_transition"] == "LATE_RATIFICATION_REJECTED"
    assert expired["agency"]["temporary_authorizations"][authorization_id]["status"] == "EXPIRED"


def test_checkpoint_restore_preserves_pending_deadline_and_expiry(base_state, tmp_path):
    state = copy.deepcopy(base_state)
    authorization_id, _, _ = authorize_temporary(state)
    continuous = HWS32Core(copy.deepcopy(state), master_seed=9)
    continuous.tick([])
    checkpoint_path = tmp_path / "before-expiry.json"
    write_checkpoint(
        continuous.state,
        continuous.event_log,
        continuous.contribution_log,
        checkpoint_path,
        master_seed=continuous.master_seed,
        genesis_state=continuous.genesis_state,
    )
    resumed = restore_core(checkpoint_path)
    continuous.tick([])
    resumed.tick([])
    assert resumed.state == continuous.state
    assert resumed.event_log == continuous.event_log
    assert resumed.state["agency"]["temporary_authorizations"][authorization_id]["status"] == "EXPIRED"


def test_checkpoint_immediately_after_expiry_restores_terminal_state(base_state, tmp_path):
    state = copy.deepcopy(base_state)
    authorization_id, _, _ = authorize_temporary(state)
    core = HWS32Core(state, master_seed=10)
    core.tick([])
    core.tick([])
    assert core.state["agency"]["temporary_authorizations"][authorization_id]["status"] == "EXPIRED"
    checkpoint_path = tmp_path / "after-expiry.json"
    write_checkpoint(
        core.state,
        core.event_log,
        core.contribution_log,
        checkpoint_path,
        master_seed=core.master_seed,
        genesis_state=core.genesis_state,
    )
    restored = restore_core(checkpoint_path)
    assert restored.state == core.state
    assert restored.event_log == core.event_log
    assert restored.verify_full_replay()


def test_two_temporary_authorizations_expire_their_own_targets(base_state):
    state = copy.deepcopy(base_state)
    normal_id, actors = install_compound_procedure(
        state, procedure_id="A::procedure::compound_normal"
    )
    first_id, _ = install_compound_procedure(
        state, procedure_id="A::procedure::temporary_first", lifecycle_days=30
    )
    second_id, _ = install_compound_procedure(
        state, procedure_id="A::procedure::temporary_second", lifecycle_days=70
    )
    first = propose_and_vote(
        state, first_id, actors, ("approve", "approve", "approve", "reject")
    )
    first_report = evaluate_proposal(state, first["proposal_id"], month_index=0)
    apply_authorized_action(state, first["proposal_id"], month_index=0)
    second = propose_and_vote(
        state, second_id, actors, ("approve", "approve", "approve", "reject")
    )
    second_report = evaluate_proposal(state, second["proposal_id"], month_index=0)
    apply_authorized_action(state, second["proposal_id"], month_index=0)
    assert normal_id == "A::procedure::compound_normal"
    core = HWS32Core(state, master_seed=12)
    core.tick([])
    core.tick([])
    authorizations = core.state["agency"]["temporary_authorizations"]
    assert authorizations[first_report["temporary_authorization_id"]]["status"] == "EXPIRED"
    assert authorizations[second_report["temporary_authorization_id"]]["status"] == "TEMPORARY_ACTIVE"
    core.tick([])
    assert authorizations is not core.state["agency"]["temporary_authorizations"]
    assert core.state["agency"]["temporary_authorizations"][
        second_report["temporary_authorization_id"]
    ]["status"] == "EXPIRED"


def test_replay_reproduces_clause_report_consents_and_causal_ids(base_state):
    state = copy.deepcopy(base_state)
    procedure_id, actors = install_compound_procedure(state, consent=True)
    state["agency"]["protected_target_registry"]["TARGET-REPLAY"] = {
        "target_id": "TARGET-REPLAY",
        "target_type": "dynastic_status_change",
        "affected_member_ids": ["MEMBER-4"],
        "status": "active",
    }
    proposal = propose_and_vote(
        state,
        procedure_id,
        actors,
        ("approve", "approve", "approve", "reject"),
        action={
            "type": "reform", "target": "A", "intensity": 0.2,
            "protected_targets": [
                {"target_id": "TARGET-REPLAY", "target_type": "dynastic_status_change"}
            ],
        },
    )
    cast_member_consent(state, proposal["proposal_id"], actors[3], "approve", month_index=0)
    core = HWS32Core(state, master_seed=11)
    core.tick([InstitutionProcedureFederate(), AuthorizedActionExecutionFederate()])
    resolved = core.state["agency"]["proposal_ledger"][proposal["proposal_id"]]
    assert resolved["procedure_report"]["proposal_causal_id"] == proposal["proposal_id"]
    assert resolved["procedure_report"]["required_consents"][0]["decision"] == "approve"
    assert core.verify_full_replay()


def test_equal_timestamp_expiry_precedes_ratification(base_state):
    state = copy.deepcopy(base_state)
    authorization_id, normal_id, actors = authorize_temporary(state, validity_days=28)
    proposal = propose_and_vote(
        state,
        normal_id,
        actors,
        ("approve", "approve", "approve", "reject"),
        action={
            "type": "ratify_temporary_authorization",
            "target": authorization_id,
            "intensity": 1.0,
            "temporary_authorization_id": authorization_id,
        },
    )
    core = HWS32Core(state, master_seed=13)
    core.tick([InstitutionProcedureFederate(), AuthorizedActionExecutionFederate()])
    record = core.state["agency"]["temporary_authorizations"][authorization_id]
    ratification = core.state["agency"]["proposal_ledger"][proposal["proposal_id"]]
    assert record["status"] == "EXPIRED"
    assert ratification["status"] == "failed"
    assert ratification["execution_report"]["lifecycle_transition"] == "LATE_RATIFICATION_REJECTED"
    assert core.event_log[0]["event_type"] == "AUTHORIZATION_DEADLINE"


def test_malformed_mixed_legacy_and_compound_semantics_fail_closed(base_state):
    state = copy.deepcopy(base_state)
    procedure_id, actors = install_compound_procedure(state)
    procedure = state["agency"]["procedures"][procedure_id]
    procedure.update({"quorum": 0.5, "approval_threshold": 0.5, "veto_offices": []})
    proposal = propose_and_vote(
        state, procedure_id, actors, ("approve", "approve", "approve", "reject")
    )
    report = evaluate_proposal(state, proposal["proposal_id"], month_index=0)
    assert report["decision"] == "rejected"
    assert report["final_authorization_state"] == "FAIL_CLOSED"
    assert report["fail_closed_reason"] == "MIXED_OR_UNVERSIONED_PROCEDURE_SEMANTICS"


def test_initiator_and_verified_precondition_are_generic_admission_controls(base_state):
    state = copy.deepcopy(base_state)
    procedure_id, actors = install_compound_procedure(state)
    procedure = state["agency"]["procedures"][procedure_id]
    procedure["initiation_constraints"] = {
        "initiator_offices": [state["actors"]["A::government"]["office_id"]],
        "precondition_clauses": [
            {
                "clause_id": "EXTERNAL-THREAT-VERIFIED",
                "path": "preconditions.external_attack_or_imminent_invasion_verified",
                "equals": True,
                "evidence_sha256_path": "preconditions.verification_sha256",
            }
        ],
    }
    with pytest.raises(ValueError, match="precondition"):
        propose_and_vote(state, procedure_id, actors, ("approve",))
    action = {
        "type": "reform",
        "target": "A",
        "intensity": 0.2,
        "preconditions": {
            "external_attack_or_imminent_invasion_verified": True,
            "verification_sha256": canonical_json_hash({"evidence": "synthetic-test"}),
        },
    }
    proposal = propose_and_vote(state, procedure_id, actors, ("approve",), action=action)
    assert proposal["status"] == "proposed"


def test_hws35_agency_schema_is_valid_and_accepts_bootstrap_state(base_state):
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    schema = json.loads((root / "schemas" / "hws35_agency.schema.json").read_text())
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema).validate(base_state["agency"])


def test_hws35_compound_procedure_report_validates_against_schema(base_state):
    import json
    from pathlib import Path

    state = copy.deepcopy(base_state)
    procedure_id, actors = install_compound_procedure(state)
    proposal = propose_and_vote(
        state, procedure_id, actors, ("approve", "approve", "approve", "reject")
    )
    report = evaluate_proposal(state, proposal["proposal_id"], month_index=0)
    root = Path(__file__).resolve().parents[1]
    schema = json.loads(
        (root / "schemas" / "hws35_procedure_report.schema.json").read_text()
    )
    Draft202012Validator(schema).validate(report)


def test_all_hws35_schemas_are_valid_draft_2020_12_documents():
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    schemas = sorted((root / "schemas").glob("hws35_*.schema.json"))
    assert len(schemas) >= 10
    for path in schemas:
        Draft202012Validator.check_schema(json.loads(path.read_text()))


def test_forged_temporary_effect_and_deadline_bindings_fail_state_audit(base_state):
    state = copy.deepcopy(base_state)
    authorization_id, _, _ = authorize_temporary(state)
    assert validate_state(state) == []

    forged_effect = copy.deepcopy(state)
    forged_effect["agency"]["temporary_authorizations"][authorization_id][
        "effect_application_id"
    ] = "0" * 64
    assert any("effect application mismatch" in error for error in validate_state(forged_effect))

    forged_deadline = copy.deepcopy(state)
    deadline_id = forged_deadline["agency"]["temporary_authorizations"][authorization_id][
        "deadline_id"
    ]
    forged_deadline["agency"]["deadline_queue"][deadline_id]["causal_proposal_id"] = "FORGED"
    assert any("deadline causal data mismatch" in error for error in validate_state(forged_deadline))


def test_active_authorization_at_expiry_instant_fails_state_audit(base_state):
    state = copy.deepcopy(base_state)
    authorization_id, _, _ = authorize_temporary(state)
    state["time"] = state["agency"]["temporary_authorizations"][authorization_id][
        "expiry_deadline"
    ]
    assert any("active at or after expiry" in error for error in validate_state(state))


def test_exact_ep7_static_probe_no_longer_reproduces_false_authorization(tmp_path):
    import hashlib
    import json
    import os
    import shutil
    import subprocess
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    exact = root / "provenance" / "consumer_contract" / "HWS_STATIC_CAPABILITY_PROBE.py"
    assert hashlib.sha256(exact.read_bytes()).hexdigest() == (
        "aa0da44c838204b7f1cab6099e19f696ef874f976be273127ecc3dd6f49ca401"
    )
    probe = tmp_path / exact.name
    shutil.copy2(exact, probe)
    environment = dict(os.environ)
    environment["PYTHONPATH"] = str(root)
    completed = subprocess.run(
        [sys.executable, str(probe)],
        cwd=tmp_path,
        env=environment,
        check=True,
        capture_output=True,
        text=True,
    )
    assert "semantic_mismatch_reproduced" in completed.stdout
    result = json.loads((tmp_path / "HWS_DUAL_THRESHOLD_STATIC_TEST.json").read_text())
    assert result["hws_authorized"] is False
    assert result["semantic_mismatch_reproduced"] is False
    assert result["member_count_threshold_field_ignored_by_current_evaluator"] is False
    assert result["hws_report"]["final_authorization_state"] == "FAIL_CLOSED"
    assert result["hws_report"]["fail_closed_reason"] == (
        "MIXED_OR_UNVERSIONED_PROCEDURE_SEMANTICS"
    )
