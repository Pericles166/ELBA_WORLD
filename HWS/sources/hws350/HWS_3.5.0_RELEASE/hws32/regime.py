from __future__ import annotations
import math
from .state import iter_countries

def _clip(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, float(x)))

def _sigmoid(x):
    return 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, x))))

class RegimeDetector:
    """Soft, overlapping historical-process detector.

    Scores are diagnostic/dispatch signals, not narrative labels and never force events.
    """
    names = (
        "war", "security_crisis", "peace_implementation", "reconstruction", "normal_growth",
        "structural_transition", "political_crisis", "financial_crisis", "epidemic"
    )

    def detect_country(self, c: dict, world: dict | None = None) -> dict[str, float]:
        mil = c.get("military", {})
        pol = c.get("politics", {})
        eco = c.get("economy", {})
        fin = c.get("finance", {})
        health = c.get("health", {})
        infra = c.get("infrastructure", {})
        tech = c.get("technology", {})
        labor = c.get("labor", {})
        peace = c.get("peace", {})
        social = c.get("social", {})

        conflict = _clip(mil.get("conflict_intensity", 0.0))
        mobil = _clip(mil.get("mobilization", 0.0))
        threat = _clip(mil.get("threat", 0.0))
        war = _clip(0.70 * conflict + 0.20 * mobil + 0.10 * threat)
        security = _clip((1.0-conflict)*(0.55*threat+0.45*mobil))

        implementation_gap = _clip(peace.get("implementation_gap", 0.0))
        demob_gap = _clip(peace.get("demobilization_gap", max(0.0, mobil - 0.15)))
        treaty_active = 1.0 if peace.get("treaty_execution_active", False) else 0.0
        peace_impl = _clip(treaty_active * (0.65 * implementation_gap + 0.35 * demob_gap))

        damage = _clip(infra.get("damage", 0.0))
        output_gap = _clip(max(0.0, -eco.get("output_gap", 0.0)))
        veteran_pressure = _clip(labor.get("veteran_reintegration_pressure", 0.0))
        reconstruction = _clip(0.45 * damage + 0.35 * output_gap + 0.20 * veteran_pressure)

        tech_change = _clip(tech.get("transition_pressure", 0.0))
        sector_shift = _clip(eco.get("sector_shift_rate", 0.0))
        urban_shift = _clip(social.get("urbanization_change_pressure", 0.0))
        structural = _clip(0.45 * tech_change + 0.35 * sector_shift + 0.20 * urban_shift)

        legitimacy = _clip(pol.get("legitimacy", 0.65))
        state_capacity = _clip(pol.get("state_capacity", 0.65))
        grievance = _clip(pol.get("mass_grievance", 0.25))
        elite_comp = _clip(pol.get("elite_competition", 0.25))
        mobilization = _clip(pol.get("mass_mobilization", 0.15))
        political = _clip(0.30 * grievance + 0.22 * elite_comp + 0.20 * mobilization + 0.18 * (1-legitimacy) + 0.10 * (1-state_capacity))

        bank_stress = _clip(fin.get("stress", 0.1))
        credit_contraction = _clip(max(0.0, -fin.get("credit_growth", 0.0)) * 5.0)
        debt_stress = _clip(max(0.0, c.get("fiscal", {}).get("debt_service_ratio", 0.05) - 0.10) * 5.0)
        financial = _clip(0.55 * bank_stress + 0.25 * credit_contraction + 0.20 * debt_stress)

        infected = _clip(health.get("infectious_share", 0.0) * 20.0)
        health_stress = _clip(health.get("system_stress", 0.0))
        epidemic = _clip(0.65 * infected + 0.35 * health_stress)

        instability = max(war, security, peace_impl, reconstruction, structural, political, financial, epidemic)
        normal = _clip((1.0 - instability) * _clip(eco.get("capacity_utilization", 0.8)))

        return {
            "war": war,
            "security_crisis": security,
            "peace_implementation": peace_impl,
            "reconstruction": reconstruction,
            "normal_growth": normal,
            "structural_transition": structural,
            "political_crisis": political,
            "financial_crisis": financial,
            "epidemic": epidemic,
        }

    def detect(self, state: dict) -> dict[str, dict[str, float]]:
        world = state.get("structural", {}).get("world", {})
        return {name: self.detect_country(c, world) for name, c in iter_countries(state)}
