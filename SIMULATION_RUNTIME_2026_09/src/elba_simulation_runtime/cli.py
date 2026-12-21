"""Command-line operator interface for the SR-0 through SR-7 runtime."""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date
from pathlib import Path

from . import (
    BUILT_IN_WORLD_PACKAGE,
    BUILT_IN_SR7_WORLD_PACKAGE,
    SUPPORTED_RESOLUTIONS,
    __version__,
    load_initial_state,
    load_scenario,
    load_world_package,
    load_sr7_world_package,
)
from .baseline import default_baseline_path, load_frozen_baseline
from .benchmark import render_benchmark, run_benchmark
from .checkpoint import RuntimeCheckpointStore
from .engine import SimulationRunner, request_pause
from .progress import render_progress
from .session import SessionStore, runtime_workspace_root
from .observation import CommittedObservationPackage, WritingObservationBatch
from .writing import AnnualChronicleWriter, DailyLogWriter, HistoricalAnalysisWriter
from .world_trace import (
    WorldTraceBundle,
    derive_committed_observation,
    load_evolution_frames,
    observation_package_from_bundle,
)


def _date(value: str) -> date:
    try:
        parsed = date.fromisoformat(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("date must use YYYY-MM-DD") from error
    if parsed.isoformat() != value:
        raise argparse.ArgumentTypeError("date must use YYYY-MM-DD")
    return parsed


def _default_runtime_root() -> Path:
    configured = os.environ.get("ELBA_RUNTIME_DATA")
    return Path(configured) if configured else runtime_workspace_root() / "runtime"


def _default_baseline_root() -> Path:
    configured = os.environ.get("ELBA_ENGINEERING_BASELINE")
    return Path(configured) if configured else default_baseline_path()


def _add_paths(parser: argparse.ArgumentParser, *, baseline: bool) -> None:
    parser.add_argument(
        "--runtime-dir",
        type=Path,
        default=_default_runtime_root(),
        help="workspace-local mutable run-data root (default: <workspace>/runtime)",
    )
    if baseline:
        parser.add_argument(
            "--baseline-path",
            type=Path,
            default=_default_baseline_root(),
            help="read-only ELBA WORLD V3 engineering baseline",
        )


def _add_run_controls(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--run-id", default="default", help="local run identity")
    parser.add_argument(
        "--progress-every", type=int, default=1, metavar="TICKS"
    )
    parser.add_argument(
        "--checkpoint-every",
        type=int,
        default=0,
        metavar="TICKS",
        help=(
            "periodic checkpoint cadence; 0 disables periodic checkpoints "
            "(integrated runs still checkpoint initialization, pause, and final)"
        ),
    )
    parser.add_argument(
        "--tick-delay",
        type=float,
        default=0.0,
        metavar="SECONDS",
        help="optional operator-observation delay between ticks",
    )
    parser.add_argument("--quiet", action="store_true", help="suppress progress blocks")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="elba",
        description="ELBA WORLD nonofficial historical simulation runtime",
    )
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)

    simulate = commands.add_parser("simulate", help="start a new simulation")
    simulate.add_argument("--start-date", type=_date)
    simulate.add_argument("--end-date", type=_date)
    simulate.add_argument("--scenario", default="sr0-1891")
    simulate.add_argument("--resolution", choices=SUPPORTED_RESOLUTIONS)
    simulate.add_argument("--seed")
    simulate.add_argument(
        "--pause-after",
        type=int,
        metavar="TICKS",
        help="pause after this absolute tick (useful for controlled runs)",
    )
    _add_run_controls(simulate)
    _add_paths(simulate, baseline=True)

    resume = commands.add_parser("resume", help="resume a checkpointed run")
    _add_run_controls(resume)
    _add_paths(resume, baseline=True)

    pause = commands.add_parser(
        "pause", help="request pause at the next safe tick boundary"
    )
    pause.add_argument("--run-id", default="default")
    _add_paths(pause, baseline=False)

    status = commands.add_parser("status", help="show persisted run progress")
    status.add_argument("--run-id", default="default")
    status.add_argument("--json", action="store_true")
    _add_paths(status, baseline=False)

    benchmark = commands.add_parser(
        "benchmark", help="measure throughput and estimate completion time"
    )
    benchmark.add_argument("--start-date", type=_date, default=date(1891, 1, 1))
    benchmark.add_argument("--end-date", type=_date, default=date(1914, 12, 31))
    benchmark.add_argument("--scenario", default="sr0-1891")
    benchmark.add_argument(
        "--resolution", choices=SUPPORTED_RESOLUTIONS, default="monthly"
    )
    benchmark.add_argument("--seed")
    benchmark.add_argument("--sample-ticks", type=int, default=500)
    benchmark.add_argument("--json", action="store_true")
    _add_paths(benchmark, baseline=True)

    initial_state = commands.add_parser(
        "initial-state", help="inspect the provenance-bound SR-1 Day-0 snapshot"
    )
    initial_state.add_argument("--json", action="store_true")

    world_package = commands.add_parser(
        "world-package",
        help="validate an SR-6 nonofficial historical world package",
    )
    world_package.add_argument("source", nargs="?", default=BUILT_IN_WORLD_PACKAGE)
    world_package.add_argument("--json", action="store_true")

    full_world = commands.add_parser(
        "full-world",
        help="validate an SR-7 nonofficial full historical world package",
    )
    full_world.add_argument(
        "source", nargs="?", default=BUILT_IN_SR7_WORLD_PACKAGE
    )
    full_world.add_argument("--json", action="store_true")

    write = commands.add_parser(
        "write", help="draft text from a committed diagnostic observation package"
    )
    write.add_argument("--run-id", default="default")
    write.add_argument(
        "--kind",
        required=True,
        choices=("daily-log", "annual-chronicle", "historical-analysis"),
    )
    write.add_argument("--day", type=_date, help="required by daily-log")
    write.add_argument("--year", type=int, help="required by annual-chronicle")
    write.add_argument(
        "--start-date", type=_date, help="required by historical-analysis"
    )
    write.add_argument(
        "--end-date", type=_date, help="required by historical-analysis"
    )
    write.add_argument(
        "--question", help="required by historical-analysis"
    )
    _add_paths(write, baseline=True)
    return parser


def _run_command(args: argparse.Namespace) -> int:
    if args.command == "simulate":
        scenario = load_scenario(args.scenario)
        start_date = args.start_date or scenario.start_date
        end_date = args.end_date or scenario.end_date
        resolution = args.resolution or scenario.resolution
        seed = args.seed if args.seed is not None else str(scenario.seed)
        baseline = load_frozen_baseline(args.baseline_path)
        session = SessionStore(args.runtime_dir, args.run_id)
        runner = SimulationRunner.new(
            baseline,
            session,
            scenario,
            start_date=start_date,
            end_date=end_date,
            resolution=resolution,
            seed=str(seed),
            quiet=args.quiet,
            progress_every=args.progress_every,
            checkpoint_every=args.checkpoint_every,
            tick_delay=args.tick_delay,
        )
        outcome = runner.run(pause_after=args.pause_after)
        if not args.quiet and outcome.lifecycle == "PAUSED":
            print(f"Paused checkpoint: {outcome.checkpoint.payload_path}")
        return 0

    if args.command == "resume":
        baseline = load_frozen_baseline(args.baseline_path)
        session = SessionStore(args.runtime_dir, args.run_id)
        runner = SimulationRunner.resume(
            baseline,
            session,
            quiet=args.quiet,
            progress_every=args.progress_every,
            checkpoint_every=args.checkpoint_every,
            tick_delay=args.tick_delay,
        )
        runner.run()
        return 0

    if args.command == "pause":
        status = request_pause(SessionStore(args.runtime_dir, args.run_id))
        print(
            f"Pause requested for {args.run_id}; current safe-boundary status: "
            f"{status['current_date']} tick {status['tick']}/{status['total_ticks']}"
        )
        return 0

    if args.command == "status":
        status = SessionStore(args.runtime_dir, args.run_id).read_status()
        if args.json:
            print(json.dumps(status, sort_keys=True, separators=(",", ":")))
        else:
            render_progress(status, include_header=True)
            print(f"Lifecycle: {status['lifecycle']}")
            if status.get("last_checkpoint_id"):
                print(
                    f"Checkpoint: {status['last_checkpoint_id']} "
                    f"({status['last_checkpoint_sha256']})"
                )
            if status.get("result_path"):
                print(f"Result: {status['result_path']}")
            if status.get("error"):
                print(f"Error: {status['error']}")
        return 0

    if args.command == "benchmark":
        scenario = load_scenario(args.scenario)
        seed = args.seed if args.seed is not None else str(scenario.seed)
        baseline = load_frozen_baseline(args.baseline_path)
        report = run_benchmark(
            baseline,
            scenario,
            start_date=args.start_date,
            end_date=args.end_date,
            resolution=args.resolution,
            seed=str(seed),
            sample_ticks=args.sample_ticks,
        )
        print(render_benchmark(report, as_json=args.json))
        return 0

    if args.command == "initial-state":
        initial = load_initial_state()
        if args.json:
            print(json.dumps(initial.to_dict(), ensure_ascii=False, sort_keys=True))
        else:
            print("ELBA WORLD INITIAL STATE (NONOFFICIAL)")
            print(f"Identity: {initial.initial_state_id}")
            print(f"Boundary: {initial.valid_date.isoformat()}")
            print(f"Digest: {initial.digest}")
            print(f"Actors: {len(initial.actors)}")
            print(f"Sources: {len(initial.source_refs)} (provenance closed)")
            print("Authority: Actual=false Canon=false Publication=false")
        return 0

    if args.command == "world-package":
        package = load_world_package(args.source)
        if args.json:
            print(json.dumps(package.to_dict(), ensure_ascii=False, sort_keys=True))
        else:
            print("ELBA WORLD HISTORICAL WORLD PACKAGE")
            print(f"Identity: {package.package_id}")
            print(f"Classification: {package.classification}")
            print(f"Effective date: {package.effective_date.isoformat()}")
            print(f"Source cutoff: {package.source_cutoff}")
            print(f"Digest: {package.digest}")
            print(f"Source assets: {len(package.source_assets)}")
            print("Authority: Actual=false Canon=false Publication=false")
        return 0

    if args.command == "full-world":
        package = load_sr7_world_package(args.source)
        coverage = package.world_state.document["coverage"]
        if args.json:
            print(json.dumps(package.to_dict(), ensure_ascii=False, sort_keys=True))
        else:
            print("ELBA WORLD SR7 FULL HISTORICAL WORLD PACKAGE (NONOFFICIAL)")
            print(f"Identity: {package.package_id}")
            print(f"Classification: {package.document['classification']}")
            print(f"Effective date: {package.effective_date}")
            print(f"Package digest: {package.digest}")
            print(f"Initialization root: {package.initialization_root_sha256}")
            print(f"World state: {package.world_state.digest}")
            print(f"Reconciliation: {package.reconciliation.digest}")
            print(
                "Coverage: "
                f"{coverage['structural_countries_represented']}/64 countries; "
                f"{coverage['runtime_actors_represented']}/233 actors represented; "
                f"{coverage['runtime_actors_executable']}/233 actors executable"
            )
            print("Authority: Actual=false Canon=false Publication=false")
        return 0

    if args.command == "write":
        baseline = load_frozen_baseline(args.baseline_path)
        session = SessionStore(args.runtime_dir, args.run_id)
        with session.execution_lock():
            committed = RuntimeCheckpointStore(baseline, session).load_current()
            if (
                committed.operator_state.get("last_checkpoint_reason") != "COMPLETE"
                or committed.state.tick != committed.state.total_ticks
            ):
                raise ValueError("writing requires a final COMPLETE checkpoint")
            package = CommittedObservationPackage.from_dict(
                session.read_observation_package()
            )
            bundle = WorldTraceBundle.from_json(
                session.world_trace_path.read_bytes(), baseline=baseline
            )
            if bundle.run_id != session.run_id:
                raise ValueError("WorldTrace bundle belongs to a different run")
            projected_package = observation_package_from_bundle(bundle)
            if projected_package.to_dict() != package.to_dict():
                raise ValueError(
                    "observation package is not the exact committed WorldTrace projection"
                )
            expected_bundle, expected_package = derive_committed_observation(
                baseline,
                session,
                committed,
                load_evolution_frames(baseline, session),
            )
            if expected_bundle.to_dict() != bundle.to_dict():
                raise ValueError(
                    "WorldTrace bundle is not the exact committed evolution projection"
                )
            if expected_package.to_dict() != package.to_dict():
                raise ValueError(
                    "observation package is not authenticated by committed evolution"
                )
            repository = baseline.checkpoint.CheckpointRepository(session.run_root)
            current = repository.current_hash(session.run_id)
            if (
                current is None
                or bundle.checkpoint_ref.sha256 != current
            ):
                raise ValueError("WorldTrace bundle does not bind checkpoint CURRENT")
            if current is None or any(
                item.checkpoint_sha256 != current
                or item.branch_id != session.run_id
                for item in package.trace_refs
            ):
                raise ValueError(
                    "observation package does not bind checkpoint CURRENT"
                )
            checkpoint_ids = {item.checkpoint_id for item in package.trace_refs}
            if len(checkpoint_ids) != 1:
                raise ValueError("observation package spans multiple checkpoints")
            manifest = repository.load_manifest(session.run_id, checkpoint_ids.pop())
            if manifest.get("content_sha256") != current:
                raise ValueError("observation package checkpoint is not committed")
            batch = WritingObservationBatch.from_packages(
                f"writing-batch:{args.run_id}:{package.content_sha256[:16]}",
                (package,),
            )
            if args.kind == "daily-log":
                if args.day is None:
                    raise ValueError("daily-log requires --day")
                artifact = DailyLogWriter().write(batch, day=args.day)
            elif args.kind == "annual-chronicle":
                if args.year is None:
                    raise ValueError("annual-chronicle requires --year")
                artifact = AnnualChronicleWriter().write(batch, year=args.year)
            else:
                if (
                    args.start_date is None
                    or args.end_date is None
                    or args.question is None
                ):
                    raise ValueError(
                        "historical-analysis requires --start-date, --end-date, and --question"
                    )
                artifact = HistoricalAnalysisWriter().write(
                    batch,
                    start_date=args.start_date,
                    end_date=args.end_date,
                    question=args.question,
                )
            path = session.write_draft(artifact.kind, artifact.to_dict())
        print(f"Draft: {path}")
        print(f"Content SHA-256: {artifact.content_sha256}")
        print("Status: DRAFT_NONOFFICIAL; publication authority NOT_REQUESTED")
        return 0

    raise AssertionError(f"unhandled command {args.command!r}")


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return _run_command(args)
    except (
        FileNotFoundError,
        FileExistsError,
        TypeError,
        ValueError,
        RuntimeError,
    ) as error:
        print(f"elba: error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
