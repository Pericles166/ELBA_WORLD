from __future__ import annotations

import numpy as np

from ..core import Federate, FederateContract
from ..parameters import parameter
from ..state import iter_countries
from .common import clip, event


class PoliticalTransitionFederate(Federate):
    name = "POLITICAL_TRANSITION"
    domain = "politics"
    cadence_months = 1
    accelerate_on = ("political_crisis",)
    contract = FederateContract(
        reads=("actors", "structural.countries.*.politics", "structural.countries.*.military"),
        writes=("structural.countries.*.politics",),
        stochastic_entities="country",
    )

    def step(self, state, rng, context):
        events = []
        month = int(context.get("month_index", 0))
        actors = state.get("actors", {})
        for name, country in iter_countries(state):
            politics = country["politics"]
            if politics.get("government_status") != "crisis":
                continue
            crisis = politics.get("active_crisis", {})
            duration = max(0, month - int(crisis.get("started_month", month)))
            score = clip(politics.get("crisis_score", 0.0))
            resolve = (
                (duration >= 3 and score <= parameter(state, "politics.resolution_threshold"))
                or (duration >= 6 and score >= 0.80)
                or duration >= 18
            )
            if not resolve:
                continue

            country_actors = [a for a in actors.values() if a.get("country") == name]
            government = next((a for a in country_actors if a.get("role") == "government"), {})
            military_actor = next((a for a in country_actors if a.get("role") == "military"), {})
            opposition = next((a for a in country_actors if a.get("role") == "opposition"), {})
            government_power = float(government.get("authority", 0.0)) * clip(politics.get("legitimacy", 0.0))
            military_power = float(military_actor.get("authority", 0.0)) * clip(country["military"].get("readiness", 0.0))
            opposition_power = float(opposition.get("authority", 0.0)) + 0.65 * clip(politics.get("mass_mobilization", 0.0))
            reform_signal = 1.0 if government.get("current_action", {}).get("type") == "reform" else 0.0
            repression_signal = 1.0 if government.get("current_action", {}).get("type") == "repress" else 0.0
            challenge_signal = 1.0 if opposition.get("current_action", {}).get("type") == "challenge" else 0.0
            pressure_signal = 1.0 if military_actor.get("current_action", {}).get("type") == "pressure_government" else 0.0
            outcomes = [
                "status_quo",
                "negotiated_reform",
                "authoritarian_consolidation",
                "revolutionary_transition",
                "military_intervention",
            ]
            utilities = np.asarray(
                [
                    0.60 * government_power - 0.45 * score,
                    0.55 * reform_signal + 0.35 * opposition_power + 0.20 * government_power - 0.20 * repression_signal,
                    0.55 * government_power + 0.50 * repression_signal + 0.18 * military_power - 0.30 * opposition_power,
                    0.70 * opposition_power + 0.40 * challenge_signal + 0.35 * score - 0.55 * military_power,
                    0.75 * military_power + 0.45 * pressure_signal + 0.25 * score - 0.30 * government_power,
                ],
                dtype=float,
            )
            temperature = parameter(state, "politics.transition_temperature")
            logits = (utilities - utilities.max()) / temperature
            probabilities = np.exp(np.clip(logits, -50, 50))
            probabilities /= probabilities.sum()
            selected = outcomes[
                int(rng.for_entity(name, "transition_outcome").choice(len(outcomes), p=probabilities))
            ]
            regime = politics.get("regime_type", "constitutional_mixed")
            if selected == "negotiated_reform":
                regime = "reformed_" + regime.removeprefix("reformed_")
                politics["legitimacy"] = clip(politics.get("legitimacy", 0.5) + 0.10)
                politics["mass_grievance"] = clip(politics.get("mass_grievance", 0.5) - 0.18)
            elif selected == "authoritarian_consolidation":
                regime = "authoritarian_consolidation"
                politics["mass_mobilization"] = clip(politics.get("mass_mobilization", 0.5) - 0.15)
                politics["legitimacy"] = clip(politics.get("legitimacy", 0.5) - 0.05)
            elif selected == "revolutionary_transition":
                regime = "revolutionary_provisional"
                politics["legitimacy"] = clip(0.42 + 0.15 * opposition_power)
                politics["elite_competition"] = clip(politics.get("elite_competition", 0.5) + 0.10)
            elif selected == "military_intervention":
                regime = "military_directorate"
                politics["legitimacy"] = clip(0.35 + 0.20 * military_power)
                politics["state_capacity"] = clip(politics.get("state_capacity", 0.5) + 0.05)
            else:
                politics["legitimacy"] = clip(politics.get("legitimacy", 0.5) + 0.04 * government_power)
            politics["regime_type"] = regime
            politics["government_status"] = "stable"
            politics["transition_cooldown_remaining"] = int(parameter(state, "politics.crisis_cooldown"))
            politics.setdefault("transition_history", []).append(
                {
                    "month_index": month,
                    "crisis_id": crisis.get("crisis_id"),
                    "outcome": selected,
                    "regime_type": regime,
                    "utilities": {outcome: float(value) for outcome, value in zip(outcomes, utilities)},
                }
            )
            crisis["status"] = "resolved"
            crisis["resolved_month"] = month
            crisis["outcome"] = selected
            politics["last_resolved_crisis"] = crisis
            politics.pop("active_crisis", None)
            events.append(
                event(
                    context,
                    self.name,
                    name,
                    "political_transition_resolved",
                    f"Political crisis resolved through {selected}.",
                    "actor_power_and_state_machine_resolution",
                    grade="M",
                    confidence="HC-D",
                    metadata={"outcome": selected, "regime_type": regime},
                )
            )
        return state, events
