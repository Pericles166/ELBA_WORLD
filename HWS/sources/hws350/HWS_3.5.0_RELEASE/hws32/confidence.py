from __future__ import annotations

ORDER={'HC-A':4,'HC-B':3,'HC-C':2,'HC-D':1}

def conservative_historical_confidence(anchor_strength:float, parameter_robustness:float, model_form_robustness:float, path_sensitivity:float):
    """Transparent heuristic for metadata, not a posterior probability.

    All arguments 0..1. The weakest relevant axis constrains the confidence grade.
    """
    score=min(anchor_strength,parameter_robustness,model_form_robustness,1-path_sensitivity)
    if score>=.88:return 'HC-A'
    if score>=.70:return 'HC-B'
    if score>=.45:return 'HC-C'
    return 'HC-D'
