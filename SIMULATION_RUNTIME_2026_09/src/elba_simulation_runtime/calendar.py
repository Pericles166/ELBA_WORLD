"""Historical tick planning for the SR-0 runtime shell."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Literal, TypeAlias


Resolution: TypeAlias = Literal["daily", "weekly", "monthly", "annual"]
SUPPORTED_RESOLUTIONS: tuple[Resolution, ...] = (
    "daily",
    "weekly",
    "monthly",
    "annual",
)


def _coerce_date(value: date | str, field_name: str) -> date:
    if isinstance(value, datetime):
        raise TypeError(f"{field_name} must be a date without a time component")
    if isinstance(value, date):
        return value
    if not isinstance(value, str):
        raise TypeError(f"{field_name} must be a date or ISO date string")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"{field_name} must use YYYY-MM-DD") from exc
    if parsed.isoformat() != value:
        raise ValueError(f"{field_name} must use YYYY-MM-DD")
    return parsed


def _normalize_resolution(value: str) -> Resolution:
    if not isinstance(value, str):
        raise TypeError("resolution must be a string")
    normalized = value.strip().lower()
    if normalized not in SUPPORTED_RESOLUTIONS:
        choices = ", ".join(SUPPORTED_RESOLUTIONS)
        raise ValueError(f"unsupported resolution {value!r}; expected one of: {choices}")
    return normalized  # type: ignore[return-value]


@dataclass(frozen=True, slots=True)
class TickPeriod:
    """One inclusive historical interval in a deterministic tick plan.

    ``index`` is one-based so it can be displayed directly to an operator.
    Both dates belong to the period; a final period may be shorter than the
    selected resolution when the requested end date clips it.
    """

    index: int
    start_date: date
    end_date: date
    resolution: Resolution

    def __post_init__(self) -> None:
        if isinstance(self.index, bool) or not isinstance(self.index, int) or self.index < 1:
            raise ValueError("tick index must be a positive integer")
        if not isinstance(self.start_date, date) or isinstance(self.start_date, datetime):
            raise TypeError("tick start_date must be a date")
        if not isinstance(self.end_date, date) or isinstance(self.end_date, datetime):
            raise TypeError("tick end_date must be a date")
        if self.start_date > self.end_date:
            raise ValueError("tick start_date must not be after end_date")
        object.__setattr__(self, "resolution", _normalize_resolution(self.resolution))

    @property
    def tick(self) -> int:
        """Operator-facing alias for the one-based index."""

        return self.index

    @property
    def duration_days(self) -> int:
        return (self.end_date - self.start_date).days + 1

    def to_dict(self) -> dict[str, object]:
        return {
            "index": self.index,
            "start_date": self.start_date.isoformat(),
            "end_date": self.end_date.isoformat(),
            "resolution": self.resolution,
            "duration_days": self.duration_days,
        }


def _first_of_next_month(value: date) -> date:
    if value.month == 12:
        return date(value.year + 1, 1, 1)
    return date(value.year, value.month + 1, 1)


def _period_end(cursor: date, resolution: Resolution) -> date:
    if resolution == "daily":
        return cursor
    if resolution == "weekly":
        return cursor + timedelta(days=6)
    if resolution == "monthly":
        return _first_of_next_month(cursor) - timedelta(days=1)
    return date(cursor.year, 12, 31)


def build_tick_periods(
    start_date: date | str,
    end_date: date | str,
    resolution: str,
) -> tuple[TickPeriod, ...]:
    """Build gap-free, inclusive tick periods for a historical date range.

    Weekly periods are seven-day blocks anchored at ``start_date``. Monthly
    and annual periods follow calendar boundaries. The first and final period
    are clipped to the requested inclusive range.
    """

    start = _coerce_date(start_date, "start_date")
    end = _coerce_date(end_date, "end_date")
    normalized_resolution = _normalize_resolution(resolution)
    if start > end:
        raise ValueError("start_date must not be after end_date")

    periods: list[TickPeriod] = []
    cursor = start
    while cursor <= end:
        natural_end = _period_end(cursor, normalized_resolution)
        tick_end = min(natural_end, end)
        periods.append(
            TickPeriod(
                index=len(periods) + 1,
                start_date=cursor,
                end_date=tick_end,
                resolution=normalized_resolution,
            )
        )
        cursor = tick_end + timedelta(days=1)
    return tuple(periods)
