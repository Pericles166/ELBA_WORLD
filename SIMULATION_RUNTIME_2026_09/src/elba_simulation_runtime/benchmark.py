"""In-memory throughput benchmark for estimating historical run duration."""

from __future__ import annotations

import ctypes
import json
import os
import time
import tracemalloc
from copy import deepcopy
from datetime import date
from typing import Any

from .baseline import FrozenBaseline, V3RuntimeAdapter
from .calendar import build_tick_periods
from .evolution import EvolutionFrame
from .scenario import Scenario


def _working_set_bytes() -> int | None:
    if os.name == "nt":
        try:
            from ctypes import wintypes

            class ProcessMemoryCounters(ctypes.Structure):
                _fields_ = [
                    ("cb", wintypes.DWORD),
                    ("PageFaultCount", wintypes.DWORD),
                    ("PeakWorkingSetSize", ctypes.c_size_t),
                    ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t),
                    ("PeakPagefileUsage", ctypes.c_size_t),
                ]

            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            psapi = ctypes.WinDLL("psapi", use_last_error=True)
            kernel32.GetCurrentProcess.argtypes = []
            kernel32.GetCurrentProcess.restype = wintypes.HANDLE
            psapi.GetProcessMemoryInfo.argtypes = [
                wintypes.HANDLE,
                ctypes.POINTER(ProcessMemoryCounters),
                wintypes.DWORD,
            ]
            psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
            counters = ProcessMemoryCounters()
            counters.cb = ctypes.sizeof(counters)
            process = kernel32.GetCurrentProcess()
            ok = psapi.GetProcessMemoryInfo(
                process, ctypes.byref(counters), counters.cb
            )
            return int(counters.WorkingSetSize) if ok else None
        except (AttributeError, OSError):
            return None
    try:
        import resource

        maximum = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return int(maximum * (1 if os.uname().sysname == "Darwin" else 1024))
    except (AttributeError, ImportError, OSError):
        return None


def run_benchmark(
    baseline: FrozenBaseline,
    scenario: Scenario,
    *,
    start_date: date,
    end_date: date,
    resolution: str,
    seed: str,
    sample_ticks: int = 500,
) -> dict[str, Any]:
    if sample_ticks <= 0:
        raise ValueError("sample_ticks must be positive")
    periods = build_tick_periods(start_date, end_date, resolution)
    outside_declared_window = (
        start_date < scenario.start_date or end_date > scenario.end_date
    )
    measurement_plan = periods
    if scenario.runtime_profile == "SR1_INTEGRATED" and outside_declared_window:
        # Benchmark the calibrated profile only where it is declared valid,
        # then project throughput onto the requested tick count.  This answers
        # the operational sizing question without evolving the model into an
        # undeclared historical window.
        measurement_plan = build_tick_periods(
            scenario.start_date, scenario.end_date, resolution
        )
    measured_periods = measurement_plan[: min(sample_ticks, len(measurement_plan))]
    adapter = V3RuntimeAdapter(
        baseline,
        run_id="sr0-benchmark",
        scenario_id=scenario.name,
        resolution=resolution,
        seed=seed,
        actor_ids=tuple(scenario.actors),
        runtime_profile=scenario.runtime_profile,
        initial_state_sha256=scenario.initial_state_sha256,
    )
    world = {key: float(value) for key, value in scenario.world.items()}
    actors = {
        actor_id: {key: float(value) for key, value in actor.items()}
        for actor_id, actor in scenario.actors.items()
    }
    parent_sha256 = baseline.canonical_sha256(
        {"world": world, "actors": actors, "tick": 0}
    )
    event_count = 0
    decision_count = 0
    effect_count = 0
    evolution_frame_count = 0
    evolution_chain_head = "0" * 64
    tracemalloc.start()
    started = time.perf_counter()
    for tick_index, period in enumerate(measured_periods):
        outcome = adapter.step(
            at=period.end_date,
            tick_index=tick_index,
            world=world,
            actors=actors,
            parent_state_sha256=parent_sha256,
        )
        world = outcome.world
        actors = outcome.actors
        event_count += len(outcome.events)
        decision_count += len(outcome.decisions)
        effect_count += len(outcome.effect_proposals)
        resulting_sha256 = baseline.canonical_sha256(
            {
                "world": world,
                "actors": actors,
                "tick": tick_index + 1,
                "candidate": outcome.transaction_candidate_sha256,
            }
        )
        if scenario.runtime_profile == "SR1_INTEGRATED":
            frame = EvolutionFrame(
                tick_index=tick_index,
                historical_date=period.end_date.isoformat(),
                parent_state_sha256=parent_sha256,
                resulting_state_sha256=resulting_sha256,
                decisions=outcome.decisions,
                effect_proposals=outcome.effect_proposals,
                events=outcome.causal_events,
            )
            evolution_chain_head = baseline.canonical_sha256(
                {
                    "previous_sha256": evolution_chain_head,
                    "frame": frame.to_dict(),
                }
            )
            evolution_frame_count += 1
        parent_sha256 = resulting_sha256
    elapsed = time.perf_counter() - started
    current_traced, peak_traced = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    measured_ticks = len(measured_periods)
    ticks_per_second = measured_ticks / elapsed if elapsed else float("inf")
    events_per_second = event_count / elapsed if elapsed else float("inf")
    estimated_seconds = len(periods) / ticks_per_second if ticks_per_second else None
    rss = _working_set_bytes()
    warnings = list(scenario.warnings)
    if outside_declared_window:
        if scenario.runtime_profile == "SR1_INTEGRATED":
            warnings.append(
                "BENCHMARK TARGET EXTENDS BEYOND THE DECLARED 1891 WINDOW; "
                "the model was measured only inside that window and throughput "
                "was projected onto the target tick count."
            )
        else:
            warnings.append(
                "BENCHMARK WINDOW EXTENDS BEYOND THE SCENARIO'S DECLARED "
                "DIAGNOSTIC WINDOW; timing remains operational only."
            )
    report = {
        "schema_version": "ELBA-SR0-BENCHMARK/1",
        "scenario": scenario.name,
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "resolution": resolution,
        "total_ticks": len(periods),
        "sample_ticks": measured_ticks,
        "sample_events": event_count,
        "elapsed_seconds": elapsed,
        "ticks_per_second": ticks_per_second,
        "events_per_second": events_per_second,
        "estimated_completion_seconds": estimated_seconds,
        "memory": {
            "current_traced_bytes": current_traced,
            "peak_traced_bytes": peak_traced,
            "working_set_bytes": rss,
        },
        "warnings": warnings,
        "baseline_revision": baseline.revision,
        "baseline_source_root_sha256": baseline.source_root_sha256,
        "baseline_conformance_index_sha256": baseline.conformance_index_sha256,
        "configuration_sha256": adapter.configuration_sha256,
        "official": False,
    }
    if scenario.runtime_profile == "SR1_INTEGRATED":
        report.update(
            {
                "schema_version": "ELBA-SR1-SR5-BENCHMARK/1",
                "runtime_profile": scenario.runtime_profile,
                "initial_state_sha256": scenario.initial_state_sha256,
                "measurement_start_date": measured_periods[0].start_date.isoformat(),
                "measurement_end_date": measured_periods[-1].end_date.isoformat(),
                "target_only_projection": outside_declared_window,
                "sample_decisions": decision_count,
                "sample_effect_proposals": effect_count,
                "sample_evolution_frames": evolution_frame_count,
                "sample_evolution_chain_head": evolution_chain_head,
                "decisions_per_second": (
                    decision_count / elapsed if elapsed else float("inf")
                ),
                "effect_proposals_per_second": (
                    effect_count / elapsed if elapsed else float("inf")
                ),
            }
        )
    return report


def render_benchmark(report: dict[str, Any], *, as_json: bool = False) -> str:
    if as_json:
        return json.dumps(
            report,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
    memory = report["memory"]
    rss = memory["working_set_bytes"]
    estimated = report["estimated_completion_seconds"]
    lines = [
            "ELBA WORLD BENCHMARK (NONOFFICIAL)",
            f"Window: {report['start_date']} -> {report['end_date']}",
            f"Resolution: {report['resolution']}",
            f"Measured: {report['sample_ticks']} ticks / {report['sample_events']} events",
            f"Ticks/sec: {float(report['ticks_per_second']):.2f}",
            f"Events/sec: {float(report['events_per_second']):.2f}",
            f"Peak traced memory: {int(memory['peak_traced_bytes']) / 1048576:.2f} MiB",
            f"Working set: {int(rss) / 1048576:.2f} MiB" if rss is not None else "Working set: unavailable",
            f"Estimated completion: {float(estimated):.2f} seconds" if estimated is not None else "Estimated completion: unavailable",
            f"Warnings: {len(report['warnings'])}",
    ]
    if report.get("runtime_profile") == "SR1_INTEGRATED":
        lines.insert(
            4,
            "Evolution: "
            f"{report['sample_decisions']} decisions / "
            f"{report['sample_effect_proposals']} effect proposals / "
            f"{report['sample_evolution_frames']} frames",
        )
        if report.get("target_only_projection"):
            lines.insert(
                2,
                "Measured validity window: "
                f"{report['measurement_start_date']} -> "
                f"{report['measurement_end_date']} (target duration projected only)",
            )
    return "\n".join(lines)
