"""Crash-recoverable append-only ledger with hash-linked entry segments."""

from __future__ import annotations

import json
import os
import re
import tempfile
import threading
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from pathlib import Path

from ..canonical_json import canonical_bytes, canonical_sha256
from ..filesystem import ensure_directory, native_extended_path, path_exists, resolved_path

_PROCESS_LOCKS: dict[str, threading.Lock] = {}
_PROCESS_LOCKS_GUARD = threading.Lock()


@dataclass(frozen=True)
class LedgerEntry:
    sequence: int
    prior_entry_hash: str
    entry_hash: str
    envelope_ref: dict[str, object]
    recorded_time: str
    writer_identity: str


class AppendOnlyLedger:
    def __init__(self, root: str | Path, ledger_id: str):
        if not ledger_id or ledger_id in {".", ".."} or re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", ledger_id) is None:
            raise ValueError("unsafe ledger_id")
        store_root = resolved_path(root)
        ledger_base = store_root / "ledgers"
        self.root = ledger_base / ledger_id / "segments"
        if ledger_base not in self.root.parents:
            raise ValueError("ledger path escape")
        ensure_directory(self.root)

    @contextmanager
    def _append_lock(self):
        key = str(self.root)
        with _PROCESS_LOCKS_GUARD:
            process_lock = _PROCESS_LOCKS.setdefault(key, threading.Lock())
        with process_lock:
            lock_path = self.root / ".append.lock"
            with open(native_extended_path(lock_path), "a+b") as stream:
                stream.seek(0, os.SEEK_END)
                if stream.tell() == 0:
                    stream.write(b"0"); stream.flush(); os.fsync(stream.fileno())
                stream.seek(0)
                if os.name == "nt":
                    import msvcrt
                    msvcrt.locking(stream.fileno(), msvcrt.LK_LOCK, 1)
                    try: yield
                    finally:
                        stream.seek(0); msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(stream.fileno(), fcntl.LOCK_EX)
                    try: yield
                    finally: fcntl.flock(stream.fileno(), fcntl.LOCK_UN)

    def entries(self) -> tuple[LedgerEntry, ...]:
        values = []
        names = sorted(entry.name for entry in os.scandir(native_extended_path(self.root)) if entry.is_file() and entry.name.endswith(".json"))
        for name in names:
            path = self.root / name
            if name.startswith(".") or name.endswith(".tmp"):
                continue
            with open(native_extended_path(path), "r", encoding="utf-8") as stream:
                data = json.load(stream)
            entry = LedgerEntry(**data)
            expected = canonical_sha256({"sequence": entry.sequence, "prior_entry_hash": entry.prior_entry_hash, "envelope_ref": entry.envelope_ref, "recorded_time": entry.recorded_time, "writer_identity": entry.writer_identity})
            if expected != entry.entry_hash:
                raise IOError("ledger entry hash mismatch")
            if values and (entry.sequence != values[-1].sequence + 1 or entry.prior_entry_hash != values[-1].entry_hash):
                raise IOError("ledger chain discontinuity")
            if not values and entry.sequence != 1:
                raise IOError("ledger must begin at sequence 1")
            values.append(entry)
        return tuple(values)

    def append(self, envelope_ref: dict[str, object], recorded_time: str, writer_identity: str) -> LedgerEntry:
        with self._append_lock():
            existing = self.entries(); sequence = len(existing) + 1; prior = existing[-1].entry_hash if existing else "0" * 64
            payload = {"sequence": sequence, "prior_entry_hash": prior, "envelope_ref": envelope_ref, "recorded_time": recorded_time, "writer_identity": writer_identity}
            entry = LedgerEntry(entry_hash=canonical_sha256(payload), **payload)
            target = self.root / f"{sequence:020d}-{entry.entry_hash}.json"
            if path_exists(target): raise FileExistsError("ledger segment already exists")
            handle, temporary = tempfile.mkstemp(prefix=".ledger-", suffix=".tmp", dir=native_extended_path(self.root))
            try:
                with os.fdopen(handle, "wb") as stream:
                    stream.write(canonical_bytes(asdict(entry))); stream.flush(); os.fsync(stream.fileno())
                if os.name == "nt":
                    # On Windows, rename is atomic within a volume and fails
                    # with FileExistsError/WinError 183 when the destination
                    # already exists.  The process + OS file locks serialize
                    # sequence allocation, while rename avoids intermittent
                    # WinError 3 observed with hard-link publication.
                    os.rename(native_extended_path(temporary), native_extended_path(target))
                else:
                    # POSIX hard-link publication is atomic and cannot replace
                    # an existing immutable segment.
                    os.link(temporary, native_extended_path(target))
                    os.unlink(temporary)
                self._fsync_directory(self.root)
            finally:
                if os.path.exists(temporary): os.unlink(temporary)
            return entry

    @staticmethod
    def _fsync_directory(path: Path) -> None:
        if hasattr(os, "O_DIRECTORY"):
            descriptor = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
            try: os.fsync(descriptor)
            finally: os.close(descriptor)

    def merkle_root(self) -> str:
        level = [bytes.fromhex(entry.entry_hash) for entry in self.entries()]
        if not level: return "0" * 64
        import hashlib
        while len(level) > 1:
            if len(level) % 2: level.append(level[-1])
            level = [hashlib.sha256(level[index] + level[index + 1]).digest() for index in range(0, len(level), 2)]
        return level[0].hex()
