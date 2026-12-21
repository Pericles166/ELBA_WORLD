from __future__ import annotations

import hashlib
import json
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any, Iterable, Mapping

import pytest

from elba_simulation_runtime import (
    load_entity_reconciliation,
    load_scenario,
    load_sr7_world_package,
    load_sr7_world_state,
    load_world_package,
)
from elba_simulation_runtime.baseline import FrozenBaseline
from elba_simulation_runtime.cli import main
from elba_simulation_runtime.engine import SimulationRunner
from elba_simulation_runtime.session import SessionStore
from elba_simulation_runtime.sr7_converter import (
    build_entity_reconciliation,
    build_world_state,
    verify_sr7_sources,
)
from elba_simulation_runtime.sr7_package import (
    SR7HistoricalWorldPackage,
    build_sr7_world_package,
)
from elba_simulation_runtime.sr7_world_state import (
    EntityReconciliation,
    SR7WorldState,
    canonical_json_bytes,
    canonical_sha256,
)
from elba_simulation_runtime.world_trace import WorldTraceBundle


WORKSPACE = Path(__file__).resolve().parents[1]
SR7_FIXTURES = WORKSPACE / "tests" / "fixtures" / "sr7"
FULL_WORLD_FIXTURE = SR7_FIXTURES / "full-world-package"

WORLD_STATE_SHA256 = "63cb5488d99c5a1704d88a8692dcb96ef5e274b137a834eeadfa0cca87baabd2"
RECONCILIATION_SHA256 = "20bc50afb679a140373170c7ce51e8d8b44feafeaaf1f7d688a78b8bce607380"
RUNTIME_PROJECTION_SHA256 = "9994dc7752ccd5260014701df96e72c24f09dcad44bc3ad22665d7396bdf472c"
INITIALIZATION_ROOT_SHA256 = "d4bf8f54621188b9f7b4460a6af39ea1f29470b61ce640b5818442b2994cda70"
FULL_WORLD_PACKAGE_SHA256 = "ca7da5a2ec5bb4a2ecd18b9ac35274aacdd4f8cc4ca59a4c7dc06b1223ae2403"
SR7_SCENARIO_SHA256 = "5b83338fd40c25b55083803f6b7cd0a3da7462e4bc32f87b3d785d063cd88034"

SR0_SHA256 = "3ccb6ede1e17b6a09df111598ee2d0b56eed4e2426548419c30ed98105532e4d"
SR1_SHA256 = "cb32ddc262b2b80098abb54192eb10559b61be9b782d8aa1ace3b2fa7c297c8b"
SR6_SCENARIO_SHA256 = "9b66ee5c0314dc8abb7e525375045eb93130b180f51e70a2067077ec3fee348e"
SR6_PACKAGE_SHA256 = "596cab8d0edb8c750e402d215d606eee813c88cff1b076f110a593b6b0a507ac"

CELL_FIELDS = {
    "path",
    "value",
    "source_pointers",
    "transform_id",
    "classification",
    "unknown_status",
}
UNRESOLVED_STATUSES = {"DECLARED_UNKNOWN", "OPEN_EVIDENCE", "PENDING_VALIDATION"}


def _refresh_digest(document: dict[str, Any]) -> None:
    document["digest"] = canonical_sha256(
        {key: value for key, value in document.items() if key != "digest"}
    )


@pytest.fixture(scope="module")
def sr7_artifacts():
    return (
        load_sr7_world_state(),
        load_entity_reconciliation(),
        load_sr7_world_package(),
    )


def _state_cells(document: Mapping[str, Any]) -> Iterable[Mapping[str, Any]]:
    for collection in (
        "countries",
        "actors",
        "institutions",
        "ontology_actors",
        "identities",
    ):
        for record in document[collection]:
            yield from record["fields"]
    for singleton in ("structural_world", "agency", "source_metadata"):
        yield from document[singleton]["fields"]
    yield from document["runtime_projection"]["world"]
    for actor in document["runtime_projection"]["actors"]:
        yield from actor["fields"]


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def test_built_in_artifact_identities_counts_and_explicit_fixture(sr7_artifacts) -> None:
    world, reconciliation, package = sr7_artifacts
    scenario = load_scenario("sr7-1891-full-candidate")

    assert world.digest == WORLD_STATE_SHA256
    assert world.runtime_projection_sha256 == RUNTIME_PROJECTION_SHA256
    assert reconciliation.digest == RECONCILIATION_SHA256
    assert package.digest == FULL_WORLD_PACKAGE_SHA256
    assert package.initialization_root_sha256 == INITIALIZATION_ROOT_SHA256
    assert scenario.digest == SR7_SCENARIO_SHA256

    document = world.document
    assert len(document["countries"]) == 64
    assert len(document["actors"]) == 233
    assert len(document["institutions"]) == 262
    assert len(document["ontology_actors"]) == 68
    assert len(document["identities"]) == 248
    assert len(reconciliation.document["nodes"]) == 873
    assert len(world.runtime_actors) == 64
    assert len(document["runtime_projection"]["excluded_actors"]) == 169

    explicit = load_sr7_world_package(FULL_WORLD_FIXTURE)
    assert explicit.digest == package.digest
    assert explicit.to_dict() == package.to_dict()
    assert explicit.world_state.digest == world.digest
    assert explicit.reconciliation.digest == reconciliation.digest


def test_published_json_schemas_match_the_source_locked_runtime_contract() -> None:
    world_schema = json.loads(
        (WORKSPACE / "schemas" / "elba-sr7-world-state.schema.json").read_text(
            encoding="utf-8"
        )
    )
    reconciliation_schema = json.loads(
        (
            WORKSPACE
            / "schemas"
            / "elba-sr7-entity-reconciliation.schema.json"
        ).read_text(encoding="utf-8")
    )
    package_schema = json.loads(
        (WORKSPACE / "schemas" / "elba-sr7-full-world-package.schema.json").read_text(
            encoding="utf-8"
        )
    )

    assert world_schema["properties"]["source_assets"]["minItems"] == 34
    assert world_schema["properties"]["source_assets"]["maxItems"] == 34
    assert world_schema["properties"]["actors"]["minItems"] == 233
    assert world_schema["$defs"]["actorRecord"]["properties"]["opaque_subtrees"][
        "minItems"
    ] == 2
    assert len(
        world_schema["$defs"]["fieldCell"]["properties"]["transform_id"]["enum"]
    ) == 13

    link_schema = reconciliation_schema["$defs"]["link"]
    assert reconciliation_schema["properties"]["links"]["minItems"] == 854
    assert reconciliation_schema["properties"]["links"]["maxItems"] == 854
    assert set(link_schema["properties"]["relation"]["enum"]) == {
        "ADMINISTRATIVE_HOST_ONLY",
        "BYTE_EXACT_INSTITUTION_ID_CORRESPONDENCE",
        "BYTE_EXACT_RUNTIME_ONTOLOGY_INSTITUTION_CORRESPONDENCE",
        "COMPOSITE_PROCEDURE_AGENT_FOR",
        "EXPLICIT_BOUNDARY_TO_ONTOLOGY_ID_CORRESPONDENCE",
        "EXPLICIT_IDENTITY_MAPPING",
        "MATERIALIZES_AS_STRUCTURAL_COUNTRY",
        "NOT_SAME_AS",
        "PROHIBITED_TEMPLATE_FOR",
        "RUNTIME_ACTOR_USES_INSTITUTION",
        "RUNTIME_AGENT_OF_COUNTRY",
        "SUPERSEDES_REFERENCE",
    }
    assert "allOf" in reconciliation_schema["$defs"]["node"]
    assert "allOf" not in reconciliation_schema["$defs"]["sourcePointer"]

    assert package_schema["properties"]["digest"]["const"] == FULL_WORLD_PACKAGE_SHA256
    assert (
        package_schema["properties"]["initialization_root_sha256"]["const"]
        == INITIALIZATION_ROOT_SHA256
    )


def test_every_materialized_state_cell_is_provenanced_and_unknown_explicit(
    sr7_artifacts,
) -> None:
    world, _, _ = sr7_artifacts
    cells = list(_state_cells(world.document))

    assert world.document["coverage"]["source_leaf_cells_mapped"] == 43_087
    assert len(cells) == 44_440
    for cell in cells:
        assert set(cell) == CELL_FIELDS
        assert isinstance(cell["path"], str) and cell["path"].startswith("/")
        assert cell["source_pointers"]
        assert all(
            set(pointer) == {"source_id", "json_pointer"}
            for pointer in cell["source_pointers"]
        )
        assert cell["transform_id"]
        assert cell["classification"]
        assert cell["unknown_status"]
        if cell["unknown_status"] in UNRESOLVED_STATUSES:
            value = cell["value"]
            assert not (
                isinstance(value, (int, float))
                and not isinstance(value, bool)
                and value == 0
            ), "an unresolved source value was silently converted to numeric zero"

    statuses = Counter(cell["unknown_status"] for cell in cells)
    assert statuses["DECLARED_UNKNOWN"] == 64
    assert statuses["OPEN_EVIDENCE"] > 0
    assert statuses["PENDING_VALIDATION"] > 0
    assert statuses["INITIALIZATION_SENTINEL_NOT_OBSERVATION"] == 128

    opaque = [
        subtree
        for actor in world.document["actors"]
        for subtree in actor["opaque_subtrees"]
    ]
    assert len(opaque) == 466
    assert all(
        subtree["unknown_status"] == "RETAINED_BY_HASH_NOT_EXECUTED"
        and len(subtree["content_sha256"]) == 64
        and set(subtree["source_pointer"]) == {"source_id", "json_pointer"}
        for subtree in opaque
    )


def test_reconciliation_forbids_silent_merge_drop_and_closes_actor_partition(
    sr7_artifacts,
) -> None:
    world, reconciliation, _ = sr7_artifacts
    registry = reconciliation.document
    node_counts = Counter(node["namespace"] for node in registry["nodes"])
    assert node_counts == {
        "CANON_ACTOR": 22,
        "ONTOLOGY_ACTOR": 68,
        "RUNTIME_COUNTRY": 64,
        "RUNTIME_ACTOR": 233,
        "IDENTITY": 248,
        "ONTOLOGY_INSTITUTION": 45,
        "RUNTIME_INSTITUTION": 193,
    }

    node_ids = {node["node_id"] for node in registry["nodes"]}
    assert {item["node_id"] for item in registry["dispositions"]} == node_ids
    assert len(registry["dispositions"]) == len(node_ids) == 873
    assert not registry["unresolved"]
    assert "NO_SILENT_ENTITY_MERGE" in registry["invariants"]
    assert "NO_SILENT_ENTITY_DROP" in registry["invariants"]
    assert "NO_UNKNOWN_TO_ZERO" in registry["invariants"]
    assert all(link["relation"] != "MERGE" for link in registry["links"])
    assert Counter(link["relation"] for link in registry["links"]) == {
        "ADMINISTRATIVE_HOST_ONLY": 2,
        "BYTE_EXACT_INSTITUTION_ID_CORRESPONDENCE": 22,
        "BYTE_EXACT_RUNTIME_ONTOLOGY_INSTITUTION_CORRESPONDENCE": 9,
        "COMPOSITE_PROCEDURE_AGENT_FOR": 38,
        "EXPLICIT_BOUNDARY_TO_ONTOLOGY_ID_CORRESPONDENCE": 22,
        "EXPLICIT_IDENTITY_MAPPING": 68,
        "MATERIALIZES_AS_STRUCTURAL_COUNTRY": 64,
        "NOT_SAME_AS": 128,
        "PROHIBITED_TEMPLATE_FOR": 34,
        "RUNTIME_ACTOR_USES_INSTITUTION": 233,
        "RUNTIME_AGENT_OF_COUNTRY": 233,
        "SUPERSEDES_REFERENCE": 1,
    }

    institution_layers = Counter(
        record["layer"] for record in world.document["institutions"]
    )
    assert institution_layers == {
        "ONTOLOGY_INSTITUTION_REGISTRY": 45,
        "IDENTITY_INSTITUTION_REGISTRY": 24,
        "DAY0_AGENCY_INSTITUTION": 193,
    }
    represented = {record["record_id"] for record in world.document["actors"]}
    executable = set(world.runtime_actors)
    excluded = {
        item["actor_id"]
        for item in world.document["runtime_projection"]["excluded_actors"]
    }
    assert executable.isdisjoint(excluded)
    assert executable | excluded == represented
    assert all(actor_id.endswith("::government") for actor_id in executable)


def test_digest_and_authority_tampering_fail_closed(sr7_artifacts) -> None:
    world, reconciliation, package = sr7_artifacts

    changed_state = world.to_dict()
    changed_state["countries"][0]["fields"][0]["value"] = 0.5
    with pytest.raises(ValueError, match="world-state digest"):
        SR7WorldState.from_mapping(changed_state)

    elevated_reconciliation = reconciliation.to_dict()
    elevated_reconciliation["authority"]["canon"] = True
    with pytest.raises(ValueError, match="cannot grant canon authority"):
        EntityReconciliation.from_mapping(elevated_reconciliation)

    elevated_package = package.to_dict()
    elevated_package["authority"]["actual"] = True
    with pytest.raises(ValueError, match="cannot grant actual authority"):
        SR7HistoricalWorldPackage.from_mapping(
            elevated_package,
            world_state=world,
            reconciliation=reconciliation,
        )


def test_source_locked_validators_reject_rehashed_semantic_substitution(
    sr7_artifacts,
) -> None:
    world, reconciliation, _ = sr7_artifacts

    relabeled_unknown = world.to_dict()
    unknown_cell = next(
        cell
        for cell in _state_cells(relabeled_unknown)
        if cell["unknown_status"] == "OPEN_EVIDENCE"
    )
    unknown_cell["unknown_status"] = "KNOWN_MODEL_VALUE"
    _refresh_digest(relabeled_unknown)
    with pytest.raises(ValueError, match="declared evidence token"):
        SR7WorldState.from_mapping(relabeled_unknown)

    missing_domain = world.to_dict()
    first_country = missing_domain["countries"][0]
    first_country["fields"] = [
        cell
        for cell in first_country["fields"]
        if not cell["path"].startswith("/trade/")
    ]
    missing_domain["coverage"]["source_leaf_cells_mapped"] -= 1
    _refresh_digest(missing_domain)
    with pytest.raises(ValueError, match="all 18 domains"):
        SR7WorldState.from_mapping(missing_domain)

    substituted_source = world.to_dict()
    substituted_source["source_assets"][0]["artifact_sha256"] = "0" * 64
    _refresh_digest(substituted_source)
    with pytest.raises(ValueError, match="audited SR-7 source manifest"):
        SR7WorldState.from_mapping(substituted_source)

    redirected_projection = world.to_dict()
    projection = redirected_projection["runtime_projection"]
    projection["world"][0]["source_pointers"][0]["json_pointer"] = (
        "/structural/countries/ALB/economy/real_gdp"
    )
    _refresh_digest(projection)
    _refresh_digest(redirected_projection)
    with pytest.raises(ValueError, match="source-locked SR-7 conversion"):
        SR7WorldState.from_mapping(redirected_projection)

    forged_opaque = world.to_dict()
    actor = forged_opaque["actors"][0]
    subtree = actor["opaque_subtrees"][0]
    subtree["content_sha256"] = "0" * 64
    binding = next(cell for cell in actor["fields"] if cell["path"] == subtree["path"])
    binding["value"]["content_sha256"] = "0" * 64
    _refresh_digest(forged_opaque)
    with pytest.raises(ValueError, match="opaque subtree bindings"):
        SR7WorldState.from_mapping(forged_opaque)

    redirected_relation = reconciliation.to_dict()
    relation = next(
        link
        for link in redirected_relation["links"]
        if link["relation"] == "RUNTIME_AGENT_OF_COUNTRY"
    )
    replacement = next(
        node["node_id"]
        for node in redirected_relation["nodes"]
        if node["namespace"] == "RUNTIME_COUNTRY"
        and node["node_id"] != relation["to_node"]
    )
    relation["to_node"] = replacement
    _refresh_digest(redirected_relation)
    with pytest.raises(ValueError, match="relation endpoints"):
        EntityReconciliation.from_mapping(redirected_relation)


def test_sr0_sr1_and_sr6_identities_remain_unchanged() -> None:
    assert load_scenario("sr0-1891").digest == SR0_SHA256
    assert load_scenario("sr1-1891").digest == SR1_SHA256
    assert (
        load_scenario("sr1-1891-canon-candidate").digest
        == SR6_SCENARIO_SHA256
    )
    assert load_world_package().digest == SR6_PACKAGE_SHA256


def test_full_world_cli_reports_identity_coverage_and_nonauthority(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main(["full-world", str(FULL_WORLD_FIXTURE)]) == 0
    output = capsys.readouterr().out
    assert FULL_WORLD_PACKAGE_SHA256 in output
    assert INITIALIZATION_ROOT_SHA256 in output
    assert "64/64 countries" in output
    assert "233/233 actors represented" in output
    assert "64/233 actors executable" in output
    assert "Actual=false Canon=false Publication=false" in output


@pytest.mark.integration
def test_full_world_scenario_runs_one_tick_and_generates_world_trace(
    baseline: FrozenBaseline,
    tmp_path: Path,
) -> None:
    scenario = load_scenario("sr7-1891-full-candidate")
    session = SessionStore(tmp_path, "sr7-one-tick")
    outcome = SimulationRunner.new(
        baseline,
        session,
        scenario,
        start_date=date(1891, 1, 1),
        end_date=date(1891, 1, 1),
        resolution="daily",
        seed="sr7-one-tick",
        quiet=True,
    ).run()

    assert outcome.lifecycle == "COMPLETED"
    assert outcome.state.tick == outcome.state.total_ticks == 1
    assert outcome.state.scenario_sha256 == SR7_SCENARIO_SHA256
    assert (
        outcome.checkpoint.operator_state["initial_state_sha256"]
        == INITIALIZATION_ROOT_SHA256
    )
    bundle = WorldTraceBundle.from_dict(
        json.loads(session.world_trace_path.read_text(encoding="utf-8")),
        baseline=baseline,
    )
    assert bundle.status == "COMMITTED"
    assert bundle.official is False
    assert len(bundle.traces) == outcome.state.event_count
    assert session.observation_package_path.is_file()


@pytest.mark.integration
@pytest.mark.reproducibility
def test_converter_is_deterministic_matches_builtins_and_preserves_sources(
    sr7_artifacts,
) -> None:
    elba_root = Path("D:/ELBA_WORLD")
    fixture = json.loads(
        (SR7_FIXTURES / "source-hashes.json").read_text(encoding="utf-8")
    )
    protected = [
        (elba_root / item["path"], item["sha256"])
        for item in fixture["files"]
    ]
    if not all(path.is_file() for path, _ in protected):
        pytest.skip("allowlisted ELBA source tree is not available")
    before = {path: _sha256_file(path) for path, _ in protected}
    assert all(before[path] == expected for path, expected in protected)

    bundle = verify_sr7_sources(elba_root)
    reconciliation_a = build_entity_reconciliation(bundle)
    world_a = build_world_state(bundle, reconciliation_a)
    reconciliation_b = build_entity_reconciliation(bundle)
    world_b = build_world_state(bundle, reconciliation_b)
    assert canonical_json_bytes(reconciliation_a) == canonical_json_bytes(
        reconciliation_b
    )
    assert canonical_json_bytes(world_a) == canonical_json_bytes(world_b)

    built_in_world, built_in_reconciliation, built_in_package = sr7_artifacts
    assert world_a["digest"] == built_in_world.digest
    assert reconciliation_a["digest"] == built_in_reconciliation.digest
    converted_world = SR7WorldState.from_mapping(world_a)
    converted_reconciliation = EntityReconciliation.from_mapping(reconciliation_a)
    generated_package = build_sr7_world_package(
        converted_world, converted_reconciliation
    )
    assert generated_package == built_in_package.to_dict()

    after = {path: _sha256_file(path) for path, _ in protected}
    assert after == before
