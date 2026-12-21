from __future__ import annotations
from ..core import Federate
from .common import clip
from ..state import iter_countries

class LaborFederate(Federate):
    name = "LABOR"; domain = "labor"; cadence_months = 1
    accelerate_on = ("peace_implementation","political_crisis")
    def step(self, state, rng, context):
        for _, c in iter_countries(state):
            l = c.setdefault("labor", {})
            d = c.get("demography", {})
            working = float(d.get("age_cohorts",{}).get("15-64", .63*d.get("population",0)))
            participation = clip(l.get("participation_rate",.72),.3,.95)
            lf = working*participation
            u = clip(c.get("economy",{}).get("unemployment",.08))
            wage = max(.05,float(l.get("real_wage_index",1.0)))
            productivity = max(.1,float(c.get("economy",{}).get("tfp",1.0)))
            inflation = float(c.get("economy",{}).get("inflation",.02))
            union = clip(c.get("social",{}).get("unionization",l.get("unionization",.12)))
            bargaining = .018 + .025*union - .05*u
            wage *= max(.96, 1 + (bargaining + .012*(productivity-1) - .20*max(0,inflation-.08))/12)
            demob = max(0.0,float(c.get("peace",{}).get("demobilized_last_month",0.0)))
            l.update({"labor_force":lf,"employed":lf*(1-u),"real_wage_index":wage,
                      "demobilization_inflow":demob,"demobilization_inflow_rate":demob/max(1.0,lf),
                      "veteran_reintegration_pressure":clip(demob/max(1.0,.02*lf))})
        return state, []
