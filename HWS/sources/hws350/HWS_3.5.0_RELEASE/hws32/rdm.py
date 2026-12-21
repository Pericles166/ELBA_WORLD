from __future__ import annotations
import numpy as np
from scipy.stats import qmc
from sklearn.tree import DecisionTreeClassifier, export_text


def latin_hypercube(bounds: dict[str,tuple[float,float]], n:int, seed:int=0):
    keys=list(bounds); sampler=qmc.LatinHypercube(d=len(keys),seed=seed); u=sampler.random(n=int(n))
    lo=np.array([bounds[k][0] for k in keys]); hi=np.array([bounds[k][1] for k in keys]); x=lo+(hi-lo)*u
    return keys,x


def robust_policy_score(outcomes: np.ndarray, thresholds: np.ndarray, direction: str="ge"):
    outcomes=np.asarray(outcomes); thresholds=np.asarray(thresholds)
    if direction=="ge": ok=outcomes>=thresholds
    elif direction=="le": ok=outcomes<=thresholds
    else: raise ValueError("direction must ge/le")
    return {"satisficing_fraction":float(np.mean(ok)),"worst":float(np.min(outcomes)),"median":float(np.median(outcomes)),"p10":float(np.quantile(outcomes,.1)),"p90":float(np.quantile(outcomes,.9))}


def scenario_discovery_tree(X, failure, feature_names, max_depth:int=3, min_samples_leaf:float=.03, seed:int=0):
    clf=DecisionTreeClassifier(max_depth=max_depth,min_samples_leaf=min_samples_leaf,random_state=seed,class_weight="balanced")
    clf.fit(np.asarray(X),np.asarray(failure,dtype=int))
    return {"text":export_text(clf,feature_names=list(feature_names)),"score":float(clf.score(X,failure)),"model":clf}
