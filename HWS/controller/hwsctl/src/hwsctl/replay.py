from __future__ import annotations

import json
from typing import Any

from .config import ProjectConfig
from .runtime import run_qualified


def replay_current(config: ProjectConfig) -> dict[str, Any]:
    checkpoint = config.path("official_checkpoint")
    result = run_qualified(
        config,
        ["-m", "hws32", "replay", "--trace", str(checkpoint)],
    )
    if result.returncode != 0:
        return {
            "schema": "HWSCTL-REPLAY-RESULT-1",
            "passed": False,
            "exit_code": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr,
        }

    payload = json.loads(result.stdout)
    expected = config.document["official_semantics"]
    checks = {
        "hws_replay_passed": payload.get("passed") is True,
        "event_count": payload.get("event_count") == expected["event_count"],
        "final_state_sha256":
            payload.get("final_state_sha256") == expected["final_state_sha256"],
        "final_event_sha256":
            payload.get("final_event_sha256") == expected["final_event_sha256"],
    }
    return {
        "schema": "HWSCTL-REPLAY-RESULT-1",
        "passed": all(checks.values()),
        "exit_code": 0,
        "checks": checks,
        "result": payload,
    }
