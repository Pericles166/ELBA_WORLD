"""Portable absolute paths for atomic persistence, including Windows long paths."""

from __future__ import annotations

import os
from pathlib import Path


def resolved_path(path: str | os.PathLike[str]) -> Path:
    """Return one normalized absolute identity for containment comparisons."""
    return Path(path).resolve(strict=False)


def native_extended_path(path: str | os.PathLike[str]) -> str:
    r"""Return a syscall path, adding the Windows extended-length prefix.

    UNC paths retain their server/share semantics as ``\\?\UNC\...``.  The
    returned value is always absolute and normalized before prefixing.
    """
    raw = os.fspath(path)
    if os.name == "nt" and raw.startswith("\\\\?\\"):
        return raw
    resolved = os.fspath(resolved_path(raw))
    if os.name != "nt":
        return resolved
    # pathlib may itself return an extended-length drive path while resolving
    # a long descendant.  It is already syscall-ready and is not a UNC share.
    if resolved.startswith("\\\\?\\"):
        return resolved
    if resolved.startswith("\\\\"):
        return "\\\\?\\UNC\\" + resolved[2:]
    return "\\\\?\\" + resolved


def path_exists(path: str | os.PathLike[str]) -> bool:
    return os.path.exists(native_extended_path(path))


def ensure_directory(path: str | os.PathLike[str]) -> None:
    os.makedirs(native_extended_path(path), exist_ok=True)
