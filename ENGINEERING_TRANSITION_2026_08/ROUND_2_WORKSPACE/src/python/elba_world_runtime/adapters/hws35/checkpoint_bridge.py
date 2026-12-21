from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from ...canonical_json import canonical_sha256


@dataclass(frozen=True)
class DevelopmentCheckpointProjection:
    legacy_checkpoint_sha256:str
    v3_checkpoint_sha256:str
    lane:str
    projection:Mapping[str,object]
    loss_unknown_ledger:tuple[Mapping[str,object],...]
    def __post_init__(self):
        if self.lane not in {"DIAGNOSTIC","BENCHMARK"}:raise ValueError("legacy checkpoint bridge is development-only")


def import_development_fixture(legacy:Mapping[str,object],expected_hash:str)->DevelopmentCheckpointProjection:
    observed=canonical_sha256(legacy)
    if observed!=expected_hash:raise ValueError("EW-HASH-422-CONTENT_MISMATCH")
    projection={"legacy_source_sha256":observed,"data":dict(legacy),"authority":"DERIVED_NONOFFICIAL"}
    return DevelopmentCheckpointProjection(observed,canonical_sha256(projection),"DIAGNOSTIC",projection,())
