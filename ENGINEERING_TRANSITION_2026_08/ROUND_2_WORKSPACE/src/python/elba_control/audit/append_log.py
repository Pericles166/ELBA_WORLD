from __future__ import annotations

import os
from pathlib import Path
from threading import Lock


class AppendOnlyLog:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self._lock = Lock()

    def append(self, line: bytes) -> int:
        if b"\n" in line or b"\r" in line:
            raise ValueError("append-only log record must be one canonical line")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._lock, self.path.open("ab", buffering=0) as stream:
            offset = stream.tell()
            stream.write(line + b"\n")
            stream.flush()
            os.fsync(stream.fileno())
            return offset

    def read_lines(self) -> tuple[bytes, ...]:
        return tuple(line for _, line in self.read_entries())

    def read_entries(self) -> tuple[tuple[int, bytes], ...]:
        """Return exact durable byte offsets with complete canonical records."""

        with self._lock:
            if not self.path.exists():
                return ()
            raw = self.path.read_bytes()
        if not raw:
            return ()
        if not raw.endswith(b"\n"):
            raise IOError("append-only audit log has an incomplete terminal record")
        entries: list[tuple[int, bytes]] = []
        offset = 0
        for line in raw[:-1].split(b"\n"):
            if not line:
                raise IOError("append-only audit log contains an empty record")
            entries.append((offset, line))
            offset += len(line) + 1
        return tuple(entries)
