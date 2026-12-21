from __future__ import annotations

"""Generate the complete HWS release checksum inventory."""

import hashlib
from pathlib import Path

from verify_sha256s import ROOT, release_files, verify_release


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def main() -> None:
    generated = [
        relative
        for relative in release_files(ROOT)
        if "__pycache__" in Path(relative).parts
        or ".pytest_cache" in Path(relative).parts
        or relative.endswith(".pyc")
    ]
    if generated:
        raise SystemExit("refusing to manifest generated caches: " + ", ".join(generated))
    lines = [f"{digest(ROOT / relative)}  {relative}" for relative in sorted(release_files(ROOT))]
    (ROOT / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    failures, checked = verify_release(ROOT)
    if failures:
        raise SystemExit("\n".join(failures))
    print(f"generated and verified {checked} release-file digests")


if __name__ == "__main__":
    main()
