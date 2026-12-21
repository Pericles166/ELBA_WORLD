from __future__ import annotations

"""Central registry for active HWS 3.2 model coefficients.

All coefficients used by canonical-qualified kernels are addressed by name and
carry units, bounds, evidence grade and uncertainty classification.  Scenario
draws override defaults through ``state.epistemic.parameter_draw``.
"""

from dataclasses import asdict, dataclass
from typing import Any

from .state import canonical_json_hash
from .version import MODEL_VERSION


@dataclass(frozen=True)
class RegisteredParameter:
    name: str
    default: float
    unit: str
    minimum: float
    maximum: float
    evidence_grade: str = "M"
    uncertainty_kind: str = "model_form"
    calibratable: bool = True
    description: str = ""


def _p(
    name: str,
    default: float,
    unit: str,
    minimum: float,
    maximum: float,
    description: str,
    *,
    grade: str = "M",
    uncertainty: str = "model_form",
    calibratable: bool = True,
) -> RegisteredParameter:
    return RegisteredParameter(
        name,
        default,
        unit,
        minimum,
        maximum,
        grade,
        uncertainty,
        calibratable,
        description,
    )


_SPECS = [
    # Economy and prices
    _p("economy.capital_elasticity", 0.32, "share", 0.15, 0.55, "Cobb-Douglas capital elasticity"),
    _p("economy.depreciation_rate", 0.045, "1/year", 0.005, 0.20, "Capital depreciation"),
    _p("economy.base_investment_rate", 0.18, "GDP share/year", 0.03, 0.50, "Baseline gross investment"),
    _p("economy.investment_output_response", 0.06, "share", 0.0, 0.30, "Investment response to output gap"),
    _p("economy.investment_stress_response", 0.10, "share", 0.0, 0.40, "Investment reduction under finance stress"),
    _p("economy.output_adjustment", 0.55, "1/year", 0.05, 1.0, "Adjustment toward constrained potential output"),
    _p("economy.demand_finance_drag", 0.16, "share", 0.0, 0.60, "Demand drag from finance stress"),
    _p("economy.demand_health_drag", 0.12, "share", 0.0, 0.60, "Demand drag from health stress"),
    _p("economy.demand_war_drag", 0.20, "share", 0.0, 0.80, "Demand drag from conflict"),
    _p("economy.demand_food_drag", 0.08, "share", 0.0, 0.40, "Demand drag from food stress"),
    _p("economy.demand_energy_drag", 0.08, "share", 0.0, 0.40, "Demand drag from energy stress"),
    _p("economy.reconstruction_impulse", 0.08, "share", 0.0, 0.40, "Reconstruction demand impulse"),
    _p("economy.tfp_base_growth", 0.010, "1/year", -0.03, 0.08, "Baseline TFP growth"),
    _p("economy.tfp_knowledge_response", 0.010, "1/year", 0.0, 0.10, "TFP response to knowledge"),
    _p("economy.output_shock_sd", 0.0012, "log/month", 0.0, 0.03, "Aleatory output shock dispersion", uncertainty="aleatory"),
    _p("economy.okun_response", 0.30, "share", 0.0, 1.0, "Unemployment response to growth"),
    _p("economy.inflation_persistence", 0.82, "share", 0.0, 0.99, "Inflation persistence"),
    _p("economy.inflation_target", 0.025, "1/year", -0.03, 0.20, "Long-run inflation anchor"),
    _p("economy.phillips_response", 0.16, "share", 0.0, 1.0, "Inflation response to output gap"),
    _p("economy.money_inflation_response", 0.18, "share", 0.0, 1.0, "Inflation response to excess money growth"),
    _p("economy.food_inflation_response", 0.10, "share", 0.0, 0.8, "Food-price pass-through"),
    _p("economy.energy_inflation_response", 0.08, "share", 0.0, 0.8, "Energy-price pass-through"),
    # Finance and fiscal feedback
    _p("finance.stress_persistence", 0.82, "share", 0.0, 0.99, "Financial-stress persistence"),
    _p("finance.output_gap_response", 0.11, "share", 0.0, 0.8, "Stress response to recession"),
    _p("finance.npl_response", 0.05, "share", 0.0, 0.5, "Stress response to non-performing loans"),
    _p("finance.debt_response", 0.025, "share", 0.0, 0.5, "Stress response to high public debt"),
    _p("finance.stress_shock_sd", 0.004, "index/month", 0.0, 0.05, "Financial shock dispersion", uncertainty="aleatory"),
    _p("finance.neutral_real_rate", 0.020, "1/year", -0.05, 0.15, "Neutral real policy rate"),
    _p("finance.taylor_inflation", 1.25, "ratio", 0.0, 4.0, "Policy response to inflation"),
    _p("finance.taylor_output", 0.25, "ratio", 0.0, 2.0, "Policy response to output gap"),
    _p("finance.crisis_rate_relief", 0.08, "1/year", 0.0, 0.5, "Rate relief under banking stress"),
    _p("finance.policy_adjustment", 0.35, "share/month", 0.01, 1.0, "Policy-rate adjustment speed"),
    _p("finance.money_persistence", 0.70, "share", 0.0, 0.99, "Money-growth persistence"),
    _p("finance.money_potential_growth", 0.020, "1/year", -0.05, 0.15, "Real transaction-demand trend"),
    _p("finance.money_stress_response", 0.04, "1/year", 0.0, 0.5, "Liquidity response to financial stress"),
    _p("finance.npl_recession_response", 0.08, "1/year", 0.0, 0.8, "NPL formation in recessions"),
    _p("finance.npl_resolution_rate", 0.06, "1/year", 0.0, 0.8, "NPL resolution"),
    _p("finance.bank_recapitalization", 0.025, "1/year", 0.0, 0.5, "Bank recapitalization rate"),
    _p("fiscal.debt_feedback_threshold", 0.90, "GDP ratio", 0.20, 3.0, "Debt level activating stabilization"),
    _p("fiscal.revenue_feedback", 0.025, "GDP share/year", 0.0, 0.20, "Revenue response to excess debt"),
    _p("fiscal.spending_feedback", 0.030, "GDP share/year", 0.0, 0.20, "Spending response to excess debt"),
    _p("fiscal.cyclical_stabilizer", 0.08, "GDP share", 0.0, 0.5, "Automatic stabilizer response"),
    _p("fiscal.military_cost", 0.035, "GDP share", 0.0, 0.5, "Fiscal cost of mobilization"),
    _p("fiscal.health_cost", 0.025, "GDP share", 0.0, 0.4, "Fiscal cost of health stress"),
    _p("fiscal.reconstruction_cost", 0.030, "GDP share", 0.0, 0.4, "Fiscal reconstruction cost"),
    _p("fiscal.distress_threshold", 2.5, "GDP ratio", 0.8, 8.0, "Debt restructuring threshold"),
    _p("fiscal.restructuring_haircut", 0.25, "share", 0.0, 0.8, "Endogenous debt restructuring haircut"),
    # Perception and bounded-rational actor choice
    _p("actors.observation_noise", 0.035, "relative sd", 0.0, 0.5, "Default observation noise", uncertainty="aleatory"),
    _p("actors.foreign_observation_noise", 0.075, "relative sd", 0.0, 0.8, "Foreign-state observation noise", uncertainty="aleatory"),
    _p("actors.perception_persistence", 0.65, "share", 0.0, 0.99, "Belief persistence"),
    _p("actors.choice_temperature", 0.10, "utility", 0.001, 1.0, "Bounded-rational logit temperature", uncertainty="aleatory"),
    _p("actors.policy_inertia", 0.25, "utility", 0.0, 1.0, "Utility bonus for status quo"),
    _p("actors.memory_decay", 0.90, "share/month", 0.0, 0.999, "Actor memory decay"),
    # Diplomacy, conflict, and politics
    _p("diplomacy.trust_persistence", 0.94, "share/month", 0.0, 0.999, "Bilateral trust persistence"),
    _p("diplomacy.trade_trust", 0.030, "index/month", 0.0, 0.3, "Trust gain from trade"),
    _p("diplomacy.cooperation_trust", 0.045, "index/month", 0.0, 0.5, "Trust gain from reciprocal cooperation"),
    _p("diplomacy.hostility_trust", 0.070, "index/month", 0.0, 0.8, "Trust loss from hostility"),
    _p("diplomacy.threat_persistence", 0.90, "share/month", 0.0, 0.999, "Threat persistence"),
    _p("diplomacy.armament_threat", 0.12, "index/month", 0.0, 1.0, "Threat response to counterpart armament"),
    _p("diplomacy.dispute_threat", 0.10, "index/month", 0.0, 1.0, "Threat response to disputes"),
    _p("conflict.crisis_threshold", 0.62, "index", 0.3, 0.95, "Security-crisis activation threshold"),
    _p("conflict.war_threshold", 0.76, "index", 0.4, 0.99, "War decision threshold"),
    _p("conflict.deescalation_threshold", 0.38, "index", 0.05, 0.8, "Crisis de-escalation threshold"),
    _p("conflict.termination_exhaustion", 0.72, "index", 0.3, 0.99, "War exhaustion associated with termination"),
    _p("conflict.monthly_shock_sd", 0.025, "index", 0.0, 0.2, "Crisis escalation shock", uncertainty="aleatory"),
    _p("politics.crisis_threshold", 0.66, "index", 0.3, 0.95, "Political crisis entry threshold"),
    _p("politics.resolution_threshold", 0.48, "index", 0.1, 0.8, "Political crisis resolution threshold"),
    _p("politics.transition_temperature", 0.12, "utility", 0.005, 1.0, "Regime-transition choice temperature", uncertainty="aleatory"),
    _p("politics.crisis_cooldown", 18.0, "months", 1.0, 120.0, "Minimum interval between resolved transitions", calibratable=False),
    # Peace and force consistency
    _p("peace.execution_base", 0.035, "gap/month", 0.001, 0.3, "Administrative implementation pace"),
    _p("peace.execution_capacity", 0.050, "gap/month", 0.0, 0.4, "State-capacity implementation effect"),
    _p("peace.execution_transport", 0.030, "gap/month", 0.0, 0.4, "Transport implementation effect"),
    _p("peace.demobilization_pace", 0.080, "gap/month", 0.005, 0.5, "Demobilization gap closure"),
    _p("military.peacetime_personnel_share", 0.006, "population share", 0.0001, 0.08, "Peacetime standing-force target"),
    _p("military.threat_personnel_response", 0.012, "population share", 0.0, 0.15, "Force target response to threat"),
    _p("military.personnel_adjustment", 0.12, "share/month", 0.005, 0.8, "Personnel adjustment speed"),
    _p("military.mobilization_adjustment", 0.10, "share/month", 0.005, 0.8, "Mobilization adjustment speed"),
]


PARAMETERS: dict[str, RegisteredParameter] = {spec.name: spec for spec in _SPECS}
REGISTRY_SHA256 = canonical_json_hash({name: asdict(spec) for name, spec in sorted(PARAMETERS.items())})


def parameter(state: dict, name: str) -> float:
    try:
        spec = PARAMETERS[name]
    except KeyError as exc:
        raise KeyError(f"unregistered HWS 3.2 parameter: {name}") from exc
    draw = state.get("epistemic", {}).get("parameter_draw", {})
    value: Any = draw.get(name, spec.default)
    numeric = float(value)
    if not (spec.minimum <= numeric <= spec.maximum):
        raise ValueError(
            f"parameter {name}={numeric} outside registered range [{spec.minimum}, {spec.maximum}]"
        )
    return numeric


def registry_document() -> dict:
    return {
        "schema": "HWS32-PARAMETER-REGISTRY-1",
        "model_version": MODEL_VERSION,
        "registry_sha256": REGISTRY_SHA256,
        "parameters": {name: asdict(spec) for name, spec in sorted(PARAMETERS.items())},
    }


def validate_parameter_draw(draw: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    for name, value in draw.items():
        if name not in PARAMETERS:
            errors.append(f"unregistered parameter draw: {name}")
            continue
        spec = PARAMETERS[name]
        if isinstance(value, bool):
            errors.append(f"parameter {name} is not numeric")
            continue
        try:
            numeric = float(value)
        except (TypeError, ValueError):
            errors.append(f"parameter {name} is not numeric")
            continue
        if not (spec.minimum <= numeric <= spec.maximum):
            errors.append(f"parameter {name} outside registered range")
    return errors
