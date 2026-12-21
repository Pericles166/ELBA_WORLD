from __future__ import annotations

import json
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from elba_simulation_runtime.baseline import FrozenBaseline
from elba_simulation_runtime.engine import SimulationRunner
from elba_simulation_runtime.evolution import EvolutionFrame
from elba_simulation_runtime.observation import CommittedObservationPackage, canonical_sha256
from elba_simulation_runtime.scenario import load_scenario
from elba_simulation_runtime.session import SessionStore
from elba_simulation_runtime.world_trace import (
    WorldTraceBundle,
    materialize_committed_observation,
)


_TYPED_REF_FIELDS = {
    "ref_type",
    "object_id",
    "revision_id",
    "sha256",
    "schema_sha256",
    "artifact_path_hint",
    "valid_time",
    "selector",
}


def _read_frames(path: Path) -> tuple[EvolutionFrame, ...]:
    records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    return tuple(EvolutionFrame.from_dict(record["frame"]) for record in records)


@pytest.fixture(scope="module")
def committed_materialization(
    baseline: FrozenBaseline, tmp_path_factory: pytest.TempPathFactory
):
    runtime_root = tmp_path_factory.mktemp("world-trace-runtime")
    session = SessionStore(runtime_root, "world-trace-committed")
    runner = SimulationRunner.new(
        baseline,
        session,
        load_scenario("sr1-1891"),
        start_date=date(1891, 1, 1),
        end_date=date(1891, 1, 1),
        resolution="daily",
        seed="world-trace-seed",
        quiet=True,
    )
    outcome = runner.run()
    frames = _read_frames(session.evolution_path)
    bundle = WorldTraceBundle.from_dict(
        json.loads(session.world_trace_path.read_text(encoding="utf-8")),
        baseline=baseline,
    )
    package = CommittedObservationPackage.from_dict(
        json.loads(session.observation_package_path.read_text(encoding="utf-8"))
    )
    return session, outcome.checkpoint, frames, bundle, package


@pytest.mark.integration
def test_materializes_exact_v3_traces_only_from_committed_checkpoint(
    baseline: FrozenBaseline, committed_materialization
) -> None:
    session, checkpoint, frames, bundle, package = committed_materialization

    assert type(bundle.checkpoint_ref) is baseline.identity.TypedRef
    assert bundle.checkpoint_ref.object_id == checkpoint.checkpoint_id
    assert bundle.checkpoint_ref.sha256 == checkpoint.checkpoint_sha256
    assert bundle.status == "COMMITTED"
    assert bundle.official is False
    assert bundle.publication_status == "NOT_PUBLISHED"
    assert bundle.ehs_status == "NOT_CONNECTED"
    assert bundle.raw_world_truth_exposed is False
    assert package.official is False
    assert package.ehs_status == "NOT_CONNECTED"
    assert package.raw_world_truth_exposed is False
    assert len(bundle.traces) == sum(len(frame.events) for frame in frames)
    assert len(package.trace_refs) == len(bundle.traces)

    ledger = baseline.traces.TraceLedger(
        baseline.checkpoint.CheckpointRepository(session.run_root), session.run_id
    )
    for entry in bundle.traces:
        assert type(entry.world_trace) is baseline.traces.WorldTrace
        trace = entry.world_trace
        assert type(trace.checkpoint_ref) is baseline.identity.TypedRef
        assert type(trace.event_or_process_ref) is baseline.identity.TypedRef
        assert all(type(item) is baseline.identity.TypedRef for item in trace.provenance_refs)
        assert trace.visibility_class == "OMNISCIENT_DIAGNOSTIC"
        assert trace.permitted_conversions == ("DIAGNOSTIC_SOURCE",)
        assert trace.emitted_content_sha256 == entry.emitted_content.content_sha256
        ledger.append_committed(trace)
        assert ledger.contains_exact(trace)

    assert all(item.source_class == "RUNTIME_DIAGNOSTIC" for item in package.source_placeholders)
    assert all(item.materialization_status == "NOT_MATERIALIZED" for item in package.source_placeholders)
    assert all(item.source_ref is None for item in package.source_placeholders)


def test_publication_requires_lease_and_rejects_a_forged_checkpoint(
    baseline: FrozenBaseline, committed_materialization
) -> None:
    session, checkpoint, frames, _, _ = committed_materialization
    with pytest.raises(RuntimeError, match="execution lease"):
        materialize_committed_observation(baseline, session, checkpoint, frames)

    before_trace = session.world_trace_path.read_bytes()
    before_package = session.observation_package_path.read_bytes()
    forged = replace(checkpoint, checkpoint_sha256="f" * 64)
    with session.execution_lock():
        with pytest.raises(ValueError, match="authoritative committed CURRENT"):
            materialize_committed_observation(baseline, session, forged, frames)
    assert session.world_trace_path.read_bytes() == before_trace
    assert session.observation_package_path.read_bytes() == before_package


@pytest.mark.reproducibility
def test_materialization_is_deterministic_and_idempotent(
    baseline: FrozenBaseline, committed_materialization
) -> None:
    session, checkpoint, frames, expected_bundle, expected_package = committed_materialization
    with session.execution_lock():
        first = materialize_committed_observation(baseline, session, checkpoint, frames)
        first_bytes = (
            session.world_trace_path.read_bytes(),
            session.observation_package_path.read_bytes(),
        )
        second = materialize_committed_observation(baseline, session, checkpoint, frames)
        second_bytes = (
            session.world_trace_path.read_bytes(),
            session.observation_package_path.read_bytes(),
        )

    assert first[0].to_dict() == second[0].to_dict() == expected_bundle.to_dict()
    assert first[1].to_dict() == second[1].to_dict() == expected_package.to_dict()
    assert first_bytes == second_bytes


def test_bundle_round_trip_is_strict_and_detects_nested_tampering(
    baseline: FrozenBaseline, committed_materialization
) -> None:
    _, _, _, bundle, _ = committed_materialization
    assert WorldTraceBundle.from_json(
        bundle.to_json(), baseline=baseline
    ).to_dict() == bundle.to_dict()

    tampered = bundle.to_dict()
    tampered["traces"][0]["emitted_content"]["event_type"] = "FORGED_EVENT"
    body = {key: value for key, value in tampered.items() if key != "content_sha256"}
    tampered["content_sha256"] = canonical_sha256(body)
    with pytest.raises(ValueError, match="does not bind.*sanitized emitted content"):
        WorldTraceBundle.from_dict(tampered, baseline=baseline)

    unknown = bundle.to_dict()
    unknown["publication_authority"] = True
    with pytest.raises(ValueError, match="unknown"):
        WorldTraceBundle.from_dict(unknown, baseline=baseline)

    duplicate = bundle.to_json().replace(
        '"bundle_id":', '"bundle_id":"forged","bundle_id":', 1
    )
    with pytest.raises(ValueError, match="duplicate JSON field"):
        WorldTraceBundle.from_json(duplicate, baseline=baseline)


def test_artifacts_expose_only_sanitized_event_content_and_payload_free_refs(
    committed_materialization,
) -> None:
    _, _, _, bundle, package = committed_materialization
    document = bundle.to_dict()
    for entry in document["traces"]:
        assert set(entry["emitted_content"]) == {
            "historical_date",
            "event_type",
            "participant_ids",
        }
        trace = entry["world_trace"]
        assert set(trace["checkpoint_ref"]) == _TYPED_REF_FIELDS
        assert set(trace["event_or_process_ref"]) == _TYPED_REF_FIELDS
        assert all(set(item) == _TYPED_REF_FIELDS for item in trace["provenance_refs"])
        for reference in (
            trace["checkpoint_ref"],
            trace["event_or_process_ref"],
            *trace["provenance_refs"],
        ):
            assert reference["ref_type"] == "object"
            assert reference["schema_sha256"] is None
            assert reference["artifact_path_hint"] is None
            assert reference["valid_time"] is None
            assert reference["selector"] is None

    forbidden = {
        "world",
        "world_state",
        "actors",
        "actor_states",
        "random_state",
        "rng_trace",
        "metadata",
        "decision_refs",
        "effect_refs",
        "scores",
        "selected_action",
    }

    def keys(value: object) -> set[str]:
        if isinstance(value, dict):
            return set(value).union(*(keys(item) for item in value.values()))
        if isinstance(value, list):
            return set().union(*(keys(item) for item in value))
        return set()

    assert not (keys(document) & forbidden)
    assert not (keys(package.to_dict()) & forbidden)
    assert all(
        observation.summary
        == (
            f"{observation.historical_date.isoformat()}: {observation.event_type}; "
            f"participants: {', '.join(observation.participant_ids)}."
        )
        for observation in package.observations
    )
