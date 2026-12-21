from __future__ import annotations

from ..core import Federate, FederateContract
from ..parameters import parameter
from ..state import iter_countries
from .common import clip, event


class PeaceImplementationFederate(Federate):
    name = "PEACE_IMPLEMENTATION"
    domain = "peace"
    cadence_months = 1
    accelerate_on = ("peace_implementation",)
    contract = FederateContract(
        reads=("structural.countries.*.peace", "structural.countries.*.military"),
        writes=("structural.countries.*.peace", "structural.countries.*.military.personnel"),
    )

    def step(self, state, rng, context):
        events = []
        for name, country in iter_countries(state):
            peace = country["peace"]
            peace["demobilized_last_month"] = 0.0
            if not peace.get("treaty_execution_active", False):
                peace["reconstruction_impulse"] = max(
                    0.0, 0.90 * float(peace.get("reconstruction_impulse", 0.0))
                )
                continue
            implementation_gap = clip(peace.get("implementation_gap", 0.0))
            demobilization_gap = clip(peace.get("demobilization_gap", 0.0))
            capacity = clip(country["politics"].get("state_capacity", 0.6))
            transport = clip(country["infrastructure"].get("transport", 0.5))
            pace = (
                parameter(state, "peace.execution_base")
                + parameter(state, "peace.execution_capacity") * capacity
                + parameter(state, "peace.execution_transport") * transport
            )
            implementation_gap = max(0.0, implementation_gap - pace)
            demobilization_gap = max(
                0.0,
                demobilization_gap
                - parameter(state, "peace.demobilization_pace") * (0.5 + 0.25 * capacity + 0.25 * transport),
            )

            military = country["military"]
            population = float(country["demography"]["population"])
            threat = clip(country["diplomacy"].get("threat_mean", 0.25))
            target_personnel = population * (
                parameter(state, "military.peacetime_personnel_share")
                + parameter(state, "military.threat_personnel_response") * threat
            )
            personnel = max(0.0, float(military.get("personnel", target_personnel)))
            capacity_limit = max(0.0, float(peace.get("demobilization_capacity_monthly", personnel)))
            desired_reduction = max(0.0, personnel - target_personnel)
            demobilized = min(desired_reduction, capacity_limit * (0.5 + 0.5 * transport))
            military["personnel"] = max(target_personnel, personnel - demobilized)

            complete = implementation_gap <= 1e-12 and demobilization_gap <= 1e-12
            peace.update(
                {
                    "implementation_gap": implementation_gap,
                    "demobilization_gap": demobilization_gap,
                    "demobilized_last_month": demobilized,
                    "reconstruction_impulse": clip(
                        0.45 * (1.0 - implementation_gap) + 0.25 * (1.0 - demobilization_gap)
                    )
                    if not complete
                    else 0.0,
                    "treaty_execution_active": not complete,
                    "execution_status": "complete" if complete else "active",
                }
            )
            if complete:
                events.append(
                    event(
                        context,
                        self.name,
                        name,
                        "treaty_execution_complete",
                        "All configured implementation and demobilization obligations closed.",
                        "legal_administrative_state_machine",
                        grade="C",
                        confidence="HC-C",
                    )
                )
        return state, events
