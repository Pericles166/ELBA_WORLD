from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class StalenessResult:
    status: str
    reasons: tuple[str, ...]


def evaluate(*, valid_until: datetime | None, transaction_time: datetime, superseded: bool, dependencies_current: bool, at: datetime) -> StalenessResult:
    reasons: list[str] = []
    if valid_until is not None and at >= valid_until:
        reasons.append("VALID_TIME_EXPIRED")
    if superseded:
        reasons.append("SUPERSEDED")
    if not dependencies_current:
        reasons.append("DEPENDENCY_STALE")
    if transaction_time > at:
        reasons.append("TRANSACTION_TIME_AFTER_VIEW")
    return StalenessResult("STALE" if reasons else "CURRENT", tuple(reasons))
