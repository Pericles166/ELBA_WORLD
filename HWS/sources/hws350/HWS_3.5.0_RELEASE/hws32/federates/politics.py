from __future__ import annotations

from ..core import Federate, FederateContract
from ..parameters import parameter
from ..state import iter_countries
from .common import clip, event


class PoliticsFederate(Federate):
    name = "POLITICS"
    domain = "politics"
    cadence_months = 1
    accelerate_on = ("political_crisis",)
    contract = FederateContract(
        reads=("structural.countries.*.economy", "structural.countries.*.policy"),
        writes=("structural.countries.*.politics",),
    )

    def step(self, state, rng, context):
        events = []
        month = int(context.get("month_index", 0))
        for name, country in iter_countries(state):
            politics = country["politics"]
            economy = country["economy"]
            fiscal = country["fiscal"]
            policy = country.get("policy", {})
            legitimacy = clip(politics.get("legitimacy", 0.65))
            capacity = clip(politics.get("state_capacity", 0.65))
            grievance = clip(politics.get("mass_grievance", 0.25))
            elite = clip(politics.get("elite_competition", 0.25))
            mass = clip(politics.get("mass_mobilization", 0.12))
            unemployment = clip(economy.get("unemployment", 0.08))
            inflation = max(0.0, float(economy.get("inflation", 0.025)))
            growth = max(-0.8, min(1.5, float(economy.get("real_growth_annualized", 0.0))))
            debt_service = max(0.0, float(fiscal.get("debt_service_ratio", 0.0)))
            inequality = clip(country["social"].get("inequality", 0.42))
            reform = clip(policy.get("reform_effort", 0.0))
            repression = clip(policy.get("repression", 0.0))
            opposition = clip(policy.get("opposition_pressure", 0.0))

            grievance_target = clip(
                0.10
                + 0.55 * unemployment
                + 0.20 * max(0.0, inflation - 0.05)
                + 0.20 * inequality
                + 0.18 * debt_service
                - 0.12 * max(0.0, growth)
                - 0.18 * reform
                + 0.12 * repression
            )
            grievance = clip(0.91 * grievance + 0.09 * grievance_target)
            elite_target = clip(0.12 + 0.35 * debt_service + 0.22 * (1.0 - capacity) + 0.18 * opposition)
            elite = clip(0.95 * elite + 0.05 * elite_target)
            mass_target = clip(0.10 + 0.55 * grievance + 0.25 * opposition - 0.20 * repression)
            mass = clip(0.88 * mass + 0.12 * mass_target)

            performance = 0.05 * growth - 0.04 * unemployment - 0.025 * max(0.0, inflation - 0.04)
            political_effect = 0.025 * reform - 0.020 * repression - 0.020 * mass
            legitimacy = clip(legitimacy + (performance + political_effect) / 12.0)
            capacity = clip(capacity + (0.010 * float(fiscal.get("effective_revenue_ratio", fiscal.get("revenue_ratio", 0.18))) - 0.018 * mass - 0.012 * debt_service) / 12.0)
            structural_crisis = clip(
                0.28 * grievance
                + 0.22 * elite
                + 0.20 * mass
                + 0.17 * (1.0 - legitimacy)
                + 0.13 * (1.0 - capacity)
            )
            performance_crisis = clip(
                0.30 * unemployment
                + 0.18 * max(0.0, inflation - 0.05)
                + 0.18 * min(1.0, debt_service * 4.0)
                + 0.20 * (1.0 - legitimacy)
                + 0.14 * (1.0 - capacity)
            )
            model_form = state.get("epistemic", {}).get("model_forms", {}).get(
                "politics", "hybrid_legitimacy_pressure"
            )
            if model_form == "structural_pressure":
                crisis_score = structural_crisis
            elif model_form == "performance_legitimacy":
                crisis_score = performance_crisis
            elif model_form == "hybrid_legitimacy_pressure":
                crisis_score = 0.60 * structural_crisis + 0.40 * performance_crisis
            else:
                raise ValueError(f"unsupported politics model form: {model_form}")
            cooldown = max(0, int(politics.get("transition_cooldown_remaining", 0)) - 1)
            status = politics.get("government_status", "stable")
            if status == "stable" and cooldown == 0 and crisis_score >= parameter(state, "politics.crisis_threshold"):
                status = "crisis"
                politics["active_crisis"] = {
                    "crisis_id": f"{name}-POL-{month:06d}",
                    "started_month": month,
                    "peak_score": crisis_score,
                    "status": "active",
                }
                events.append(
                    event(
                        context,
                        self.name,
                        name,
                        "political_crisis_entered",
                        "Political pressure crossed the crisis-state threshold.",
                        "endogenous_political_state_machine",
                        grade="M",
                        confidence="HC-D",
                        metadata={"crisis_score": crisis_score},
                    )
                )
            elif status == "crisis":
                active = politics.setdefault("active_crisis", {"started_month": month, "status": "active"})
                active["peak_score"] = max(float(active.get("peak_score", 0.0)), crisis_score)
            politics.update(
                {
                    "legitimacy": legitimacy,
                    "state_capacity": capacity,
                    "mass_grievance": grievance,
                    "elite_competition": elite,
                    "mass_mobilization": mass,
                    "crisis_score": crisis_score,
                    "government_status": status,
                    "transition_cooldown_remaining": cooldown,
                    "active_model_form": model_form,
                }
            )
        return state, events
