from __future__ import annotations
from ..core import Federate
from .common import clip
from ..state import iter_countries

class EducationFederate(Federate):
    name = "EDUCATION"; domain = "education"; cadence_months = 12
    def step(self, state, rng, context):
        for _, c in iter_countries(state):
            e = c.setdefault("education", {})
            f = c.get("fiscal", {})
            soc = c.get("social", {})
            literacy = clip(e.get("literacy", .65))
            schooling = clip(e.get("schooling_index", .45))
            spend = max(0.0, float(f.get("education_spending_ratio", .025)))
            capacity = clip(c.get("politics",{}).get("state_capacity", .6))
            urban = clip(soc.get("urbanization", .35))
            schooling += clip(0.10*spend/0.03 * capacity * (0.5+0.5*urban), 0, .08) * (1-schooling)
            literacy += 0.12 * schooling * (1-literacy)
            human = clip(0.55*literacy + 0.45*schooling)
            e.update({"schooling_index":clip(schooling),"literacy":clip(literacy),"human_capital":human})
        return state, []
