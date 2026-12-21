from __future__ import annotations

import math
from dataclasses import dataclass

from ..coverage import BoundaryEffectProposal, CoverageManifest
from ..identity import HistoricalInstant


@dataclass(frozen=True)
class GlobalFlowFederate:
    manifest: CoverageManifest
    component_id: str = "v3.global-flows"

    def reciprocal_effects(self, flow_values: dict[str, float], at: HistoricalInstant, layer: int) -> tuple[BoundaryEffectProposal, ...]:
        effects = []
        for flow in sorted(self.manifest.boundary_interfaces, key=lambda item: item.flow_id):
            if flow.flow_id not in flow_values:
                raise ValueError("EW-COVER-422-SILENT_BOUNDARY")
            value = flow_values[flow.flow_id]
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                raise ValueError("global boundary flow must be a finite number")
            effects.append(BoundaryEffectProposal(at, 3, layer, self.component_id, flow.flow_id + ":forward", f"flow/{flow.target_id}/{self.manifest.domain}", "ADD", value, flow.flow_id, flow.reciprocity_rule_id))
            effects.append(BoundaryEffectProposal(at, 3, layer, self.component_id, flow.flow_id + ":reciprocal", f"flow/{flow.source_id}/{self.manifest.domain}", "ADD", -value, flow.flow_id, flow.reciprocity_rule_id))
        return tuple(effects)
