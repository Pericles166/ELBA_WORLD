from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from typing import Any, Callable, Mapping

from elba_world_runtime.canonical_json import canonical_bytes, canonical_sha256

from ..contracts import typed_ref_document
from ..protocol.errors import ControlError, ErrorDescriptor
from .append_log import AppendOnlyLog

_SECRET_KEYS = {"password", "secret", "token", "private_key", "credential", "authorization"}


def _redact(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: (
                "[REDACTED]"
                if key.lower() in _SECRET_KEYS or key.lower().endswith(("_token", "_secret", "_password", "_credential"))
                else _redact(item)
            )
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_redact(item) for item in value]
    return value


class AuditReceiptService:
    def __init__(
        self,
        log_path: str | Path,
        *,
        signer: Callable[[bytes], Mapping[str, Any]] | None = None,
        clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
    ) -> None:
        self.log = AppendOnlyLog(log_path)
        self.signer = signer
        self.clock = clock
        self._lock = RLock()
        self._tail_sha256: str | None = None
        for line in self.log.read_lines():
            value = json.loads(line.decode("utf-8", "strict"))
            unsigned = {key: item for key, item in value.items() if key not in {"content_sha256", "signature"}}
            if value.get("previous_receipt_sha256") != self._tail_sha256 or value.get("content_sha256") != canonical_sha256(unsigned):
                raise IOError("audit receipt hash chain mismatch")
            self._tail_sha256 = str(value["content_sha256"])

    def append(self, kind: str, payload: Mapping[str, Any], *, correlation_id: str) -> dict[str, Any]:
        with self._lock:
            unsigned = {
                "receipt_version": "3.0.0",
                "kind": kind,
                "correlation_id": correlation_id,
                "recorded_at": self.clock().isoformat(),
                "previous_receipt_sha256": self._tail_sha256,
                "payload": _redact(dict(payload)),
            }
            canonical = canonical_bytes(unsigned)
            digest = canonical_sha256(unsigned)
            receipt = {**unsigned, "content_sha256": digest, "signature": self.signer(canonical) if self.signer else None}
            line = canonical_bytes(receipt)
            offset = self.log.append(line)
            self._tail_sha256 = digest
        return {
            "ref_type": "object",
            "object_id": f"urn:elba:audit-receipt:{digest}",
            "revision_id": str(offset),
            "sha256": digest,
            "schema_sha256": None,
            "artifact_path_hint": None,
            "valid_time": None,
            "selector": None,
        }

    def query(self, request: Mapping[str, Any]) -> dict[str, Any]:
        page = request.get("page") if isinstance(request.get("page"), Mapping) else {}
        limit = min(max(int(page.get("limit", 100)), 1), 500)
        records: list[dict[str, Any]] = []
        previous: str | None = None
        for line in self.log.read_lines():
            value = json.loads(line.decode("utf-8", "strict"))
            if not isinstance(value, dict):
                raise IOError("audit log record is not an object")
            unsigned = {key: item for key, item in value.items() if key not in {"content_sha256", "signature"}}
            if value.get("previous_receipt_sha256") != previous or value.get("content_sha256") != canonical_sha256(unsigned):
                raise IOError("audit receipt hash chain mismatch")
            records.append(value)
            previous = str(value["content_sha256"])
        selected = records[-limit:]
        return {
            "status": "READY",
            "items": selected,
            "partial": len(selected) != len(records),
            "integrity_summary": "VERIFIED_APPEND_ONLY_RECEIPTS",
        }

    def resolve(self, reference: Mapping[str, Any], *, expected_kind: str | None = None) -> dict[str, Any]:
        """Resolve one exact durable receipt TypedRef and reverify its hash chain.

        The revision identifier is the append-only log byte offset.  A caller
        cannot substitute a receipt with the same payload, a different chain
        position, or a merely plausible audit URN.
        """

        try:
            exact = typed_ref_document(reference)
        except (ControlError, TypeError, ValueError) as exc:
            raise ControlError(
                ErrorDescriptor(
                    "EW-INTEGRITY-422-REFERENCE_BROKEN",
                    "REFERENCE_BROKEN",
                    "Validation receipt reference is not an exact canonical TypedRef.",
                )
            ) from exc
        previous: str | None = None
        selected: dict[str, Any] | None = None
        for offset, line in self.log.read_entries():
            value = json.loads(line.decode("utf-8", "strict"))
            if not isinstance(value, dict):
                raise IOError("audit log record is not an object")
            unsigned = {key: item for key, item in value.items() if key not in {"content_sha256", "signature"}}
            digest = canonical_sha256(unsigned)
            if value.get("previous_receipt_sha256") != previous or value.get("content_sha256") != digest:
                raise IOError("audit receipt hash chain mismatch")
            if (
                exact["object_id"] == f"urn:elba:audit-receipt:{digest}"
                and exact["revision_id"] == str(offset)
                and exact["sha256"] == digest
            ):
                selected = value
            previous = digest
        if selected is None or (expected_kind is not None and selected.get("kind") != expected_kind):
            raise ControlError(
                ErrorDescriptor(
                    "EW-INTEGRITY-422-REFERENCE_BROKEN",
                    "REFERENCE_BROKEN",
                    "Validation receipt is absent, has the wrong kind, or is not bound to this durable audit chain.",
                )
            )
        return selected
