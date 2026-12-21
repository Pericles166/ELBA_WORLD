"""Snapshot or verify the immutable protected roots."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from workspace_guard import PROTECTED_ROOTS, require_workspace_destination


def sha256(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def collect() -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for root in PROTECTED_ROOTS:
        for path in sorted((item for item in root.rglob("*") if item.is_file()), key=lambda item: item.as_posix().casefold()):
            stat = path.stat()
            rows.append({"path": str(path), "bytes": stat.st_size, "sha256": sha256(path)})
    return rows


def snapshot(path: Path) -> int:
    destination = require_workspace_destination(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    rows = collect()
    payload = {
        "schema": "ELBA-V3-PROTECTED-ROOT-SNAPSHOT-1",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "roots": [str(root) for root in PROTECTED_ROOTS],
        "file_count": len(rows),
        "files": rows,
    }
    temporary = destination.with_suffix(destination.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(destination)
    print(json.dumps({"status": "PASS", "snapshot": str(destination), "file_count": len(rows)}))
    return 0


def verify(path: Path) -> int:
    expected = json.loads(path.read_text(encoding="utf-8"))
    current = {row["path"]: row for row in collect()}
    previous = {row["path"]: row for row in expected["files"]}
    added = sorted(set(current) - set(previous))
    removed = sorted(set(previous) - set(current))
    changed = sorted(key for key in set(current) & set(previous) if current[key]["sha256"] != previous[key]["sha256"] or current[key]["bytes"] != previous[key]["bytes"])
    ok = not (added or removed or changed)
    print(json.dumps({"status": "PASS" if ok else "FAIL", "added": added, "removed": removed, "changed": changed}, indent=2))
    return 0 if ok else 2


def main() -> int:
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--snapshot", type=Path)
    group.add_argument("--verify", type=Path)
    args = parser.parse_args()
    return snapshot(args.snapshot) if args.snapshot else verify(args.verify)


if __name__ == "__main__":
    sys.exit(main())

