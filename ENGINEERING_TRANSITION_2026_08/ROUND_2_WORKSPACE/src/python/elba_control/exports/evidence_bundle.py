from __future__ import annotations

import hashlib
import io
import zipfile
from typing import Any, Mapping

from elba_world_runtime.canonical_json import canonical_bytes


def build_evidence_bundle(members: Mapping[str, bytes], metadata: Mapping[str, Any]) -> tuple[bytes, str]:
    """Build deterministic bytes only; destination selection belongs to export service."""
    normalized: dict[str, bytes] = {}
    for name, content in members.items():
        clean = name.replace("\\", "/").lstrip("/")
        if not clean or ".." in clean.split("/") or clean in normalized:
            raise ValueError("invalid or duplicate bundle member")
        normalized[clean] = content
    manifest = {
        "version": "3.0.0",
        "metadata": dict(metadata),
        "members": [{"path": name, "size": len(content), "sha256": hashlib.sha256(content).hexdigest()} for name, content in sorted(normalized.items())],
    }
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, content in sorted(normalized.items()):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o600 << 16
            archive.writestr(info, content)
        manifest_bytes = canonical_bytes(manifest)
        info = zipfile.ZipInfo("MANIFEST.json", date_time=(1980, 1, 1, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        info.external_attr = 0o600 << 16
        archive.writestr(info, manifest_bytes)
    result = output.getvalue()
    return result, hashlib.sha256(result).hexdigest()
