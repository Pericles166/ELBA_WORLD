"""Verify Round-2 entry identity without mutating any protected artifact."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

from workspace_guard import PROJECT_ROOT, WORKSPACE_ROOT


EXPECTED = {
    PROJECT_ROOT / "ARCH_REVIEW_2026_08/RESOLUTION/ELBA_WORLD_ARCHITECTURE_DECISION_RESOLUTION_v1.0.md": "c5a312122e40cd3fbddd20dd39b77b810bb2df91aca5a6b9c08bd81df311e718",
    PROJECT_ROOT / "ARCH_REVIEW_2026_08/RESOLUTION/ELBA_WORLD_ARCHITECTURE_BASELINE_STATUS_v1.0.md": "75481038b272e7c8ecc5a432c68b70446770b85c095ba47f16e65b84059cac93",
    PROJECT_ROOT / "ENGINEERING_TRANSITION_2026_08/ROUND_1/ELBA_WORLD_V3_FINAL_ENGINEERING_SPECIFICATION_v1.0.md": "1b487e6e2d1279592c4ed24544af03c6a817e7356822eaad896592d0eb636d9f",
    PROJECT_ROOT / "ENGINEERING_TRANSITION_2026_08/ROUND_1/ELBA_WORLD_V3_GUI_AND_CONTROL_CENTER_SPECIFICATION_v1.0.md": "8d056d5a9cbd242d1f3fc7f6e05617f6ddfcb4be5838968de8a13bf47797b189",
    PROJECT_ROOT / "ENGINEERING_TRANSITION_2026_08/ROUND_1/ELBA_WORLD_V3_ROUND2_IMPLEMENTATION_BLUEPRINT_v1.0.md": "b25a09749d3f2d04b34e4df00248eb4c421e2906ebf2ade8a2477c1064d920c3",
    PROJECT_ROOT / "ENGINEERING_TRANSITION_2026_08/ROUND_1/ELBA_WORLD_ROUND1_ENGINEERING_HANDOFF_v1.0.md": "3ea036047f2307b3291557be89b31aa3c665e2a32cbe0cf691c9d043f52a64f4",
    WORKSPACE_ROOT / "WORKSPACE_POLICY.md": "1dd8c20c11062ed98548eaad3137aefda09ec31fe9b061303380bc3a905dfc55",
    # WP01 added only build-artifact exclusions; bind the verifier to that
    # committed policy revision so later packages still fail on new drift.
    WORKSPACE_ROOT / ".gitignore": "e917477dbf24aa91f17d60026a7e1232ba8266d025555908bc9e4849aeb9cb4c",
}
EXPECTED_BRANCH = "engineering/v3-complete-implementation"
POLICY_HEAD = "00db3ccf62fa5f2504d1c91cfb1d2621174aeee8"


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def git(*args: str) -> str:
    return subprocess.check_output(
        ["git", "-c", f"safe.directory={WORKSPACE_ROOT.as_posix()}", "-C", str(WORKSPACE_ROOT), *args],
        text=True,
        encoding="utf-8",
    ).strip()


def main() -> int:
    failures: list[str] = []
    artifacts = []
    for path, expected in EXPECTED.items():
        actual = digest(path) if path.is_file() else "MISSING"
        artifacts.append({"path": str(path), "expected_sha256": expected, "actual_sha256": actual, "match": actual == expected})
        if actual != expected:
            failures.append(str(path))
    branch = git("branch", "--show-current")
    head = git("rev-parse", "HEAD")
    ancestor = subprocess.run(
        ["git", "-c", f"safe.directory={WORKSPACE_ROOT.as_posix()}", "-C", str(WORKSPACE_ROOT), "merge-base", "--is-ancestor", POLICY_HEAD, "HEAD"],
        check=False,
    ).returncode == 0
    if branch != EXPECTED_BRANCH:
        failures.append(f"branch:{branch}")
    if not ancestor:
        failures.append(f"policy-head-not-ancestor:{head}")
    result = {
        "schema": "ELBA-V3-CONTROLLING-INPUT-VERIFICATION-1",
        "status": "PASS" if not failures else "FAIL",
        "branch": branch,
        "head": head,
        "policy_head": POLICY_HEAD,
        "policy_head_is_ancestor": ancestor,
        "artifacts": artifacts,
        "failures": failures,
    }
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if not failures else 2


if __name__ == "__main__":
    sys.exit(main())
