from __future__ import annotations

import json
from pathlib import Path

from elba_simulation_runtime.cli import main


def test_cli_simulate_displays_operator_progress_and_status(
    baseline_path: Path, tmp_path: Path, capsys
) -> None:
    arguments = [
        "simulate",
        "--start-date",
        "1891-01-01",
        "--end-date",
        "1891-01-01",
        "--resolution",
        "daily",
        "--run-id",
        "cli-probe",
        "--runtime-dir",
        str(tmp_path),
        "--baseline-path",
        str(baseline_path),
    ]
    assert main(arguments) == 0
    output = capsys.readouterr().out
    for label in (
        "ELBA WORLD SIMULATION",
        "Current:",
        "Tick:",
        "Progress:",
        "Elapsed:",
        "ETA:",
        "Phase:",
        "Events:",
        "Warnings:",
    ):
        assert label in output

    assert (
        main(
            [
                "status",
                "--run-id",
                "cli-probe",
                "--runtime-dir",
                str(tmp_path),
                "--json",
            ]
        )
        == 0
    )
    status = json.loads(capsys.readouterr().out)
    assert status["lifecycle"] == "COMPLETED"
    assert status["tick"] == 1
    assert status["last_checkpoint_id"]


def test_benchmark_reports_throughput_memory_and_estimate(
    baseline_path: Path, tmp_path: Path, capsys
) -> None:
    del tmp_path
    assert (
        main(
            [
                "benchmark",
                "--start-date",
                "1891-01-01",
                "--end-date",
                "1891-03-31",
                "--resolution",
                "monthly",
                "--sample-ticks",
                "3",
                "--baseline-path",
                str(baseline_path),
                "--json",
            ]
        )
        == 0
    )
    report = json.loads(capsys.readouterr().out)
    assert report["sample_ticks"] == 3
    assert report["ticks_per_second"] > 0
    assert report["events_per_second"] > 0
    assert report["estimated_completion_seconds"] > 0
    assert report["memory"]["peak_traced_bytes"] > 0
    assert report["official"] is False
