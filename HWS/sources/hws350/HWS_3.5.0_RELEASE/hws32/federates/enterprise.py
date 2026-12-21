from __future__ import annotations
from ..core import Federate
from .common import clip
from ..state import iter_countries

class EnterpriseMesoFederate(Federate):
    """Optional heterogeneous-firm cohort model. Activates only where enterprise.sectors exists."""
    name="ENTERPRISE_MESO"; domain="enterprise"; cadence_months=3
    def step(self,state,rng,context):
        for country_name,c in iter_countries(state):
            ent=c.get("enterprise",{}); sectors=ent.get("sectors")
            if not isinstance(sectors,dict):continue
            finance=clip(c.get("finance",{}).get("stress",.1)); demand=max(.5,1+float(c.get("economy",{}).get("output_gap",0)))
            for sector_name in sorted(sectors):
                sec=sectors[sector_name]
                cohorts=sec.get("cohorts",[])
                total_share=sum(max(0,float(x.get("share",0))) for x in cohorts) or 1
                for firm_index,firm in enumerate(cohorts):
                    share=max(0,float(firm.get("share",0)))/total_share; prod=max(.1,float(firm.get("productivity",1.0))); cash=max(0,float(firm.get("cash",.1)))
                    firm_id=str(firm.get("id",firm_index)); firm_rng=rng.for_entity(f"{country_name}:{sector_name}:{firm_id}","innovation")
                    rd=clip(firm.get("rd_rate",.01),0,.20); innovation=max(0,firm_rng.normal(.02*rd*c.get("education",{}).get("human_capital",.5),.003))
                    prod*=1+innovation
                    profit=(demand*prod-1)*.03-.04*finance
                    cash=max(0,cash+profit/4)
                    exit_hazard=clip(.02*finance+.05*max(0,-profit)+.02*(cash<.02),0,.15)
                    firm.update({"share":share*(1-exit_hazard),"productivity":prod,"cash":cash})
                ssum=sum(x["share"] for x in cohorts) or 1
                for firm in cohorts:firm["share"]/=ssum
        return state,[]
