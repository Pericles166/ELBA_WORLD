from __future__ import annotations

from typing import Protocol


class SemanticRngPort(Protocol):
    def uniform(self, address: object) -> float: ...


class Hws35RngBridge:
    compatibility_profile="HWS35-COUNTER-TO-SEMANTIC/v1"
    def __init__(self,rng:SemanticRngPort):self.rng=rng
    def draw(self,*,baseline_id,branch_id,realization_id,component_id,semantic_entity_id,process_id,variable_id,valid_time,draw_purpose,draw_index):
        from ...branches import RngAddress

        return self.rng.uniform(RngAddress(baseline_id,branch_id,realization_id,component_id,semantic_entity_id,process_id,variable_id,valid_time,draw_purpose,draw_index))
