from __future__ import annotations

from ..core import Federate, FederateContract
from ..parameters import parameter
from ..state import iter_countries
from .common import clip, event


class FiscalFederate(Federate):
    name = "FISCAL"
    domain = "fiscal"
    cadence_months = 1
    accelerate_on = ("financial_crisis", "reconstruction", "war")
    contract = FederateContract(
        reads=("structural.countries.*.economy", "structural.countries.*.finance", "structural.countries.*.policy"),
        writes=("structural.countries.*.fiscal",),
    )

    def step(self, state, rng, context):
        dt = 1.0 / 12.0
        events = []
        for name, country in iter_countries(state):
            fiscal = country["fiscal"]
            economy = country["economy"]
            debt = max(0.0, float(fiscal.get("debt_ratio", 0.45)))
            base_revenue = clip(fiscal.get("revenue_ratio", 0.18), 0.02, 0.75)
            base_spending = clip(fiscal.get("spending_ratio", 0.19), 0.03, 0.90)
            debt_excess = max(0.0, debt - parameter(state, "fiscal.debt_feedback_threshold"))
            model_form = state.get("epistemic", {}).get("model_forms", {}).get(
                "fiscal", "debt_feedback"
            )
            if model_form == "debt_tolerance":
                debt_excess = max(0.0, debt - 1.5 * parameter(state, "fiscal.debt_feedback_threshold"))
            elif model_form not in ("debt_feedback", "balanced_budget"):
                raise ValueError(f"unsupported fiscal model form: {model_form}")
            policy_stance = float(country.get("policy", {}).get("fiscal_stance", 0.0))
            revenue = clip(
                base_revenue + parameter(state, "fiscal.revenue_feedback") * debt_excess,
                0.02,
                0.80,
            )
            output_gap = float(economy.get("output_gap", 0.0))
            spending = (
                base_spending
                - parameter(state, "fiscal.spending_feedback") * debt_excess
                - 0.010 * policy_stance
                + parameter(state, "fiscal.cyclical_stabilizer") * max(-0.5, min(0.5, -output_gap))
                + parameter(state, "fiscal.military_cost") * clip(country["military"].get("mobilization", 0.1))
                + parameter(state, "fiscal.health_cost") * clip(country["health"].get("system_stress", 0.0))
                + parameter(state, "fiscal.reconstruction_cost") * clip(country["peace"].get("reconstruction_impulse", 0.0))
                + 0.010 * max(0.0, policy_stance)
            )
            spending = clip(spending, 0.03, 0.90)
            if model_form == "balanced_budget" and spending > revenue:
                spending = 0.75 * spending + 0.25 * revenue
            primary_balance = revenue - spending
            nominal_rate = float(country["finance"].get("interest_rate", 0.04))
            inflation = float(economy.get("inflation", 0.02))
            real_rate = max(-0.5, nominal_rate - inflation)
            real_growth = max(-0.8, min(2.0, float(economy.get("real_growth_annualized", 0.0))))
            denominator = max(0.20, 1.0 + real_growth * dt)
            new_debt = max(0.0, (debt * (1.0 + real_rate * dt) - primary_balance * dt) / denominator)
            restructuring = False
            threshold = parameter(state, "fiscal.distress_threshold")
            if new_debt > threshold and country["finance"].get("stress", 0.0) > 0.75:
                haircut = parameter(state, "fiscal.restructuring_haircut")
                new_debt *= 1.0 - haircut
                restructuring = True
                events.append(
                    event(
                        context,
                        self.name,
                        name,
                        "debt_restructuring",
                        "Debt distress triggered an endogenous restructuring state transition.",
                        "fiscal_feedback_and_financial_distress",
                        grade="M",
                        confidence="HC-D",
                        metadata={"haircut": haircut},
                    )
                )
            fiscal.update(
                {
                    "effective_revenue_ratio": revenue,
                    "effective_spending_ratio": spending,
                    "primary_balance_ratio": primary_balance,
                    "debt_ratio": new_debt,
                    "debt_service_ratio": max(0.0, nominal_rate * new_debt),
                    "restructuring_active": restructuring,
                    "active_model_form": model_form,
                }
            )
        return state, events
