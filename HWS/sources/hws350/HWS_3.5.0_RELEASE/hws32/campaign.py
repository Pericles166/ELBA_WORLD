from __future__ import annotations
import copy
import numpy as np
from .core import HWS32Core
from .uncertainty import apply_epistemic_draw


def nested_uncertainty_campaign(base_state:dict, federates, months:int, epistemic_draws:list[dict], aleatory_seeds:list[int], metric_fn):
    """Run an outer epistemic/model-form ensemble and inner aleatory ensemble.

    Each epistemic draw can contain {'parameters':..., 'model_forms':..., 'id':...}.
    metric_fn(state, core) returns a scalar or vector. The result keeps the nesting
    explicit so within-model and between-model dispersion are not conflated.
    """
    records=[]
    for ei,draw in enumerate(epistemic_draws):
        s=apply_epistemic_draw(base_state,draw.get('parameters'),draw.get('model_forms'),draw.get('id',ei))
        for seed in aleatory_seeds:
            core=HWS32Core(copy.deepcopy(s),master_seed=int(seed))
            core.run(federates,months)
            records.append({'epistemic_index':ei,'draw_id':draw.get('id',ei),'aleatory_seed':int(seed),'metric':metric_fn(core.state,core)})
    return records


def nested_scalar_variance(records):
    if not records: return {'total':0.0,'between_epistemic':0.0,'within_aleatory':0.0,'between_share':0.0}
    groups={}
    vals=[]
    for r in records:
        v=float(r['metric']); vals.append(v); groups.setdefault(r['epistemic_index'],[]).append(v)
    means=np.array([np.mean(v) for v in groups.values()]); within=float(np.mean([np.var(v) for v in groups.values()]))
    between=float(np.var(means)); total=float(np.var(vals))
    return {'total':total,'between_epistemic':between,'within_aleatory':within,'between_share':between/(between+within) if between+within>0 else 0.0}
