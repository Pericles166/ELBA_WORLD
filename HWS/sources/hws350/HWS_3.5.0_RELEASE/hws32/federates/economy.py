from __future__ import annotations

import math

from ..core import Federate, FederateContract
from ..parameters import parameter
from ..state import iter_countries
from .common import clip, normalize_shares


class EconomyFederate(Federate):
    name = "ECONOMY"
    domain = "economy"
    cadence_months = 1
    accelerate_on = ("financial_crisis", "reconstruction", "structural_transition", "war")
    contract = FederateContract(
        reads=("structural.countries.*", "epistemic.parameter_draw", "epistemic.model_forms.economy"),
        writes=("structural.countries.*.economy",),
        stochastic_entities="country",
    )

    def step(self, state, rng, context):
        dt = 1.0 / 12.0
        for name, country in iter_countries(state):
            economy = country.setdefault("economy", {})
            gdp = max(1e-9, float(economy["real_gdp"]))
            capital = max(1e-9, float(economy["capital_stock"]))
            tfp = max(0.01, float(economy.get("tfp", 1.0)))
            alpha = parameter(state, "economy.capital_elasticity")
            scale = float(economy["production_scale"])
            if scale <= 0:
                raise ValueError(f"{name}: production_scale must be positive")

            finance_stress = clip(country["finance"].get("stress", 0.1))
            health_stress = clip(country["health"].get("system_stress", 0.0))
            conflict = clip(country["military"].get("conflict_intensity", 0.0))
            food_stress = clip(country["agriculture"].get("food_stress", 0.0))
            energy_stress = clip(country.get("energy", {}).get("price_pressure", 0.0))
            reconstruction = clip(country["peace"].get("reconstruction_impulse", 0.0))
            prior_gap = max(-0.8, min(0.8, float(economy.get("output_gap", 0.0))))

            investment_rate = (
                float(economy.get("base_investment_rate", parameter(state, "economy.base_investment_rate")))
                + parameter(state, "economy.investment_output_response") * prior_gap
                - parameter(state, "economy.investment_stress_response") * finance_stress
            )
            investment_rate = clip(investment_rate, 0.01, 0.55)
            depreciation = float(economy.get("depreciation_rate", parameter(state, "economy.depreciation_rate")))
            capital = max(1e-9, capital + dt * (investment_rate * gdp - depreciation * capital))

            knowledge = max(0.01, float(country["technology"].get("knowledge_stock", 1.0)))
            human = clip(country["education"].get("human_capital", 0.55), 0.05, 1.0)
            infrastructure = clip(country["infrastructure"].get("effective_index", 0.5), 0.05, 1.0)
            tfp_growth = parameter(state, "economy.tfp_base_growth") + parameter(
                state, "economy.tfp_knowledge_response"
            ) * math.log1p(max(0.0, knowledge - 1.0))
            tfp *= math.exp(tfp_growth * dt)

            demography = country["demography"]
            working = max(
                1.0,
                float(
                    demography.get("age_cohorts", {}).get(
                        "15-64", 0.63 * float(demography.get("population", 1.0))
                    )
                ),
            )
            participation = clip(country["labor"].get("participation_rate", 0.72), 0.1, 0.98)
            unemployment = clip(economy.get("unemployment", 0.08), 0.0, 0.95)
            effective_labor = max(
                1e-9,
                working
                * participation
                * (1.0 - unemployment)
                * human
                * (0.5 + 0.5 * infrastructure),
            )
            potential = max(1e-9, scale * tfp * capital**alpha * effective_labor ** (1.0 - alpha))

            demand_drag = (
                parameter(state, "economy.demand_finance_drag") * finance_stress
                + parameter(state, "economy.demand_health_drag") * health_stress
                + parameter(state, "economy.demand_war_drag") * conflict
                + parameter(state, "economy.demand_food_drag") * food_stress
                + parameter(state, "economy.demand_energy_drag") * energy_stress
                - parameter(state, "economy.reconstruction_impulse") * reconstruction
            )
            model_form = state.get("epistemic", {}).get("model_forms", {}).get(
                "economy", "hybrid_stock_flow"
            )
            if model_form == "supply_led":
                target = potential * max(0.35, 1.0 - 0.45 * demand_drag)
                adjustment = 0.80 * parameter(state, "economy.output_adjustment")
            elif model_form == "demand_constrained":
                target = min(potential * 1.05, gdp * max(0.60, 1.0 + 0.025 - demand_drag))
                adjustment = 1.20 * parameter(state, "economy.output_adjustment")
            elif model_form == "hybrid_stock_flow":
                target = potential * max(0.30, min(1.10, 1.0 - demand_drag))
                adjustment = parameter(state, "economy.output_adjustment")
            else:
                raise ValueError(f"unsupported economy model form: {model_form}")

            country_rng = rng.for_entity(name, "output")
            shock = float(country_rng.normal(0.0, parameter(state, "economy.output_shock_sd")))
            log_adjustment = adjustment * dt * math.log(max(1e-9, target) / gdp)
            new_gdp = max(1e-9, gdp * math.exp(log_adjustment + shock))
            real_growth = (new_gdp / gdp) ** 12 - 1.0
            new_output_gap = max(-0.95, min(3.0, new_gdp / potential - 1.0))

            labor_force_growth = float(economy.get("labor_force_growth", 0.01))
            unemployment += (
                -parameter(state, "economy.okun_response")
                * (real_growth - labor_force_growth)
                * dt
                + 0.02 * float(country["labor"].get("demobilization_inflow_rate", 0.0))
            )
            unemployment = clip(unemployment, 0.005, 0.65)

            old_inflation = float(economy.get("inflation", parameter(state, "economy.inflation_target")))
            money_growth = float(country["finance"].get("money_growth", 0.04))
            target_inflation = (
                parameter(state, "economy.inflation_target")
                + parameter(state, "economy.phillips_response") * new_output_gap
                + parameter(state, "economy.money_inflation_response")
                * (money_growth - parameter(state, "finance.money_potential_growth"))
                + parameter(state, "economy.food_inflation_response") * food_stress
                + parameter(state, "economy.energy_inflation_response") * energy_stress
            )
            persistence = parameter(state, "economy.inflation_persistence")
            inflation = persistence * old_inflation + (1.0 - persistence) * target_inflation
            inflation = max(-0.30, min(2.0, inflation))
            price_index = max(1e-9, float(economy.get("price_index", 1.0))) * math.exp(inflation * dt)

            utilization = clip(0.82 + 0.35 * new_output_gap, 0.15, 1.15)
            shares = normalize_shares(economy.get("sector_shares", {}))
            urbanization = clip(country["social"].get("urbanization", 0.35))
            transition_pressure = clip(country["technology"].get("transition_pressure", 0.0))
            agriculture_change = -(0.003 + 0.004 * urbanization + 0.004 * transition_pressure) * dt
            industry_change = (0.002 + 0.003 * transition_pressure - 0.003 * max(0.0, urbanization - 0.65)) * dt
            shares["agriculture"] = max(0.02, shares.get("agriculture", 0.30) + agriculture_change)
            shares["industry"] = max(0.05, shares.get("industry", 0.35) + industry_change)
            shares["services"] = max(0.05, 1.0 - shares["agriculture"] - shares["industry"])
            shares = normalize_shares(shares)

            economy.update(
                {
                    "real_gdp": new_gdp,
                    "capital_stock": capital,
                    "capital_elasticity": alpha,
                    "investment_rate": investment_rate,
                    "tfp": tfp,
                    "potential_gdp": potential,
                    "output_gap": new_output_gap,
                    "real_growth_annualized": real_growth,
                    "capacity_utilization": utilization,
                    "unemployment": unemployment,
                    "price_index": price_index,
                    "inflation": inflation,
                    "sector_shares": shares,
                    "active_model_form": model_form,
                }
            )
        return state, []
