"""Eight non-conflated clocks plus independently typed lane frontiers."""

from __future__ import annotations

from dataclasses import dataclass

from .identity import HistoricalInstant, TypedRef


@dataclass(frozen=True)
class MultiClockSet:
    occurrence_time: HistoricalInstant
    actor_knowledge_time: HistoricalInstant
    record_creation_revision_time: str
    archive_access_time: str
    ehs_acquisition_time: str
    interpretation_review_time: str
    publication_time: str
    system_transaction_supersession_time: str

    def as_dict(self):
        return {name: getattr(self, name) for name in self.__dataclass_fields__}


@dataclass(frozen=True)
class LaneFrontier:
    lane: str
    status: str
    frontier_time: HistoricalInstant | str | None
    source_refs: tuple[TypedRef, ...]
    confidence: str
    staleness: str


@dataclass(frozen=True)
class PresentStateProjection:
    actual_execution: LaneFrontier
    local_canon: LaneFrontier
    governance: LaneFrontier
    ehs_research: LaneFrontier
    tranche_review: LaneFrontier
    qualification_by_profile: tuple[LaneFrontier, ...]
    publication_product: LaneFrontier
    control_display: LaneFrontier

    def __post_init__(self):
        if any(field == "current_month" for field in self.__dataclass_fields__):
            raise AssertionError("current_month conflation is forbidden")
