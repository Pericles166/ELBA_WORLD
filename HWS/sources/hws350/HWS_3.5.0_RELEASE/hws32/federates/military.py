from __future__ import annotations

from ..core import Federate, FederateContract
from ..parameters import parameter
from ..state import iter_countries
from .common import clip


class MilitaryFederate(Federate):
    name = "MILITARY"
    domain = "military"
    cadence_months = 1
    accelerate_on = ("war", "security_crisis")
    contract = FederateContract(
        reads=("structural.countries.*.diplomacy", "structural.countries.*.policy", "structural.world.conflicts"),
        writes=("structural.countries.*.military",),
    )

    def step(self, state, rng, context):
        for name, country in iter_countries(state):
            military = country["military"]
            threat = clip(country["diplomacy"].get("threat_mean", military.get("threat", 0.25)))
            conflict = clip(military.get("conflict_intensity", 0.0))
            deterrence = clip(country.get("policy", {}).get("deterrence", 0.0))
            conciliation = clip(country.get("policy", {}).get("conciliation", 0.0))
            target_mobilization = clip(0.06 + 0.38 * threat + 0.45 * conflict + 0.18 * deterrence - 0.12 * conciliation)
            mobilization = clip(military.get("mobilization", 0.15))
            mobilization += parameter(state, "military.mobilization_adjustment") * (
                target_mobilization - mobilization
            )
            population = float(country["demography"]["population"])
            target_personnel = population * (
                parameter(state, "military.peacetime_personnel_share")
                + parameter(state, "military.threat_personnel_response") * threat
                + 0.025 * conflict
            )
            personnel = max(0.0, float(military.get("personnel", target_personnel)))
            if not country["peace"].get("treaty_execution_active", False):
                personnel += parameter(state, "military.personnel_adjustment") * (
                    target_personnel - personnel
                )
            personnel = max(0.0, min(population, personnel))
            if personnel <= 1e-12:
                mobilization = 0.0
            readiness = clip(military.get("readiness", 0.65))
            exhaustion = clip(military.get("war_exhaustion", 0.05))
            readiness = clip(readiness + (0.025 * mobilization - 0.040 * exhaustion - 0.010 * conflict) / 12.0)
            exhaustion = clip(exhaustion + (0.10 * conflict - 0.035 * (1.0 - conflict)) / 12.0)
            military.update(
                {
                    "threat": threat,
                    "mobilization": mobilization,
                    "personnel": personnel,
                    "readiness": readiness,
                    "war_exhaustion": exhaustion,
                }
            )
        return state, []
