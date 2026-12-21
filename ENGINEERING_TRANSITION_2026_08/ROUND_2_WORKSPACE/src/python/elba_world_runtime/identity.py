"""Common V3 identity, reference, envelope, and historical-time types."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from typing import Any, Mapping

from .canonical_json import canonical_sha256

_SHA256 = re.compile(r"^[0-9a-f]{64}$")


@dataclass(frozen=True, order=True)
class HistoricalInstant:
    normalized_ordinal: int
    subday_fraction: float = 0.0
    calendar_id: str = field(default="proleptic-gregorian", compare=False)
    original_label: str = field(default="", compare=False)
    precision: str = field(default="INSTANT", compare=False)
    boundary_convention: str = field(default="START_INCLUSIVE", compare=False)
    uncertainty: Mapping[str, Any] | None = field(default=None, compare=False)

    def __post_init__(self) -> None:
        if not 0 <= self.subday_fraction <= 1:
            raise ValueError("subday_fraction must be in [0, 1]")
        if not self.calendar_id or not self.original_label:
            raise ValueError("calendar_id and original_label are required")

    @classmethod
    def parse(cls, label: str, *, calendar_id: str = "proleptic-gregorian") -> "HistoricalInstant":
        match = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})(?:T(\d{2}):(\d{2}):(\d{2})(?:\.(\d+))?)?", label)
        if not match:
            raise ValueError(f"unsupported historical label: {label}")
        year, month, day_, hour, minute, second, fraction = match.groups()
        base = date(int(year), int(month), int(day_))
        hour_i, minute_i, second_i = int(hour or 0), int(minute or 0), int(second or 0)
        if hour_i == 24:
            if minute_i or second_i or fraction:
                raise ValueError("24:00 is the only valid hour-24 boundary")
            base += timedelta(days=1)
            convention = "LEGACY_24_HOUR_NORMALIZED"
            hour_i = 0
        elif hour_i > 23 or minute_i > 59 or second_i > 59:
            raise ValueError("invalid time-of-day")
        else:
            convention = "START_INCLUSIVE"
        micro_fraction = float("0." + fraction) if fraction else 0.0
        subday = (hour_i * 3600 + minute_i * 60 + second_i + micro_fraction) / 86400
        return cls(base.toordinal(), subday, calendar_id, label, "INSTANT", convention)

    def to_dict(self) -> dict[str, Any]:
        return {
            "calendar_id": self.calendar_id,
            "original_label": self.original_label,
            "normalized_ordinal": self.normalized_ordinal,
            "subday_fraction": self.subday_fraction,
            "precision": self.precision,
            "boundary_convention": self.boundary_convention,
            "uncertainty": self.uncertainty,
        }


def system_instant(value: str | datetime) -> str:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00")) if isinstance(value, str) else value
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("SystemInstant requires an offset")
    return parsed.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


@dataclass(frozen=True)
class TypedRef:
    ref_type: str
    sha256: str
    object_id: str | None = None
    revision_id: str | None = None
    schema_sha256: str | None = None
    artifact_path_hint: str | None = None
    valid_time: Mapping[str, Any] | None = None
    selector: str | None = None

    def __post_init__(self) -> None:
        if self.ref_type not in {"object", "artifact", "blob", "state-path", "time-span"}:
            raise ValueError("invalid ref_type")
        if not _SHA256.fullmatch(self.sha256):
            raise ValueError("sha256 must be 64 lowercase hexadecimal characters")
        if self.schema_sha256 is not None and not _SHA256.fullmatch(self.schema_sha256):
            raise ValueError("schema_sha256 must be 64 lowercase hexadecimal characters")
        if self.ref_type == "object" and (not self.object_id or not self.revision_id):
            raise ValueError("object references require object_id and revision_id")

    def to_dict(self) -> dict[str, Any]:
        return {
            "ref_type": self.ref_type,
            "object_id": self.object_id,
            "revision_id": self.revision_id,
            "sha256": self.sha256,
            "schema_sha256": self.schema_sha256,
            "artifact_path_hint": self.artifact_path_hint,
            "valid_time": self.valid_time,
            "selector": self.selector,
        }


@dataclass(frozen=True)
class ObjectEnvelope:
    schema_uri: str
    schema_version: str
    schema_sha256: str
    object_id: str
    object_type: str
    revision_id: str
    subject_id: str
    status: str
    lane: str
    valid_time: Mapping[str, Any]
    transaction_time: str
    recorded_at: str
    created_by: str
    baseline_id: str | None
    branch_id: str | None
    authority_refs: tuple[TypedRef, ...]
    permission_ref: TypedRef | None
    supersedes: tuple[TypedRef, ...]
    content_sha256: str
    payload: Mapping[str, Any]
    retention_class: str
    sensitivity: str
    signature: Mapping[str, Any] | None = None

    @classmethod
    def create(cls, *, payload: Mapping[str, Any], **fields: Any) -> "ObjectEnvelope":
        return cls(payload=dict(payload), content_sha256=canonical_sha256(payload), **fields)

    def __post_init__(self) -> None:
        if self.content_sha256 != canonical_sha256(self.payload):
            raise ValueError("EW-HASH-422-CONTENT_MISMATCH")
        if not _SHA256.fullmatch(self.schema_sha256):
            raise ValueError("invalid schema hash")
        system_instant(self.transaction_time)
        system_instant(self.recorded_at)

    def unsigned_dict(self) -> dict[str, Any]:
        data = {name: getattr(self, name) for name in self.__dataclass_fields__ if name != "signature"}
        data["authority_refs"] = [item.to_dict() for item in self.authority_refs]
        data["permission_ref"] = self.permission_ref.to_dict() if self.permission_ref else None
        data["supersedes"] = [item.to_dict() for item in self.supersedes]
        return data
