from __future__ import annotations

import json
from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

from elba_simulation_runtime.initial_state import (
    EXPECTED_ACTORS,
    EXPECTED_WORLD_FIELDS,
    InitialState,
    canonical_sha256,
    load_initial_state,
)


RESOURCE = (
    Path(__file__).parents[1]
    / "src"
    / "elba_simulation_runtime"
    / "resources"
    / "initial_states"
    / "europe-1890-12-31.json"
)


def _document() -> dict[str, object]:
    return json.loads(RESOURCE.read_text(encoding="utf-8"))


def _rehash(document: dict[str, object]) -> dict[str, object]:
    payload = dict(document)
    payload.pop("digest", None)
    document["digest"] = canonical_sha256(payload)
    return document


def _write(tmp_path: Path, document: dict[str, object], name: str = "initial-state.json") -> Path:
    path = tmp_path / name
    path.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")
    return path


def test_builtin_initial_state_is_exact_nonofficial_day0_projection() -> None:
    state = load_initial_state()

    assert state.valid_date.isoformat() == "1890-12-31"
    assert state.source_time == "1890-12-31T23:59:59"
    assert state.next_runtime_date.isoformat() == "1891-01-01"
    assert state.official is False
    assert state.lane == "DERIVED_NONOFFICIAL"
    assert state.classification == "NONOFFICIAL_DEVELOPMENT"
    assert state.authority_grants == ()
    assert state.actual_authority is False
    assert state.canon_authority is False
    assert state.publication_authority is False
    assert state.provenance_closed is True
    assert state.digest == "a12da31ea83c3ecb782d2b62a8893079bb4b997b88653a085b9c8a8c50dd6ffd"

    assert set(state.runtime_world_values) == EXPECTED_WORLD_FIELDS
    assert set(state.runtime_actor_states) == EXPECTED_ACTORS
    assert state.runtime_world_values["stability"] == 0.564987
    assert state.runtime_world_values["last_event_count"] == 0
    assert state.runtime_actor_states["AUT::government"]["readiness"] == 0.456076
    assert state.runtime_actor_states["GBR::government"]["resources"] == 231.323795


def test_exact_source_and_archive_member_bindings_are_retained_without_copy() -> None:
    state = load_initial_state()
    sources = state.source_references

    canon = sources["canon-boundary"]
    assert canon.artifact_sha256 == "f0ac5c258612ae2cdbb14ef8febcd6e33649f7eb557250836ffe7aa9bdd0880d"
    assert canon.member_path == "docs/authority/FOUNDATIONAL_CANON_1890_BOUNDARY_STATE_v1.0.json"
    assert canon.member_sha256 == "f1f8c840843ca1e25ae7531ae6e59b4b0f188d749d258ebe74e8f2ba961144e1"
    assert canon.classification == "FIXED_FOUNDATIONAL_CANON"
    assert not Path(canon.artifact_path_hint).is_absolute()

    day0 = sources["day0-realization"]
    assert day0.artifact_sha256 == "7516a2079050c2e5044c00bf2afc9209f162bea9cf28e07233d2632de5340ecd"
    assert day0.classification == "LEGACY_ACTUAL_MODEL_STATE_NOT_CANON"
    assert day0.member_path is None
    assert day0.member_sha256 is None
    assert not Path(day0.artifact_path_hint).is_absolute()

    identity_map = sources["v3-legacy-id-map"]
    assert identity_map.artifact_sha256 == "bf1d9114b954c8c29b9e5decf21e4896a21c949c5c8a5f34d67e9264b81e5a1d"
    assert identity_map.revision_id == "ebc08c17dcf4f94f445909148367f34edd586de2"


def test_every_runtime_number_has_closed_day0_source_and_transform_provenance() -> None:
    state = load_initial_state()

    projections = list(state.world_projections.values())
    for actor in state.actors.values():
        for group in (
            actor.runtime_values,
            actor.goals,
            actor.constraints,
            actor.military_posture,
            actor.diplomacy,
        ):
            projections.extend(group.values())

    assert projections
    for projection in projections:
        assert projection.value_classification == "LEGACY_HWS35_MODEL_VALUE"
        assert projection.projection_classification == "DERIVED_NONOFFICIAL"
        assert projection.transform_id in {
            "IDENTITY_V1",
            "ONE_MINUS_V1",
            "ARITHMETIC_MEAN_V1",
        }
        assert projection.inputs
        assert all(item.source_id == "day0-realization" for item in projection.inputs)
        assert all(item.selector.startswith("/") for item in projection.inputs)


def test_actor_metadata_preserves_identity_ceiling_and_dynamic_calibration() -> None:
    state = load_initial_state()
    metadata = state.static_actor_metadata

    assert metadata["AUT::government"]["v3_actor_id"] == (
        "urn:elba:v3:actor:europe1890:aut-government"
    )
    assert metadata["AUT::government"]["historical_person_claimed"] is False
    assert "NOT_A_HISTORICAL_PERSON" in metadata["AUT::government"]["identity_semantics"]
    assert metadata["AUT::government"]["political_tendency"] == "LEGITIMACY_ORIENTED"
    assert metadata["OTT::government"]["political_tendency"] == "GROWTH_ORIENTED"
    assert metadata["RUS::government"]["diplomatic_memory"] == ()

    actor = state.actors["PRU::government"]
    assert set(actor.goals) == {"fiscal_stability", "growth", "legitimacy", "peace", "security"}
    assert set(actor.constraints) == {"finance_stress", "state_capacity"}
    assert set(actor.military_posture) == {
        "mobilization",
        "personnel",
        "readiness",
        "threat",
        "war_exhaustion",
    }
    assert set(actor.diplomacy) == {"threat_mean", "trust_mean"}
    assert actor.military_posture["readiness"] == actor.runtime_values["readiness"]


def test_war_exhaustion_preserves_exact_day0_values_and_selectors() -> None:
    state = load_initial_state()
    expected = {
        "AUT::government": (0.060792, "/structural/countries/AUT/military/war_exhaustion"),
        "GBR::government": (0.078897, "/structural/countries/GBR/military/war_exhaustion"),
        "OTT::government": (0.059107, "/structural/countries/OTT/military/war_exhaustion"),
        "PRU::government": (0.024444, "/structural/countries/PRU/military/war_exhaustion"),
        "RUS::government": (0.076189, "/structural/countries/RUS/military/war_exhaustion"),
    }

    for actor_id, (value, selector) in expected.items():
        projection = state.actors[actor_id].military_posture["war_exhaustion"]
        assert projection.value == value
        assert projection.value_classification == "LEGACY_HWS35_MODEL_VALUE"
        assert projection.projection_classification == "DERIVED_NONOFFICIAL"
        assert projection.transform_id == "IDENTITY_V1"
        assert len(projection.inputs) == 1
        assert projection.inputs[0].value == value
        assert projection.inputs[0].source_id == "day0-realization"
        assert projection.inputs[0].selector == selector


def test_open_evidence_and_no_future_leakage_are_explicit() -> None:
    state = load_initial_state()
    ledger = {item.item_id: item.status for item in state.unknown_evidence}

    assert ledger["capability-qualification"] == "NOT_QUALIFIED"
    assert ledger["europe-1890-quantitative-datasets"] == "OPEN_EVIDENCE"
    assert ledger["gbr-reality-inheritance"] == "REALITY_INHERITANCE_PENDING_VALIDATION"
    assert state.temporal_guard.post_cutoff_sources_allowed is False
    assert state.temporal_guard.post_day0_outcomes_consulted is False
    assert state.temporal_guard.later_canon_used_as_initial_state is False
    assert any("January and February 1891" in warning for warning in state.warnings)


def test_initial_state_is_deeply_immutable() -> None:
    state = load_initial_state()

    with pytest.raises(TypeError):
        state.runtime_world_values["stability"] = 0.0  # type: ignore[index]
    with pytest.raises(TypeError):
        state.runtime_actor_states["AUT::government"]["readiness"] = 0.0  # type: ignore[index]
    with pytest.raises(TypeError):
        state.actors["AUT::government"].goals["peace"] = object()  # type: ignore[index]
    with pytest.raises(TypeError):
        state.static_actor_metadata["AUT::government"]["role"] = "person"  # type: ignore[index]
    with pytest.raises(FrozenInstanceError):
        state.official = True  # type: ignore[misc]


def test_self_hash_rejects_content_tamper(tmp_path: Path) -> None:
    document = _document()
    document["title"] = "tampered title"

    with pytest.raises(ValueError, match="digest does not match"):
        load_initial_state(_write(tmp_path, document))


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("official", True),
        ("actual_authority", True),
        ("canon_authority", True),
        ("publication_authority", True),
        ("authority_grants", ["SELF_GRANTED"]),
    ],
)
def test_authority_escalation_is_rejected_even_with_recomputed_hash(
    field: str,
    value: object,
) -> None:
    document = _rehash(_document())
    document[field] = value
    _rehash(document)

    with pytest.raises(ValueError):
        InitialState.from_mapping(document)


def test_exact_source_hash_tamper_is_rejected_even_with_recomputed_self_hash() -> None:
    document = _document()
    source_refs = document["source_refs"]
    assert isinstance(source_refs, list)
    source_refs[0]["member_sha256"] = "0" * 64
    _rehash(document)

    with pytest.raises(ValueError, match="exact source member hash mismatch"):
        InitialState.from_mapping(document)


def test_provenance_escape_is_rejected_even_with_recomputed_self_hash() -> None:
    document = _document()
    actors = document["actors"]
    assert isinstance(actors, dict)
    actors["AUT::government"]["runtime_values"]["influence"]["inputs"][0]["selector"] = (
        "/actors/GBR::government/authority"
    )
    _rehash(document)

    with pytest.raises(ValueError, match="escaped its source actor/country"):
        InitialState.from_mapping(document)


def test_transform_output_tamper_is_rejected() -> None:
    document = _document()
    world = document["world_projections"]
    assert isinstance(world, dict)
    world["stability"]["value"] = 0.9
    _rehash(document)

    with pytest.raises(ValueError, match="ARITHMETIC_MEAN_V1"):
        InitialState.from_mapping(document)


def test_duplicate_keys_nonfinite_numbers_and_unknown_fields_fail_closed(
    tmp_path: Path,
) -> None:
    raw = RESOURCE.read_text(encoding="utf-8")
    duplicate = raw.replace(
        '  "schema": "ELBA-SR1-INITIAL-STATE-1",',
        '  "schema": "ELBA-SR1-INITIAL-STATE-1",\n  "schema": "ELBA-SR1-INITIAL-STATE-1",',
        1,
    )
    duplicate_path = tmp_path / "duplicate.json"
    duplicate_path.write_text(duplicate, encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate JSON key"):
        load_initial_state(duplicate_path)

    nonfinite = raw.replace("105.20976599999999", "NaN", 1)
    nonfinite_path = tmp_path / "nonfinite.json"
    nonfinite_path.write_text(nonfinite, encoding="utf-8")
    with pytest.raises(ValueError, match="non-finite JSON number"):
        load_initial_state(nonfinite_path)

    unknown = _document()
    unknown["authority_override"] = True
    _rehash(unknown)
    with pytest.raises(ValueError, match="unknown InitialState fields"):
        InitialState.from_mapping(unknown)
