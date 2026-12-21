from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Iterable


class JsonProjectionAdapter:
    def __init__(self, protected_root: str | Path) -> None:
        self.root = Path(protected_root).resolve(strict=True)

    def read(self, relative_path: str | Path, *, required_fields: Iterable[str] = ()) -> dict[str, Any]:
        candidate = (self.root / relative_path).resolve(strict=True)
        candidate.relative_to(self.root)
        raw = candidate.read_bytes()
        value = json.loads(raw.decode("utf-8", "strict"))
        if not isinstance(value, dict):
            return {"status": "UNSUPPORTED_SCHEMA", "source_sha256": hashlib.sha256(raw).hexdigest(), "value": None}
        projected = dict(value)
        unknown = [name for name in required_fields if name not in value]
        for name in unknown:
            projected[name] = {"status": "UNKNOWN", "reason_key": "LEGACY_FIELD_ABSENT"}
        return {
            "status": "PARTIAL" if unknown else "READY",
            "source_path": str(candidate),
            "source_sha256": hashlib.sha256(raw).hexdigest(),
            "unknown_fields": unknown,
            "value": projected,
        }
