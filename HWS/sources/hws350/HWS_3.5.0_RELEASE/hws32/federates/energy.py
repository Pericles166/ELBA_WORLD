from __future__ import annotations
from ..core import Federate
from .common import clip, normalize_shares
from ..state import iter_countries

class EnergyResourcesFederate(Federate):
    name="ENERGY_RESOURCES"; domain="energy"; cadence_months=3
    def step(self,state,rng,context):
        for _,c in iter_countries(state):
            e=c.setdefault("energy",{})
            mix=normalize_shares(e.get("mix",{"coal":.65,"oil":.12,"hydro":.08,"biomass":.15}))
            reserves=e.setdefault("reserves_index",{"coal":1.0,"oil":1.0})
            demand=max(.1,float(c.get("industry",{}).get("industrial_capacity",1.0))*(.7+.6*c.get("economy",{}).get("capacity_utilization",.8)))
            trade=clip(c.get("trade",{}).get("openness",.25)); infra=clip(c.get("infrastructure",{}).get("transport",.5))
            domestic=1.20*mix.get("coal",0)*clip(reserves.get("coal",1.0),0,2)+.80*mix.get("oil",0)*clip(reserves.get("oil",1.0),0,2)+.60*mix.get("hydro",0)+.40*mix.get("biomass",0)
            imports=.35*trade*infra
            availability=clip((domestic+imports)/max(.45,demand),.15,1.2)
            price_pressure=clip(max(0,1-availability))
            extraction=max(0,.0015*demand*(1-trade))
            reserves["coal"]=max(0,float(reserves.get("coal",1.0))-extraction*mix.get("coal",0)/4)
            reserves["oil"]=max(0,float(reserves.get("oil",1.0))-extraction*mix.get("oil",0)*1.5/4)
            electrification=clip(e.get("electrification",c.get("technology",{}).get("adoption",{}).get("electrification",.15)))
            e.update({"mix":mix,"availability":availability,"price_pressure":price_pressure,"demand_index":demand,"electrification":electrification})
        return state,[]
