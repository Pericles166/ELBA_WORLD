from __future__ import annotations
from dataclasses import dataclass, asdict
import numpy as np

@dataclass
class BenchmarkResult:
    benchmark_id: str
    metric: str
    observed: float
    simulated: float
    tolerance: float
    passed: bool
    normalized_error: float
    evidence_grade: str = "B"


def compare_scalar(benchmark_id, metric, observed, simulated, tolerance, evidence_grade="B"):
    err=abs(float(simulated)-float(observed)); tol=max(1e-12,float(tolerance))
    return BenchmarkResult(benchmark_id,metric,float(observed),float(simulated),tol,err<=tol,err/tol,evidence_grade)

def weighted_validation_score(results):
    results=list(results)
    if not results: return {"score":0.0,"passed_fraction":0.0,"n":0}
    weights={"A":4.0,"B":2.0,"C":1.0,"D":.5,"M":.25}
    w=np.array([weights.get(r.evidence_grade,1.0) for r in results])
    e=np.array([min(3.0,r.normalized_error) for r in results])
    score=float(np.exp(-np.average(e,weights=w)))
    return {"score":score,"passed_fraction":float(np.mean([r.passed for r in results])),"n":len(results),"details":[asdict(r) for r in results]}

def hindcast_split(times, fraction=.7):
    n=len(times); cut=max(1,min(n-1,int(n*fraction)))
    return list(times[:cut]),list(times[cut:])
