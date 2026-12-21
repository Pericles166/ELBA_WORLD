from __future__ import annotations
from collections import defaultdict
import numpy as np


def summarize_contributions(contribution_log, path_prefix: str=""):
    out=defaultdict(float)
    for row in contribution_log:
        for path,delta in row.get("delta",{}).items():
            if not path_prefix or path.startswith(path_prefix): out[row["federate"]]+=float(delta)
    return dict(sorted(out.items(),key=lambda kv:abs(kv[1]),reverse=True))


def permutation_shapley(value_fn, mechanisms, permutations:int=200, seed:int=0):
    """Approximate mechanism contribution; intended for explanation, not causal identification."""
    rng=np.random.default_rng(seed); mechs=list(mechanisms); phi={m:0.0 for m in mechs}
    base=float(value_fn(set()))
    for _ in range(int(permutations)):
        order=list(rng.permutation(mechs)); active=set(); prev=base
        for m in order:
            active.add(m); cur=float(value_fn(active)); phi[m]+=cur-prev; prev=cur
    return {m:v/permutations for m,v in phi.items()}
