from __future__ import annotations

from pathlib import Path
from typing import Any

from .util import load_json, sha256_file


NAMES = {
    "state": "EUROPE1890_DAY1_POST_BATCH_STATE.json",
    "events": "EUROPE1890_DAY1_POST_BATCH_EVENTS.json",
    "checkpoint": "EUROPE1890_DAY1_POST_BATCH_CHECKPOINT.json",
}


def compare_output_dirs(left: Path, right: Path) -> dict[str, Any]:
    checks = {}
    artifacts = {}
    for key, name in NAMES.items():
        lp = left / name
        rp = right / name
        present = lp.is_file() and rp.is_file()
        checks[f"{key}_present"] = present
        if not present:
            continue
        lsha, rsha = sha256_file(lp), sha256_file(rp)
        lobj, robj = load_json(lp), load_json(rp)
        checks[f"{key}_file_sha_exact"] = lsha == rsha
        checks[f"{key}_json_exact"] = lobj == robj
        artifacts[key] = {
            "left_sha256": lsha,
            "right_sha256": rsha,
            "file_byte_exact": lsha == rsha,
            "json_exact": lobj == robj,
        }
    failed = sorted(key for key, value in checks.items() if not value)
    return {
        "schema": "HWSCTL-COMPARE-RESULT-1",
        "passed": not failed,
        "checks": checks,
        "failed_checks": failed,
        "artifacts": artifacts,
    }
