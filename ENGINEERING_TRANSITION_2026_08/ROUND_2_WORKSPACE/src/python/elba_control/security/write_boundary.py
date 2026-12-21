from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping

from ..protocol.errors import ControlError, ErrorDescriptor


@dataclass(frozen=True, slots=True)
class BoundaryDecision:
    boundary_id: str
    canonical_target: str
    allowed: bool
    reason_key: str


class WriteBoundaryPolicy:
    def __init__(self, roots: Mapping[str, str | Path]) -> None:
        self._roots = {name: self._stable_resolve(Path(path)) for name, path in roots.items()}

    @staticmethod
    def _stable_resolve(path: Path) -> Path:
        """Resolve links while normalizing Windows' timing-dependent device prefix.

        ``Path.resolve`` may return ``C:\\...`` while a target is absent and
        ``\\\\?\\C:\\...`` after another thread creates it.  Both name the
        same path, but ``relative_to`` treats them as different roots.  Strip
        only that Win32 extended-length spelling after resolution; containment
        and reparse checks continue to operate on the same canonical target.
        """

        resolved = path.resolve(strict=False)
        if os.name != "nt":
            return resolved
        value = str(resolved)
        if value.startswith("\\\\?\\UNC\\"):
            return Path("\\\\" + value[8:])
        if value.startswith("\\\\?\\"):
            return Path(value[4:])
        return resolved

    def resolve(self, boundary_id: str, relative_target: str | Path) -> BoundaryDecision:
        if boundary_id not in self._roots:
            return BoundaryDecision(boundary_id, "", False, "BOUNDARY_UNKNOWN")
        relative = Path(relative_target)
        raw = str(relative_target)
        if "%" in raw or "$" in raw:
            return BoundaryDecision(boundary_id, raw, False, "UNRESOLVED_ENVIRONMENT")
        if relative.is_absolute() or any(part in {"..", ""} for part in relative.parts):
            return BoundaryDecision(boundary_id, str(relative), False, "PATH_TRAVERSAL")
        if any(":" in part for part in relative.parts):
            return BoundaryDecision(boundary_id, str(relative), False, "ALTERNATE_STREAM_OR_DEVICE_PATH")
        root = self._roots[boundary_id]
        if root.exists() and (root.is_symlink() or self._is_reparse_point(root)):
            return BoundaryDecision(boundary_id, str(root), False, "BOUNDARY_ROOT_REPARSE_POINT")
        candidate = self._stable_resolve(root / relative)
        try:
            candidate.relative_to(root)
        except ValueError:
            return BoundaryDecision(boundary_id, str(candidate), False, "BOUNDARY_ESCAPE")
        cursor = root
        for part in relative.parts:
            cursor = cursor / part
            if cursor.exists() and (cursor.is_symlink() or self._is_reparse_point(cursor)):
                return BoundaryDecision(boundary_id, str(candidate), False, "REPARSE_POINT_REJECTED")
        return BoundaryDecision(boundary_id, str(candidate), True, "BOUNDARY_ALLOWED")

    @staticmethod
    def _is_reparse_point(path: Path) -> bool:
        if os.name != "nt":
            return False
        try:
            return bool(path.lstat().st_file_attributes & 0x400)
        except (AttributeError, OSError):
            return False

    def require(self, boundary_id: str, relative_target: str | Path) -> Path:
        decision = self.resolve(boundary_id, relative_target)
        if not decision.allowed:
            raise ControlError(ErrorDescriptor(
                "EW-WB-403-WRITE_BOUNDARY_DENIED",
                "WRITE_BOUNDARY_VIOLATION",
                "Write target is outside the named logical boundary.",
                details={"boundary_id": boundary_id, "boundary_reason": decision.reason_key},
            ))
        return Path(decision.canonical_target)
