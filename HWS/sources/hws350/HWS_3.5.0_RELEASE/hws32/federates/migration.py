from __future__ import annotations
from ..core import Federate
from .common import clip

class MigrationFederate(Federate):
    name = "MIGRATION"; domain = "demography"; cadence_months = 3
    def step(self, state, rng, context):
        s = state.get("structural", {})
        countries = s.get("countries", {})
        edges = s.get("world", {}).get("migration_edges", [])
        if not edges: return state, []
        deltas = {k: 0.0 for k in countries}
        flows = []
        scale = float(s.get("world", {}).get("migration_scale", 0.0005))
        for e in sorted(edges,key=lambda x:(str(x.get("from")),str(x.get("to")))):
            a,b = e.get("from"), e.get("to")
            if a not in countries or b not in countries: continue
            ca, cb = countries[a], countries[b]
            pa = float(ca.get("demography",{}).get("population",0))
            if pa <= 0: continue
            wa = float(ca.get("labor",{}).get("real_wage_index",1.0))
            wb = float(cb.get("labor",{}).get("real_wage_index",1.0))
            ua = float(ca.get("economy",{}).get("unemployment",.08))
            ub = float(cb.get("economy",{}).get("unemployment",.08))
            opportunity = max(0.0, (wb*(1-ub)) / max(1e-6, wa*(1-ua)) - 1.0)
            distance = max(1.0, float(e.get("distance",500.0)))
            openness = clip(e.get("openness",1.0))
            flow = min(0.002*pa, scale * pa * opportunity * openness / ((distance/100.0)**0.7))
            if flow > 0:
                deltas[a] -= flow; deltas[b] += flow; flows.append((a,b,flow))
        for k, delta in deltas.items():
            if abs(delta) < 1e-12: continue
            d = countries[k].setdefault("demography", {})
            cohorts = d.get("age_cohorts", {})
            if cohorts:
                cohorts["0-14"] = max(0.0, cohorts.get("0-14",0)+0.18*delta)
                cohorts["15-64"] = max(0.0, cohorts.get("15-64",0)+0.77*delta)
                cohorts["65+"] = max(0.0, cohorts.get("65+",0)+0.05*delta)
                d["population"] = sum(cohorts.values())
            else:
                d["population"] = max(0.0, float(d.get("population",0))+delta)
        s.setdefault("world", {})["migration_flows_last_tick"] = [{"from":a,"to":b,"persons":f} for a,b,f in flows]
        return state, []
