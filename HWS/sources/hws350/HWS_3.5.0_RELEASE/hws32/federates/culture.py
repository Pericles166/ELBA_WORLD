from __future__ import annotations
from ..core import Federate
from .common import clip
from ..state import iter_countries

class CultureInformationFederate(Federate):
    name="CULTURE_INFO"; domain="culture"; cadence_months=3
    accelerate_on=("political_crisis",)
    def step(self,state,rng,context):
        world=state.get("structural",{}).get("world",{})
        catalog=world.get("idea_catalog",{})
        for _,c in iter_countries(state):
            ci=c.setdefault("culture",{})
            adoption=ci.setdefault("idea_adoption",{})
            media=clip(ci.get("media_reach",.35)); literacy=clip(c.get("education",{}).get("literacy",.6)); urban=clip(c.get("social",{}).get("urbanization",.35))
            for idea,spec in catalog.items():
                x=clip(adoption.get(idea,spec.get("initial",0.0)))
                threshold=clip(spec.get("threshold",.18)); exo=max(0,float(spec.get("external_influence",.01)))
                reinforcement=clip(media*literacy*(.5+.5*urban))
                pressure=exo + float(spec.get("peer_strength",.12))*max(0,x-threshold)*reinforcement
                dx=pressure*(1-x)/4
                adoption[idea]=clip(x+dx)
            ci["media_reach"]=clip(media + .006*c.get("infrastructure",{}).get("telecom",.4)/4)
        return state,[]
