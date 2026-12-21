"""Explicit Europe-1890 aliases/facets; never invents missing legacy history."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping


@dataclass(frozen=True)
class Europe1890Mapping:
    legacy_id: str
    v3_entity_id: str
    facet_ids: Mapping[str, str]
    source_paths: tuple[str, ...]
    disposition: str
    unknown_fields: tuple[str, ...] = ()

    def __post_init__(self):
        if self.disposition not in {"PRESERVED", "TRANSFORMED", "DERIVED", "UNKNOWN", "OMITTED_UNRESOLVED", "NOT_APPLICABLE"}:
            raise ValueError("invalid migration disposition")
        if not self.source_paths:
            raise ValueError("mapping must bind at least one source path")
        required = {"polity", "state", "government", "regime", "sovereignty", "territory", "population"}
        if required - self.facet_ids.keys():
            raise ValueError("country compatibility mapping lacks separate facets")
