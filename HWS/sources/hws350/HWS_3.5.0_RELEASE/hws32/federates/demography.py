from __future__ import annotations
from ..core import Federate
from .common import clip
from ..state import iter_countries

class DemographyFederate(Federate):
    name = "DEMOGRAPHY"; domain = "demography"; cadence_months = 1
    def step(self, state, rng, context):
        for name, c in iter_countries(state):
            d = c.setdefault("demography", {})
            pop = float(d.get("population", 0.0))
            if pop <= 0: continue
            cohorts = d.setdefault("age_cohorts", {"0-14": .30*pop, "15-64": .63*pop, "65+": .07*pop})
            br = max(0.0, float(d.get("birth_rate", 0.025)))
            dr = max(0.0, float(d.get("death_rate", 0.016))) + max(0.0, float(c.get("health",{}).get("excess_death_rate_annualized",0.0)))
            model_form=state.get("epistemic",{}).get("model_forms",{}).get("demography","cohort_component")
            if model_form=="demographic_transition":
                human=clip(c.get("education",{}).get("human_capital",.55)); urban=clip(c.get("social",{}).get("urbanization",.35))
                br*=max(.35,1-.38*human-.22*urban); dr*=max(.45,1-.25*human)
            elif model_form=="shock_sensitive_cohort":
                dr+=.5*max(0.0,float(c.get("health",{}).get("excess_death_rate_annualized",0.0)))
            elif model_form!="cohort_component":
                raise ValueError(f"unsupported demography model form: {model_form}")
            nmr = float(d.get("net_migration_rate", 0.0))
            births = pop * br / 12.0
            deaths = pop * dr / 12.0
            netmig = pop * nmr / 12.0
            # Coarse cohort component: age transitions plus age-weighted mortality.
            c0, c1, c2 = map(float, (cohorts.get("0-14",0), cohorts.get("15-64",0), cohorts.get("65+",0)))
            a01 = c0 / (15*12)
            a12 = c1 / (50*12)
            weights = [0.25, 0.55, 2.8]
            denom = weights[0]*c0 + weights[1]*c1 + weights[2]*c2
            death_parts = [0,0,0] if denom <= 0 else [deaths*weights[0]*c0/denom, deaths*weights[1]*c1/denom, deaths*weights[2]*c2/denom]
            # net migration concentrated in working ages unless overridden by migration federate.
            cohorts["0-14"] = max(0.0, c0 + births - a01 - death_parts[0] + 0.18*netmig)
            cohorts["15-64"] = max(0.0, c1 + a01 - a12 - death_parts[1] + 0.77*netmig)
            cohorts["65+"] = max(0.0, c2 + a12 - death_parts[2] + 0.05*netmig)
            d["population"] = sum(cohorts.values())
            d["births_last_month"] = births
            d["deaths_last_month"] = deaths
            d["natural_increase_last_month"] = births - deaths
            d["active_model_form"] = model_form
        return state, []
