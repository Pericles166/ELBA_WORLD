from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SELF_EXCLUDED = "SHA256SUMS.txt"


def release_files(root: Path = ROOT) -> set[str]:
    files: set[str] = set()
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        relative = path.relative_to(root).as_posix()
        if relative == SELF_EXCLUDED or relative == ".git" or relative.startswith(".git/"):
            continue
        files.add(relative)
    return files


def verify_release(root: Path = ROOT) -> tuple[list[str], int]:
    root = Path(root).resolve()
    manifest = root / "SHA256SUMS.txt"
    failures = []
    checked = 0
    listed: dict[str, str] = {}
    for line in manifest.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            expected, relative = line.split("  ", 1)
        except ValueError:
            failures.append(f"malformed manifest line: {line!r}")
            continue
        if relative in listed:
            failures.append(f"duplicate manifest path: {relative}")
            continue
        listed[relative] = expected
        path = root / relative
        if not path.is_file():
            failures.append(f"missing: {relative}")
            continue
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual != expected:
            failures.append(f"hash mismatch: {relative}")
        checked += 1
    actual_files = release_files(root)
    listed_files = set(listed)
    for relative in sorted(actual_files - listed_files):
        failures.append(f"unlisted release file: {relative}")
    for relative in sorted(listed_files - actual_files):
        if (root / relative).is_file():
            continue
        failures.append(f"manifest path outside release inventory: {relative}")
    if list(listed) != sorted(listed):
        failures.append("manifest paths are not in lexical order")
    digest_pattern = re.compile(r"^[0-9a-f]{64}$")
    for relative, digest in listed.items():
        if not digest_pattern.fullmatch(digest):
            failures.append(f"invalid SHA-256 digest: {relative}")
        parts = Path(relative).parts
        if "__pycache__" in parts or ".pytest_cache" in parts or relative.endswith(".pyc"):
            failures.append(f"forbidden generated cache in release: {relative}")
    return failures, checked


def main():
    root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT
    failures, checked = verify_release(root)
    if failures:
        raise SystemExit("\n".join(failures))
    print(
        f"verified complete release inventory: {checked} files; "
        f"self-excluded={SELF_EXCLUDED}"
    )


if __name__ == "__main__":
    main()
