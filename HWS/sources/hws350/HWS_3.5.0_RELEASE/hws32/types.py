from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Sequence
import math

class EvidenceGrade(str, Enum):
    A = "A"   # hard historical / directly measured anchor
    B = "B"   # strong reconstruction / multiple convergent sources
    C = "C"   # scenario-authored or model-estimated prior
    D = "D"   # exploratory / weakly constrained
    M = "M"   # model structural assumption

class HistoricalConfidence(str, Enum):
    HC_A = "HC-A"
    HC_B = "HC-B"
    HC_C = "HC-C"
    HC_D = "HC-D"

class UncertaintyKind(str, Enum):
    ALEATORY = "aleatory"
    EPISTEMIC = "epistemic"
    MODEL_FORM = "model_form"
    MEASUREMENT = "measurement"
    NONE = "none"

class Resolution(str, Enum):
    MACRO = "macro"
    MESO = "meso"
    MICRO = "micro"

@dataclass(frozen=True)
class ParameterSpec:
    name: str
    distribution: str = "fixed"
    args: dict[str, Any] = field(default_factory=dict)
    evidence_grade: EvidenceGrade = EvidenceGrade.C
    uncertainty_kind: UncertaintyKind = UncertaintyKind.EPISTEMIC
    source: str = "scenario"
    notes: str = ""

    def sample(self, rng, size=None):
        d = self.distribution.lower()
        a = self.args
        if d == "fixed":
            value = a.get("value", 0.0)
            if size is None:
                return value
            import numpy as np
            return np.full(size, value)
        if d == "uniform":
            return rng.uniform(a["low"], a["high"], size=size)
        if d == "normal":
            x = rng.normal(a["mean"], a["sd"], size=size)
            lo, hi = a.get("min"), a.get("max")
            if lo is not None or hi is not None:
                import numpy as np
                x = np.clip(x, -math.inf if lo is None else lo, math.inf if hi is None else hi)
            return x
        if d == "lognormal":
            return rng.lognormal(a["mean_log"], a["sd_log"], size=size)
        if d == "triangular":
            return rng.triangular(a["left"], a["mode"], a["right"], size=size)
        if d == "beta":
            x = rng.beta(a["alpha"], a["beta"], size=size)
            lo, hi = a.get("low", 0.0), a.get("high", 1.0)
            return lo + (hi - lo) * x
        if d == "discrete":
            values: Sequence[Any] = a["values"]
            probs = a.get("probabilities")
            return rng.choice(values, size=size, p=probs)
        raise ValueError(f"unsupported distribution: {self.distribution}")

@dataclass(frozen=True)
class ModelFormSpec:
    domain: str
    name: str
    weight: float = 1.0
    evidence_grade: EvidenceGrade = EvidenceGrade.M
    source: str = "methodology"
    notes: str = ""
