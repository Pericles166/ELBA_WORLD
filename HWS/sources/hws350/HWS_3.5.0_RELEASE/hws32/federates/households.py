from __future__ import annotations
from ..core import Federate
from .common import clip
from ..state import iter_countries

class HouseholdDistributionFederate(Federate):
    """Optional distributional household layer using income-group shares."""
    name="HOUSEHOLDS"; domain="households"; cadence_months=3
    def step(self,state,rng,context):
        for _,c in iter_countries(state):
            h=c.get("households",{}); groups=h.get("income_groups")
            if not isinstance(groups,list) or not groups:continue
            inflation=float(c.get("economy",{}).get("inflation",.02)); wage=float(c.get("labor",{}).get("real_wage_index",1.0)); u=clip(c.get("economy",{}).get("unemployment",.08))
            total_cons=0; total_save=0
            for g in groups:
                income=max(0,float(g.get("income",1.0)))*(1+.01*(wage-1)-.03*u)/4+max(0,float(g.get("income",1.0)))*.75
                mpc=clip(g.get("mpc",.85),.3,1.0); real=income/max(.5,1+inflation)
                cons=real*mpc; save=max(0,real-cons)
                g.update({"income":income,"consumption":cons,"savings":save}); total_cons+=cons; total_save+=save
            h["aggregate_consumption_index"]=total_cons; h["aggregate_savings_index"]=total_save
        return state,[]
