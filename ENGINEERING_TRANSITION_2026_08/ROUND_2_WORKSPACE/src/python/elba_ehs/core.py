"""Shared immutable primitives for the ELBA Historiographical System.

This module deliberately depends only on the Python standard library.  EHS is
an evidence and historiography lane; it has no import path to HWS controllers.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping
from dataclasses import asdict, dataclass, fields, is_dataclass
from datetime import datetime, timezone
from enum import Enum
import hashlib
import re
from threading import RLock
from types import MappingProxyType
from typing import Any, Generic, TypeVar

from elba_world_runtime.canonical_json import canonical_bytes as _shared_canonical_bytes


_SHA256 = re.compile(r"^[0-9a-f]{64}$")
T = TypeVar("T")


class EHSValidationError(ValueError):
    """A stable, machine-readable EHS domain validation failure."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


class EHSConflictError(EHSValidationError):
    """An attempted immutable write conflicts with committed content."""


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def require_nonempty(value: str, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise EHSValidationError("EHS_REQUIRED_FIELD", f"{field_name} is required")
    return value


def require_sha256(value: str, field_name: str) -> str:
    if not isinstance(value, str) or not _SHA256.fullmatch(value):
        raise EHSValidationError(
            "EHS_INVALID_SHA256", f"{field_name} must be a lowercase SHA-256 hex digest"
        )
    return value


def _json_value(value: Any) -> Any:
    if is_dataclass(value):
        return {field.name: _json_value(getattr(value, field.name)) for field in fields(value)}
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, datetime):
        normalized = value.astimezone(timezone.utc) if value.tzinfo else value.replace(tzinfo=timezone.utc)
        return normalized.isoformat().replace("+00:00", "Z")
    if isinstance(value, Mapping):
        if not all(isinstance(key, str) for key in value):
            raise EHSValidationError("EHS_NONCANONICAL_OBJECT_KEY", "JSON object keys must be strings")
        return {key: _json_value(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_json_value(item) for item in value]
    if isinstance(value, (set, frozenset)):
        return sorted((_json_value(item) for item in value), key=lambda item: canonical_json(item))
    if isinstance(value, bytes):
        return {"$bytes_sha256": hashlib.sha256(value).hexdigest(), "$length": len(value)}
    if value is None or isinstance(value, (str, int, bool)):
        return value
    if isinstance(value, float):
        if value != value or value in (float("inf"), float("-inf")):
            raise EHSValidationError("EHS_NONCANONICAL_NUMBER", "NaN and infinity are forbidden")
        return value
    raise TypeError(f"value of type {type(value).__name__} is not canonically serializable")


def canonical_json(value: Any) -> str:
    """Return the shared RFC 8785/JCS representation for EHS content binding."""

    try:
        return _shared_canonical_bytes(_json_value(value)).decode("utf-8")
    except ValueError as exc:
        raise EHSValidationError("EHS_NONCANONICAL_VALUE", str(exc)) from exc


def content_sha256(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def bundle_sha256(refs: Iterable["ObjectRef"]) -> str:
    """Bind an ordered bundle; callers sort first only when order is not semantic."""

    return content_sha256(tuple(refs))


def frozen_mapping(value: Mapping[str, Any] | None = None) -> Mapping[str, Any]:
    """Create a defensive, read-only shallow mapping.

    Domain records use tuples for nested collections.  This helper prevents the
    most common accidental mutation while keeping mapping-shaped policy inputs
    ergonomic.
    """

    return MappingProxyType(dict(value or {}))


@dataclass(frozen=True, slots=True, order=True)
class ObjectRef:
    kind: str
    object_id: str
    revision: int
    sha256: str

    def __post_init__(self) -> None:
        require_nonempty(self.kind, "kind")
        require_nonempty(self.object_id, "object_id")
        if self.revision < 1:
            raise EHSValidationError("EHS_INVALID_REVISION", "revision must be >= 1")
        require_sha256(self.sha256, "sha256")


@dataclass(frozen=True, slots=True)
class AppendReceipt:
    ref: ObjectRef
    predecessor_ref: ObjectRef | None
    committed_at: datetime
    sequence: int


@dataclass(frozen=True, slots=True)
class StoredRecord(Generic[T]):
    ref: ObjectRef
    predecessor_ref: ObjectRef | None
    value: T
    committed_at: datetime
    sequence: int


@dataclass(frozen=True, slots=True)
class ToolInvocationRecord:
    """Post-run canonical binding of a tool receipt to its exact AgentRun."""

    invocation_id: str
    revision: int
    agent_run_ref: ObjectRef
    tool_ref: ObjectRef
    input_sha256: str
    output_sha256: str
    started_at: datetime
    ended_at: datetime
    permission_snapshot_ref: ObjectRef
    status: str
    limitations: tuple[str, ...] = ()
    provenance_refs: tuple[ObjectRef, ...] = ()

    def __post_init__(self) -> None:
        require_nonempty(self.invocation_id, "invocation_id")
        if self.revision < 1:
            raise EHSValidationError("EHS_INVALID_REVISION", "tool invocation revision must be >= 1")
        require_sha256(self.input_sha256, "input_sha256")
        require_sha256(self.output_sha256, "output_sha256")
        if self.started_at.tzinfo is None or self.ended_at.tzinfo is None:
            raise EHSValidationError("EHS_NAIVE_TIME", "tool invocation times require offsets")
        if self.ended_at < self.started_at:
            raise EHSValidationError("EHS_TOOL_RECEIPT_TIME_INVALID", "tool invocation ended before start")
        if self.status not in {"PLANNED", "AUTHORIZED", "COMPLETED", "FAILED", "DENIED"}:
            raise EHSValidationError("EHS_TOOL_INVOCATION_STATUS_INVALID", self.status)


class AppendOnlyStore:
    """Thread-safe in-memory CAS/ledger semantics for EHS domain services.

    Durable adapters may replay the exported records into the common CAS.  The
    invariants enforced here are independent of persistence: exact predecessor,
    contiguous revision, content hash verification and no in-place rewriting.
    """

    def __init__(self) -> None:
        self._records: dict[tuple[str, str, int], StoredRecord[Any]] = {}
        self._latest: dict[tuple[str, str], ObjectRef] = {}
        self._sequence = 0
        self._lock = RLock()

    def append(
        self,
        *,
        kind: str,
        object_id: str,
        revision: int,
        value: T,
        predecessor_ref: ObjectRef | None = None,
    ) -> AppendReceipt:
        require_nonempty(kind, "kind")
        require_nonempty(object_id, "object_id")
        if revision < 1:
            raise EHSValidationError("EHS_INVALID_REVISION", "revision must be >= 1")
        digest = content_sha256(value)
        ref = ObjectRef(kind, object_id, revision, digest)
        key = (kind, object_id, revision)
        identity = (kind, object_id)
        with self._lock:
            existing = self._records.get(key)
            if existing is not None:
                if existing.ref == ref and existing.predecessor_ref == predecessor_ref:
                    return AppendReceipt(existing.ref, existing.predecessor_ref, existing.committed_at, existing.sequence)
                raise EHSConflictError("EHS_IMMUTABLE_CONFLICT", f"{kind}/{object_id}@{revision} already exists")

            current = self._latest.get(identity)
            if revision == 1:
                if predecessor_ref is not None or current is not None:
                    raise EHSConflictError("EHS_INVALID_PREDECESSOR", "revision 1 requires no predecessor")
            else:
                if current is None or predecessor_ref != current:
                    raise EHSConflictError(
                        "EHS_STALE_PREDECESSOR", "new revision must bind the exact current predecessor"
                    )
                if revision != current.revision + 1:
                    raise EHSConflictError("EHS_REVISION_GAP", "revisions must be contiguous")

            now = utc_now()
            self._sequence += 1
            record: StoredRecord[T] = StoredRecord(ref, predecessor_ref, value, now, self._sequence)
            self._records[key] = record
            self._latest[identity] = ref
            return AppendReceipt(ref, predecessor_ref, now, self._sequence)

    def resolve(self, ref: ObjectRef) -> Any:
        with self._lock:
            record = self._records.get((ref.kind, ref.object_id, ref.revision))
            if record is None:
                raise KeyError(ref)
            if record.ref.sha256 != ref.sha256 or content_sha256(record.value) != ref.sha256:
                raise EHSConflictError("EHS_CONTENT_HASH_MISMATCH", f"content binding failed for {ref}")
            return record.value

    def latest_ref(self, kind: str, object_id: str) -> ObjectRef | None:
        with self._lock:
            return self._latest.get((kind, object_id))

    def records(self, *, kind: str | None = None) -> tuple[StoredRecord[Any], ...]:
        with self._lock:
            records = sorted(self._records.values(), key=lambda record: record.sequence)
            if kind is not None:
                records = [record for record in records if record.ref.kind == kind]
            return tuple(records)

    def verify(self) -> None:
        for record in self.records():
            if content_sha256(record.value) != record.ref.sha256:
                raise EHSConflictError("EHS_CONTENT_HASH_MISMATCH", f"corrupt record {record.ref}")


def object_ref_for(kind: str, object_id: str, revision: int, value: Any) -> ObjectRef:
    """Return the authoritative ref for a value.

    Governed EHS kinds hash their validated WP01 canonical payload, exactly as
    ``EHSObjectStore`` persists it.  Non-governed external/compatibility values
    retain direct canonical-content hashing.  This prevents the former split
    where helpers emitted a domain-dataclass digest that the authoritative EHS
    ledger could never resolve.

    Command time never participates in this digest; immutable assessment and
    impact values carry their own recorded time.
    """

    from .validation.schemas import DOMAIN_TYPES, canonical_object_ref_for

    if kind in DOMAIN_TYPES:
        return canonical_object_ref_for(kind, object_id, revision, value)
    return ObjectRef(kind, object_id, revision, content_sha256(value))
