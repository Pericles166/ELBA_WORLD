"""Separated political-order facets and atomic transition validation."""

from __future__ import annotations

from dataclasses import dataclass, replace
from types import MappingProxyType
from typing import Mapping

from .identity import TypedRef
from .state import ValidInterval

POLITICAL_FACETS = frozenset({"polity", "state", "government", "regime", "sovereignty", "territory", "representation", "recognition", "jurisdiction", "control"})


@dataclass(frozen=True)
class PoliticalFacet:
    facet_id: str
    subject_entity_id: str
    facet_type: str
    value_ref: TypedRef
    valid_interval: ValidInterval
    perspective_id: str
    status: str
    evidence_refs: tuple[TypedRef, ...] = ()
    contested_by_refs: tuple[TypedRef, ...] = ()
    provenance_refs: tuple[TypedRef, ...] = ()

    def __post_init__(self):
        if self.facet_type not in POLITICAL_FACETS:
            raise ValueError("unknown political facet")
        if not self.facet_id or not self.subject_entity_id or not self.perspective_id:
            raise ValueError("political facet identity, subject and perspective are required")
        if self.status not in {"ASSERTED", "CONTESTED", "UNKNOWN", "SUPERSEDED"}:
            raise ValueError("unsupported political facet status")
        if not self.provenance_refs:
            raise ValueError("political assertions require provenance")


@dataclass(frozen=True)
class PoliticalOrderState:
    facets: Mapping[str, PoliticalFacet]

    def __post_init__(self):
        values = dict(self.facets)
        if any(key != facet.facet_id for key, facet in values.items()):
            raise ValueError("political facet map key mismatch")
        object.__setattr__(self, "facets", MappingProxyType(values))

    def for_subject(self, subject_id: str, facet_type: str | None = None) -> tuple[PoliticalFacet, ...]:
        return tuple(sorted((f for f in self.facets.values() if f.subject_entity_id == subject_id and (facet_type is None or f.facet_type == facet_type)), key=lambda f: f.facet_id))

    def apply_bundle(self, replacements: tuple[PoliticalFacet, ...], closed_facet_ids: tuple[str, ...] = ()) -> "PoliticalOrderState":
        values = dict(self.facets)
        if len({f.facet_id for f in replacements}) != len(replacements):
            raise ValueError("duplicate facet revision in transition bundle")
        replacement_ids = {facet.facet_id for facet in replacements}
        if replacement_ids & values.keys():
            raise ValueError("political facet identities are immutable")
        if len(set(closed_facet_ids)) != len(closed_facet_ids):
            raise ValueError("political facet closure IDs must be unique")
        transition_time = replacements[0].valid_interval.start if replacements else None
        if transition_time is None or any(
            facet.valid_interval.start != transition_time for facet in replacements[1:]
        ):
            raise ValueError("an atomic political transition requires one effective time")
        for facet_id in closed_facet_ids:
            if facet_id not in values:
                raise KeyError(facet_id)
            prior = values[facet_id]
            if transition_time is None or transition_time <= prior.valid_interval.start:
                raise ValueError("invalid political facet closure time")
            if prior.valid_interval.end is not None:
                raise ValueError("political facet is already closed")
            values[facet_id] = replace(
                prior,
                valid_interval=ValidInterval(prior.valid_interval.start, transition_time),
                status="SUPERSEDED",
            )
        for facet in replacements:
            conflicts = tuple(
                prior
                for prior in values.values()
                if prior.facet_id not in closed_facet_ids
                and prior.subject_entity_id == facet.subject_entity_id
                and prior.facet_type == facet.facet_type
                and prior.perspective_id == facet.perspective_id
                and prior.status != "SUPERSEDED"
                and prior.valid_interval.end is None
            )
            if conflicts:
                raise ValueError("political continuity conflict requires explicit closure or distinct perspective")
            values[facet.facet_id] = facet
        return PoliticalOrderState(values)


def assert_cross_facet_consistency(state: PoliticalOrderState, entity_ids: set[str]) -> None:
    for facet in state.facets.values():
        if facet.subject_entity_id not in entity_ids:
            raise ValueError("political facet subject unresolved")
    # Territory control and legal sovereignty are intentionally not equated.
    for subject in entity_ids:
        types = {f.facet_type for f in state.for_subject(subject)}
        if "government" in types and "polity" not in types:
            raise ValueError("government facet must identify its administered polity separately")
