from __future__ import annotations

from dataclasses import dataclass

from ..political import PoliticalFacet, PoliticalOrderState, assert_cross_facet_consistency


@dataclass(frozen=True)
class PoliticalOrderFederate:
    component_id: str = "v3.political-order"

    def transition(self, state: PoliticalOrderState, entity_ids: set[str], replacements: tuple[PoliticalFacet, ...], closed_ids: tuple[str, ...] = ()) -> PoliticalOrderState:
        candidate = state.apply_bundle(replacements, closed_ids)
        assert_cross_facet_consistency(candidate, entity_ids)
        return candidate
