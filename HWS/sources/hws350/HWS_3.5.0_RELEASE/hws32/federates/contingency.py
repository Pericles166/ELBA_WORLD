from __future__ import annotations
from ..core import Federate
from .common import event
from ..state import iter_countries

class ContingencyFederate(Federate):
    name="CONTINGENCY"; domain="contingency"; cadence_months=1
    def step(self,state,rng,context):
        events=[]
        world=state.get("structural",{}).get("world",{})
        catalog=world.get("contingencies",[])
        countries=state.get("structural",{}).get("countries",{})
        for index,spec in enumerate(sorted(catalog,key=lambda x:str(x.get("id",x.get("description",""))))):
            spec_id=str(spec.get("id",f"contingency-{index}"))
            if rng.for_entity(spec_id,"hazard").random() >= float(spec.get("monthly_hazard",0)): continue
            actor=spec.get("actor")
            if actor not in countries: continue
            path=spec.get("path")
            delta=float(spec.get("delta",0))
            cur=countries[actor]
            toks=path.split('.') if path else []
            if toks:
                obj=cur
                for t in toks[:-1]: obj=obj.setdefault(t,{})
                obj[toks[-1]]=float(obj.get(toks[-1],0))+delta
            events.append(event(context,self.name,actor,spec.get("category","contingency"),spec.get("description","Configured exogenous contingency occurred."),"exogenous_contingency",grade=spec.get("evidence_grade","D"),confidence="HC-D",delta={path:delta} if path else {}))
        return state,events
