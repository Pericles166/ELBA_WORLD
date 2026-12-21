from __future__ import annotations

from ..core import Federate, FederateContract
from ..parameters import parameter
from .common import clip, event


def _actor(state: dict, country: str, role: str) -> dict:
    return state.get("actors", {}).get(f"{country}::{role}", {})


class ConflictFederate(Federate):
    name = "CONFLICT"
    domain = "conflict"
    cadence_months = 1
    accelerate_on = ("security_crisis", "war")
    contract = FederateContract(
        reads=("actors", "structural.world.diplomatic_edges", "structural.countries.*.military"),
        writes=("structural.world.conflicts", "structural.countries.*.military.conflict_intensity"),
        stochastic_entities="bilateral_edge",
    )

    def step(self, state, rng, context):
        world = state["structural"]["world"]
        countries = state["structural"]["countries"]
        conflicts = world.setdefault("conflicts", {})
        events = []
        month = int(context.get("month_index", 0))
        for edge in sorted(world.get("diplomatic_edges", []), key=lambda e: tuple(sorted((str(e.get("a")), str(e.get("b")))))):
            a, b = edge.get("a"), edge.get("b")
            if a not in countries or b not in countries:
                continue
            conflict_id = "::".join(sorted((a, b)))
            record = conflicts.setdefault(
                conflict_id,
                {
                    "conflict_id": conflict_id,
                    "participants": sorted((a, b)),
                    "status": "latent",
                    "intensity": 0.0,
                    "status_since_month": month,
                    "history": [],
                },
            )
            status = record.get("status", "latent")
            trust = clip(edge.get("trust", 0.5))
            threat = clip(edge.get("threat", 0.3))
            dispute = clip(edge.get("territorial_dispute", 0.0))
            gov_a, gov_b = _actor(state, a, "government"), _actor(state, b, "government")
            mil_a, mil_b = _actor(state, a, "military"), _actor(state, b, "military")
            hostile = sum(
                1.0
                for actor, target in ((gov_a, b), (gov_b, a), (mil_a, b), (mil_b, a))
                if actor.get("current_action", {}).get("type") in ("deter", "arm")
                and actor.get("current_action", {}).get("target") == target
            ) / 4.0
            conciliatory = sum(
                1.0
                for actor, target in ((gov_a, b), (gov_b, a), (mil_a, b), (mil_b, a))
                if actor.get("current_action", {}).get("type") in ("conciliate", "deescalate")
                and actor.get("current_action", {}).get("target") == target
            ) / 4.0
            risk = max(float(gov_a.get("risk_tolerance", 0.5)), float(gov_b.get("risk_tolerance", 0.5)))
            shock = float(
                rng.for_edge(a, b, "escalation").normal(0.0, parameter(state, "conflict.monthly_shock_sd"))
            )
            model_form = state.get("epistemic", {}).get("model_forms", {}).get(
                "conflict", "misperception_escalation"
            )
            if model_form == "misperception_escalation":
                tension_raw = 0.32 * threat + 0.22 * (1.0 - trust) + 0.18 * dispute + 0.18 * hostile + 0.10 * risk - 0.18 * conciliatory
            elif model_form == "rational_deterrence":
                readiness = min(
                    clip(countries[a]["military"].get("readiness", 0.5)),
                    clip(countries[b]["military"].get("readiness", 0.5)),
                )
                tension_raw = 0.28 * threat + 0.28 * dispute + 0.16 * hostile + 0.10 * (1.0 - trust) - 0.16 * readiness - 0.20 * conciliatory
            elif model_form == "power_transition":
                power_a = float(countries[a]["economy"].get("real_gdp", 1.0)) * (0.5 + clip(countries[a]["military"].get("readiness", 0.5)))
                power_b = float(countries[b]["economy"].get("real_gdp", 1.0)) * (0.5 + clip(countries[b]["military"].get("readiness", 0.5)))
                parity = min(power_a, power_b) / max(1e-9, max(power_a, power_b))
                tension_raw = 0.26 * threat + 0.22 * dispute + 0.20 * parity + 0.16 * hostile + 0.08 * risk - 0.16 * conciliatory
            else:
                raise ValueError(f"unsupported conflict model form: {model_form}")
            tension = clip(tension_raw + shock)
            old_status = status
            if status in ("latent", "settled") and tension >= parameter(state, "conflict.crisis_threshold"):
                status = "crisis"
            elif status == "crisis":
                if tension >= parameter(state, "conflict.war_threshold") and hostile >= 0.25:
                    status = "war"
                    record["intensity"] = max(0.20, tension)
                elif tension <= parameter(state, "conflict.deescalation_threshold"):
                    status = "settled"
                    record["intensity"] = 0.0
            elif status == "war":
                exhaustion = 0.5 * (
                    clip(countries[a]["military"].get("war_exhaustion", 0.0))
                    + clip(countries[b]["military"].get("war_exhaustion", 0.0))
                )
                record["intensity"] = clip(0.90 * float(record.get("intensity", 0.2)) + 0.10 * tension, 0.05, 1.0)
                if exhaustion >= parameter(state, "conflict.termination_exhaustion") or conciliatory >= 0.50:
                    status = "armistice"
                    record["intensity"] = max(0.0, 0.35 * float(record["intensity"]))
            elif status == "armistice":
                if month - int(record.get("status_since_month", month)) >= 6:
                    status = "settled" if tension < parameter(state, "conflict.crisis_threshold") else "crisis"
                    if status == "settled":
                        record["intensity"] = 0.0
            if status != old_status:
                record["status"] = status
                record["status_since_month"] = month
                record.setdefault("history", []).append(
                    {"month_index": month, "from": old_status, "to": status, "tension": tension}
                )
                events.append(
                    event(
                        context,
                        self.name,
                        conflict_id,
                        f"conflict_{status}",
                        f"Bilateral conflict state changed from {old_status} to {status}.",
                        "actor_perception_escalation_state_machine",
                        grade="M",
                        confidence="HC-D",
                        metadata={"tension": tension},
                    )
                )
            record["tension"] = tension
            record["active_model_form"] = model_form

        # Derive country conflict intensity from the active conflict ledger.
        intensities = {name: 0.0 for name in countries}
        for record in conflicts.values():
            status = record.get("status")
            intensity = float(record.get("intensity", 0.0)) if status in ("war", "armistice") else 0.0
            for participant in record.get("participants", []):
                if participant in intensities:
                    intensities[participant] = max(intensities[participant], intensity)
        for name, intensity in intensities.items():
            countries[name]["military"]["conflict_intensity"] = clip(intensity)
        return state, events
