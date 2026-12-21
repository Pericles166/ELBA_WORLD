from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any

from .config import ProjectConfig
from .errors import IntegrityError


def child_environment(config: ProjectConfig) -> dict[str, str]:
    env = os.environ.copy()
    for key, value in config.execution_profile["environment"].items():
        env[str(key)] = str(value)
    return env


def qualified_python(config: ProjectConfig) -> Path:
    path = config.root / config.execution_profile["qualified_python"]
    return path.resolve()


def run_qualified(
    config: ProjectConfig,
    args: list[str],
    *,
    timeout: int = 120,
) -> subprocess.CompletedProcess[str]:
    python = qualified_python(config)
    if not python.is_file():
        raise IntegrityError(f"qualified Python missing: {python}")
    return subprocess.run(
        [str(python), *args],
        env=child_environment(config),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=False,
    )


def probe_runtime(config: ProjectConfig) -> dict[str, Any]:
    code = r"""
import json, platform, sys
import numpy, scipy, sklearn, joblib, threadpoolctl
print(json.dumps({
    "python": platform.python_version(),
    "executable": sys.executable,
    "hash_randomization": sys.flags.hash_randomization,
    "packages": {
        "numpy": numpy.__version__,
        "scipy": scipy.__version__,
        "scikit_learn": sklearn.__version__,
        "joblib": joblib.__version__,
        "threadpoolctl": threadpoolctl.__version__,
    },
    "threadpools": threadpoolctl.threadpool_info(),
}, ensure_ascii=False))
"""
    result = run_qualified(config, ["-c", code])
    if result.returncode != 0:
        raise IntegrityError(f"qualified runtime probe failed: {result.stderr.strip()}")
    return json.loads(result.stdout)
