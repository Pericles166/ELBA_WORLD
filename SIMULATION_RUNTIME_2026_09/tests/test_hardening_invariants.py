from __future__ import annotations

import hashlib
import shutil
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from elba_simulation_runtime import baseline as baseline_module
from elba_simulation_runtime.baseline import (
    BaselineUnavailable,
    FrozenBaseline,
    V3RuntimeAdapter,
    load_frozen_baseline,
)
from elba_simulation_runtime.state import SimulationState, ZERO_SHA256


def _state(*, run_id: str = "local-a") -> SimulationState:
    return SimulationState(
        run_id=run_id,
        scenario_name="dotted-actor-probe",
        scenario_sha256="1" * 64,
        baseline_revision=baseline_module.EXPECTED_BASELINE_REVISION,
        baseline_source_sha256=baseline_module.EXPECTED_SOURCE_ROOT_SHA256,
        start_date="1891-01-01",
        end_date="1891-01-01",
        resolution="daily",
        tick=0,
        total_ticks=1,
        current_date="1891-01-01",
        world={"external_pressure": 0.0, "stability": 0.6, "tension": 0.1},
        actors={"actor.with.dots": {"readiness": 0.2, "sensitivity": 0.7}},
        event_count=0,
        event_chain_head=ZERO_SHA256,
        random_state={
            "seed": "same-seed",
            "random_root": "2" * 64,
            "algorithm": "HMAC-SHA256",
            "profile": "UNIFORM-U53/v1",
            "next_draw_index": 0,
            "trace_head": ZERO_SHA256,
        },
        warnings=("diagnostic only",),
    )


def test_state_detaches_and_deeply_freezes_nested_inputs() -> None:
    world = {"external_pressure": 0.0, "stability": 0.6, "tension": 0.1}
    actor = {"readiness": 0.2, "sensitivity": 0.7}
    actors = {"actor.with.dots": actor}
    random_state: dict[str, object] = {
        "seed": "same-seed",
        "random_root": "2" * 64,
        "algorithm": "HMAC-SHA256",
        "profile": "UNIFORM-U53/v1",
        "next_draw_index": 0,
        "trace_head": ZERO_SHA256,
    }
    warnings = ["diagnostic only"]
    state = SimulationState(
        run_id="local-a",
        scenario_name="dotted-actor-probe",
        scenario_sha256="1" * 64,
        baseline_revision=baseline_module.EXPECTED_BASELINE_REVISION,
        baseline_source_sha256=baseline_module.EXPECTED_SOURCE_ROOT_SHA256,
        start_date="1891-01-01",
        end_date="1891-01-01",
        resolution="daily",
        tick=0,
        total_ticks=1,
        current_date="1891-01-01",
        world=world,
        actors=actors,
        event_count=0,
        event_chain_head=ZERO_SHA256,
        random_state=random_state,
        warnings=warnings,  # type: ignore[arg-type]
    )

    world["tension"] = 0.9
    actor["readiness"] = 0.9
    actors["new"] = {"readiness": 1.0}
    random_state["trace_head"] = "f" * 64
    warnings.append("late mutation")

    assert state.world["tension"] == 0.1
    assert state.actors["actor.with.dots"]["readiness"] == 0.2
    assert set(state.actors) == {"actor.with.dots"}
    assert state.random_state["trace_head"] == ZERO_SHA256
    assert state.warnings == ("diagnostic only",)
    with pytest.raises(TypeError):
        state.world["tension"] = 0.4  # type: ignore[index]
    with pytest.raises(TypeError):
        state.actors["actor.with.dots"]["readiness"] = 0.4  # type: ignore[index]
    with pytest.raises(TypeError):
        state.random_state["trace_head"] = "a" * 64  # type: ignore[index]


def test_local_run_id_is_excluded_from_scientific_state() -> None:
    first = _state(run_id="local-a")
    second = _state(run_id="local-b")

    assert first.to_dict() != second.to_dict()
    assert first.reproducibility_dict() == second.reproducibility_dict()


@pytest.mark.parametrize("invalid_date", ["18910101", "1891-W01-1"])
def test_state_rejects_noncanonical_iso_date_spellings(invalid_date: str) -> None:
    state = _state()

    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        replace(
            state,
            start_date=invalid_date,
            end_date=invalid_date,
            current_date=invalid_date,
        )


def test_frozen_state_has_no_mutable_instance_dictionary() -> None:
    state = _state()

    assert not hasattr(state, "__dict__")


def test_state_rejects_impossible_initial_and_advanced_frontiers() -> None:
    state = _state()

    with pytest.raises(ValueError, match="initial state must have empty"):
        replace(state, event_count=1)
    with pytest.raises(ValueError, match="initial state must have empty"):
        replace(state, event_chain_head="a" * 64)

    advanced_random = dict(state.random_state)
    advanced_random["next_draw_index"] = 1
    with pytest.raises(ValueError, match="advanced state must have committed"):
        replace(
            state,
            tick=1,
            event_count=1,
            random_state=advanced_random,
        )


@pytest.mark.reproducibility
def test_adapter_is_run_id_independent_and_supports_dotted_actor_ids(
    baseline: FrozenBaseline,
) -> None:
    arguments = {
        "scenario_id": "dotted-actor-probe",
        "resolution": "daily",
        "seed": "same-seed",
        "actor_ids": ("actor.with.dots",),
    }
    first = V3RuntimeAdapter(baseline, run_id="local-a", **arguments)
    second = V3RuntimeAdapter(baseline, run_id="local-b", **arguments)
    state = _state()
    parent = baseline.canonical_sha256(state.reproducibility_dict())
    step_arguments = {
        "at": date(1891, 1, 1),
        "tick_index": 0,
        "world": state.world,
        "actors": state.actors,
        "parent_state_sha256": parent,
    }

    first_outcome = first.step(**step_arguments)
    second_outcome = second.step(**step_arguments)

    assert first.configuration_sha256 == second.configuration_sha256
    assert first_outcome == second_outcome
    assert set(first_outcome.actors) == {"actor.with.dots"}
    assert {
        tuple(event["participant_ids"]) for event in first_outcome.events
    } == {("actor.with.dots",)}


@pytest.mark.parametrize("actor_ids", [(), ("",), ("duplicate", "duplicate")])
def test_adapter_rejects_empty_or_duplicate_actor_ids(
    baseline: FrozenBaseline, actor_ids: tuple[str, ...]
) -> None:
    with pytest.raises(ValueError, match="non-empty unique strings"):
        V3RuntimeAdapter(
            baseline,
            run_id="local-a",
            scenario_id="actor-validation-probe",
            resolution="daily",
            seed="same-seed",
            actor_ids=actor_ids,
        )


def test_loader_rejects_tampered_copy_before_import(
    baseline: FrozenBaseline, tmp_path: Path
) -> None:
    copied = tmp_path / "baseline-copy"
    (copied / ".git").mkdir(parents=True)
    (copied / ".git" / "HEAD").write_text(
        baseline_module.EXPECTED_BASELINE_REVISION, encoding="ascii"
    )
    shutil.copy2(baseline.root / "pyproject.toml", copied / "pyproject.toml")
    index_relative = Path(
        "evidence/conformance/architecture-conformance-index.json"
    )
    (copied / index_relative.parent).mkdir(parents=True)
    shutil.copy2(baseline.root / index_relative, copied / index_relative)
    for relative_text in baseline_module._REQUIRED_SOURCE_PATHS:
        relative = Path(relative_text)
        destination = copied / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(baseline.root / relative, destination)

    target = copied / "src/python/elba_world_runtime/scheduler.py"
    target.write_bytes(target.read_bytes() + b"\n# tampered copy\n")

    with pytest.raises(
        BaselineUnavailable,
        match="frozen baseline source identity changed: .*scheduler.py",
    ):
        load_frozen_baseline(copied)

    assert hashlib.sha256(
        (baseline.root / index_relative).read_bytes()
    ).hexdigest() == baseline.conformance_index_sha256
