from __future__ import annotations

from typing import TYPE_CHECKING, Mapping

from ...identity import HistoricalInstant
if TYPE_CHECKING:
    from ...scheduler import ComponentContract, EffectProposal


def patches_to_effects(contract: "ComponentContract", patches: tuple[Mapping[str, object], ...], at: HistoricalInstant, layer: int) -> tuple["EffectProposal", ...]:
    from ...scheduler import EffectProposal

    effects=[]
    for index,patch in enumerate(patches):
        selector=str(patch["path"])
        if selector not in contract.writes: raise PermissionError("EW-SCHED-403-UNDECLARED_WRITE")
        effects.append(EffectProposal(at,int(patch.get("phase",3)),layer,contract.component_id,str(patch.get("event_id",f"legacy-{index:06d}")),selector,str(patch.get("op","SET")).upper(),patch.get("value"),str(patch.get("source_id","hws35"))))
    return tuple(effects)


def enforce_read_projection(contract: "ComponentContract", requested_paths: tuple[str, ...], values: Mapping[str, object]) -> dict[str, object]:
    undeclared=set(requested_paths)-contract.reads
    if undeclared: raise PermissionError("EW-SCHED-403-UNDECLARED_READ")
    return {path:values[path] for path in requested_paths if path in values}
