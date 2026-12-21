from __future__ import annotations
from ..core import Federate
from .common import clip
from ..state import iter_countries

class InfrastructureFederate(Federate):
    name = "INFRASTRUCTURE"; domain = "infrastructure"; cadence_months = 3
    def step(self, state, rng, context):
        for _, c in iter_countries(state):
            i = c.setdefault("infrastructure", {})
            f = c.get("fiscal", {})
            cap = clip(c.get("politics",{}).get("state_capacity",.6))
            invest = max(0.0, float(f.get("infrastructure_spending_ratio", .03)))
            damage = clip(i.get("damage",0.0))
            repair = min(damage, invest * cap * .9 / 4)
            i["damage"] = clip(damage-repair)
            for k in ("transport","electricity","telecom","water_sanitation"):
                x = clip(i.get(k,.4))
                dx = (invest * cap * .18 * (1-x) - .005*x) / 4
                i[k] = clip(x+dx)
            i["effective_index"] = sum(i.get(k,.4) for k in ("transport","electricity","telecom","water_sanitation"))/4 * (1-i["damage"])
        return state, []
