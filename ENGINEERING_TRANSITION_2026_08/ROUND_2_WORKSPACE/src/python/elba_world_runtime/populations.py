"""Population/community identity, language, diaspora, and migration networks."""

from __future__ import annotations

from dataclasses import dataclass
import math

from .assertions import SemanticAssertion
from .identity import HistoricalInstant, TypedRef
from .state import ValidInterval


@dataclass(frozen=True)
class PopulationCommunity:
    population_id: str
    valid_interval: ValidInterval
    residence_refs: tuple[TypedRef, ...]
    self_description_assertions: tuple[SemanticAssertion, ...]
    model_category_assertions: tuple[SemanticAssertion, ...]
    language_assertions: tuple[SemanticAssertion, ...]
    religious_assertions: tuple[SemanticAssertion, ...] = ()
    class_estate_assertions: tuple[SemanticAssertion, ...] = ()
    uncertainty_refs: tuple[TypedRef, ...] = ()
    provenance_refs: tuple[TypedRef, ...] = ()

    def __post_init__(self):
        if not self.population_id:
            raise ValueError("population/community identity is required")
        if not self.provenance_refs:
            raise ValueError("population/community requires provenance")
        if any(not item.actor_self_description for item in self.self_description_assertions):
            raise ValueError("self-description assertion must be explicitly actor-sourced")
        if any(item.actor_self_description for item in self.model_category_assertions):
            raise ValueError("model categories cannot silently become self-description")
        assertions = (
            self.self_description_assertions
            + self.model_category_assertions
            + self.language_assertions
            + self.religious_assertions
            + self.class_estate_assertions
        )
        if len({item.assertion_id for item in assertions}) != len(assertions):
            raise ValueError("population semantic assertion identities must be unique")


@dataclass(frozen=True)
class MigrationFlow:
    migration_flow_id: str
    source_population_id: str
    source_region_id: str
    destination_region_id: str
    valid_interval: ValidInterval
    amount: float | None
    unit: str
    status: str
    causal_process_refs: tuple[TypedRef, ...]
    market_refs: tuple[TypedRef, ...]
    institution_refs: tuple[TypedRef, ...]
    harm_process_refs: tuple[TypedRef, ...]
    uncertainty_refs: tuple[TypedRef, ...]

    def __post_init__(self):
        if not all((self.migration_flow_id, self.source_population_id, self.source_region_id, self.destination_region_id, self.unit)):
            raise ValueError("migration flow identity, endpoints and unit are required")
        if self.amount is None and self.status not in {"UNKNOWN", "OMITTED_UNRESOLVED"}:
            raise ValueError("unknown migration amount must be explicit")
        if self.amount is not None:
            if (
                isinstance(self.amount, bool)
                or not isinstance(self.amount, (int, float))
                or not math.isfinite(self.amount)
                or self.amount < 0
            ):
                raise ValueError("migration amount must be finite and nonnegative")
            if self.status not in {"ASSERTED", "ESTIMATED", "CONTESTED"}:
                raise ValueError("known migration amount requires an explicit epistemic status")
        required_bindings = (
            self.causal_process_refs,
            self.market_refs,
            self.institution_refs,
            self.harm_process_refs,
            self.uncertainty_refs,
        )
        if any(not binding for binding in required_bindings):
            raise ValueError("migration flow requires causal, market, institution, harm and uncertainty bindings")


@dataclass(frozen=True)
class DiasporaNetwork:
    network_id: str
    population_refs: tuple[TypedRef, ...]
    region_refs: tuple[TypedRef, ...]
    institution_refs: tuple[TypedRef, ...]
    flow_refs: tuple[TypedRef, ...]

    def __post_init__(self) -> None:
        if not self.network_id or any(
            not bindings
            for bindings in (
                self.population_refs,
                self.region_refs,
                self.institution_refs,
                self.flow_refs,
            )
        ):
            raise ValueError("diaspora network requires population, region, institution and flow bindings")


def aggregate_populations(populations: tuple[PopulationCommunity, ...], affected_ids: set[str]) -> dict[str, object]:
    ids = tuple(sorted(item.population_id for item in populations))
    if len(set(ids)) != len(ids):
        raise ValueError("population identities cannot be duplicated during aggregation")
    missing_affected = affected_ids - set(ids)
    if missing_affected:
        raise ValueError(f"harm-bearing affected populations lost in aggregation: {sorted(missing_affected)}")
    return {"population_ids": ids, "affected_population_ids": tuple(sorted(affected_ids)), "count": len(ids)}
