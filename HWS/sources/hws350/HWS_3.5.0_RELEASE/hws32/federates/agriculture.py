from __future__ import annotations
from ..core import Federate
from .common import clip
from ..state import iter_countries

class AgricultureFederate(Federate):
    name="AGRICULTURE"; domain="agriculture"; cadence_months=1
    def step(self,state,rng,context):
        for name,c in iter_countries(state):
            a=c.setdefault("agriculture",{})
            harvest=max(.2,float(a.get("harvest_index",1.0)))
            stock=max(0,float(a.get("food_stock_months",3.0)))
            yield_i=max(.2,float(a.get("yield_index",1.0)))
            weather=float(a.get("weather_shock",0.0)) + rng.for_entity(name,"harvest").normal(0,.015)
            input_constraint=clip(a.get("input_constraint",.1))
            harvest=max(.3,min(1.7, .92*harvest + .08*(yield_i*(1-weather)*(1-.25*input_constraint))))
            self_suff=clip(a.get("food_self_sufficiency",.65))
            import_relief=clip(c.get("trade",{}).get("openness",.2))*.35
            monthly_balance=(harvest*self_suff + import_relief - 0.72)/3
            stock=max(0,min(12,stock+monthly_balance))
            stress=clip((2.5-stock)/2.5) if stock<2.5 else 0.0
            a.update({"harvest_index":harvest,"food_stock_months":stock,"food_stress":stress})
        return state,[]
