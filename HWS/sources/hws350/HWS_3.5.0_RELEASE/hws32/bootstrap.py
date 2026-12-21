from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

from .audit import assert_valid_state
from .parameters import REGISTRY_SHA256
from .model_forms import MODEL_FORM_REGISTRY_SHA256
from .state import canonical_json_hash, deep_get, deep_set, make_hws32_state
from .agency import build_synthetic_agency


DEFAULT_COUNTRY = {
    "demography": {
        "population": 1_000_000.0,
        "age_cohorts": {"0-14": 300_000.0, "15-64": 630_000.0, "65+": 70_000.0},
        "birth_rate": 0.025,
        "death_rate": 0.016,
        "net_migration_rate": 0.0,
    },
    "economy": {
        "real_gdp": 100.0,
        "capital_stock": 250.0,
        "capital_elasticity": 0.32,
        "tfp": 1.0,
        "price_index": 1.0,
        "inflation": 0.025,
        "unemployment": 0.08,
        "capacity_utilization": 0.78,
        "investment_rate": 0.18,
        "base_investment_rate": 0.18,
        "depreciation_rate": 0.045,
        "sector_shares": {"agriculture": 0.30, "industry": 0.35, "services": 0.35},
    },
    "fiscal": {
        "revenue_ratio": 0.18,
        "spending_ratio": 0.19,
        "debt_ratio": 0.45,
        "education_spending_ratio": 0.025,
        "infrastructure_spending_ratio": 0.03,
    },
    "finance": {
        "stress": 0.10,
        "bank_capital_ratio": 0.12,
        "nonperforming_share": 0.04,
        "money_growth": 0.045,
        "policy_rate": 0.045,
        "interest_rate": 0.045,
        "bank_assets": 100.0,
        "bank_liabilities": 88.0,
        "bank_equity": 12.0,
    },
    "labor": {"participation_rate": 0.72, "real_wage_index": 1.0},
    "education": {"literacy": 0.70, "schooling_index": 0.45, "human_capital": 0.56},
    "technology": {
        "knowledge_stock": 1.0,
        "rd_intensity": 0.006,
        "knowledge_spillover": 0.002,
        "adoption": {},
        "capabilities": {},
    },
    "infrastructure": {
        "transport": 0.55,
        "electricity": 0.35,
        "telecom": 0.25,
        "water_sanitation": 0.45,
        "damage": 0.05,
        "effective_index": 0.38,
    },
    "industry": {"industrial_capacity": 1.0, "military_production_share": 0.08, "civilian_conversion": 0.0},
    "social": {"urbanization": 0.40, "inequality": 0.42, "unionization": 0.12, "cohesion": 0.60},
    "politics": {
        "regime_type": "constitutional_mixed",
        "government_status": "stable",
        "legitimacy": 0.65,
        "state_capacity": 0.65,
        "elite_competition": 0.25,
        "mass_grievance": 0.25,
        "mass_mobilization": 0.12,
        "crisis_score": 0.25,
        "transition_cooldown_remaining": 0,
    },
    "culture": {"media_reach": 0.30, "idea_adoption": {}},
    "diplomacy": {"trust_mean": 0.50, "threat_mean": 0.25},
    "military": {
        "personnel": 8_000.0,
        "mobilization": 0.15,
        "readiness": 0.65,
        "war_exhaustion": 0.05,
        "conflict_intensity": 0.0,
        "threat": 0.25,
    },
    "health": {
        "susceptible_share": 0.999,
        "infectious_share": 0.0,
        "recovered_share": 0.001,
        "transmission_rate_monthly": 0.0,
        "recovery_rate_monthly": 0.65,
        "health_capacity": 0.45,
        "system_stress": 0.0,
    },
    "agriculture": {
        "harvest_index": 1.0,
        "yield_index": 1.0,
        "food_stock_months": 3.0,
        "food_self_sufficiency": 0.65,
        "food_stress": 0.0,
    },
    "trade": {"openness": 0.25, "structural_openness": 0.25},
    "peace": {
        "treaty_execution_active": False,
        "implementation_gap": 0.0,
        "demobilization_gap": 0.0,
        "demobilization_capacity_monthly": 1_000.0,
        "demobilized_last_month": 0.0,
        "reconstruction_impulse": 0.0,
    },
}


DEFAULT_WORLD = {
    "diplomatic_edges": [],
    "trade_edges": [],
    "migration_edges": [],
    "territorial_owner": {},
    "conflicts": {},
    "treaties": {},
    "technology_catalog": {},
    "idea_catalog": {},
    "contingencies": [],
    "multilateral_treaties": {},
    "treaty_obligations": [],
    "crises": {},
    "diplomatic_action_ledger": [],
    "force_action_ledger": [],
}


def _merge(target: dict, override: dict) -> None:
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(target.get(key), dict):
            _merge(target[key], value)
        else:
            target[key] = copy.deepcopy(value)


def _country_names(anchor: dict, priors: dict) -> list[str]:
    names = set(priors.get("countries", {}))
    for field in ("major_states", "countries"):
        obj = anchor.get(field, {})
        if isinstance(obj, dict):
            names.update(obj)
        elif isinstance(obj, list):
            names.update(str(item) for item in obj)
    return sorted(names)


def default_actors(country_names: list[str]) -> dict[str, dict]:
    actors: dict[str, dict] = {}
    for country in sorted(country_names):
        templates = (
            (
                "government",
                0.82,
                0.48,
                {"security": 0.24, "growth": 0.24, "legitimacy": 0.27, "fiscal_stability": 0.15, "peace": 0.10},
            ),
            (
                "military",
                0.48,
                0.60,
                {"security": 0.48, "readiness": 0.25, "institutional_power": 0.17, "fiscal_stability": 0.05, "peace": 0.05},
            ),
            (
                "opposition",
                0.30,
                0.42,
                {"legitimacy": 0.30, "mass_support": 0.28, "growth": 0.18, "reform": 0.18, "peace": 0.06},
            ),
        )
        for role, authority, risk, goals in templates:
            actor_id = f"{country}::{role}"
            actors[actor_id] = {
                "actor_id": actor_id,
                "country": country,
                "role": role,
                "authority": authority,
                "risk_tolerance": risk,
                "goals": goals,
                "biases": {"optimism": 0.0, "threat": 0.0},
                "information_quality": 0.72 if role == "government" else 0.62,
                "perceptions": {},
                "memory": {},
                "current_action": {"type": "hold", "target": country, "intensity": 0.0},
                "decision_history": [],
            }
    return actors


def _apply_anchor_bindings(anchor: dict, structural: dict, bindings: list[dict]) -> list[dict]:
    applied: list[dict] = []
    missing = object()
    for binding in bindings:
        anchor_path = str(binding["anchor_path"])
        structural_path = str(binding["structural_path"])
        value = deep_get(anchor, anchor_path, missing)
        if value is missing:
            raise ValueError(f"anchor binding source does not exist: {anchor_path}")
        deep_set(structural, structural_path, copy.deepcopy(value))
        applied.append(
            {
                "anchor_path": anchor_path,
                "structural_path": structural_path,
                "value_sha256": canonical_json_hash(value),
                "evidence_grade": binding.get("evidence_grade", "A"),
            }
        )
    return applied


def bootstrap_from_anchor(
    anchor: dict,
    priors: dict | None = None,
    *,
    anchor_bindings: list[dict] | None = None,
    realization_id: str = "UNASSIGNED",
) -> dict:
    """Create a 3.4 true state without silently inventing anchor mappings.

    Only paths listed in ``anchor_bindings`` are copied from the immutable
    archive into mutable structural state.  Everything else remains a declared
    model prior and cannot be cited as historical evidence.
    """
    priors = copy.deepcopy(priors or {})
    names = _country_names(anchor, priors)
    if not names:
        raise ValueError("anchor/priors define no countries")
    countries: dict[str, dict] = {}
    for name in names:
        country = copy.deepcopy(DEFAULT_COUNTRY)
        _merge(country, priors.get("countries", {}).get(name, {}))
        country["economy"].setdefault(
            "base_investment_rate", country["economy"].get("investment_rate", 0.18)
        )
        country["trade"].setdefault("structural_openness", country["trade"].get("openness", 0.25))
        population = float(country["demography"]["population"])
        cohorts = country["demography"].get("age_cohorts", {})
        if not cohorts or abs(sum(float(v) for v in cohorts.values()) - population) > 1.0:
            country["demography"]["age_cohorts"] = {
                "0-14": 0.30 * population,
                "15-64": 0.63 * population,
                "65+": 0.07 * population,
            }
        countries[name] = country

    world = copy.deepcopy(DEFAULT_WORLD)
    _merge(world, priors.get("world", {}))
    structural = {"countries": countries, "world": world}
    bindings = list(anchor_bindings if anchor_bindings is not None else priors.get("anchor_bindings", []))
    applied_bindings = _apply_anchor_bindings(anchor, structural, bindings)
    actors = default_actors(names)
    _merge(actors, priors.get("actors", {}))
    agency = copy.deepcopy(priors.get("agency")) if priors.get("agency") else build_synthetic_agency(actors, names)
    epistemic = {
        "parameter_draw": copy.deepcopy(priors.get("parameter_draw", {})),
        "parameter_registry_sha256": REGISTRY_SHA256,
        "model_forms": copy.deepcopy(priors.get("model_forms", {})),
        "model_form_registry_sha256": MODEL_FORM_REGISTRY_SHA256,
        "output_confidence": {},
    }
    provenance = {
        "bootstrap_status": "NONCANONICAL_UNLESS_FREEZE_GATE_CERTIFIED",
        "scenario_id": priors.get("scenario_id", "UNSPECIFIED"),
        "scenario_sha256": canonical_json_hash(priors),
        "anchor_bindings": applied_bindings,
        "structural_prior_sha256": canonical_json_hash({"countries": countries, "world": world}),
        "hws31_result_leakage": False,
    }
    state = make_hws32_state(
        anchor,
        structural,
        actors=actors,
        agency=agency,
        epistemic=epistemic,
        provenance=provenance,
        realization_id=realization_id,
    )
    assert_valid_state(state)
    return state


def load_json(path: str | Path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))
