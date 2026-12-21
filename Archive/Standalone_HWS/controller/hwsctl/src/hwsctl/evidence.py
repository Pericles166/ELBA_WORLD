from __future__ import annotations

import zipfile
from pathlib import PurePosixPath, Path
from typing import Any

from .util import sha256_file


def _safe_member(name: str) -> bool:
    p = PurePosixPath(name.replace("\\", "/"))
    return not p.is_absolute() and ".." not in p.parts


def verify_evidence_zip(path: Path) -> dict[str, Any]:
    zip_sha = sha256_file(path)
    with zipfile.ZipFile(path, "r") as zf:
        bad = zf.testzip()
        names = zf.namelist()
        unsafe = [name for name in names if not _safe_member(name)]
        if "SHA256SUMS.txt" not in names:
            return {
                "schema": "HWSCTL-EVIDENCE-VERIFY-1",
                "passed": False,
                "zip_sha256": zip_sha,
                "zip_crc": "PASS" if bad is None else f"FAIL:{bad}",
                "errors": ["SHA256SUMS.txt missing", *([f"unsafe paths: {unsafe}"] if unsafe else [])],
            }

        ledger = zf.read("SHA256SUMS.txt").decode("utf-8")
        checks = []
        errors = []
        for raw in ledger.splitlines():
            if not raw.strip():
                continue
            if "  " not in raw:
                errors.append(f"malformed checksum line: {raw}")
                continue
            expected, member = raw.split("  ", 1)
            member = member.strip()
            if member.startswith("../") or ":" in member:
                # External references are recorded but cannot be verified from the ZIP.
                checks.append({"member": member, "status": "EXTERNAL_REFERENCE_NOT_VERIFIED"})
                continue
            if member not in names:
                errors.append(f"ledger member missing from ZIP: {member}")
                continue
            import hashlib
            actual = hashlib.sha256(zf.read(member)).hexdigest()
            status = "PASS" if actual == expected.lower() else "FAIL"
            checks.append(
                {"member": member, "expected": expected.lower(), "actual": actual, "status": status}
            )
            if status != "PASS":
                errors.append(f"checksum mismatch: {member}")

        if bad is not None:
            errors.append(f"ZIP CRC failure: {bad}")
        if unsafe:
            errors.append(f"unsafe ZIP paths: {unsafe}")

        return {
            "schema": "HWSCTL-EVIDENCE-VERIFY-1",
            "passed": not errors,
            "zip_sha256": zip_sha,
            "zip_crc": "PASS" if bad is None else f"FAIL:{bad}",
            "checks": checks,
            "errors": errors,
        }
