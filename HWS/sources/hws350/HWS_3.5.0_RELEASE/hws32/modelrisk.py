from __future__ import annotations
import numpy as np

def variance_decomposition(outcomes_by_form: dict[str, np.ndarray]):
    """Simple between-model vs within-model dispersion diagnostic."""
    if not outcomes_by_form: return {"between_model":0.0,"within_model":0.0,"model_disagreement_ratio":0.0}
    means=np.array([np.mean(v) for v in outcomes_by_form.values()],dtype=float)
    within=np.mean([np.var(v) for v in outcomes_by_form.values()])
    between=np.var(means)
    total=within+between
    return {"between_model":float(between),"within_model":float(within),"model_disagreement_ratio":float(between/total) if total>0 else 0.0}

def outcome_robustness(outcomes_by_form: dict[str,np.ndarray], predicate):
    rates={k:float(np.mean(predicate(np.asarray(v)))) for k,v in outcomes_by_form.items()}
    vals=np.array(list(rates.values())) if rates else np.array([0.0])
    return {"rates":rates,"min":float(vals.min()),"max":float(vals.max()),"spread":float(vals.max()-vals.min())}
