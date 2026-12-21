"""Atomic immutable content-addressed JSON/blob store."""

from __future__ import annotations

import hashlib
import os
import tempfile
from pathlib import Path
from typing import Any

from ..canonical_json import canonical_bytes
from ..filesystem import ensure_directory, native_extended_path, path_exists, resolved_path


class ContentAddressedStore:
    def __init__(self, root: str | Path):
        self.root = resolved_path(root)
        self.object_root = self.root / "objects" / "sha256"
        self.blob_root = self.root / "blobs" / "sha256"

    def _path(self, digest: str, *, blob: bool) -> Path:
        if len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest):
            raise ValueError("invalid SHA-256")
        base = self.blob_root if blob else self.object_root
        suffix = "" if blob else ".json"
        path = base / digest[:2] / f"{digest}{suffix}"
        if base not in path.parents:
            raise ValueError("CAS path escape")
        return path

    def put_json(self, value: Any, expected_hash: str | None = None) -> str:
        return self._put(canonical_bytes(value), expected_hash, blob=False)

    def put_blob(self, value: bytes, expected_hash: str | None = None) -> str:
        return self._put(value, expected_hash, blob=True)

    def _put(self, value: bytes, expected_hash: str | None, *, blob: bool) -> str:
        digest = hashlib.sha256(value).hexdigest()
        if expected_hash is not None and digest != expected_hash:
            raise ValueError("EW-HASH-422-CONTENT_MISMATCH")
        target = self._path(digest, blob=blob); ensure_directory(target.parent)
        if path_exists(target):
            with open(native_extended_path(target), "rb") as stream:
                observed = hashlib.sha256(stream.read()).hexdigest()
            if observed != digest:
                raise IOError("immutable CAS object is corrupt")
            return digest
        handle, temporary = tempfile.mkstemp(prefix=f".{digest}.", suffix=".tmp", dir=native_extended_path(target.parent))
        try:
            with os.fdopen(handle, "wb") as stream:
                stream.write(value); stream.flush(); os.fsync(stream.fileno())
            try:
                # Atomic create-if-absent publication: a competing writer may
                # publish identical content, but no writer can replace an
                # already-addressed object.
                if os.name == "nt":
                    os.rename(native_extended_path(temporary), native_extended_path(target))
                else:
                    os.link(temporary, native_extended_path(target))
            except FileExistsError:
                with open(native_extended_path(target), "rb") as stream:
                    observed = hashlib.sha256(stream.read()).hexdigest()
                if observed != digest:
                    raise IOError("immutable CAS collision")
            else:
                self._fsync_directory(target.parent)
            if os.path.exists(temporary):
                os.unlink(temporary)
        finally:
            if os.path.exists(temporary): os.unlink(temporary)
        return digest

    @staticmethod
    def _fsync_directory(path: Path) -> None:
        if hasattr(os, "O_DIRECTORY"):
            descriptor = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
            try: os.fsync(descriptor)
            finally: os.close(descriptor)

    def get_json_bytes(self, digest: str) -> bytes:
        with open(native_extended_path(self._path(digest, blob=False)), "rb") as stream:
            value = stream.read()
        if hashlib.sha256(value).hexdigest() != digest:
            raise IOError("CAS hash mismatch")
        return value

    def get_blob(self, digest: str) -> bytes:
        with open(native_extended_path(self._path(digest, blob=True)), "rb") as stream:
            value = stream.read()
        if hashlib.sha256(value).hexdigest() != digest:
            raise IOError("CAS hash mismatch")
        return value
