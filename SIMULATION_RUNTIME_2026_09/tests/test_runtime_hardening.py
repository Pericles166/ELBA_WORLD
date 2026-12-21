from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest

from elba_simulation_runtime.baseline import FrozenBaseline
from elba_simulation_runtime.cli import _default_runtime_root
from elba_simulation_runtime.engine import SimulationRunner
from elba_simulation_runtime.scenario import load_scenario
from elba_simulation_runtime.session import SessionStore, runtime_workspace_root


def _runner(
    baseline: FrozenBaseline, runtime_root: Path, run_id: str
) -> tuple[SimulationRunner, SessionStore]:
    session = SessionStore(runtime_root, run_id)
    runner = SimulationRunner.new(
        baseline,
        session,
        load_scenario("sr0-1891"),
        start_date=date(1891, 1, 1),
        end_date=date(1891, 1, 2),
        resolution="daily",
        seed="same-scientific-seed",
        quiet=True,
    )
    return runner, session


def test_runtime_storage_is_workspace_confined_and_default_is_cwd_independent(
    baseline_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("ELBA_RUNTIME_DATA", raising=False)
    monkeypatch.chdir(baseline_path)
    assert _default_runtime_root() == runtime_workspace_root() / "runtime"
    with pytest.raises(ValueError, match="inside the simulation workspace"):
        SessionStore(baseline_path / "runtime", "forbidden")


@pytest.mark.integration
def test_state_is_deeply_immutable_and_binds_verified_baseline_source(
    baseline: FrozenBaseline, tmp_path: Path
) -> None:
    runner, _ = _runner(baseline, tmp_path, "immutable")
    state = runner.state

    assert state.baseline_source_sha256 == baseline.source_root_sha256
    with pytest.raises(TypeError):
        state.world["tension"] = 1.0  # type: ignore[index]
    actor_id = next(iter(state.actors))
    with pytest.raises(TypeError):
        state.actors[actor_id]["readiness"] = 1.0  # type: ignore[index]
    with pytest.raises(TypeError):
        state.random_state["next_draw_index"] = 10  # type: ignore[index]


@pytest.mark.reproducibility
def test_local_run_id_does_not_change_scientific_trajectory(
    baseline: FrozenBaseline, tmp_path: Path
) -> None:
    left_runner, left_session = _runner(baseline, tmp_path / "left", "local-a")
    right_runner, right_session = _runner(baseline, tmp_path / "right", "local-b")

    left = left_runner.run()
    right = right_runner.run()

    assert left.state.reproducibility_dict() == right.state.reproducibility_dict()
    assert left_session.events_path.read_bytes() == right_session.events_path.read_bytes()
    assert left_session.rng_trace_path.read_bytes() == right_session.rng_trace_path.read_bytes()
    left_result = json.loads(left_session.result_path.read_text(encoding="utf-8"))
    right_result = json.loads(right_session.result_path.read_text(encoding="utf-8"))
    for field in (
        "final_state_sha256",
        "event_chain_head",
        "rng_trace_head",
        "scheduler_manifest_sha256",
        "transaction_candidate_sha256",
        "transaction_checkpoint_sha256",
        "adapter_configuration_sha256",
    ):
        assert left_result["runtime_bindings"][field] == right_result[
            "runtime_bindings"
        ][field]


@pytest.mark.integration
def test_result_envelope_is_content_bound_and_records_reproduction_inputs(
    baseline: FrozenBaseline, tmp_path: Path
) -> None:
    runner, session = _runner(baseline, tmp_path, "result-binding")
    runner.run()
    document = json.loads(session.result_path.read_text(encoding="utf-8"))
    content_sha256 = document.pop("content_sha256")

    assert baseline.canonical_sha256(document) == content_sha256
    bindings = document["runtime_bindings"]
    assert bindings["baseline_source_root_sha256"] == baseline.source_root_sha256
    assert bindings["random_seed"] == "same-scientific-seed"
    assert bindings["random_root"]
    assert bindings["adapter_configuration_sha256"]
    assert bindings["event_log_sha256"]
    assert bindings["rng_trace_log_sha256"]


@pytest.mark.integration
def test_execution_lock_prevents_a_second_writer(
    baseline: FrozenBaseline, tmp_path: Path
) -> None:
    runner, session = _runner(baseline, tmp_path, "locked")
    with session.execution_lock():
        with pytest.raises(RuntimeError, match="active simulation process"):
            runner.run()
