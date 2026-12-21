from __future__ import annotations

from collections.abc import Mapping
from dataclasses import fields, is_dataclass
from datetime import datetime, timezone
from enum import Enum
import importlib
import json
from pathlib import Path
import sqlite3
from threading import RLock
from typing import Any

from ..core import (
    AppendOnlyStore,
    AppendReceipt,
    EHSConflictError,
    EHSValidationError,
    ObjectRef,
    StoredRecord,
    canonical_json,
    content_sha256,
    require_nonempty,
    utc_now,
)

_ACTIVITY_OUTPUT_SCHEMA_ID = "urn:elba:ehs:cas:activity-output:v1"
_TOOL_RECEIPT_SCHEMA_ID = "urn:elba:ehs:cas:tool-receipt:v1"


class EHSObjectStore(AppendOnlyStore):
    """Governed in-memory EHS CAS with typed rebuildable projections.

    The authoritative hash and ledger payload are the exact canonical WP01
    document.  The Python domain value is retained as a query/workflow
    projection and has an independent digest so two lossy projections cannot
    collide silently.  ``append`` performs canonical validation itself; callers
    cannot bypass the command service and create an authoritative unvalidated
    EHS object.
    """

    def __init__(self) -> None:
        super().__init__()
        self._domain_projections: dict[tuple[str, str, int], Any] = {}
        self._domain_sha256: dict[tuple[str, str, int], str] = {}
        self._contract_bindings: dict[tuple[str, str, int], Any] = {}
        self._activity_output_keys: set[tuple[str, str, int]] = set()
        self._tool_receipt_keys: set[tuple[str, str, int]] = set()

    @staticmethod
    def _verify_binding(kind: str, binding: Any) -> dict[str, Any]:
        from ..validation.schemas import canonical_schema_id, validate_canonical_document

        expected_schema = canonical_schema_id(kind)
        if getattr(binding, "schema_id", None) != expected_schema:
            raise EHSValidationError(
                "EHS_CANONICAL_SCHEMA_KIND_MISMATCH",
                f"{kind} requires {expected_schema}",
            )
        payload = binding.payload_dict()
        independently_validated = validate_canonical_document(expected_schema, payload)
        if independently_validated != binding:
            raise EHSValidationError(
                "EHS_CANONICAL_BINDING_MISMATCH",
                "binding does not match independently validated canonical content",
            )
        return payload

    def append(
        self,
        *,
        kind: str,
        object_id: str,
        revision: int,
        value: Any,
        predecessor_ref: ObjectRef | None = None,
    ) -> AppendReceipt:
        from ..validation.schemas import validate_domain_identity, validate_domain_object

        validate_domain_identity(kind, value, object_id=object_id, revision=revision)
        validation_time = utc_now()
        binding = validate_domain_object(kind, value, operation="append", at=validation_time)
        return self.append_canonical(
            kind=kind,
            object_id=object_id,
            revision=revision,
            value=value,
            canonical_binding=binding,
            operation="append",
            at=validation_time,
            predecessor_ref=predecessor_ref,
        )

    def append_canonical(
        self,
        *,
        kind: str,
        object_id: str,
        revision: int,
        value: Any,
        canonical_binding: Any,
        operation: str,
        at: datetime,
        predecessor_ref: ObjectRef | None = None,
    ) -> AppendReceipt:
        from ..validation.schemas import validate_domain_identity, validate_domain_object

        validate_domain_identity(kind, value, object_id=object_id, revision=revision)
        independently_projected = validate_domain_object(
            kind, value, operation=operation, at=at
        )
        if independently_projected != canonical_binding:
            raise EHSValidationError(
                "EHS_CANONICAL_DOMAIN_BINDING_MISMATCH",
                "canonical payload is not the exact projection of the typed value",
            )
        canonical_payload = self._verify_binding(kind, canonical_binding)
        key = (kind, object_id, revision)
        domain_digest = content_sha256(value)
        with self._lock:
            existing_domain_digest = self._domain_sha256.get(key)
            if existing_domain_digest is not None and existing_domain_digest != domain_digest:
                raise EHSConflictError(
                    "EHS_DOMAIN_PROJECTION_CONFLICT",
                    f"{kind}/{object_id}@{revision} has another typed projection",
                )
            receipt = super().append(
                kind=kind,
                object_id=object_id,
                revision=revision,
                value=canonical_payload,
                predecessor_ref=predecessor_ref,
            )
            if receipt.ref.sha256 != canonical_binding.payload_sha256:
                raise EHSConflictError(
                    "EHS_CANONICAL_BINDING_HASH_MISMATCH", str(receipt.ref)
                )
            self._domain_projections[key] = value
            self._domain_sha256[key] = domain_digest
            self._contract_bindings[key] = canonical_binding
            return receipt

    def append_activity_output(self, *, expected_ref: ObjectRef, value: Any) -> AppendReceipt:
        """Append an exact AgentRun output blob to the governed CAS.

        Output blobs are not EHS objects and therefore do not impersonate an
        EHS JSON schema.  Their only admission path requires the exact ref
        already declared by ``AgentRun.output_refs``; the persisted hash is the
        canonical output payload hash itself.
        """

        if expected_ref.kind != "agent-output" or expected_ref.revision != 1:
            raise EHSValidationError(
                "EHS_ACTIVITY_OUTPUT_REF_INVALID", "agent-output revision 1 required"
            )
        if content_sha256(value) != expected_ref.sha256:
            raise EHSValidationError("EHS_AGENT_OUTPUT_HASH_MISMATCH", expected_ref.object_id)
        key = (expected_ref.kind, expected_ref.object_id, expected_ref.revision)
        with self._lock:
            receipt = super().append(
                kind=expected_ref.kind,
                object_id=expected_ref.object_id,
                revision=expected_ref.revision,
                value=value,
            )
            if receipt.ref != expected_ref:
                raise EHSConflictError("EHS_AGENT_OUTPUT_HASH_MISMATCH", expected_ref.object_id)
            self._activity_output_keys.add(key)
            return receipt

    def append_tool_receipt(self, *, expected_ref: ObjectRef, value: Any) -> AppendReceipt:
        """Persist the pre-run tool receipt that an AgentRun references.

        This is immutable receipt CAS, not a second authoritative EHS object.
        A canonical ToolInvocationRecord is derived only after the AgentRun has
        an exact ref, avoiding an impossible circular content-hash dependency.
        """

        from ..identity.tools import ToolReceipt

        if (
            type(value) is not ToolReceipt
            or expected_ref.kind != "tool-call-receipt"
            or expected_ref.revision != 1
            or value.ref != expected_ref
            or content_sha256(value) != expected_ref.sha256
        ):
            raise EHSValidationError(
                "EHS_TOOL_RECEIPT_REF_INVALID",
                "exact tool-call-receipt revision 1 content is required",
            )
        key = (expected_ref.kind, expected_ref.object_id, expected_ref.revision)
        with self._lock:
            receipt = super().append(
                kind=expected_ref.kind,
                object_id=expected_ref.object_id,
                revision=expected_ref.revision,
                value=value,
            )
            if receipt.ref != expected_ref:
                raise EHSConflictError("EHS_TOOL_RECEIPT_HASH_MISMATCH", expected_ref.object_id)
            self._tool_receipt_keys.add(key)
            return receipt

    def resolve_canonical(self, ref: ObjectRef) -> dict[str, Any]:
        if (ref.kind, ref.object_id, ref.revision) in self._activity_output_keys:
            raise EHSValidationError(
                "EHS_ACTIVITY_OUTPUT_NOT_OBJECT", "use resolve_activity_output"
            )
        if (ref.kind, ref.object_id, ref.revision) in self._tool_receipt_keys:
            raise EHSValidationError(
                "EHS_TOOL_RECEIPT_NOT_OBJECT", "use resolve_tool_receipt"
            )
        value = super().resolve(ref)
        if not isinstance(value, dict):
            raise EHSConflictError("EHS_CANONICAL_PAYLOAD_NOT_OBJECT", str(ref))
        return value

    def resolve_activity_output(self, ref: ObjectRef) -> Any:
        key = (ref.kind, ref.object_id, ref.revision)
        with self._lock:
            if key not in self._activity_output_keys:
                raise KeyError(ref)
        return super().resolve(ref)

    def resolve_tool_receipt(self, ref: ObjectRef) -> Any:
        from ..identity.tools import ToolReceipt

        key = (ref.kind, ref.object_id, ref.revision)
        with self._lock:
            if key not in self._tool_receipt_keys:
                raise KeyError(ref)
        value = super().resolve(ref)
        if type(value) is not ToolReceipt or value.ref != ref:
            raise EHSConflictError("EHS_TOOL_RECEIPT_BINDING_MISMATCH", str(ref))
        return value

    def resolve(self, ref: ObjectRef) -> Any:
        if (ref.kind, ref.object_id, ref.revision) in self._activity_output_keys:
            return self.resolve_activity_output(ref)
        if (ref.kind, ref.object_id, ref.revision) in self._tool_receipt_keys:
            return self.resolve_tool_receipt(ref)
        self.resolve_canonical(ref)
        key = (ref.kind, ref.object_id, ref.revision)
        with self._lock:
            try:
                value = self._domain_projections[key]
                expected = self._domain_sha256[key]
            except KeyError as exc:
                raise EHSConflictError(
                    "EHS_DOMAIN_PROJECTION_MISSING", str(ref)
                ) from exc
        if content_sha256(value) != expected:
            raise EHSConflictError("EHS_DOMAIN_PROJECTION_HASH_MISMATCH", str(ref))
        return value

    def contract_binding(self, ref: ObjectRef) -> Any:
        self.resolve_canonical(ref)
        key = (ref.kind, ref.object_id, ref.revision)
        with self._lock:
            try:
                return self._contract_bindings[key]
            except KeyError as exc:
                raise EHSConflictError("EHS_CANONICAL_BINDING_MISSING", str(ref)) from exc

    def canonical_records(self, *, kind: str | None = None) -> tuple[StoredRecord[Any], ...]:
        return super().records(kind=kind)

    def records(self, *, kind: str | None = None) -> tuple[StoredRecord[Any], ...]:
        projected: list[StoredRecord[Any]] = []
        for record in self.canonical_records(kind=kind):
            projected.append(
                StoredRecord(
                    record.ref,
                    record.predecessor_ref,
                    self.resolve(record.ref),
                    record.committed_at,
                    record.sequence,
                )
            )
        return tuple(projected)

    def verify(self) -> None:
        for record in self.canonical_records():
            if (record.ref.kind, record.ref.object_id, record.ref.revision) in self._activity_output_keys:
                self.resolve_activity_output(record.ref)
                continue
            if (record.ref.kind, record.ref.object_id, record.ref.revision) in self._tool_receipt_keys:
                self.resolve_tool_receipt(record.ref)
                continue
            canonical_payload = self.resolve_canonical(record.ref)
            binding = self.contract_binding(record.ref)
            if content_sha256(canonical_payload) != binding.payload_sha256:
                raise EHSConflictError("EHS_CANONICAL_BINDING_HASH_MISMATCH", str(record.ref))
            self.resolve(record.ref)


def _type_name(value: Any) -> str:
    return f"{value.__class__.__module__}:{value.__class__.__qualname__}"


def _encode_typed(value: Any) -> Any:
    if isinstance(value, Enum):
        return {"$enum": _type_name(value), "value": _encode_typed(value.value)}
    if is_dataclass(value):
        return {
            "$type": _type_name(value),
            "$fields": {field.name: _encode_typed(getattr(value, field.name)) for field in fields(value)},
        }
    if isinstance(value, datetime):
        normalized = value.astimezone(timezone.utc) if value.tzinfo else value.replace(tzinfo=timezone.utc)
        return {"$datetime": normalized.isoformat().replace("+00:00", "Z")}
    if isinstance(value, tuple):
        return {"$tuple": [_encode_typed(item) for item in value]}
    if isinstance(value, Mapping):
        return {"$mapping": [[str(key), _encode_typed(item)] for key, item in sorted(value.items())]}
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    raise EHSValidationError("EHS_PERSISTENCE_TYPE_UNSUPPORTED", type(value).__name__)


def _resolve_type(name: str) -> type[Any]:
    module_name, separator, qualified_name = name.partition(":")
    if not separator or not (module_name == "elba_ehs" or module_name.startswith("elba_ehs.")):
        raise EHSValidationError("EHS_PERSISTENCE_TYPE_FORBIDDEN", name)
    module = importlib.import_module(module_name)
    value: Any = module
    for component in qualified_name.split("."):
        value = getattr(value, component)
    if not isinstance(value, type):
        raise EHSValidationError("EHS_PERSISTENCE_TYPE_INVALID", name)
    return value


def _decode_typed(value: Any) -> Any:
    if not isinstance(value, dict):
        return value
    if "$datetime" in value:
        return datetime.fromisoformat(value["$datetime"].replace("Z", "+00:00"))
    if "$tuple" in value:
        return tuple(_decode_typed(item) for item in value["$tuple"])
    if "$mapping" in value:
        return {key: _decode_typed(item) for key, item in value["$mapping"]}
    if "$enum" in value:
        enum_type = _resolve_type(value["$enum"])
        return enum_type(_decode_typed(value["value"]))
    if "$type" in value:
        object_type = _resolve_type(value["$type"])
        field_values = {key: _decode_typed(item) for key, item in value["$fields"].items()}
        return object_type(**field_values)
    return {key: _decode_typed(item) for key, item in value.items()}


class SQLiteEHSObjectStore:
    """Durable append-only EHS ledger with typed, content-verified replay.

    The database stores a restricted type-tagged representation for rehydration
    and the independent canonical content JSON/hash used for verification.  It
    will only import classes from ``elba_ehs`` while decoding, preventing a
    ledger payload from selecting arbitrary Python constructors.
    """

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path).resolve()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._connection = sqlite3.connect(self.path, isolation_level=None, check_same_thread=False)
        self._connection.row_factory = sqlite3.Row
        self._lock = RLock()
        self._connection.execute("PRAGMA synchronous=FULL")
        self._connection.execute(
            """
            CREATE TABLE IF NOT EXISTS ehs_records (
                sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                kind TEXT NOT NULL,
                object_id TEXT NOT NULL,
                revision INTEGER NOT NULL CHECK (revision >= 1),
                sha256 TEXT NOT NULL,
                predecessor_kind TEXT,
                predecessor_object_id TEXT,
                predecessor_revision INTEGER,
                predecessor_sha256 TEXT,
                typed_payload TEXT NOT NULL,
                domain_sha256 TEXT,
                canonical_payload TEXT NOT NULL,
                canonical_schema_id TEXT,
                canonical_schema_sha256 TEXT,
                committed_at TEXT NOT NULL,
                UNIQUE(kind, object_id, revision)
            )
            """
        )
        columns = {
            row["name"]
            for row in self._connection.execute("PRAGMA table_info(ehs_records)").fetchall()
        }
        for name, declaration in (
            ("domain_sha256", "TEXT"),
            ("canonical_schema_id", "TEXT"),
            ("canonical_schema_sha256", "TEXT"),
        ):
            if name not in columns:
                self._connection.execute(
                    f"ALTER TABLE ehs_records ADD COLUMN {name} {declaration}"
                )

    def close(self) -> None:
        self._connection.close()

    def __enter__(self) -> "SQLiteEHSObjectStore":
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        self.close()

    @staticmethod
    def _row_ref(row: sqlite3.Row) -> ObjectRef:
        return ObjectRef(row["kind"], row["object_id"], row["revision"], row["sha256"])

    @staticmethod
    def _row_predecessor(row: sqlite3.Row) -> ObjectRef | None:
        if row["predecessor_kind"] is None:
            return None
        return ObjectRef(
            row["predecessor_kind"],
            row["predecessor_object_id"],
            row["predecessor_revision"],
            row["predecessor_sha256"],
        )

    def append(
        self,
        *,
        kind: str,
        object_id: str,
        revision: int,
        value: Any,
        predecessor_ref: ObjectRef | None = None,
    ) -> AppendReceipt:
        from ..validation.schemas import validate_domain_identity, validate_domain_object

        validate_domain_identity(kind, value, object_id=object_id, revision=revision)
        validation_time = utc_now()
        binding = validate_domain_object(kind, value, operation="append", at=validation_time)
        return self.append_canonical(
            kind=kind,
            object_id=object_id,
            revision=revision,
            value=value,
            canonical_binding=binding,
            operation="append",
            at=validation_time,
            predecessor_ref=predecessor_ref,
        )

    def append_canonical(
        self,
        *,
        kind: str,
        object_id: str,
        revision: int,
        value: Any,
        canonical_binding: Any,
        operation: str,
        at: datetime,
        predecessor_ref: ObjectRef | None = None,
    ) -> AppendReceipt:
        from ..validation.schemas import (
            canonical_schema_id,
            validate_canonical_document,
            validate_domain_identity,
            validate_domain_object,
        )

        require_nonempty(kind, "kind")
        require_nonempty(object_id, "object_id")
        if revision < 1:
            raise EHSValidationError("EHS_INVALID_REVISION", "revision must be >= 1")
        validate_domain_identity(kind, value, object_id=object_id, revision=revision)
        independently_projected = validate_domain_object(
            kind, value, operation=operation, at=at
        )
        if independently_projected != canonical_binding:
            raise EHSValidationError(
                "EHS_CANONICAL_DOMAIN_BINDING_MISMATCH",
                "canonical payload is not the exact projection of the typed value",
            )
        expected_schema = canonical_schema_id(kind)
        if getattr(canonical_binding, "schema_id", None) != expected_schema:
            raise EHSValidationError(
                "EHS_CANONICAL_SCHEMA_KIND_MISMATCH", f"{kind} requires {expected_schema}"
            )
        canonical_document = canonical_binding.payload_dict()
        if validate_canonical_document(expected_schema, canonical_document) != canonical_binding:
            raise EHSValidationError(
                "EHS_CANONICAL_BINDING_MISMATCH", "canonical binding failed independent validation"
            )
        digest = canonical_binding.payload_sha256
        domain_digest = content_sha256(value)
        ref = ObjectRef(kind, object_id, revision, digest)
        typed_payload = json.dumps(_encode_typed(value), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        canonical_payload = canonical_binding.canonical_payload
        now = utc_now()
        with self._lock:
            self._connection.execute("BEGIN IMMEDIATE")
            try:
                existing = self._connection.execute(
                    "SELECT * FROM ehs_records WHERE kind=? AND object_id=? AND revision=?",
                    (kind, object_id, revision),
                ).fetchone()
                if existing is not None:
                    existing_ref = self._row_ref(existing)
                    existing_predecessor = self._row_predecessor(existing)
                    if (
                        existing_ref == ref
                        and existing_predecessor == predecessor_ref
                        and existing["domain_sha256"] == domain_digest
                        and existing["canonical_schema_id"] == canonical_binding.schema_id
                        and existing["canonical_schema_sha256"] == canonical_binding.schema_sha256
                        and existing["canonical_payload"] == canonical_payload
                        and existing["typed_payload"] == typed_payload
                    ):
                        self._connection.execute("COMMIT")
                        return AppendReceipt(
                            existing_ref,
                            existing_predecessor,
                            datetime.fromisoformat(existing["committed_at"].replace("Z", "+00:00")),
                            existing["sequence"],
                        )
                    raise EHSConflictError("EHS_IMMUTABLE_CONFLICT", f"{kind}/{object_id}@{revision} already exists")
                latest = self._connection.execute(
                    "SELECT * FROM ehs_records WHERE kind=? AND object_id=? ORDER BY revision DESC LIMIT 1",
                    (kind, object_id),
                ).fetchone()
                if revision == 1:
                    if predecessor_ref is not None or latest is not None:
                        raise EHSConflictError("EHS_INVALID_PREDECESSOR", "revision 1 requires no predecessor")
                else:
                    if latest is None or self._row_ref(latest) != predecessor_ref:
                        raise EHSConflictError("EHS_STALE_PREDECESSOR", "new revision must bind exact current predecessor")
                    if revision != latest["revision"] + 1:
                        raise EHSConflictError("EHS_REVISION_GAP", "revisions must be contiguous")
                predecessor_values = (
                    (None, None, None, None)
                    if predecessor_ref is None
                    else (
                        predecessor_ref.kind,
                        predecessor_ref.object_id,
                        predecessor_ref.revision,
                        predecessor_ref.sha256,
                    )
                )
                cursor = self._connection.execute(
                    """
                    INSERT INTO ehs_records (
                        kind, object_id, revision, sha256,
                        predecessor_kind, predecessor_object_id, predecessor_revision, predecessor_sha256,
                        typed_payload, domain_sha256, canonical_payload,
                        canonical_schema_id, canonical_schema_sha256, committed_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        kind,
                        object_id,
                        revision,
                        digest,
                        *predecessor_values,
                        typed_payload,
                        domain_digest,
                        canonical_payload,
                        canonical_binding.schema_id,
                        canonical_binding.schema_sha256,
                        now.isoformat().replace("+00:00", "Z"),
                    ),
                )
                sequence = int(cursor.lastrowid)
                self._connection.execute("COMMIT")
                return AppendReceipt(ref, predecessor_ref, now, sequence)
            except Exception:
                if self._connection.in_transaction:
                    self._connection.execute("ROLLBACK")
                raise

    def append_activity_output(self, *, expected_ref: ObjectRef, value: Any) -> AppendReceipt:
        if expected_ref.kind != "agent-output" or expected_ref.revision != 1:
            raise EHSValidationError(
                "EHS_ACTIVITY_OUTPUT_REF_INVALID", "agent-output revision 1 required"
            )
        digest = content_sha256(value)
        if digest != expected_ref.sha256:
            raise EHSValidationError("EHS_AGENT_OUTPUT_HASH_MISMATCH", expected_ref.object_id)
        typed_payload = json.dumps(
            _encode_typed(value), ensure_ascii=False, sort_keys=True, separators=(",", ":")
        )
        canonical_payload = canonical_json(value)
        schema_sha256 = content_sha256({"schema_id": _ACTIVITY_OUTPUT_SCHEMA_ID})
        now = utc_now()
        with self._lock:
            self._connection.execute("BEGIN IMMEDIATE")
            try:
                existing = self._connection.execute(
                    "SELECT * FROM ehs_records WHERE kind=? AND object_id=? AND revision=1",
                    (expected_ref.kind, expected_ref.object_id),
                ).fetchone()
                if existing is not None:
                    if (
                        self._row_ref(existing) == expected_ref
                        and existing["typed_payload"] == typed_payload
                        and existing["canonical_payload"] == canonical_payload
                        and existing["domain_sha256"] == digest
                        and existing["canonical_schema_id"] == _ACTIVITY_OUTPUT_SCHEMA_ID
                    ):
                        self._connection.execute("COMMIT")
                        return AppendReceipt(
                            expected_ref,
                            None,
                            datetime.fromisoformat(existing["committed_at"].replace("Z", "+00:00")),
                            existing["sequence"],
                        )
                    raise EHSConflictError(
                        "EHS_IMMUTABLE_CONFLICT", f"agent-output/{expected_ref.object_id}@1 already exists"
                    )
                cursor = self._connection.execute(
                    """
                    INSERT INTO ehs_records (
                        kind, object_id, revision, sha256,
                        predecessor_kind, predecessor_object_id, predecessor_revision, predecessor_sha256,
                        typed_payload, domain_sha256, canonical_payload,
                        canonical_schema_id, canonical_schema_sha256, committed_at
                    ) VALUES (?, ?, 1, ?, NULL, NULL, NULL, NULL, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        expected_ref.kind,
                        expected_ref.object_id,
                        digest,
                        typed_payload,
                        digest,
                        canonical_payload,
                        _ACTIVITY_OUTPUT_SCHEMA_ID,
                        schema_sha256,
                        now.isoformat().replace("+00:00", "Z"),
                    ),
                )
                sequence = int(cursor.lastrowid)
                self._connection.execute("COMMIT")
                return AppendReceipt(expected_ref, None, now, sequence)
            except Exception:
                if self._connection.in_transaction:
                    self._connection.execute("ROLLBACK")
                raise

    def append_tool_receipt(self, *, expected_ref: ObjectRef, value: Any) -> AppendReceipt:
        from ..identity.tools import ToolReceipt

        if (
            type(value) is not ToolReceipt
            or expected_ref.kind != "tool-call-receipt"
            or expected_ref.revision != 1
            or value.ref != expected_ref
            or content_sha256(value) != expected_ref.sha256
        ):
            raise EHSValidationError(
                "EHS_TOOL_RECEIPT_REF_INVALID",
                "exact tool-call-receipt revision 1 content is required",
            )
        digest = expected_ref.sha256
        typed_payload = json.dumps(
            _encode_typed(value), ensure_ascii=False, sort_keys=True, separators=(",", ":")
        )
        canonical_payload = canonical_json(value)
        schema_sha256 = content_sha256({"schema_id": _TOOL_RECEIPT_SCHEMA_ID})
        now = utc_now()
        with self._lock:
            self._connection.execute("BEGIN IMMEDIATE")
            try:
                existing = self._connection.execute(
                    "SELECT * FROM ehs_records WHERE kind=? AND object_id=? AND revision=1",
                    (expected_ref.kind, expected_ref.object_id),
                ).fetchone()
                if existing is not None:
                    if (
                        self._row_ref(existing) == expected_ref
                        and existing["typed_payload"] == typed_payload
                        and existing["canonical_payload"] == canonical_payload
                        and existing["domain_sha256"] == digest
                        and existing["canonical_schema_id"] == _TOOL_RECEIPT_SCHEMA_ID
                    ):
                        self._connection.execute("COMMIT")
                        return AppendReceipt(
                            expected_ref,
                            None,
                            datetime.fromisoformat(existing["committed_at"].replace("Z", "+00:00")),
                            existing["sequence"],
                        )
                    raise EHSConflictError(
                        "EHS_IMMUTABLE_CONFLICT",
                        f"tool-call-receipt/{expected_ref.object_id}@1 already exists",
                    )
                cursor = self._connection.execute(
                    """
                    INSERT INTO ehs_records (
                        kind, object_id, revision, sha256,
                        predecessor_kind, predecessor_object_id, predecessor_revision, predecessor_sha256,
                        typed_payload, domain_sha256, canonical_payload,
                        canonical_schema_id, canonical_schema_sha256, committed_at
                    ) VALUES (?, ?, 1, ?, NULL, NULL, NULL, NULL, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        expected_ref.kind,
                        expected_ref.object_id,
                        digest,
                        typed_payload,
                        digest,
                        canonical_payload,
                        _TOOL_RECEIPT_SCHEMA_ID,
                        schema_sha256,
                        now.isoformat().replace("+00:00", "Z"),
                    ),
                )
                sequence = int(cursor.lastrowid)
                self._connection.execute("COMMIT")
                return AppendReceipt(expected_ref, None, now, sequence)
            except Exception:
                if self._connection.in_transaction:
                    self._connection.execute("ROLLBACK")
                raise

    def resolve_canonical(self, ref: ObjectRef) -> dict[str, Any]:
        from ..validation.schemas import validate_canonical_document

        with self._lock:
            row = self._connection.execute(
                "SELECT * FROM ehs_records WHERE kind=? AND object_id=? AND revision=?",
                (ref.kind, ref.object_id, ref.revision),
            ).fetchone()
        if row is None:
            raise KeyError(ref)
        if self._row_ref(row) != ref:
            raise EHSConflictError("EHS_CONTENT_HASH_MISMATCH", f"content binding failed for {ref}")
        if row["canonical_schema_id"] == _ACTIVITY_OUTPUT_SCHEMA_ID:
            raise EHSValidationError(
                "EHS_ACTIVITY_OUTPUT_NOT_OBJECT", "use resolve_activity_output"
            )
        if row["canonical_schema_id"] == _TOOL_RECEIPT_SCHEMA_ID:
            raise EHSValidationError(
                "EHS_TOOL_RECEIPT_NOT_OBJECT", "use resolve_tool_receipt"
            )
        if not row["canonical_schema_id"] or not row["canonical_schema_sha256"]:
            raise EHSConflictError("EHS_CANONICAL_BINDING_MISSING", str(ref))
        document = json.loads(row["canonical_payload"])
        binding = validate_canonical_document(row["canonical_schema_id"], document)
        if (
            binding.payload_sha256 != ref.sha256
            or binding.schema_sha256 != row["canonical_schema_sha256"]
            or binding.canonical_payload != row["canonical_payload"]
        ):
            raise EHSConflictError("EHS_CANONICAL_BINDING_HASH_MISMATCH", str(ref))
        return document

    def resolve_activity_output(self, ref: ObjectRef) -> Any:
        with self._lock:
            row = self._connection.execute(
                "SELECT * FROM ehs_records WHERE kind=? AND object_id=? AND revision=?",
                (ref.kind, ref.object_id, ref.revision),
            ).fetchone()
        if row is None:
            raise KeyError(ref)
        if self._row_ref(row) != ref or row["canonical_schema_id"] != _ACTIVITY_OUTPUT_SCHEMA_ID:
            raise EHSConflictError("EHS_ACTIVITY_OUTPUT_BINDING_MISMATCH", str(ref))
        value = _decode_typed(json.loads(row["typed_payload"]))
        if (
            content_sha256(value) != ref.sha256
            or canonical_json(value) != row["canonical_payload"]
            or row["domain_sha256"] != ref.sha256
        ):
            raise EHSConflictError("EHS_AGENT_OUTPUT_HASH_MISMATCH", ref.object_id)
        return value

    def resolve_tool_receipt(self, ref: ObjectRef) -> Any:
        from ..identity.tools import ToolReceipt

        with self._lock:
            row = self._connection.execute(
                "SELECT * FROM ehs_records WHERE kind=? AND object_id=? AND revision=?",
                (ref.kind, ref.object_id, ref.revision),
            ).fetchone()
        if row is None:
            raise KeyError(ref)
        if self._row_ref(row) != ref or row["canonical_schema_id"] != _TOOL_RECEIPT_SCHEMA_ID:
            raise EHSConflictError("EHS_TOOL_RECEIPT_BINDING_MISMATCH", str(ref))
        value = _decode_typed(json.loads(row["typed_payload"]))
        if (
            type(value) is not ToolReceipt
            or value.ref != ref
            or content_sha256(value) != ref.sha256
            or canonical_json(value) != row["canonical_payload"]
            or row["domain_sha256"] != ref.sha256
        ):
            raise EHSConflictError("EHS_TOOL_RECEIPT_HASH_MISMATCH", ref.object_id)
        return value

    def contract_binding(self, ref: ObjectRef) -> Any:
        from ..validation.schemas import validate_canonical_document

        document = self.resolve_canonical(ref)
        with self._lock:
            row = self._connection.execute(
                "SELECT canonical_schema_id FROM ehs_records WHERE kind=? AND object_id=? AND revision=?",
                (ref.kind, ref.object_id, ref.revision),
            ).fetchone()
        return validate_canonical_document(row["canonical_schema_id"], document)

    def resolve(self, ref: ObjectRef) -> Any:
        with self._lock:
            row = self._connection.execute(
                "SELECT * FROM ehs_records WHERE kind=? AND object_id=? AND revision=?",
                (ref.kind, ref.object_id, ref.revision),
            ).fetchone()
        if row is None:
            raise KeyError(ref)
        if self._row_ref(row) != ref:
            raise EHSConflictError("EHS_CONTENT_HASH_MISMATCH", f"content binding failed for {ref}")
        if row["canonical_schema_id"] == _ACTIVITY_OUTPUT_SCHEMA_ID:
            return self.resolve_activity_output(ref)
        if row["canonical_schema_id"] == _TOOL_RECEIPT_SCHEMA_ID:
            return self.resolve_tool_receipt(ref)
        self.resolve_canonical(ref)
        if row["domain_sha256"] is None:
            raise EHSConflictError("EHS_DOMAIN_PROJECTION_MISSING", str(ref))
        value = _decode_typed(json.loads(row["typed_payload"]))
        if content_sha256(value) != row["domain_sha256"]:
            raise EHSConflictError("EHS_DOMAIN_PROJECTION_HASH_MISMATCH", str(ref))
        return value

    def latest_ref(self, kind: str, object_id: str) -> ObjectRef | None:
        with self._lock:
            row = self._connection.execute(
                "SELECT * FROM ehs_records WHERE kind=? AND object_id=? ORDER BY revision DESC LIMIT 1",
                (kind, object_id),
            ).fetchone()
        return None if row is None else self._row_ref(row)

    def records(self, *, kind: str | None = None) -> tuple[StoredRecord[Any], ...]:
        query = "SELECT * FROM ehs_records"
        parameters: tuple[Any, ...] = ()
        if kind is not None:
            query += " WHERE kind=?"
            parameters = (kind,)
        query += " ORDER BY sequence"
        with self._lock:
            rows = self._connection.execute(query, parameters).fetchall()
        records: list[StoredRecord[Any]] = []
        for row in rows:
            ref = self._row_ref(row)
            value = self.resolve(ref)
            records.append(
                StoredRecord(
                    ref,
                    self._row_predecessor(row),
                    value,
                    datetime.fromisoformat(row["committed_at"].replace("Z", "+00:00")),
                    row["sequence"],
                )
            )
        return tuple(records)

    def verify(self) -> None:
        for record in self.records():
            with self._lock:
                row = self._connection.execute(
                    "SELECT canonical_schema_id FROM ehs_records WHERE kind=? AND object_id=? AND revision=?",
                    (record.ref.kind, record.ref.object_id, record.ref.revision),
                ).fetchone()
            if row["canonical_schema_id"] == _ACTIVITY_OUTPUT_SCHEMA_ID:
                self.resolve_activity_output(record.ref)
                continue
            if row["canonical_schema_id"] == _TOOL_RECEIPT_SCHEMA_ID:
                self.resolve_tool_receipt(record.ref)
                continue
            self.resolve_canonical(record.ref)
            self.resolve(record.ref)
