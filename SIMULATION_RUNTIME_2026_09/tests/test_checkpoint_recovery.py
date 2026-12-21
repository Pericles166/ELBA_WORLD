from __future__ import annotations

import json
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from elba_simulation_runtime.baseline import FrozenBaseline
from elba_simulation_runtime.checkpoint import RuntimeCheckpointStore
from elba_simulation_runtime.engine import SimulationRunner
from elba_simulation_runtime.evolution import (
    DecisionRecord,
    EffectProposalRecord,
    EventRecord,
    EvolutionFrame,
)
from elba_simulation_runtime.scenario import load_scenario
from elba_simulation_runtime.session import SessionStore


_CALIBRATED_FIELDS = {
    "calibration_version": 1.0,
    "goal_security": 0.4,
    "goal_stability": 0.4,
    "goal_growth": 0.4,
    "goal_legitimacy": 0.4,
    "goal_peace": 0.4,
    "constraint_authority": 0.4,
    "constraint_resources": 0.4,
    "constraint_escalation": 0.4,
    "political_tendency": 0.0,
    "diplomatic_memory_threat": 0.4,
    "diplomatic_memory_trust": 0.4,
    "military_posture_readiness": 0.4,
    "military_posture_mobilization": 0.4,
    "military_posture_threat": 0.4,
    "military_posture_war_exhaustion": 0.4,
}


def _paused_run(
    baseline: FrozenBaseline,
    root: Path,
    run_id: str,
    *,
    pause_after: int = 1,
    checkpoint_every: int = 0,
) -> tuple[SessionStore, SimulationRunner]:
    session = SessionStore(root, run_id)
    runner = SimulationRunner.new(
        baseline,
        session,
        load_scenario("sr0-1891"),
        start_date=date(1891, 1, 1),
        end_date=date(1891, 1, 3),
        resolution="daily",
        seed="recovery-seed",
        quiet=True,
        checkpoint_every=checkpoint_every,
    )
    assert runner.run(pause_after=pause_after).lifecycle == "PAUSED"
    return session, runner


def _evolution_frame(
    baseline: FrozenBaseline,
    *,
    tick_index: int,
    events: tuple[dict[str, object], ...],
    parent_state_sha256: str,
    resulting_state_sha256: str,
) -> EvolutionFrame:
    historical_date = str(events[0]["historical_date"])
    actor_id = str(events[0]["participant_ids"][0])  # type: ignore[index]
    decision = DecisionRecord(
        decision_id=f"decision:test:{tick_index}",
        actor_id=actor_id,
        historical_date=historical_date,
        knowledge_cutoff=historical_date,
        selected_action="hold",
        scores={"hold": 1.0, "respond": 0.0},
        calibration_sha256=baseline.canonical_sha256(_CALIBRATED_FIELDS),
    )
    effect = EffectProposalRecord(
        effect_id=f"effect:test:{tick_index}",
        component_id="sr3.checkpoint-test",
        effective_date=historical_date,
        scheduler_phase=2,
        dependency_layer=2,
        selector="world.tension",
        operation="SET",
        value=0.4,
        source_id=decision.decision_id,
        source_kind="ACTOR_DECISION",
        source_decision_ref=decision.reference,
    )
    causal_events = tuple(
        EventRecord(
            event_id=str(event["event_id"]),
            event_type=str(event["event_type"]),
            historical_date=str(event["historical_date"]),
            participant_ids=tuple(event["participant_ids"]),  # type: ignore[arg-type]
            decision_refs=(decision.reference,) if index == 0 else (),
            effect_refs=(effect.reference,),
            metadata={"test_projection": True},
        )
        for index, event in enumerate(events)
    )
    return EvolutionFrame(
        tick_index=tick_index,
        historical_date=historical_date,
        parent_state_sha256=parent_state_sha256,
        resulting_state_sha256=resulting_state_sha256,
        decisions=(decision,),
        effect_proposals=(effect,),
        events=causal_events,
    )


def _publish_integrated_checkpoint(
    baseline: FrozenBaseline,
    session: SessionStore,
    runner: SimulationRunner,
    *,
    frame_parent_sha256: str = "1" * 64,
    initial_reproducibility_sha256: str = "1" * 64,
) -> tuple[object, bytes]:
    actors = {
        actor_id: {**dict(actor), **_CALIBRATED_FIELDS}
        for actor_id, actor in runner.state.actors.items()
    }
    state = replace(runner.state, actors=actors)
    resulting_sha256 = baseline.canonical_sha256(state.reproducibility_dict())
    events = tuple(
        json.loads(line)
        for line in session.events_path.read_text(encoding="utf-8").splitlines()
    )
    frame = _evolution_frame(
        baseline,
        tick_index=0,
        events=events,
        parent_state_sha256=frame_parent_sha256,
        resulting_state_sha256=resulting_sha256,
    )
    wrapper = {
        "previous_sha256": "0" * 64,
        "frame": frame.to_dict(),
    }
    wrapper["chain_sha256"] = baseline.canonical_sha256(wrapper)
    raw = (
        json.dumps(
            wrapper,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
        + b"\n"
    )
    operator = {
        **runner.operator_state,
        "runtime_profile": "SR1_INTEGRATED",
        "initial_state_id": "test-initial-state",
        "initial_state_sha256": "7" * 64,
        "initial_reproducibility_sha256": initial_reproducibility_sha256,
        "state_sha256": baseline.canonical_sha256(state.to_dict()),
        "reproducibility_sha256": resulting_sha256,
    }
    with session.execution_lock():
        session.append_evolution(wrapper)
        checkpoint = RuntimeCheckpointStore(baseline, session).commit(
            state, operator, reason="OPERATOR_REQUEST"
        )
    return checkpoint, raw


@pytest.mark.integration
def test_current_is_authoritative_when_status_points_to_an_older_checkpoint(
    baseline: FrozenBaseline, tmp_path: Path
) -> None:
    session, _ = _paused_run(
        baseline,
        tmp_path,
        "stale-status",
        pause_after=2,
        checkpoint_every=1,
    )
    checkpoint_root = session.run_root / "checkpoints" / session.run_id
    manifests = sorted(checkpoint_root.glob("cp-*/manifest.json"))
    assert len(manifests) == 2
    old_manifest = json.loads(manifests[0].read_text(encoding="utf-8"))
    status = session.read_status()
    status["last_checkpoint_id"] = old_manifest["checkpoint_id"]
    status["last_checkpoint_sha256"] = old_manifest["content_sha256"]
    session.write_status(status)

    resumed = SimulationRunner.resume(baseline, session, quiet=True)
    assert resumed.state.tick == 2
    assert resumed.operator_state["last_checkpoint_id"] == "cp-00000002-0002"
    assert resumed.run().lifecycle == "COMPLETED"


@pytest.mark.integration
def test_complete_uncommitted_journal_suffixes_are_archived_then_truncated(
    baseline: FrozenBaseline, tmp_path: Path
) -> None:
    session, _ = _paused_run(baseline, tmp_path, "suffix-recovery")
    committed_events = session.events_path.read_bytes()
    committed_rng = session.rng_trace_path.read_bytes()
    donor_session, _ = _paused_run(
        baseline, tmp_path / "donor", "donor", pause_after=2
    )
    orphan_events = donor_session.events_path.read_bytes()[len(committed_events) :]
    orphan_rng = donor_session.rng_trace_path.read_bytes()[len(committed_rng) :]
    assert orphan_events and orphan_rng
    session.events_path.write_bytes(committed_events + orphan_events)
    session.rng_trace_path.write_bytes(committed_rng + orphan_rng)

    resumed = SimulationRunner.resume(baseline, session, quiet=True)
    assert session.events_path.read_bytes() != committed_events
    assert resumed.run(pause_after=1).lifecycle == "PAUSED"

    assert session.events_path.read_bytes() == committed_events
    assert session.rng_trace_path.read_bytes() == committed_rng
    archives = sorted((session.run_root / "recovery").glob("*.jsonl"))
    assert len(archives) == 2
    assert {path.read_bytes() for path in archives} == {
        orphan_events,
        orphan_rng,
    }


@pytest.mark.integration
def test_truncated_committed_journal_fails_closed(
    baseline: FrozenBaseline, tmp_path: Path
) -> None:
    session, _ = _paused_run(baseline, tmp_path, "truncated-journal")
    raw = session.events_path.read_bytes()
    session.events_path.write_bytes(raw[:-1])

    with pytest.raises(ValueError, match="truncated before the committed frontier"):
        SimulationRunner.resume(baseline, session, quiet=True)


@pytest.mark.integration
def test_same_length_committed_prefix_tamper_fails_closed(
    baseline: FrozenBaseline, tmp_path: Path
) -> None:
    session, _ = _paused_run(baseline, tmp_path, "prefix-tamper")
    original = session.events_path.read_bytes()
    tampered = original.replace(b"PERIOD_RESOLVED", b"PERIOD_XESOLVED", 1)
    assert len(tampered) == len(original) and tampered != original
    session.events_path.write_bytes(tampered)

    with pytest.raises(ValueError, match="committed prefix hash mismatch"):
        SimulationRunner.resume(baseline, session, quiet=True)


@pytest.mark.integration
def test_partial_uncommitted_suffix_fails_without_mutating_the_journal(
    baseline: FrozenBaseline, tmp_path: Path
) -> None:
    session, _ = _paused_run(baseline, tmp_path, "partial-suffix")
    tampered = session.events_path.read_bytes() + b'{"partial"'
    session.events_path.write_bytes(tampered)

    with pytest.raises(ValueError, match="partial final record"):
        SimulationRunner.resume(baseline, session, quiet=True)
    assert session.events_path.read_bytes() == tampered
    assert not (session.run_root / "recovery").exists()


@pytest.mark.integration
def test_duplicate_checkpoint_json_keys_are_rejected(
    baseline: FrozenBaseline, tmp_path: Path
) -> None:
    session, runner = _paused_run(baseline, tmp_path, "duplicate-payload-key")
    payload_path = runner.operator_state["last_checkpoint_id"]
    assert isinstance(payload_path, str)
    checkpoint_payload = (
        session.run_root
        / "checkpoints"
        / session.run_id
        / payload_path
        / "runtime-state.json"
    )
    raw = checkpoint_payload.read_bytes()
    checkpoint_payload.write_bytes(raw.replace(b'{"body":', b'{"body":{},"body":', 1))

    with pytest.raises(ValueError, match="duplicate JSON key"):
        SimulationRunner.resume(baseline, session, quiet=True)


@pytest.mark.integration
def test_complete_but_invalid_suffix_is_rejected_without_data_loss(
    baseline: FrozenBaseline, tmp_path: Path
) -> None:
    session, _ = _paused_run(baseline, tmp_path, "invalid-complete-suffix")
    tampered = session.events_path.read_bytes() + b'{"not_an_event":true}\n'
    session.events_path.write_bytes(tampered)

    with pytest.raises(ValueError, match="event record.*fields"):
        SimulationRunner.resume(baseline, session, quiet=True)
    assert session.events_path.read_bytes() == tampered
    assert not (session.run_root / "recovery").exists()


@pytest.mark.integration
def test_checkpoint_payload_digest_is_bound_through_the_manifest(
    baseline: FrozenBaseline, tmp_path: Path
) -> None:
    session, runner = _paused_run(baseline, tmp_path, "payload-binding")
    checkpoint_id = runner.operator_state["last_checkpoint_id"]
    assert isinstance(checkpoint_id, str)
    payload_path = (
        session.run_root
        / "checkpoints"
        / session.run_id
        / checkpoint_id
        / "runtime-state.json"
    )
    document = json.loads(payload_path.read_text(encoding="utf-8"))
    document["body"]["operator_state"]["elapsed_seconds"] += 1.0
    document["content_sha256"] = baseline.canonical_sha256(document["body"])
    payload_path.write_bytes(baseline.canonical_bytes(document))

    with pytest.raises(ValueError, match="manifest/payload binding mismatch"):
        SimulationRunner.resume(baseline, session, quiet=True)


@pytest.mark.integration
def test_parent_id_must_resolve_to_the_checkpoint_selected_by_current(
    baseline: FrozenBaseline, tmp_path: Path
) -> None:
    session, runner = _paused_run(baseline, tmp_path, "parent-binding")
    forged_operator = dict(runner.operator_state)
    forged_operator["last_checkpoint_id"] = "cp-00000001-9999"

    with session.execution_lock():
        with pytest.raises(ValueError, match="parent ID differs from authoritative CURRENT"):
            RuntimeCheckpointStore(baseline, session).commit(
                runner.state, forged_operator, reason="INTERVAL"
            )


@pytest.mark.integration
def test_unrelated_incomplete_checkpoint_directory_does_not_block_current(
    baseline: FrozenBaseline, tmp_path: Path
) -> None:
    session, _ = _paused_run(baseline, tmp_path, "unrelated-checkpoint")
    unrelated = (
        session.run_root
        / "checkpoints"
        / session.run_id
        / "cp-99999999-9999"
    )
    unrelated.mkdir()

    resumed = SimulationRunner.resume(baseline, session, quiet=True)
    assert resumed.state.tick == 1


@pytest.mark.integration
def test_stale_resumed_runner_cannot_write_after_another_runner_advances_current(
    baseline: FrozenBaseline, tmp_path: Path
) -> None:
    session, _ = _paused_run(baseline, tmp_path, "stale-runner")
    first = SimulationRunner.resume(baseline, session, quiet=True)
    stale = SimulationRunner.resume(baseline, session, quiet=True)
    assert first.run().lifecycle == "COMPLETED"

    with pytest.raises(RuntimeError, match="stale relative to.*CURRENT"):
        stale.run()


@pytest.mark.integration
def test_stale_running_status_can_recover_only_when_no_process_holds_the_lease(
    baseline: FrozenBaseline, tmp_path: Path
) -> None:
    session, _ = _paused_run(baseline, tmp_path, "stale-running-status")
    status = session.read_status()
    status["lifecycle"] = "RUNNING"
    status["pid"] = 999999
    session.write_status(status)

    with session.execution_lock():
        with pytest.raises(RuntimeError, match="active simulation process"):
            SimulationRunner.resume(baseline, session, quiet=True)

    recovered = SimulationRunner.resume(baseline, session, quiet=True)
    assert recovered.state.tick == 1


@pytest.mark.integration
def test_integrated_checkpoint_binds_strict_evolution_frontier(
    baseline: FrozenBaseline, tmp_path: Path
) -> None:
    session, runner = _paused_run(baseline, tmp_path, "integrated-frontier")
    checkpoint, expected_evolution = _publish_integrated_checkpoint(
        baseline, session, runner
    )

    assert session.evolution_path.read_bytes() == expected_evolution
    assert checkpoint.operator_state["runtime_profile"] == "SR1_INTEGRATED"
    assert checkpoint.operator_state["evolution_log_records"] == 1
    assert (
        checkpoint.operator_state["journal_frontiers"]["evolution"]["path"]
        == "evolution.jsonl"
    )
    restored = RuntimeCheckpointStore(baseline, session).load_current()
    assert restored.state.tick == 1
    assert (
        restored.operator_state["evolution_chain_head"]
        == checkpoint.operator_state["evolution_chain_head"]
    )


@pytest.mark.integration
def test_integrated_checkpoint_rejects_tampered_initial_reproducibility_root(
    baseline: FrozenBaseline, tmp_path: Path
) -> None:
    session, runner = _paused_run(baseline, tmp_path, "initial-root-tamper")

    with pytest.raises(ValueError, match="root differs from the initial runtime state"):
        _publish_integrated_checkpoint(
            baseline,
            session,
            runner,
            initial_reproducibility_sha256="2" * 64,
        )


@pytest.mark.integration
def test_integrated_checkpoint_rejects_tampered_first_frame_parent(
    baseline: FrozenBaseline, tmp_path: Path
) -> None:
    session, runner = _paused_run(baseline, tmp_path, "frame-root-tamper")

    with pytest.raises(ValueError, match="root differs from the initial runtime state"):
        _publish_integrated_checkpoint(
            baseline,
            session,
            runner,
            frame_parent_sha256="3" * 64,
        )


@pytest.mark.integration
def test_integrated_evolution_prefix_tamper_fails_closed(
    baseline: FrozenBaseline, tmp_path: Path
) -> None:
    session, runner = _paused_run(baseline, tmp_path, "evolution-tamper")
    _publish_integrated_checkpoint(baseline, session, runner)
    original = session.evolution_path.read_bytes()
    tampered = original.replace(b"PERIOD_RESOLVED", b"PERIOD_XESOLVED", 1)
    assert tampered != original and len(tampered) == len(original)
    session.evolution_path.write_bytes(tampered)

    with pytest.raises(ValueError, match="committed prefix hash mismatch"):
        RuntimeCheckpointStore(baseline, session).load_current()


@pytest.mark.integration
def test_integrated_recovery_order_is_safe_to_retry_after_interruption(
    baseline: FrozenBaseline,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    session, runner = _paused_run(baseline, tmp_path, "integrated-recovery")
    checkpoint, committed_evolution = _publish_integrated_checkpoint(
        baseline, session, runner
    )
    committed_events = session.events_path.read_bytes()
    committed_rng = session.rng_trace_path.read_bytes()
    donor_session, _ = _paused_run(
        baseline, tmp_path / "donor-integrated", "donor", pause_after=2
    )
    orphan_events = donor_session.events_path.read_bytes()[len(committed_events) :]
    orphan_rng = donor_session.rng_trace_path.read_bytes()[len(committed_rng) :]
    suffix_events = tuple(
        json.loads(line) for line in orphan_events.decode("utf-8").splitlines()
    )
    suffix_frame = _evolution_frame(
        baseline,
        tick_index=1,
        events=suffix_events,
        parent_state_sha256=baseline.canonical_sha256(
            checkpoint.state.reproducibility_dict()
        ),
        resulting_state_sha256="9" * 64,
    )
    suffix_wrapper = {
        "previous_sha256": checkpoint.operator_state["evolution_chain_head"],
        "frame": suffix_frame.to_dict(),
    }
    suffix_wrapper["chain_sha256"] = baseline.canonical_sha256(suffix_wrapper)
    orphan_evolution = (
        json.dumps(
            suffix_wrapper,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
        + b"\n"
    )
    assert orphan_events and orphan_rng and orphan_evolution
    session.events_path.write_bytes(committed_events + orphan_events)
    session.rng_trace_path.write_bytes(committed_rng + orphan_rng)
    session.evolution_path.write_bytes(committed_evolution + orphan_evolution)

    interrupted_store = RuntimeCheckpointStore(baseline, session)
    applied: list[str] = []
    original_apply = interrupted_store._apply_reconciliation

    def interrupt_after_first(plan, current_sha256):
        applied.append(plan.label)
        original_apply(plan, current_sha256)
        raise RuntimeError("injected recovery interruption")

    monkeypatch.setattr(
        interrupted_store, "_apply_reconciliation", interrupt_after_first
    )
    with session.execution_lock():
        with pytest.raises(RuntimeError, match="injected recovery interruption"):
            interrupted_store.load_current(recover=True)
    assert applied == ["evolution"]
    assert session.evolution_path.read_bytes() == committed_evolution
    assert session.events_path.read_bytes() == committed_events + orphan_events
    assert session.rng_trace_path.read_bytes() == committed_rng + orphan_rng

    with session.execution_lock():
        restored = RuntimeCheckpointStore(baseline, session).load_current(recover=True)
    assert restored.state.tick == 1
    assert session.events_path.read_bytes() == committed_events
    assert session.rng_trace_path.read_bytes() == committed_rng
    assert session.evolution_path.read_bytes() == committed_evolution
    archives = sorted((session.run_root / "recovery").glob("*.jsonl"))
    assert len(archives) == 3
    assert {path.read_bytes() for path in archives} == {
        orphan_events,
        orphan_rng,
        orphan_evolution,
    }


@pytest.mark.integration
def test_legacy_checkpoint_rejects_unbound_evolution_journal(
    baseline: FrozenBaseline, tmp_path: Path
) -> None:
    session, _ = _paused_run(baseline, tmp_path, "legacy-evolution")
    session.evolution_path.write_text("{}\n", encoding="utf-8")

    with pytest.raises(ValueError, match="legacy SR-0"):
        RuntimeCheckpointStore(baseline, session).load_current()
