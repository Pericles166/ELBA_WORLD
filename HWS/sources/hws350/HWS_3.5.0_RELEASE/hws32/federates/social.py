from __future__ import annotations
from ..core import Federate
from .common import clip
from ..state import iter_countries

class SocialFederate(Federate):
    name = "SOCIAL"; domain = "social"; cadence_months = 3
    accelerate_on = ("political_crisis",)
    def step(self, state, rng, context):
        for _, c in iter_countries(state):
            s=c.setdefault("social",{})
            eco=c.get("economy",{}); edu=c.get("education",{}); labor=c.get("labor",{})
            urban=clip(s.get("urbanization",.35)); inequality=clip(s.get("inequality",.42))
            union=clip(s.get("unionization",.12)); cohesion=clip(s.get("cohesion",.60))
            ind=float(eco.get("sector_shares",{}).get("industry",.35)); services=float(eco.get("sector_shares",{}).get("services",.35))
            urban_dx=(.008*(ind+services-.55)*(1-urban))/4
            urban=clip(urban+urban_dx)
            unemp=clip(eco.get("unemployment",.08)); inflation=max(0,float(eco.get("inflation",.02)))
            inequality=clip(inequality + (.012*unemp + .006*inflation - .006*clip(c.get("fiscal",{}).get("revenue_ratio",.15)))/4)
            union=clip(union + (.012*urban*(1-union) + .008*max(0,unemp-.06))/4)
            cohesion=clip(cohesion + (.012*float(c.get("politics",{}).get("legitimacy",.6)) - .018*inequality - .015*unemp)/4)
            s.update({"urbanization":urban,"urbanization_change_pressure":clip(abs(urban_dx)*12),"inequality":inequality,"unionization":union,"cohesion":cohesion})
        return state, []
