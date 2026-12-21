"""Durable, append-only command idempotency ledger."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from threading import RLock

from elba_world_runtime.canonical_json import canonical_bytes, canonical_sha256

from ..audit.append_log import AppendOnlyLog
from ..protocol.messages import CommandResult


@dataclass(frozen=True, slots=True)
class IdempotencyRecord:
    key: str
    binding_sha256: str
    result: CommandResult
    record_sha256: str


class DurableIdempotencyStore:
    def __init__(self, path: str | Path) -> None:
        self.log = AppendOnlyLog(path)
        self._lock = RLock()
        self._records: dict[str, IdempotencyRecord] = {}
        self._tail_sha256: str | None = None
        self._reload()

    def _reload(self) -> None:
        records: dict[str, IdempotencyRecord] = {}
        previous: str | None = None
        for raw in self.log.read_lines():
            document = json.loads(raw.decode("utf-8", "strict"))
            unsigned = {name: item for name, item in document.items() if name != "record_sha256"}
            if document.get("previous_record_sha256") != previous or document.get("record_sha256") != canonical_sha256(unsigned):
                raise IOError("idempotency ledger hash chain mismatch")
            result = CommandResult.from_dict(document["result"])
            record = IdempotencyRecord(
                key=str(document["idempotency_key"]),
                binding_sha256=str(document["binding_sha256"]),
                result=result,
                record_sha256=str(document["record_sha256"]),
            )
            if record.key in records:
                raise IOError("duplicate idempotency key in durable ledger")
            records[record.key] = record
            previous = record.record_sha256
        self._records = records
        self._tail_sha256 = previous

    def get(self, key: str) -> IdempotencyRecord | None:
        with self._lock:
            return self._records.get(key)

    def put(self, key: str, binding_sha256: str, result: CommandResult) -> IdempotencyRecord:
        with self._lock:
            existing = self._records.get(key)
            if existing is not None:
                if existing.binding_sha256 != binding_sha256 or existing.result.to_dict() != result.to_dict():
                    raise ValueError("idempotency key already has another durable binding")
                return existing
            unsigned = {
                "ledger_version": "1.0.0",
                "idempotency_key": key,
                "binding_sha256": binding_sha256,
                "result": result.to_dict(),
                "previous_record_sha256": self._tail_sha256,
            }
            digest = canonical_sha256(unsigned)
            self.log.append(canonical_bytes({**unsigned, "record_sha256": digest}))
            record = IdempotencyRecord(key, binding_sha256, result, digest)
            self._records[key] = record
            self._tail_sha256 = digest
            return record
