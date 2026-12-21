from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest

from elba_simulation_runtime.baseline import FrozenBaseline
from elba_simulation_runtime.benchmark import run_benchmark
from elba_simulation_runtime.cli import main
from elba_simulation_runtime.engine import SimulationRunner
from elba_simulation_runtime.observation import (
    CommittedObservationPackage,
    ObservationMetadata,
    WritingObservationBatch,
)
from elba_simulation_runtime.scenario import Scenario, load_scenario
from elba_simulation_runtime.session import SessionStore
from elba_simulation_runtime.world_trace import (
    WorldTraceBundle,
    observation_package_from_bundle,
)
from elba_simulation_runtime.writing import (
    AnnualChronicleWriter,
    DailyLogWriter,
    HistoricalAnalysisWriter,
)


def _runner(
    baseline: FrozenBaseline,
    root: Path,
    run_id: str,
    *,
    checkpoint_every: int = 0,
) -> tuple[SimulationRunner, SessionStore]:
    scenario = load_scenario("sr1-1891")
    session = SessionStore(root, run_id)
    return (
        SimulationRunner.new(
            baseline,
            session,
            scenario,
            start_date=date(1891, 1, 1),
            end_date=date(1891, 1, 3),
            resolution="daily",
            seed="integrated-test",
            quiet=True,
            checkpoint_every=checkpoint_every,
        ),
        session,
    )


def _all_keys(value: object) -> set[str]:
    if isinstance(value, dict):
        return set(value).union(*(_all_keys(item) for item in value.values()), set())
    if isinstance(value, list):
        return set().union(*(_all_keys(item) for item in value), set())
    return set()


def test_integrated_scenario_is_pinned_to_initial_state_and_adapter_manifest() -> None:
    scenario = load_scenario("sr1-1891")

    assert scenario.runtime_profile == "SR1_INTEGRATED"
    assert scenario.initial_state_sha256 == (
        "a12da31ea83c3ecb782d2b62a8893079bb4b997b88653a085b9c8a8c50dd6ffd"
    )
    assert scenario.digest == (
        "cb32ddc262b2b80098abb54192eb10559b61be9b782d8aa1ace3b2fa7c297c8b"
    )
    assert scenario.start_date == date(1891, 1, 1)
    manifest = scenario.actor_adapter_manifest
    assert manifest is not None
    assert manifest["classification"] == "DERIVED_NONOFFICIAL_MODEL_ENCODING"
    rules = manifest["rules"]
    assert rules["political_tendency"]["transform"] == (
        "SECURITY_MINUS_PEACE_ORIENTATION_PROXY_V1"
    )
    assert rules["military_posture_war_exhaustion"]["transform"] == (
        "IDENTITY_ALIAS_V1"
    )
    assert scenario.actors["AUT::government"]["military_posture_war_exhaustion"] == (
        0.060792
    )


def test_integrated_execution_rejects_dates_outside_declared_window(
    baseline: FrozenBaseline, tmp_path: Path
) -> None:
    scenario = load_scenario("sr1-1891")
    with pytest.raises(ValueError, match="declared 1891 window"):
        SimulationRunner.new(
            baseline,
            SessionStore(tmp_path, "future-window"),
            scenario,
            start_date=date(1891, 1, 1),
            end_date=date(1892, 1, 1),
            resolution="monthly",
            seed="future",
            quiet=True,
        )


def test_sr2_like_numeric_keys_do_not_reclassify_a_legacy_scenario(
    baseline: FrozenBaseline, tmp_path: Path
) -> None:
    actor = {
        "readiness": 0.4,
        "sensitivity": 0.5,
        "calibration_version": 1.0,
        "goal_security": 0.2,
        "goal_stability": 0.2,
        "goal_growth": 0.2,
        "goal_legitimacy": 0.2,
        "goal_peace": 0.2,
        "constraint_authority": 0.5,
        "constraint_resources": 0.5,
        "constraint_escalation": 0.5,
        "political_tendency": 0.0,
        "diplomatic_memory_threat": 0.0,
        "diplomatic_memory_trust": 0.0,
        "military_posture_readiness": 0.4,
        "military_posture_mobilization": 0.0,
        "military_posture_threat": 0.0,
        "military_posture_war_exhaustion": 0.0,
    }
    scenario = Scenario(
        schema_version="1.0.0",
        name="legacy-key-collision",
        title="Legacy key collision",
        description="A backward-compatibility probe.",
        classification="DIAGNOSTIC",
        official=False,
        start_date=date(1891, 1, 1),
        end_date=date(1891, 1, 1),
        resolution="daily",
        seed=1,
        world={"stability": 0.5, "tension": 0.2},
        actors={"legacy": actor},
        warnings=("NONOFFICIAL TEST",),
    )
    session = SessionStore(tmp_path, "legacy-key-collision")
    outcome = SimulationRunner.new(
        baseline,
        session,
        scenario,
        start_date=scenario.start_date,
        end_date=scenario.end_date,
        resolution="daily",
        seed="1",
        quiet=True,
    ).run()

    assert outcome.lifecycle == "COMPLETED"
    assert "runtime_profile" not in outcome.checkpoint.operator_state
    assert not session.evolution_path.exists()


@pytest.mark.integration
@pytest.mark.reproducibility
def test_pause_resume_closes_trace_observation_and_writing_loop(
    baseline: FrozenBaseline,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    runner, session = _runner(baseline, tmp_path, "integrated-loop")
    paused = runner.run(pause_after=1)
    assert paused.lifecycle == "PAUSED"
    assert paused.checkpoint.operator_state["evolution_log_records"] == 1

    completed = SimulationRunner.resume(baseline, session, quiet=True).run()
    assert completed.lifecycle == "COMPLETED"
    assert completed.state.tick == 3

    result = json.loads(session.result_path.read_text(encoding="utf-8"))
    bindings = result["runtime_bindings"]
    assert bindings["runtime_profile"] == "SR1_INTEGRATED"
    assert bindings["evolution_log_records"] == 3
    assert result["historical_interpretation_handoff"]["trace_ref"][
        "object_id"
    ] != "NOT_MATERIALIZED"
    assert result["historical_interpretation_handoff"]["observation_ref"][
        "object_id"
    ] != "NOT_MATERIALIZED"

    bundle = WorldTraceBundle.from_dict(
        json.loads(session.world_trace_path.read_text(encoding="utf-8")),
        baseline=baseline,
    )
    package = CommittedObservationPackage.from_dict(
        session.read_observation_package()
    )
    assert len(bundle.traces) == completed.state.event_count
    assert len(package.observations) == completed.state.event_count
    assert all(
        item.visibility_class == "OMNISCIENT_DIAGNOSTIC"
        and item.permitted_conversions == ("DIAGNOSTIC_SOURCE",)
        for item in package.trace_refs
    )
    assert all(item.source_ref is None for item in package.source_placeholders)

    batch = WritingObservationBatch.from_packages(
        "writing-batch:integrated-loop", (package,)
    )
    daily = DailyLogWriter().write(batch, day=date(1891, 1, 1))
    annual = AnnualChronicleWriter().write(batch, year=1891)
    analysis = HistoricalAnalysisWriter().write(
        batch,
        start_date=date(1891, 1, 1),
        end_date=date(1891, 1, 3),
        question="What changed in the diagnostic model?",
    )
    assert {daily.kind, annual.kind, analysis.kind} == {
        "DAILY_LOG",
        "ANNUAL_CHRONICLE",
        "HISTORICAL_ANALYSIS",
    }
    assert all(item.publication_status == "NOT_REQUESTED" for item in (daily, annual, analysis))
    assert not (
        _all_keys(batch.to_dict())
        & {
            "world_state",
            "actor_states",
            "random_state",
            "checkpoint_ref",
            "trace_refs",
            "source_placeholders",
        }
    )

    assert (
        main(
            [
                "write",
                "--runtime-dir",
                str(tmp_path),
                "--run-id",
                "integrated-loop",
                "--kind",
                "daily-log",
                "--day",
                "1891-01-01",
            ]
        )
        == 0
    )
    assert "DRAFT_NONOFFICIAL" in capsys.readouterr().out
    assert (session.writing_root / "daily-log.json").is_file()

    original = package.observations[0]
    forged_observation = ObservationMetadata(
        observation_id=original.observation_id,
        trace_id=original.trace_id,
        historical_date=original.historical_date,
        information_cutoff=original.information_cutoff,
        event_type="FORGED_EVENT",
        participant_ids=original.participant_ids,
        observer_id=original.observer_id,
        method_id=original.method_id,
        uncertainty_notes=original.uncertainty_notes,
    )
    forged_package = CommittedObservationPackage(
        package_id=package.package_id,
        run_id=package.run_id,
        trace_refs=package.trace_refs,
        source_placeholders=package.source_placeholders,
        observations=(forged_observation, *package.observations[1:]),
    )
    with session.execution_lock():
        session.write_observation_package(forged_package.to_dict())
    assert (
        main(
            [
                "write",
                "--runtime-dir",
                str(tmp_path),
                "--run-id",
                "integrated-loop",
                "--kind",
                "daily-log",
                "--day",
                "1891-01-01",
            ]
        )
        == 2
    )
    assert "exact committed WorldTrace projection" in capsys.readouterr().err

    subset_entries = bundle.traces[:-1]
    subset_seed = {
        "checkpoint_ref": bundle.checkpoint_ref.to_dict(),
        "trace_refs": [item.world_trace.object_ref.to_dict() for item in subset_entries],
    }
    subset_bundle = WorldTraceBundle(
        bundle_id=f"world-trace-bundle:{baseline.canonical_sha256(subset_seed)}",
        run_id=bundle.run_id,
        checkpoint_ref=bundle.checkpoint_ref,
        traces=subset_entries,
    )
    subset_package = observation_package_from_bundle(subset_bundle)
    with session.execution_lock():
        session.write_world_trace(subset_bundle.to_dict())
        session.write_observation_package(subset_package.to_dict())
    assert (
        main(
            [
                "write",
                "--runtime-dir",
                str(tmp_path),
                "--run-id",
                "integrated-loop",
                "--kind",
                "daily-log",
                "--day",
                "1891-01-01",
            ]
        )
        == 2
    )
    assert "exact committed evolution projection" in capsys.readouterr().err


@pytest.mark.reproducibility
def test_integrated_journals_replay_identically_across_run_ids(
    baseline: FrozenBaseline, tmp_path: Path
) -> None:
    first, first_session = _runner(baseline, tmp_path / "first", "run-a")
    second, second_session = _runner(baseline, tmp_path / "second", "run-b")
    first_outcome = first.run()
    second_outcome = second.run()

    assert (
        first_outcome.state.reproducibility_dict()
        == second_outcome.state.reproducibility_dict()
    )
    assert first_session.events_path.read_bytes() == second_session.events_path.read_bytes()
    assert first_session.rng_trace_path.read_bytes() == second_session.rng_trace_path.read_bytes()
    assert first_session.evolution_path.read_bytes() == second_session.evolution_path.read_bytes()


def test_integrated_benchmark_counts_decisions_effects_and_frames(
    baseline: FrozenBaseline,
) -> None:
    scenario = load_scenario("sr1-1891")
    report = run_benchmark(
        baseline,
        scenario,
        start_date=date(1891, 1, 1),
        end_date=date(1891, 1, 2),
        resolution="daily",
        seed="benchmark",
        sample_ticks=2,
    )

    assert report["schema_version"] == "ELBA-SR1-SR5-BENCHMARK/1"
    assert report["sample_ticks"] == 2
    assert report["sample_decisions"] == 10
    assert report["sample_effect_proposals"] > report["sample_decisions"]
    assert report["sample_evolution_frames"] == 2
    assert report["official"] is False


def test_integrated_long_target_benchmark_never_advances_beyond_1891(
    baseline: FrozenBaseline,
) -> None:
    report = run_benchmark(
        baseline,
        load_scenario("sr1-1891"),
        start_date=date(1891, 1, 1),
        end_date=date(1914, 12, 31),
        resolution="monthly",
        seed="benchmark-projection",
        sample_ticks=500,
    )

    assert report["total_ticks"] == 288
    assert report["sample_ticks"] == 12
    assert report["sample_evolution_frames"] == 12
    assert report["measurement_end_date"] == "1891-12-31"
    assert report["target_only_projection"] is True
    assert any("projected onto the target tick count" in item for item in report["warnings"])
