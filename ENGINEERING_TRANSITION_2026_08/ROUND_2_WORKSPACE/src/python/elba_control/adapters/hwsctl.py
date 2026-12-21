from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
from typing import Iterable

from ..integrity.manifests import ManifestMember, verify_tree


class HwsctlAdapter:
    """Read/status-only controller adapter; never imports or invokes hwsctl."""

    def __init__(self, live_root: str | Path, *, import_origin: str) -> None:
        self.live_root = Path(live_root).resolve(strict=True)
        self.import_origin = import_origin

    def doctor(self, qualified_members: Iterable[ManifestMember]) -> dict:
        members = tuple(qualified_members)
        result = verify_tree(self.live_root, members)
        return {
            "subject": "qualified-controller-predecessor",
            "qualified_member_count": len(members),
            "live_member_count": len(result.unchanged) + len(result.modified) + len(result.added),
            "source_drift": result.status,
            "qualified_successor": False if result.status != "MATCH" else "REQUIRES_SEPARATE_QUALIFICATION_DECISION",
            "installer_import_origin": self.import_origin,
            "comparison": asdict(result),
        }
