from __future__ import annotations

"""Deterministic absolute-time helpers for HWS deadline events.

Structural federates remain monthly.  These helpers allow the Core to insert
ordered event-lifecycle transitions at exact instants crossed by a month tick.
"""

import re
from datetime import datetime, timedelta


_HWS_TIME = re.compile(
    r"^(?P<date>\d{4}-\d{2}-\d{2})T(?P<hour>\d{2}):(?P<minute>\d{2}):(?P<second>\d{2})$"
)


def parse_hws_time(value: str) -> datetime:
    """Parse canonical HWS instants, including the historical T24 month end."""

    match = _HWS_TIME.fullmatch(str(value))
    if match is None:
        raise ValueError(f"unsupported HWS absolute time: {value!r}")
    hour = int(match.group("hour"))
    minute = int(match.group("minute"))
    second = int(match.group("second"))
    if hour == 24:
        if minute or second:
            raise ValueError("T24 is valid only at 24:00:00")
        return datetime.fromisoformat(match.group("date")) + timedelta(days=1)
    if hour > 23:
        raise ValueError(f"invalid HWS hour: {hour}")
    return datetime.fromisoformat(
        f"{match.group('date')}T{hour:02d}:{minute:02d}:{second:02d}"
    )


def format_hws_time(value: datetime) -> str:
    if value.microsecond:
        raise ValueError("HWS deadlines require whole-second precision")
    return value.strftime("%Y-%m-%dT%H:%M:%S")


def add_exact_days(value: str, days: int) -> str:
    if isinstance(days, bool) or not isinstance(days, int) or days <= 0:
        raise ValueError("deadline day count must be a positive integer")
    return format_hws_time(parse_hws_time(value) + timedelta(days=days))


def time_lt(left: str, right: str) -> bool:
    return parse_hws_time(left) < parse_hws_time(right)


def time_lte(left: str, right: str) -> bool:
    return parse_hws_time(left) <= parse_hws_time(right)


def time_in_open_closed_interval(value: str, start: str, end: str) -> bool:
    instant = parse_hws_time(value)
    return parse_hws_time(start) < instant <= parse_hws_time(end)

