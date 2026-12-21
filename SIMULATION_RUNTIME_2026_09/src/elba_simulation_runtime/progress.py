"""Operator-facing progress and status projections."""

from __future__ import annotations

import os
import sys
from datetime import UTC, datetime
from typing import Mapping, TextIO

from .state import SimulationState


def format_duration(seconds: float | None) -> str:
    if seconds is None:
        return "--:--:--"
    total = max(0, int(round(seconds)))
    hours, remainder = divmod(total, 3600)
    minutes, secs = divmod(remainder, 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def make_status(
    state: SimulationState,
    operator_state: Mapping[str, object],
    *,
    lifecycle: str,
    phase: str,
    elapsed_seconds: float,
) -> dict[str, object]:
    progress = state.tick / state.total_ticks
    eta = (
        elapsed_seconds * (1.0 - progress) / progress
        if 0.0 < progress < 1.0
        else (0.0 if progress >= 1.0 else None)
    )
    return {
        "schema_version": "ELBA-SR0-RUN-STATUS/1",
        "run_id": state.run_id,
        "lifecycle": lifecycle,
        "start_date": state.start_date,
        "end_date": state.end_date,
        "current_date": state.current_date,
        "resolution": state.resolution,
        "scenario": state.scenario_name,
        "tick": state.tick,
        "total_ticks": state.total_ticks,
        "progress_percent": round(progress * 100.0, 4),
        "elapsed_seconds": elapsed_seconds,
        "eta_seconds": eta,
        "phase": phase,
        "event_count": state.event_count,
        "warnings": list(state.warnings),
        "warning_count": len(state.warnings),
        "state_sha256": operator_state.get("state_sha256"),
        "last_checkpoint_id": operator_state.get("last_checkpoint_id"),
        "last_checkpoint_sha256": operator_state.get("last_checkpoint_sha256"),
        "last_checkpoint_reason": operator_state.get("last_checkpoint_reason"),
        "result_path": operator_state.get("result_path"),
        "pid": os.getpid() if lifecycle in {"INITIALIZING", "RUNNING"} else None,
        "updated_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
    }


def render_progress(
    status: Mapping[str, object],
    *,
    stream: TextIO | None = None,
    include_header: bool = False,
) -> None:
    target = stream or sys.stdout
    if include_header:
        print("-" * 48, file=target)
        print("ELBA WORLD SIMULATION (NONOFFICIAL)", file=target)
        print(f"Run:      {status['run_id']}", file=target)
        print(f"Start:    {status['start_date']}", file=target)
        print(f"End:      {status['end_date']}", file=target)
        print(f"Scenario: {status['scenario']}", file=target)
        print(f"Resolution: {status['resolution']}", file=target)
        print("-" * 48, file=target)
    eta_value = status.get("eta_seconds")
    print(f"Current:  {status['current_date']}", file=target)
    print(f"Tick:     {status['tick']}/{status['total_ticks']}", file=target)
    print(f"Progress: {float(status['progress_percent']):.2f}%", file=target)
    print(f"Elapsed:  {format_duration(float(status['elapsed_seconds']))}", file=target)
    print(
        f"ETA:      {format_duration(float(eta_value) if eta_value is not None else None)}",
        file=target,
    )
    print(f"Phase:    {status['phase']}", file=target)
    print(f"Events:   {status['event_count']}", file=target)
    print(f"Warnings: {status['warning_count']}", file=target)
    print("-" * 48, file=target)
