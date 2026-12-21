from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from ..core import ObjectRef


@dataclass(frozen=True, slots=True)
class RetentionPolicy:
    policy_id: str
    revision: int
    retain_authoritative_objects: bool = True
    retain_superseded_objects: bool = True
    projection_rebuild_allowed: bool = True
    minimum_retention_days: int | None = None


@dataclass(frozen=True, slots=True)
class RetentionDecision:
    subject_ref: ObjectRef
    policy_ref: ObjectRef
    retain_until: datetime | None
    disposition: str
    reason_codes: tuple[str, ...]
