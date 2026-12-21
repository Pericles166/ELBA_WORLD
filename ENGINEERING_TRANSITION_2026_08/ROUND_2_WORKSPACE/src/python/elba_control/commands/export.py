from __future__ import annotations

import hashlib
import os
from pathlib import Path
from typing import Iterable

from ..protocol.errors import ControlError, ErrorDescriptor


class ArtifactExportService:
    def __init__(self, protected_roots: Iterable[str | Path]) -> None:
        self.protected_roots = tuple(Path(path).resolve(strict=False) for path in protected_roots)

    def export(self, payload: bytes, destination: str | Path, *, expected_sha256: str, dry_run: bool) -> dict:
        digest = hashlib.sha256(payload).hexdigest()
        if digest != expected_sha256:
            raise ControlError(ErrorDescriptor("EW-INTEGRITY-422-EXPORT_HASH_MISMATCH", "EXPORT_HASH_MISMATCH", "Export payload hash does not match the confirmed artifact."))
        target = Path(destination).resolve(strict=False)
        for protected in self.protected_roots:
            try:
                target.relative_to(protected)
                raise ControlError(ErrorDescriptor("EW-WB-403-PROTECTED_EXPORT_TARGET", "PROTECTED_EXPORT_TARGET", "Exports cannot target a protected project root."))
            except ValueError:
                pass
        if dry_run:
            return {"status": "COMPLETED", "outcome": "NO_OP", "sha256": digest, "changed_destinations": []}
        target.parent.mkdir(parents=True, exist_ok=True)
        descriptor = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        return {"status": "COMPLETED", "outcome": "COMMITTED", "sha256": digest, "changed_destinations": ["USER_SELECTED_EXPORT"]}
