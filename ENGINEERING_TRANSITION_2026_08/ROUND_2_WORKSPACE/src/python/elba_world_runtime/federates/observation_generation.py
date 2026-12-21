from __future__ import annotations

from dataclasses import dataclass

from ..observation import ObservationBoundary
from ..sources import SourceArtifact


@dataclass(frozen=True)
class ObservationGenerationFederate:
    boundary: ObservationBoundary
    component_id: str = "v3.observation-generation"

    def materialize(self, trace_id: str, source: SourceArtifact) -> SourceArtifact:
        return self.boundary.materialize_source(trace_id, source)
