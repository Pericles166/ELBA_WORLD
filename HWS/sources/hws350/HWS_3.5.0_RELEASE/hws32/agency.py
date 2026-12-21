from __future__ import annotations

"""Institution-bound agency primitives for HWS 3.5.

The module deliberately separates people, offices, institutions, factions and
organizations.  Structural state may be changed only by an action that has
passed a registered institutional procedure.
"""

import copy
import math
from fractions import Fraction
from typing import Any

from .state import canonical_json_hash
from .temporal import add_exact_days, parse_hws_time, time_in_open_closed_interval
from .version import MODEL_VERSION


AGENCY_SCHEMA = "HWS35-AGENCY-1"
AGENCY_PROFILE_SYNTHETIC = "SYNTHETIC_SMOKE_ONLY"
AGENCY_PROFILE_STATUSES = {
    AGENCY_PROFILE_SYNTHETIC,
    "HISTORICAL_EVIDENCE_BOUND",
    "CAMPAIGN_QUALIFIED",
}

ENTITY_KINDS = {"person", "office", "institution", "faction", "organization"}
ENTITY_COLLECTIONS = {
    "person": "persons",
    "office": "offices",
    "institution": "institutions",
    "faction": "factions",
    "organization": "organizations",
}
ENTITY_ID_FIELDS = {
    "person": "person_id",
    "office": "office_id",
    "institution": "institution_id",
    "faction": "faction_id",
    "organization": "organization_id",
}
LIFECYCLE_STATUSES = {"active", "inactive", "vacant", "split", "merged", "dissolved"}
AUTHORITY_SCOPES = {
    "agenda",
    "appointment",
    "budget",
    "foreign_policy",
    "force",
    "legislation",
    "administration",
    "veto",
}
PROCEDURE_FAMILIES = {
    "executive_council",
    "parliamentary_vote",
    "monarchical_assent",
    "military_command",
    "bureaucratic_rule",
}

PROCEDURE_SEMANTICS_LEGACY = "HWS34-LEGACY-1"
PROCEDURE_SEMANTICS_COMPOUND = "HWS35-COMPOUND-1"
PROCEDURE_SEMANTICS_MODES = {
    PROCEDURE_SEMANTICS_LEGACY,
    PROCEDURE_SEMANTICS_COMPOUND,
}
THRESHOLD_BASES = {"APPROVAL_WEIGHT", "APPROVING_MEMBER_COUNT"}
THRESHOLD_DENOMINATORS = {"ELIGIBLE", "PARTICIPATING"}
COMPOUND_CONJUNCTION = "ALL"
TEMPORARY_AUTHORIZATION_STATUSES = {
    "TEMPORARY_ACTIVE",
    "RATIFIED",
    "EXPIRED",
}
DEADLINE_TIE_BREAK = "EXPIRY_BEFORE_RATIFICATION_AT_EQUAL_INSTANT"


ACTION_SCOPES = {
    "hold": "agenda",
    "stimulate": "budget",
    "austerity": "budget",
    "reform": "legislation",
    "repress": "administration",
    "conciliate": "foreign_policy",
    "deter": "foreign_policy",
    "arm": "force",
    "mobilize": "force",
    "deescalate": "force",
    "pressure_government": "administration",
    "organize": "agenda",
    "negotiate": "agenda",
    "challenge": "legislation",
    "mediate": "foreign_policy",
    "issue_ultimatum": "foreign_policy",
    "sign_treaty": "foreign_policy",
    "ratify_treaty": "legislation",
    "ratify_temporary_authorization": "legislation",
    "invoke_alliance": "foreign_policy",
    "convene_peace_conference": "foreign_policy",
    "accept_settlement": "foreign_policy",
    "offer_separate_peace": "foreign_policy",
    "accept_separate_peace": "foreign_policy",
    "intervene": "force",
    "open_hostilities": "force",
    "armistice": "force",
}


def procedure_registry_document() -> dict:
    payload = {
        "schema": "HWS35-PROCEDURE-REGISTRY-1",
        "model_version": MODEL_VERSION,
        "procedure_families": sorted(PROCEDURE_FAMILIES),
        "authority_scopes": sorted(AUTHORITY_SCOPES),
        "semantic_modes": sorted(PROCEDURE_SEMANTICS_MODES),
        "compound_threshold_bases": sorted(THRESHOLD_BASES),
        "compound_denominators": sorted(THRESHOLD_DENOMINATORS),
        "compound_conjunction": COMPOUND_CONJUNCTION,
        "exact_ratio_schema": "POSITIVE_COPRIME_INTEGER_PAIR",
        "deadline_tie_break": DEADLINE_TIE_BREAK,
        "decision_evidence": [
            "eligible_offices",
            "vote_weights",
            "quorum",
            "approval_threshold",
            "veto_offices",
            "eligible_members",
            "member_identity_by_office",
            "member_vote_weights",
            "threshold_clauses",
            "affected_member_consent",
            "authorization_lifecycle",
            "perceived_state_bound_ballots",
        ],
    }
    payload["registry_sha256"] = canonical_json_hash(payload)
    return payload


def action_contract_registry_document() -> dict:
    payload = {
        "schema": "HWS35-ACTION-CONTRACT-REGISTRY-1",
        "model_version": MODEL_VERSION,
        "action_scopes": dict(sorted(ACTION_SCOPES.items())),
        "execution_stages": [
            "proposed",
            "authorized",
            "executed",
            "effect_applied",
            "failed",
        ],
    }
    payload["registry_sha256"] = canonical_json_hash(payload)
    return payload


PROCEDURE_REGISTRY_SHA256 = procedure_registry_document()["registry_sha256"]
ACTION_CONTRACT_REGISTRY_SHA256 = action_contract_registry_document()["registry_sha256"]


def _ratio_fraction(value: Any, label: str, *, threshold: bool = False) -> Fraction:
    if not isinstance(value, dict) or set(value) != {"numerator", "denominator"}:
        raise ValueError(f"{label} must be a canonical rational object")
    numerator = value.get("numerator")
    denominator = value.get("denominator")
    if (
        isinstance(numerator, bool)
        or isinstance(denominator, bool)
        or not isinstance(numerator, int)
        or not isinstance(denominator, int)
        or numerator <= 0
        or denominator <= 0
        or math.gcd(numerator, denominator) != 1
    ):
        raise ValueError(f"{label} must contain positive coprime integers")
    if threshold and numerator > denominator:
        raise ValueError(f"{label} threshold must lie in (0,1]")
    return Fraction(numerator, denominator)


def _fraction_document(value: Fraction) -> dict:
    value = Fraction(value)
    return {
        "numerator": value.numerator,
        "denominator": value.denominator,
        "canonical": f"{value.numerator}/{value.denominator}",
    }


def _procedure_semantics_mode(procedure: dict) -> str:
    legacy_fields = {"vote_weights", "quorum", "approval_threshold", "veto_offices"}
    compound_fields = {
        "conjunction",
        "eligible_members",
        "member_identity_by_office",
        "member_vote_weights",
        "threshold_clauses",
        "affected_member_consent",
        "authorization_lifecycle",
        "initiation_constraints",
        # The EP-7 gap probe's scalar field is deliberately recognized as a
        # new-semantic signal.  It is not silently ignored or guessed.
        "member_count_threshold",
    }
    declared = procedure.get("procedure_semantics")
    has_legacy = bool(legacy_fields & set(procedure))
    has_compound = bool(compound_fields & set(procedure))
    if declared in {None, PROCEDURE_SEMANTICS_LEGACY} and has_legacy and not has_compound:
        return PROCEDURE_SEMANTICS_LEGACY
    if (
        declared == PROCEDURE_SEMANTICS_COMPOUND
        and has_compound
        and not has_legacy
        and "member_count_threshold" not in procedure
    ):
        return PROCEDURE_SEMANTICS_COMPOUND
    return "INVALID_MIXED"


def _legacy_weight_metrics(agency: dict, proposal: dict, procedure: dict) -> dict:
    weights = {key: float(value) for key, value in procedure.get("vote_weights", {}).items()}
    eligible_weight = sum(weights.get(office_id, 0.0) for office_id in procedure.get("eligible_offices", []))
    participating_weight = approve_weight = reject_weight = 0.0
    vetoes: list[str] = []
    seen_offices: set[str] = set()
    for actor_id, ballot in sorted(proposal.get("ballots", {}).items()):
        office_id = ballot["office_id"]
        if office_id in seen_offices:
            raise ValueError(f"duplicate office ballot: {office_id}")
        seen_offices.add(office_id)
        office = agency.get("offices", {}).get(office_id, {})
        person = agency.get("persons", {}).get(ballot.get("person_id"), {})
        if (
            office_id not in procedure.get("eligible_offices", [])
            or office.get("status") != "active"
            or person.get("status") != "active"
            or office.get("holder_id") != ballot.get("person_id")
        ):
            raise ValueError(f"inactive or ineligible institutional voter: {actor_id}")
        weight = weights.get(office_id, 0.0)
        if ballot["decision"] != "abstain":
            participating_weight += weight
        if ballot["decision"] == "approve":
            approve_weight += weight
        elif ballot["decision"] == "reject":
            reject_weight += weight
            if office_id in procedure.get("veto_offices", []):
                vetoes.append(office_id)
    return {
        "eligible_weight": eligible_weight,
        "participating_weight": participating_weight,
        "approval_weight": approve_weight,
        "rejection_weight": reject_weight,
        "veto_offices": sorted(vetoes),
    }


def _action_path(action: dict, path: str) -> Any:
    current: Any = action
    tokens = str(path).split(".")
    if not tokens or tokens[0] != "preconditions":
        raise ValueError("procedure precondition paths must start with preconditions")
    for token in tokens:
        if not isinstance(current, dict) or token not in current:
            raise ValueError(f"required procedure precondition is missing: {path}")
        current = current[token]
    return current


def _validate_initiation_constraints(procedure: dict, office_id: str, action: dict) -> None:
    constraints = procedure.get("initiation_constraints")
    if constraints is None:
        return
    if not isinstance(constraints, dict):
        raise ValueError("procedure initiation_constraints must be an object")
    initiators = constraints.get("initiator_offices", [])
    if not isinstance(initiators, list) or any(not isinstance(item, str) for item in initiators):
        raise ValueError("procedure initiator_offices must be an array of identities")
    if initiators and office_id not in initiators:
        raise ValueError("proposing office is not an authorized procedure initiator")
    for clause in constraints.get("precondition_clauses", []):
        if not isinstance(clause, dict):
            raise ValueError("procedure precondition clause must be an object")
        path = str(clause.get("path", ""))
        if _action_path(action, path) != clause.get("equals"):
            raise ValueError(f"required procedure precondition did not pass: {path}")
        evidence_path = clause.get("evidence_sha256_path")
        if evidence_path is not None:
            digest = _action_path(action, str(evidence_path))
            if (
                not isinstance(digest, str)
                or len(digest) != 64
                or any(character not in "0123456789abcdef" for character in digest)
            ):
                raise ValueError(f"procedure precondition evidence is not a SHA-256: {evidence_path}")


def _actor_person_id(actor_id: str) -> str:
    country, role = actor_id.split("::", 1)
    return f"{country}::person::{role}"


def _office_for_role(country: str, role: str) -> str:
    suffix = {
        "government": "head_of_government",
        "military": "military_command",
        "opposition": "opposition_leader",
    }.get(role, role)
    return f"{country}::office::{suffix}"


def build_synthetic_agency(actors: dict[str, dict], country_names: list[str]) -> dict:
    """Build a referentially closed smoke ontology around the legacy actors."""

    agency: dict[str, Any] = {
        "schema": AGENCY_SCHEMA,
        "profile_status": AGENCY_PROFILE_SYNTHETIC,
        "persons": {},
        "offices": {},
        "institutions": {},
        "factions": {},
        "organizations": {},
        "members": {},
        "authority_edges": [],
        "procedures": {},
        "action_contracts": {
            action: {
                "action_type": action,
                "authority_scope": scope,
                "executor": "builtin_policy_executor",
                "status": "active",
            }
            for action, scope in sorted(ACTION_SCOPES.items())
        },
        "proposal_ledger": {},
        "proposal_archive_count": 0,
        "proposal_archive_hash": "GENESIS",
        "lifecycle_history": [],
        "protected_target_registry": {},
        "temporary_authorizations": {},
        "deadline_queue": {},
        "authorization_lifecycle_history": [],
    }

    for country in sorted(country_names):
        cabinet = f"{country}::institution::cabinet"
        security = f"{country}::institution::security_council"
        legislature = f"{country}::institution::legislature"
        agency["institutions"].update(
            {
                cabinet: {
                    "institution_id": cabinet,
                    "country": country,
                    "status": "active",
                    "institution_type": "executive",
                },
                security: {
                    "institution_id": security,
                    "country": country,
                    "status": "active",
                    "institution_type": "security_council",
                },
                legislature: {
                    "institution_id": legislature,
                    "country": country,
                    "status": "active",
                    "institution_type": "legislature",
                },
            }
        )

        role_records = {
            "government": ("head_of_government", cabinet),
            "military": ("military_command", security),
            "opposition": ("opposition_leader", legislature),
        }
        for role, (office_suffix, institution_id) in role_records.items():
            actor_id = f"{country}::{role}"
            person_id = f"{country}::person::{role}"
            office_id = f"{country}::office::{office_suffix}"
            actor = actors.get(actor_id)
            if actor is None:
                continue
            actor["person_id"] = person_id
            actor["office_id"] = office_id
            agency["persons"][person_id] = {
                "person_id": person_id,
                "country": country,
                "status": "active",
                "actor_id": actor_id,
                "attributes": {},
            }
            agency["offices"][office_id] = {
                "office_id": office_id,
                "country": country,
                "status": "active",
                "institution_id": institution_id,
                "holder_id": person_id,
                "history": [{"month_index": 0, "holder_id": person_id}],
            }

        country_offices = sorted(
            office_id
            for office_id, office in agency["offices"].items()
            if office.get("country") == country
        )
        member_id = f"{country}::member"
        agency["members"][member_id] = {
            "member_id": member_id,
            "country": country,
            "status": "active",
            "offices": country_offices,
            "consent_offices": country_offices,
        }

        government_person = f"{country}::person::government"
        military_person = f"{country}::person::military"
        opposition_person = f"{country}::person::opposition"
        agency["factions"].update(
            {
                f"{country}::faction::government": {
                    "faction_id": f"{country}::faction::government",
                    "country": country,
                    "status": "active",
                    "members": [government_person],
                    "seat_share": 0.55,
                },
                f"{country}::faction::opposition": {
                    "faction_id": f"{country}::faction::opposition",
                    "country": country,
                    "status": "active",
                    "members": [opposition_person],
                    "seat_share": 0.45,
                },
            }
        )
        agency["organizations"].update(
            {
                f"{country}::organization::armed_forces": {
                    "organization_id": f"{country}::organization::armed_forces",
                    "country": country,
                    "status": "active",
                    "members": [military_person],
                    "organization_type": "armed_forces",
                },
                f"{country}::organization::civil_service": {
                    "organization_id": f"{country}::organization::civil_service",
                    "country": country,
                    "status": "active",
                    "members": [government_person],
                    "organization_type": "civil_service",
                },
            }
        )

        office_authority = {
            "head_of_government": {
                "agenda": 0.85,
                "appointment": 0.75,
                "budget": 0.82,
                "foreign_policy": 0.80,
                "legislation": 0.68,
                "administration": 0.82,
            },
            "military_command": {"force": 0.88, "veto": 1.0, "administration": 0.36},
            "opposition_leader": {"agenda": 0.42, "legislation": 0.38},
        }
        for suffix, scopes in office_authority.items():
            office_id = f"{country}::office::{suffix}"
            for scope, weight in sorted(scopes.items()):
                agency["authority_edges"].append(
                    {
                        "edge_id": f"{office_id}::{scope}",
                        "subject_kind": "office",
                        "subject_id": office_id,
                        "scope": scope,
                        "weight": weight,
                        "status": "active",
                        "valid_from_month": 0,
                        "valid_to_month": None,
                    }
                )

        cabinet_proc = f"{country}::procedure::cabinet"
        security_proc = f"{country}::procedure::security_council"
        parliamentary_proc = f"{country}::procedure::parliament"
        agency["procedures"].update(
            {
                cabinet_proc: {
                    "procedure_id": cabinet_proc,
                    "country": country,
                    "status": "active",
                    "institution_id": cabinet,
                    "family": "executive_council",
                    "procedure_semantics": PROCEDURE_SEMANTICS_LEGACY,
                    "eligible_offices": [f"{country}::office::head_of_government"],
                    "vote_weights": {f"{country}::office::head_of_government": 1.0},
                    "quorum": 1.0,
                    "approval_threshold": 0.5,
                    "veto_offices": [],
                    "authorized_scopes": [
                        "agenda",
                        "appointment",
                        "budget",
                        "foreign_policy",
                        "legislation",
                        "administration",
                    ],
                },
                security_proc: {
                    "procedure_id": security_proc,
                    "country": country,
                    "status": "active",
                    "institution_id": security,
                    "family": "military_command",
                    "procedure_semantics": PROCEDURE_SEMANTICS_LEGACY,
                    "eligible_offices": [
                        f"{country}::office::head_of_government",
                        f"{country}::office::military_command",
                    ],
                    "vote_weights": {
                        f"{country}::office::head_of_government": 0.55,
                        f"{country}::office::military_command": 0.45,
                    },
                    "quorum": 0.5,
                    "approval_threshold": 0.5,
                    "veto_offices": [f"{country}::office::military_command"],
                    "authorized_scopes": ["force", "foreign_policy", "administration"],
                },
                parliamentary_proc: {
                    "procedure_id": parliamentary_proc,
                    "country": country,
                    "status": "active",
                    "institution_id": legislature,
                    "family": "parliamentary_vote",
                    "procedure_semantics": PROCEDURE_SEMANTICS_LEGACY,
                    "eligible_offices": [
                        f"{country}::office::head_of_government",
                        f"{country}::office::opposition_leader",
                    ],
                    "vote_weights": {
                        f"{country}::office::head_of_government": 0.55,
                        f"{country}::office::opposition_leader": 0.45,
                    },
                    "quorum": 0.5,
                    "approval_threshold": 0.5,
                    "veto_offices": [],
                    "authorized_scopes": ["agenda", "legislation"],
                },
            }
        )

    agency["authority_edges"] = sorted(agency["authority_edges"], key=lambda item: item["edge_id"])
    return agency


def _active_at(record: dict, month_index: int) -> bool:
    if record.get("status") != "active":
        return False
    start = int(record.get("valid_from_month", 0))
    end = record.get("valid_to_month")
    return month_index >= start and (end is None or month_index <= int(end))


def effective_authority(agency: dict, person_id: str, scope: str, month_index: int) -> float:
    if scope not in AUTHORITY_SCOPES:
        raise ValueError(f"unknown authority scope: {scope}")
    person = agency.get("persons", {}).get(person_id)
    if not person or person.get("status") != "active":
        return 0.0
    subject_ids = {person_id}
    subject_ids.update(
        office_id
        for office_id, office in agency.get("offices", {}).items()
        if office.get("status") == "active" and office.get("holder_id") == person_id
    )
    total = 0.0
    for edge in agency.get("authority_edges", []):
        if (
            edge.get("subject_id") in subject_ids
            and edge.get("scope") == scope
            and _active_at(edge, month_index)
        ):
            total += float(edge.get("weight", 0.0))
    return max(0.0, min(1.0, total))


def _procedure_for_action(
    agency: dict,
    country: str,
    action_type: str,
    office_id: str | None = None,
) -> str:
    scope = ACTION_SCOPES[action_type]
    preferred = (
        ["security_council", "cabinet", "parliament"]
        if scope == "force"
        else ["parliament", "cabinet", "security_council"]
        if scope in {"agenda", "legislation"}
        else ["cabinet", "security_council", "parliament"]
    )
    procedures = agency.get("procedures", {})
    for suffix in preferred:
        procedure_id = f"{country}::procedure::{suffix}"
        procedure = procedures.get(procedure_id)
        if (
            procedure
            and procedure.get("status") == "active"
            and scope in procedure.get("authorized_scopes", [])
            and (office_id is None or office_id in procedure.get("eligible_offices", []))
        ):
            return procedure_id
    raise ValueError(f"no eligible registered procedure for action {action_type!r} in {country!r}")


def submit_proposal(
    state: dict,
    actor_id: str,
    action: dict,
    procedure_id: str | None = None,
    *,
    month_index: int,
) -> dict:
    agency = state.get("agency", {})
    actor = state.get("actors", {}).get(actor_id)
    if actor is None:
        raise ValueError(f"unknown proposing actor: {actor_id}")
    action_type = str(action.get("type", ""))
    contract = agency.get("action_contracts", {}).get(action_type)
    if not contract or contract.get("status") != "active":
        raise ValueError(f"unknown or inactive action type: {action_type}")
    country = actor.get("country")
    procedure_id = procedure_id or _procedure_for_action(
        agency, country, action_type, actor.get("office_id")
    )
    procedure = agency.get("procedures", {}).get(procedure_id)
    if not procedure or procedure.get("status") != "active":
        raise ValueError(f"unknown or inactive procedure: {procedure_id}")
    if procedure.get("country") != country:
        raise ValueError("proposal procedure belongs to another country")
    scope = contract["authority_scope"]
    if scope not in procedure.get("authorized_scopes", []):
        raise ValueError(f"procedure {procedure_id} cannot authorize scope {scope}")
    office_id = actor.get("office_id")
    if office_id not in procedure.get("eligible_offices", []):
        raise ValueError(f"actor office {office_id!r} is not eligible for procedure {procedure_id}")
    _validate_initiation_constraints(procedure, office_id, action)
    normalized_action = {
        "type": action_type,
        "target": str(action.get("target", country)),
        "intensity": max(0.0, min(1.0, float(action.get("intensity", 0.0)))),
    }
    for key in (
        "crisis_id",
        "side",
        "deadline_month",
        "terms",
        "treaty_id",
        "party",
        "offeror",
        "accepted_by",
        "source",
        "event",
        "treaty",
        "protected_targets",
        "preconditions",
        "temporary_authorization_id",
    ):
        if key in action:
            normalized_action[key] = copy.deepcopy(action[key])
    ordinal = sum(
        1
        for item in agency.get("proposal_ledger", {}).values()
        if item.get("month_index") == int(month_index) and item.get("proposer_actor_id") == actor_id
    )
    proposal_id = canonical_json_hash(
        {
            "actor_id": actor_id,
            "action": normalized_action,
            "procedure_id": procedure_id,
            "month_index": int(month_index),
            "ordinal": ordinal,
        }
    )
    record = {
        "proposal_id": proposal_id,
        "month_index": int(month_index),
        "proposer_actor_id": actor_id,
        "proposer_person_id": actor["person_id"],
        "proposer_office_id": office_id,
        "procedure_id": procedure_id,
        "authority_scope": scope,
        "action": normalized_action,
        "perceived_state_sha256": canonical_json_hash(actor.get("perceptions", {})),
        "status": "proposed",
        "ballots": {},
        "member_consents": {},
        "stage_history": [
            {
                "stage": "proposed",
                "month_index": int(month_index),
                "record_sha256": canonical_json_hash(normalized_action),
            }
        ],
        "procedure_report": None,
        "execution_report": None,
    }
    agency.setdefault("proposal_ledger", {})[proposal_id] = record
    return record


def cast_ballot(
    state: dict,
    proposal_id: str,
    actor_id: str,
    decision: str,
    *,
    month_index: int,
) -> dict:
    agency = state.get("agency", {})
    proposal = agency.get("proposal_ledger", {}).get(proposal_id)
    if proposal is None:
        raise ValueError(f"unknown proposal: {proposal_id}")
    if proposal.get("status") != "proposed":
        raise ValueError("ballots may be cast only on proposed actions")
    if decision not in {"approve", "reject", "abstain"}:
        raise ValueError(f"invalid ballot decision: {decision}")
    actor = state.get("actors", {}).get(actor_id)
    if actor is None:
        raise ValueError(f"unknown voting actor: {actor_id}")
    procedure = agency["procedures"][proposal["procedure_id"]]
    office_id = actor.get("office_id")
    if office_id not in procedure.get("eligible_offices", []):
        raise ValueError(f"actor office {office_id!r} is not eligible to vote")
    if actor_id in proposal["ballots"]:
        raise ValueError(f"duplicate ballot from {actor_id}")
    ballot = {
        "actor_id": actor_id,
        "person_id": actor["person_id"],
        "office_id": office_id,
        "decision": decision,
        "month_index": int(month_index),
        "perceived_state_sha256": canonical_json_hash(actor.get("perceptions", {})),
    }
    ballot["ballot_sha256"] = canonical_json_hash(ballot)
    proposal["ballots"][actor_id] = ballot
    return ballot


def cast_member_consent(
    state: dict,
    proposal_id: str,
    actor_id: str,
    decision: str,
    *,
    month_index: int,
) -> dict:
    """Record one member-bound affirmative or negative protected-target consent."""

    agency = state.get("agency", {})
    proposal = agency.get("proposal_ledger", {}).get(proposal_id)
    if proposal is None:
        raise ValueError(f"unknown proposal: {proposal_id}")
    if proposal.get("status") != "proposed":
        raise ValueError("member consent may be recorded only on proposed actions")
    if decision not in {"approve", "reject"}:
        raise ValueError("member consent must be approve or reject")
    actor = state.get("actors", {}).get(actor_id)
    if actor is None:
        raise ValueError(f"unknown consenting actor: {actor_id}")
    office_id = actor.get("office_id")
    candidates = [
        member_id
        for member_id, member in agency.get("members", {}).items()
        if office_id in member.get("consent_offices", []) and member.get("status") == "active"
    ]
    if len(candidates) != 1:
        raise ValueError("consenting office must resolve to exactly one active member")
    member_id = candidates[0]
    consents = proposal.setdefault("member_consents", {})
    if member_id in consents:
        raise ValueError(f"duplicate member consent: {member_id}")
    record = {
        "member_id": member_id,
        "actor_id": actor_id,
        "person_id": actor.get("person_id"),
        "office_id": office_id,
        "decision": decision,
        "month_index": int(month_index),
    }
    record["consent_sha256"] = canonical_json_hash(record)
    consents[member_id] = record
    return record


def _finalize_procedure_decision(
    proposal: dict,
    report: dict,
    *,
    month_index: int,
    effective_time: str,
) -> dict:
    unsigned = {key: copy.deepcopy(value) for key, value in report.items() if key != "report_sha256"}
    report["report_sha256"] = canonical_json_hash(unsigned)
    decision = report["decision"]
    proposal["procedure_report"] = report
    proposal["status"] = decision
    proposal["stage_history"].append(
        {
            "stage": decision,
            "month_index": int(month_index),
            "effective_time": effective_time,
            "record_sha256": report["report_sha256"],
        }
    )
    return report


def _evaluate_legacy_proposal(
    agency: dict,
    proposal: dict,
    procedure: dict,
    *,
    month_index: int,
    effective_time: str,
) -> dict:
    metrics = _legacy_weight_metrics(agency, proposal, procedure)
    eligible_weight = metrics["eligible_weight"]
    participating_weight = metrics["participating_weight"]
    approve_weight = metrics["approval_weight"]
    quorum_passed = eligible_weight > 0 and participating_weight / eligible_weight >= float(
        procedure.get("quorum", 1.0)
    )
    threshold_passed = participating_weight > 0 and approve_weight / participating_weight >= float(
        procedure.get("approval_threshold", 0.5)
    )
    veto_passed = not metrics["veto_offices"]
    decision = "authorized" if quorum_passed and threshold_passed and veto_passed else "rejected"
    report = {
        "procedure_id": proposal["procedure_id"],
        "eligible_weight": eligible_weight,
        "participating_weight": participating_weight,
        "approval_weight": approve_weight,
        "rejection_weight": metrics["rejection_weight"],
        "quorum_passed": quorum_passed,
        "threshold_passed": threshold_passed,
        "veto_passed": veto_passed,
        "veto_offices": metrics["veto_offices"],
        "decision": decision,
    }
    return _finalize_procedure_decision(
        proposal, report, month_index=month_index, effective_time=effective_time
    )


def _mixed_semantics_fail_closed(
    agency: dict,
    proposal: dict,
    procedure: dict,
    *,
    month_index: int,
    effective_time: str,
) -> dict:
    try:
        metrics = _legacy_weight_metrics(agency, proposal, procedure)
    except (KeyError, TypeError, ValueError):
        metrics = {
            "eligible_weight": 0.0,
            "participating_weight": 0.0,
            "approval_weight": 0.0,
            "rejection_weight": 0.0,
            "veto_offices": [],
        }
    eligible = metrics["eligible_weight"]
    participating = metrics["participating_weight"]
    report = {
        "schema": "HWS35-PROCEDURE-REPORT-1",
        "procedure_id": proposal["procedure_id"],
        "proposal_causal_id": proposal.get("proposal_id", "UNBOUND_LEGACY_PROBE_PROPOSAL"),
        "semantics_version": "INVALID_MIXED",
        "eligible_weight": eligible,
        "participating_weight": participating,
        "approval_weight": metrics["approval_weight"],
        "rejection_weight": metrics["rejection_weight"],
        "quorum_passed": bool(
            eligible > 0
            and participating / eligible >= float(procedure.get("quorum", 1.0))
        ),
        "threshold_passed": bool(
            participating > 0
            and metrics["approval_weight"] / participating
            >= float(procedure.get("approval_threshold", 0.5))
        ),
        "veto_passed": not metrics["veto_offices"],
        "veto_offices": metrics["veto_offices"],
        "threshold_clauses": [],
        "affected_member_resolution": [],
        "required_consents": [],
        "effective_time": effective_time,
        "expiry_deadline": None,
        "ratification_dependency": None,
        "temporary_authorization_id": None,
        "final_authorization_state": "FAIL_CLOSED",
        "fail_closed_reason": "MIXED_OR_UNVERSIONED_PROCEDURE_SEMANTICS",
        "decision": "rejected",
    }
    return _finalize_procedure_decision(
        proposal, report, month_index=month_index, effective_time=effective_time
    )


def _compound_vote_state(agency: dict, proposal: dict, procedure: dict) -> dict:
    eligible_offices = procedure.get("eligible_offices")
    eligible_members = procedure.get("eligible_members")
    office_member = procedure.get("member_identity_by_office")
    member_weights = procedure.get("member_vote_weights")
    if (
        not isinstance(eligible_offices, list)
        or not eligible_offices
        or len(eligible_offices) != len(set(eligible_offices))
    ):
        raise ValueError("compound eligible offices must be non-empty and unique")
    if (
        not isinstance(eligible_members, list)
        or not eligible_members
        or len(eligible_members) != len(set(eligible_members))
    ):
        raise ValueError("compound eligible members must be non-empty and unique")
    if not isinstance(office_member, dict) or set(office_member) != set(eligible_offices):
        raise ValueError("compound office/member mapping must exactly cover eligible offices")
    if set(office_member.values()) != set(eligible_members):
        raise ValueError("compound office/member mapping must cover eligible members")
    if not isinstance(member_weights, dict) or set(member_weights) != set(eligible_members):
        raise ValueError("compound member weights must exactly cover eligible members")
    exact_weights = {
        member_id: _ratio_fraction(value, f"member weight {member_id}")
        for member_id, value in member_weights.items()
    }
    members = agency.get("members", {})
    for member_id in eligible_members:
        member = members.get(member_id)
        if not isinstance(member, dict) or member.get("status") != "active":
            raise ValueError(f"compound member is unknown or inactive: {member_id}")
        mapped = sorted(
            office for office, resolved in office_member.items() if resolved == member_id
        )
        if any(office not in member.get("offices", []) for office in mapped):
            raise ValueError(f"compound member/office registry mismatch: {member_id}")

    decisions_by_member: dict[str, set[str]] = {}
    ballot_offices_by_member: dict[str, list[str]] = {}
    seen_offices: set[str] = set()
    for actor_id, ballot in sorted(proposal.get("ballots", {}).items()):
        office_id = ballot.get("office_id")
        if office_id in seen_offices:
            raise ValueError(f"duplicate office ballot: {office_id}")
        seen_offices.add(office_id)
        member_id = office_member.get(office_id)
        office = agency.get("offices", {}).get(office_id, {})
        person = agency.get("persons", {}).get(ballot.get("person_id"), {})
        if (
            member_id is None
            or office.get("status") != "active"
            or person.get("status") != "active"
            or office.get("holder_id") != ballot.get("person_id")
        ):
            raise ValueError(f"inactive or unresolved compound voter: {actor_id}")
        decisions_by_member.setdefault(member_id, set()).add(ballot.get("decision"))
        ballot_offices_by_member.setdefault(member_id, []).append(office_id)
    conflicts = sorted(member for member, decisions in decisions_by_member.items() if len(decisions) > 1)
    if conflicts:
        raise ValueError(f"conflicting ballots for stable member identities: {conflicts}")
    member_decisions = {
        member: next(iter(decisions)) for member, decisions in decisions_by_member.items()
    }
    participating = sorted(
        member for member, decision in member_decisions.items() if decision != "abstain"
    )
    approving = sorted(
        member for member, decision in member_decisions.items() if decision == "approve"
    )
    rejecting = sorted(
        member for member, decision in member_decisions.items() if decision == "reject"
    )
    return {
        "eligible": sorted(eligible_members),
        "participating": participating,
        "approving": approving,
        "rejecting": rejecting,
        "ballot_offices_by_member": {
            member: sorted(offices) for member, offices in sorted(ballot_offices_by_member.items())
        },
        "weights": exact_weights,
        "eligible_weight": sum(exact_weights.values(), Fraction(0, 1)),
        "participating_weight": sum(
            (exact_weights[member] for member in participating), Fraction(0, 1)
        ),
        "approval_weight": sum(
            (exact_weights[member] for member in approving), Fraction(0, 1)
        ),
        "rejection_weight": sum(
            (exact_weights[member] for member in rejecting), Fraction(0, 1)
        ),
    }


def _resolve_affected_member_consents(
    agency: dict, proposal: dict, procedure: dict
) -> tuple[list[dict], list[dict], bool]:
    configuration = procedure.get("affected_member_consent")
    target_references = proposal.get("action", {}).get("protected_targets", [])
    if target_references and configuration is None:
        raise ValueError("protected targets require explicit affected-member consent semantics")
    if configuration is None:
        return [], [], True
    if (
        not isinstance(configuration, dict)
        or configuration.get("mode") != "REQUIRED"
        or configuration.get("conjunction") != "ALL"
    ):
        raise ValueError("affected-member consent semantics are malformed")
    protected_types = configuration.get("protected_target_types")
    if (
        not isinstance(protected_types, list)
        or not protected_types
        or len(protected_types) != len(set(protected_types))
    ):
        raise ValueError("protected target types must be non-empty and unique")
    if not isinstance(target_references, list) or not target_references:
        raise ValueError("mandatory affected-member target resolution is absent")
    registry = agency.get("protected_target_registry", {})
    members = agency.get("members", {})
    resolution: list[dict] = []
    affected: set[str] = set()
    for reference in target_references:
        if not isinstance(reference, dict):
            raise ValueError("protected target reference must be an object")
        target_id = reference.get("target_id")
        target_type = reference.get("target_type")
        if target_type not in protected_types:
            raise ValueError(f"protected target type is not configured: {target_type}")
        binding = registry.get(target_id)
        if (
            not isinstance(binding, dict)
            or binding.get("status") != "active"
            or binding.get("target_id") != target_id
            or binding.get("target_type") != target_type
        ):
            raise ValueError(f"mandatory protected target cannot be resolved: {target_id}")
        resolved = binding.get("affected_member_ids")
        if (
            not isinstance(resolved, list)
            or not resolved
            or len(resolved) != len(set(resolved))
            or any(
                member_id not in members or members[member_id].get("status") != "active"
                for member_id in resolved
            )
        ):
            raise ValueError(f"mandatory affected-member identity resolution failed: {target_id}")
        affected.update(resolved)
        resolution.append(
            {
                "target_id": target_id,
                "target_type": target_type,
                "affected_member_ids": sorted(resolved),
                "binding_sha256": canonical_json_hash(binding),
            }
        )
    consent_ledger = proposal.get("member_consents", {})
    results = []
    for member_id in sorted(affected):
        record = consent_ledger.get(member_id)
        decision = record.get("decision") if isinstance(record, dict) else "missing"
        results.append(
            {
                "member_id": member_id,
                "decision": decision,
                "consent_sha256": record.get("consent_sha256") if isinstance(record, dict) else None,
                "passed": decision == "approve",
            }
        )
    return resolution, results, all(item["passed"] for item in results)


def _validate_temporary_lifecycle(
    agency: dict, procedure: dict, effective_time: str
) -> tuple[int, str] | None:
    lifecycle = procedure.get("authorization_lifecycle")
    if lifecycle is None:
        return None
    if not isinstance(lifecycle, dict) or lifecycle.get("mode") != "TEMPORARY":
        raise ValueError("authorization lifecycle mode must be TEMPORARY")
    validity = lifecycle.get("validity")
    if not isinstance(validity, dict) or validity.get("unit") != "DAY":
        raise ValueError("temporary authorization validity must use exact DAY units")
    days = validity.get("value")
    if isinstance(days, bool) or not isinstance(days, int) or days <= 0:
        raise ValueError("temporary authorization day validity must be a positive integer")
    dependency = lifecycle.get("ratification_procedure_id")
    if (
        not isinstance(dependency, str)
        or dependency not in agency.get("procedures", {})
        or dependency == procedure.get("procedure_id")
    ):
        raise ValueError("temporary authorization ratification dependency is invalid")
    if lifecycle.get("tie_break") != DEADLINE_TIE_BREAK:
        raise ValueError("temporary authorization tie-break semantics are unsupported")
    parse_hws_time(effective_time)
    return days, dependency


def _create_temporary_authorization(
    agency: dict,
    proposal: dict,
    procedure: dict,
    *,
    effective_time: str,
    days: int,
    ratification_dependency: str,
) -> dict:
    expiry = add_exact_days(effective_time, days)
    authorization_id = canonical_json_hash(
        {
            "schema": "HWS35-TEMPORARY-AUTHORIZATION-ID-1",
            "source_proposal_id": proposal["proposal_id"],
            "procedure_id": procedure["procedure_id"],
            "effective_time": effective_time,
            "expiry_deadline": expiry,
            "ratification_procedure_id": ratification_dependency,
        }
    )
    deadline_id = canonical_json_hash(
        {
            "schema": "HWS35-DEADLINE-ID-1",
            "kind": "TEMPORARY_AUTHORIZATION_EXPIRY",
            "temporary_authorization_id": authorization_id,
            "deadline": expiry,
        }
    )
    record = {
        "schema": "HWS35-TEMPORARY-AUTHORIZATION-1",
        "temporary_authorization_id": authorization_id,
        "source_proposal_id": proposal["proposal_id"],
        "source_procedure_id": procedure["procedure_id"],
        "action_sha256": canonical_json_hash(proposal["action"]),
        "status": "TEMPORARY_ACTIVE",
        "effective_time": effective_time,
        "expiry_deadline": expiry,
        "ratification_procedure_id": ratification_dependency,
        "deadline_id": deadline_id,
        "effect_application_id": None,
        "ratification_proposal_id": None,
        "expired_at": None,
        "history": [
            {
                "state": "TEMPORARY_ACTIVE",
                "effective_time": effective_time,
                "causal_proposal_id": proposal["proposal_id"],
            }
        ],
    }
    if authorization_id in agency.setdefault("temporary_authorizations", {}):
        raise ValueError("temporary authorization identity already exists")
    agency["temporary_authorizations"][authorization_id] = record
    agency.setdefault("deadline_queue", {})[deadline_id] = {
        "deadline_id": deadline_id,
        "kind": "TEMPORARY_AUTHORIZATION_EXPIRY",
        "target_id": authorization_id,
        "deadline": expiry,
        "status": "PENDING",
        "causal_proposal_id": proposal["proposal_id"],
    }
    history = {
        "state": "TEMPORARY_ACTIVE",
        "temporary_authorization_id": authorization_id,
        "effective_time": effective_time,
        "causal_proposal_id": proposal["proposal_id"],
    }
    history["record_sha256"] = canonical_json_hash(history)
    agency.setdefault("authorization_lifecycle_history", []).append(history)
    proposal["temporary_authorization_id"] = authorization_id
    return record


def _evaluate_compound_proposal(
    state: dict,
    proposal: dict,
    procedure: dict,
    *,
    month_index: int,
    effective_time: str,
) -> dict:
    agency = state["agency"]
    vote_state = None
    clause_reports: list[dict] = []
    resolution: list[dict] = []
    consent_results: list[dict] = []
    try:
        if procedure.get("conjunction") != COMPOUND_CONJUNCTION:
            raise ValueError("compound procedure conjunction must be ALL")
        vote_state = _compound_vote_state(agency, proposal, procedure)
        clauses = procedure.get("threshold_clauses")
        if not isinstance(clauses, list) or not clauses:
            raise ValueError("compound procedure requires ordered threshold clauses")
        clause_ids: set[str] = set()
        for clause in clauses:
            if not isinstance(clause, dict):
                raise ValueError("compound threshold clause must be an object")
            clause_id = clause.get("clause_id")
            basis = clause.get("basis")
            denominator_basis = clause.get("denominator")
            if not isinstance(clause_id, str) or not clause_id or clause_id in clause_ids:
                raise ValueError("compound threshold clause identity is missing or duplicate")
            clause_ids.add(clause_id)
            if basis not in THRESHOLD_BASES or denominator_basis not in THRESHOLD_DENOMINATORS:
                raise ValueError(f"unsupported compound threshold axis: {basis}/{denominator_basis}")
            threshold = _ratio_fraction(
                clause.get("threshold"), f"threshold clause {clause_id}", threshold=True
            )
            if basis == "APPROVAL_WEIGHT":
                numerator = vote_state["approval_weight"]
                denominator = vote_state[
                    "eligible_weight" if denominator_basis == "ELIGIBLE" else "participating_weight"
                ]
            else:
                numerator = Fraction(len(vote_state["approving"]), 1)
                denominator = Fraction(
                    len(
                        vote_state[
                            "eligible" if denominator_basis == "ELIGIBLE" else "participating"
                        ]
                    ),
                    1,
                )
            passed = denominator > 0 and numerator / denominator >= threshold
            clause_reports.append(
                {
                    "clause_id": clause_id,
                    "basis": basis,
                    "denominator_basis": denominator_basis,
                    "numerator": _fraction_document(numerator),
                    "value": (
                        _fraction_document(numerator / denominator)
                        if denominator > 0
                        else None
                    ),
                    "denominator": _fraction_document(denominator),
                    "threshold": _fraction_document(threshold),
                    "passed": passed,
                }
            )
        resolution, consent_results, consent_passed = _resolve_affected_member_consents(
            agency, proposal, procedure
        )
        lifecycle = _validate_temporary_lifecycle(agency, procedure, effective_time)
    except (KeyError, TypeError, ValueError) as exc:
        empty = Fraction(0, 1)
        resolved_vote_state = vote_state or {
            "eligible": [],
            "participating": [],
            "approving": [],
            "rejecting": [],
            "ballot_offices_by_member": {},
            "eligible_weight": empty,
            "participating_weight": empty,
            "approval_weight": empty,
            "rejection_weight": empty,
        }
        report = {
            "schema": "HWS35-PROCEDURE-REPORT-1",
            "procedure_id": proposal["procedure_id"],
            "proposal_causal_id": proposal["proposal_id"],
            "semantics_version": PROCEDURE_SEMANTICS_COMPOUND,
            "eligible_members": resolved_vote_state["eligible"],
            "eligible_weight": float(resolved_vote_state["eligible_weight"]),
            "eligible_weight_exact": _fraction_document(resolved_vote_state["eligible_weight"]),
            "participating_members": resolved_vote_state["participating"],
            "participating_weight": float(resolved_vote_state["participating_weight"]),
            "participating_weight_exact": _fraction_document(resolved_vote_state["participating_weight"]),
            "approval_weight": float(resolved_vote_state["approval_weight"]),
            "approval_weight_exact": _fraction_document(resolved_vote_state["approval_weight"]),
            "rejection_weight": float(resolved_vote_state["rejection_weight"]),
            "rejection_weight_exact": _fraction_document(resolved_vote_state["rejection_weight"]),
            "threshold_clauses": clause_reports,
            "conjunction": COMPOUND_CONJUNCTION,
            "stable_member_count_identities": {
                "eligible": resolved_vote_state["eligible"],
                "participating": resolved_vote_state["participating"],
                "approving": resolved_vote_state["approving"],
                "rejecting": resolved_vote_state["rejecting"],
                "ballot_offices_by_member": resolved_vote_state["ballot_offices_by_member"],
            },
            "affected_member_resolution": resolution,
            "required_consents": consent_results,
            "effective_time": effective_time,
            "temporary_authorization_id": None,
            "expiry_deadline": None,
            "ratification_dependency": None,
            "final_authorization_state": "FAIL_CLOSED",
            "fail_closed_reason": str(exc),
            "decision": "rejected",
        }
        return _finalize_procedure_decision(
            proposal, report, month_index=month_index, effective_time=effective_time
        )

    threshold_passed = all(item["passed"] for item in clause_reports)
    authorized = threshold_passed and consent_passed
    temporary = None
    if authorized and lifecycle is not None:
        days, dependency = lifecycle
        temporary = _create_temporary_authorization(
            agency,
            proposal,
            procedure,
            effective_time=effective_time,
            days=days,
            ratification_dependency=dependency,
        )
    decision = "authorized" if authorized else "rejected"
    final_state = "TEMPORARY_AUTHORIZED" if temporary else "AUTHORIZED" if authorized else "REJECTED"
    report = {
        "schema": "HWS35-PROCEDURE-REPORT-1",
        "procedure_id": proposal["procedure_id"],
        "proposal_causal_id": proposal["proposal_id"],
        "semantics_version": PROCEDURE_SEMANTICS_COMPOUND,
        "eligible_members": vote_state["eligible"],
        "eligible_weight": float(vote_state["eligible_weight"]),
        "eligible_weight_exact": _fraction_document(vote_state["eligible_weight"]),
        "participating_members": vote_state["participating"],
        "participating_weight": float(vote_state["participating_weight"]),
        "participating_weight_exact": _fraction_document(vote_state["participating_weight"]),
        "approval_weight": float(vote_state["approval_weight"]),
        "approval_weight_exact": _fraction_document(vote_state["approval_weight"]),
        "rejection_weight": float(vote_state["rejection_weight"]),
        "rejection_weight_exact": _fraction_document(vote_state["rejection_weight"]),
        "threshold_clauses": clause_reports,
        "conjunction": COMPOUND_CONJUNCTION,
        "stable_member_count_identities": {
            "eligible": vote_state["eligible"],
            "participating": vote_state["participating"],
            "approving": vote_state["approving"],
            "rejecting": vote_state["rejecting"],
            "ballot_offices_by_member": vote_state["ballot_offices_by_member"],
        },
        "affected_member_resolution": resolution,
        "required_consents": consent_results,
        "effective_time": effective_time,
        "temporary_authorization_id": temporary.get("temporary_authorization_id") if temporary else None,
        "expiry_deadline": temporary.get("expiry_deadline") if temporary else None,
        "ratification_dependency": temporary.get("ratification_procedure_id") if temporary else None,
        "final_authorization_state": final_state,
        "decision": decision,
    }
    return _finalize_procedure_decision(
        proposal, report, month_index=month_index, effective_time=effective_time
    )


def evaluate_proposal(state: dict, proposal_id: str, *, month_index: int) -> dict:
    agency = state["agency"]
    proposal = agency["proposal_ledger"][proposal_id]
    if proposal.get("status") != "proposed":
        return proposal.get("procedure_report") or {}
    procedure = agency["procedures"][proposal["procedure_id"]]
    if proposal["authority_scope"] not in procedure.get("authorized_scopes", []):
        raise ValueError("procedure/action scope mismatch")
    effective_time = str(state.get("time", f"month+{int(month_index)}"))
    mode = _procedure_semantics_mode(procedure)
    if mode == PROCEDURE_SEMANTICS_LEGACY:
        return _evaluate_legacy_proposal(
            agency,
            proposal,
            procedure,
            month_index=month_index,
            effective_time=effective_time,
        )
    if mode == PROCEDURE_SEMANTICS_COMPOUND:
        return _evaluate_compound_proposal(
            state,
            proposal,
            procedure,
            month_index=month_index,
            effective_time=effective_time,
        )
    return _mixed_semantics_fail_closed(
        agency,
        proposal,
        procedure,
        month_index=month_index,
        effective_time=effective_time,
    )


def pending_authorization_deadlines(state: dict, start_time: str, end_time: str) -> list[dict]:
    """Return pending authorization deadlines crossed by an advancing tick."""

    deadlines = state.get("agency", {}).get("deadline_queue", {})
    due = []
    for deadline_id, record in deadlines.items():
        if not isinstance(record, dict) or record.get("deadline_id") != deadline_id:
            raise ValueError("authorization deadline identity mismatch")
        if record.get("status") != "PENDING":
            continue
        deadline = record.get("deadline")
        if not isinstance(deadline, str):
            raise ValueError(f"authorization deadline time is missing: {deadline_id}")
        if time_in_open_closed_interval(deadline, start_time, end_time):
            due.append(copy.deepcopy(record))
    return sorted(due, key=lambda item: (parse_hws_time(item["deadline"]), item["deadline_id"]))


def apply_authorization_deadline(state: dict, deadline_id: str, *, effective_time: str) -> dict:
    agency = state.get("agency", {})
    deadline = agency.get("deadline_queue", {}).get(deadline_id)
    if not isinstance(deadline, dict) or deadline.get("status") != "PENDING":
        raise ValueError(f"authorization deadline is unknown or not pending: {deadline_id}")
    if deadline.get("deadline") != effective_time:
        raise ValueError("authorization deadline effective time mismatch")
    authorization_id = deadline.get("target_id")
    authorization = agency.get("temporary_authorizations", {}).get(authorization_id)
    if not isinstance(authorization, dict):
        raise ValueError("authorization deadline target is missing")
    if authorization.get("deadline_id") != deadline_id:
        raise ValueError("authorization/deadline causal binding mismatch")
    if authorization.get("status") == "RATIFIED":
        deadline["status"] = "CANCELLED_RATIFIED"
        return {
            "deadline_id": deadline_id,
            "temporary_authorization_id": authorization_id,
            "transition": "NO_OP_ALREADY_RATIFIED",
            "effective_time": effective_time,
        }
    if authorization.get("status") != "TEMPORARY_ACTIVE":
        raise ValueError("deadline may expire only an active temporary authorization")
    authorization["status"] = "EXPIRED"
    authorization["expired_at"] = effective_time
    authorization["history"].append(
        {
            "state": "EXPIRED",
            "effective_time": effective_time,
            "causal_deadline_id": deadline_id,
        }
    )
    deadline["status"] = "FIRED"
    deadline["fired_at"] = effective_time
    history = {
        "state": "EXPIRED",
        "temporary_authorization_id": authorization_id,
        "effective_time": effective_time,
        "causal_deadline_id": deadline_id,
    }
    history["record_sha256"] = canonical_json_hash(history)
    agency.setdefault("authorization_lifecycle_history", []).append(history)
    return {
        "deadline_id": deadline_id,
        "temporary_authorization_id": authorization_id,
        "transition": "EXPIRED",
        "effective_time": effective_time,
        "record_sha256": history["record_sha256"],
    }


def _ratify_temporary_authorization(
    state: dict,
    proposal: dict,
    *,
    effective_time: str,
) -> dict:
    authorization_id = proposal.get("action", {}).get("temporary_authorization_id")
    authorization = state.get("agency", {}).get("temporary_authorizations", {}).get(
        authorization_id
    )
    if not isinstance(authorization, dict):
        return {
            "passed": False,
            "transition": "RATIFICATION_TARGET_UNRESOLVED",
            "temporary_authorization_id": authorization_id,
        }
    if proposal.get("procedure_id") != authorization.get("ratification_procedure_id"):
        return {
            "passed": False,
            "transition": "RATIFICATION_DEPENDENCY_MISMATCH",
            "temporary_authorization_id": authorization_id,
        }
    deadline = authorization.get("expiry_deadline")
    try:
        late = parse_hws_time(effective_time) >= parse_hws_time(deadline)
    except (TypeError, ValueError):
        return {
            "passed": False,
            "transition": "RATIFICATION_TIME_UNRESOLVED",
            "temporary_authorization_id": authorization_id,
        }
    if authorization.get("status") == "EXPIRED" or late:
        return {
            "passed": False,
            "transition": "LATE_RATIFICATION_REJECTED",
            "temporary_authorization_id": authorization_id,
        }
    if authorization.get("status") != "TEMPORARY_ACTIVE":
        return {
            "passed": False,
            "transition": "RATIFICATION_TARGET_NOT_ACTIVE",
            "temporary_authorization_id": authorization_id,
        }
    authorization["status"] = "RATIFIED"
    authorization["ratification_proposal_id"] = proposal["proposal_id"]
    authorization["ratified_at"] = effective_time
    authorization["history"].append(
        {
            "state": "RATIFIED",
            "effective_time": effective_time,
            "causal_proposal_id": proposal["proposal_id"],
        }
    )
    deadline_record = state["agency"]["deadline_queue"].get(authorization["deadline_id"])
    if not isinstance(deadline_record, dict) or deadline_record.get("status") != "PENDING":
        raise ValueError("timely ratification requires its pending deadline record")
    deadline_record["status"] = "CANCELLED_RATIFIED"
    deadline_record["cancelled_at"] = effective_time
    history = {
        "state": "RATIFIED",
        "temporary_authorization_id": authorization_id,
        "effective_time": effective_time,
        "causal_proposal_id": proposal["proposal_id"],
    }
    history["record_sha256"] = canonical_json_hash(history)
    state["agency"].setdefault("authorization_lifecycle_history", []).append(history)
    return {
        "passed": True,
        "transition": "RATIFIED",
        "temporary_authorization_id": authorization_id,
        "record_sha256": history["record_sha256"],
    }


def apply_authorized_action(state: dict, proposal_id: str, *, month_index: int) -> dict:
    proposal = state["agency"]["proposal_ledger"][proposal_id]
    if proposal.get("status") != "authorized":
        raise ValueError("only authorized proposals may execute")
    actor = state["actors"][proposal["proposer_actor_id"]]
    person_id = proposal["proposer_person_id"]
    scope = proposal["authority_scope"]
    authority = effective_authority(state["agency"], person_id, scope, int(month_index))
    if authority <= 0:
        proposal["status"] = "failed"
        report = {"reason": "authority_lapsed_before_execution", "applied_patch": {}}
        report["report_sha256"] = canonical_json_hash(report)
        proposal["execution_report"] = report
        proposal["stage_history"].append(
            {"stage": "failed", "month_index": int(month_index), "record_sha256": report["report_sha256"]}
        )
        return report

    action = proposal["action"]
    kind = action["type"]
    effective_time = str(state.get("time", f"month+{int(month_index)}"))
    temporary_authorization_id = proposal.get("temporary_authorization_id")
    temporary_authorization = None
    if temporary_authorization_id is not None:
        temporary_authorization = state["agency"].get("temporary_authorizations", {}).get(
            temporary_authorization_id
        )
        if (
            not isinstance(temporary_authorization, dict)
            or temporary_authorization.get("source_proposal_id") != proposal_id
            or temporary_authorization.get("status") != "TEMPORARY_ACTIVE"
        ):
            proposal["status"] = "failed"
            report = {
                "reason": "temporary_authorization_not_active_at_execution",
                "temporary_authorization_id": temporary_authorization_id,
                "applied_patch": {},
            }
            report["report_sha256"] = canonical_json_hash(report)
            proposal["execution_report"] = report
            proposal["stage_history"].append(
                {
                    "stage": "failed",
                    "month_index": int(month_index),
                    "effective_time": effective_time,
                    "record_sha256": report["report_sha256"],
                }
            )
            return report

    if kind == "ratify_temporary_authorization":
        lifecycle = _ratify_temporary_authorization(
            state, proposal, effective_time=effective_time
        )
        if not lifecycle["passed"]:
            proposal["status"] = "failed"
            report = {
                "executor": "builtin_policy_executor",
                "reason": "ratification_rejected",
                "lifecycle_transition": lifecycle["transition"],
                "temporary_authorization_id": lifecycle.get("temporary_authorization_id"),
                "applied_patch": {},
            }
            report["report_sha256"] = canonical_json_hash(report)
            proposal["execution_report"] = report
            proposal["stage_history"].append(
                {
                    "stage": "failed",
                    "month_index": int(month_index),
                    "effective_time": effective_time,
                    "record_sha256": report["report_sha256"],
                }
            )
            return report
        proposal["status"] = "executed"
        executed_sha = canonical_json_hash(
            {"action": copy.deepcopy(action), "lifecycle_transition": lifecycle["transition"]}
        )
        proposal["stage_history"].append(
            {
                "stage": "executed",
                "month_index": int(month_index),
                "effective_time": effective_time,
                "record_sha256": executed_sha,
            }
        )
        report = {
            "executor": "builtin_policy_executor",
            "authority": authority,
            "strength": 0.0,
            "applied_patch": {},
            "lifecycle_transition": lifecycle["transition"],
            "temporary_authorization_id": lifecycle["temporary_authorization_id"],
        }
        report["report_sha256"] = canonical_json_hash(report)
        proposal["execution_report"] = report
        mark_proposal_effect_applied(
            state,
            proposal_id,
            month_index=month_index,
            effect_record={"lifecycle_transition": lifecycle},
        )
        return report

    country_name = actor["country"]
    country = state["structural"]["countries"][country_name]
    policy = country.setdefault("policy", {})
    intensity = float(action["intensity"])
    strength = max(0.0, min(1.0, authority * intensity))
    patch: dict[str, float] = {}

    def set_policy(key: str, value: float, low: float = 0.0, high: float = 1.0) -> None:
        bounded = max(low, min(high, float(value)))
        policy[key] = bounded
        patch[f"structural.countries.{country_name}.policy.{key}"] = bounded

    if kind == "stimulate":
        set_policy("fiscal_stance", float(policy.get("fiscal_stance", 0.0)) + strength, -1.0, 1.0)
    elif kind == "austerity":
        set_policy("fiscal_stance", float(policy.get("fiscal_stance", 0.0)) - strength, -1.0, 1.0)
    elif kind == "reform":
        set_policy("reform_effort", float(policy.get("reform_effort", 0.0)) + strength)
    elif kind == "repress":
        set_policy("repression", float(policy.get("repression", 0.0)) + strength)
    elif kind in {"conciliate", "negotiate", "deescalate"}:
        set_policy("conciliation", float(policy.get("conciliation", 0.0)) + strength)
    elif kind in {"deter", "arm"}:
        set_policy("deterrence", float(policy.get("deterrence", 0.0)) + strength)
    elif kind in {"organize", "challenge", "pressure_government"}:
        set_policy("opposition_pressure", float(policy.get("opposition_pressure", 0.0)) + strength)
    elif kind == "mobilize":
        value = max(0.0, min(1.0, float(country["military"].get("mobilization", 0.0)) + strength))
        country["military"]["mobilization"] = value
        patch[f"structural.countries.{country_name}.military.mobilization"] = value
    elif kind in {
        "mediate",
        "issue_ultimatum",
        "sign_treaty",
        "ratify_treaty",
        "invoke_alliance",
        "convene_peace_conference",
        "accept_settlement",
        "offer_separate_peace",
        "accept_separate_peace",
        "intervene",
        "open_hostilities",
        "armistice",
    }:
        pass
    elif kind != "hold":
        raise ValueError(f"no built-in executor for action: {kind}")

    ledger_record = {
        "proposal_id": proposal_id,
        "actor_id": proposal["proposer_actor_id"],
        "country": country_name,
        "type": kind,
        "target": action["target"],
        "intensity": intensity,
        "authorized_strength": strength,
        "month_index": int(month_index),
    }
    ledger_record.update(
        {
            key: copy.deepcopy(value)
            for key, value in action.items()
            if key not in {"type", "target", "intensity"}
        }
    )
    world = state["structural"]["world"]
    if kind in {
        "conciliate",
        "negotiate",
        "deter",
        "mediate",
        "issue_ultimatum",
        "sign_treaty",
        "ratify_treaty",
        "invoke_alliance",
        "convene_peace_conference",
        "accept_settlement",
        "offer_separate_peace",
        "accept_separate_peace",
    }:
        world.setdefault("diplomatic_action_ledger", []).append(copy.deepcopy(ledger_record))
    if kind in {"arm", "mobilize", "deescalate", "deter", "intervene", "open_hostilities", "armistice"}:
        world.setdefault("force_action_ledger", []).append(copy.deepcopy(ledger_record))

    proposal["status"] = "executed"
    executed = {"action": copy.deepcopy(action), "authority": authority, "strength": strength}
    executed_sha = canonical_json_hash(executed)
    proposal["stage_history"].append(
        {"stage": "executed", "month_index": int(month_index), "record_sha256": executed_sha}
    )
    report = {
        "executor": "builtin_policy_executor",
        "authority": authority,
        "strength": strength,
        "applied_patch": patch,
    }
    report["report_sha256"] = canonical_json_hash(report)
    proposal["execution_report"] = report
    deferred_effect_kinds = {
        "mediate", "issue_ultimatum", "sign_treaty", "ratify_treaty",
        "invoke_alliance", "convene_peace_conference", "accept_settlement",
        "offer_separate_peace", "accept_separate_peace", "intervene",
        "open_hostilities", "armistice",
    }
    if kind not in deferred_effect_kinds:
        effect = mark_proposal_effect_applied(
            state, proposal_id, month_index=month_index, effect_record={"applied_patch": patch}
        )
        if temporary_authorization is not None:
            if temporary_authorization.get("effect_application_id") is not None:
                raise ValueError("temporary authorization effect was already applied")
            temporary_authorization["effect_application_id"] = effect["effect_sha256"]
            temporary_authorization["history"].append(
                {
                    "state": "EFFECT_APPLIED",
                    "effective_time": effective_time,
                    "causal_proposal_id": proposal_id,
                    "effect_application_id": effect["effect_sha256"],
                }
            )
    else:
        report["effect_pending_multilateral_state_machine"] = True
        report["report_sha256"] = canonical_json_hash({k: v for k, v in report.items() if k != "report_sha256"})
        proposal["execution_report"] = report
    return report



def mark_proposal_effect_applied(
    state: dict, proposal_id: str, *, month_index: int, effect_record: dict | None = None
) -> dict:
    proposal = state.get("agency", {}).get("proposal_ledger", {}).get(proposal_id)
    if not isinstance(proposal, dict):
        raise ValueError(f"unknown proposal: {proposal_id}")
    if proposal.get("status") != "executed":
        raise ValueError("only executed proposals may be marked effect_applied")
    payload = {
        "proposal_id": proposal_id,
        "month_index": int(month_index),
        "effect_record": copy.deepcopy(effect_record or {}),
    }
    effect_sha = canonical_json_hash(payload)
    proposal["status"] = "effect_applied"
    proposal["stage_history"].append(
        {"stage": "effect_applied", "month_index": int(month_index), "record_sha256": effect_sha}
    )
    proposal.setdefault("execution_report", {})["effect_record_sha256"] = effect_sha
    return {"proposal_id": proposal_id, "effect_sha256": effect_sha}

def _apply_lifecycle_event_inplace(state: dict, event: dict, *, month_index: int) -> dict:
    agency = state.get("agency", {})
    event_type = event.get("event_type")
    if event_type == "create_entity":
        kind = event.get("entity_kind")
        if kind not in ENTITY_KINDS:
            raise ValueError(f"unknown entity kind: {kind}")
        record = copy.deepcopy(event.get("record", {}))
        id_field = ENTITY_ID_FIELDS[kind]
        entity_id = record.get(id_field)
        if not isinstance(entity_id, str) or not entity_id:
            raise ValueError(f"created {kind} lacks {id_field}")
        collection = agency[ENTITY_COLLECTIONS[kind]]
        if entity_id in collection:
            raise ValueError(f"entity already exists: {entity_id}")
        collection[entity_id] = record
    elif event_type == "exit_entity":
        kind = event.get("entity_kind")
        if kind not in ENTITY_KINDS:
            raise ValueError(f"unknown entity kind: {kind}")
        entity = agency[ENTITY_COLLECTIONS[kind]].get(event.get("entity_id"))
        if entity is None:
            raise ValueError("cannot exit unknown entity")
        entity["status"] = "inactive" if kind == "person" else "dissolved"
        entity["exit_month"] = int(month_index)
    elif event_type == "transfer_office":
        office = agency.get("offices", {}).get(event.get("office_id"))
        new_holder = agency.get("persons", {}).get(event.get("new_holder_id"))
        if office is None or new_holder is None or new_holder.get("status") != "active":
            raise ValueError("office transfer references unknown or inactive entity")
        if office.get("country") != new_holder.get("country"):
            raise ValueError("cross-country office transfer is not permitted")
        office["holder_id"] = event["new_holder_id"]
        office["status"] = "active"
        office.setdefault("history", []).append(
            {"month_index": int(month_index), "holder_id": event["new_holder_id"]}
        )
    elif event_type == "split_faction":
        source = agency.get("factions", {}).get(event.get("source_faction_id"))
        if source is None or source.get("status") != "active":
            raise ValueError("cannot split unknown or inactive faction")
        new_record = copy.deepcopy(event.get("new_faction", {}))
        new_id = new_record.get("faction_id")
        if not new_id or new_id in agency["factions"]:
            raise ValueError("split faction identity missing or duplicate")
        agency["factions"][new_id] = new_record
        source.setdefault("history", []).append({"event": "split", "month_index": int(month_index), "new_faction_id": new_id})
    elif event_type == "merge_factions":
        source_ids = list(event.get("source_faction_ids", []))
        if len(set(source_ids)) < 2:
            raise ValueError("faction merge requires at least two distinct sources")
        sources = [agency.get("factions", {}).get(source_id) for source_id in source_ids]
        if any(source is None or source.get("status") != "active" for source in sources):
            raise ValueError("cannot merge unknown or inactive factions")
        new_record = copy.deepcopy(event.get("new_faction", {}))
        new_id = new_record.get("faction_id")
        if not new_id or new_id in agency["factions"]:
            raise ValueError("merged faction identity missing or duplicate")
        for source in sources:
            source["status"] = "merged"
            source["merged_into"] = new_id
        agency["factions"][new_id] = new_record
    elif event_type == "transfer_authority":
        edge = next(
            (item for item in agency.get("authority_edges", []) if item.get("edge_id") == event.get("edge_id")),
            None,
        )
        if edge is None:
            raise ValueError("unknown authority edge")
        if event.get("new_subject_kind") not in ENTITY_KINDS:
            raise ValueError("unknown authority subject kind")
        edge["status"] = "inactive"
        edge["valid_to_month"] = int(month_index) - 1
        new_edge = copy.deepcopy(edge)
        new_edge.update(
            {
                "edge_id": str(event.get("new_edge_id")),
                "subject_kind": event["new_subject_kind"],
                "subject_id": event["new_subject_id"],
                "status": "active",
                "valid_from_month": int(month_index),
                "valid_to_month": None,
            }
        )
        if not new_edge["edge_id"]:
            raise ValueError("new authority edge identity missing")
        agency["authority_edges"].append(new_edge)
        agency["authority_edges"].sort(key=lambda item: item["edge_id"])
    else:
        raise ValueError(f"unknown lifecycle event type: {event_type}")

    history_record = copy.deepcopy(event)
    history_record["month_index"] = int(month_index)
    history_record["event_sha256"] = canonical_json_hash(history_record)
    agency.setdefault("lifecycle_history", []).append(history_record)
    errors = validate_agency_state(agency, state.get("actors", {}), set(state.get("structural", {}).get("countries", {})))
    if errors:
        raise ValueError("lifecycle event violates agency invariants: " + "; ".join(errors))
    return history_record


def apply_lifecycle_event(state: dict, event: dict, *, month_index: int) -> dict:
    """Apply one lifecycle transition atomically.

    Referential validation occurs on a private copy.  Failed transitions leave
    the caller's agency graph byte-for-byte unchanged.
    """

    working = copy.deepcopy(state)
    history_record = _apply_lifecycle_event_inplace(
        working, copy.deepcopy(event), month_index=int(month_index)
    )
    state["agency"] = working["agency"]
    return history_record


def validate_agency_state(agency: dict, actors: dict, country_names: set[str]) -> list[str]:
    errors: list[str] = []
    if not isinstance(agency, dict):
        return ["agency must be an object"]
    required = {
        "schema",
        "profile_status",
        "persons",
        "offices",
        "institutions",
        "factions",
        "organizations",
        "members",
        "authority_edges",
        "procedures",
        "action_contracts",
        "proposal_ledger",
        "proposal_archive_count",
        "proposal_archive_hash",
        "lifecycle_history",
        "protected_target_registry",
        "temporary_authorizations",
        "deadline_queue",
        "authorization_lifecycle_history",
    }
    missing = required - set(agency)
    if missing:
        errors.append(f"agency missing required fields: {sorted(missing)}")
        return errors
    if agency.get("schema") != AGENCY_SCHEMA:
        errors.append(f"agency schema must be {AGENCY_SCHEMA}")
    if agency.get("profile_status") not in AGENCY_PROFILE_STATUSES:
        errors.append("agency profile_status is not recognized")
    archive_count = agency.get("proposal_archive_count")
    if isinstance(archive_count, bool) or not isinstance(archive_count, int) or archive_count < 0:
        errors.append("agency proposal_archive_count must be a non-negative integer")
    archive_hash = agency.get("proposal_archive_hash")
    if archive_hash != "GENESIS" and (
        not isinstance(archive_hash, str)
        or len(archive_hash) != 64
        or any(character not in "0123456789abcdef" for character in archive_hash)
    ):
        errors.append("agency proposal_archive_hash must be GENESIS or a lowercase SHA-256")
    for kind, collection_name in ENTITY_COLLECTIONS.items():
        collection = agency.get(collection_name)
        if not isinstance(collection, dict):
            errors.append(f"agency.{collection_name} must be an object")
            continue
        id_field = ENTITY_ID_FIELDS[kind]
        for entity_id, record in collection.items():
            if not isinstance(record, dict) or record.get(id_field) != entity_id:
                errors.append(f"agency.{collection_name}.{entity_id}: identity mismatch")
                continue
            if record.get("country") not in country_names:
                errors.append(f"agency.{collection_name}.{entity_id}: unknown country")
            if record.get("status") not in LIFECYCLE_STATUSES:
                errors.append(f"agency.{collection_name}.{entity_id}: invalid lifecycle status")

    persons = agency.get("persons", {})
    offices = agency.get("offices", {})
    institutions = agency.get("institutions", {})
    for office_id, office in offices.items():
        if office.get("institution_id") not in institutions:
            errors.append(f"office {office_id}: unknown institution")
        holder_id = office.get("holder_id")
        if holder_id is not None and holder_id not in persons:
            errors.append(f"office {office_id}: unknown holder")
    for actor_id, actor in actors.items():
        person_id = actor.get("person_id")
        office_id = actor.get("office_id")
        if person_id not in persons:
            errors.append(f"actor {actor_id}: unknown person reference")
        if office_id not in offices:
            errors.append(f"actor {actor_id}: unknown office reference")
        if person_id in persons and persons[person_id].get("actor_id") not in {actor_id, None}:
            errors.append(f"actor {actor_id}: person back-reference mismatch")

    members = agency.get("members", {})
    if not isinstance(members, dict):
        errors.append("agency.members must be an object")
        members = {}
    for member_id, member in members.items():
        if not isinstance(member, dict) or member.get("member_id") != member_id:
            errors.append(f"member {member_id}: identity mismatch")
            continue
        if member.get("country") not in country_names:
            errors.append(f"member {member_id}: unknown country")
        if member.get("status") not in {"active", "inactive", "dissolved"}:
            errors.append(f"member {member_id}: invalid status")
        member_offices = member.get("offices", [])
        consent_offices = member.get("consent_offices", [])
        if (
            not isinstance(member_offices, list)
            or len(member_offices) != len(set(member_offices))
            or any(office not in offices for office in member_offices)
        ):
            errors.append(f"member {member_id}: invalid office identities")
        if (
            not isinstance(consent_offices, list)
            or len(consent_offices) != len(set(consent_offices))
            or any(office not in member_offices for office in consent_offices)
        ):
            errors.append(f"member {member_id}: invalid consent offices")

    for collection_name in ("factions", "organizations"):
        for entity_id, record in agency.get(collection_name, {}).items():
            entity_members = record.get("members", [])
            if not isinstance(entity_members, list) or any(
                member not in persons for member in entity_members
            ):
                errors.append(f"{collection_name[:-1]} {entity_id}: unknown member")

    edge_ids: set[str] = set()
    for edge in agency.get("authority_edges", []):
        if not isinstance(edge, dict):
            errors.append("authority edge must be an object")
            continue
        edge_id = edge.get("edge_id")
        if not isinstance(edge_id, str) or not edge_id or edge_id in edge_ids:
            errors.append(f"authority edge identity duplicate or missing: {edge_id!r}")
        edge_ids.add(edge_id)
        kind = edge.get("subject_kind")
        if kind not in ENTITY_KINDS:
            errors.append(f"authority edge {edge_id}: unknown subject kind")
        elif edge.get("subject_id") not in agency.get(ENTITY_COLLECTIONS[kind], {}):
            errors.append(f"authority edge {edge_id}: unknown subject")
        if edge.get("scope") not in AUTHORITY_SCOPES:
            errors.append(f"authority edge {edge_id}: unknown scope")
        try:
            weight = float(edge.get("weight"))
            if not 0 <= weight <= 1:
                errors.append(f"authority edge {edge_id}: weight outside [0,1]")
        except (TypeError, ValueError):
            errors.append(f"authority edge {edge_id}: weight is not numeric")

    for procedure_id, procedure in agency.get("procedures", {}).items():
        if procedure.get("procedure_id") != procedure_id:
            errors.append(f"procedure {procedure_id}: identity mismatch")
        if procedure.get("institution_id") not in institutions:
            errors.append(f"procedure {procedure_id}: unknown institution")
        if procedure.get("family") not in PROCEDURE_FAMILIES:
            errors.append(f"procedure {procedure_id}: unsupported family")
        eligible = procedure.get("eligible_offices", [])
        if not isinstance(eligible, list) or not eligible or any(item not in offices for item in eligible):
            errors.append(f"procedure {procedure_id}: invalid eligible offices")
        mode = _procedure_semantics_mode(procedure)
        if mode == PROCEDURE_SEMANTICS_LEGACY:
            if set(procedure.get("vote_weights", {})) != set(eligible):
                errors.append(f"procedure {procedure_id}: vote-weight coverage mismatch")
            try:
                vote_weights = [float(procedure["vote_weights"][office]) for office in eligible]
            except (KeyError, TypeError, ValueError):
                errors.append(f"procedure {procedure_id}: vote weights must be numeric")
            else:
                if any(weight <= 0 for weight in vote_weights):
                    errors.append(f"procedure {procedure_id}: vote weights must be positive")
            for field in ("quorum", "approval_threshold"):
                value = procedure.get(field)
                if isinstance(value, bool):
                    errors.append(f"procedure {procedure_id}: {field} must be numeric")
                    continue
                try:
                    numeric = float(value)
                except (TypeError, ValueError):
                    errors.append(f"procedure {procedure_id}: {field} must be numeric")
                else:
                    if not 0 < numeric <= 1:
                        errors.append(f"procedure {procedure_id}: {field} must lie in (0,1]")
            if any(item not in eligible for item in procedure.get("veto_offices", [])):
                errors.append(f"procedure {procedure_id}: veto office is not eligible")
        elif mode == PROCEDURE_SEMANTICS_COMPOUND:
            try:
                _compound_vote_state(agency, {"ballots": {}}, procedure)
                if procedure.get("conjunction") != COMPOUND_CONJUNCTION:
                    raise ValueError("conjunction must be ALL")
                clauses = procedure.get("threshold_clauses")
                if not isinstance(clauses, list) or not clauses:
                    raise ValueError("threshold_clauses must be non-empty")
                clause_ids = []
                for clause in clauses:
                    if not isinstance(clause, dict):
                        raise ValueError("threshold clause must be an object")
                    clause_ids.append(clause.get("clause_id"))
                    if clause.get("basis") not in THRESHOLD_BASES:
                        raise ValueError("unsupported threshold basis")
                    if clause.get("denominator") not in THRESHOLD_DENOMINATORS:
                        raise ValueError("unsupported threshold denominator")
                    _ratio_fraction(
                        clause.get("threshold"),
                        f"threshold clause {clause.get('clause_id')}",
                        threshold=True,
                    )
                if any(not isinstance(item, str) or not item for item in clause_ids) or len(
                    clause_ids
                ) != len(set(clause_ids)):
                    raise ValueError("threshold clause identities must be non-empty and unique")
                _validate_temporary_lifecycle(agency, procedure, "2000-01-01T00:00:00")
            except (KeyError, TypeError, ValueError) as exc:
                errors.append(f"procedure {procedure_id}: invalid compound semantics: {exc}")
        else:
            errors.append(f"procedure {procedure_id}: mixed or unversioned semantics fail closed")
        if any(scope not in AUTHORITY_SCOPES for scope in procedure.get("authorized_scopes", [])):
            errors.append(f"procedure {procedure_id}: unknown authorized scope")

    for action_type, contract in agency.get("action_contracts", {}).items():
        if action_type not in ACTION_SCOPES or contract.get("action_type") != action_type:
            errors.append(f"action contract {action_type}: unknown or mismatched action")
        if contract.get("authority_scope") not in AUTHORITY_SCOPES:
            errors.append(f"action contract {action_type}: unknown authority scope")
        if contract.get("status") != "active":
            errors.append(f"action contract {action_type}: inactive or unknown status")
    if set(agency.get("action_contracts", {})) != set(ACTION_SCOPES):
        errors.append("agency action-contract registry coverage mismatch")
    stage_sequences = {
        "proposed": ["proposed"],
        "authorized": ["proposed", "authorized"],
        "rejected": ["proposed", "rejected"],
        "executed": ["proposed", "authorized", "executed"],
        "effect_applied": ["proposed", "authorized", "executed", "effect_applied"],
        "failed": ["proposed", "authorized", "failed"],
    }
    for proposal_id, proposal in agency.get("proposal_ledger", {}).items():
        if not isinstance(proposal, dict) or proposal.get("proposal_id") != proposal_id:
            errors.append(f"proposal {proposal_id}: identity mismatch")
            continue
        if proposal.get("proposer_actor_id") not in actors:
            errors.append(f"proposal {proposal_id}: unknown proposer actor")
        if proposal.get("procedure_id") not in agency.get("procedures", {}):
            errors.append(f"proposal {proposal_id}: unknown procedure")
        action = proposal.get("action", {})
        contract = agency.get("action_contracts", {}).get(action.get("type"))
        if contract is None or proposal.get("authority_scope") != contract.get("authority_scope"):
            errors.append(f"proposal {proposal_id}: action-contract scope mismatch")
        status = proposal.get("status")
        expected_stages = stage_sequences.get(status)
        actual_stages = [item.get("stage") for item in proposal.get("stage_history", [])]
        if expected_stages is None or actual_stages != expected_stages:
            errors.append(f"proposal {proposal_id}: invalid stage sequence")
        ballots = proposal.get("ballots", {})
        if not isinstance(ballots, dict) or any(
            not isinstance(ballot, dict) or ballot.get("actor_id") != actor_id
            for actor_id, ballot in ballots.items()
        ):
            errors.append(f"proposal {proposal_id}: invalid ballot ledger")
        consents = proposal.get("member_consents", {})
        if not isinstance(consents, dict) or any(
            not isinstance(consent, dict)
            or consent.get("member_id") != member_id
            or member_id not in members
            or consent.get("decision") not in {"approve", "reject"}
            for member_id, consent in consents.items()
        ):
            errors.append(f"proposal {proposal_id}: invalid member-consent ledger")

    protected_targets = agency.get("protected_target_registry", {})
    if not isinstance(protected_targets, dict):
        errors.append("agency.protected_target_registry must be an object")
    else:
        for target_id, target in protected_targets.items():
            if not isinstance(target, dict) or target.get("target_id") != target_id:
                errors.append(f"protected target {target_id}: identity mismatch")
                continue
            affected = target.get("affected_member_ids", [])
            if (
                target.get("status") != "active"
                or not isinstance(target.get("target_type"), str)
                or not target.get("target_type")
                or not isinstance(affected, list)
                or not affected
                or len(affected) != len(set(affected))
                or any(member_id not in members for member_id in affected)
            ):
                errors.append(f"protected target {target_id}: invalid affected-member binding")

    authorizations = agency.get("temporary_authorizations", {})
    deadlines = agency.get("deadline_queue", {})
    if not isinstance(authorizations, dict):
        errors.append("agency.temporary_authorizations must be an object")
        authorizations = {}
    if not isinstance(deadlines, dict):
        errors.append("agency.deadline_queue must be an object")
        deadlines = {}
    for authorization_id, authorization in authorizations.items():
        if (
            not isinstance(authorization, dict)
            or authorization.get("temporary_authorization_id") != authorization_id
        ):
            errors.append(f"temporary authorization {authorization_id}: identity mismatch")
            continue
        if authorization.get("status") not in TEMPORARY_AUTHORIZATION_STATUSES:
            errors.append(f"temporary authorization {authorization_id}: invalid status")
        source = agency.get("proposal_ledger", {}).get(authorization.get("source_proposal_id"))
        if not isinstance(source, dict) or source.get("temporary_authorization_id") != authorization_id:
            errors.append(f"temporary authorization {authorization_id}: source proposal mismatch")
        elif (
            authorization.get("source_procedure_id") != source.get("procedure_id")
            or authorization.get("action_sha256") != canonical_json_hash(source.get("action", {}))
            or source.get("procedure_report", {}).get("temporary_authorization_id")
            != authorization_id
        ):
            errors.append(f"temporary authorization {authorization_id}: source causal data mismatch")
        deadline = deadlines.get(authorization.get("deadline_id"))
        if not isinstance(deadline, dict) or deadline.get("target_id") != authorization_id:
            errors.append(f"temporary authorization {authorization_id}: deadline mismatch")
        elif (
            deadline.get("deadline") != authorization.get("expiry_deadline")
            or deadline.get("causal_proposal_id") != authorization.get("source_proposal_id")
        ):
            errors.append(f"temporary authorization {authorization_id}: deadline causal data mismatch")
        try:
            if parse_hws_time(authorization.get("effective_time")) >= parse_hws_time(
                authorization.get("expiry_deadline")
            ):
                errors.append(f"temporary authorization {authorization_id}: non-positive validity")
        except (TypeError, ValueError):
            errors.append(f"temporary authorization {authorization_id}: invalid absolute time")
        if authorization.get("status") == "TEMPORARY_ACTIVE" and isinstance(deadline, dict) and deadline.get(
            "status"
        ) != "PENDING":
            errors.append(f"temporary authorization {authorization_id}: active status lacks pending deadline")
        if authorization.get("status") == "RATIFIED" and isinstance(deadline, dict) and deadline.get(
            "status"
        ) != "CANCELLED_RATIFIED":
            errors.append(f"temporary authorization {authorization_id}: ratified deadline not cancelled")
        if authorization.get("status") == "EXPIRED" and isinstance(deadline, dict) and deadline.get(
            "status"
        ) != "FIRED":
            errors.append(f"temporary authorization {authorization_id}: expired deadline not fired")
        if authorization.get("status") == "EXPIRED" and authorization.get("expired_at") != authorization.get(
            "expiry_deadline"
        ):
            errors.append(f"temporary authorization {authorization_id}: expiry instant mismatch")
        effect_id = authorization.get("effect_application_id")
        if effect_id is not None and (
            not isinstance(source, dict)
            or source.get("execution_report", {}).get("effect_record_sha256") != effect_id
        ):
            errors.append(f"temporary authorization {authorization_id}: effect application mismatch")
        ratification_proposal_id = authorization.get("ratification_proposal_id")
        if authorization.get("status") == "RATIFIED":
            ratification = agency.get("proposal_ledger", {}).get(ratification_proposal_id)
            if (
                not isinstance(ratification, dict)
                or ratification.get("procedure_id") != authorization.get("ratification_procedure_id")
                or ratification.get("action", {}).get("temporary_authorization_id")
                != authorization_id
                or ratification.get("status") != "effect_applied"
            ):
                errors.append(f"temporary authorization {authorization_id}: ratification causal data mismatch")
    for deadline_id, deadline in deadlines.items():
        if not isinstance(deadline, dict) or deadline.get("deadline_id") != deadline_id:
            errors.append(f"authorization deadline {deadline_id}: identity mismatch")
            continue
        if deadline.get("kind") != "TEMPORARY_AUTHORIZATION_EXPIRY":
            errors.append(f"authorization deadline {deadline_id}: unsupported kind")
        if deadline.get("status") not in {"PENDING", "FIRED", "CANCELLED_RATIFIED"}:
            errors.append(f"authorization deadline {deadline_id}: invalid status")
        if deadline.get("target_id") not in authorizations:
            errors.append(f"authorization deadline {deadline_id}: unknown target")
        try:
            parse_hws_time(deadline.get("deadline"))
        except (TypeError, ValueError):
            errors.append(f"authorization deadline {deadline_id}: invalid time")
    lifecycle_history = agency.get("authorization_lifecycle_history")
    if not isinstance(lifecycle_history, list):
        errors.append("agency.authorization_lifecycle_history must be an array")
    else:
        for index, record in enumerate(lifecycle_history):
            if not isinstance(record, dict):
                errors.append(f"authorization lifecycle history {index}: record must be an object")
                continue
            expected = canonical_json_hash(
                {key: value for key, value in record.items() if key != "record_sha256"}
            )
            if record.get("record_sha256") != expected:
                errors.append(f"authorization lifecycle history {index}: record hash mismatch")
            if record.get("temporary_authorization_id") not in authorizations:
                errors.append(f"authorization lifecycle history {index}: unknown authorization")
    return errors
