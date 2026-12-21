from __future__ import annotations

import hashlib
from pathlib import Path

from tools.verify_sha256s import verify_release


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_release_inventory_rejects_unlisted_and_generated_files(tmp_path):
    source = tmp_path / "source.txt"
    source.write_text("controlled release byte\n", encoding="utf-8")
    (tmp_path / "SHA256SUMS.txt").write_text(
        f"{_digest(source)}  source.txt\n", encoding="utf-8"
    )
    failures, checked = verify_release(tmp_path)
    assert failures == []
    assert checked == 1

    (tmp_path / "unlisted.txt").write_text("must fail\n", encoding="utf-8")
    failures, _ = verify_release(tmp_path)
    assert "unlisted release file: unlisted.txt" in failures

    cache = tmp_path / "__pycache__" / "module.pyc"
    cache.parent.mkdir()
    cache.write_bytes(b"generated")
    manifest = tmp_path / "SHA256SUMS.txt"
    manifest.write_text(
        manifest.read_text(encoding="utf-8")
        + f"{_digest(cache)}  __pycache__/module.pyc\n"
        + f"{_digest(tmp_path / 'unlisted.txt')}  unlisted.txt\n",
        encoding="utf-8",
    )
    failures, _ = verify_release(tmp_path)
    assert "forbidden generated cache in release: __pycache__/module.pyc" in failures
