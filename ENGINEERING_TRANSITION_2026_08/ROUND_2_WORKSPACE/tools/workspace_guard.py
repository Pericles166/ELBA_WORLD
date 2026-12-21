"""Workspace and protected-root boundary primitives."""

from __future__ import annotations

import os
from pathlib import Path


WORKSPACE_ROOT = Path(__file__).resolve().parents[1]


def _discover_project_root(workspace_root: Path) -> Path:
    """Retain the declared ELBA project boundary in nested verification exports."""
    for candidate in (workspace_root, *workspace_root.parents):
        if (
            candidate.name.casefold() == "round_2_workspace"
            and candidate.parent.name.casefold() == "engineering_transition_2026_08"
        ):
            return candidate.parents[1]
    return workspace_root.parents[1]


PROJECT_ROOT = _discover_project_root(WORKSPACE_ROOT)
PROTECTED_ROOTS = tuple(
    (PROJECT_ROOT / name).resolve()
    for name in (
        "HWS",
        "EHS",
        "Governance",
        "History",
        "Archive",
        "Packages",
        "ARCH_REVIEW_2026_08",
    )
) + ((PROJECT_ROOT / "ENGINEERING_TRANSITION_2026_08" / "ROUND_1").resolve(),)


class BoundaryViolation(ValueError):
    """Raised before a path can cross a declared trust/write boundary."""


def _norm(path: Path) -> str:
    return os.path.normcase(os.path.abspath(str(path.resolve(strict=False))))


def io_path(path: Path) -> Path:
    """Return an extended-length Windows path for byte I/O when necessary."""
    resolved = path.resolve(strict=False)
    value = str(resolved)
    if os.name == "nt" and not value.startswith("\\\\?\\"):
        return Path("\\\\?\\" + value)
    return resolved


def is_within(path: Path, root: Path) -> bool:
    candidate = _norm(path)
    boundary = _norm(root)
    try:
        return os.path.commonpath((candidate, boundary)) == boundary
    except ValueError:
        return False


def require_workspace_destination(path: Path) -> Path:
    resolved = path.resolve(strict=False)
    if not is_within(resolved, WORKSPACE_ROOT):
        raise BoundaryViolation(f"destination outside workspace: {resolved}")
    for protected in PROTECTED_ROOTS:
        if is_within(resolved, protected):
            raise BoundaryViolation(f"destination inside protected root: {resolved}")
    return resolved


def require_protected_source(path: Path) -> Path:
    resolved = path.resolve(strict=True)
    if not any(is_within(resolved, protected) for protected in PROTECTED_ROOTS):
        raise BoundaryViolation(f"source is not in declared protected roots: {resolved}")
    return resolved


def safe_relative_member(base: Path, member: str) -> Path:
    if not member or Path(member).is_absolute() or ":" in member:
        raise BoundaryViolation(f"invalid manifest member: {member!r}")
    candidate = (base / member).resolve(strict=True)
    if not is_within(candidate, base):
        raise BoundaryViolation(f"manifest member escapes source root: {member!r}")
    return candidate
