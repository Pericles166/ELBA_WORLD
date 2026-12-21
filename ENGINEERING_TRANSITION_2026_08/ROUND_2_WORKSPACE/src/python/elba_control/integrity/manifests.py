from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True, slots=True)
class ManifestMember:
    relative_path: str
    size: int
    sha256: str
    source_path: str
    installer_origin: str


@dataclass(frozen=True, slots=True)
class ManifestVerification:
    status: str
    added: tuple[str, ...]
    removed: tuple[str, ...]
    modified: tuple[str, ...]
    unchanged: tuple[str, ...]


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def verify_tree(root: str | Path, expected: Iterable[ManifestMember]) -> ManifestVerification:
    boundary = Path(root).resolve(strict=True)
    expected_by_path = {entry.relative_path.replace("\\", "/"): entry for entry in expected}
    current = {path.relative_to(boundary).as_posix(): path for path in boundary.rglob("*") if path.is_file()}
    added = sorted(set(current) - set(expected_by_path))
    removed = sorted(set(expected_by_path) - set(current))
    modified: list[str] = []
    unchanged: list[str] = []
    for name in sorted(set(current) & set(expected_by_path)):
        entry = expected_by_path[name]
        path = current[name]
        if path.stat().st_size != entry.size or file_sha256(path) != entry.sha256:
            modified.append(name)
        else:
            unchanged.append(name)
    status = "MATCH" if not (added or removed or modified) else "DRIFTED"
    return ManifestVerification(status, tuple(added), tuple(removed), tuple(modified), tuple(unchanged))
