from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
from typing import Any, Mapping


class ClockKind(str, Enum):
    OCCURRENCE_WORLD_VALID = "OCCURRENCE_WORLD_VALID"
    ACTOR_KNOWLEDGE = "ACTOR_KNOWLEDGE"
    RECORD_CREATION_REVISION = "RECORD_CREATION_REVISION"
    ARCHIVE_ACCESS = "ARCHIVE_ACCESS"
    EHS_ACQUISITION = "EHS_ACQUISITION"
    INTERPRETATION_REVIEW = "INTERPRETATION_REVIEW"
    PUBLICATION = "PUBLICATION"
    SYSTEM_TRANSACTION_SUPERSESSION = "SYSTEM_TRANSACTION_SUPERSESSION"


@dataclass(frozen=True, slots=True)
class HistoricalClock:
    kind: ClockKind
    value: str | None
    precision: str
    source_ref: Mapping[str, Any] | None
    authority_ref: Mapping[str, Any] | None
    status: str
    unknown_reason: str | None = None

    def to_dict(self) -> dict[str, Any]:
        value = asdict(self)
        value["kind"] = self.kind.value
        return value


@dataclass(frozen=True, slots=True)
class StatusFrontier:
    kind: str
    value: str | None
    status: str
    subject_ref: Mapping[str, Any] | None
    evidence_refs: tuple[Mapping[str, Any], ...]
    as_of: str
    reason_key: str | None = None

    def to_dict(self) -> dict[str, Any]:
        value = asdict(self)
        value["evidence_refs"] = list(self.evidence_refs)
        return value


REQUIRED_FRONTIER_KINDS = (
    "EXECUTION_ACTUAL",
    "CANON",
    "EHS_RESEARCH",
    "TRANCHE_REVIEW",
    "QUALIFICATION_BY_PROFILE",
    "PUBLICATION_PRODUCT",
    "CONTROL_CENTER_DISPLAY",
    "CONTROL_PLANE_RUNTIME",
)
