from __future__ import annotations
from dataclasses import dataclass
from typing import Callable, Any
from .types import ModelFormSpec

@dataclass
class Mechanism:
    spec: ModelFormSpec
    fn: Callable[..., Any]

class MechanismRegistry:
    """Stores competing model forms so model-form uncertainty is explicit."""
    def __init__(self):
        self._by_domain: dict[str, list[Mechanism]] = {}

    def register(self, spec: ModelFormSpec, fn: Callable[..., Any]):
        self._by_domain.setdefault(spec.domain, []).append(Mechanism(spec, fn))

    def choices(self, domain: str) -> list[Mechanism]:
        return list(self._by_domain.get(domain, []))

    def sample(self, domain: str, rng) -> Mechanism | None:
        choices = self.choices(domain)
        if not choices:
            return None
        weights = [max(0.0, m.spec.weight) for m in choices]
        total = sum(weights)
        if total <= 0:
            weights = [1 / len(choices)] * len(choices)
        else:
            weights = [w / total for w in weights]
        return choices[int(rng.choice(len(choices), p=weights))]
