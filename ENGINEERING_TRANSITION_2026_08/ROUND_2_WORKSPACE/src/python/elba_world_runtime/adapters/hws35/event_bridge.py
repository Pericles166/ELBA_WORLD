from __future__ import annotations

from typing import TYPE_CHECKING, Mapping

from ...canonical_json import canonical_sha256
from ...identity import HistoricalInstant
if TYPE_CHECKING:
    from ...scheduler import EffectProposal


def bridge_event(event: Mapping[str, object], component_id: str, at: HistoricalInstant, layer: int, allowed_writes: frozenset[str]) -> tuple["EffectProposal", ...]:
    from ...scheduler import EffectProposal

    event_hash=canonical_sha256(event);effects=[]
    for index,patch in enumerate(event.get("patches",())):
        selector=str(patch["path"])
        if selector not in allowed_writes: raise PermissionError("EW-SCHED-403-UNDECLARED_WRITE")
        effects.append(EffectProposal(at,3,layer,component_id,f"{event_hash}:{index}",selector,str(patch.get("op","SET")).upper(),patch.get("value"),event_hash))
    return tuple(effects)
