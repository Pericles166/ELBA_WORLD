from __future__ import annotations

import json
import re
import shutil
from dataclasses import FrozenInstanceError
from datetime import date
from pathlib import Path

import pytest

from elba_simulation_runtime.baseline import FrozenBaseline
from elba_simulation_runtime.canon_package import (
    BUILT_IN_WORLD_PACKAGE,
    WORLD_PACKAGE_SCHEMA,
    canonical_sha256,
    load_world_package,
)
from elba_simulation_runtime.cli import main
from elba_simulation_runtime.engine import SimulationRunner
from elba_simulation_runtime.scenario import load_scenario
from elba_simulation_runtime.session import SessionStore
from elba_simulation_runtime.world_trace import WorldTraceBundle


WORKSPACE = Path(__file__).resolve().parents[1]
PACKAGE_FIXTURE = WORKSPACE / "tests" / "fixtures" / "sr6" / "world-package"
CANDIDATE_SCENARIO_RESOURCE = (
    WORKSPACE
    / "src"
    / "elba_simulation_runtime"
    / "resources"
    / "scenarios"
    / "sr1-1891-canon-candidate.json"
)
INITIAL_STATE_RESOURCE = (
    WORKSPACE
    / "src"
    / "elba_simulation_runtime"
    / "resources"
    / "initial_states"
    / "europe-1890-12-31.json"
)

SR0_SHA256 = "3ccb6ede1e17b6a09df111598ee2d0b56eed4e2426548419c30ed98105532e4d"
SR1_SHA256 = "cb32ddc262b2b80098abb54192eb10559b61be9b782d8aa1ace3b2fa7c297c8b"
INITIAL_STATE_SHA256 = "a12da31ea83c3ecb782d2b62a8893079bb4b997b88653a085b9c8a8c50dd6ffd"
PACKAGE_SHA256 = "596cab8d0edb8c750e402d215d606eee813c88cff1b076f110a593b6b0a507ac"
CANDIDATE_SHA256 = "9b66ee5c0314dc8abb7e525375045eb93130b180f51e70a2067077ec3fee348e"


def _fixture_document() -> dict[str, object]:
    return json.loads((PACKAGE_FIXTURE / "manifest.json").read_text(encoding="utf-8"))


def _candidate_scenario_document() -> dict[str, object]:
    return json.loads(CANDIDATE_SCENARIO_RESOURCE.read_text(encoding="utf-8"))


def _write_manifest(root: Path, document: dict[str, object]) -> Path:
    document["digest"] = canonical_sha256(
        {key: value for key, value in document.items() if key != "digest"}
    )
    root.mkdir(parents=True, exist_ok=True)
    path = root / "manifest.json"
    path.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")
    return path


def test_world_package_loader_is_content_bound_immutable_and_path_deterministic() -> None:
    built_in = load_world_package()
    explicit_directory = load_world_package(PACKAGE_FIXTURE)
    explicit_manifest = load_world_package(PACKAGE_FIXTURE / "manifest.json")

    assert built_in.to_dict() == explicit_directory.to_dict() == explicit_manifest.to_dict()
    assert built_in.digest == PACKAGE_SHA256
    assert built_in.initial_state.digest == INITIAL_STATE_SHA256
    assert built_in.effective_date == date(1891, 1, 1)
    assert built_in.source_cutoff == "1890-12-31T23:59:59"
    assert built_in.official is False
    assert built_in.authority.grants == ()
    assert built_in.authority.actual is False
    assert built_in.authority.canon is False
    assert built_in.authority.publication is False
    assert tuple(item.source_id for item in built_in.source_assets) == (
        "canon-boundary",
        "day0-realization",
        "v3-legacy-id-map",
    )
    with pytest.raises(FrozenInstanceError):
        built_in.package_id = "changed"  # type: ignore[misc]
    with pytest.raises(TypeError):
        built_in.initial_state.world_projections["stability"] = object()  # type: ignore[index]


def test_world_package_json_key_order_does_not_change_identity(tmp_path: Path) -> None:
    document = _fixture_document()
    reordered = dict(reversed(tuple(document.items())))
    path = tmp_path / "reordered.json"
    path.write_text(json.dumps(reordered, ensure_ascii=False), encoding="utf-8")

    assert load_world_package(path).digest == PACKAGE_SHA256


@pytest.mark.parametrize(
    ("mutate", "message"),
    [
        (lambda value: value.update({"official": True}), "explicitly remain nonofficial"),
        (
            lambda value: value["authority"].update({"canon": True}),  # type: ignore[union-attr]
            "cannot grant canon authority",
        ),
        (
            lambda value: value["authority"].update({"grants": ["CANON"]}),  # type: ignore[union-attr]
            "authority grants must be empty",
        ),
        (
            lambda value: value.update({"source_cutoff": "1891-01-01T00:00:00"}),
            "source cutoff must be Day 0",
        ),
        (lambda value: value.update({"unexpected": True}), "unknown historical world package"),
    ],
)
def test_world_package_authority_time_and_fields_fail_closed(
    tmp_path: Path, mutate, message: str
) -> None:
    document = _fixture_document()
    mutate(document)
    path = _write_manifest(tmp_path, document)

    with pytest.raises(ValueError, match=message):
        load_world_package(path)


def test_world_package_rejects_invalid_envelope_before_payload_io(
    tmp_path: Path,
) -> None:
    document = _fixture_document()
    document["official"] = True
    binding = document["initial_state"]
    assert isinstance(binding, dict)
    binding.update(
        {
            "kind": "PACKAGE_RELATIVE_FILE",
            "resource_id": None,
            "relative_path": "missing-initial-state.json",
        }
    )
    path = _write_manifest(tmp_path, document)

    with pytest.raises(ValueError, match="explicitly remain nonofficial"):
        load_world_package(path)


def test_world_package_rejects_duplicate_keys_nonfinite_values_and_tampering(
    tmp_path: Path,
) -> None:
    raw = (PACKAGE_FIXTURE / "manifest.json").read_text(encoding="utf-8")
    duplicate = raw.replace(
        '"official": false,',
        '"official": false,\n  "official": false,',
        1,
    )
    duplicate_path = tmp_path / "duplicate.json"
    duplicate_path.write_text(duplicate, encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate JSON key"):
        load_world_package(duplicate_path)

    nonfinite = raw.replace('"official": false,', '"probe": NaN,\n  "official": false,', 1)
    nonfinite_path = tmp_path / "nonfinite.json"
    nonfinite_path.write_text(nonfinite, encoding="utf-8")
    with pytest.raises(ValueError, match="non-finite JSON number"):
        load_world_package(nonfinite_path)

    tampered = _fixture_document()
    tampered["title"] = "Tampered without a new digest"
    tampered_path = tmp_path / "tampered.json"
    tampered_path.write_text(json.dumps(tampered), encoding="utf-8")
    with pytest.raises(ValueError, match="digest does not match"):
        load_world_package(tampered_path)


def test_world_package_runtime_resource_is_allowlisted(tmp_path: Path) -> None:
    document = _fixture_document()
    binding = document["initial_state"]
    assert isinstance(binding, dict)
    binding["resource_id"] = "D:/ELBA_WORLD/FINAL_CLOSURE_2026_09/forbidden.json"
    path = _write_manifest(tmp_path, document)

    with pytest.raises(ValueError, match="allowlisted built-in InitialState"):
        load_world_package(path)


def test_world_package_rejects_a_valid_but_altered_local_initial_state(
    tmp_path: Path,
) -> None:
    package_root = tmp_path / "altered-package"
    initial_state = json.loads(INITIAL_STATE_RESOURCE.read_text(encoding="utf-8"))
    projection = initial_state["world_projections"]["last_event_count"]
    projection["value"] = 1
    projection["inputs"][0]["value"] = 1
    altered_digest = canonical_sha256(
        {key: value for key, value in initial_state.items() if key != "digest"}
    )
    initial_state["digest"] = altered_digest
    package_root.mkdir(parents=True)
    (package_root / "initial-state.json").write_text(
        json.dumps(initial_state, ensure_ascii=False), encoding="utf-8"
    )

    document = _fixture_document()
    binding = document["initial_state"]
    assert isinstance(binding, dict)
    binding.update(
        {
            "kind": "PACKAGE_RELATIVE_FILE",
            "resource_id": None,
            "relative_path": "initial-state.json",
            "content_sha256": altered_digest,
        }
    )
    path = _write_manifest(package_root, document)

    with pytest.raises(ValueError, match="exact allowlisted InitialState"):
        load_world_package(path)


def test_world_package_closes_source_refs_and_supports_safe_local_payload(
    tmp_path: Path,
) -> None:
    package_root = tmp_path / "local-package"
    package_root.mkdir(parents=True)
    shutil.copyfile(INITIAL_STATE_RESOURCE, package_root / "initial-state.json")
    document = _fixture_document()
    binding = document["initial_state"]
    assert isinstance(binding, dict)
    binding.update(
        {
            "kind": "PACKAGE_RELATIVE_FILE",
            "resource_id": None,
            "relative_path": "initial-state.json",
        }
    )
    _write_manifest(package_root, document)
    assert load_world_package(package_root).initial_state.digest == INITIAL_STATE_SHA256

    escaped = _fixture_document()
    escaped_binding = escaped["initial_state"]
    assert isinstance(escaped_binding, dict)
    escaped_binding.update(
        {
            "kind": "PACKAGE_RELATIVE_FILE",
            "resource_id": None,
            "relative_path": "../initial-state.json",
        }
    )
    escaped_path = _write_manifest(tmp_path / "escaped", escaped)
    with pytest.raises(ValueError, match="unsafe path component"):
        load_world_package(escaped_path)

    mismatched = _fixture_document()
    source_assets = mismatched["source_assets"]
    assert isinstance(source_assets, list) and isinstance(source_assets[0], dict)
    source_assets[0]["classification"] = "LEGACY_ACTUAL_MODEL_STATE_NOT_CANON"
    mismatch_path = _write_manifest(tmp_path / "mismatch", mismatched)
    with pytest.raises(ValueError, match="do not close over InitialState provenance"):
        load_world_package(mismatch_path)


@pytest.mark.parametrize(
    "relative_path",
    (
        "./initial-state.json",
        "dir/./initial-state.json",
        "dir/../initial-state.json",
        "dir/",
        "dir//initial-state.json",
        "dir\\initial-state.json",
        "initial-state.json:stream",
    ),
)
def test_world_package_rejects_noncanonical_relative_paths(
    tmp_path: Path, relative_path: str
) -> None:
    document = _fixture_document()
    binding = document["initial_state"]
    assert isinstance(binding, dict)
    binding.update(
        {
            "kind": "PACKAGE_RELATIVE_FILE",
            "resource_id": None,
            "relative_path": relative_path,
        }
    )
    path = _write_manifest(tmp_path, document)

    with pytest.raises(
        ValueError,
        match="canonical forward slashes|relative package path|unsafe path component",
    ):
        load_world_package(path)


def test_candidate_scenario_is_additive_and_preserves_old_scenario_identities() -> None:
    sr0 = load_scenario("sr0-1891")
    sr1 = load_scenario("sr1-1891")
    candidate = load_scenario("sr1-1891-canon-candidate")

    assert sr0.digest == SR0_SHA256
    assert sr1.digest == SR1_SHA256
    assert sr1.initial_state_sha256 == INITIAL_STATE_SHA256
    assert candidate.digest == CANDIDATE_SHA256
    assert candidate.runtime_profile == "SR1_INTEGRATED"
    assert candidate.initial_state_id == sr1.initial_state_id
    assert candidate.initial_state_sha256 == sr1.initial_state_sha256
    assert candidate.world == sr1.world
    assert candidate.actors == sr1.actors
    assert candidate.world_package_id == load_world_package().package_id
    assert candidate.world_package_sha256 == PACKAGE_SHA256
    assert "world_package" not in sr0.to_dict()
    assert "world_package" not in sr1.to_dict()
    assert candidate.to_dict()["world_package"] == {
        "package_id": candidate.world_package_id,
        "content_sha256": PACKAGE_SHA256,
    }


def test_external_candidate_scenario_uses_a_contained_bundle_package(
    tmp_path: Path,
) -> None:
    bundle = tmp_path / "scenario-bundle"
    bundle.mkdir()
    shutil.copytree(PACKAGE_FIXTURE, bundle / "world-package")
    document = _candidate_scenario_document()
    document["world_package"] = "world-package"
    scenario_path = bundle / "scenario.json"
    scenario_path.write_text(json.dumps(document), encoding="utf-8")

    assert load_scenario(scenario_path).digest == CANDIDATE_SHA256

    for unsafe_source in (
        "../world-package",
        "./world-package",
        "dir\\world-package",
        str(PACKAGE_FIXTURE.resolve()),
    ):
        document["world_package"] = unsafe_source
        scenario_path.write_text(json.dumps(document), encoding="utf-8")
        with pytest.raises(ValueError, match="canonical bundle-relative path"):
            load_scenario(scenario_path)


def test_schema_and_cli_expose_the_nonofficial_package_boundary(
    capsys: pytest.CaptureFixture[str],
) -> None:
    schema = json.loads(
        (WORKSPACE / "schemas" / "elba-sr6-historical-world-package.schema.json").read_text(
            encoding="utf-8"
        )
    )
    assert schema["properties"]["schema"]["const"] == WORLD_PACKAGE_SCHEMA
    initial_state_schema = schema["properties"]["initial_state"]["properties"]
    assert initial_state_schema["resource_id"] == {
        "type": ["string", "null"]
    }
    assert initial_state_schema["initial_state_id"]["const"] == (
        "urn:elba:sr1:initial-state:europe-1890-12-31"
    )
    assert initial_state_schema["content_sha256"]["const"] == INITIAL_STATE_SHA256
    runtime_branch = schema["properties"]["initial_state"]["allOf"][0]["then"]
    assert runtime_branch["properties"]["resource_id"]["const"] == (
        "europe-1890-12-31"
    )
    relative_pattern = schema["properties"]["initial_state"]["allOf"][0]["else"][
        "properties"
    ]["relative_path"]["pattern"]
    assert re.fullmatch(relative_pattern, "payload/initial-state.json")
    for unsafe_path in (
        "./initial-state.json",
        "dir/./initial-state.json",
        "dir/",
        "dir//initial-state.json",
        "dir\\initial-state.json",
        "initial-state.json:stream",
    ):
        assert re.fullmatch(relative_pattern, unsafe_path) is None
    assert schema["x-elba-authority"] == {
        "official": False,
        "actual": False,
        "canon": False,
        "publication": False,
    }
    assert main(["world-package", BUILT_IN_WORLD_PACKAGE]) == 0
    output = capsys.readouterr().out
    assert PACKAGE_SHA256 in output
    assert "Actual=false Canon=false Publication=false" in output


def test_world_package_cli_reports_malformed_types_without_traceback(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    malformed = _fixture_document()
    malformed["initial_state"] = []
    path = tmp_path / "malformed.json"
    path.write_text(json.dumps(malformed), encoding="utf-8")

    assert main(["world-package", str(path)]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "initial_state binding must be an object" in captured.err
    assert "Traceback" not in captured.err


@pytest.mark.integration
def test_candidate_run_binds_package_through_scenario_and_generates_world_trace(
    baseline: FrozenBaseline,
    tmp_path: Path,
) -> None:
    scenario = load_scenario("sr1-1891-canon-candidate")
    session = SessionStore(tmp_path, "canon-candidate")
    outcome = SimulationRunner.new(
        baseline,
        session,
        scenario,
        start_date=date(1891, 1, 1),
        end_date=date(1891, 1, 2),
        resolution="daily",
        seed="sr6-candidate",
        quiet=True,
    ).run()

    assert outcome.lifecycle == "COMPLETED"
    assert outcome.state.scenario_sha256 == CANDIDATE_SHA256
    result = json.loads(session.result_path.read_text(encoding="utf-8"))
    assert result["scenario_digest"] == CANDIDATE_SHA256
    bundle = WorldTraceBundle.from_dict(
        json.loads(session.world_trace_path.read_text(encoding="utf-8")),
        baseline=baseline,
    )
    checkpoint_ref = bundle.checkpoint_ref.to_dict()
    assert checkpoint_ref["object_id"] == outcome.checkpoint.checkpoint_id
    assert checkpoint_ref["sha256"] == outcome.checkpoint.checkpoint_sha256
    assert session.observation_package_path.is_file()
    assert len(bundle.traces) == outcome.state.event_count


@pytest.mark.integration
@pytest.mark.reproducibility
def test_candidate_pause_resume_matches_uninterrupted_execution(
    baseline: FrozenBaseline,
    tmp_path: Path,
) -> None:
    scenario = load_scenario("sr1-1891-canon-candidate")

    resumed_session = SessionStore(tmp_path / "resumed", "same-candidate-run")
    resumed_runner = SimulationRunner.new(
        baseline,
        resumed_session,
        scenario,
        start_date=date(1891, 1, 1),
        end_date=date(1891, 1, 3),
        resolution="daily",
        seed="sr6-resume",
        quiet=True,
    )
    assert resumed_runner.run(pause_after=1).lifecycle == "PAUSED"
    resumed = SimulationRunner.resume(baseline, resumed_session, quiet=True).run()

    direct_session = SessionStore(tmp_path / "direct", "same-candidate-run")
    direct = SimulationRunner.new(
        baseline,
        direct_session,
        scenario,
        start_date=date(1891, 1, 1),
        end_date=date(1891, 1, 3),
        resolution="daily",
        seed="sr6-resume",
        quiet=True,
    ).run()

    assert resumed.state.to_dict() == direct.state.to_dict()
    assert resumed_session.events_path.read_bytes() == direct_session.events_path.read_bytes()
    assert resumed_session.rng_trace_path.read_bytes() == direct_session.rng_trace_path.read_bytes()
    assert resumed_session.evolution_path.read_bytes() == direct_session.evolution_path.read_bytes()
    resumed_bundle = WorldTraceBundle.from_dict(
        json.loads(resumed_session.world_trace_path.read_text(encoding="utf-8")),
        baseline=baseline,
    )
    direct_bundle = WorldTraceBundle.from_dict(
        json.loads(direct_session.world_trace_path.read_text(encoding="utf-8")),
        baseline=baseline,
    )
    assert [item.emitted_content.to_dict() for item in resumed_bundle.traces] == [
        item.emitted_content.to_dict() for item in direct_bundle.traces
    ]
    assert resumed_session.observation_package_path.is_file()
    assert direct_session.observation_package_path.is_file()
