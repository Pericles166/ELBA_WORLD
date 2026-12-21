from __future__ import annotations

from ..core import Federate, FederateContract
from ..parameters import parameter
from ..state import iter_countries
from .common import clip


class FinanceFederate(Federate):
    name = "FINANCE"
    domain = "finance"
    cadence_months = 1
    accelerate_on = ("financial_crisis", "war")
    contract = FederateContract(
        reads=("structural.countries.*.economy", "structural.countries.*.fiscal"),
        writes=("structural.countries.*.finance",),
        stochastic_entities="country",
    )

    def step(self, state, rng, context):
        dt = 1.0 / 12.0
        for name, country in iter_countries(state):
            finance = country["finance"]
            economy = country["economy"]
            fiscal = country["fiscal"]
            old_stress = clip(finance.get("stress", 0.10))
            output_gap = float(economy.get("output_gap", 0.0))
            inflation = float(economy.get("inflation", parameter(state, "economy.inflation_target")))
            debt = float(fiscal.get("debt_ratio", 0.45))
            npl = clip(finance.get("nonperforming_share", 0.04), 0.0, 0.8)
            shock = float(
                rng.for_entity(name, "stress").normal(
                    0.0, parameter(state, "finance.stress_shock_sd")
                )
            )
            model_form = state.get("epistemic", {}).get("model_forms", {}).get(
                "finance", "adaptive_taylor_credit"
            )
            stress_target = (
                parameter(state, "finance.output_gap_response") * max(0.0, -output_gap)
                + parameter(state, "finance.npl_response") * npl
                + parameter(state, "finance.debt_response") * max(0.0, debt - 1.0)
            )
            if model_form == "credit_cycle_accelerator":
                stress_target += 0.10 * max(0.0, -float(finance.get("credit_growth", 0.0)))
            elif model_form not in ("adaptive_taylor_credit", "gold_constraint"):
                raise ValueError(f"unsupported finance model form: {model_form}")
            persistence = parameter(state, "finance.stress_persistence")
            stress = clip(persistence * old_stress + (1.0 - persistence) * stress_target + shock)

            npl += dt * (
                parameter(state, "finance.npl_recession_response") * max(0.0, -output_gap)
                + 0.04 * stress
                - parameter(state, "finance.npl_resolution_rate") * npl
            )
            npl = clip(npl, 0.0, 0.8)
            bank_capital = clip(finance.get("bank_capital_ratio", 0.12), 0.01, 0.50)
            bank_capital += dt * (
                parameter(state, "finance.bank_recapitalization") * max(0.0, 0.12 - bank_capital)
                - 0.04 * npl
            )
            bank_capital = clip(bank_capital, 0.01, 0.50)

            neutral_nominal = parameter(state, "finance.neutral_real_rate") + parameter(
                state, "economy.inflation_target"
            )
            desired_rate = (
                neutral_nominal
                + parameter(state, "finance.taylor_inflation")
                * (inflation - parameter(state, "economy.inflation_target"))
                + parameter(state, "finance.taylor_output") * output_gap
                - parameter(state, "finance.crisis_rate_relief") * stress
            )
            if model_form == "gold_constraint":
                desired_rate += 0.35 * max(
                    -0.2, min(0.2, -float(finance.get("gold_reserve_growth", 0.0)))
                )
            old_rate = float(finance.get("policy_rate", finance.get("interest_rate", neutral_nominal)))
            rate = old_rate + parameter(state, "finance.policy_adjustment") * (desired_rate - old_rate)
            rate = max(-0.10, min(2.0, rate))

            money_target = (
                parameter(state, "economy.inflation_target")
                + parameter(state, "finance.money_potential_growth")
                + parameter(state, "finance.money_stress_response") * stress
            )
            if model_form == "gold_constraint":
                money_target = max(-0.10, min(0.12, float(finance.get("gold_reserve_growth", 0.0))))
            money_persistence = parameter(state, "finance.money_persistence")
            old_money = float(finance.get("money_growth", money_target))
            money_growth = money_persistence * old_money + (1.0 - money_persistence) * money_target
            money_growth = max(-0.25, min(1.5, money_growth))

            credit_growth = max(-0.50, min(0.50, 0.05 + 0.10 * output_gap - 0.25 * stress))
            assets = max(1e-6, float(finance.get("bank_assets", 100.0)) * (1.0 + credit_growth * dt))
            equity = assets * bank_capital
            liabilities = assets - equity
            finance.update(
                {
                    "stress": stress,
                    "credit_growth": credit_growth,
                    "nonperforming_share": npl,
                    "bank_capital_ratio": bank_capital,
                    "policy_rate": rate,
                    "interest_rate": rate,
                    "money_growth": money_growth,
                    "bank_assets": assets,
                    "bank_liabilities": liabilities,
                    "bank_equity": equity,
                    "active_model_form": model_form,
                }
            )
        return state, []
