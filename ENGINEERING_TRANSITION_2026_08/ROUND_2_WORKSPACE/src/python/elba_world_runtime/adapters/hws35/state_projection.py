from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Mapping

if TYPE_CHECKING:
    from ...state import WorldState


@dataclass(frozen=True)
class LegacyStateProjection:
    source_checkpoint_hash: str
    countries: Mapping[str, Mapping[str, object]]
    loss_unknown_ledger: tuple[dict[str, object], ...]
    projection_authority: str = "DERIVED_NONAUTHORITATIVE"

    def to_mapping(self):
        return {"source_checkpoint_hash": self.source_checkpoint_hash, "countries": {k:dict(v) for k,v in self.countries.items()}, "loss_unknown_ledger": list(self.loss_unknown_ledger), "projection_authority": self.projection_authority}


def project_world(state: "WorldState", aliases: Mapping[str, str], checkpoint_hash: str) -> LegacyStateProjection:
    # Imported only when the successor world layer is present.  Keeping the
    # migration adapter importable at WP03 avoids accepting WP04 early.
    from ...state import SpecialValue

    countries, ledger = {}, []
    for legacy_id, entity_id in sorted(aliases.items()):
        if entity_id not in state.entity_ids:
            raise ValueError(f"legacy alias unresolved: {legacy_id}")
        values = {}
        for fact in state.facts:
            if fact.subject_id == entity_id:
                values[fact.predicate] = fact.value.value if isinstance(fact.value, SpecialValue) else fact.value
        countries[legacy_id] = values
    mapped = set(aliases.values())
    for entity_id in sorted(state.entity_ids - mapped):
        ledger.append({"entity_id":entity_id,"disposition":"OMITTED_UNRESOLVED","reason":"no legacy country slot"})
    return LegacyStateProjection(checkpoint_hash, countries, tuple(ledger))
