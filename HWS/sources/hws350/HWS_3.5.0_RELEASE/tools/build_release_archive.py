from __future__ import annotations

"""Build a deterministic HWS 3.5.0 candidate ZIP after inventory verification."""

import argparse
import hashlib
import json
import zipfile
from pathlib import Path, PurePosixPath

from verify_sha256s import ROOT, release_files, verify_release


PREFIX = PurePosixPath("HWS_3.5.0_RELEASE")
FIXED_TIME = (2026, 8, 13, 0, 0, 0)


def sha256_file(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def info(name: str, *, directory: bool = False) -> zipfile.ZipInfo:
    item = zipfile.ZipInfo(name + ("/" if directory and not name.endswith("/") else ""), FIXED_TIME)
    item.create_system = 3
    item.external_attr = ((0o40755 if directory else 0o100644) << 16)
    item.compress_type = zipfile.ZIP_DEFLATED
    return item


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT.parent / "HWS_3.5.0_RELEASE.zip",
    )
    args = parser.parse_args()
    failures, manifested = verify_release(ROOT)
    if failures:
        raise SystemExit("\n".join(failures))
    files = sorted(release_files(ROOT) | {"SHA256SUMS.txt"})
    directories = {PREFIX.as_posix()}
    for relative in files:
        parent = PREFIX / PurePosixPath(relative).parent
        while parent != PREFIX and parent.as_posix() not in directories:
            directories.add(parent.as_posix())
            parent = parent.parent
    output = args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for directory in sorted(directories, key=lambda value: (value.count("/"), value)):
            archive.writestr(info(directory, directory=True), b"")
        for relative in files:
            archive.writestr(info((PREFIX / relative).as_posix()), (ROOT / relative).read_bytes())
    with zipfile.ZipFile(output) as archive:
        bad = archive.testzip()
        entries = archive.infolist()
        regular = [entry for entry in entries if not entry.is_dir()]
        dirs = [entry for entry in entries if entry.is_dir()]
    report = {
        "schema": "HWS350-ARCHIVE-BUILD-1",
        "archive": output.name,
        "size_bytes": output.stat().st_size,
        "sha256": sha256_file(output),
        "zip_integrity_passed": bad is None,
        "regular_files": len(regular),
        "directories": len(dirs),
        "manifested_files_excluding_checksum_self": manifested,
        "fixed_timestamp": "2026-08-13T00:00:00Z",
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if bad is not None or len(regular) != manifested + 1:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
