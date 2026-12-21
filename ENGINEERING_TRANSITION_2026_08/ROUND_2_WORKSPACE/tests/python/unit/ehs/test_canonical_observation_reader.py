from __future__ import annotations

import pytest

from elba_ehs.api.observation_reader import ObservationAccessPolicy, ObservationReader
from elba_ehs.core import EHSValidationError
from elba_ehs.validation.schemas import validate_canonical_observation
from elba_world_runtime.identity import HistoricalInstant, TypedRef
from elba_world_runtime.observation import DiagnosticObservation, Observation

from .fixtures import sha


def _typed_ref(kind: str, object_id: str) -> TypedRef:
    return TypedRef(
        "object",
        sha(f"{kind}:{object_id}"),
        object_id,
        "1",
        artifact_path_hint=f"test://{kind}/{object_id}",
    )


def _observation() -> Observation:
    instant = HistoricalInstant.parse("1891-01-01T00:00:00")
    return Observation(
        observation_id="observation-canonical",
        observer_ref=_typed_ref("principal", "researcher"),
        observation_time=instant,
        world_valid_time_scope=instant,
        information_cutoff=instant,
        source_refs=(_typed_ref("source", "source-1"),),
        access_event_refs=(_typed_ref("access-event", "access-1"),),
        method_ref=_typed_ref("method", "structured-extraction"),
        extraction_output_sha256=sha("extraction"),
        uncertainty_refs=(_typed_ref("uncertainty", "uncertainty-1"),),
        provenance_refs=(_typed_ref("world-trace", "trace-1"),),
    )


def test_reader_accepts_exact_wp13_observation_and_no_visibility_assertion() -> None:
    observation = _observation()
    binding = validate_canonical_observation(observation)
    assert binding.payload_sha256 == observation.object_ref.sha256
    assert ObservationReader().read(
        observation,
        policy=ObservationAccessPolicy("HISTORIOGRAPHY"),
    ) is observation


def test_caller_cannot_relabel_an_ordinary_observation_as_diagnostic() -> None:
    with pytest.raises(EHSValidationError, match="EHS_OBSERVATION_CLASSIFICATION_SPOOF"):
        ObservationReader().read(
            _observation(),
            visibility_class="OMNISCIENT_DIAGNOSTIC",
            policy=ObservationAccessPolicy(
                "DIAGNOSTIC_BENCHMARK", allow_omniscient_diagnostic=True
            ),
        )


def test_diagnostic_type_cannot_enter_an_ordinary_activity() -> None:
    diagnostic = DiagnosticObservation(
        "diagnostic-1",
        _typed_ref("world-trace", "diagnostic-trace"),
        _typed_ref("source", "diagnostic-source"),
        sha("diagnostic-result"),
    )
    with pytest.raises(EHSValidationError, match="EHS_OMNISCIENT_EVIDENCE_DENIED"):
        ObservationReader().read(
            diagnostic,
            policy=ObservationAccessPolicy("HISTORIOGRAPHY"),
        )
    assert ObservationReader().read(
        diagnostic,
        policy=ObservationAccessPolicy(
            "DIAGNOSTIC_BENCHMARK", allow_omniscient_diagnostic=True
        ),
    ) is diagnostic
