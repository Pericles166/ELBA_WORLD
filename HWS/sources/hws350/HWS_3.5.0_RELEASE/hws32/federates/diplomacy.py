from __future__ import annotations

from ..core import Federate, FederateContract
from ..parameters import parameter
from .common import clip, event


def _government_action(state: dict, country: str) -> dict:
    return state.get("actors", {}).get(f"{country}::government", {}).get(
        "current_action", {"type": "hold", "target": country, "intensity": 0.0}
    )


class DiplomacyFederate(Federate):
    name = "DIPLOMACY"
    domain = "diplomacy"
    cadence_months = 1
    accelerate_on = ("war", "peace_implementation", "security_crisis")
    contract = FederateContract(
        reads=("actors.*.current_action", "structural.world.diplomatic_edges"),
        writes=("structural.world.diplomatic_edges", "structural.world.treaties", "structural.countries.*.diplomacy"),
        stochastic_entities="bilateral_edge",
    )

    def step(self, state, rng, context):
        world = state["structural"]["world"]
        countries = state["structural"]["countries"]
        edges = world.get("diplomatic_edges", [])
        events = []
        for edge in sorted(edges, key=lambda e: tuple(sorted((str(e.get("a")), str(e.get("b")))))):
            a, b = edge.get("a"), edge.get("b")
            if a not in countries or b not in countries:
                continue
            action_a, action_b = _government_action(state, a), _government_action(state, b)
            cooperative_a = action_a.get("type") == "conciliate" and action_a.get("target") == b
            cooperative_b = action_b.get("type") == "conciliate" and action_b.get("target") == a
            hostile_a = action_a.get("type") == "deter" and action_a.get("target") == b
            hostile_b = action_b.get("type") == "deter" and action_b.get("target") == a
            reciprocal = cooperative_a and cooperative_b
            hostility = float(hostile_a) + float(hostile_b)
            trade = min(
                clip(countries[a]["trade"].get("openness", 0.2)),
                clip(countries[b]["trade"].get("openness", 0.2)),
            )
            trust = clip(edge.get("trust", 0.5))
            threat = clip(edge.get("threat", 0.3))
            dispute = clip(edge.get("territorial_dispute", 0.0))
            mobilization_a = clip(countries[a]["military"].get("mobilization", 0.1))
            mobilization_b = clip(countries[b]["military"].get("mobilization", 0.1))
            model_form=state.get("epistemic",{}).get("model_forms",{}).get("diplomacy","reciprocity_security")
            trade_weight=parameter(state,"diplomacy.trade_trust")
            cooperation_weight=parameter(state,"diplomacy.cooperation_trust")
            hostility_weight=parameter(state,"diplomacy.hostility_trust")
            if model_form=="commercial_peace": trade_weight*=1.8; hostility_weight*=.75
            elif model_form=="security_dilemma": trade_weight*=.55; hostility_weight*=1.35
            elif model_form!="reciprocity_security": raise ValueError(f"unsupported diplomacy model form: {model_form}")
            trust = clip(
                parameter(state, "diplomacy.trust_persistence") * trust
                + trade_weight * trade
                + cooperation_weight * float(reciprocal)
                - hostility_weight * hostility
                - 0.015 * threat
            )
            threat_target = clip(
                parameter(state, "diplomacy.armament_threat") * max(mobilization_a, mobilization_b)
                + parameter(state, "diplomacy.dispute_threat") * dispute
                + 0.20 * hostility
                + 0.12 * (1.0 - trust)
            )
            threat = clip(
                parameter(state, "diplomacy.threat_persistence") * threat
                + (1.0 - parameter(state, "diplomacy.threat_persistence")) * threat_target
            )
            streak = int(edge.get("cooperation_streak", 0)) + 1 if reciprocal else 0
            edge.update({"trust": trust, "threat": threat, "cooperation_streak": streak,"active_model_form":model_form})

            treaty_id = "::".join(sorted((a, b)))
            treaties = world.setdefault("treaties", {})
            treaty = treaties.get(treaty_id)
            if treaty is None and streak >= 3 and trust >= 0.58:
                treaties[treaty_id] = {
                    "treaty_id": treaty_id,
                    "parties": sorted((a, b)),
                    "legal_status": "signed",
                    "signed_month": int(context.get("month_index", 0)),
                    "ratifications": {a: False, b: False},
                    "purpose": "non_aggression_and_consultation",
                }
                events.append(
                    event(
                        context,
                        self.name,
                        treaty_id,
                        "treaty_signed",
                        "Reciprocal actor decisions and bilateral trust produced a signed agreement.",
                        "bilateral_negotiation_state_machine",
                        grade="M",
                        confidence="HC-D",
                    )
                )
            elif treaty is not None:
                status = treaty.get("legal_status")
                if status == "signed" and trust >= 0.60:
                    treaty["ratifications"] = {a: True, b: True}
                    treaty["legal_status"] = "ratified"
                    treaty["ratified_month"] = int(context.get("month_index", 0))
                elif status == "ratified":
                    treaty["legal_status"] = "effective"
                    treaty["effective_month"] = int(context.get("month_index", 0))
                    edge["treaty"] = True
                elif status == "effective" and hostility >= 1 and trust < 0.25:
                    treaty["legal_status"] = "suspended"
                    treaty["suspended_month"] = int(context.get("month_index", 0))
                    edge["treaty"] = False

        for name, country in sorted(countries.items()):
            related = [edge for edge in edges if edge.get("a") == name or edge.get("b") == name]
            if related:
                country["diplomacy"]["trust_mean"] = sum(float(edge.get("trust", 0.5)) for edge in related) / len(related)
                country["diplomacy"]["threat_mean"] = sum(float(edge.get("threat", 0.3)) for edge in related) / len(related)
        return state, events
