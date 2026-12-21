"""Executable acceptance tests for the complete V3 contract catalog."""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest

from generate_schema_models import (
    CATALOG_TARGET,
    COMPATIBILITY_TARGET,
    CONTRACT_ROOT,
    DOTNET_TARGET,
    EVIDENCE_TARGET,
    PYTHON_TARGET,
    Catalog,
    canonical_bytes,
    expected_outputs,
    fixture_name,
    load_json,
    schema_paths,
    sha256_bytes,
)


EXPECTED_QUERY_SURFACE = {
    "IProjectStatusAggregator": {"GetSnapshot", "RefreshSnapshot", "GetLaneEvidence"},
    "IComponentIdentityService": {"ListComponents", "GetComponent", "VerifyRuntimeIdentity", "GetProtocolCompatibility"},
    "IHwsReadService": {"GetExecutionAdmission", "ListRunPackages", "ListRuns", "GetRun", "GetTranche", "GetCheckpointLineage"},
    "IWorldReadService": {"GetWorld", "QueryRegions", "QueryCoverage", "GetResolutionHistory", "GetResidualBoundary"},
    "IEntityReadService": {"QueryEntities", "GetEntity", "GetLifecycle", "GetLineage", "GetAgencyEpisodes", "GetPoliticalFacets", "GetRelationships"},
    "ITimelineCausalReadService": {"QueryTimeline", "GetEvent", "GetProcess", "QueryCausalEdges", "TraceCause", "TraceEffect", "GetExecutionOrder"},
    "IBranchReadService": {"ListBranches", "GetBranch", "CompareBranches", "GetUncertainty"},
    "IProposalQueryService": {"QueryProposals", "GetProposal", "GetProposalHistory"},
    "IEhsQueryService": {
        "QueryCharters", "QueryQuestions", "QueryActivityPlans", "QuerySources", "QueryAccessEvents", "QueryObservations",
        "QueryEvidenceItems", "QueryCitations", "QueryHypotheses", "QueryClaims", "QueryClaimEvidenceLinks", "QueryExplanations",
        "QueryCounterfactualComparisons", "QueryAgentRuns", "QueryReviewSubmissions", "QueryIndependenceAssessments",
        "QueryReviewAssignments", "QueryReviewReports", "QueryAdjudications", "QuerySyntheses", "QueryRevisions", "QueryProducts",
        "QueryRevisionImpacts", "QueryHarmRepresentations",
    },
    "IGovernanceReadService": {"QueryAuthorities", "GetCapabilityDecision", "QueryAssignments", "QueryDecisionLineage", "GetUnassignedDocket"},
    "IQualificationReadService": {"QueryQualifications", "GetQualification", "GetProfile", "GetSubjectDrift"},
    "IProvenanceGraphService": {
        "GetArtifact", "ResolveRef", "GetForwardGraph", "GetReverseGraph", "TraceSourceToProduct", "GetGraphExportPayload",
        "VerifyArtifact", "VerifyDependencyClosure", "VerifyCanonBinding",
    },
}

EXPECTED_COMMAND_TYPES = set(
    """
    status_evidence.export
    world_execution.preflight
    world_execution.start
    world_execution.cancel_safe_boundary
    legacy_run_package.validate
    legacy_tranche_package.validate
    legacy_hws_run.request
    legacy_tranche.request
    legacy_hws_stop_safe_boundary.request
    review_bundle.export
    branch_comparison.export
    canon_delivery.validate
    canon_delivery.commit
    resolution_proposal.create
    resolution_proposal.revise
    entity_change_proposal.create
    entity_change_proposal.revise
    observation.create
    observation.revise
    evidence_admission.validate
    evidence_admission.commit
    research_charter.create_draft
    research_charter.revise
    research_question.create_draft
    research_question.revise
    research_question.decompose
    research_question.transition
    activity_plan.create_draft
    activity_plan.revise
    activity_plan.validate
    agent_activity.submit
    citation.create_draft
    citation.revise
    citation.validate_binding
    hypothesis.create_draft
    hypothesis.revise
    claim.create_draft
    claim.revise
    claim_evidence_link.create
    claim_evidence_link.revise
    causal_explanation.create_draft
    causal_explanation.revise
    counterfactual_comparison.create_draft
    counterfactual_comparison.revise
    review_submission.seal
    review_submission.reseal_after_revision
    independence_assessment.request
    review_assignment.evaluate
    review_assignment.commit
    review_report.submit
    adjudication.record
    synthesis.create_draft
    synthesis.revise
    revision.create_draft
    revision.validate
    dependency_impact.preview
    dependency_impact.record
    product.create_revision
    product.request_publication
    product.publish
    product.suspend
    branch_proposal.create
    branch_proposal.revise
    governance_package.validate
    governance_package.commit
    authority_evidence.export
    provenance_graph.export
    audit_bundle.export
    diagnostics_bundle.export
    """.split()
)


@pytest.mark.contract
def test_all_117_schemas_are_draft_2020_12_and_have_paired_fixtures() -> None:
    catalog = Catalog.load()
    assert len(catalog.schemas) == 117
    assert len(schema_paths()) == 117
    for schema_id, schema in catalog.schemas.items():
        path = catalog.paths[schema_id]
        assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
        assert schema["x-elba-schema-version"]
        assert schema["x-elba-compatibility"]["policy"]
        assert schema["x-elba-deprecation"]["deprecated"] is False
        assert schema["x-elba-canonicalization"] == {
            "profile": "RFC8785",
            "content-digest": "SHA-256",
        }
        assert schema["additionalProperties"] is False
        assert len(schema["required"]) > 1
        assert not any(node == {} for node in schema["properties"].values())
        for required_name in schema["required"]:
            property_schema = schema["properties"][required_name]
            assert any(
                keyword in property_schema
                for keyword in ("type", "$ref", "oneOf", "anyOf", "allOf", "const", "enum")
            ), (path, required_name)
        for property_name, property_schema in schema["properties"].items():
            if property_name == "status" or property_name.endswith("_status") or property_name == "staleness":
                assert "enum" in property_schema, (path, property_name)
        for kind in ("valid", "invalid"):
            assert (CONTRACT_ROOT / "fixtures" / kind / fixture_name(path)).is_file()


@pytest.mark.contract
def test_every_valid_fixture_passes_and_every_invalid_fixture_fails() -> None:
    catalog = Catalog.load()
    for schema_id, schema in catalog.schemas.items():
        path = catalog.paths[schema_id]
        valid = load_json(CONTRACT_ROOT / "fixtures/valid" / fixture_name(path))
        invalid = load_json(CONTRACT_ROOT / "fixtures/invalid" / fixture_name(path))
        assert catalog.validate(valid, schema, root=schema) == [], path
        assert catalog.validate(invalid, schema, root=schema), path


@pytest.mark.contract
def test_generated_models_and_evidence_are_exactly_current() -> None:
    outputs, evidence = expected_outputs()
    assert evidence["schema_count"] == 117
    for path, expected in outputs.items():
        assert path.is_file(), path
        assert path.read_text(encoding="utf-8") == expected, path
    catalog = load_json(CATALOG_TARGET)
    compatibility = load_json(COMPATIBILITY_TARGET)
    recorded = load_json(EVIDENCE_TARGET)
    assert catalog["catalog_sha256"] == recorded["catalog_sha256"]
    assert compatibility["catalog_sha256"] == recorded["catalog_sha256"]


@pytest.mark.contract
def test_python_and_dotnet_models_bind_same_catalog_and_canonical_fixture() -> None:
    recorded = load_json(EVIDENCE_TARGET)
    python_text = PYTHON_TARGET.read_text(encoding="utf-8")
    dotnet_text = DOTNET_TARGET.read_text(encoding="utf-8")
    expected_hash = recorded["catalog_sha256"]
    assert f'SCHEMA_CATALOG_SHA256 = "{expected_hash}"' in python_text
    assert f'public const string Sha256 = "{expected_hash}";' in dotnet_text

    spec = importlib.util.spec_from_file_location("generated_contracts", PYTHON_TARGET)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    assert len(module.CONTRACT_TYPES) == 117
    fixture = load_json(CONTRACT_ROOT / "fixtures/valid/world__world-state.json")
    expected_fixture_hash = sha256_bytes(canonical_bytes(fixture))
    assert recorded["valid_fixture_canonical_hashes"]["world__world-state.json"] == expected_fixture_hash


@pytest.mark.contract
def test_protocol_route_catalog_is_complete_unique_and_deterministic() -> None:
    routes = load_json(CONTRACT_ROOT / "protocol/route-catalog.json")
    records = routes["routes"]
    queries = [item for item in records if item["kind"] == "QUERY"]
    commands = [item for item in records if item["kind"] == "COMMAND"]
    assert routes["query_count"] == len(queries) == 81
    assert routes["command_count"] == len(commands) == 69
    assert len({item["route_id"] for item in records}) == 150
    assert len({item["path"] for item in records}) == 150
    for route in queries:
        assert route["method"] == "GET"
        assert route["path"].startswith("/api/v3/query/")
        assert route["authority_effect"] == "NONE"
    for route in commands:
        assert route["method"] == "POST"
        assert route["path"] == f"/api/v3/commands/{route['command_type']}"
        assert route["authority_effect"] == "ROUTING_ONLY"


@pytest.mark.contract
def test_route_catalog_matches_exact_gui_query_and_command_surface() -> None:
    document = load_json(CONTRACT_ROOT / "protocol/route-catalog.json")
    queries = [item for item in document["routes"] if item["kind"] == "QUERY"]
    commands = [item for item in document["routes"] if item["kind"] == "COMMAND"]
    actual_queries = {(item["interface"], item["operation"]) for item in queries}
    expected_queries = {
        (interface, operation)
        for interface, operations in EXPECTED_QUERY_SURFACE.items()
        for operation in operations
    }
    assert len(expected_queries) == 81
    assert actual_queries == expected_queries
    assert {item["command_type"] for item in commands} == EXPECTED_COMMAND_TYPES
    assert len(EXPECTED_COMMAND_TYPES) == 69

    safety_services = {
        "IAuthorizationEvaluator", "IIndependenceEvaluator", "IWriteBoundaryPolicy", "IIntegrityVerifier",
        "IStalenessEvaluator", "IAuditReceiptService", "INavigationService", "IDialogService",
    }
    assert not ({item["interface"] for item in queries} & safety_services)


@pytest.mark.contract
def test_error_catalog_codes_are_stable_and_nonduplicated() -> None:
    catalog = load_json(CONTRACT_ROOT / "protocol/error-code-catalog.json")
    entries = catalog["errors"]
    assert catalog["policy"] == {
        "authority": "SHARED_CONTRACT_ONLY",
        "bijection_required": True,
        "private_gui_or_control_strings_authoritative": False,
        "unknown_values_fail_closed": True,
        "controlling_sections": [
            "ELBA_WORLD_V3_FINAL_ENGINEERING_SPECIFICATION_v1.0.md#20.3",
            "ELBA_WORLD_V3_GUI_AND_CONTROL_CENTER_SPECIFICATION_v1.0.md#15.2",
        ],
    }
    assert catalog["entry_count"] == len(entries) == 113
    assert entries == sorted(entries, key=lambda item: item["code"])
    codes = [entry["code"] for entry in entries]
    reasons = [entry["reason_key"] for entry in entries]
    assert len(codes) == len(set(codes))
    assert len(reasons) == len(set(reasons))
    assert all(re.fullmatch(r"EW-[A-Z0-9]+-[0-9]{3}-[A-Z0-9_]+", code) for code in codes)
    assert all(re.fullmatch(r"[A-Z][A-Z0-9_]+", reason) for reason in reasons)
    for entry in entries:
        _, domain, status, _ = entry["code"].split("-", 3)
        assert entry["domain"] == domain
        assert entry["http_status"] == int(status)
        assert entry["retryable"] == (
            entry["retry_policy"] != "DO_NOT_RETRY_AUTOMATICALLY"
        )
        assert entry["authority_basis"]


@pytest.mark.contract
def test_proposal_family_is_exactly_three_way_sealed_and_store_isolated() -> None:
    schema = load_json(CONTRACT_ROOT / "proposal/proposal-envelope.schema.json")
    discriminated = next(item["oneOf"] for item in schema["allOf"] if "oneOf" in item)
    schema_map = {
        branch["properties"]["proposal_kind"]["const"]: branch["properties"]["payload"]["$ref"]
        for branch in discriminated
    }
    expected_schema_map = {
        "RESOLUTION_CHANGE": "https://schemas.elba.world/v3/proposal/resolution-change-proposal.schema.json",
        "ENTITY_CHANGE": "https://schemas.elba.world/v3/proposal/entity-change-proposal.schema.json",
        "BRANCH_INTERVENTION": "https://schemas.elba.world/v3/proposal/branch-intervention-proposal.schema.json",
    }
    assert schema_map == expected_schema_map
    assert schema["additionalProperties"] is False

    invariants = load_json(CONTRACT_ROOT / "invariant_catalog.json")
    dispatch = invariants["proposal_dispatch_contract"]
    assert {item["proposal_kind"]: item["payload_schema"] for item in dispatch} == expected_schema_map
    assert {item["logical_store"] for item in dispatch} == {
        "PROPOSAL_RESOLUTION_STORE", "PROPOSAL_ENTITY_STORE", "PROPOSAL_BRANCH_STORE"
    }
    assert all(item["runtime_mutation_permitted"] is False for item in dispatch)
    assert {command for item in dispatch for command in item["command_types"]} == {
        "resolution_proposal.create", "resolution_proposal.revise",
        "entity_change_proposal.create", "entity_change_proposal.revise",
        "branch_proposal.create", "branch_proposal.revise",
    }
