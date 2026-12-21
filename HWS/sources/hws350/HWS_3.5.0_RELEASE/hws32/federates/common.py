from __future__ import annotations
import math
from ..state import iter_countries

def clip(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, float(x)))

def safe_div(a, b, default=0.0):
    return default if abs(float(b)) < 1e-12 else float(a)/float(b)

def normalize_shares(d: dict[str, float]) -> dict[str, float]:
    d = {k: max(0.0, float(v)) for k,v in d.items()}
    s = sum(d.values())
    if s <= 0:
        n = len(d) or 1
        return {k: 1/n for k in d}
    return {k: v/s for k,v in d.items()}

def event(context, federate, actor, category, description, mechanism, grade="C", confidence="HC-C", delta=None, metadata=None):
    m = int(context.get("month_index", 0))
    return {
        "event_id": f"HWS32-{federate}-{m:05d}-{actor}-{category}",
        "time_index_month": m,
        "category": category,
        "actor": actor,
        "description": description,
        "mechanism": mechanism,
        "evidence_grade": grade,
        "historical_confidence": confidence,
        "delta": delta or {},
        "metadata": metadata or {},
    }

def epistemic_multiplier(state,key,default=1.0):
    try:return float(state.get('epistemic',{}).get('parameter_draw',{}).get(key,default))
    except Exception:return float(default)
