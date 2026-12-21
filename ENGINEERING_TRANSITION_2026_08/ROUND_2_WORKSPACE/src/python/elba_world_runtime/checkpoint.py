"""Immutable checkpoint manifests and atomic current-head publication."""

from __future__ import annotations

import json
import os
import re
import shutil
import tempfile
from contextlib import contextmanager
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Mapping

from .canonical_json import canonical_bytes, canonical_sha256
from .filesystem import ensure_directory, native_extended_path, path_exists, resolved_path
from .identity import HistoricalInstant, TypedRef, system_instant
from .processes import ProcessQueue


@dataclass(frozen=True)
class CheckpointManifest:
    checkpoint_id: str
    world_id: str
    branch_id: str
    lane: str
    baseline_ref: TypedRef
    parent_checkpoint_ref: TypedRef | None
    world_valid_time: HistoricalInstant
    transaction_time: str
    state_root_hash: str
    entity_registry_hash: str
    process_queue_hash: str
    resolution_state_hash: str
    coverage_manifest_hash: str
    uncertainty_context_hash: str
    event_chain_head: str
    rng_trace_head: str
    scheduler_manifest_hash: str
    migration_lineage: tuple[TypedRef, ...] = ()
    content_sha256: str = ""

    def __post_init__(self) -> None:
        if not all((self.checkpoint_id, self.world_id, self.branch_id)):
            raise ValueError("checkpoint, world and branch identities are required")
        if self.lane in {"CANON", "EHS"}:
            raise ValueError("world checkpoint cannot use Canon or EHS lane")
        system_instant(self.transaction_time)
        hashes = (
            self.state_root_hash,
            self.entity_registry_hash,
            self.process_queue_hash,
            self.resolution_state_hash,
            self.coverage_manifest_hash,
            self.uncertainty_context_hash,
            self.event_chain_head,
            self.rng_trace_head,
            self.scheduler_manifest_hash,
        )
        if any(re.fullmatch(r"[0-9a-f]{64}", value) is None for value in hashes):
            raise ValueError("checkpoint component bindings must be SHA-256 identities")
        if self.content_sha256 and re.fullmatch(r"[0-9a-f]{64}", self.content_sha256) is None:
            raise ValueError("checkpoint content identity must be SHA-256")

    def sealed(self) -> "CheckpointManifest":
        body = self.to_dict(include_hash=False)
        return replace(self, content_sha256=canonical_sha256(body))

    def to_dict(self, *, include_hash: bool = True) -> dict[str, object]:
        value = asdict(self)
        value["baseline_ref"] = self.baseline_ref.to_dict()
        value["parent_checkpoint_ref"] = self.parent_checkpoint_ref.to_dict() if self.parent_checkpoint_ref else None
        value["world_valid_time"] = self.world_valid_time.to_dict()
        value["migration_lineage"] = [ref.to_dict() for ref in self.migration_lineage]
        if not include_hash: value.pop("content_sha256", None)
        return value


class CheckpointRepository:
    def __init__(self, root: str | Path):
        self.root = resolved_path(root)

    @staticmethod
    def _safe_component(value: str, label: str) -> str:
        if not value or value in {".", ".."} or re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", value) is None:
            raise ValueError(f"unsafe {label}")
        return value

    def _branch_root(self, branch_id: str) -> Path:
        branch_id = self._safe_component(branch_id, "branch_id")
        checkpoint_base = self.root / "checkpoints"
        branch_root = checkpoint_base / branch_id
        if checkpoint_base not in branch_root.parents:
            raise ValueError("checkpoint branch path escape")
        return branch_root

    @classmethod
    def _payload_path(cls, staging: Path, name: str) -> Path:
        relative = Path(name)
        if (
            not name
            or relative.is_absolute()
            or relative.drive
            or any(part in {"", ".", ".."} for part in relative.parts)
            or any(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", part) is None for part in relative.parts)
        ):
            raise ValueError("unsafe checkpoint payload path")
        target = staging / relative
        if staging not in target.parents:
            raise ValueError("checkpoint payload path escape")
        return target

    @staticmethod
    def _fsync_directory(path: Path) -> None:
        if hasattr(os, "O_DIRECTORY"):
            descriptor = os.open(native_extended_path(path), os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(descriptor)
            finally:
                os.close(descriptor)

    @staticmethod
    @contextmanager
    def _branch_lock(branch_root: Path):
        lock_path = branch_root / ".checkpoint-commit.lock"
        with open(native_extended_path(lock_path), "a+b") as handle:
            handle.seek(0, os.SEEK_END)
            if handle.tell() == 0:
                handle.write(b"\0")
                handle.flush()
                os.fsync(handle.fileno())
            handle.seek(0)
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK, 1)
            else:
                import fcntl

                fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                handle.seek(0)
                if os.name == "nt":
                    import msvcrt

                    msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl

                    fcntl.flock(handle.fileno(), fcntl.LOCK_UN)

    def commit(self, manifest: CheckpointManifest, *, expected_parent_hash: str | None, payloads: Mapping[str, bytes]) -> CheckpointManifest:
        branch_root = self._branch_root(manifest.branch_id)
        checkpoint_id = self._safe_component(manifest.checkpoint_id, "checkpoint_id")
        staging = branch_root / f".{checkpoint_id}.staging"
        for name, content in sorted(payloads.items()):
            self._payload_path(staging, name)
            if not isinstance(content, bytes):
                raise TypeError("checkpoint payload values must be bytes")
        ensure_directory(branch_root)
        with self._branch_lock(branch_root):
            return self._commit_locked(manifest, expected_parent_hash=expected_parent_hash, payloads=payloads)

    def _commit_locked(self, manifest: CheckpointManifest, *, expected_parent_hash: str | None, payloads: Mapping[str, bytes]) -> CheckpointManifest:
        sealed = manifest.sealed()
        branch_root = self._branch_root(manifest.branch_id)
        checkpoint_id = self._safe_component(manifest.checkpoint_id, "checkpoint_id")
        current_file = branch_root / "CURRENT"
        if path_exists(current_file):
            with open(native_extended_path(current_file), "r", encoding="ascii") as stream:
                observed_parent = stream.read().strip()
        else:
            observed_parent = None
        if observed_parent != expected_parent_hash:
            raise ValueError("EW-STATE-409-PARENT_CHANGED")
        if observed_parent is not None and (
            manifest.parent_checkpoint_ref is None
            or manifest.parent_checkpoint_ref.sha256 != observed_parent
        ):
            raise ValueError("EW-STATE-409-PARENT_CHANGED: manifest parent binding mismatch")
        checkpoint_root = branch_root / checkpoint_id
        if branch_root not in checkpoint_root.parents:
            raise ValueError("checkpoint path escape")
        if path_exists(checkpoint_root):
            raise ValueError("checkpoint identity already exists")
        staging = branch_root / f".{checkpoint_id}.staging"
        payload_targets = tuple(
            (name, content, self._payload_path(staging, name))
            for name, content in sorted(payloads.items())
        )
        os.mkdir(native_extended_path(staging))
        checkpoint_published = False
        head_published = False
        temporary: str | None = None
        try:
            for _, content, target in payload_targets:
                if not isinstance(content, bytes):
                    raise TypeError("checkpoint payload values must be bytes")
                ensure_directory(target.parent)
                with open(native_extended_path(target), "wb") as stream:
                    stream.write(content)
            manifest_bytes = canonical_bytes(sealed.to_dict())
            manifest_path = staging / "manifest.json"
            with open(native_extended_path(manifest_path), "wb") as stream:
                stream.write(manifest_bytes)
            for path in tuple(target for _, _, target in payload_targets) + (manifest_path,):
                # Windows' _commit rejects a read-only descriptor.  Opening
                # without truncation in read/write mode is portable and
                # still synchronizes the exact staged bytes.
                with open(native_extended_path(path), "r+b") as stream:
                    os.fsync(stream.fileno())
            os.rename(native_extended_path(staging), native_extended_path(checkpoint_root))
            checkpoint_published = True
            self._fsync_directory(branch_root)
            handle, temporary = tempfile.mkstemp(prefix=".current-", dir=native_extended_path(branch_root))
            with os.fdopen(handle, "w", encoding="ascii", newline="") as stream:
                stream.write(sealed.content_sha256); stream.flush(); os.fsync(stream.fileno())
            os.replace(native_extended_path(temporary), native_extended_path(current_file))
            head_published = True
            self._fsync_directory(branch_root)
            return sealed
        except Exception:
            if path_exists(staging):
                shutil.rmtree(native_extended_path(staging))
            if checkpoint_published and not head_published and path_exists(checkpoint_root):
                shutil.rmtree(native_extended_path(checkpoint_root))
            if temporary is not None and path_exists(Path(temporary)):
                os.unlink(native_extended_path(temporary))
            raise

    def current_hash(self, branch_id: str) -> str | None:
        current = self._branch_root(branch_id) / "CURRENT"
        if not path_exists(current):
            return None
        with open(native_extended_path(current), "r", encoding="ascii") as stream:
            return stream.read().strip()

    def load_manifest(self, branch_id: str, checkpoint_id: str) -> dict[str, object]:
        branch_root = self._branch_root(branch_id)
        checkpoint_id = self._safe_component(checkpoint_id, "checkpoint_id")
        checkpoint_root = branch_root / checkpoint_id
        if branch_root not in checkpoint_root.parents:
            raise ValueError("checkpoint path escape")
        path = checkpoint_root / "manifest.json"
        with open(native_extended_path(path), "r", encoding="utf-8") as stream:
            value = json.load(stream)
        recorded = value.pop("content_sha256")
        if canonical_sha256(value) != recorded: raise IOError("checkpoint manifest hash mismatch")
        value["content_sha256"] = recorded; return value
