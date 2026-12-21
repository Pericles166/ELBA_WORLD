from __future__ import annotations

import os
from pathlib import Path

import pytest

from elba_simulation_runtime.baseline import FrozenBaseline, load_frozen_baseline


@pytest.fixture(scope="session")
def baseline_path() -> Path:
    return Path(
        os.environ.get(
            "ELBA_ENGINEERING_BASELINE",
            r"D:\ELBA_WORLD\ENGINEERING_TRANSITION_2026_08\ROUND_2_WORKSPACE",
        )
    )


@pytest.fixture(scope="session")
def baseline(baseline_path: Path) -> FrozenBaseline:
    return load_frozen_baseline(baseline_path)
