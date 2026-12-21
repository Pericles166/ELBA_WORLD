from __future__ import annotations

"""Authorized diplomacy and multilateral-conflict federates for HWS 3.4."""

from ..core import Federate, FederateContract
from ..agency import mark_proposal_effect_applied
from ..parameters import parameter
from ..multilateral import (
    apply_crisis_action,
    create_crisis,
    evaluate_treaty_event,
    ratify_treaty,
    register_treaty,
    sign_treaty,
    transition_crisis,
)
from .common import clip, event


DIPLOMATIC_STATE_MACHINE_ACTIONS = {
    "sign_treaty",
    "ratify_treaty",
    "mediate",
    "issue_ultimatum",
    "convene_peace_conference",
    "accept_settlement",
    "offer_separate_peace",
    "accept_separate_peace",
    "invoke_alliance",
}
FORCE_STATE_MACHINE_ACTIONS = {"intervene", "open_hostilities", "armistice"}


def _authorized_actions(state: dict, ledger: str) -> list[dict]:
    values = state["structural"]["world"].get(ledger, [])
    validated = []
    proposals = state.get("agency", {}).get("proposal_ledger", {})
    actors = state.get("actors", {})
    for item in values:
        if not isinstance(item, dict) or not item.get("proposal_id"):
            continue
        proposal_id = item["proposal_id"]
        proposal = proposals.get(proposal_id)
        if not isinstance(proposal, dict):
            raise ValueError(f"action ledger references unknown proposal: {proposal_id}")
        if proposal.get("status") not in {"executed", "effect_applied"}:
            raise ValueError(f"action ledger proposal is not executed: {proposal_id}")
        if proposal.get("action", {}).get("type") != item.get("type"):
            raise ValueError("action ledger/proposal type mismatch")
        actor = actors.get(proposal.get("proposer_actor_id"), {})
        if actor.get("country") != item.get("country"):
            raise ValueError("action ledger/proposal country mismatch")
        validated.append(item)
    return validated


class MultilateralDiplomacyFederate(Federate):
    name = "MULTILATERAL_DIPLOMACY"
    domain = "diplomacy"
    cadence_months = 1
    accelerate_on = ("war", "peace_implementation", "security_crisis")
    contract = FederateContract(
        reads=(
            "structural.world.diplomatic_action_ledger",
            "structural.world.diplomatic_edges",
            "structural.world.multilateral_treaties",
            "agency.proposal_ledger",
        ),
        writes=(
            "agency.proposal_ledger",
            "structural.world.diplomatic_edges",
            "structural.world.multilateral_treaties",
            "structural.world.crises",
            "structural.world.treaty_obligations",
            "structural.countries.*.diplomacy",
        ),
        canonical_status="qualified_contract",
    )

    def step(self, state, rng, context):
        world = state["structural"]["world"]
        countries = state["structural"]["countries"]
        actions = _authorized_actions(state, "diplomatic_action_ledger")
        semantic = []
        month = int(context.get("month_index", 0))
        handled: set[str] = set()
        for action in sorted(actions, key=lambda item: item["proposal_id"]):
            kind = action.get("type")
            if kind not in DIPLOMATIC_STATE_MACHINE_ACTIONS:
                continue
            if kind == "sign_treaty":
                treaty = action.get("treaty")
                treaty_id = action.get("treaty_id") or (
                    treaty.get("treaty_id") if isinstance(treaty, dict) else None
                )
                party = str(action.get("party") or action.get("country"))
                if party != action["country"]:
                    raise ValueError("a country may sign a treaty only for itself")
                if isinstance(treaty, dict) and treaty_id not in world.setdefault(
                    "multilateral_treaties", {}
                ):
                    if (
                        treaty.get("legal_status") != "draft"
                        or any(treaty.get("signatures", {}).values())
                        or any(treaty.get("ratifications", {}).values())
                    ):
                        raise ValueError(
                            "an attached treaty must be an unsigned, unratified draft"
                        )
                    register_treaty(state, treaty, month_index=month, registration_mode="new_draft")
                    sign_treaty(state, str(treaty_id), party, month_index=month)
                else:
                    sign_treaty(
                        state,
                        str(treaty_id),
                        party,
                        month_index=month,
                    )
            elif kind == "ratify_treaty":
                party = str(action.get("party") or action.get("country"))
                if party != action["country"]:
                    raise ValueError("a country may ratify a treaty only for itself")
                ratify_treaty(
                    state,
                    str(action.get("treaty_id")),
                    party,
                    month_index=month,
                )
            elif kind == "invoke_alliance":
                source_event = action.get("event")
                if not isinstance(source_event, dict):
                    raise ValueError("alliance invocation requires a structured triggering event")
                evaluate_treaty_event(state, source_event, month_index=month)
            else:
                crisis_action = {
                    key: value
                    for key, value in action.items()
                    if key
                    not in {
                        "proposal_id",
                        "actor_id",
                        "country",
                        "authorized_strength",
                        "month_index",
                    }
                }
                crisis_action["actor"] = action["country"]
                apply_crisis_action(state, crisis_action, month)
            if state["agency"]["proposal_ledger"][action["proposal_id"]].get("status") == "executed":
                mark_proposal_effect_applied(
                    state, action["proposal_id"], month_index=month,
                    effect_record={"producer": self.name, "action_type": kind},
                )
            handled.add(action["proposal_id"])
            semantic.append(
                event(
                    context,
                    self.name,
                    action["proposal_id"],
                    f"authorized_{kind}",
                    f"Institutionally authorized {kind} entered the multilateral state machine.",
                    "authorized_multilateral_action_contract",
                    grade="M",
                    confidence="HC-D",
                )
            )
        for edge in sorted(
            world.get("diplomatic_edges", []),
            key=lambda item: tuple(sorted((str(item.get("a")), str(item.get("b"))))),
        ):
            a, b = edge.get("a"), edge.get("b")
            if a not in countries or b not in countries:
                continue
            directed = {
                a: [item for item in actions if item.get("country") == a and item.get("target") == b],
                b: [item for item in actions if item.get("country") == b and item.get("target") == a],
            }
            cooperative = {
                country: any(item.get("type") in {"conciliate", "negotiate"} for item in records)
                for country, records in directed.items()
            }
            hostile_strength = sum(
                float(item.get("authorized_strength", 0.0))
                for records in directed.values()
                for item in records
                if item.get("type") == "deter"
            )
            reciprocal = cooperative[a] and cooperative[b]
            trade = min(
                clip(countries[a]["trade"].get("openness", 0.2)),
                clip(countries[b]["trade"].get("openness", 0.2)),
            )
            trust = clip(edge.get("trust", 0.5))
            threat = clip(edge.get("threat", 0.3))
            dispute = clip(edge.get("territorial_dispute", 0.0))
            model_form = state.get("epistemic", {}).get("model_forms", {}).get(
                "diplomacy", "reciprocity_security"
            )
            trade_weight = parameter(state, "diplomacy.trade_trust")
            cooperation_weight = parameter(state, "diplomacy.cooperation_trust")
            hostility_weight = parameter(state, "diplomacy.hostility_trust")
            if model_form == "commercial_peace":
                trade_weight *= 1.8
                hostility_weight *= 0.75
            elif model_form == "security_dilemma":
                trade_weight *= 0.55
                hostility_weight *= 1.35
            elif model_form != "reciprocity_security":
                raise ValueError(f"unsupported diplomacy model form: {model_form}")
            trust = clip(
                parameter(state, "diplomacy.trust_persistence") * trust
                + trade_weight * trade
                + cooperation_weight * float(reciprocal)
                - hostility_weight * hostile_strength
                - 0.015 * threat
            )
            mobilization = max(
                clip(countries[a]["military"].get("mobilization", 0.1)),
                clip(countries[b]["military"].get("mobilization", 0.1)),
            )
            threat_target = clip(
                parameter(state, "diplomacy.armament_threat") * mobilization
                + parameter(state, "diplomacy.dispute_threat") * dispute
                + 0.20 * hostile_strength
                + 0.12 * (1.0 - trust)
            )
            persistence = parameter(state, "diplomacy.threat_persistence")
            threat = clip(persistence * threat + (1.0 - persistence) * threat_target)
            edge.update(
                {
                    "trust": trust,
                    "threat": threat,
                    "cooperation_streak": int(edge.get("cooperation_streak", 0)) + 1
                    if reciprocal
                    else 0,
                    "active_model_form": model_form,
                    "authorized_action_inputs": sorted(
                        item["proposal_id"]
                        for records in directed.values()
                        for item in records
                        if item["proposal_id"] not in handled
                    ),
                }
            )
            if reciprocal:
                semantic.append(
                    event(
                        context,
                        self.name,
                        "::".join(sorted((a, b))),
                        "authorized_diplomatic_exchange",
                        "Reciprocal institutionally authorized diplomacy changed bilateral trust.",
                        "authorized_multilateral_diplomacy",
                        grade="M",
                        confidence="HC-D",
                    )
                )
        for name, country in sorted(countries.items()):
            related = [
                edge
                for edge in world.get("diplomatic_edges", [])
                if edge.get("a") == name or edge.get("b") == name
            ]
            if related:
                country["diplomacy"]["trust_mean"] = sum(
                    float(edge.get("trust", 0.5)) for edge in related
                ) / len(related)
                country["diplomacy"]["threat_mean"] = sum(
                    float(edge.get("threat", 0.3)) for edge in related
                ) / len(related)
        return state, semantic


class MultilateralConflictFederate(Federate):
    name = "MULTILATERAL_CONFLICT"
    domain = "conflict"
    cadence_months = 1
    accelerate_on = ("security_crisis", "war")
    contract = FederateContract(
        reads=(
            "structural.world.force_action_ledger",
            "agency.proposal_ledger",
            "structural.world.diplomatic_edges",
            "structural.world.multilateral_treaties",
            "structural.world.crises",
            "structural.countries.*.military",
        ),
        writes=(
            "agency.proposal_ledger",
            "structural.world.conflicts",
            "structural.world.crises",
            "structural.world.treaty_obligations",
            "structural.countries.*.military.conflict_intensity",
        ),
        stochastic_entities="bilateral_edge",
        canonical_status="qualified_contract",
    )

    def step(self, state, rng, context):
        world = state["structural"]["world"]
        countries = state["structural"]["countries"]
        actions = _authorized_actions(state, "force_action_ledger")
        conflicts = world.setdefault("conflicts", {})
        semantic = []
        month = int(context.get("month_index", 0))
        handled: set[str] = set()
        for action in sorted(actions, key=lambda item: item["proposal_id"]):
            kind = action.get("type")
            if kind not in FORCE_STATE_MACHINE_ACTIONS:
                continue
            crisis_action = {
                key: value
                for key, value in action.items()
                if key
                not in {
                    "proposal_id",
                    "actor_id",
                    "country",
                    "authorized_strength",
                    "month_index",
                }
            }
            crisis_action["actor"] = action["country"]
            crisis = apply_crisis_action(state, crisis_action, month)
            if kind == "open_hostilities":
                evaluate_treaty_event(
                    state,
                    {
                        "event_type": "armed_attack",
                        "actor": action["country"],
                        "target": action.get("target"),
                        "crisis_id": action.get("crisis_id"),
                        "crisis_status": crisis["status"],
                    },
                    month_index=month,
                )
            if state["agency"]["proposal_ledger"][action["proposal_id"]].get("status") == "executed":
                mark_proposal_effect_applied(
                    state, action["proposal_id"], month_index=month,
                    effect_record={"producer": self.name, "action_type": kind},
                )
            handled.add(action["proposal_id"])
            semantic.append(
                event(
                    context,
                    self.name,
                    action["proposal_id"],
                    f"authorized_{kind}",
                    f"Institutionally authorized {kind} entered the crisis state machine.",
                    "authorized_multilateral_force_contract",
                    grade="M",
                    confidence="HC-D",
                )
            )
        for edge in sorted(
            world.get("diplomatic_edges", []),
            key=lambda item: tuple(sorted((str(item.get("a")), str(item.get("b"))))),
        ):
            a, b = edge.get("a"), edge.get("b")
            if a not in countries or b not in countries:
                continue
            conflict_id = "::".join(sorted((a, b)))
            record = conflicts.setdefault(
                conflict_id,
                {
                    "conflict_id": conflict_id,
                    "participants": sorted((a, b)),
                    "status": "latent",
                    "intensity": 0.0,
                    "status_since_month": month,
                    "history": [],
                },
            )
            directed = [
                item
                for item in actions
                if item["proposal_id"] not in handled
                and (item.get("country"), item.get("target")) in {(a, b), (b, a)}
            ]
            hostile = sum(
                float(item.get("authorized_strength", 0.0))
                for item in directed
                if item.get("type") in {"deter", "arm", "mobilize", "open_hostilities", "intervene"}
            ) / 2.0
            conciliatory = sum(
                float(item.get("authorized_strength", 0.0))
                for item in directed
                if item.get("type") in {"deescalate", "armistice"}
            ) / 2.0
            risk = max(
                (
                    float(state["actors"].get(item.get("actor_id"), {}).get("risk_tolerance", 0.5))
                    for item in directed
                ),
                default=0.5,
            )
            trust = clip(edge.get("trust", 0.5))
            threat = clip(edge.get("threat", 0.3))
            dispute = clip(edge.get("territorial_dispute", 0.0))
            shock = float(
                rng.for_edge(a, b, "escalation").normal(
                    0.0, parameter(state, "conflict.monthly_shock_sd")
                )
            )
            model_form = state.get("epistemic", {}).get("model_forms", {}).get(
                "conflict", "misperception_escalation"
            )
            if model_form == "misperception_escalation":
                raw = (
                    0.32 * threat
                    + 0.22 * (1.0 - trust)
                    + 0.18 * dispute
                    + 0.18 * hostile
                    + 0.10 * risk
                    - 0.18 * conciliatory
                )
            elif model_form == "rational_deterrence":
                readiness = min(
                    clip(countries[a]["military"].get("readiness", 0.5)),
                    clip(countries[b]["military"].get("readiness", 0.5)),
                )
                raw = (
                    0.28 * threat
                    + 0.28 * dispute
                    + 0.16 * hostile
                    + 0.10 * (1.0 - trust)
                    - 0.16 * readiness
                    - 0.20 * conciliatory
                )
            elif model_form == "power_transition":
                power_a = float(countries[a]["economy"].get("real_gdp", 1.0)) * (
                    0.5 + clip(countries[a]["military"].get("readiness", 0.5))
                )
                power_b = float(countries[b]["economy"].get("real_gdp", 1.0)) * (
                    0.5 + clip(countries[b]["military"].get("readiness", 0.5))
                )
                parity = min(power_a, power_b) / max(1e-9, max(power_a, power_b))
                raw = (
                    0.26 * threat
                    + 0.22 * dispute
                    + 0.20 * parity
                    + 0.16 * hostile
                    + 0.08 * risk
                    - 0.16 * conciliatory
                )
            else:
                raise ValueError(f"unsupported conflict model form: {model_form}")
            tension = clip(raw + shock)
            old_status = record.get("status", "latent")
            status = old_status
            if status in {"latent", "settled"} and tension >= parameter(
                state, "conflict.crisis_threshold"
            ):
                status = "crisis"
            elif status == "crisis":
                if tension >= parameter(state, "conflict.war_threshold") and hostile > 0:
                    status = "war"
                    record["intensity"] = max(0.20, tension)
                elif tension <= parameter(state, "conflict.deescalation_threshold"):
                    status = "settled"
                    record["intensity"] = 0.0
            elif status == "war":
                exhaustion = 0.5 * (
                    clip(countries[a]["military"].get("war_exhaustion", 0.0))
                    + clip(countries[b]["military"].get("war_exhaustion", 0.0))
                )
                record["intensity"] = clip(
                    0.90 * float(record.get("intensity", 0.2)) + 0.10 * tension,
                    0.05,
                    1.0,
                )
                if exhaustion >= parameter(state, "conflict.termination_exhaustion") or conciliatory > 0:
                    status = "armistice"
                    record["intensity"] = 0.35 * float(record["intensity"])
            elif status == "armistice" and month - int(record.get("status_since_month", month)) >= 6:
                status = "settled" if tension < parameter(state, "conflict.crisis_threshold") else "crisis"
                if status == "settled":
                    record["intensity"] = 0.0

            if status != old_status:
                record["status"] = status
                record["status_since_month"] = month
                record.setdefault("history", []).append(
                    {
                        "month_index": month,
                        "from": old_status,
                        "to": status,
                        "tension": tension,
                        "proposal_ids": sorted(item["proposal_id"] for item in directed),
                    }
                )
                crisis_id = f"crisis::{conflict_id}"
                if status == "crisis" and crisis_id not in world.setdefault("crises", {}):
                    create_crisis(
                        state,
                        crisis_id,
                        participants={a: "side_a", b: "side_b"},
                        issues=["security_tension"],
                        month_index=month,
                    )
                    transition_crisis(
                        state, crisis_id, "crisis",
                        {"actor": None, "type": "automatic_security_escalation"},
                        month_index=month,
                    )
                elif status == "war" and crisis_id in world.get("crises", {}):
                    transition_crisis(
                        state, crisis_id, "armed_conflict",
                        {
                            "actor": directed[0].get("country") if directed else None,
                            "type": "authorized_escalation",
                        },
                        month_index=month,
                    )
                    attacker = directed[0].get("country") if directed else a
                    target = b if attacker == a else a
                    evaluate_treaty_event(
                        state,
                        {
                            "event_type": "armed_attack",
                            "actor": attacker,
                            "target": target,
                            "crisis_id": crisis_id,
                        },
                        month_index=month,
                    )
                semantic.append(
                    event(
                        context,
                        self.name,
                        conflict_id,
                        f"conflict_{status}",
                        f"Authorized-action conflict state changed from {old_status} to {status}.",
                        "authorized_multilateral_conflict_state_machine",
                        grade="M",
                        confidence="HC-D",
                        metadata={"tension": tension},
                    )
                )
            record["tension"] = tension
            record["active_model_form"] = model_form

        intensities = {name: 0.0 for name in countries}
        for record in conflicts.values():
            intensity = (
                float(record.get("intensity", 0.0))
                if record.get("status") in {"war", "armistice"}
                else 0.0
            )
            for participant in record.get("participants", []):
                if participant in intensities:
                    intensities[participant] = max(intensities[participant], intensity)
        for name, intensity in intensities.items():
            countries[name]["military"]["conflict_intensity"] = clip(intensity)
        return state, semantic
