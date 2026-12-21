from __future__ import annotations

"""Clause-level treaties and multilateral crisis state machines for HWS 3.4."""

import copy
from typing import Any, Iterable

from .state import canonical_json_hash
from .version import MODEL_VERSION


TREATY_SCHEMA = "HWS34-MULTILATERAL-TREATY-1"
CRISIS_SCHEMA = "HWS34-MULTILATERAL-CRISIS-1"
TREATY_STATUSES = {"draft", "signed", "ratified", "effective", "suspended", "terminated"}
CRISIS_STATUSES = {
    "dispute",
    "crisis",
    "ultimatum",
    "mobilization",
    "mediation",
    "armed_conflict",
    "armistice",
    "peace_conference",
    "settled",
}
CRISIS_TRANSITIONS = {
    "dispute": {"crisis", "ultimatum", "mobilization", "mediation", "armed_conflict", "settled"},
    "crisis": {"ultimatum", "mobilization", "mediation", "armed_conflict", "settled"},
    "ultimatum": {"mobilization", "mediation", "armed_conflict", "settled"},
    "mobilization": {"ultimatum", "mediation", "armed_conflict", "armistice"},
    "mediation": {"ultimatum", "mobilization", "armed_conflict", "peace_conference", "settled"},
    "armed_conflict": {"armistice", "peace_conference"},
    "armistice": {"armed_conflict", "peace_conference", "settled"},
    "peace_conference": {"armed_conflict", "armistice", "settled"},
    "settled": set(),
}
CLAUSE_TYPES = {
    "non_aggression": "prohibitory",
    "mutual_defense": "conditional_positive_obligation",
    "consultation": "conditional_consultation",
    "guarantee": "conditional_positive_obligation",
    "sanctions": "conditional_economic_obligation",
    "territorial_settlement": "continuous_status_obligation",
    "mobilization_limit": "continuous_force_obligation",
    "arbitration": "dispute_resolution_obligation",
    "separate_peace_prohibition": "wartime_prohibitory",
}


def treaty_clause_registry_document() -> dict:
    payload = {
        "schema": "HWS34-TREATY-CLAUSE-REGISTRY-1",
        "model_version": MODEL_VERSION,
        "clause_types": copy.deepcopy(CLAUSE_TYPES),
        "visibility_kinds": ["public", "restricted"],
        "trigger_fields": ["event_type", "actor_any_of", "target_any_of", "crisis_status"],
    }
    payload["registry_sha256"] = canonical_json_hash(payload)
    return payload


TREATY_CLAUSE_REGISTRY_SHA256 = treaty_clause_registry_document()["registry_sha256"]


def _sorted_unique_strings(values: Any, label: str, *, minimum: int = 0) -> list[str]:
    if not isinstance(values, list) or any(not isinstance(value, str) or not value for value in values):
        raise ValueError(f"{label} must be an array of non-empty strings")
    if len(set(values)) != len(values) or values != sorted(values):
        raise ValueError(f"{label} must be sorted and unique")
    if len(values) < minimum:
        raise ValueError(f"{label} requires at least {minimum} entries")
    return values


def validate_treaty_document(treaty: dict, countries: Iterable[str]) -> dict:
    countries = set(str(country) for country in countries)
    if not isinstance(treaty, dict):
        raise ValueError("treaty must be an object")
    if treaty.get("schema") != TREATY_SCHEMA:
        raise ValueError(f"treaty schema must be {TREATY_SCHEMA}")
    treaty_id = treaty.get("treaty_id")
    if not isinstance(treaty_id, str) or not treaty_id:
        raise ValueError("treaty_id is missing")
    if not isinstance(treaty.get("title"), str) or not treaty["title"]:
        raise ValueError("treaty title is missing")
    parties = _sorted_unique_strings(treaty.get("parties"), "treaty parties", minimum=2)
    if any(party not in countries for party in parties):
        raise ValueError("treaty contains an unknown party")
    if treaty.get("legal_status") not in TREATY_STATUSES:
        raise ValueError("treaty has an invalid legal status")
    for field in ("signatures", "ratifications", "credibility"):
        mapping = treaty.get(field)
        if not isinstance(mapping, dict) or set(mapping) != set(parties):
            raise ValueError(f"treaty {field} must cover every party exactly")
    if any(not isinstance(value, bool) for value in treaty["signatures"].values()):
        raise ValueError("treaty signatures must be boolean")
    if any(not isinstance(value, bool) for value in treaty["ratifications"].values()):
        raise ValueError("treaty ratifications must be boolean")
    for value in treaty["credibility"].values():
        if isinstance(value, bool):
            raise ValueError("treaty credibility must be numeric, not boolean")
        try:
            numeric = float(value)
        except (TypeError, ValueError) as exc:
            raise ValueError("treaty credibility must be numeric") from exc
        if not 0 <= numeric <= 1:
            raise ValueError("treaty credibility must lie in [0,1]")
    if any(
        treaty["ratifications"][party] and not treaty["signatures"][party]
        for party in parties
    ):
        raise ValueError("a party cannot ratify before signing")
    all_signed = all(treaty["signatures"].values())
    all_ratified = all(treaty["ratifications"].values())
    status = treaty["legal_status"]
    if status == "signed" and not all_signed:
        raise ValueError("signed treaty status requires every party signature")
    if status == "ratified" and (not all_signed or all_ratified or not any(treaty["ratifications"].values())):
        raise ValueError("ratified treaty status requires signatures and partial ratification")
    if status == "effective" and (not all_signed or not all_ratified):
        raise ValueError("effective treaty status requires every party ratification")
    clauses = treaty.get("clauses")
    if not isinstance(clauses, list) or not clauses:
        raise ValueError("treaty must contain at least one clause")
    clause_ids = set()
    for clause in clauses:
        if not isinstance(clause, dict):
            raise ValueError("treaty clause must be an object")
        clause_id = clause.get("clause_id")
        if not isinstance(clause_id, str) or not clause_id or clause_id in clause_ids:
            raise ValueError("treaty clause identifiers must be unique and non-empty")
        clause_ids.add(clause_id)
        if clause.get("clause_type") not in CLAUSE_TYPES:
            raise ValueError(f"unknown treaty clause type: {clause.get('clause_type')}")
        visibility = clause.get("visibility")
        if not isinstance(visibility, dict) or visibility.get("kind") not in {"public", "restricted"}:
            raise ValueError(f"clause {clause_id} has invalid visibility")
        if visibility["kind"] == "restricted":
            visible = _sorted_unique_strings(visibility.get("countries"), f"clause {clause_id} visibility", minimum=1)
            if any(country not in parties for country in visible):
                raise ValueError(f"clause {clause_id} visibility includes a non-party")
        obligors = _sorted_unique_strings(clause.get("obligors"), f"clause {clause_id} obligors", minimum=1)
        beneficiaries = _sorted_unique_strings(
            clause.get("beneficiaries"), f"clause {clause_id} beneficiaries", minimum=1
        )
        if any(country not in parties for country in obligors + beneficiaries):
            raise ValueError(f"clause {clause_id} references a non-party")
        trigger = clause.get("trigger")
        response = clause.get("response")
        if (
            not isinstance(trigger, dict)
            or not isinstance(trigger.get("event_type"), str)
            or not trigger["event_type"]
        ):
            raise ValueError(f"clause {clause_id} requires a structured trigger")
        for trigger_field in ("actor_any_of", "target_any_of"):
            if trigger_field in trigger:
                trigger_values = _sorted_unique_strings(
                    trigger[trigger_field], f"clause {clause_id} {trigger_field}", minimum=1
                )
                if any(country not in countries for country in trigger_values):
                    raise ValueError(f"clause {clause_id} {trigger_field} includes an unknown country")
        if "crisis_status" in trigger and trigger["crisis_status"] not in CRISIS_STATUSES:
            raise ValueError(f"clause {clause_id} has an unknown crisis_status trigger")
        if (
            not isinstance(response, dict)
            or not isinstance(response.get("action"), str)
            or not response["action"]
        ):
            raise ValueError(f"clause {clause_id} requires a structured response")
        if not isinstance(clause.get("mandatory"), bool):
            raise ValueError(f"clause {clause_id} mandatory flag must be boolean")
    for field in ("breach_ledger", "interpretation_disputes", "history"):
        if not isinstance(treaty.get(field), list):
            raise ValueError(f"treaty {field} must be an array")
    return {
        "passed": True,
        "treaty_id": treaty_id,
        "clause_count": len(clauses),
        "document_sha256": canonical_json_hash(treaty),
    }


def sign_treaty(state: dict, treaty_id: str, party: str, *, month_index: int) -> dict:
    treaties = state["structural"]["world"].get("multilateral_treaties", {})
    treaty = treaties.get(treaty_id)
    if not isinstance(treaty, dict):
        raise ValueError(f"unknown treaty: {treaty_id}")
    if party not in treaty["parties"]:
        raise ValueError("signature party is not a treaty party")
    if treaty["legal_status"] not in {"draft", "signed"}:
        raise ValueError("treaty is not open for signature")
    working = copy.deepcopy(treaty)
    if working["signatures"][party]:
        raise ValueError("party has already signed the treaty")
    working["signatures"][party] = True
    working["legal_status"] = (
        "signed" if all(working["signatures"].values()) else "draft"
    )
    working["history"].append(
        {
            "month_index": int(month_index),
            "event_type": "party_signed",
            "party": party,
            "legal_status": working["legal_status"],
        }
    )
    validate_treaty_document(working, state["structural"]["countries"])
    treaties[treaty_id] = working
    return working


def register_treaty(
    state: dict, treaty: dict, *, month_index: int, registration_mode: str = "validated_import"
) -> dict:
    """Register a treaty. Runtime actor-created treaties must use ``new_draft``.

    ``validated_import`` exists for evidence-bearing scenario/bootstrap imports of
    an already-signed/effective treaty and is not an actor-action path.
    """
    countries = state["structural"]["countries"]
    record = copy.deepcopy(treaty)
    validate_treaty_document(record, countries)
    if registration_mode not in {"validated_import", "new_draft"}:
        raise ValueError("unknown treaty registration mode")
    if registration_mode == "new_draft":
        if record.get("legal_status") != "draft":
            raise ValueError("new treaty registration requires draft legal_status")
        if any(record.get("signatures", {}).values()) or any(record.get("ratifications", {}).values()):
            raise ValueError("new treaty registration must be unsigned and unratified")
        for provenance_field in ("breach_ledger", "interpretation_disputes", "history"):
            if record.get(provenance_field):
                raise ValueError(
                    f"new treaty may not pre-populate state-machine provenance: {provenance_field}"
                )
    treaties = state["structural"]["world"].setdefault("multilateral_treaties", {})
    treaty_id = record["treaty_id"]
    if treaty_id in treaties:
        raise ValueError(f"duplicate treaty identity: {treaty_id}")
    record["history"].append(
        {"month_index": int(month_index), "event_type": "registered", "legal_status": record["legal_status"]}
    )
    treaties[treaty_id] = record
    return record


def ratify_treaty(state: dict, treaty_id: str, party: str, *, month_index: int) -> dict:
    treaties = state["structural"]["world"].get("multilateral_treaties", {})
    treaty = treaties.get(treaty_id)
    if not isinstance(treaty, dict):
        raise ValueError(f"unknown treaty: {treaty_id}")
    if party not in treaty["parties"]:
        raise ValueError("ratification party is not a treaty party")
    if treaty["legal_status"] not in {"signed", "ratified"}:
        raise ValueError("treaty is not open for ratification")
    if not treaty["signatures"].get(party):
        raise ValueError("party must sign before ratification")
    if treaty["ratifications"][party]:
        raise ValueError("party has already ratified the treaty")
    working = copy.deepcopy(treaty)
    working["ratifications"][party] = True
    status = "effective" if all(working["ratifications"].values()) else "ratified"
    if working["legal_status"] != status:
        working["legal_status"] = status
        working["history"].append(
            {"month_index": int(month_index), "event_type": status, "party": party, "legal_status": status}
        )
    else:
        working["history"].append(
            {"month_index": int(month_index), "event_type": "party_ratified", "party": party, "legal_status": status}
        )
    validate_treaty_document(working, state["structural"]["countries"])
    treaties[treaty_id] = working
    return working


def visible_treaty_view(treaty: dict, viewer_country: str) -> dict:
    visible_clauses = []
    for clause in treaty.get("clauses", []):
        visibility = clause.get("visibility", {})
        if visibility.get("kind") == "public" or viewer_country in visibility.get("countries", []):
            visible_clauses.append(copy.deepcopy(clause))
    view = {
        key: copy.deepcopy(value)
        for key, value in treaty.items()
        if key not in {"clauses", "breach_ledger", "interpretation_disputes"}
    }
    view["clauses"] = visible_clauses
    view["viewer_country"] = viewer_country
    view["view_sha256"] = canonical_json_hash(view)
    return view


def _trigger_matches(clause: dict, event: dict) -> bool:
    trigger = clause["trigger"]
    if event.get("event_type") != trigger.get("event_type"):
        return False
    if "actor_any_of" in trigger and event.get("actor") not in trigger["actor_any_of"]:
        return False
    if "target_any_of" in trigger and event.get("target") not in trigger["target_any_of"]:
        return False
    if "crisis_status" in trigger and event.get("crisis_status") != trigger["crisis_status"]:
        return False
    return True


def evaluate_treaty_event(state: dict, event: dict, *, month_index: int) -> dict:
    world = state["structural"]["world"]
    obligations = []
    breaches = []
    obligation_ledger = world.setdefault("treaty_obligations", [])
    for treaty_id, treaty in sorted(world.get("multilateral_treaties", {}).items()):
        if treaty.get("legal_status") != "effective":
            continue
        for clause in treaty.get("clauses", []):
            if not _trigger_matches(clause, event):
                continue
            clause_type = clause["clause_type"]
            actor, target = event.get("actor"), event.get("target")
            if clause_type in {"non_aggression", "separate_peace_prohibition"}:
                if actor in clause["obligors"] and target in clause["beneficiaries"] and actor != target:
                    breach = {
                        "treaty_id": treaty_id,
                        "clause_id": clause["clause_id"],
                        "party": actor,
                        "event": copy.deepcopy(event),
                        "month_index": int(month_index),
                        "status": "recorded_breach",
                    }
                    breach["breach_sha256"] = canonical_json_hash(breach)
                    treaty["breach_ledger"].append(breach)
                    treaty["credibility"][actor] = max(0.0, float(treaty["credibility"][actor]) - 0.2)
                    breaches.append(copy.deepcopy(breach))
            elif clause_type in {
                "mutual_defense",
                "guarantee",
                "consultation",
                "sanctions",
                "arbitration",
            }:
                for party in clause["obligors"]:
                    if party == actor:
                        continue
                    obligation = {
                        "treaty_id": treaty_id,
                        "clause_id": clause["clause_id"],
                        "party": party,
                        "beneficiary": target,
                        "action": clause["response"]["action"],
                        "response": copy.deepcopy(clause["response"]),
                        "event": copy.deepcopy(event),
                        "month_index": int(month_index),
                        "status": "pending",
                    }
                    obligation["obligation_id"] = "obligation-" + canonical_json_hash(obligation)[:24]
                    if not any(item.get("obligation_id") == obligation["obligation_id"] for item in obligation_ledger):
                        obligation_ledger.append(obligation)
                        obligations.append(copy.deepcopy(obligation))
    report = {"obligations": obligations, "breaches": breaches, "event": copy.deepcopy(event)}
    report["report_sha256"] = canonical_json_hash(report)
    return report


def record_obligation_response(
    state: dict,
    obligation_id: str,
    *,
    honored: bool,
    month_index: int,
    explanation: str = "",
) -> dict:
    obligations = state["structural"]["world"].get("treaty_obligations", [])
    obligation = next((item for item in obligations if item.get("obligation_id") == obligation_id), None)
    if obligation is None or obligation.get("status") != "pending":
        raise ValueError("obligation response requires a pending obligation")
    obligation["status"] = "honored" if honored else "not_performed"
    obligation["resolved_month"] = int(month_index)
    obligation["explanation"] = str(explanation)
    treaty = state["structural"]["world"]["multilateral_treaties"][obligation["treaty_id"]]
    party = obligation["party"]
    if honored:
        treaty["credibility"][party] = min(1.0, float(treaty["credibility"][party]) + 0.03)
    else:
        treaty["credibility"][party] = max(0.0, float(treaty["credibility"][party]) - 0.15)
    return obligation


def create_crisis(
    state: dict,
    crisis_id: str,
    *,
    participants: dict[str, str],
    issues: list[str],
    month_index: int,
) -> dict:
    countries = state["structural"]["countries"]
    if not isinstance(crisis_id, str) or not crisis_id:
        raise ValueError("crisis_id is missing")
    if not isinstance(participants, dict) or len(participants) < 2:
        raise ValueError("crisis requires at least two participants")
    if any(country not in countries or not isinstance(side, str) or not side for country, side in participants.items()):
        raise ValueError("crisis participant or side is invalid")
    if not isinstance(issues, list) or not issues or any(not isinstance(issue, str) or not issue for issue in issues):
        raise ValueError("crisis issues must be non-empty strings")
    crises = state["structural"]["world"].setdefault("crises", {})
    if crisis_id in crises:
        raise ValueError("duplicate crisis identity")
    crisis = {
        "schema": CRISIS_SCHEMA,
        "crisis_id": crisis_id,
        "status": "dispute",
        "status_since_month": int(month_index),
        "participants": dict(sorted(participants.items())),
        "issues": list(issues),
        "mediators": [],
        "ultimata": [],
        "interventions": [],
        "separate_peace": [],
        "settlement": None,
        "history": [],
    }
    crises[crisis_id] = crisis
    return crisis


def validate_crisis_document(crisis: dict, countries: Iterable[str]) -> dict:
    countries = set(countries)
    if not isinstance(crisis, dict) or crisis.get("schema") != CRISIS_SCHEMA:
        raise ValueError("invalid multilateral crisis document")
    if crisis.get("status") not in CRISIS_STATUSES:
        raise ValueError("invalid crisis status")
    if not isinstance(crisis.get("crisis_id"), str) or not crisis["crisis_id"]:
        raise ValueError("invalid crisis identity")
    if isinstance(crisis.get("status_since_month"), bool) or not isinstance(
        crisis.get("status_since_month"), int
    ) or crisis["status_since_month"] < 0:
        raise ValueError("invalid crisis status month")
    participants = crisis.get("participants")
    if (
        not isinstance(participants, dict)
        or len(participants) < 2
        or any(
            country not in countries or not isinstance(side, str) or not side
            for country, side in participants.items()
        )
    ):
        raise ValueError("invalid crisis participants")
    issues = crisis.get("issues")
    if not isinstance(issues, list) or not issues or any(
        not isinstance(issue, str) or not issue for issue in issues
    ):
        raise ValueError("invalid crisis issues")
    mediators = crisis.get("mediators")
    if (
        not isinstance(mediators, list)
        or len(set(mediators)) != len(mediators)
        or mediators != sorted(mediators)
        or any(mediator not in countries or mediator in participants for mediator in mediators)
    ):
        raise ValueError("invalid crisis mediator")
    for field in ("ultimata", "interventions", "separate_peace", "history"):
        if not isinstance(crisis.get(field), list):
            raise ValueError(f"invalid crisis {field}")
    if crisis.get("settlement") is not None and not isinstance(crisis["settlement"], dict):
        raise ValueError("invalid crisis settlement")
    return {"passed": True, "crisis_id": crisis["crisis_id"], "document_sha256": canonical_json_hash(crisis)}


def _transition(crisis: dict, status: str, action: dict, month_index: int) -> None:
    if status not in CRISIS_STATUSES:
        raise ValueError(f"unknown crisis status: {status}")
    old = crisis["status"]
    if old == status:
        return
    if status not in CRISIS_TRANSITIONS.get(old, set()):
        raise ValueError(f"illegal crisis transition: {old} -> {status}")
    crisis["status"] = status
    crisis["status_since_month"] = int(month_index)
    crisis["history"].append(
        {
            "month_index": int(month_index),
            "from": old,
            "to": status,
            "actor": action.get("actor"),
            "action_type": action.get("type"),
        }
    )


def transition_crisis(state: dict, crisis_id: str, status: str, action: dict, *, month_index: int) -> dict:
    crises = state["structural"]["world"].get("crises", {})
    current = crises.get(crisis_id)
    if not isinstance(current, dict):
        raise ValueError(f"unknown crisis: {crisis_id}")
    working = copy.deepcopy(current)
    _transition(working, status, action, month_index)
    validate_crisis_document(working, state["structural"]["countries"])
    crises[crisis_id] = working
    return working


def apply_crisis_action(state: dict, action: dict, month_index: int) -> dict:
    crisis_id = action.get("crisis_id")
    crises = state["structural"]["world"].get("crises", {})
    crisis = crises.get(crisis_id)
    if not isinstance(crisis, dict):
        raise ValueError(f"unknown crisis: {crisis_id}")
    countries = state["structural"]["countries"]
    actor = action.get("actor")
    if actor not in countries:
        raise ValueError("crisis action actor is not a country")
    kind = action.get("type")
    working = copy.deepcopy(crisis)
    crisis = working
    if kind == "issue_ultimatum":
        target = action.get("target")
        if actor not in crisis["participants"] or target not in crisis["participants"] or actor == target:
            raise ValueError("ultimatum requires distinct crisis participants")
        crisis["ultimata"].append(
            {
                "actor": actor,
                "target": target,
                "deadline_month": int(action.get("deadline_month", month_index + 1)),
                "terms": copy.deepcopy(action.get("terms", [])),
                "month_index": int(month_index),
            }
        )
        _transition(crisis, "ultimatum", action, month_index)
    elif kind == "mobilize":
        if actor not in crisis["participants"]:
            raise ValueError("mobilization actor is not a crisis participant")
        _transition(crisis, "mobilization", action, month_index)
    elif kind == "mediate":
        if actor in crisis["participants"]:
            raise ValueError("active crisis participant cannot be a neutral mediator")
        if actor not in crisis["mediators"]:
            crisis["mediators"].append(actor)
            crisis["mediators"].sort()
        _transition(crisis, "mediation", action, month_index)
    elif kind == "intervene":
        if crisis.get("status") in {"settled"}:
            raise ValueError("intervention is not permitted in a settled crisis")
        if actor in crisis["participants"]:
            raise ValueError("intervention actor is already a crisis participant")
        side = action.get("side")
        if not isinstance(side, str) or not side:
            raise ValueError("intervention requires a side")
        if actor in crisis["mediators"]:
            crisis["mediators"].remove(actor)
        crisis["participants"][actor] = side
        crisis["participants"] = dict(sorted(crisis["participants"].items()))
        crisis["interventions"].append(
            {"actor": actor, "side": side, "month_index": int(month_index), "source": action.get("source")}
        )
        crisis["history"].append(
            {
                "month_index": int(month_index),
                "from": crisis["status"],
                "to": crisis["status"],
                "actor": actor,
                "action_type": "intervene",
                "side": side,
            }
        )
    elif kind == "open_hostilities":
        target = action.get("target")
        if actor not in crisis["participants"] or target not in crisis["participants"] or actor == target:
            raise ValueError("hostilities require distinct participating actor and target")
        _transition(crisis, "armed_conflict", action, month_index)
    elif kind == "armistice":
        if actor not in crisis["participants"]:
            raise ValueError("armistice actor is not a crisis participant")
        _transition(crisis, "armistice", action, month_index)
    elif kind == "offer_separate_peace":
        if actor not in crisis["participants"] or len(crisis["participants"]) < 3:
            raise ValueError("separate peace requires a participant in a multilateral crisis")
        if crisis["status"] not in {"armed_conflict", "armistice", "peace_conference"}:
            raise ValueError("separate peace requires an active conflict or settlement process")
        crisis["separate_peace"].append(
            {"actor": actor, "status": "offered", "terms": copy.deepcopy(action.get("terms", [])), "month_index": int(month_index)}
        )
    elif kind == "accept_separate_peace":
        if actor not in crisis["participants"]:
            raise ValueError("separate-peace acceptor is not a crisis participant")
        offer = next(
            (item for item in reversed(crisis["separate_peace"]) if item.get("actor") == action.get("offeror") and item.get("status") == "offered"),
            None,
        )
        if offer is None:
            raise ValueError("no matching separate-peace offer")
        if actor == offer["actor"]:
            raise ValueError("a party cannot accept its own separate-peace offer")
        offer["status"] = "accepted"
        offer["accepted_by"] = actor
        offer["accepted_month"] = int(month_index)
        crisis["participants"].pop(offer["actor"], None)
    elif kind == "convene_peace_conference":
        if actor not in crisis["mediators"] and actor in crisis["participants"]:
            raise ValueError("participant may not unilaterally act as conference mediator")
        if actor not in crisis["mediators"]:
            crisis["mediators"].append(actor)
            crisis["mediators"].sort()
        _transition(crisis, "peace_conference", action, month_index)
    elif kind == "accept_settlement":
        if actor not in crisis["participants"]:
            raise ValueError("settlement acceptor is not a crisis participant")
        claimed_acceptors = action.get("accepted_by")
        if claimed_acceptors is not None and claimed_acceptors != [actor]:
            raise ValueError("a settlement action may record only its own actor's acceptance")
        terms = copy.deepcopy(action.get("terms", []))
        if crisis["settlement"] is None:
            crisis["settlement"] = {
                "terms": terms,
                "accepted_by": [actor],
                "first_acceptance_month": int(month_index),
                "completed_month": None,
            }
        else:
            if crisis["settlement"].get("terms") != terms:
                raise ValueError("settlement terms differ from the pending settlement")
            if actor in crisis["settlement"].get("accepted_by", []):
                raise ValueError("actor has already accepted the settlement")
            crisis["settlement"].setdefault("accepted_by", []).append(actor)
            crisis["settlement"]["accepted_by"].sort()
        if crisis["settlement"]["accepted_by"] == sorted(crisis["participants"]):
            crisis["settlement"]["completed_month"] = int(month_index)
            _transition(crisis, "settled", action, month_index)
    else:
        raise ValueError(f"unknown crisis action: {kind}")
    validate_crisis_document(crisis, countries)
    crises[crisis_id] = crisis
    return crisis
