from __future__ import annotations

"""Actor-local observation and bounded-rational decision utilities."""

import math
from dataclasses import dataclass
from typing import Any

import numpy as np

from .parameters import parameter
from .state import deep_get


DOMESTIC_OBSERVABLES = (
    "economy.real_growth_annualized",
    "economy.unemployment",
    "economy.inflation",
    "economy.output_gap",
    "fiscal.debt_ratio",
    "finance.stress",
    "politics.legitimacy",
    "politics.state_capacity",
    "politics.mass_grievance",
    "politics.mass_mobilization",
    "military.readiness",
    "military.mobilization",
    "military.war_exhaustion",
    "military.conflict_intensity",
    "diplomacy.threat_mean",
)

FOREIGN_OBSERVABLES = (
    "economy.real_gdp",
    "military.mobilization",
    "military.readiness",
    "diplomacy.threat_mean",
)


def _noisy_observation(true_value: float, noise: float, generator, bias: float = 0.0) -> tuple[float, float]:
    scale = max(0.02, abs(float(true_value)))
    sd = noise * scale
    observed = float(true_value) + bias * scale + float(generator.normal(0.0, sd))
    return observed, sd


def update_actor_perceptions(state: dict, rng, month_index: int) -> None:
    countries = state["structural"]["countries"]
    persistence = parameter(state, "actors.perception_persistence")
    own_noise = parameter(state, "actors.observation_noise")
    foreign_noise = parameter(state, "actors.foreign_observation_noise")
    for actor_id in sorted(state.get("actors", {})):
        actor = state["actors"][actor_id]
        country_name = actor["country"]
        own_country = countries[country_name]
        quality = max(0.05, min(1.0, float(actor.get("information_quality", 0.6))))
        optimism = float(actor.get("biases", {}).get("optimism", 0.0))
        threat_bias = float(actor.get("biases", {}).get("threat", 0.0))
        previous = actor.get("perceptions", {})
        domestic: dict[str, float] = {}
        uncertainty: dict[str, float] = {}
        for path in DOMESTIC_OBSERVABLES:
            true_value = float(deep_get(own_country, path, 0.0))
            bias = optimism if path in ("economy.real_growth_annualized", "politics.legitimacy") else 0.0
            generator = rng.for_entity(actor_id, f"domestic:{path}")
            observed, sd = _noisy_observation(true_value, own_noise * (1.1 - quality), generator, bias)
            old = previous.get("domestic", {}).get(path, observed)
            domestic[path] = persistence * float(old) + (1.0 - persistence) * observed
            uncertainty[f"domestic.{path}"] = sd
        foreign: dict[str, dict[str, float]] = {}
        for other in sorted(countries):
            if other == country_name:
                continue
            foreign[other] = {}
            for path in FOREIGN_OBSERVABLES:
                true_value = float(deep_get(countries[other], path, 0.0))
                bias = threat_bias if path.startswith("military.") else 0.0
                generator = rng.for_entity(actor_id, f"foreign:{other}:{path}")
                observed, sd = _noisy_observation(
                    true_value, foreign_noise * (1.1 - quality), generator, bias
                )
                old = previous.get("foreign", {}).get(other, {}).get(path, observed)
                foreign[other][path] = persistence * float(old) + (1.0 - persistence) * observed
                uncertainty[f"foreign.{other}.{path}"] = sd
        actor["perceptions"] = {
            "as_of_month": int(month_index),
            "domestic": domestic,
            "foreign": foreign,
            "uncertainty": uncertainty,
        }


def _d(actor: dict, path: str, default: float = 0.0) -> float:
    return float(actor.get("perceptions", {}).get("domestic", {}).get(path, default))


def _max_foreign(actor: dict, path: str, default: float = 0.0) -> tuple[str | None, float]:
    values = []
    for country, perceived in actor.get("perceptions", {}).get("foreign", {}).items():
        values.append((country, float(perceived.get(path, default))))
    return max(values, key=lambda item: item[1]) if values else (None, default)


def available_options(actor: dict) -> list[dict[str, Any]]:
    role = actor.get("role")
    country = actor.get("country")
    foreign_target, foreign_mobilization = _max_foreign(actor, "military.mobilization")
    if role == "government":
        return [
            {"type": "hold", "target": country, "intensity": 0.0},
            {"type": "stimulate", "target": country, "intensity": 0.6},
            {"type": "austerity", "target": country, "intensity": 0.6},
            {"type": "reform", "target": country, "intensity": 0.6},
            {"type": "repress", "target": country, "intensity": 0.6},
            {"type": "conciliate", "target": foreign_target or country, "intensity": 0.5},
            {"type": "deter", "target": foreign_target or country, "intensity": min(1.0, 0.35 + foreign_mobilization)},
        ]
    if role == "military":
        return [
            {"type": "hold", "target": country, "intensity": 0.0},
            {"type": "arm", "target": foreign_target or country, "intensity": min(1.0, 0.4 + foreign_mobilization)},
            {"type": "deescalate", "target": foreign_target or country, "intensity": 0.5},
            {"type": "pressure_government", "target": country, "intensity": 0.5},
        ]
    return [
        {"type": "hold", "target": country, "intensity": 0.0},
        {"type": "organize", "target": country, "intensity": 0.6},
        {"type": "negotiate", "target": country, "intensity": 0.5},
        {"type": "challenge", "target": country, "intensity": 0.7},
    ]


def option_utility(actor: dict, option: dict, state: dict) -> float:
    goals = actor.get("goals", {})
    role = actor.get("role")
    action = option["type"]
    unemployment = max(0.0, _d(actor, "economy.unemployment", 0.08))
    inflation = max(0.0, _d(actor, "economy.inflation", 0.025))
    debt = max(0.0, _d(actor, "fiscal.debt_ratio", 0.4))
    legitimacy = max(0.0, min(1.0, _d(actor, "politics.legitimacy", 0.6)))
    grievance = max(0.0, min(1.0, _d(actor, "politics.mass_grievance", 0.25)))
    conflict = max(0.0, min(1.0, _d(actor, "military.conflict_intensity", 0.0)))
    own_mobilization = max(0.0, min(1.0, _d(actor, "military.mobilization", 0.15)))
    _, foreign_mobilization = _max_foreign(actor, "military.mobilization")
    security_gap = max(0.0, foreign_mobilization - own_mobilization)
    risk = float(actor.get("risk_tolerance", 0.5))

    # Utilities are prospective and actor-specific; they do not encode a
    # predetermined historical outcome.
    effects = {
        "hold": {"growth": -0.1 * unemployment, "fiscal": 0.0, "legitimacy": -0.05 * grievance, "security": -0.05 * security_gap, "risk": 0.02},
        "stimulate": {"growth": 0.55 * unemployment, "fiscal": -0.35 * debt, "legitimacy": 0.18 * grievance, "security": 0.0, "risk": -0.10 * debt},
        "austerity": {"growth": -0.35 * unemployment, "fiscal": 0.55 * debt, "legitimacy": -0.30 * grievance, "security": 0.0, "risk": -0.05},
        "reform": {"growth": 0.08, "fiscal": -0.05, "legitimacy": 0.55 * grievance, "security": 0.0, "risk": -0.10 * (1.0 - legitimacy)},
        "repress": {"growth": -0.08, "fiscal": -0.08, "legitimacy": -0.15 * grievance, "security": 0.10, "risk": -0.35 * grievance},
        "conciliate": {"growth": 0.08, "fiscal": 0.02, "legitimacy": 0.04, "security": 0.28 * security_gap, "risk": -0.05},
        "deter": {"growth": -0.08, "fiscal": -0.15, "legitimacy": 0.03, "security": 0.65 * security_gap, "risk": -0.30 * (1.0 - risk)},
        "arm": {"growth": -0.05, "fiscal": -0.12, "legitimacy": 0.0, "security": 0.75 * security_gap, "risk": -0.22 * (1.0 - risk)},
        "deescalate": {"growth": 0.02, "fiscal": 0.05, "legitimacy": 0.0, "security": -0.20 * security_gap + 0.18 * conflict, "risk": 0.08},
        "pressure_government": {"growth": -0.04, "fiscal": -0.03, "legitimacy": -0.08, "security": 0.18 * security_gap, "risk": -0.20 * (1.0 - legitimacy)},
        "organize": {"growth": -0.03, "fiscal": 0.0, "legitimacy": 0.45 * grievance, "security": -0.04, "risk": -0.18 * (1.0 - risk)},
        "negotiate": {"growth": 0.02, "fiscal": 0.0, "legitimacy": 0.22 * grievance, "security": 0.02, "risk": 0.05},
        "challenge": {"growth": -0.08, "fiscal": -0.02, "legitimacy": 0.72 * grievance, "security": -0.08, "risk": -0.45 * (1.0 - risk)},
    }[action]
    utility = (
        float(goals.get("growth", 0.0)) * effects["growth"]
        + float(goals.get("fiscal_stability", 0.0)) * effects["fiscal"]
        + (float(goals.get("legitimacy", 0.0)) + float(goals.get("mass_support", 0.0))) * effects["legitimacy"]
        + (float(goals.get("security", 0.0)) + float(goals.get("readiness", 0.0))) * effects["security"]
        + risk * effects["risk"]
        - 0.03 * inflation
    )
    if actor.get("current_action", {}).get("type") == action:
        utility += parameter(state, "actors.policy_inertia")
    if role == "opposition" and action in ("organize", "challenge"):
        utility += float(goals.get("reform", 0.0)) * grievance
    return float(utility)


def choose_action(actor: dict, state: dict, generator) -> tuple[dict, list[dict]]:
    options = available_options(actor)
    utilities = np.asarray([option_utility(actor, option, state) for option in options], dtype=float)
    model_form = state.get("epistemic", {}).get("model_forms", {}).get(
        "actors", "softmax_bounded_rationality"
    )
    temperature = parameter(state, "actors.choice_temperature")
    if model_form == "softmax_bounded_rationality":
        logits = (utilities - np.max(utilities)) / max(1e-9, temperature)
        probabilities = np.exp(np.clip(logits, -50, 50))
        probabilities /= probabilities.sum()
    elif model_form == "satisficing":
        acceptable = utilities >= np.max(utilities) - temperature
        probabilities = acceptable.astype(float) / acceptable.sum()
    elif model_form == "best_response_with_tremble":
        probabilities = np.full(len(options), 0.02 / len(options))
        probabilities[int(np.argmax(utilities))] += 0.98
    else:
        raise ValueError(f"unsupported actor decision model form: {model_form}")
    index = int(generator.choice(len(options), p=probabilities))
    diagnostics = [
        {"action": option["type"], "utility": float(utility), "probability": float(probability)}
        for option, utility, probability in zip(options, utilities, probabilities)
    ]
    return dict(options[index]), diagnostics
