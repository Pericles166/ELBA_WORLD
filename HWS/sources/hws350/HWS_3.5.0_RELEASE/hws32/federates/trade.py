from __future__ import annotations
from ..core import Federate
from .common import clip

class TradeFederate(Federate):
    name = "TRADE"; domain = "trade"; cadence_months = 3
    def step(self, state, rng, context):
        s = state.get("structural",{})
        countries = s.get("countries",{})
        edges = s.get("world",{}).get("trade_edges",[])
        exports = {k:0.0 for k in countries}; imports = {k:0.0 for k in countries}; ledger={}
        for e in sorted(edges,key=lambda x:(str(x.get("a")),str(x.get("b")))):
            a,b=e.get("a"),e.get("b")
            if a not in countries or b not in countries: continue
            ca,cb=countries[a],countries[b]
            ga=float(ca.get("economy",{}).get("real_gdp",1)); gb=float(cb.get("economy",{}).get("real_gdp",1))
            da=max(1.0,float(e.get("distance",500)))
            rel=clip(e.get("relation",.7)); open_=clip(e.get("openness",.8))
            infra=(clip(ca.get("infrastructure",{}).get("transport",.5))*clip(cb.get("infrastructure",{}).get("transport",.5)))**.5
            base=float(e.get("scale",.01))*((ga*gb)**.5)*rel*open_*infra/((da/100)**.6)
            imbalance=max(-.15,min(.15,float(e.get("a_advantage",0))))
            ab=base*(1+imbalance); ba=base*(1-imbalance)
            exports[a]+=ab; imports[b]+=ab; exports[b]+=ba; imports[a]+=ba
            ledger[f"{a}->{b}"]={"exports":ab,"imports_counterparty":ab}
            ledger[f"{b}->{a}"]={"exports":ba,"imports_counterparty":ba}
        s.setdefault("world",{})["bilateral_trade"]=ledger
        for k,c in countries.items():
            t=c.setdefault("trade",{})
            g=max(1e-9,float(c.get("economy",{}).get("real_gdp",1)))
            structural=clip(t.get("structural_openness",t.get("openness",.25)),0,1)
            network=clip((exports[k]+imports[k])/max(1e-9,2*g),0,1)
            t.update({"exports":exports[k],"imports":imports[k],"trade_balance":exports[k]-imports[k],
                      "network_openness":network,"openness":max(structural,network)})
        return state, []
