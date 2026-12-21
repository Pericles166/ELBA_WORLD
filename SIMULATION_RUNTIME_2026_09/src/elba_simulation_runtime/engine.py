"""Historical clock, safe-boundary control, and V3-backed run orchestration."""

from __future__ import annotations

import os
import math
import time
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Mapping

from .baseline import FrozenBaseline, V3RuntimeAdapter
from .calendar import TickPeriod, build_tick_periods
from .checkpoint import CheckpointRecord, RuntimeCheckpointStore
from .evolution import EvolutionFrame
from .progress import make_status, render_progress
from .result import (
    ContentBoundReference,
    HistoricalInterpretationHandoff,
    SimulationResult,
)
from .scenario import Scenario
from .session import SessionStore
from .state import SimulationState, ZERO_SHA256


@dataclass(frozen=True)
class RunOutcome:
    lifecycle: str
    state: SimulationState
    checkpoint: CheckpointRecord
    result_path: Path | None = None


class SimulationRunner:
    """Own one local diagnostic run and stop only at historical tick boundaries."""

    def __init__(
        self,
        baseline: FrozenBaseline,
        session: SessionStore,
        state: SimulationState,
        operator_state: Mapping[str, object],
        periods: tuple[TickPeriod, ...],
        *,
        quiet: bool = False,
        progress_every: int = 1,
        checkpoint_every: int = 0,
        tick_delay: float = 0.0,
    ) -> None:
        if type(progress_every) is not int or progress_every <= 0:
            raise ValueError("progress_every must be positive")
        if type(checkpoint_every) is not int or checkpoint_every < 0:
            raise ValueError("checkpoint_every cannot be negative")
        if (
            isinstance(tick_delay, bool)
            or not isinstance(tick_delay, (int, float))
            or not math.isfinite(float(tick_delay))
            or tick_delay < 0
        ):
            raise ValueError("tick_delay must be a finite non-negative number")
        if state.total_ticks != len(periods):
            raise ValueError("persisted total tick count differs from the date plan")
        expected_current_date = (
            periods[state.tick - 1].end_date.isoformat()
            if state.tick
            else periods[0].start_date.isoformat()
        )
        if state.current_date != expected_current_date:
            raise ValueError("persisted current date differs from the tick frontier")
        if state.baseline_revision != baseline.revision:
            raise ValueError("frozen baseline revision changed since state creation")
        if state.baseline_source_sha256 != baseline.source_root_sha256:
            raise ValueError("frozen baseline source identity changed since state creation")
        self.baseline = baseline
        self.session = session
        self.state = state
        self.operator_state = dict(operator_state)
        self.periods = periods
        self.quiet = quiet
        self.progress_every = progress_every
        self.checkpoint_every = checkpoint_every
        self.tick_delay = tick_delay
        seed = str(state.random_state["seed"])
        self.adapter = V3RuntimeAdapter(
            baseline,
            run_id=state.run_id,
            scenario_id=state.scenario_name,
            resolution=state.resolution,
            seed=seed,
            actor_ids=tuple(state.actors),
            runtime_profile=str(
                self.operator_state.get("runtime_profile", "SR0_LEGACY")
            ),
            initial_state_sha256=(
                str(self.operator_state["initial_state_sha256"])
                if "initial_state_sha256" in self.operator_state
                else None
            ),
        )
        if self.adapter.random_root != state.random_state.get("random_root"):
            raise ValueError("persisted random root does not match the configured seed")
        configured_adapter = self.operator_state.get("adapter_configuration_sha256")
        if configured_adapter != self.adapter.configuration_sha256:
            raise ValueError("persisted runtime adapter configuration changed")
        self.checkpoints = RuntimeCheckpointStore(baseline, session)

    @classmethod
    def new(
        cls,
        baseline: FrozenBaseline,
        session: SessionStore,
        scenario: Scenario,
        *,
        start_date: date,
        end_date: date,
        resolution: str,
        seed: str,
        quiet: bool = False,
        progress_every: int = 1,
        checkpoint_every: int = 0,
        tick_delay: float = 0.0,
    ) -> "SimulationRunner":
        if scenario.runtime_profile == "SR1_INTEGRATED" and (
            start_date < scenario.start_date or end_date > scenario.end_date
        ):
            raise ValueError(
                "integrated scenario execution must remain inside its declared 1891 window"
            )
        periods = build_tick_periods(start_date, end_date, resolution)
        session.create()
        warnings = scenario.warnings
        if start_date < scenario.start_date or end_date > scenario.end_date:
            warnings = (
                *warnings,
                "REQUESTED DATE WINDOW EXTENDS BEYOND THE SCENARIO'S DECLARED "
                "DIAGNOSTIC WINDOW; results are extrapolative.",
            )
        adapter = V3RuntimeAdapter(
            baseline,
            run_id=session.run_id,
            scenario_id=scenario.name,
            resolution=resolution,
            seed=seed,
            actor_ids=tuple(scenario.actors),
            runtime_profile=scenario.runtime_profile,
            initial_state_sha256=scenario.initial_state_sha256,
        )
        state = SimulationState(
            run_id=session.run_id,
            scenario_name=scenario.name,
            scenario_sha256=scenario.digest,
            baseline_revision=baseline.revision,
            baseline_source_sha256=baseline.source_root_sha256,
            start_date=start_date.isoformat(),
            end_date=end_date.isoformat(),
            resolution=resolution,
            tick=0,
            total_ticks=len(periods),
            current_date=start_date.isoformat(),
            world={key: float(value) for key, value in scenario.world.items()},
            actors={
                actor_id: {key: float(value) for key, value in actor.items()}
                for actor_id, actor in scenario.actors.items()
            },
            event_count=0,
            event_chain_head=ZERO_SHA256,
            random_state=adapter.initial_random_state(),
            warnings=warnings,
        )
        operator_state: dict[str, object] = {
            "elapsed_seconds": 0.0,
            "checkpoint_sequence": 0,
            "last_checkpoint_id": None,
            "last_checkpoint_sha256": None,
            "last_checkpoint_reason": None,
            "result_path": None,
            "state_sha256": baseline.canonical_sha256(state.to_dict()),
            "reproducibility_sha256": baseline.canonical_sha256(
                state.reproducibility_dict()
            ),
            "adapter_configuration_sha256": adapter.configuration_sha256,
        }
        if scenario.runtime_profile == "SR1_INTEGRATED":
            operator_state.update(
                {
                    "runtime_profile": scenario.runtime_profile,
                    "initial_state_id": scenario.initial_state_id,
                    "initial_state_sha256": scenario.initial_state_sha256,
                    "initial_reproducibility_sha256": operator_state[
                        "reproducibility_sha256"
                    ],
                    "evolution_chain_head": ZERO_SHA256,
                }
            )
        runner = cls(
            baseline,
            session,
            state,
            operator_state,
            periods,
            quiet=quiet,
            progress_every=progress_every,
            checkpoint_every=checkpoint_every,
            tick_delay=tick_delay,
        )
        runner._write_status("INITIALIZING", "Initialization", 0.0)
        if scenario.runtime_profile == "SR1_INTEGRATED":
            with session.execution_lock():
                runner._commit_checkpoint("INTERVAL", 0.0)
            runner._write_status("INITIALIZING", "Initialization", 0.0)
        return runner

    @classmethod
    def resume(
        cls,
        baseline: FrozenBaseline,
        session: SessionStore,
        *,
        quiet: bool = False,
        progress_every: int = 1,
        checkpoint_every: int = 0,
        tick_delay: float = 0.0,
    ) -> "SimulationRunner":
        # Inspect lifecycle and CURRENT while briefly holding the same lease
        # used by execution.  This permits recovery from a stale RUNNING status
        # after an abrupt process exit while rejecting a genuinely live runner.
        with session.execution_lock():
            status = session.read_status()
            lifecycle = status.get("lifecycle")
            if lifecycle == "COMPLETED":
                raise ValueError(f"run {session.run_id!r} is already complete")
            if lifecycle not in {"PAUSED", "FAILED", "RUNNING", "PAUSE_REQUESTED"}:
                raise ValueError(
                    f"run {session.run_id!r} cannot resume from lifecycle {lifecycle!r}"
                )
            checkpoint_store = RuntimeCheckpointStore(baseline, session)
            restored = checkpoint_store.load_current()
            state = restored.state
            if state.baseline_revision != baseline.revision:
                raise ValueError("frozen baseline revision changed since checkpoint creation")
            periods = build_tick_periods(
                state.start_date, state.end_date, state.resolution
            )
            session.write_control("NONE")
            runner = cls(
                baseline,
                session,
                state,
                restored.operator_state,
                periods,
                quiet=quiet,
                progress_every=progress_every,
                checkpoint_every=checkpoint_every,
                tick_delay=tick_delay,
            )
        return runner

    def run(self, *, pause_after: int | None = None) -> RunOutcome:
        """Execute while holding the session's exclusive single-writer lease."""

        with self.session.execution_lock():
            self._verify_execution_frontier()
            if self.session.read_status().get("lifecycle") == "COMPLETED":
                raise ValueError(f"run {self.session.run_id!r} is already complete")
            return self._run_locked(pause_after=pause_after)

    def _run_locked(self, *, pause_after: int | None = None) -> RunOutcome:
        if pause_after is not None and (
            type(pause_after) is not int or pause_after < 0
        ):
            raise ValueError("pause_after cannot be negative")
        prior_elapsed = float(self.operator_state.get("elapsed_seconds", 0.0))
        segment_started = time.perf_counter()

        def elapsed() -> float:
            return prior_elapsed + (time.perf_counter() - segment_started)

        initial = self._write_status("RUNNING", "Initialization", elapsed())
        if not self.quiet:
            render_progress(initial, include_header=True)

        try:
            if (
                pause_after is not None and self.state.tick >= pause_after
            ) or self._pause_requested():
                return self._pause(elapsed(), "OPERATOR_REQUEST")
            for period in self.periods[self.state.tick :]:
                if self._pause_requested():
                    return self._pause(elapsed(), "OPERATOR_REQUEST")
                self._write_status("RUNNING", "Causal Resolution", elapsed())
                parent_sha256 = self.baseline.canonical_sha256(
                    self.state.reproducibility_dict()
                )
                outcome = self.adapter.step(
                    at=period.end_date,
                    tick_index=self.state.tick,
                    world=self.state.world,
                    actors=self.state.actors,
                    parent_state_sha256=parent_sha256,
                )
                event_head = self.state.event_chain_head
                for event in outcome.events:
                    event_head = self.baseline.canonical_sha256(
                        {"previous": event_head, "event": event}
                    )
                random_state = dict(self.state.random_state)
                random_state["next_draw_index"] = self.state.tick + 1
                prior_trace_head = str(random_state["trace_head"])
                trace_head = self.baseline.canonical_sha256(
                    {
                        "previous": prior_trace_head,
                        "entry": outcome.rng_trace,
                    }
                )
                random_state["trace_head"] = trace_head
                self.state = SimulationState(
                    run_id=self.state.run_id,
                    scenario_name=self.state.scenario_name,
                    scenario_sha256=self.state.scenario_sha256,
                    baseline_revision=self.state.baseline_revision,
                    baseline_source_sha256=self.state.baseline_source_sha256,
                    start_date=self.state.start_date,
                    end_date=self.state.end_date,
                    resolution=self.state.resolution,
                    tick=self.state.tick + 1,
                    total_ticks=self.state.total_ticks,
                    current_date=period.end_date.isoformat(),
                    world=outcome.world,
                    actors=outcome.actors,
                    event_count=self.state.event_count + len(outcome.events),
                    event_chain_head=event_head,
                    random_state=random_state,
                    warnings=self.state.warnings,
                    scheduler_manifest_sha256=outcome.scheduler_manifest_sha256,
                    transaction_candidate_sha256=outcome.transaction_candidate_sha256,
                    transaction_checkpoint_sha256=outcome.transaction_checkpoint_sha256,
                )
                evolution_record: dict[str, object] | None = None
                if self.operator_state.get("runtime_profile") == "SR1_INTEGRATED":
                    frame = EvolutionFrame(
                        tick_index=self.state.tick - 1,
                        historical_date=period.end_date.isoformat(),
                        parent_state_sha256=parent_sha256,
                        resulting_state_sha256=self.baseline.canonical_sha256(
                            self.state.reproducibility_dict()
                        ),
                        decisions=outcome.decisions,
                        effect_proposals=outcome.effect_proposals,
                        events=outcome.causal_events,
                    )
                    previous_evolution = str(
                        self.operator_state.get("evolution_chain_head", ZERO_SHA256)
                    )
                    evolution_record = {
                        "previous_sha256": previous_evolution,
                        "frame": frame.to_dict(),
                    }
                    evolution_record["chain_sha256"] = self.baseline.canonical_sha256(
                        evolution_record
                    )
                self.session.append_events(outcome.events)
                self.session.append_rng_trace(
                    {
                        "previous_sha256": prior_trace_head,
                        "entry": outcome.rng_trace,
                        "trace_sha256": trace_head,
                    }
                )
                if evolution_record is not None:
                    self.session.append_evolution(evolution_record)
                    self.operator_state["evolution_chain_head"] = evolution_record[
                        "chain_sha256"
                    ]
                self._record_elapsed_and_hash(elapsed())

                if self._pause_requested() or (
                    pause_after is not None and self.state.tick >= pause_after
                ):
                    return self._pause(elapsed(), "OPERATOR_REQUEST")

                is_final = self.state.tick == self.state.total_ticks
                if (
                    self.checkpoint_every
                    and not is_final
                    and self.state.tick % self.checkpoint_every == 0
                ):
                    self._commit_checkpoint("INTERVAL", elapsed())

                status = self._write_status(
                    "RUNNING", "Causal Resolution", elapsed()
                )
                if not self.quiet and (
                    self.state.tick % self.progress_every == 0 or is_final
                ):
                    render_progress(status)
                if self.tick_delay and not is_final:
                    time.sleep(self.tick_delay)

            return self._complete(elapsed())
        except KeyboardInterrupt:
            return self._pause(elapsed(), "KEYBOARD_INTERRUPT")
        except Exception as error:
            self._record_elapsed_and_hash(elapsed())
            status = self._write_status("FAILED", "Failed", elapsed())
            status["error"] = {"type": type(error).__name__, "message": str(error)}
            self.session.write_status(status)
            raise

    def _pause(self, elapsed_seconds: float, reason: str) -> RunOutcome:
        checkpoint = self._commit_checkpoint(reason, elapsed_seconds)
        self.session.write_control("NONE")
        status = self._write_status("PAUSED", "Paused at safe boundary", elapsed_seconds)
        if not self.quiet:
            render_progress(status)
        return RunOutcome("PAUSED", self.state, checkpoint)

    def _complete(self, elapsed_seconds: float) -> RunOutcome:
        if self.operator_state.get("last_checkpoint_reason") == "COMPLETE":
            checkpoint = self.checkpoints.load_current()
        else:
            checkpoint = self._commit_checkpoint("COMPLETE", elapsed_seconds)
        trace_bundle = None
        observation_package = None
        if self.operator_state.get("runtime_profile") == "SR1_INTEGRATED":
            from .world_trace import materialize_committed_observation

            trace_bundle, observation_package = materialize_committed_observation(
                self.baseline,
                self.session,
                checkpoint,
                self._evolution_frames(),
            )
        checkpoint_state_sha256 = self.baseline.canonical_sha256(self.state.to_dict())
        reproducibility_sha256 = self.baseline.canonical_sha256(
            self.state.reproducibility_dict()
        )
        result = SimulationResult(
            run_id=self.state.run_id,
            scenario_name=self.state.scenario_name,
            scenario_digest=self.state.scenario_sha256,
            start_date=date.fromisoformat(self.state.start_date),
            end_date=date.fromisoformat(self.state.end_date),
            final_date=date.fromisoformat(self.state.current_date),
            resolution=self.state.resolution,
            ticks_completed=self.state.tick,
            event_count=self.state.event_count,
            world_state=self.state.world,
            actor_states=self.state.actors,
            warnings=self.state.warnings,
        )
        result_document = result.to_dict()
        result_document["runtime_bindings"] = {
            "baseline_revision": self.baseline.revision,
            "baseline_source_root_sha256": self.baseline.source_root_sha256,
            "baseline_conformance_index_sha256": self.baseline.conformance_index_sha256,
            "final_state_sha256": reproducibility_sha256,
            "checkpoint_state_sha256": checkpoint_state_sha256,
            "event_chain_head": self.state.event_chain_head,
            "rng_trace_head": self.state.random_state["trace_head"],
            "random_seed": self.state.random_state["seed"],
            "random_root": self.state.random_state["random_root"],
            "random_algorithm": self.state.random_state["algorithm"],
            "random_profile": self.state.random_state["profile"],
            "adapter_configuration_sha256": self.adapter.configuration_sha256,
            "scheduler_manifest_sha256": self.state.scheduler_manifest_sha256,
            "transaction_candidate_sha256": self.state.transaction_candidate_sha256,
            "transaction_checkpoint_sha256": self.state.transaction_checkpoint_sha256,
            "checkpoint_id": checkpoint.checkpoint_id,
            "checkpoint_sha256": checkpoint.checkpoint_sha256,
            "event_log": "events.jsonl",
            "event_log_bytes": self.operator_state.get("event_log_bytes"),
            "event_log_sha256": self.operator_state.get("event_log_sha256"),
            "event_log_records": self.operator_state.get("event_log_records"),
            "rng_trace_log": "rng-trace.jsonl",
            "rng_trace_log_bytes": self.operator_state.get("rng_trace_log_bytes"),
            "rng_trace_log_sha256": self.operator_state.get("rng_trace_log_sha256"),
            "rng_trace_log_records": self.operator_state.get("rng_trace_log_records"),
        }
        if self.operator_state.get("runtime_profile") == "SR1_INTEGRATED":
            result_document["runtime_bindings"].update(
                {
                    "runtime_profile": self.operator_state["runtime_profile"],
                    "initial_state_id": self.operator_state["initial_state_id"],
                    "initial_state_sha256": self.operator_state[
                        "initial_state_sha256"
                    ],
                    "evolution_log": "evolution.jsonl",
                    "evolution_log_bytes": self.operator_state.get(
                        "evolution_log_bytes"
                    ),
                    "evolution_log_sha256": self.operator_state.get(
                        "evolution_log_sha256"
                    ),
                    "evolution_log_records": self.operator_state.get(
                        "evolution_log_records"
                    ),
                    "evolution_chain_head": self.operator_state.get(
                        "evolution_chain_head"
                    ),
                    "world_trace_bundle": "world-trace.json",
                    "observation_package": "observation-package.json",
                }
            )
        pending_sha256 = ZERO_SHA256
        handoff = HistoricalInterpretationHandoff(
            run_id=self.state.run_id,
            result_ref=ContentBoundReference(
                "simulation-result",
                "simulation-result.json#simulation-result",
                self.baseline.canonical_sha256(result.to_dict()),
            ),
            checkpoint_ref=ContentBoundReference(
                "checkpoint", checkpoint.checkpoint_id, checkpoint.checkpoint_sha256
            ),
            trace_ref=ContentBoundReference(
                "world-trace",
                trace_bundle.bundle_id if trace_bundle is not None else "NOT_MATERIALIZED",
                trace_bundle.content_sha256 if trace_bundle is not None else pending_sha256,
            ),
            source_ref=ContentBoundReference(
                "source-artifact", "NOT_MATERIALIZED", pending_sha256
            ),
            observation_ref=ContentBoundReference(
                "observation",
                (
                    observation_package.package_id
                    if observation_package is not None
                    else "NOT_MATERIALIZED"
                ),
                (
                    observation_package.content_sha256
                    if observation_package is not None
                    else pending_sha256
                ),
            ),
        )
        result_document["historical_interpretation_handoff"] = handoff.to_dict()
        result_document["content_sha256"] = self.baseline.canonical_sha256(
            result_document
        )
        self.session.write_result(result_document)
        self.operator_state["result_path"] = str(self.session.result_path)
        status = self._write_status("COMPLETED", "Completed", elapsed_seconds)
        if not self.quiet:
            render_progress(status)
            print(f"Result:   {self.session.result_path}")
        return RunOutcome("COMPLETED", self.state, checkpoint, self.session.result_path)

    def _evolution_frames(self) -> tuple[EvolutionFrame, ...]:
        """Read the checkpoint-verified evolution prefix for trace projection."""

        from .world_trace import load_evolution_frames

        frames = load_evolution_frames(self.baseline, self.session)
        if len(frames) != self.state.tick:
            raise ValueError("evolution journal does not cover the completed run")
        return frames

    def _commit_checkpoint(
        self, reason: str, elapsed_seconds: float
    ) -> CheckpointRecord:
        self._record_elapsed_and_hash(elapsed_seconds)
        checkpoint = self.checkpoints.commit(
            self.state, self.operator_state, reason=reason
        )
        self.operator_state = checkpoint.operator_state
        self._record_elapsed_and_hash(elapsed_seconds)
        return checkpoint

    def _record_elapsed_and_hash(self, elapsed_seconds: float) -> None:
        self.operator_state["elapsed_seconds"] = elapsed_seconds
        self.operator_state["state_sha256"] = self.baseline.canonical_sha256(
            self.state.to_dict()
        )
        self.operator_state["reproducibility_sha256"] = self.baseline.canonical_sha256(
            self.state.reproducibility_dict()
        )

    def _verify_execution_frontier(self) -> None:
        """Reject stale runner objects and re-verify committed log frontiers."""

        current = self.checkpoints.repository.current_hash(self.session.run_id)
        expected = self.operator_state.get("last_checkpoint_sha256")
        if current != expected:
            raise RuntimeError(
                "simulation runner is stale relative to the authoritative checkpoint CURRENT"
            )
        if current is None:
            if self.state.tick != 0:
                raise RuntimeError("advanced state has no authoritative checkpoint")
            return
        restored = self.checkpoints.load_current(recover=True)
        if restored.state.to_dict() != self.state.to_dict():
            raise RuntimeError("in-memory simulation state differs from checkpoint CURRENT")
        self.operator_state = restored.operator_state

    def _write_status(
        self, lifecycle: str, phase: str, elapsed_seconds: float
    ) -> dict[str, object]:
        status = make_status(
            self.state,
            self.operator_state,
            lifecycle=lifecycle,
            phase=phase,
            elapsed_seconds=elapsed_seconds,
        )
        self.session.write_status(status)
        return status

    def _pause_requested(self) -> bool:
        return self.session.read_control().get("request") == "PAUSE"


def request_pause(session: SessionStore) -> dict[str, object]:
    status = session.read_status()
    if status.get("lifecycle") not in {"INITIALIZING", "RUNNING", "PAUSE_REQUESTED"}:
        raise ValueError(
            f"run {session.run_id!r} cannot pause from lifecycle {status.get('lifecycle')!r}"
        )
    requested_at = datetime.now(UTC).isoformat().replace("+00:00", "Z")
    session.write_control(
        "PAUSE", requested_at=requested_at, requested_by_pid=os.getpid()
    )
    status["lifecycle"] = "PAUSE_REQUESTED"
    status["phase"] = "Pause requested; waiting for safe boundary"
    status["updated_at"] = requested_at
    session.write_status(status)
    return status
