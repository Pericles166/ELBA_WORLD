from __future__ import annotations
from ..core import Federate
from .common import clip, event
from ..state import iter_countries

class HealthFederate(Federate):
    name="HEALTH"; domain="health"; cadence_months=1
    accelerate_on=("epidemic",)
    def step(self,state,rng,context):
        events=[]
        for name,c in iter_countries(state):
            h=c.setdefault("health",{})
            S=clip(h.get("susceptible_share",.99)); I=clip(h.get("infectious_share",0.0)); R=clip(h.get("recovered_share",1-S-I))
            beta=max(0,float(h.get("transmission_rate_monthly",.0))); gamma=clip(h.get("recovery_rate_monthly",.65),0,1)
            mobility=clip(c.get("trade",{}).get("openness",.2)); urban=clip(c.get("social",{}).get("urbanization",.35)); capacity=clip(h.get("health_capacity",.45))
            model_form=state.get("epistemic",{}).get("model_forms",{}).get("health","sir_capacity_feedback")
            imported=max(0,float(h.get("imported_force",0.0)))*(0.3+mobility)
            if model_form=="sir_capacity_feedback":
                gamma*=.65+.35*capacity
            elif model_form=="network_import_pressure":
                imported*=1+1.5*mobility
            elif model_form!="sir_mass_action":
                raise ValueError(f"unsupported health model form: {model_form}")
            level=context.get("resolution",{}).get("health","macro")
            substeps=4 if level=="micro" else (2 if level=="meso" else 1)
            for _ in range(substeps):
                b=beta/substeps; g=1-(1-gamma)**(1/substeps)
                new=min(S, b*S*I*(.7+.6*urban) + imported/substeps)
                recover=min(I, g*I)
                S=clip(S-new); I=clip(I+new-recover); R=clip(R+recover)
            stress=clip(I/max(.002,.015*max(.2,capacity)))
            cfr=max(0.0,min(.5,float(h.get("case_fatality_ratio",.01))))
            excess=min(.25, I*cfr*max(.1,gamma)*12)
            h.update({"susceptible_share":S,"infectious_share":I,"recovered_share":R,"system_stress":stress,"excess_death_rate_annualized":excess,"active_model_form":model_form})
            if I>.01 and not h.get("major_wave_recorded",False):
                h["major_wave_recorded"]=True
                events.append(event(context,self.name,name,"epidemic_wave","Sustained epidemic wave crossed the configured prevalence threshold.","Kermack-McKendrick/SIR-family",grade="M",confidence="HC-D",metadata={"infectious_share":I}))
        return state,events
