"""Disposable SQLite projection rebuilt exclusively from immutable envelopes."""

from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path
from typing import Iterable, Mapping

from ..filesystem import ensure_directory, native_extended_path, path_exists, resolved_path


class SqliteProjection:
    def __init__(self, path: str | Path, projection_build_id: str):
        self.path = resolved_path(path); self.projection_build_id = projection_build_id

    def rebuild(self, rows: Iterable[Mapping[str, object]]) -> None:
        ensure_directory(self.path.parent)
        temporary = self.path.with_suffix(self.path.suffix + ".rebuild")
        if path_exists(temporary): os.unlink(native_extended_path(temporary))
        connection = sqlite3.connect(native_extended_path(temporary))
        try:
            connection.execute("PRAGMA journal_mode=WAL")
            connection.execute("CREATE TABLE objects (object_id TEXT NOT NULL, revision_id TEXT NOT NULL, source_sha256 TEXT NOT NULL, projection_build_id TEXT NOT NULL, payload_json TEXT NOT NULL, PRIMARY KEY(object_id, revision_id, source_sha256))")
            for row in rows:
                required = {"object_id", "revision_id", "source_sha256", "payload"}
                if required - row.keys(): raise ValueError("projection row missing immutable source identity")
                connection.execute("INSERT INTO objects VALUES (?, ?, ?, ?, ?)", (row["object_id"], row["revision_id"], row["source_sha256"], self.projection_build_id, json.dumps(row["payload"], sort_keys=True, separators=(",", ":"))))
            connection.commit()
        finally: connection.close()
        os.replace(native_extended_path(temporary), native_extended_path(self.path))

    def query(self, object_id: str) -> tuple[dict[str, object], ...]:
        connection = sqlite3.connect(native_extended_path(self.path))
        try:
            connection.execute("PRAGMA query_only=ON")
            rows = connection.execute("SELECT object_id, revision_id, source_sha256, projection_build_id, payload_json FROM objects WHERE object_id=? ORDER BY revision_id, source_sha256", (object_id,)).fetchall()
            return tuple({"object_id": row[0], "revision_id": row[1], "source_sha256": row[2], "projection_build_id": row[3], "payload": json.loads(row[4])} for row in rows)
        finally: connection.close()
