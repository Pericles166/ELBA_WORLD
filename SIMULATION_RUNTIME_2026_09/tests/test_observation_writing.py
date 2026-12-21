from __future__ import annotations

import inspect
import json
from dataclasses import FrozenInstanceError, replace
from datetime import date

import pytest

import elba_simulation_runtime.observation as observation_module
import elba_simulation_runtime.writing as writing_module
from elba_simulation_runtime.observation import (
    NOT_CONNECTED,
    CommittedObservationPackage,
    CommittedTraceReference,
    ObservationMetadata,
    SourcePlaceholder,
    WritingObservationBatch,
    canonical_sha256,
)
from elba_simulation_runtime.writing import (
    AnnualChronicleWriter,
    DailyLogWriter,
    DraftWritingArtifact,
    HistoricalAnalysisWriter,
)


def _sha(character: str) -> str:
    return character * 64


def _trace(trace_id: str, character: str) -> CommittedTraceReference:
    return CommittedTraceReference(
        trace_id=trace_id,
        trace_sha256=_sha(character),
        emitted_content_sha256=_sha(chr(ord(character) + 1)),
        checkpoint_id=f"checkpoint:{trace_id}",
        checkpoint_sha256=_sha(chr(ord(character) + 2)),
        branch_id="branch:sr4",
        commit_receipt_sha256=_sha(chr(ord(character) + 3)),
        visibility_class="OMNISCIENT_DIAGNOSTIC",
        permitted_conversions=("DIAGNOSTIC_SOURCE",),
    )


def _metadata(
    trace_id: str,
    observation_id: str,
    historical_date: date,
    event_type: str,
    participants: tuple[str, ...],
) -> ObservationMetadata:
    return ObservationMetadata(
        observation_id=observation_id,
        trace_id=trace_id,
        historical_date=historical_date,
        information_cutoff=historical_date,
        event_type=event_type,
        participant_ids=participants,
        observer_id="observer:sr4",
        method_id="method:committed-event-fields-v1",
        uncertainty_notes=("synthetic diagnostic observation",),
    )


def _package() -> CommittedObservationPackage:
    traces = (
        _trace("trace:one", "1"),
        _trace("trace:two", "5"),
        _trace("trace:three", "a"),
    )
    placeholders = tuple(
        SourcePlaceholder(
            slot_id=f"source-slot:{index}",
            source_id=f"source:future:{index}",
            trace_id=trace.trace_id,
            expected_content_sha256=trace.emitted_content_sha256,
        )
        for index, trace in enumerate(traces, start=1)
    )
    observations = (
        _metadata(
            "trace:one",
            "observation:one",
            date(1891, 1, 1),
            "PERIOD_RESOLVED",
            ("polity:b", "polity:a"),
        ),
        _metadata(
            "trace:two",
            "observation:two",
            date(1891, 1, 15),
            "ACTOR_RESPONSE",
            ("polity:a",),
        ),
        _metadata(
            "trace:three",
            "observation:three",
            date(1891, 2, 1),
            "PERIOD_RESOLVED",
            (),
        ),
    )
    return CommittedObservationPackage(
        package_id="observation-package:sr4",
        run_id="run:sr4",
        trace_refs=tuple(reversed(traces)),
        source_placeholders=tuple(reversed(placeholders)),
        observations=tuple(reversed(observations)),
    )


def _batch() -> WritingObservationBatch:
    return WritingObservationBatch.from_packages("writing-batch:sr5", (_package(),))


def _rehash(document: dict[str, object]) -> None:
    body = {key: value for key, value in document.items() if key != "content_sha256"}
    document["content_sha256"] = canonical_sha256(body)


def _all_keys(value: object) -> set[str]:
    keys: set[str] = set()
    if isinstance(value, dict):
        keys.update(value)
        for item in value.values():
            keys.update(_all_keys(item))
    elif isinstance(value, list):
        for item in value:
            keys.update(_all_keys(item))
    return keys


def test_package_is_immutable_content_bound_nonofficial_and_source_placeholder_only() -> None:
    package = _package()
    document = package.to_dict()

    assert [item.trace_id for item in package.trace_refs] == [
        "trace:one",
        "trace:three",
        "trace:two",
    ]
    assert document["content_sha256"] == package.content_sha256
    assert document["status"] == "COMMITTED"
    assert document["classification"] == "SIMULATION_DERIVED_DIAGNOSTIC"
    assert document["official"] is False
    assert document["raw_world_truth_exposed"] is False
    assert document["ehs_status"] == NOT_CONNECTED
    assert "NOT_ADMITTED_TO_EHS" in document["limitations"]
    assert all(
        item["materialization_status"] == "NOT_MATERIALIZED"
        for item in document["source_placeholders"]
    )
    assert all(
        item["source_class"] == "RUNTIME_DIAGNOSTIC"
        for item in document["source_placeholders"]
    )
    assert all(item["source_ref"] is None for item in document["source_placeholders"])
    assert all(
        item["visibility_class"] == "OMNISCIENT_DIAGNOSTIC"
        and item["permitted_conversions"] == ["DIAGNOSTIC_SOURCE"]
        for item in document["trace_refs"]
    )
    assert "PUBLIC_SOURCE_ELIGIBLE" not in package.to_json()
    assert CommittedObservationPackage.from_json(package.to_json()) == package
    assert not hasattr(package, "__dict__")
    with pytest.raises(FrozenInstanceError):
        package.run_id = "changed"  # type: ignore[misc]


def test_summary_is_a_fixed_sanitized_projection_of_committed_event_fields() -> None:
    value = _metadata(
        "trace:one",
        "observation:one",
        date(1891, 1, 1),
        "ACTOR_RESPONSE",
        ("polity:b", "polity:a"),
    )
    assert value.participant_ids == ("polity:a", "polity:b")
    assert value.summary == (
        "1891-01-01: ACTOR_RESPONSE; participants: polity:a, polity:b."
    )

    document = value.to_dict()
    document["summary"] = "Internal state says the outcome was inevitable."
    with pytest.raises(ValueError, match="deterministic sanitized event projection"):
        ObservationMetadata.from_dict(document)


def test_package_rejects_ordinary_visibility_or_historical_conversion_contracts() -> None:
    trace = _trace("trace:one", "1")
    with pytest.raises(ValueError, match="only OMNISCIENT_DIAGNOSTIC"):
        replace(trace, visibility_class="PUBLIC_SOURCE_ELIGIBLE")
    with pytest.raises(ValueError, match="exactly DIAGNOSTIC_SOURCE"):
        replace(trace, permitted_conversions=("HISTORICAL_SOURCE",))
    with pytest.raises(ValueError, match="exactly DIAGNOSTIC_SOURCE"):
        replace(
            trace,
            permitted_conversions=("DIAGNOSTIC_SOURCE", "TRACE_TO_OBSERVATION"),
        )

    package = _package()
    wrong_placeholder = replace(
        package.source_placeholders[0], expected_content_sha256=_sha("f")
    )
    placeholders = (wrong_placeholder,) + package.source_placeholders[1:]
    with pytest.raises(ValueError, match="does not bind emitted trace content"):
        replace(package, source_placeholders=placeholders)


def test_package_decoder_rejects_unknown_duplicate_tampered_and_weakened_fields() -> None:
    package = _package()
    document = json.loads(package.to_json())
    document["unexpected_world_state"] = {"tension": 1.0}
    with pytest.raises(ValueError, match="unknown"):
        CommittedObservationPackage.from_dict(document)

    document = json.loads(package.to_json())
    document["observations"][0]["summary"] = "tampered"
    with pytest.raises(ValueError, match="content hash mismatch"):
        CommittedObservationPackage.from_dict(document)

    document = json.loads(package.to_json())
    document["observations"][0]["summary"] = "tampered"
    _rehash(document)
    with pytest.raises(ValueError, match="deterministic sanitized event projection"):
        CommittedObservationPackage.from_dict(document)

    document = json.loads(package.to_json())
    document["official"] = True
    _rehash(document)
    with pytest.raises(ValueError, match="official must be fixed to False"):
        CommittedObservationPackage.from_dict(document)

    document = json.loads(package.to_json())
    document["source_placeholders"][0]["source_class"] = "HISTORICAL_WORLD_SOURCE"
    _rehash(document)
    with pytest.raises(ValueError, match="source_class must be fixed to 'RUNTIME_DIAGNOSTIC'"):
        CommittedObservationPackage.from_dict(document)

    duplicate = package.to_json().replace(
        '"package_id":', '"package_id":"forged","package_id":', 1
    )
    with pytest.raises(ValueError, match="duplicate JSON field"):
        CommittedObservationPackage.from_json(duplicate)


def test_writing_batch_is_a_capability_minimal_observation_only_view() -> None:
    batch = _batch()
    document = batch.to_dict()
    keys = _all_keys(document)

    assert batch.status == "COMMITTED_DIAGNOSTIC_OBSERVATIONS_ONLY"
    assert batch.official is False
    assert batch.raw_world_truth_exposed is False
    assert batch.ehs_status == NOT_CONNECTED
    assert not hasattr(batch, "__dict__")
    assert {
        "trace_refs",
        "trace_id",
        "trace_sha256",
        "checkpoint_id",
        "checkpoint_sha256",
        "run_id",
        "source_placeholders",
        "source_ref",
        "result_ref",
        "world_state",
        "actor_states",
        "random_state",
        "rng_trace",
    }.isdisjoint(keys)
    assert all(
        item.summary.startswith(item.historical_date.isoformat())
        for item in batch.observations
    )
    assert all(
        item.observation_ref.kind == "diagnostic-observation"
        for item in batch.observations
    )
    assert WritingObservationBatch.from_json(batch.to_json()) == batch
    with pytest.raises(FrozenInstanceError):
        batch.batch_id = "changed"  # type: ignore[misc]


def test_batch_decoder_detects_tampering_duplicates_and_noncanonical_views() -> None:
    batch = _batch()
    document = json.loads(batch.to_json())
    document["observations"][0]["event_type"] = "ACTOR_RESPONSE"
    with pytest.raises(ValueError, match="content hash mismatch"):
        WritingObservationBatch.from_dict(document)

    document = json.loads(batch.to_json())
    document["observations"][0]["summary"] = "hidden world payload"
    _rehash(document)
    with pytest.raises(ValueError, match="sanitized event projection"):
        WritingObservationBatch.from_dict(document)

    duplicate = batch.to_json().replace(
        '"batch_id":', '"batch_id":"forged","batch_id":', 1
    )
    with pytest.raises(ValueError, match="duplicate JSON field"):
        WritingObservationBatch.from_json(duplicate)


def _assert_draft_boundary(artifact: DraftWritingArtifact) -> None:
    document = artifact.to_dict()
    assert document["status"] == "DRAFT_NONOFFICIAL"
    assert document["official"] is False
    assert document["publication_status"] == "NOT_REQUESTED"
    assert document["authority_status"] == "NONE"
    assert document["ehs_status"] == NOT_CONNECTED
    assert document["raw_world_truth_exposed"] is False
    assert "NO_PUBLICATION_OR_AUTHORITY" in document["limitations"]
    assert artifact.observation_refs
    assert all(section.observation_refs for section in artifact.sections)
    assert set(artifact.observation_refs) == {
        reference for section in artifact.sections for reference in section.observation_refs
    }
    assert DraftWritingArtifact.from_json(artifact.to_json()) == artifact


def test_daily_log_writer_is_deterministic_and_cites_only_selected_observations() -> None:
    batch = _batch()
    writer = DailyLogWriter()
    left = writer.write(batch, day=date(1891, 1, 1))
    right = writer.write(batch, day=date(1891, 1, 1))

    assert left == right
    assert left.content_sha256 == right.content_sha256
    assert left.kind == "DAILY_LOG"
    assert left.coverage_start == left.coverage_end == date(1891, 1, 1)
    assert len(left.sections) == 1
    assert left.sections[0].text == batch.observations[0].summary
    assert left.observation_refs == (batch.observations[0].observation_ref,)
    _assert_draft_boundary(left)


def test_annual_chronicle_is_deterministic_monthly_and_fully_cited() -> None:
    batch = _batch()
    artifact = AnnualChronicleWriter().write(batch, year=1891)

    assert artifact.kind == "ANNUAL_CHRONICLE"
    assert artifact.coverage_start == date(1891, 1, 1)
    assert artifact.coverage_end == date(1891, 12, 31)
    assert [section.section_id for section in artifact.sections] == [
        "month-01",
        "month-02",
    ]
    assert set(artifact.observation_refs) == {
        item.observation_ref for item in batch.observations
    }
    assert AnnualChronicleWriter().write(batch, year=1891) == artifact
    _assert_draft_boundary(artifact)


def test_historical_analysis_is_bounded_deterministic_and_makes_no_authority_claim() -> None:
    batch = _batch()
    writer = HistoricalAnalysisWriter()
    artifact = writer.write(
        batch,
        start_date=date(1891, 1, 1),
        end_date=date(1891, 1, 31),
        question="Which committed responses were observed?",
    )

    assert artifact.kind == "HISTORICAL_ANALYSIS"
    assert len(artifact.sections) == 2
    assert all("Question:" in section.text for section in artifact.sections)
    assert all("no claim beyond" in section.text for section in artifact.sections)
    assert writer.write(
        batch,
        start_date=date(1891, 1, 1),
        end_date=date(1891, 1, 31),
        question="Which committed responses were observed?",
    ) == artifact
    _assert_draft_boundary(artifact)


@pytest.mark.parametrize(
    ("writer", "kwargs"),
    [
        (DailyLogWriter(), {"day": date(1891, 1, 1)}),
        (AnnualChronicleWriter(), {"year": 1891}),
        (
            HistoricalAnalysisWriter(),
            {
                "start_date": date(1891, 1, 1),
                "end_date": date(1891, 1, 31),
                "question": "What was observed?",
            },
        ),
    ],
)
def test_writers_exact_type_reject_packages_mappings_and_other_inputs(writer, kwargs) -> None:
    batch = _batch()

    class ForgedBatch(WritingObservationBatch):
        pass

    forged = ForgedBatch(
        batch_id=batch.batch_id,
        package_refs=batch.package_refs,
        observations=batch.observations,
    )
    with pytest.raises(TypeError, match="exact WritingObservationBatch"):
        writer.write(_package(), **kwargs)
    with pytest.raises(TypeError, match="exact WritingObservationBatch"):
        writer.write(batch.to_dict(), **kwargs)
    with pytest.raises(TypeError, match="exact WritingObservationBatch"):
        writer.write(forged, **kwargs)
    with pytest.raises(TypeError, match="exact WritingObservationBatch"):
        writer.write(object(), **kwargs)


def test_writers_reject_empty_temporal_selections() -> None:
    batch = _batch()
    with pytest.raises(ValueError, match="no committed observations"):
        DailyLogWriter().write(batch, day=date(1892, 1, 1))
    with pytest.raises(ValueError, match="no committed observations"):
        AnnualChronicleWriter().write(batch, year=1892)
    with pytest.raises(ValueError, match="no committed observations"):
        HistoricalAnalysisWriter().write(
            batch,
            start_date=date(1892, 1, 1),
            end_date=date(1892, 12, 31),
            question="What was observed?",
        )


def test_draft_decoder_rejects_tampering_duplicate_fields_and_weakened_policy() -> None:
    artifact = DailyLogWriter().write(_batch(), day=date(1891, 1, 1))
    document = json.loads(artifact.to_json())
    document["sections"][0]["text"] = "unsupported internal truth"
    with pytest.raises(ValueError, match="content hash mismatch"):
        DraftWritingArtifact.from_dict(document)

    document = json.loads(artifact.to_json())
    document["authority_status"] = "APPROVED"
    _rehash(document)
    with pytest.raises(ValueError, match="authority_status must be fixed to 'NONE'"):
        DraftWritingArtifact.from_dict(document)

    duplicate = artifact.to_json().replace(
        '"status":', '"status":"RELEASED","status":', 1
    )
    with pytest.raises(ValueError, match="duplicate JSON field"):
        DraftWritingArtifact.from_json(duplicate)


def test_new_contract_modules_have_no_forbidden_runtime_or_ehs_dependencies() -> None:
    observation_source = inspect.getsource(observation_module)
    writing_source = inspect.getsource(writing_module)
    for source in (observation_source, writing_source):
        assert "elba_ehs" not in source
        assert "from .state" not in source
        assert "from .engine" not in source
        assert "from .checkpoint" not in source
        assert "from .result" not in source
