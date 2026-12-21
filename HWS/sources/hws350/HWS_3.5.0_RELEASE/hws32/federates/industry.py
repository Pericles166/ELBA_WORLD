from __future__ import annotations
from ..core import Federate
from .common import clip
from ..state import iter_countries

class IndustryFederate(Federate):
    name = "INDUSTRY"; domain = "industry"; cadence_months = 3
    def step(self, state, rng, context):
        for _, c in iter_countries(state):
            ind = c.setdefault("industry", {})
            eco = c.get("economy", {})
            tech = c.get("technology", {})
            infra = c.get("infrastructure", {})
            mil = c.get("military", {})
            capacity = max(.01, float(ind.get("industrial_capacity",1.0)))
            military_share = clip(ind.get("military_production_share", .15))
            peace_pressure = clip(c.get("peace",{}).get("conversion_pressure",0.0))
            conversion = min(military_share, (.03 + .10*peace_pressure)/4)
            military_share -= conversion
            civilian = clip(ind.get("civilian_conversion",0.0) + conversion)
            invest = max(0.0, float(eco.get("investment_rate",.16)))
            tech_factor = max(.5, float(tech.get("knowledge_stock",1.0))**0.15)
            infra_factor = max(.3, float(infra.get("effective_index",.5)))
            energy_factor = max(.2, min(1.1, float(c.get("energy",{}).get("availability",.8))))
            growth = (0.05*invest*tech_factor*infra_factor*energy_factor - .012)/4
            capacity *= max(.97, 1+growth)
            ind.update({"industrial_capacity":capacity,"military_production_share":military_share,"civilian_conversion":civilian})
        return state, []
