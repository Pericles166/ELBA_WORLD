from __future__ import annotations

import inspect
import json
from dataclasses import FrozenInstanceError
from datetime import date
from typing import get_type_hints

import pytest

import elba_simulation_runtime.result as result_module
from elba_simulation_runtime import (
    ContentBoundReference,
    HistoricalInterpretationHandoff,
    HistoricalInterpretationPipeline,
    NOT_CONNECTED,
    SimulationResult,
    build_tick_periods,
    load_scenario,
)


def test_daily_periods_cover_inclusive_range() -> None:
    periods = build_tick_periods("1891-01-01", "1891-01-03", "daily")

    assert [period.index for period in periods] == [1, 2, 3]
    assert [(period.start_date, period.end_date) for period in periods] == [
        (date(1891, 1, 1), date(1891, 1, 1)),
        (date(1891, 1, 2), date(1891, 1, 2)),
        (date(1891, 1, 3), date(1891, 1, 3)),
    ]
    assert periods[-1].tick == 3


def test_weekly_periods_are_start_anchored_and_final_period_is_clipped() -> None:
    periods = build_tick_periods(date(1891, 1, 3), date(1891, 1, 12), "WEEKLY")

    assert [(period.start_date, period.end_date, period.duration_days) for period in periods] == [
        (date(1891, 1, 3), date(1891, 1, 9), 7),
        (date(1891, 1, 10), date(1891, 1, 12), 3),
    ]


def test_monthly_and_annual_periods_follow_calendar_boundaries() -> None:
    monthly = build_tick_periods("1891-12-20", "1892-03-02", "monthly")
    assert [(period.start_date, period.end_date) for period in monthly] == [
        (date(1891, 12, 20), date(1891, 12, 31)),
        (date(1892, 1, 1), date(1892, 1, 31)),
        (date(1892, 2, 1), date(1892, 2, 29)),
        (date(1892, 3, 1), date(1892, 3, 2)),
    ]

    annual = build_tick_periods("1891-05-01", "1893-02-10", "annual")
    assert [(period.start_date, period.end_date) for period in annual] == [
        (date(1891, 5, 1), date(1891, 12, 31)),
        (date(1892, 1, 1), date(1892, 12, 31)),
        (date(1893, 1, 1), date(1893, 2, 10)),
    ]


def test_tick_builder_rejects_invalid_ranges_and_resolutions() -> None:
    with pytest.raises(ValueError, match="start_date"):
        build_tick_periods("1891-01-02", "1891-01-01", "daily")
    with pytest.raises(ValueError, match="unsupported resolution"):
        build_tick_periods("1891-01-01", "1891-01-01", "hourly")
    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        build_tick_periods("18910101", "1891-01-01", "daily")


def test_builtin_scenario_is_immutable_nonofficial_and_content_bound() -> None:
    left = load_scenario("sr0-1891")
    right = load_scenario("sr0-1891")

    assert left.name == "sr0-1891"
    assert left.classification == "DIAGNOSTIC"
    assert left.official is False
    assert len(left.actors) >= 2
    assert left.warnings and "SYNTHETIC" in left.warnings[0]
    assert left.digest == right.digest
    assert len(left.digest) == 64
    assert left.to_dict()["digest"] == left.digest
    with pytest.raises(TypeError):
        left.world["social_tension"] = 1.0  # type: ignore[index]
    with pytest.raises(TypeError):
        left.actors["actor:polity-a"]["influence"] = 1.0  # type: ignore[index]


def test_scenario_path_loader_is_order_independent_and_rejects_bad_inputs(tmp_path) -> None:
    builtin = load_scenario("sr0-1891")
    reordered = builtin.to_dict(include_digest=False)
    path = tmp_path / "scenario.json"
    path.write_text(json.dumps(reordered, sort_keys=False), encoding="utf-8")
    assert load_scenario(path).digest == builtin.digest

    reordered["world"] = {"not_numeric": True}
    path.write_text(json.dumps(reordered), encoding="utf-8")
    with pytest.raises(TypeError, match="boolean is not numeric"):
        load_scenario(path)

    duplicate = json.dumps(builtin.to_dict(include_digest=False)).replace(
        '"actor:polity-b":', '"actor:polity-a":'
    )
    path.write_text(duplicate, encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate JSON key"):
        load_scenario(path)


def test_scenario_rejects_authority_and_non_diagnostic_classification(tmp_path) -> None:
    value = load_scenario("sr0-1891").to_dict(include_digest=False)
    value["official"] = True
    path = tmp_path / "official.json"
    path.write_text(json.dumps(value), encoding="utf-8")
    with pytest.raises(ValueError, match="official to false"):
        load_scenario(path)

    value["official"] = False
    value["classification"] = "PRODUCTION"
    path.write_text(json.dumps(value), encoding="utf-8")
    with pytest.raises(ValueError, match="DIAGNOSTIC"):
        load_scenario(path)


def test_simulation_result_round_trips_as_json_and_remains_not_connected() -> None:
    scenario = load_scenario("sr0-1891")
    result = SimulationResult(
        run_id="run-001",
        scenario_name=scenario.name,
        scenario_digest=scenario.digest,
        start_date=date(1891, 1, 1),
        end_date=date(1891, 1, 31),
        final_date=date(1891, 1, 31),
        resolution="monthly",
        ticks_completed=1,
        event_count=4,
        world_state=scenario.world,
        actor_states=scenario.actors,
        warnings=scenario.warnings,
    )

    encoded = result.to_json()
    decoded = json.loads(encoded)
    restored = SimulationResult.from_dict(decoded)
    assert restored.to_dict() == result.to_dict()
    assert decoded["interpretation_status"] == NOT_CONNECTED
    assert decoded["official"] is False
    with pytest.raises(TypeError):
        result.world_state["social_tension"] = 1.0  # type: ignore[index]


def test_simulation_result_decoder_requires_explicit_nonofficial_boundary_fields() -> None:
    scenario = load_scenario("sr0-1891")
    result = SimulationResult(
        run_id="run-strict",
        scenario_name=scenario.name,
        scenario_digest=scenario.digest,
        start_date=date(1891, 1, 1),
        end_date=date(1891, 1, 1),
        final_date=date(1891, 1, 1),
        resolution="daily",
        ticks_completed=1,
        event_count=1,
        world_state=scenario.world,
        actor_states=scenario.actors,
    )
    encoded = result.to_dict()

    del encoded["official"]
    with pytest.raises(ValueError, match="missing.*official"):
        SimulationResult.from_dict(encoded)

    encoded = result.to_dict()
    encoded["raw_world_truth_admission"] = True
    with pytest.raises(ValueError, match="unknown.*raw_world_truth_admission"):
        SimulationResult.from_dict(encoded)


def _reference(kind: str, suffix: str) -> ContentBoundReference:
    return ContentBoundReference(
        kind=kind,
        object_id=f"{kind}:{suffix}",
        content_sha256=suffix * 64,
    )


def _historical_handoff() -> HistoricalInterpretationHandoff:
    return HistoricalInterpretationHandoff(
        run_id="run-001",
        result_ref=_reference("simulation-result", "1"),
        checkpoint_ref=_reference("checkpoint", "2"),
        trace_ref=_reference("world-trace", "3"),
        source_ref=_reference("source-artifact", "4"),
        observation_ref=_reference("observation", "5"),
    )


def test_historical_handoff_is_immutable_content_bound_and_reference_only() -> None:
    handoff = _historical_handoff()
    encoded = handoff.to_dict()
    restored = HistoricalInterpretationHandoff.from_dict(encoded)

    assert restored == handoff
    assert restored.content_sha256 == encoded["content_sha256"]
    assert encoded["required_adapter"] == "COMMITTED_TRACE_SOURCE_OBSERVATION_EHS_ADMISSION"
    assert encoded["payload_policy"] == "REFERENCES_ONLY"
    assert encoded["admission_policy"] == "CANONICAL_OBSERVATION_ONLY"
    assert encoded["raw_world_truth_exposed"] is False
    assert encoded["official"] is False
    assert encoded["status"] == NOT_CONNECTED
    assert "world_state" not in encoded
    assert "actor_states" not in encoded
    assert {key for key in encoded if key.endswith("_ref")} == {
        "result_ref",
        "checkpoint_ref",
        "trace_ref",
        "source_ref",
        "observation_ref",
    }
    with pytest.raises(FrozenInstanceError):
        handoff.run_id = "changed"  # type: ignore[misc]
    with pytest.raises((AttributeError, TypeError)):
        handoff.world_state = {}  # type: ignore[attr-defined,misc]


def test_historical_handoff_rejects_swapped_references_and_tampering() -> None:
    with pytest.raises(ValueError, match="observation_ref must have kind 'observation'"):
        HistoricalInterpretationHandoff(
            run_id="run-001",
            result_ref=_reference("simulation-result", "1"),
            checkpoint_ref=_reference("checkpoint", "2"),
            trace_ref=_reference("world-trace", "3"),
            source_ref=_reference("source-artifact", "4"),
            observation_ref=_reference("simulation-result", "5"),
        )

    encoded = _historical_handoff().to_dict()
    encoded["source_ref"]["content_sha256"] = "a" * 64  # type: ignore[index]
    with pytest.raises(ValueError, match="content hash mismatch"):
        HistoricalInterpretationHandoff.from_dict(encoded)


def test_not_materialized_reference_is_an_explicit_non_content_sentinel() -> None:
    pending = ContentBoundReference("world-trace", "NOT_MATERIALIZED", "0" * 64)
    assert pending.is_materialized is False

    handoff = HistoricalInterpretationHandoff(
        run_id="run-pending",
        result_ref=_reference("simulation-result", "1"),
        checkpoint_ref=_reference("checkpoint", "2"),
        trace_ref=pending,
        source_ref=ContentBoundReference("source-artifact", "NOT_MATERIALIZED", "0" * 64),
        observation_ref=ContentBoundReference("observation", "NOT_MATERIALIZED", "0" * 64),
    )
    assert HistoricalInterpretationHandoff.from_dict(handoff.to_dict()) == handoff

    with pytest.raises(ValueError, match="reserved zero digest"):
        ContentBoundReference("world-trace", "NOT_MATERIALIZED", "1" * 64)
    with pytest.raises(ValueError, match="zero digest requires NOT_MATERIALIZED"):
        ContentBoundReference("world-trace", "trace:real", "0" * 64)


def test_historical_interpretation_protocol_is_runtime_checkable_and_decoupled() -> None:
    class FuturePipeline:
        status = NOT_CONNECTED

        def interpret(self, handoff: HistoricalInterpretationHandoff) -> dict[str, object]:
            return {"status": self.status, "run_id": handoff.run_id}

    assert isinstance(FuturePipeline(), HistoricalInterpretationPipeline)
    hints = get_type_hints(HistoricalInterpretationPipeline.interpret)
    assert hints["handoff"] is HistoricalInterpretationHandoff
    assert "result" not in inspect.signature(HistoricalInterpretationPipeline.interpret).parameters
    assert "elba_ehs" not in inspect.getsource(result_module)
