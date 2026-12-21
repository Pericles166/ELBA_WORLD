from __future__ import annotations

from dataclasses import dataclass

from ..resolution import InformationLossEntry, ResolutionEngine, ResolutionProfile, ResolutionTransition, ResolutionVector
from ..identity import HistoricalInstant


@dataclass(frozen=True)
class ResolutionTransitionFederate:
    component_id: str = "v3.resolution-transition"

    def transition(self, profile: ResolutionProfile, vector: ResolutionVector, score: float, at: HistoricalInstant, transition_id: str, loss: tuple[InformationLossEntry, ...] = (), realization=None) -> tuple[ResolutionProfile, ResolutionTransition]:
        return ResolutionEngine().evaluate(profile, vector, trigger_score=score, at=at, transition_id=transition_id, loss_ledger=loss, epistemic_realization=realization)
