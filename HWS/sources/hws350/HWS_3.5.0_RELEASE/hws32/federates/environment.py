from __future__ import annotations
from ..core import Federate
from .common import clip
from ..state import iter_countries

class EnvironmentFederate(Federate):
    name="ENVIRONMENT"; domain="environment"; cadence_months=1
    def step(self,state,rng,context):
        world=state.get("structural",{}).setdefault("world",{})
        climate=world.setdefault("climate",{})
        phi=float(climate.get("weather_persistence",.72)); sigma=float(climate.get("weather_sigma",.06))
        for name,c in iter_countries(state):
            env=c.setdefault("environment",{})
            prev=float(env.get("weather_anomaly",0.0)); shock=phi*prev+rng.for_entity(name,"weather").normal(0,sigma)
            env["weather_anomaly"]=shock
            # Positive anomaly means adverse agricultural weather in this reduced representation.
            c.setdefault("agriculture",{})["weather_shock"]=max(-.25,min(.45,shock))
        return state,[]
