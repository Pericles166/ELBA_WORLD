from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest

from elba_simulation_runtime.baseline import FrozenBaseline
from elba_simulation_runtime.engine import SimulationRunner, request_pause
from elba_simulation_runtime.scenario import load_scenario
from elba_simulation_runtime.session import SessionStore


def _new_runner(
    baseline: FrozenBaseline,
    root: Path,
    *,
    run_id: str,
    end_date: date = date(1891, 1, 3),
) -> tuple[SimulationRunner, SessionStore]:
    scenario = load_scenario("sr0-1891")
    session = SessionStore(root, run_id)
    runner = SimulationRunner.new(
        baseline,
        session,
        scenario,
        start_date=date(1891, 1, 1),
        end_date=end_date,
        resolution="daily",
        seed="1891",
        quiet=True,
    )
    return runner, session


@pytest.mark.integration
def test_real_v3_tick_advances_and_checkpoint_contains_complete_restart_state(
    baseline: FrozenBaseline, tmp_path: Path
) -> None:
    runner, session = _new_runner(baseline, tmp_path, run_id="checkpoint-probe")
    outcome = runner.run(pause_after=1)

    assert outcome.lifecycle == "PAUSED"
    assert outcome.state.tick == 1
    assert outcome.state.current_date == "1891-01-01"
    assert outcome.state.event_count >= 1
    assert len(outcome.state.scheduler_manifest_sha256) == 64
    status = session.read_status()
    assert status["progress_percent"] > 0
    assert status["lifecycle"] == "PAUSED"
    assert outcome.checkpoint.payload_path.is_file()

    payload = json.loads(outcome.checkpoint.payload_path.read_text(encoding="utf-8"))
    persisted = payload["body"]["simulation_state"]
    assert persisted["current_date"] == "1891-01-01"
    assert persisted["tick"] == 1
    assert persisted["random_state"]["seed"] == "1891"
    assert persisted["random_state"]["next_draw_index"] == 1
    assert persisted["actors"]
    assert persisted["world"]
    assert len(persisted["event_chain_head"]) == 64


@pytest.mark.reproducibility
def test_checkpoint_resume_matches_uninterrupted_state_events_and_rng(
    baseline: FrozenBaseline, tmp_path: Path
) -> None:
    resumed_runner, resumed_session = _new_runner(
        baseline, tmp_path / "resumed", run_id="equivalent-run"
    )
    assert resumed_runner.run(pause_after=1).lifecycle == "PAUSED"
    resumed = SimulationRunner.resume(
        baseline, resumed_session, quiet=True
    ).run()
    assert resumed.lifecycle == "COMPLETED"

    direct_runner, direct_session = _new_runner(
        baseline, tmp_path / "direct", run_id="equivalent-run"
    )
    direct = direct_runner.run()
    assert direct.lifecycle == "COMPLETED"

    resumed_status = resumed_session.read_status()
    direct_status = direct_session.read_status()
    assert resumed_status["state_sha256"] == direct_status["state_sha256"]
    assert resumed.state.to_dict() == direct.state.to_dict()
    assert resumed_session.events_path.read_bytes() == direct_session.events_path.read_bytes()
    resumed_result = json.loads(resumed_session.result_path.read_text(encoding="utf-8"))
    direct_result = json.loads(direct_session.result_path.read_text(encoding="utf-8"))
    for name in ("final_state_sha256", "event_chain_head", "rng_trace_head"):
        assert (
            resumed_result["runtime_bindings"][name]
            == direct_result["runtime_bindings"][name]
        )


@pytest.mark.integration
def test_pause_request_at_initial_safe_boundary_creates_checkpoint_and_can_resume(
    baseline: FrozenBaseline, tmp_path: Path
) -> None:
    runner, session = _new_runner(baseline, tmp_path, run_id="pause-command")
    requested = request_pause(session)
    assert requested["lifecycle"] == "PAUSE_REQUESTED"
    paused = runner.run()
    assert paused.lifecycle == "PAUSED"
    assert paused.state.tick == 0
    assert paused.checkpoint.payload_path.is_file()

    completed = SimulationRunner.resume(baseline, session, quiet=True).run()
    assert completed.lifecycle == "COMPLETED"
    assert completed.state.tick == completed.state.total_ticks


@pytest.mark.integration
def test_checkpoint_load_rejects_payload_tampering_even_with_recomputed_payload_hash(
    baseline: FrozenBaseline, tmp_path: Path
) -> None:
    runner, session = _new_runner(baseline, tmp_path, run_id="tamper-probe")
    checkpoint = runner.run(pause_after=1).checkpoint
    document = json.loads(checkpoint.payload_path.read_text(encoding="utf-8"))
    document["body"]["simulation_state"]["world"]["tension"] = 0.999
    document["content_sha256"] = baseline.canonical_sha256(document["body"])
    checkpoint.payload_path.write_text(json.dumps(document), encoding="utf-8")

    with pytest.raises(ValueError, match="manifest/payload binding mismatch"):
        SimulationRunner.resume(baseline, session, quiet=True)


@pytest.mark.integration
def test_periodic_checkpoints_form_parent_chain(
    baseline: FrozenBaseline, tmp_path: Path
) -> None:
    scenario = load_scenario("sr0-1891")
    session = SessionStore(tmp_path, "checkpoint-chain")
    runner = SimulationRunner.new(
        baseline,
        session,
        scenario,
        start_date=date(1891, 1, 1),
        end_date=date(1891, 1, 3),
        resolution="daily",
        seed="chain",
        quiet=True,
        checkpoint_every=1,
    )
    outcome = runner.run()
    checkpoint_root = session.run_root / "checkpoints" / session.run_id
    manifests = sorted(checkpoint_root.glob("cp-*/manifest.json"))
    assert len(manifests) == 3
    assert outcome.checkpoint.checkpoint_id == "cp-00000003-0003"
    final_manifest = json.loads(manifests[-1].read_text(encoding="utf-8"))
    assert final_manifest["parent_checkpoint_ref"]["object_id"] == "cp-00000002-0002"
    assert (checkpoint_root / "CURRENT").read_text(encoding="ascii") == outcome.checkpoint.checkpoint_sha256
