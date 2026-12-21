from __future__ import annotations
from ..core import Federate
from .common import clip

class InternationalOrderFederate(Federate):
    name="INTERNATIONAL_ORDER"; domain="international_order"; cadence_months=3
    accelerate_on=("war","peace_implementation")
    def step(self,state,rng,context):
        s=state.get("structural",{}); countries=s.get("countries",{}); world=s.setdefault("world",{})
        if not countries:return state,[]
        gdps=[max(0,float(countries[name].get("economy",{}).get("real_gdp",0))) for name in sorted(countries)]; total=sum(gdps) or 1
        shares=[g/total for g in gdps]; concentration=sum(x*x for x in shares)
        dip=world.get("diplomatic_edges",[]); treaty_edges=sum(1 for e in dip if e.get("treaty",False)); disputes=sum(float(e.get("territorial_dispute",0)) for e in dip)
        threats=[float(countries[name].get("diplomacy",{}).get("threat_mean",.25)) for name in sorted(countries)]
        institution_density=treaty_edges/max(1,len(dip))
        systemic_stress=clip(.35*(sum(threats)/len(threats))+.30*min(1,disputes/max(1,len(dip)))+.20*concentration+.15*(1-institution_density))
        world["international_order"]={"power_concentration_hhi":concentration,"institution_density":institution_density,"systemic_security_stress":systemic_stress}
        return state,[]
