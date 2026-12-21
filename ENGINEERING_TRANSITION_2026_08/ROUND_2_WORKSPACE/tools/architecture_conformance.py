"""Generate deterministic WP18 architecture and qualification-candidate evidence.

This runner is deliberately nonauthoritative.  It verifies the accepted WP tag
chain, executes every mapped implementation test, binds implementation/test/
evidence bytes, and emits candidate-only qualification packages.  It cannot
grant qualification, activation, official execution, Canon, or publication.
"""

from __future__ import annotations

import argparse
import ast
from datetime import datetime, timezone
from functools import lru_cache
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence


ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = ROOT / "src" / "python"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from elba_world_runtime.canonical_json import canonical_sha256  # noqa: E402
from workspace_guard import PROJECT_ROOT  # noqa: E402


ROUND1 = PROJECT_ROOT / "ENGINEERING_TRANSITION_2026_08" / "ROUND_1"
SPEC = ROUND1 / "ELBA_WORLD_V3_FINAL_ENGINEERING_SPECIFICATION_v1.0.md"
BLUEPRINT = ROUND1 / "ELBA_WORLD_V3_ROUND2_IMPLEMENTATION_BLUEPRINT_v1.0.md"
AUTHORITATIVE_SOURCE_HASHES: Mapping[Path, str] = {
    SPEC: "1b487e6e2d1279592c4ed24544af03c6a817e7356822eaad896592d0eb636d9f",
    BLUEPRINT: "b25a09749d3f2d04b34e4df00248eb4c421e2906ebf2ade8a2477c1064d920c3",
}
SCHEMA_VERSION = "1.0.0"
RELEASE_ACCEPTANCE_GATE = "BLOCKED_EXTERNAL_SIGNING_IDENTITY_AND_TOOL_REQUIRED"

WP03_TAG = "round2/wp03-legacy-preflight-complete"
WP03_COMMIT = "d23b27f96cfe1508cc4b6791eb6cfc3cb8fea22a"
WP03_TAG_OBJECT = "58372793765318d9ca0363aeadcb73e6d0bbc85d"
WP15_TAG = "round2/wp15-control-plane-complete"
WP15_COMMIT = "0e76b39ad6f93a1f51bd203f3d79816c02898247"
WP15_1_TAG = "round2/wp15-control-plane-integration-hardened"
WP15_1_COMMIT = "acbc07e266adbb62281e6748fe21aa84b0451c0c"
WP15_1_TAG_OBJECT = "6d327d65b4eda52bc60c10f318c86f0f36ac3c36"
WP16_TAG = "round2/wp16-control-center-complete"
WP16_ACCEPTANCE_COMMIT = "2034a071cbd9b998ce03f9799754a8542317f293"
WP16_SOURCE_COMMIT = "a8b4ee27ad498fbfe813e0d83fc8b0a952642802"
WP16_SOURCE_TREE = "54d2cfd50078ea554507441e55860834e44677fb"
WP16_TAG_OBJECT = "6a9d788efaa2c6cf80d3df78c7635a636e7d67bd"

EXACT_HISTORICAL_TAG_OBJECTS: Mapping[str, str] = {
    WP03_TAG: WP03_TAG_OBJECT,
    WP15_1_TAG: WP15_1_TAG_OBJECT,
    WP16_TAG: WP16_TAG_OBJECT,
}

RELEVANT_SOURCE_PATHS: tuple[str, ...] = (
    ".editorconfig",
    ".gitattributes",
    ".gitignore",
    "contracts",
    "migrations",
    "packaging",
    "src",
    "tests",
    "tools",
    "Directory.Build.props",
    "Directory.Packages.props",
    "global.json",
    "pyproject.toml",
    "README.md",
    "uv.lock",
    "WORKSPACE_POLICY.md",
)

CONFORMANCE_PATH = "evidence/conformance/architecture-conformance-index.json"
SUBJECT_MANIFEST_PATH = "evidence/qualification-candidates/qualification-subject-manifest.json"
QUALIFICATION_INDEX_PATH = "evidence/qualification-candidates/qualification-candidate-index.json"
INVALIDATION_GRAPH_PATH = "evidence/qualification-candidates/qualification-invalidation-graph.json"
REPRODUCIBILITY_PATH = "evidence/reproducibility/wp18-conformance-reproducibility.json"
WP18_EVIDENCE_REQUIRED_FIXED_PATHS: frozenset[str] = frozenset({
    CONFORMANCE_PATH,
    SUBJECT_MANIFEST_PATH,
    QUALIFICATION_INDEX_PATH,
    INVALIDATION_GRAPH_PATH,
    REPRODUCIBILITY_PATH,
    "evidence/tests/nonofficial-e2e-summary.json",
})

WP19_RELEASE_OUTPUT_PATHS: Mapping[str, str] = {
    "activation_gate_matrix": "evidence/release/ELBA_WORLD_V3_ACTIVATION_GATE_MATRIX.json",
    "clean_build_receipt": "evidence/release/ELBA_WORLD_V3_CLEAN_BUILD_RECEIPT.json",
    "release_candidate_manifest": "evidence/release/ELBA_WORLD_V3_RELEASE_CANDIDATE_MANIFEST.json",
    "rollback_rehearsal": "evidence/release/ELBA_WORLD_V3_ROLLBACK_REHEARSAL.json",
    "sbom": "evidence/release/ELBA_WORLD_V3_SBOM.spdx.json",
}

WP19_MODEL_SURFACE: tuple[str, ...] = (
    "contracts/v3/schema_catalog.json",
    "src/python/elba_world_runtime/resources/global_world_v1",
    "src/dotnet/ElbaWorld.ControlCenter/src/ElbaWorld.ControlCenter/Models",
)

WP19_CONFIGURATION_SURFACE: tuple[str, ...] = (
    "WORKSPACE_POLICY.md",
    "pyproject.toml",
    "global.json",
    "Directory.Build.props",
    "Directory.Packages.props",
)

WP19_MIGRATION_SURFACE: tuple[str, ...] = (
    "migrations",
    "tools/generate_legacy_preflight_evidence.py",
    "tools/migrate_ehs_v1_to_v3.py",
    "tools/migrate_europe1890_hws35_to_v3.py",
)

EHS_WORKFLOW_EVIDENCE_PATHS: tuple[str, ...] = (
    "evidence/conformance/ehs-workflow.json",
    "evidence/conformance/ehs-reviewer-independence-matrix.json",
    "evidence/conformance/ehs-agent-provenance-sample.json",
    "evidence/conformance/ehs-dependency-propagation-graph.json",
)

CONTROL_PLANE_EVIDENCE_PATHS: tuple[str, ...] = (
    "evidence/conformance/control-plane-authority.json",
    "evidence/conformance/successor-tranche-admission.json",
    "evidence/conformance/legacy-tranche-hash-projection.json",
    "evidence/conformance/control-command-permission-matrix.json",
    "evidence/conformance/control-rejection-receipts.json",
)

WP16_CONTROL_CENTER_EVIDENCE_PATHS: tuple[str, ...] = (
    "evidence/builds/control-center-build.json",
    "evidence/builds/control-center-gui-protocol-conformance.json",
    "evidence/builds/control-center-install-rehearsal.json",
    "evidence/builds/control-center-principal-view-captures.json",
    "evidence/builds/control-center-ui-test-summary.json",
    "evidence/builds/control-center-wp16-evidence-manifest.json",
)

WP15_CONTROL_EVIDENCE_SCHEMAS: Mapping[str, str] = {
    "evidence/conformance/control-plane-authority.json": "ELBA-V3-WP15-CONTROL-PLANE-AUTHORITY-EVIDENCE-1",
    "evidence/conformance/successor-tranche-admission.json": "ELBA-V3-WP15-SUCCESSOR-TRANCHE-ADMISSION-EVIDENCE-1",
    "evidence/conformance/legacy-tranche-hash-projection.json": "ELBA-V3-WP15-LEGACY-TRANCHE-HASH-PROJECTION-1",
    "evidence/conformance/control-command-permission-matrix.json": "ELBA-V3-WP15-CONTROL-COMMAND-PERMISSION-MATRIX-1",
    "evidence/conformance/control-rejection-receipts.json": "ELBA-V3-WP15-CONTROL-REJECTION-RECEIPTS-1",
}

CANDIDATE_EXACT_BINDING_DIMENSIONS: tuple[str, ...] = (
    "subject",
    "dependencies",
    "environment",
    "profile",
    "scope",
    "intended_use",
    "criteria",
    "evidence",
    "test_evidence",
    "assessor_and_authority",
    "issuer",
    "assumptions_and_uncertainty",
    "claims",
    "limitations",
    "validity",
    "issuance_and_status",
    "failure_effects",
    "suspension_conditions",
    "revocation_conditions",
    "supersession_conditions",
    "requalification_triggers",
)

UNBOUND_GENERATED_DIRECTORY_NAMES = frozenset({
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    ".vs",
    "__pycache__",
    "bin",
    "node_modules",
    "obj",
    "testresults",
})

COMPLETE_IMPLEMENTATION_ROOTS: tuple[str, ...] = (
    "contracts/v3",
    "src/python",
    "src/dotnet/ElbaWorld.ControlCenter",
    "migrations",
    "packaging/windows",
    "tools",
)

COMPLETE_IMPLEMENTATION_ROOT_FILES: tuple[str, ...] = (
    ".editorconfig",
    ".gitattributes",
    ".gitignore",
    "pyproject.toml",
    "uv.lock",
    "global.json",
    "Directory.Packages.props",
    "Directory.Build.props",
    "README.md",
    "WORKSPACE_POLICY.md",
)


class ConformanceError(RuntimeError):
    """The exact WP18 conformance surface is incomplete or inconsistent."""


def release_boundary_record() -> dict[str, Any]:
    return {
        "a0_activation_gate": "A0_ACTIVATION_AUTHORIZED",
        "a0_activation_status": "NOT_AUTHORIZED_IN_CURRENT_ROUND",
        "activation_authorized": False,
        "deployment_ready": False,
        "external_authority_reconciliation": "EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED",
        "external_signing_identity_status": "NOT_AVAILABLE",
        "external_signing_tool_status": "NOT_AVAILABLE",
        "production_install_authorized": False,
        "production_pointer_switch_authorized": False,
        "release_acceptance": RELEASE_ACCEPTANCE_GATE,
        "signed_build_release_provenance_complete": False,
        "signed_release_candidate_available": False,
        "signing_implementation_status": "IMPLEMENTED",
    }


def release_acceptance_contract() -> dict[str, Any]:
    """Return the nonauthoritative WP18 contract WP19 must verify exactly.

    Implementation completeness and an implemented signing pipeline are not
    authority or evidence that a candidate has actually been signed.  Likewise,
    an isolated rehearsal cannot create A0 activation authority.
    """

    return {
        "activation_requires_exact_a0": True,
        "deployment_ready_requires_signed_release_candidate": True,
        "engineering_completion_is_release_acceptance": False,
        "isolated_rehearsal_is_activation_authority": False,
        "production_install_requires_exact_a0": True,
        "production_pointer_switch_requires_exact_a0": True,
        "signed_build_release_provenance_required": True,
        "signing_pipeline_implementation_is_signed_provenance": False,
    }


@dataclass(frozen=True)
class TestBinding:
    canonical_id: str
    selectors: tuple[str, ...]


@dataclass(frozen=True)
class ArchitectureRecord:
    record_id: str
    normative_surface: str
    implementation_paths: tuple[str, ...]
    test_ids: tuple[str, ...]
    evidence_paths: tuple[str, ...]


@dataclass(frozen=True)
class ScopeDefinition:
    scope_id: str
    family_id: str
    title: str
    intended_use: str
    implementation_paths: tuple[str, ...]
    test_ids: tuple[str, ...]
    evidence_paths: tuple[str, ...]
    claims_permitted: tuple[str, ...]
    claims_excluded: tuple[str, ...]


@dataclass(frozen=True)
class TestRun:
    status: str
    passed: int
    failed: int
    errors: int
    skipped: int
    test_paths: tuple[str, ...]
    command: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "command": self.command,
            "errors": self.errors,
            "failed": self.failed,
            "passed": self.passed,
            "skipped": self.skipped,
            "status": self.status,
            "additional_exact_test_count": len(ADDITIONAL_EXACT_TESTS),
            "mapped_selector_count": len({selector for binding in REQUIRED_TESTS for selector in binding.selectors}),
            "total_exact_selector_count": len({
                selector for binding in TEST_BINDINGS.values() for selector in binding.selectors
            }),
            "required_canonical_test_count": len(REQUIRED_TESTS),
            "supplemental_execution_selector_count": len(SUPPLEMENTAL_EXECUTION_SELECTORS),
            "test_paths": list(self.test_paths),
        }


@dataclass(frozen=True)
class DotnetTestRun:
    status: str
    harnesses_passed: int
    harnesses_failed: int
    assertions_passed: int
    projects: tuple[str, ...]
    completion_markers: tuple[str, ...]
    command: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "assertions_passed": self.assertions_passed,
            "command": self.command,
            "completion_markers": list(self.completion_markers),
            "harnesses_failed": self.harnesses_failed,
            "harnesses_passed": self.harnesses_passed,
            "projects": list(self.projects),
            "status": self.status,
        }


WP_TAG_LEDGER: tuple[tuple[str, str, str], ...] = (
    ("WP00", "round2/wp00-imports-complete", "chore(round2): establish verified imports and build skeleton"),
    ("WP01", "round2/wp01-contracts-complete", "feat(contracts): implement complete V3 contract catalog"),
    ("WP02", "round2/wp02-platform-foundation-complete", "feat(platform): add identity authority provenance and durable stores"),
    ("WP03", "round2/wp03-legacy-preflight-complete", "feat(migration): add hash-bound legacy adapters and migration preflight"),
    ("WP04", "round2/wp04-minimum-world-complete", "feat(world): implement minimum historical world foundation"),
    ("WP05", "round2/wp05-global-presence-complete", "feat(world): implement global causal presence boundaries"),
    ("WP06", "round2/wp06-dynamic-resolution-complete", "feat(world): implement dynamic multi resolution"),
    ("WP07", "round2/wp07-agency-complete", "feat(world): implement evolving historical agency"),
    ("WP08", "round2/wp08-lifecycle-complete", "feat(world): implement entity lifecycle and lineage"),
    ("WP09", "round2/wp09-political-order-complete", "feat(world): implement political order facets and continuity"),
    ("WP10", "round2/wp10-populations-complete", "feat(world): implement populations identities and migration networks"),
    ("WP11", "round2/wp11-causal-runtime-complete", "feat(runtime): implement causal scheduler processes and transactions"),
    ("WP12", "round2/wp12-uncertainty-branches-complete", "feat(runtime): implement uncertainty and branch identities"),
    ("WP13", "round2/wp13-observation-boundary-complete", "feat(runtime): implement source observation evidence boundary"),
    ("WP14", "round2/wp14-ehs-complete", "feat(ehs): implement governed Agent historiography system"),
    ("WP15", "round2/wp15-control-plane-complete", "feat(control): implement authority-safe control plane"),
    ("WP16", "round2/wp16-control-center-complete", "feat(gui): implement complete V3 Control Center"),
    ("WP17", "round2/wp17-integration-accepted", "test(integration): accept complete V3 nonofficial workflow"),
)

DOTNET_HARNESS_LEDGER: tuple[tuple[str, str], ...] = (
    (
        "src/dotnet/ElbaWorld.ControlCenter/tests/ElbaWorld.ControlCenter.UnitTests/ElbaWorld.ControlCenter.UnitTests.csproj",
        "UNIT TEST HARNESS PASSED",
    ),
    (
        "src/dotnet/ElbaWorld.ControlCenter/tests/ElbaWorld.ControlCenter.ContractTests/ElbaWorld.ControlCenter.ContractTests.csproj",
        "CONTRACT TEST HARNESS PASSED",
    ),
    (
        "src/dotnet/ElbaWorld.ControlCenter/tests/ElbaWorld.ControlCenter.AccessibilityTests/ElbaWorld.ControlCenter.AccessibilityTests.csproj",
        "ACCESSIBILITY TEST HARNESS PASSED",
    ),
    (
        "src/dotnet/ElbaWorld.ControlCenter/tests/ElbaWorld.ControlCenter.IntegrationTests/ElbaWorld.ControlCenter.IntegrationTests.csproj",
        "INTEGRATION TEST HARNESS PASSED",
    ),
)


REQUIRED_TESTS: tuple[TestBinding, ...] = (
    TestBinding("test_authority_supersession_resolution", ("tests/python/unit/world/test_authority_supersession_resolution.py::test_authority_supersession_resolution",)),
    TestBinding("test_external_authority_unknown_fail_closed", ("tests/python/unit/world/test_authority_supersession_resolution.py::test_external_authority_unknown_fail_closed",)),
    TestBinding("test_baseline_hash_binding", ("tests/python/conformance/test_required_named_conformance.py::test_baseline_hash_binding",)),
    TestBinding("test_protected_legacy_bytes", (
        "tests/python/migration/test_protected_source_hashes.py::test_every_declared_protected_source_matches_its_expected_identity",
        "tests/python/migration/test_protected_source_hashes.py::test_copy_validation_detects_tamper_and_partial_copy",
    )),
    TestBinding("test_canonical_json_and_signature_vectors", (
        "tests/python/unit/world/test_canonical_json_and_signature_vectors.py::test_rfc8785_numeric_boundaries_and_unicode",
        "tests/python/unit/world/test_canonical_json_and_signature_vectors.py::test_rfc8032_vector_and_tamper_rejection",
    )),
    TestBinding("test_cas_ledger_crash_recovery", ("tests/python/unit/world/test_storage_append_only.py::test_cas_ledger_crash_recovery",)),
    TestBinding("test_world_state_referential_closure", ("tests/python/unit/world/test_world_state_referential_closure.py::test_world_state_referential_closure",)),
    TestBinding("test_unknown_zero_absent_not_observed_semantics", ("tests/python/unit/world/test_unknown_zero_absent_semantics.py::test_unknown_zero_absent_not_observed_semantics",)),
    TestBinding("test_temporal_and_transaction_interval_conflicts", ("tests/python/conformance/test_required_named_conformance.py::test_temporal_and_transaction_interval_conflicts",)),
    TestBinding("test_entity_lifecycle_atomicity", ("tests/python/unit/world/test_entity_lifecycle_atomicity.py::test_entity_lifecycle_atomicity",)),
    TestBinding("test_lineage_and_inheritance_balance", ("tests/python/unit/world/test_lineage_and_inheritance_balance.py::test_lineage_and_inheritance_balance",)),
    TestBinding("test_office_succession_actor_rebinding", ("tests/python/unit/world/test_office_succession_actor_rebinding.py::test_office_succession_actor_rebinding",)),
    TestBinding("test_political_transition_cross_facet_consistency", (
        "tests/python/unit/world/test_political_transition_cross_facet_consistency.py::test_government_replacement_without_state_dissolution",
        "tests/python/unit/world/test_political_transition_cross_facet_consistency.py::test_government_cannot_collapse_missing_polity",
    )),
    TestBinding("test_actor_memory_affects_decision", ("tests/python/unit/world/test_actor_memory_affects_decision.py::test_actor_memory_affects_decision",)),
    TestBinding("test_actor_truth_access_denied", ("tests/python/unit/world/test_actor_truth_access_denied.py::test_actor_truth_access_denied",)),
    TestBinding("test_federate_read_projection", ("tests/python/unit/world/test_federate_read_projection.py::test_federate_read_projection",)),
    TestBinding("test_federate_write_ownership", ("tests/python/unit/world/test_federate_write_ownership.py::test_federate_write_ownership",)),
    TestBinding("test_scheduler_topological_invariance", ("tests/python/unit/world/test_scheduler_topological_invariance.py::test_scheduler_topological_invariance",)),
    TestBinding("test_feedback_nonconvergence_rollback", ("tests/python/unit/world/test_feedback_nonconvergence_rollback.py::test_feedback_nonconvergence_rollback",)),
    TestBinding("test_process_survives_checkpoint", ("tests/python/unit/world/test_process_survives_checkpoint.py::test_process_survives_checkpoint",)),
    TestBinding("test_conservation_and_residual_accounts", ("tests/python/unit/world/test_conservation_and_residual_accounts.py::test_conservation_and_residual_accounts",)),
    TestBinding("test_resolution_evidence_ceiling", ("tests/python/unit/world/test_resolution_evidence_ceiling.py::test_resolution_evidence_ceiling",)),
    TestBinding("test_resolution_hysteresis", ("tests/python/unit/world/test_resolution_hysteresis.py::test_resolution_hysteresis",)),
    TestBinding("test_resolution_roundtrip_and_loss_ledger", ("tests/python/unit/world/test_resolution_roundtrip_and_loss_ledger.py::test_resolution_roundtrip_and_loss_ledger",)),
    TestBinding("test_global_boundary_no_silent_zero", ("tests/python/unit/world/test_global_boundary_no_silent_zero.py::test_global_boundary_no_silent_zero",)),
    TestBinding("test_global_domain_coverage_manifest", ("tests/python/unit/world/test_global_domain_coverage_manifest.py::test_global_domain_coverage_manifest",)),
    TestBinding("test_branch_identity_and_lane_isolation", ("tests/python/unit/world/test_branch_identity_and_lane_isolation.py::test_branch_identity_and_lane_isolation",)),
    TestBinding("test_rng_address_stability_under_roster_change", ("tests/python/unit/world/test_rng_address_stability_under_roster_change.py::test_rng_address_stability_under_roster_change",)),
    TestBinding("test_actual_rerun_nonreplacement", ("tests/python/unit/world/test_actual_rerun_nonreplacement.py::test_actual_rerun_creates_no_replacement_identity",)),
    TestBinding("test_proposal_gateway_kind_isolation", ("tests/python/unit/control/test_proposal_gateway_kind_isolation.py::test_cross_kind_payload_writes_no_partition",)),
    TestBinding("test_source_observation_evidence_chain", (
        "tests/python/unit/world/test_source_observation_evidence_chain.py::test_source_observation_admission_evidence_chain_is_canonical_and_exact",
        "tests/python/unit/world/test_source_observation_evidence_chain.py::test_uncommitted_or_diagnostic_trace_cannot_masquerade_as_historical_evidence",
        "tests/python/unit/world/test_source_observation_evidence_chain.py::test_observation_rejects_future_information",
        "tests/python/unit/world/test_source_suppression_and_access.py::test_source_lifecycle_is_append_only_and_suppression_produces_silence",
        "tests/python/unit/world/test_source_suppression_and_access.py::test_access_cannot_precede_source_production",
        "tests/python/unit/ehs/test_evidence_admission.py::test_admitted_item_binds_exact_admission_source_and_observation",
        "tests/python/unit/ehs/test_evidence_admission.py::test_rejected_material_cannot_become_evidence",
        "tests/python/unit/ehs/test_evidence_admission.py::test_evidence_admission_is_not_implied_by_researcher_role",
    )),
    TestBinding("test_multiclock_nonconflation", ("tests/python/unit/world/test_multiclock_nonconflation.py::test_multiclock_nonconflation",)),
    TestBinding("test_perception_information_cutoff", ("tests/python/unit/world/test_perception_information_cutoff.py::test_perception_information_cutoff",)),
    TestBinding("test_ehs_agent_provenance_complete", (
        "tests/python/unit/ehs/test_agent_model_tool_provenance.py::test_completed_run_binds_plan_inputs_model_tools_and_outputs",
        "tests/python/unit/ehs/test_agent_model_tool_provenance.py::test_unknown_model_revision_blocks_agent_activity",
        "tests/python/unit/ehs/test_agent_model_tool_provenance.py::test_retry_never_overwrites_failed_attempt",
        "tests/python/integration/ehs/test_governed_historiography_path.py::test_complete_governed_historiography_path_is_content_bound_and_fail_closed",
    )),
    TestBinding("test_ehs_permissions_default_deny", (
        "tests/python/unit/ehs/test_ehs_permissions_default_deny.py::test_no_role_label_or_empty_snapshot_allows_write",
        "tests/python/unit/ehs/test_ehs_permissions_default_deny.py::test_explicit_capability_commits_once_and_is_idempotent",
        "tests/python/unit/ehs/test_ehs_permissions_default_deny.py::test_no_simulation_command_route_exists",
    )),
    TestBinding("test_ehs_cannot_gate_simulation", (
        "tests/python/unit/ehs/test_ehs_cannot_control_simulation.py::test_even_explicit_external_grants_cannot_enable_simulation_controls",
        "tests/python/unit/ehs/test_ehs_cannot_control_simulation.py::test_ehs_can_request_but_cannot_grant_publication",
        "tests/python/unit/control/test_successor_admission_verified_registry.py::test_ehs_source_ecology_and_publication_have_no_grant_or_veto_effect",
        "tests/python/unit/control/test_nonexecution_profile_does_not_block_run.py::test_failed_research_profiles_do_not_veto_simulation",
    )),
    TestBinding("test_claim_evidence_content_binding", (
        "tests/python/unit/ehs/test_claim_content_binding.py::test_citation_binds_evidence_selector_and_source_content_hash",
        "tests/python/unit/ehs/test_claim_content_binding.py::test_claim_evidence_link_cannot_be_silently_retargeted",
        "tests/python/unit/ehs/test_complete_workflow.py::test_research_to_product_candidate_has_content_bound_chain",
        "tests/python/integration/ehs/test_governed_historiography_path.py::test_complete_governed_historiography_path_is_content_bound_and_fail_closed",
    )),
    TestBinding("test_structural_reviewer_independence", (
        "tests/python/unit/ehs/test_structural_reviewer_independence.py::test_distinct_frozen_context_passes",
        "tests/python/unit/ehs/test_structural_reviewer_independence.py::test_persona_switch_with_same_session_and_memory_fails",
        "tests/python/unit/ehs/test_structural_reviewer_independence.py::test_missing_separation_evidence_is_unresolved",
        "tests/python/unit/ehs/test_harm_review_gate.py::test_official_harm_action_fails_closed_without_owner",
        "tests/python/unit/ehs/test_harm_review_gate.py::test_public_harm_action_requires_exact_passing_review",
        "tests/python/unit/ehs/test_harm_review_gate.py::test_no_numeric_score_or_affected_population_loss_exists_in_contract",
    )),
    TestBinding("test_revision_dependency_invalidation", (
        "tests/python/unit/ehs/test_dependency_staleness_propagation.py::test_changed_evidence_marks_claim_stale_and_product_suspended_transitively",
        "tests/python/unit/ehs/test_dependency_staleness_propagation.py::test_nonmaterial_decision_does_not_propagate",
        "tests/python/unit/ehs/test_revision_supersession.py::test_store_requires_exact_predecessor_and_preserves_old_revision",
        "tests/python/unit/ehs/test_revision_supersession.py::test_revision_record_binds_successor_without_mutating_predecessor",
        "tests/python/unit/ehs/test_revision_supersession.py::test_sqlite_ledger_rehydrates_typed_objects_after_restart",
    )),
    TestBinding("test_claim_downgrade_and_abstention", (
        "tests/python/unit/ehs/test_claim_policy_language.py::test_insufficient_evidence_forces_abstention",
        "tests/python/unit/ehs/test_claim_policy_language.py::test_limited_evidence_downgrades_official_claim",
        "tests/python/unit/ehs/test_claim_policy_language.py::test_uncalibrated_probability_is_narrowed_and_labeled",
    )),
    TestBinding("test_harm_responsibility_uncertainty", ("tests/python/unit/world/test_harm_responsibility_uncertainty.py::test_harm_responsibility_uncertainty",)),
    TestBinding("test_harm_aggregation_preserves_affected_population", ("tests/python/unit/world/test_harm_responsibility_uncertainty.py::test_harm_aggregation_preserves_affected_population",)),
    TestBinding("test_canon_exact_binding_no_month_inference", (
        "tests/python/unit/control/test_canon_exact_binding.py::test_same_month_wrong_branch_or_checkpoint_is_invalid",
        "tests/python/unit/control/test_canon_proposals_audit.py::test_exact_canon_binding_rejects_same_month_wrong_checkpoint",
    )),
    TestBinding("test_controller_source_drift_detected", ("tests/python/unit/control/test_doctor_source_drift.py::test_byte_changed_live_controller_is_not_qualified_successor",)),
    TestBinding("test_europe1890_migration_path_preservation", ("tests/python/migration/test_europe1890_path_preservation.py::test_every_legacy_top_level_and_country_path_is_preserved_or_accounted",)),
    TestBinding("test_legacy_projection_equivalence", ("tests/python/migration/test_legacy_projection_equivalence.py::test_legacy_world_actor_and_agency_projections_are_semantically_equal",)),
    TestBinding("test_legacy_replay_regression", ("tests/python/reproducibility/test_legacy_replay_regression.py::test_hash_bound_legacy_fixture_replay_is_deterministic_and_nonofficial",)),
    TestBinding("test_long_horizon_entity_ecology_10y_50y_100y", (
        "tests/python/conformance/test_required_named_conformance.py::test_long_horizon_entity_ecology_10y_50y_100y",
        "tests/python/conformance/test_long_horizon_semantics_and_archive.py::test_semantic_revisions_at_10_50_100_years_preserve_mapping_and_perspective",
        "tests/python/conformance/test_long_horizon_semantics_and_archive.py::test_process_persistence_at_10_50_100_years_preserves_delayed_transition_identity",
        "tests/python/conformance/test_long_horizon_semantics_and_archive.py::test_resolution_transitions_at_10_50_100_years_preserve_floor_ceiling_and_loss_debt",
        "tests/python/conformance/test_long_horizon_semantics_and_archive.py::test_archived_schema_objects_at_10_50_100_years_remain_readable_and_rollback_selects_parent",
    )),
    TestBinding("test_schema_migration_forward_and_rollback", ("tests/python/migration/test_migration_forward_and_rollback.py::test_forward_migration_is_repeatable_and_rollback_selects_immutable_parent",)),
    TestBinding("test_control_api_idempotency_and_stale_revision", ("tests/python/integration/test_control_plane_end_to_end.py::test_control_api_idempotency_and_stale_revision",)),
    TestBinding("test_gui_lane_and_authority_safety", ("tests/python/integration/test_gui_protocol_end_to_end.py::test_gui_lane_and_authority_safety",)),
)

ADDITIONAL_EXACT_TESTS: tuple[TestBinding, ...] = (
    TestBinding("test_population_identity_language_migration_network", (
        "tests/python/unit/world/test_population_identity_semantics.py::test_overlapping_self_and_model_categories_are_distinct",
        "tests/python/unit/world/test_population_identity_semantics.py::test_affected_population_cannot_disappear",
    )),
    TestBinding("test_long_horizon_formation_succession_stale_product_10y_50y_100plus", (
        "tests/python/conformance/test_long_horizon_semantics_and_archive.py::test_formation_succession_and_stale_product_at_10_50_101_year_horizons",
    )),
    TestBinding("test_historical_evidence_tag_snapshot_binding", (
        "tests/python/conformance/test_architecture_conformance_runner.py::test_historical_wp03_and_wp15_1_evidence_are_exact_tag_snapshots",
    )),
    TestBinding("test_wp16_control_center_evidence_closure", (
        "tests/python/conformance/test_architecture_conformance_runner.py::test_wp16_control_center_acceptance_evidence_is_closed_and_tag_bound",
    )),
    TestBinding("test_evidence_index_closure_and_acyclic_terminal_layer", (
        "tests/python/conformance/test_evidence_index_closure.py::test_wp18_index_closes_binary_and_json_evidence_without_arbitrary_complete_flag",
        "tests/python/conformance/test_evidence_index_closure.py::test_wp19_terminal_layer_is_acyclic",
    )),
    TestBinding("test_wp19_release_handoff_contract", (
        "tests/python/conformance/test_architecture_conformance_runner.py::test_wp19_release_handoff_contract_binds_exact_roots_without_creating_release_files",
    )),
)

TEST_BINDINGS: Mapping[str, TestBinding] = {
    item.canonical_id: item
    for item in (*REQUIRED_TESTS, *ADDITIONAL_EXACT_TESTS)
}

PLATFORM_BOUNDARY_EXECUTION_SELECTORS: tuple[str, ...] = (
    "tests/python/long_horizon/test_century_entity_ecology.py::test_century_entity_ecology_retains_identity_and_balanced_lineage",
    "tests/python/long_horizon/test_century_process_and_archive_continuity.py::test_century_process_queue_and_committed_trace_archive_remain_continuous",
    "tests/python/long_horizon/test_century_resolution_transitions.py::test_century_resolution_transitions_preserve_floor_ceiling_and_loss_history",
    "tests/python/unit/world/test_storage_append_only.py::test_storage_atomic_operations_support_windows_extended_length_paths",
    "tests/python/unit/world/test_checkpoint_commit.py::test_checkpoint_atomic_commit_supports_windows_extended_length_paths",
    "tests/python/unit/world/test_storage_append_only.py::test_cas_concurrent_publication_never_replaces_addressed_content",
)

SUPPLEMENTAL_EXECUTION_SELECTORS: tuple[str, ...] = tuple(dict.fromkeys((
    *(selector for binding in ADDITIONAL_EXACT_TESTS for selector in binding.selectors),
    *PLATFORM_BOUNDARY_EXECUTION_SELECTORS,
)))


ARCHITECTURE_RECORDS: tuple[ArchitectureRecord, ...] = (
    ArchitectureRecord("META-ARCH-001", "Integrated baseline, trust/authority graph, immutable version/status/supersession and exact component identities.",
        ("contracts/v3/integrated_baseline_manifest.schema.json", "src/python/elba_world_runtime/baseline.py", "src/python/elba_world_runtime/authority.py", "src/python/elba_world_runtime/qualification.py", "src/python/elba_control/composition.py"),
        ("test_authority_supersession_resolution", "test_external_authority_unknown_fail_closed", "test_baseline_hash_binding", "test_protected_legacy_bytes", "test_canonical_json_and_signature_vectors", "test_controller_source_drift_detected"),
        ("evidence/imports/protected-input-baseline.json", "evidence/conformance/meta-authority-state-conformance.json", "evidence/migrations/controller-drift-binding.json", *CONTROL_PLANE_EVIDENCE_PATHS)),
    ArchitectureRecord("DEC-ARCH-001", "Research-charter, question, scope and claim contracts remain explicit and governed.",
        ("src/python/elba_ehs/research/charters.py", "src/python/elba_ehs/research/questions.py", "src/python/elba_ehs/policy/claim_policy.py", "contracts/v3/ehs"),
        ("test_claim_evidence_content_binding", "test_claim_downgrade_and_abstention"),
        ("evidence/conformance/trace-source-observation-evidence.json", "evidence/conformance/ehs-workflow.json", "evidence/tests/nonofficial-e2e-summary.json")),
    ArchitectureRecord("DEC-ARCH-002", "Foundational Canon anchor, frontier migration, lane isolation and no truth/future leakage.",
        ("src/python/elba_world_runtime/baseline.py", "src/python/elba_world_runtime/branches.py", "src/python/elba_world_runtime/clocks.py", "src/python/elba_world_runtime/agency.py", "src/python/elba_control/commands/tranche_admission.py"),
        ("test_multiclock_nonconflation", "test_branch_identity_and_lane_isolation", "test_actual_rerun_nonreplacement", "test_actor_truth_access_denied", "test_ehs_cannot_gate_simulation", "test_canon_exact_binding_no_month_inference", "test_proposal_gateway_kind_isolation"),
        ("evidence/conformance/meta-authority-state-conformance.json", "evidence/conformance/uncertainty-branches.json", "evidence/conformance/successor-tranche-admission.json", "evidence/conformance/legacy-tranche-hash-projection.json", "evidence/tests/nonofficial-e2e-summary.json")),
    ArchitectureRecord("DEC-ARCH-003", "Typed world state, entities, processes, institutions, observation and uncertainty form the minimum historical world.",
        ("src/python/elba_world_runtime/state.py", "src/python/elba_world_runtime/entity_store.py", "src/python/elba_world_runtime/processes.py", "src/python/elba_world_runtime/observation.py", "src/python/elba_world_runtime/uncertainty.py"),
        ("test_world_state_referential_closure", "test_unknown_zero_absent_not_observed_semantics", "test_temporal_and_transaction_interval_conflicts"),
        ("evidence/conformance/minimum-historical-world.json",)),
    ArchitectureRecord("DEC-ARCH-004", "Global causal-domain presence uses explicit reciprocal boundaries, residuals and closure debt without silent zero.",
        ("src/python/elba_world_runtime/coverage.py", "src/python/elba_world_runtime/federates/global_flows.py", "src/python/elba_world_runtime/resources/global_world_v1/coverage"),
        ("test_global_boundary_no_silent_zero", "test_global_domain_coverage_manifest", "test_conservation_and_residual_accounts"),
        ("evidence/conformance/global-causal-presence.json",)),
    ArchitectureRecord("DEC-ARCH-005", "Dynamic resolution preserves evidence ceiling/floor, hysteresis, backing and information-loss debt.",
        ("src/python/elba_world_runtime/resolution.py", "src/python/elba_world_runtime/federates/resolution_transition.py"),
        ("test_resolution_evidence_ceiling", "test_resolution_hysteresis", "test_resolution_roundtrip_and_loss_ledger"),
        ("evidence/conformance/dynamic-resolution.json",)),
    ArchitectureRecord("DEC-ARCH-006", "Historical agency binds episodes, representations, beliefs, memory, constraints, repertoire and adaptation.",
        ("src/python/elba_world_runtime/agency.py", "src/python/elba_world_runtime/memory.py", "src/python/elba_world_runtime/observation.py"),
        ("test_actor_memory_affects_decision", "test_actor_truth_access_denied", "test_perception_information_cutoff"),
        ("evidence/conformance/evolving-historical-agency.json",)),
    ArchitectureRecord("DEC-ARCH-007", "Entity lifecycle and lineage preserve formation, transformation, split/merge/dissolution, allocation and referential closure.",
        ("src/python/elba_world_runtime/lifecycle.py", "src/python/elba_world_runtime/lineage.py", "src/python/elba_world_runtime/federates/entity_lifecycle.py"),
        ("test_entity_lifecycle_atomicity", "test_lineage_and_inheritance_balance", "test_office_succession_actor_rebinding", "test_long_horizon_entity_ecology_10y_50y_100y"),
        ("evidence/conformance/entity-lifecycle-lineage.json",)),
    ArchitectureRecord("DEC-ARCH-008", "Political-order facets remain separated across polity/state/government/regime/sovereignty/territory/recognition.",
        ("src/python/elba_world_runtime/political.py", "src/python/elba_world_runtime/federates/political_order.py", "src/python/elba_world_runtime/adapters/hws35"),
        ("test_political_transition_cross_facet_consistency", "test_office_succession_actor_rebinding", "test_europe1890_migration_path_preservation"),
        ("evidence/conformance/political-order-continuity.json", "evidence/migrations/europe1890-hws35-mapping-preflight.json")),
    ArchitectureRecord("DEC-ARCH-009", "Population/community, identity/language, residence, migration and contested categories remain non-collapsed.",
        ("src/python/elba_world_runtime/populations.py", "src/python/elba_world_runtime/resources/global_world_v1/population-registry.json", "src/python/elba_world_runtime/resources/global_world_v1/network-registry.json"),
        ("test_harm_aggregation_preserves_affected_population", "test_population_identity_language_migration_network"),
        ("evidence/conformance/population-identity-language.json",)),
    ArchitectureRecord("DEC-ARCH-010", "Declared causal composition, multirate scheduling, partial order, projections, transactions and feedback are deterministic.",
        ("src/python/elba_world_runtime/causality.py", "src/python/elba_world_runtime/scheduler.py", "src/python/elba_world_runtime/transaction.py", "src/python/elba_world_runtime/processes.py", "src/python/elba_world_runtime/checkpoint.py"),
        ("test_federate_read_projection", "test_federate_write_ownership", "test_scheduler_topological_invariance", "test_feedback_nonconvergence_rollback", "test_process_survives_checkpoint", "test_conservation_and_residual_accounts"),
        ("evidence/conformance/causal-scheduler.json",)),
    ArchitectureRecord("DEC-ARCH-011", "Typed uncertainty, realizations and branch/intervention identities are governed and non-confusable.",
        ("src/python/elba_world_runtime/uncertainty.py", "src/python/elba_world_runtime/branches.py"),
        ("test_branch_identity_and_lane_isolation", "test_rng_address_stability_under_roster_change", "test_actual_rerun_nonreplacement"),
        ("evidence/conformance/uncertainty-branches.json",)),
    ArchitectureRecord("DEC-ARCH-012", "World truth, knowledge, traces, sources, observations, evidence, Canon, EHS and products remain separated with independent clocks.",
        ("src/python/elba_world_runtime/traces.py", "src/python/elba_world_runtime/sources.py", "src/python/elba_world_runtime/observation.py", "src/python/elba_ehs/catalog", "src/python/elba_control/server.py", "src/python/elba_control/protocol", "src/python/elba_control/commands/proposal_gateway.py", "src/dotnet/ElbaWorld.ControlCenter/src/ElbaWorld.ControlCenter/Services/Transport"),
        ("test_source_observation_evidence_chain", "test_multiclock_nonconflation", "test_claim_evidence_content_binding", "test_control_api_idempotency_and_stale_revision", "test_gui_lane_and_authority_safety"),
        ("evidence/conformance/trace-source-observation-evidence.json", "evidence/conformance/ehs-workflow.json", "evidence/conformance/control-plane-authority.json", "evidence/conformance/control-command-permission-matrix.json", "evidence/conformance/control-rejection-receipts.json", "evidence/tests/nonofficial-e2e-summary.json")),
    ArchitectureRecord("DEC-ARCH-013", "The governed EHS Agent chain enforces provenance, permissions, dependency revision and structural independent review.",
        ("src/python/elba_ehs",),
        ("test_ehs_agent_provenance_complete", "test_ehs_permissions_default_deny", "test_ehs_cannot_gate_simulation", "test_structural_reviewer_independence", "test_revision_dependency_invalidation"),
        (*EHS_WORKFLOW_EVIDENCE_PATHS, "evidence/tests/nonofficial-e2e-summary.json")),
    ArchitectureRecord("DEC-ARCH-014", "Time-valid versioned vocabularies, perspectives and contested semantic mappings retain compatibility history.",
        ("src/python/elba_world_runtime/semantics.py", "src/python/elba_world_runtime/political.py", "src/python/elba_world_runtime/populations.py", "src/python/elba_ehs/catalog"),
        ("test_political_transition_cross_facet_consistency", "test_harm_responsibility_uncertainty", "test_source_observation_evidence_chain", "test_long_horizon_entity_ecology_10y_50y_100y"),
        ("evidence/conformance/minimum-historical-world.json", "evidence/conformance/population-identity-language.json", "evidence/conformance/ehs-workflow.json")),
    ArchitectureRecord("DEC-ARCH-015", "Immutable persistence, migration, long-horizon readability, loss/staleness and rollback are verified.",
        ("src/python/elba_world_runtime/storage", "src/python/elba_world_runtime/checkpoint.py", "migrations", "tools/migrate_europe1890_hws35_to_v3.py", "tools/migrate_ehs_v1_to_v3.py"),
        ("test_cas_ledger_crash_recovery", "test_protected_legacy_bytes", "test_europe1890_migration_path_preservation", "test_legacy_projection_equivalence", "test_legacy_replay_regression", "test_schema_migration_forward_and_rollback", "test_long_horizon_entity_ecology_10y_50y_100y", "test_long_horizon_formation_succession_stale_product_10y_50y_100plus", "test_historical_evidence_tag_snapshot_binding"),
        ("evidence/conformance/meta-authority-state-conformance.json", "evidence/conformance/ehs-dependency-propagation-graph.json", "evidence/migrations/europe1890-hws35-mapping-preflight.json", "evidence/migrations/legacy-replay-regression.json", "evidence/tests/nonofficial-e2e-summary.json")),
    ArchitectureRecord("DEC-ARCH-016", "Harm records preserve affected populations, attribution uncertainty, source silence, safeguards and accountable review.",
        ("src/python/elba_world_runtime/harm.py", "src/python/elba_ehs/policy/harm.py", "src/python/elba_ehs/review", "src/dotnet/ElbaWorld.ControlCenter/src/ElbaWorld.ControlCenter/Views"),
        ("test_harm_responsibility_uncertainty", "test_harm_aggregation_preserves_affected_population", "test_structural_reviewer_independence"),
        ("evidence/conformance/minimum-historical-world.json", "evidence/conformance/population-identity-language.json", "evidence/conformance/ehs-reviewer-independence-matrix.json", "evidence/tests/nonofficial-e2e-summary.json")),
    ArchitectureRecord("DEC-ARCH-017", "Qualification profiles bind exact subjects/dependencies/environments and remain scoped, non-transitive and authority-gated.",
        ("src/python/elba_world_runtime/qualification.py", "src/python/elba_control/commands/doctor.py", "contracts/v3/qualification", "tools/architecture_conformance.py"),
        ("test_controller_source_drift_detected", "test_ehs_cannot_gate_simulation", "test_baseline_hash_binding", "test_historical_evidence_tag_snapshot_binding", "test_wp16_control_center_evidence_closure", "test_evidence_index_closure_and_acyclic_terminal_layer", "test_wp19_release_handoff_contract"),
        ("evidence/conformance/meta-authority-state-conformance.json", "evidence/migrations/controller-drift-binding.json", "evidence/conformance/control-plane-authority.json", "evidence/conformance/successor-tranche-admission.json")),
)


FAMILY_TITLES: Mapping[str, str] = {
    "simulation": "Simulation Qualification",
    "historical-world": "Historical World Qualification",
    "causal-model": "Causal Model Qualification",
    "ehs": "EHS Qualification",
    "historiographical-product": "Historiographical Product Qualification",
}


def _scope(
    scope_id: str,
    family_id: str,
    title: str,
    intended_use: str,
    implementation_paths: Sequence[str],
    test_ids: Sequence[str],
    evidence_paths: Sequence[str],
    permitted: str,
) -> ScopeDefinition:
    return ScopeDefinition(
        scope_id,
        family_id,
        title,
        intended_use,
        tuple(implementation_paths),
        tuple(test_ids),
        tuple(evidence_paths),
        (permitted,),
        (
            "No official qualification, requalification, activation, execution admission, Canon status, publication authority, calibrated historical probability, or overall ELBA PASS is implied.",
            "The candidate does not transfer to a successor, adapter, installer, environment, scope, claim, product, or dependency revision.",
            "No signed release, deployment readiness, production installation, pointer selection, or activation is implied; external signing identity/tool and A0 remain unresolved.",
        ),
    )


SCOPES: tuple[ScopeDefinition, ...] = (
    _scope("simulation.runtime-kernel", "simulation", "Runtime and kernel", "Exact runtime/kernel technical integrity and deterministic replay assessment",
        ("src/python/elba_world_runtime", "contracts/v3/world", "contracts/v3/operation"),
        ("test_canonical_json_and_signature_vectors", "test_cas_ledger_crash_recovery", "test_protected_legacy_bytes", "test_actual_rerun_nonreplacement"),
        ("evidence/conformance/meta-authority-state-conformance.json", "evidence/conformance/causal-scheduler.json", "evidence/tests/nonofficial-e2e-summary.json"),
        "The exact candidate runtime/kernel subject has mapped nonofficial technical evidence for external assessment."),
    _scope("simulation.scheduler-composition-implementation-conformance", "simulation", "Scheduler and composition implementation conformance", "Exact scheduler/composition deterministic execution assessment",
        ("src/python/elba_world_runtime/scheduler.py", "src/python/elba_world_runtime/transaction.py", "src/python/elba_world_runtime/processes.py", "src/python/elba_world_runtime/checkpoint.py"),
        ("test_scheduler_topological_invariance", "test_feedback_nonconvergence_rollback", "test_process_survives_checkpoint", "test_conservation_and_residual_accounts", "test_rng_address_stability_under_roster_change"),
        ("evidence/conformance/causal-scheduler.json", "evidence/conformance/uncertainty-branches.json", "evidence/tests/nonofficial-e2e-summary.json"),
        "The exact candidate scheduler/composition subject has mapped nonofficial determinism and failure-atomicity evidence for external assessment."),
    _scope("simulation.control-plane-gui-live-conformance", "simulation", "Live controller, Control Plane and GUI command integrity/conformance", "Exact Control Plane and GUI command-integrity assessment",
        ("src/python/elba_control", "src/dotnet/ElbaWorld.ControlCenter", "contracts/v3/protocol"),
        ("test_control_api_idempotency_and_stale_revision", "test_gui_lane_and_authority_safety", "test_canon_exact_binding_no_month_inference", "test_controller_source_drift_detected", "test_wp16_control_center_evidence_closure"),
        (*CONTROL_PLANE_EVIDENCE_PATHS, *WP16_CONTROL_CENTER_EVIDENCE_PATHS, "evidence/tests/nonofficial-e2e-summary.json"),
        "The exact candidate Control Plane/GUI subject has mapped nonofficial command-integrity evidence for external assessment."),
    _scope("historical-world.global-causal-coverage", "historical-world", "Global causal coverage", "Named world/question/horizon global causal-presence assessment",
        ("src/python/elba_world_runtime/coverage.py", "src/python/elba_world_runtime/federates/global_flows.py", "src/python/elba_world_runtime/resources/global_world_v1"),
        ("test_global_boundary_no_silent_zero", "test_global_domain_coverage_manifest", "test_conservation_and_residual_accounts"),
        ("evidence/conformance/global-causal-presence.json",),
        "The exact candidate world subject has explicit mapped global-domain boundary evidence for the named scope."),
    _scope("historical-world.dynamic-resolution", "historical-world", "Dynamic resolution", "Named world/question/horizon resolution-validity assessment",
        ("src/python/elba_world_runtime/resolution.py", "src/python/elba_world_runtime/federates/resolution_transition.py"),
        ("test_resolution_evidence_ceiling", "test_resolution_hysteresis", "test_resolution_roundtrip_and_loss_ledger"),
        ("evidence/conformance/dynamic-resolution.json",),
        "The exact candidate dynamic-resolution subject has mapped evidence-ceiling, hysteresis and loss-ledger evidence."),
    _scope("historical-world.entity-lifecycle-lineage", "historical-world", "Entity lifecycle and lineage", "Named world/question/horizon entity-ecology assessment",
        ("src/python/elba_world_runtime/lifecycle.py", "src/python/elba_world_runtime/lineage.py", "src/python/elba_world_runtime/federates/entity_lifecycle.py"),
        ("test_entity_lifecycle_atomicity", "test_lineage_and_inheritance_balance", "test_office_succession_actor_rebinding", "test_long_horizon_entity_ecology_10y_50y_100y"),
        ("evidence/conformance/entity-lifecycle-lineage.json",),
        "The exact candidate lifecycle/lineage subject has mapped atomicity, continuity and explicit 10/50/100-year synthetic evidence."),
    _scope("historical-world.semantic-continuity", "historical-world", "Semantic continuity", "Named world/question/horizon time-valid semantic assessment",
        ("src/python/elba_world_runtime/semantics.py", "src/python/elba_world_runtime/political.py", "src/python/elba_world_runtime/populations.py", "src/python/elba_world_runtime/resources/global_world_v1/semantic-vocabulary-registry.json"),
        ("test_temporal_and_transaction_interval_conflicts", "test_political_transition_cross_facet_consistency", "test_source_observation_evidence_chain", "test_long_horizon_entity_ecology_10y_50y_100y"),
        ("evidence/conformance/minimum-historical-world.json", "evidence/conformance/political-order-continuity.json", "evidence/conformance/population-identity-language.json"),
        "The exact candidate semantic-continuity subject has mapped time-valid and contested-category evidence."),
    _scope("historical-world.long-horizon-evolution", "historical-world", "Long-horizon evolution", "Named world/question/horizon 10-, 50- and 100+-year evolution, readability and migration assessment",
        ("src/python/elba_world_runtime/lifecycle.py", "src/python/elba_world_runtime/lineage.py", "src/python/elba_world_runtime/processes.py", "src/python/elba_world_runtime/resolution.py", "src/python/elba_world_runtime/semantics.py", "src/python/elba_world_runtime/checkpoint.py", "src/python/elba_world_runtime/storage", "src/python/elba_ehs/synthesis", "src/python/elba_ehs/products", "migrations"),
        ("test_long_horizon_entity_ecology_10y_50y_100y", "test_long_horizon_formation_succession_stale_product_10y_50y_100plus", "test_process_survives_checkpoint", "test_schema_migration_forward_and_rollback", "test_revision_dependency_invalidation", "test_historical_evidence_tag_snapshot_binding"),
        ("evidence/conformance/entity-lifecycle-lineage.json", "evidence/conformance/dynamic-resolution.json", "evidence/conformance/causal-scheduler.json", "evidence/conformance/ehs-dependency-propagation-graph.json", "evidence/migrations/europe1890-hws35-mapping-preflight.json", "evidence/tests/nonofficial-e2e-summary.json"),
        "The exact long-horizon candidate has mapped synthetic 10-, 50- and 100+-year entity, process, resolution, semantic, archive and migration evidence; it does not claim historical trajectory truth."),
    _scope("historical-world.harm-preserving-retention", "historical-world", "Harm-preserving retention", "Named world/question/horizon harm-retention assessment",
        ("src/python/elba_world_runtime/harm.py", "src/python/elba_ehs/policy/harm.py", "src/python/elba_ehs/review"),
        ("test_harm_responsibility_uncertainty", "test_harm_aggregation_preserves_affected_population", "test_structural_reviewer_independence"),
        ("evidence/conformance/minimum-historical-world.json", "evidence/conformance/population-identity-language.json", "evidence/conformance/ehs-reviewer-independence-matrix.json", "evidence/tests/nonofficial-e2e-summary.json"),
        "The exact candidate harm-retention subject has mapped affected-population, uncertainty and accountable-review evidence."),
    _scope("causal-model.cross-model-composition", "causal-model", "Cross-model composition", "Exact mechanism/interface composition assessment",
        ("src/python/elba_world_runtime/causality.py", "src/python/elba_world_runtime/scheduler.py", "src/python/elba_world_runtime/federates"),
        ("test_federate_read_projection", "test_federate_write_ownership", "test_scheduler_topological_invariance", "test_feedback_nonconvergence_rollback"),
        ("evidence/conformance/causal-scheduler.json", "evidence/tests/nonofficial-e2e-summary.json"),
        "The exact candidate causal-composition subject has mapped interface, ordering and feedback evidence."),
    _scope("causal-model.global-boundary-closure", "causal-model", "Global boundary and closure claims", "Exact boundary/closure claim assessment",
        ("src/python/elba_world_runtime/coverage.py", "src/python/elba_world_runtime/conservation.py", "src/python/elba_world_runtime/federates/global_flows.py"),
        ("test_global_boundary_no_silent_zero", "test_global_domain_coverage_manifest", "test_conservation_and_residual_accounts"),
        ("evidence/conformance/global-causal-presence.json",),
        "The exact candidate boundary/closure subject has mapped residual, reciprocity and no-silent-zero evidence."),
    _scope("causal-model.uncertainty-sensitivity", "causal-model", "Uncertainty and sensitivity", "Exact uncertainty/sensitivity mechanism assessment",
        ("src/python/elba_world_runtime/uncertainty.py", "src/python/elba_world_runtime/branches.py"),
        ("test_branch_identity_and_lane_isolation", "test_rng_address_stability_under_roster_change"),
        ("evidence/conformance/uncertainty-branches.json", "evidence/tests/nonofficial-e2e-summary.json"),
        "The exact candidate uncertainty/sensitivity subject has mapped typed-uncertainty and governed-realization evidence."),
    _scope("causal-model.resolution-dependent-causal-validity", "causal-model", "Resolution-dependent causal validity", "Exact resolution-sensitive causal claim assessment",
        ("src/python/elba_world_runtime/resolution.py", "src/python/elba_world_runtime/causality.py", "src/python/elba_world_runtime/coverage.py"),
        ("test_resolution_evidence_ceiling", "test_resolution_roundtrip_and_loss_ledger", "test_global_boundary_no_silent_zero"),
        ("evidence/conformance/dynamic-resolution.json", "evidence/conformance/global-causal-presence.json"),
        "The exact candidate resolution-dependent causal subject has mapped evidence-ceiling and boundary-validity evidence."),
    _scope("causal-model.branch-comparability", "causal-model", "Branch comparability", "Exact branch/counterfactual comparability assessment",
        ("src/python/elba_world_runtime/branches.py", "src/python/elba_world_runtime/uncertainty.py", "src/python/elba_world_runtime/checkpoint.py"),
        ("test_branch_identity_and_lane_isolation", "test_actual_rerun_nonreplacement", "test_rng_address_stability_under_roster_change"),
        ("evidence/conformance/uncertainty-branches.json", "evidence/tests/nonofficial-e2e-summary.json"),
        "The exact candidate branch-comparability subject has mapped non-confusion and reproducibility evidence."),
    _scope("ehs.evidence-integrity", "ehs", "Evidence integrity", "Exact source-observation-admission and evidence-integrity assessment",
        ("src/python/elba_ehs/catalog", "src/python/elba_ehs/validation", "src/python/elba_world_runtime/observation.py", "src/python/elba_world_runtime/sources.py"),
        ("test_source_observation_evidence_chain", "test_claim_evidence_content_binding", "test_ehs_permissions_default_deny"),
        ("evidence/conformance/trace-source-observation-evidence.json", "evidence/conformance/ehs-workflow.json", "evidence/tests/nonofficial-e2e-summary.json"),
        "The exact candidate EHS evidence-integrity subject has mapped admission, provenance and content-binding evidence."),
    _scope("ehs.structural-independent-review", "ehs", "Structural independent review", "Exact reviewer-independence assessment",
        ("src/python/elba_ehs/review", "src/python/elba_ehs/identity", "src/python/elba_ehs/orchestration"),
        ("test_structural_reviewer_independence", "test_ehs_permissions_default_deny"),
        ("evidence/conformance/ehs-reviewer-independence-matrix.json", "evidence/tests/nonofficial-e2e-summary.json"),
        "The exact candidate EHS review subject has mapped structural-separation and default-deny evidence."),
    _scope("ehs.agent-model-tool-assurance", "ehs", "Agent, model and tool assurance", "Exact Agent/model/tool provenance and permission assessment",
        ("src/python/elba_ehs/orchestration", "src/python/elba_ehs/identity", "src/python/elba_ehs/permissions"),
        ("test_ehs_agent_provenance_complete", "test_ehs_permissions_default_deny", "test_ehs_cannot_gate_simulation"),
        ("evidence/conformance/ehs-agent-provenance-sample.json", "evidence/conformance/ehs-workflow.json", "evidence/tests/nonofficial-e2e-summary.json"),
        "The exact candidate EHS Agent/model/tool subject has mapped immutable provenance, tool-policy and simulation-isolation evidence."),
    _scope("ehs.incident-suspend-correct-propagation", "ehs", "Incident, suspension and correction propagation", "Exact dependency invalidation and correction propagation assessment",
        ("src/python/elba_ehs/synthesis", "src/python/elba_ehs/products", "src/python/elba_ehs/review"),
        ("test_revision_dependency_invalidation", "test_claim_downgrade_and_abstention"),
        ("evidence/conformance/ehs-dependency-propagation-graph.json", "evidence/tests/nonofficial-e2e-summary.json"),
        "The exact candidate EHS incident/correction subject has mapped stale/suspend/revision propagation evidence."),
    _scope("historiographical-product.claim-evidence-uncertainty-language", "historiographical-product", "Claim-level evidence and uncertainty language", "Exact product/edition claim-language admissibility assessment",
        ("src/python/elba_ehs/claims", "src/python/elba_ehs/policy/claim_policy.py", "src/python/elba_ehs/products"),
        ("test_claim_evidence_content_binding", "test_claim_downgrade_and_abstention"),
        ("evidence/conformance/ehs-workflow.json", "evidence/tests/nonofficial-e2e-summary.json"),
        "The exact candidate product claim graph has mapped evidence-binding and uncertainty-language evidence."),
    _scope("historiographical-product.citation-rendering", "historiographical-product", "Citation rendering", "Exact product/edition citation rendering assessment",
        ("src/python/elba_ehs/catalog/citations.py", "src/python/elba_ehs/products/rendering.py"),
        ("test_claim_evidence_content_binding",),
        ("evidence/conformance/ehs-workflow.json", "evidence/tests/nonofficial-e2e-summary.json"),
        "The exact candidate product citation surface has mapped content-bound selector and rendering evidence."),
    _scope("historiographical-product.independent-harm-review", "historiographical-product", "Independent and harm review", "Exact product/edition independent and harm review assessment",
        ("src/python/elba_ehs/review", "src/python/elba_ehs/policy/harm.py", "src/python/elba_ehs/products"),
        ("test_structural_reviewer_independence", "test_harm_responsibility_uncertainty", "test_harm_aggregation_preserves_affected_population"),
        ("evidence/conformance/ehs-reviewer-independence-matrix.json", "evidence/conformance/ehs-workflow.json", "evidence/tests/nonofficial-e2e-summary.json"),
        "The exact candidate product review subject has mapped independence, affected-population and harm-review evidence."),
    _scope("historiographical-product.revision-status", "historiographical-product", "Revision status", "Exact product/edition revision and dependency status assessment",
        ("src/python/elba_ehs/synthesis", "src/python/elba_ehs/products"),
        ("test_revision_dependency_invalidation", "test_claim_downgrade_and_abstention"),
        ("evidence/conformance/ehs-dependency-propagation-graph.json", "evidence/tests/nonofficial-e2e-summary.json"),
        "The exact candidate product revision subject has mapped supersession, stale and suspension evidence."),
    _scope("historiographical-product.publication-canon-separation", "historiographical-product", "Publication and Canon separation", "Exact product/edition publication/Canon separation assessment",
        ("src/python/elba_ehs/products/publication.py", "src/python/elba_control/commands/canon_delivery.py", "src/python/elba_control/integrity/canon_binding.py"),
        ("test_canon_exact_binding_no_month_inference", "test_ehs_cannot_gate_simulation", "test_gui_lane_and_authority_safety"),
        ("evidence/conformance/ehs-workflow.json", "evidence/tests/nonofficial-e2e-summary.json"),
        "The exact candidate product publication boundary has mapped Canon, execution and publication-separation evidence."),
)


FINAL_SPEC_NAMED_SCOPE_IDS = frozenset({
    "simulation.runtime-kernel",
    "simulation.scheduler-composition-implementation-conformance",
    "simulation.control-plane-gui-live-conformance",
    "historical-world.global-causal-coverage",
    "historical-world.dynamic-resolution",
    "historical-world.entity-lifecycle-lineage",
    "historical-world.semantic-continuity",
    "historical-world.harm-preserving-retention",
    "causal-model.cross-model-composition",
    "causal-model.global-boundary-closure",
    "causal-model.uncertainty-sensitivity",
    "causal-model.resolution-dependent-causal-validity",
    "causal-model.branch-comparability",
    "ehs.evidence-integrity",
    "ehs.structural-independent-review",
    "ehs.agent-model-tool-assurance",
    "ehs.incident-suspend-correct-propagation",
    "historiographical-product.claim-evidence-uncertainty-language",
    "historiographical-product.citation-rendering",
    "historiographical-product.independent-harm-review",
    "historiographical-product.revision-status",
    "historiographical-product.publication-canon-separation",
})

BLUEPRINT_NAMED_SCOPE_IDS = frozenset({
    "simulation.runtime-kernel",
    "simulation.scheduler-composition-implementation-conformance",
    "simulation.control-plane-gui-live-conformance",
    "historical-world.global-causal-coverage",
    "historical-world.dynamic-resolution",
    "historical-world.entity-lifecycle-lineage",
    "historical-world.semantic-continuity",
    "historical-world.long-horizon-evolution",
    "historical-world.harm-preserving-retention",
    "causal-model.cross-model-composition",
    "causal-model.global-boundary-closure",
    "causal-model.uncertainty-sensitivity",
    "causal-model.resolution-dependent-causal-validity",
    "causal-model.branch-comparability",
    "ehs.evidence-integrity",
    "ehs.agent-model-tool-assurance",
    "ehs.structural-independent-review",
    "historiographical-product.claim-evidence-uncertainty-language",
    "historiographical-product.citation-rendering",
    "historiographical-product.independent-harm-review",
    "historiographical-product.revision-status",
    "historiographical-product.publication-canon-separation",
})


def qualification_scope_reconciliation() -> dict[str, Any]:
    specification_text = SPEC.read_text(encoding="utf-8-sig")
    blueprint_text = BLUEPRINT.read_text(encoding="utf-8-sig")
    specification_fragments = (
        "runtime/kernel; scheduler/composition implementation conformance; live controller, Control Plane and GUI command-integrity/conformance",
        "global causal coverage; dynamic resolution; entity lifecycle/lineage; semantic continuity; harm-preserving retention",
        "alternatives, uncertainty/sensitivity, composition and stated failure envelope",
        "cross-model composition; global boundary/closure claims; resolution-dependent causal validity; branch comparability",
        "evidence integrity; structural independent review; Agent/model/tool assurance; incident/suspend/correct propagation",
        "claim-level evidence/uncertainty language; citation rendering; independent/harm review; revision status; publication/Canon separation",
    )
    blueprint_fragments = (
        "Simulation Qualification, with runtime, scheduler/composition-implementation and Control Plane/GUI live-conformance scopes",
        "semantic continuity, long-horizon and harm-preservation scopes",
        "Causal Model Qualification, with cross-model composition, boundary closure, uncertainty/sensitivity, resolution-sensitive validity and branch-comparability scopes",
        "evidence integrity, Agent/model/tool assurance and structural-independent-review scopes",
        "Historiographical Product Qualification, with exact claim/product, citation, independent/harm review, revision and publication-separation scopes",
    )
    if any(fragment not in specification_text for fragment in specification_fragments):
        raise ConformanceError("Final Specification qualification named-scope text is absent or changed")
    if any(fragment not in blueprint_text for fragment in blueprint_fragments):
        raise ConformanceError("Round-2 Blueprint qualification named-scope text is absent or changed")
    union = FINAL_SPEC_NAMED_SCOPE_IDS | BLUEPRINT_NAMED_SCOPE_IDS
    observed = {scope.scope_id for scope in SCOPES}
    if observed != union:
        raise ConformanceError(
            "strict qualification scope union is incomplete: "
            f"missing={sorted(union - observed)} extra={sorted(observed - union)}"
        )
    return {
        "authority_inference": "NONE",
        "blueprint_named_scope_ids": sorted(BLUEPRINT_NAMED_SCOPE_IDS),
        "blueprint_named_scope_count": len(BLUEPRINT_NAMED_SCOPE_IDS),
        "blueprint_only_scope_ids": sorted(BLUEPRINT_NAMED_SCOPE_IDS - FINAL_SPEC_NAMED_SCOPE_IDS),
        "blueprint_source": _artifact(BLUEPRINT, "AUTHORITATIVE_ROUND1_SOURCE"),
        "final_spec_named_scope_ids": sorted(FINAL_SPEC_NAMED_SCOPE_IDS),
        "final_spec_named_scope_count": len(FINAL_SPEC_NAMED_SCOPE_IDS),
        "final_spec_only_scope_ids": sorted(FINAL_SPEC_NAMED_SCOPE_IDS - BLUEPRINT_NAMED_SCOPE_IDS),
        "final_spec_source": _artifact(SPEC, "AUTHORITATIVE_ROUND1_SOURCE"),
        "new_primary_family_created": False,
        "reconciled_scope_count": len(union),
        "reconciled_scope_ids": sorted(union),
        "reconciliation_rule": "STRICT_UNION_NO_SCOPE_COLLAPSED_NO_NEW_PRIMARY_FAMILY",
        "status": "SOURCE_LEVEL_SCOPE_RECONCILIATION_EXPLICIT",
    }


def _sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _relative(path: Path) -> str:
    resolved = path.resolve()
    try:
        return resolved.relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return "../ROUND_1/" + resolved.relative_to(ROUND1.resolve()).as_posix()


def _artifact(path: Path, kind: str) -> dict[str, Any]:
    if not path.is_file():
        raise ConformanceError(f"missing {kind.lower()}: {_relative(path)}")
    return {
        "bytes": path.stat().st_size,
        "kind": kind,
        "path": _relative(path),
        "sha256": _sha256_file(path),
    }


def _resolve_bound_source_path(path_hint: str) -> Path:
    round1_prefix = "../ROUND_1/"
    if path_hint.startswith(round1_prefix):
        return (ROUND1 / path_hint.removeprefix(round1_prefix)).resolve()
    return (ROOT / path_hint).resolve()


def _expand_paths(paths: Iterable[str]) -> tuple[Path, ...]:
    expanded: dict[str, Path] = {}

    def bind(member: Path) -> None:
        resolved = member.resolve()
        if not resolved.is_relative_to(ROOT.resolve()):
            raise ConformanceError(f"mapped source escapes isolated Round-2 workspace: {member}")
        expanded[resolved.as_posix().casefold()] = member

    for relative in paths:
        path = ROOT / relative
        if path.is_file():
            bind(path)
        elif path.is_dir():
            for member in sorted(path.rglob("*"), key=lambda item: item.as_posix().casefold()):
                relative_parts = {part.casefold() for part in member.relative_to(path).parts}
                if (
                    member.is_file()
                    and not (relative_parts & UNBOUND_GENERATED_DIRECTORY_NAMES)
                    and not any(part.endswith(".egg-info") for part in relative_parts)
                    and member.suffix.lower() not in {".pyc", ".pdb", ".dll", ".exe"}
                ):
                    bind(member)
        else:
            raise ConformanceError(f"missing mapped path: {relative}")
    return tuple(expanded[key] for key in sorted(expanded))


def _selector_parts(selector: str) -> tuple[Path, str]:
    try:
        path_text, test_name = selector.split("::", 1)
    except ValueError as error:
        raise ConformanceError(f"invalid test selector: {selector}") from error
    return ROOT / path_text, test_name


def _python_test_execution_classnames(path: Path) -> Mapping[str, tuple[str, ...]]:
    if not path.is_file():
        raise ConformanceError(f"missing mapped test: {_relative(path)}")
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    module_name = Path(_relative(path)).with_suffix("").as_posix().replace("/", ".")
    identities: dict[str, list[str]] = {}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_"):
            identities.setdefault(node.name, []).append(module_name)
        elif isinstance(node, ast.ClassDef):
            for member in node.body:
                if isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef)) and member.name.startswith("test_"):
                    identities.setdefault(member.name, []).append(f"{module_name}.{node.name}")
    return {name: tuple(classnames) for name, classnames in identities.items()}


def _python_test_names(path: Path) -> frozenset[str]:
    return frozenset(_python_test_execution_classnames(path))


def _python_test_execution_identity(path: Path, test_name: str) -> tuple[str, str]:
    classnames = _python_test_execution_classnames(path).get(test_name, ())
    if not classnames:
        raise ConformanceError(f"mapped test function absent: {_relative(path)}::{test_name}")
    if len(classnames) != 1:
        raise ConformanceError(
            f"mapped test identity is ambiguous: {_relative(path)}::{test_name} owners={list(classnames)}"
        )
    return classnames[0], test_name


def _contains_forbidden_marker(path: Path, forbidden: re.Pattern[str]) -> bool:
    """Distinguish implementation placeholders from a fail-closed marker lexicon.

    The Control Center capture runner intentionally contains the words it must
    reject in rendered UI text.  Only that exact, closed detector declaration is
    masked; markers anywhere else (including additions outside the declaration)
    still fail conformance.
    """

    text = path.read_text(encoding="utf-8", errors="strict")
    relative = _relative(path)
    if relative == (
        "src/dotnet/ElbaWorld.ControlCenter/src/ElbaWorld.ControlCenter/"
        "Services/Diagnostics/PrincipalViewCaptureRunner.cs"
    ):
        declaration = re.search(
            r"private static readonly string\[\] PlaceholderMarkers\s*=\s*"
            r"\[\s*(?P<items>(?:\"[^\"]+\"\s*,?\s*)+)\];",
            text,
            flags=re.MULTILINE,
        )
        if declaration is None:
            raise ConformanceError("principal-view placeholder detector declaration is absent or malformed")
        markers = tuple(re.findall(r'\"([^\"]+)\"', declaration.group("items")))
        if markers != ("TODO", "PLACEHOLDER", "NOT IMPLEMENTED", "COMING SOON", "LOREM IPSUM"):
            raise ConformanceError(f"principal-view placeholder detector lexicon drifted: {markers}")
        text = text[: declaration.start()] + text[declaration.end() :]
    return forbidden.search(text) is not None


def validate_definitions() -> None:
    for path, expected_sha256 in AUTHORITATIVE_SOURCE_HASHES.items():
        if not path.is_file():
            raise ConformanceError(f"authoritative Round-1 source is missing: {_relative(path)}")
        observed_sha256 = _sha256_file(path)
        if observed_sha256 != expected_sha256:
            raise ConformanceError(
                f"authoritative Round-1 source drift: {_relative(path)} expected={expected_sha256} observed={observed_sha256}"
            )
    required_ids = {item.canonical_id for item in REQUIRED_TESTS}
    if len(required_ids) != 51 or len(required_ids) != len(REQUIRED_TESTS):
        raise ConformanceError("Section 22 mapping must contain exactly 51 unique canonical tests")
    specification_lines = SPEC.read_text(encoding="utf-8-sig").splitlines()
    try:
        section_start = next(index for index, line in enumerate(specification_lines) if line.startswith("## 22. "))
        fence_start = next(index for index in range(section_start, len(specification_lines)) if specification_lines[index].strip() == "```text")
        fence_end = next(index for index in range(fence_start + 1, len(specification_lines)) if specification_lines[index].strip() == "```")
    except StopIteration as error:
        raise ConformanceError("authoritative Section 22 named-test block is not parseable") from error
    authoritative_test_ids = {
        line.strip()
        for line in specification_lines[fence_start + 1:fence_end]
        if re.fullmatch(r"test_[a-z0-9_]+", line.strip())
    }
    if required_ids != authoritative_test_ids:
        raise ConformanceError(
            f"Section 22 mapping drift: missing={sorted(authoritative_test_ids - required_ids)} extra={sorted(required_ids - authoritative_test_ids)}"
        )
    expected_records = {"META-ARCH-001"} | {f"DEC-ARCH-{index:03d}" for index in range(1, 18)}
    observed_records = {item.record_id for item in ARCHITECTURE_RECORDS}
    if observed_records != expected_records or len(observed_records) != len(ARCHITECTURE_RECORDS):
        raise ConformanceError(f"architecture record mismatch: {sorted(expected_records ^ observed_records)}")
    all_ids = set(TEST_BINDINGS)
    mapped_architecture_tests = {
        test_id
        for record in ARCHITECTURE_RECORDS
        for test_id in record.test_ids
    }
    if not required_ids <= mapped_architecture_tests or not mapped_architecture_tests <= all_ids:
        raise ConformanceError(
            "Section 22 tests must all map to at least one architecture record: "
            f"missing={sorted(required_ids - mapped_architecture_tests)} unknown={sorted(mapped_architecture_tests - all_ids)}"
        )
    if set(FAMILY_TITLES) != {"simulation", "historical-world", "causal-model", "ehs", "historiographical-product"}:
        raise ConformanceError("qualification primary-family set drifted")
    expected_scope_counts = {"simulation": 3, "historical-world": 6, "causal-model": 5, "ehs": 4, "historiographical-product": 5}
    actual_counts = {family: sum(item.family_id == family for item in SCOPES) for family in FAMILY_TITLES}
    if actual_counts != expected_scope_counts or len({item.scope_id for item in SCOPES}) != len(SCOPES) == 23:
        raise ConformanceError(f"qualification scope mismatch: {actual_counts}")
    reconciliation = qualification_scope_reconciliation()
    if (
        reconciliation["reconciled_scope_count"] != 23
        or set(reconciliation["reconciled_scope_ids"]) != {item.scope_id for item in SCOPES}
        or reconciliation["new_primary_family_created"] is not False
        or reconciliation["authority_inference"] != "NONE"
    ):
        raise ConformanceError("qualification authority scope reconciliation is not exact")
    if len(all_ids) != len(REQUIRED_TESTS) + len(ADDITIONAL_EXACT_TESTS):
        raise ConformanceError("canonical and additional exact-test identifiers must be unique")
    for binding in TEST_BINDINGS.values():
        if not binding.selectors:
            raise ConformanceError(f"empty test mapping: {binding.canonical_id}")
        for selector in binding.selectors:
            path, name = _selector_parts(selector)
            if name not in _python_test_names(path):
                raise ConformanceError(f"mapped test function absent: {selector}")
    for selector in SUPPLEMENTAL_EXECUTION_SELECTORS:
        path, name = _selector_parts(selector)
        if name not in _python_test_names(path):
            raise ConformanceError(f"supplemental conformance test function absent: {selector}")
    for record in ARCHITECTURE_RECORDS:
        if not record.implementation_paths or not record.test_ids or not record.evidence_paths:
            raise ConformanceError(f"incomplete architecture mapping: {record.record_id}")
        unknown = set(record.test_ids) - all_ids
        if unknown:
            raise ConformanceError(f"unknown tests for {record.record_id}: {sorted(unknown)}")
        _expand_paths(record.implementation_paths)
    for scope in SCOPES:
        if scope.family_id not in FAMILY_TITLES or not scope.test_ids or not scope.evidence_paths:
            raise ConformanceError(f"incomplete qualification scope: {scope.scope_id}")
        unknown = set(scope.test_ids) - all_ids
        if unknown:
            raise ConformanceError(f"unknown scope tests for {scope.scope_id}: {sorted(unknown)}")
        _expand_paths(scope.implementation_paths)
    mapped_source_paths = set()
    for record in ARCHITECTURE_RECORDS:
        mapped_source_paths.update(_expand_paths(record.implementation_paths))
    mapped_source_paths.update(_expand_paths(COMPLETE_IMPLEMENTATION_ROOTS))
    mapped_source_paths.update(ROOT / relative for relative in COMPLETE_IMPLEMENTATION_ROOT_FILES)
    forbidden = re.compile(
        r"(?im)(?:\bTODO\b|\bFIXME\b|NotImplementedError|"
        r"pytest\.(?:skip|xfail)|pytest\.mark\.(?:skip|xfail)|"
        r"unittest\.(?:skip|expectedFailure))"
    )
    offenders = [
        _relative(path)
        for path in sorted(mapped_source_paths)
        if path.resolve() != Path(__file__).resolve()
        and path.suffix.lower() in {".py", ".cs", ".xaml", ".ps1"}
        and _contains_forbidden_marker(path, forbidden)
    ]
    if offenders:
        raise ConformanceError(f"placeholder or skipped implementation markers in mapped surface: {offenders}")
    mapped_test_paths = {
        _selector_parts(selector)[0]
        for binding in TEST_BINDINGS.values()
        for selector in binding.selectors
    }
    mapped_test_paths.update(_selector_parts(selector)[0] for selector in SUPPLEMENTAL_EXECUTION_SELECTORS)
    mapped_test_paths.update(ROOT / artifact["path"] for artifact in _complete_python_test_source_artifacts())
    test_offenders = [
        _relative(path)
        for path in sorted(mapped_test_paths)
        if forbidden.search(path.read_text(encoding="utf-8", errors="strict"))
    ]
    if test_offenders:
        raise ConformanceError(f"placeholder or skip markers in mandatory tests: {test_offenders}")


def _git(*args: str) -> str:
    command = ["git", "-c", f"safe.directory={ROOT.as_posix()}", *args]
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="strict", check=False)
    if result.returncode != 0:
        raise ConformanceError(f"git {' '.join(args)} failed: {result.stderr.strip()}")
    return result.stdout.strip()


@lru_cache(maxsize=None)
def _git_blob(ref: str, relative: str) -> bytes:
    if Path(relative).is_absolute() or ".." in Path(relative).parts:
        raise ConformanceError(f"unsafe Git blob path: {relative}")
    command = [
        "git",
        "-c",
        f"safe.directory={ROOT.as_posix()}",
        "cat-file",
        "blob",
        f"{ref}:{relative}",
    ]
    result = subprocess.run(command, cwd=ROOT, capture_output=True, check=False)
    if result.returncode != 0:
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise ConformanceError(f"Git snapshot object missing {ref}:{relative}: {detail}")
    return result.stdout


@lru_cache(maxsize=None)
def _verify_annotated_tag(tag: str, expected_commit: str, *, expected_subject: str | None = None) -> dict[str, str]:
    if _git("cat-file", "-t", tag) != "tag":
        raise ConformanceError(f"checkpoint tag is absent or not annotated: {tag}")
    commit = _git("rev-parse", f"{tag}^{{commit}}")
    if commit != expected_commit:
        raise ConformanceError(f"checkpoint commit mismatch for {tag}: expected={expected_commit} observed={commit}")
    subject = _git("show", "-s", "--format=%s", commit)
    if expected_subject is not None and subject != expected_subject:
        raise ConformanceError(f"checkpoint subject mismatch for {tag}: {subject!r}")
    tag_object = _git("rev-parse", tag)
    exact_tag_object = EXACT_HISTORICAL_TAG_OBJECTS.get(tag)
    if exact_tag_object is not None and tag_object != exact_tag_object:
        raise ConformanceError(f"historical annotated-tag object mismatch for {tag}")
    return {
        "commit": commit,
        "subject": subject,
        "tag": tag,
        "tag_object": tag_object,
        "tree": _git("rev-parse", f"{commit}^{{tree}}"),
    }


def _verify_tagged_snapshot(relative: str, tag: str, expected_commit: str) -> bytes:
    _verify_annotated_tag(tag, expected_commit)
    snapshot = _git_blob(expected_commit, relative)
    path = ROOT / relative
    if not path.is_file() or path.read_bytes() != snapshot:
        raise ConformanceError(f"working evidence is not the exact accepted tag snapshot: {relative}@{tag}")
    return snapshot


def _normalise_git_commit_time(value: str) -> str:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as error:
        raise ConformanceError(f"Git commit time is not ISO-8601: {value!r}") from error
    if parsed.tzinfo is None:
        raise ConformanceError(f"Git commit time has no offset: {value!r}")
    return parsed.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _verify_relevant_snapshot_unchanged(source_commit: str, evidence_commit: str) -> None:
    result = subprocess.run(
        [
            "git",
            "-c",
            f"safe.directory={ROOT.as_posix()}",
            "diff",
            "--quiet",
            source_commit,
            evidence_commit,
            "--",
            *RELEVANT_SOURCE_PATHS,
        ],
        cwd=ROOT,
        capture_output=True,
        check=False,
    )
    if result.returncode == 1:
        raise ConformanceError(
            "WP18 recorded evidence checkpoint changes a generation-source path after conformance execution"
        )
    if result.returncode != 0:
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise ConformanceError(f"cannot compare WP18 generation and evidence snapshots: {detail}")


def generation_source_binding(*, require_clean: bool) -> dict[str, Any]:
    """Bind generated evidence to one committed tree and a relevant clean state."""

    commit = _git("rev-parse", "HEAD")
    tree = _git("rev-parse", "HEAD^{tree}")
    status = _git(
        "status",
        "--porcelain=v1",
        "--untracked-files=all",
        "--",
        *RELEVANT_SOURCE_PATHS,
    )
    changes = tuple(line for line in status.splitlines() if line)
    if require_clean and changes:
        raise ConformanceError(
            "WP18 generation requires every relevant source path to be committed and clean: "
            + ", ".join(changes)
        )
    return {
        "commit": commit,
        "commit_time_utc": _normalise_git_commit_time(_git("show", "-s", "--format=%cI", commit)),
        "relevant_pathspec": list(RELEVANT_SOURCE_PATHS),
        "relevant_worktree_clean": not changes,
        "tree": tree,
    }


def _validate_generation_source_binding(binding: Mapping[str, Any]) -> None:
    commit = str(binding.get("commit", ""))
    tree = str(binding.get("tree", ""))
    if (
        re.fullmatch(r"[0-9a-f]{40}", commit) is None
        or re.fullmatch(r"[0-9a-f]{40}", tree) is None
        or tree != _git("rev-parse", f"{commit}^{{tree}}")
        or binding.get("commit_time_utc")
        != _normalise_git_commit_time(_git("show", "-s", "--format=%cI", commit))
        or binding.get("relevant_pathspec") != list(RELEVANT_SOURCE_PATHS)
        or binding.get("relevant_worktree_clean") is not True
    ):
        raise ConformanceError("WP18 generation-source commit/tree/time/pathspec/clean binding is invalid")


def verify_tag_chain() -> tuple[dict[str, Any], ...]:
    branch = _git("branch", "--show-current")
    if branch != "engineering/v3-complete-implementation":
        raise ConformanceError(f"unexpected implementation branch: {branch}")
    records: list[dict[str, Any]] = []
    predecessor: str | None = None
    for work_package, tag, expected_subject in WP_TAG_LEDGER:
        if _git("cat-file", "-t", tag) != "tag":
            raise ConformanceError(f"checkpoint tag is absent or not annotated: {tag}")
        tag_object = _git("rev-parse", tag)
        commit = _git("rev-parse", f"{tag}^{{commit}}")
        tree = _git("rev-parse", f"{commit}^{{tree}}")
        subject = _git("show", "-s", "--format=%s", commit)
        if subject != expected_subject:
            raise ConformanceError(f"checkpoint subject mismatch for {tag}: {subject!r}")
        if predecessor is not None:
            if predecessor == commit:
                raise ConformanceError(f"distinct work-package tags collapse onto one commit: {tag}")
            relation = subprocess.run(
                ["git", "-c", f"safe.directory={ROOT.as_posix()}", "merge-base", "--is-ancestor", predecessor, commit],
                cwd=ROOT,
                check=False,
                capture_output=True,
            )
            if relation.returncode != 0:
                raise ConformanceError(f"checkpoint order violation: {predecessor} !<= {commit}")
        records.append({
            "commit": commit,
            "commit_subject": subject,
            "tag": tag,
            "tag_object": tag_object,
            "tag_type": "annotated",
            "tree": tree,
            "work_package": work_package,
        })
        predecessor = commit
    head = _git("rev-parse", "HEAD")
    if predecessor is None or subprocess.run(
        ["git", "-c", f"safe.directory={ROOT.as_posix()}", "merge-base", "--is-ancestor", predecessor, head],
        cwd=ROOT,
        check=False,
        capture_output=True,
    ).returncode != 0:
        raise ConformanceError("WP17 checkpoint is not an ancestor of HEAD")
    return tuple(records)


def _all_test_paths() -> tuple[str, ...]:
    # WP18 is the implementation-repository conformance boundary, so the
    # executor runs every Python test family, not merely the selectors needed
    # to attest the 51 canonical Section-22 names.  Exact selector attestation
    # below still proves that none of those mandatory tests disappeared inside
    # the broader suite.
    complete_directories = (
        "tests/python/contract",
        "tests/python/conformance",
        "tests/python/integration",
        "tests/python/long_horizon",
        "tests/python/migration",
        "tests/python/reproducibility",
        "tests/python/unit",
    )
    for relative in complete_directories:
        if not (ROOT / relative).is_dir():
            raise ConformanceError(f"complete Python test family is missing: {relative}")
    return tuple(sorted(complete_directories))


def _complete_python_test_source_artifacts() -> list[dict[str, Any]]:
    sources = sorted(
        {
            path
            for relative in _all_test_paths()
            for path in (ROOT / relative).rglob("*.py")
            if path.is_file() and "__pycache__" not in path.parts
        },
        key=lambda path: _relative(path).casefold(),
    )
    return [_artifact(path, "COMPLETE_PYTHON_TEST_SOURCE") for path in sources]


def _complete_dotnet_test_source_artifacts() -> list[dict[str, Any]]:
    test_root = ROOT / "src/dotnet/ElbaWorld.ControlCenter/tests"
    if not test_root.is_dir():
        raise ConformanceError("complete .NET Control Center test root is missing")
    sources = sorted(
        {
            path
            for path in test_root.rglob("*")
            if path.is_file()
            and not ({part.casefold() for part in path.relative_to(test_root).parts} & UNBOUND_GENERATED_DIRECTORY_NAMES)
            and path.suffix.lower() in {".cs", ".csproj", ".json"}
        }
        | {
            ROOT / "Directory.Build.props",
            ROOT / "src/dotnet/ElbaWorld.ControlCenter/ElbaWorld.ControlCenter.sln",
        },
        key=lambda path: _relative(path).casefold(),
    )
    return [_artifact(path, "COMPLETE_DOTNET_TEST_SOURCE") for path in sources]


def _complete_implementation_source_artifacts() -> list[dict[str, Any]]:
    sources = set(_expand_paths(COMPLETE_IMPLEMENTATION_ROOTS))
    sources.update(ROOT / relative for relative in COMPLETE_IMPLEMENTATION_ROOT_FILES)
    return [
        _artifact(path, "COMPLETE_IMPLEMENTATION_SOURCE")
        for path in sorted(sources, key=lambda item: _relative(item).casefold())
    ]


def _artifact_set_root(artifacts: Sequence[Mapping[str, Any]]) -> str:
    return canonical_sha256([
        {"path": item["path"], "sha256": item["sha256"]}
        for item in artifacts
    ])


def _release_surface_binding(binding_id: str, selectors: Sequence[str]) -> dict[str, Any]:
    artifacts = [
        _artifact(path, "WP19_RELEASE_HANDOFF_INPUT")
        for path in _expand_paths(selectors)
    ]
    return {
        "artifact_count": len(artifacts),
        "artifact_manifest": [
            {"bytes": item["bytes"], "path": item["path"], "sha256": item["sha256"]}
            for item in artifacts
        ],
        "binding_id": binding_id,
        "root_algorithm": "RFC8785_SHA256_OF_ORDERED_PATH_SHA256_RECORDS",
        "root_sha256": _artifact_set_root(artifacts),
        "selectors": list(selectors),
    }


def build_wp19_release_handoff(
    architecture_index: Mapping[str, Any],
    subject_manifest: Mapping[str, Any],
) -> dict[str, Any]:
    dependency_selectors = (
        "uv.lock",
        "pyproject.toml",
        "global.json",
        "Directory.Packages.props",
        "Directory.Build.props",
        *sorted(
            _relative(path)
            for path in (ROOT / "src/dotnet/ElbaWorld.ControlCenter").rglob("packages.lock.json")
        ),
    )
    evidence_paths = tuple(sorted({
        path
        for record in ARCHITECTURE_RECORDS
        for path in record.evidence_paths
    } | {
        path
        for scope in SCOPES
        for path in scope.evidence_paths
    }))
    evidence_artifacts = list(_evidence_artifacts(evidence_paths))
    environment_artifacts = subject_manifest["environment"]["artifacts"]
    source = architecture_index["complete_implementation_source"]
    binding_roots = {
        "configuration_root": _release_surface_binding(
            "urn:elba:v3:release-input-root:configuration",
            WP19_CONFIGURATION_SURFACE,
        ),
        "contract_root": _release_surface_binding(
            "urn:elba:v3:release-input-root:contracts",
            ("contracts/v3",),
        ),
        "dependency_root": _release_surface_binding(
            "urn:elba:v3:release-input-root:dependencies",
            dependency_selectors,
        ),
        "environment_root": {
            "artifact_count": len(environment_artifacts),
            "binding_id": "urn:elba:v3:release-input-root:environment",
            "environment_identity_sha256": subject_manifest["environment"]["identity_sha256"],
            "manifest_path": SUBJECT_MANIFEST_PATH,
            "manifest_selector": "/environment",
            "root_algorithm": "RFC8785_SHA256_OF_ORDERED_PATH_SHA256_RECORDS",
            "root_sha256": _artifact_set_root(environment_artifacts),
        },
        "gui_root": _release_surface_binding(
            "urn:elba:v3:release-input-root:gui",
            ("src/dotnet/ElbaWorld.ControlCenter", "packaging/windows"),
        ),
        "migration_root": _release_surface_binding(
            "urn:elba:v3:release-input-root:migration",
            WP19_MIGRATION_SURFACE,
        ),
        "model_root": _release_surface_binding(
            "urn:elba:v3:release-input-root:models",
            WP19_MODEL_SURFACE,
        ),
        "python_test_root": {
            "artifact_count": architecture_index["complete_python_test_suite"]["source_count"],
            "binding_id": "urn:elba:v3:release-input-root:python-tests",
            "manifest_path": CONFORMANCE_PATH,
            "manifest_selector": "/complete_python_test_suite/source_artifacts",
            "root_algorithm": "RFC8785_SHA256_OF_ORDERED_PATH_SHA256_RECORDS",
            "root_sha256": architecture_index["complete_python_test_suite"]["source_root_sha256"],
        },
        "dotnet_test_root": {
            "artifact_count": architecture_index["dotnet_test_suite"]["source_count"],
            "binding_id": "urn:elba:v3:release-input-root:dotnet-tests",
            "manifest_path": CONFORMANCE_PATH,
            "manifest_selector": "/dotnet_test_suite/source_artifacts",
            "root_algorithm": "RFC8785_SHA256_OF_ORDERED_PATH_SHA256_RECORDS",
            "root_sha256": architecture_index["dotnet_test_suite"]["source_root_sha256"],
        },
        "source_root": {
            "artifact_count": source["source_count"],
            "binding_id": "urn:elba:v3:release-input-root:source",
            "manifest_path": CONFORMANCE_PATH,
            "manifest_selector": "/complete_implementation_source/artifacts",
            "root_algorithm": "RFC8785_SHA256_OF_ORDERED_PATH_SHA256_RECORDS",
            "root_sha256": source["source_root_sha256"],
        },
        "validated_input_evidence_root": {
            "artifact_count": len(evidence_artifacts),
            "artifact_manifest": [
                {"bytes": item["bytes"], "path": item["path"], "sha256": item["sha256"]}
                for item in evidence_artifacts
            ],
            "binding_id": "urn:elba:v3:release-input-root:validated-evidence",
            "root_algorithm": "RFC8785_SHA256_OF_ORDERED_PATH_SHA256_RECORDS",
            "root_sha256": _artifact_set_root(evidence_artifacts),
        },
    }
    return {
        "authority_effect": "NONE",
        "binding_roots": binding_roots,
        "expected_wp19_outputs": {
            name: {
                "creation_authority": "WP19_ONLY",
                "path": path,
                "status": "EXPECTED_WP19_OUTPUT_NOT_CREATED_BY_WP18",
            }
            for name, path in sorted(WP19_RELEASE_OUTPUT_PATHS.items())
        },
        "external_gates": release_boundary_record(),
        "final_evidence_index_contract": {
            "generation_phase": "WP19",
            "path": "evidence/EVIDENCE_INDEX.json",
            "preterminal_root_excludes": [
                "evidence/EVIDENCE_INDEX.json",
                WP19_RELEASE_OUTPUT_PATHS["release_candidate_manifest"],
            ],
            "release_manifest_binding_field": "evidence_preterminal_content_root_sha256",
            "required_status": "COMPLETE",
            "terminal_layer_includes": [WP19_RELEASE_OUTPUT_PATHS["release_candidate_manifest"]],
            "wp19_must_bind_preterminal_root": True,
        },
        "handoff_status": "WP19_INPUT_CONTRACT_READY_RELEASE_BLOCKED_EXTERNAL_SIGNER_AND_A0",
        "official_execution_effect": "NONE",
        "qualification_effect": "NONE",
        "release_acceptance_contract": release_acceptance_contract(),
        "required_wp19_verifications": [
            "CLEAN_CHECKOUT_BUILD_AND_TEST",
            "SOURCE_CONTRACT_MODEL_CONFIGURATION_ENVIRONMENT_DEPENDENCY_GUI_MIGRATION_ROOT_MATCH",
            "SBOM_CONTENT_AND_DEPENDENCY_CLOSURE_MATCH",
            "CONTROL_CENTER_CANDIDATE_AND_INSTALLER_HASH_MATCH",
            "ISOLATED_INSTALL_UNINSTALL_ROLLBACK_REHEARSAL_MATCH",
            "COMPLETE_EVIDENCE_INDEX_ROOT_MATCH",
            "EXTERNAL_SIGNER_AND_A0_GATES_REMAIN_FAIL_CLOSED",
        ],
        "schema": "ELBA-V3-WP18-TO-WP19-RELEASE-HANDOFF-1",
        "wp18_expected_checkpoint": {
            "commit_subject": "test(conformance): complete architecture and qualification evidence",
            "tag": "round2/wp18-conformance-complete",
            "tag_type": "annotated",
        },
    }


def validate_wp19_release_handoff(
    document: Mapping[str, Any],
    architecture_index: Mapping[str, Any],
    subject_manifest: Mapping[str, Any],
) -> None:
    expected_checks = [
        "CLEAN_CHECKOUT_BUILD_AND_TEST",
        "SOURCE_CONTRACT_MODEL_CONFIGURATION_ENVIRONMENT_DEPENDENCY_GUI_MIGRATION_ROOT_MATCH",
        "SBOM_CONTENT_AND_DEPENDENCY_CLOSURE_MATCH",
        "CONTROL_CENTER_CANDIDATE_AND_INSTALLER_HASH_MATCH",
        "ISOLATED_INSTALL_UNINSTALL_ROLLBACK_REHEARSAL_MATCH",
        "COMPLETE_EVIDENCE_INDEX_ROOT_MATCH",
        "EXTERNAL_SIGNER_AND_A0_GATES_REMAIN_FAIL_CLOSED",
    ]
    expected_root_names = {
        "configuration_root",
        "contract_root",
        "dependency_root",
        "dotnet_test_root",
        "environment_root",
        "gui_root",
        "migration_root",
        "model_root",
        "python_test_root",
        "source_root",
        "validated_input_evidence_root",
    }
    roots = document.get("binding_roots")
    expected_outputs = document.get("expected_wp19_outputs")
    if (
        document.get("schema") != "ELBA-V3-WP18-TO-WP19-RELEASE-HANDOFF-1"
        or document.get("handoff_status") != "WP19_INPUT_CONTRACT_READY_RELEASE_BLOCKED_EXTERNAL_SIGNER_AND_A0"
        or document.get("authority_effect") != "NONE"
        or document.get("qualification_effect") != "NONE"
        or document.get("official_execution_effect") != "NONE"
        or document.get("external_gates") != release_boundary_record()
        or document.get("release_acceptance_contract") != release_acceptance_contract()
        or not isinstance(roots, dict)
        or set(roots) != expected_root_names
        or not isinstance(expected_outputs, dict)
        or set(expected_outputs) != set(WP19_RELEASE_OUTPUT_PATHS)
        or document.get("required_wp19_verifications") != expected_checks
        or document.get("wp18_expected_checkpoint")
        != {
            "commit_subject": "test(conformance): complete architecture and qualification evidence",
            "tag": "round2/wp18-conformance-complete",
            "tag_type": "annotated",
        }
    ):
        raise ConformanceError("WP19 release-handoff schema, root set or external gates are inexact")
    for name, binding in roots.items():
        if (
            not isinstance(binding, dict)
            or not isinstance(binding.get("artifact_count"), int)
            or binding.get("artifact_count", 0) <= 0
            or re.fullmatch(r"[0-9a-f]{64}", str(binding.get("root_sha256", ""))) is None
        ):
            raise ConformanceError(f"WP19 release-handoff root is malformed: {name}")
        manifest = binding.get("artifact_manifest")
        if manifest is not None and (
            not isinstance(manifest, list)
            or len(manifest) != binding["artifact_count"]
            or len({item.get("path") for item in manifest if isinstance(item, dict)}) != len(manifest)
            or _artifact_set_root(manifest) != binding["root_sha256"]
        ):
            raise ConformanceError(f"WP19 release-handoff root manifest is not exact: {name}")
    if (
        roots["source_root"]["root_sha256"]
        != architecture_index["complete_implementation_source"]["source_root_sha256"]
        or roots["python_test_root"]["root_sha256"]
        != architecture_index["complete_python_test_suite"]["source_root_sha256"]
        or roots["dotnet_test_root"]["root_sha256"]
        != architecture_index["dotnet_test_suite"]["source_root_sha256"]
        or roots["environment_root"].get("environment_identity_sha256")
        != subject_manifest["environment"]["identity_sha256"]
    ):
        raise ConformanceError("WP19 release-handoff referenced roots drifted from WP18 evidence")
    for name, path in WP19_RELEASE_OUTPUT_PATHS.items():
        record = expected_outputs[name]
        if record != {
            "creation_authority": "WP19_ONLY",
            "path": path,
            "status": "EXPECTED_WP19_OUTPUT_NOT_CREATED_BY_WP18",
        }:
            raise ConformanceError(f"WP19 expected output contract is inexact: {name}")
    if document.get("final_evidence_index_contract") != {
        "generation_phase": "WP19",
        "path": "evidence/EVIDENCE_INDEX.json",
        "preterminal_root_excludes": [
            "evidence/EVIDENCE_INDEX.json",
            WP19_RELEASE_OUTPUT_PATHS["release_candidate_manifest"],
        ],
        "release_manifest_binding_field": "evidence_preterminal_content_root_sha256",
        "required_status": "COMPLETE",
        "terminal_layer_includes": [WP19_RELEASE_OUTPUT_PATHS["release_candidate_manifest"]],
        "wp19_must_bind_preterminal_root": True,
    }:
        raise ConformanceError("WP19 final evidence-index contract is inexact")


def run_mapped_tests() -> TestRun:
    scratch = ROOT / "runtime" / "scratch"
    scratch.mkdir(parents=True, exist_ok=True)
    test_paths = _all_test_paths()
    # Long-path conformance deliberately creates >500-character Windows paths.
    # Some Windows builds can spend unbounded time recursively removing those
    # names through the ordinary shutil API even though the tests use extended-
    # length paths. Retain this isolated scratch directory: runtime/scratch is
    # ignored, and avoiding automatic cleanup keeps a passed integrity test from
    # becoming a hung process or false failure.
    temporary_path = Path(tempfile.mkdtemp(prefix="wp18-conformance-", dir=scratch))
    junit_path = temporary_path / "junit.xml"
    basetemp = temporary_path / "pytest"
    command = [
        sys.executable,
        "-m",
        "pytest",
        *test_paths,
        "-q",
        "-p",
        "no:cacheprovider",
        "--basetemp",
        str(basetemp),
        "--junitxml",
        str(junit_path),
    ]
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    if not junit_path.is_file():
        tail = "\n".join((result.stdout + "\n" + result.stderr).splitlines()[-40:])
        raise ConformanceError(f"mapped pytest suite produced no JUnit report (exit {result.returncode}):\n{tail}")
    root = ET.parse(junit_path).getroot()
    suites = [root] if root.tag == "testsuite" else list(root.findall("testsuite"))
    tests = sum(int(item.attrib.get("tests", "0")) for item in suites)
    failures = sum(int(item.attrib.get("failures", "0")) for item in suites)
    errors = sum(int(item.attrib.get("errors", "0")) for item in suites)
    skipped = sum(int(item.attrib.get("skipped", "0")) for item in suites)
    passed = tests - failures - errors - skipped
    executed_selectors = {
        (
            item.attrib.get("classname", ""),
            item.attrib.get("name", "").split("[", 1)[0],
        )
        for suite in suites
        for item in suite.iter("testcase")
    }
    missing_selectors = []
    for selector in (
        *(selector for binding in REQUIRED_TESTS for selector in binding.selectors),
        *SUPPLEMENTAL_EXECUTION_SELECTORS,
    ):
        path, test_name = _selector_parts(selector)
        if _python_test_execution_identity(path, test_name) not in executed_selectors:
            missing_selectors.append(selector)
    missing_selectors.sort()
    if result.returncode != 0 or failures or errors or skipped:
        tail = "\n".join((result.stdout + "\n" + result.stderr).splitlines()[-60:])
        raise ConformanceError(
            f"mapped pytest suite failed: tests={tests} passed={passed} failures={failures} errors={errors} skipped={skipped}\n{tail}"
        )
    if missing_selectors:
        raise ConformanceError(f"mapped pytest selectors were not executed: {missing_selectors}")
    return TestRun(
        "PASS",
        passed,
        failures,
        errors,
        skipped,
        test_paths,
        "python -m pytest <ALL_PYTHON_TEST_FAMILIES> -q -p no:cacheprovider --basetemp <WP18_TEMP> --junitxml <WP18_TEMP>/junit.xml",
    )


def run_dotnet_tests() -> DotnetTestRun:
    dotnet = shutil.which("dotnet")
    if dotnet is None:
        raise ConformanceError("dotnet executable is required for the four Control Center test harnesses")
    environment = os.environ.copy()
    environment.update({
        "DOTNET_CLI_TELEMETRY_OPTOUT": "1",
        "DOTNET_NOLOGO": "1",
        "DOTNET_SKIP_FIRST_TIME_EXPERIENCE": "1",
    })
    assertions_passed = 0
    completion_markers: list[str] = []
    projects: list[str] = []
    for relative, marker in DOTNET_HARNESS_LEDGER:
        project = ROOT / relative
        if not project.is_file():
            raise ConformanceError(f"required .NET test harness is missing: {relative}")
        command = [
            dotnet,
            "run",
            "--project",
            str(project),
            "--configuration",
            "Release",
            "--no-restore",
            "--no-launch-profile",
        ]
        result = subprocess.run(
            command,
            cwd=ROOT,
            env=environment,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        output = result.stdout + "\n" + result.stderr
        if result.returncode != 0 or marker not in output:
            tail = "\n".join(output.splitlines()[-60:])
            raise ConformanceError(
                f".NET Control Center harness failed or omitted its exact completion marker: "
                f"project={relative} exit={result.returncode} marker={marker!r}\n{tail}"
            )
        assertion_count = sum(line.strip().startswith("PASS:") for line in output.splitlines())
        if assertion_count < 1:
            raise ConformanceError(f".NET Control Center harness reported no substantive assertions: {relative}")
        assertions_passed += assertion_count
        completion_markers.append(marker)
        projects.append(relative)
    return DotnetTestRun(
        status="PASS",
        harnesses_passed=len(projects),
        harnesses_failed=0,
        assertions_passed=assertions_passed,
        projects=tuple(projects),
        completion_markers=tuple(completion_markers),
        command="dotnet run --project <EACH_OF_FOUR_CONTROL_CENTER_TEST_HARNESSES> --configuration Release --no-restore --no-launch-profile",
    )


def _test_artifacts(test_ids: Iterable[str]) -> tuple[dict[str, Any], ...]:
    selectors = sorted({selector for test_id in test_ids for selector in TEST_BINDINGS[test_id].selectors})
    records = []
    for selector in selectors:
        path, name = _selector_parts(selector)
        artifact = _artifact(path, "EXECUTABLE_TEST_SOURCE")
        records.append({**artifact, "selector": name})
    return tuple(records)


@lru_cache(maxsize=1)
def _wp15_1_source_manifest_snapshot() -> tuple[dict[str, Any], ...]:
    tree_paths = _git(
        "ls-tree",
        "-r",
        "--name-only",
        WP15_1_COMMIT,
        "--",
        "src/python/elba_control",
        "tests/python/unit/control",
    ).splitlines()
    paths = {
        path
        for path in tree_paths
        if (
            path.startswith("src/python/elba_control/") and path.endswith(".py")
        ) or (
            path.startswith("tests/python/unit/control/")
            and "/" not in path[len("tests/python/unit/control/"):]
            and path.endswith(".py")
        )
    }
    paths.update({
        "tests/python/integration/test_control_plane_end_to_end.py",
        "tests/python/contract/test_command_result_write_plan_contract.py",
        "contracts/v3/operation/command-envelope.schema.json",
        "contracts/v3/operation/command-result.schema.json",
        "contracts/v3/identity/typed-ref.schema.json",
        "contracts/v3/protocol/route-catalog.json",
        "contracts/v3/protocol/error-code-catalog.json",
        "contracts/v3/fixtures/valid/operation__command-result.json",
        "contracts/v3/fixtures/invalid/operation__command-result.json",
        "contracts/v3/schema_catalog.json",
        "src/python/elba_world_runtime/generated_contracts.py",
        "src/python/elba_world_runtime/canonical_json.py",
        "src/python/elba_world_runtime/identity.py",
        "src/dotnet/ElbaWorld.ControlCenter/src/ElbaWorld.ControlCenter/Models/Generated/ContractCatalog.g.cs",
        "evidence/contracts/schema-catalog-validation.json",
        "evidence/contracts/compatibility-matrix.json",
        "tools/generate_schema_models.py",
        "tools/generate_control_conformance_evidence.py",
    })
    manifest = []
    for relative in sorted(paths):
        payload = _git_blob(WP15_1_COMMIT, relative)
        manifest.append({"bytes": len(payload), "path": relative, "sha256": _sha256_bytes(payload)})
    return tuple(manifest)


def _validate_wp15_control_evidence(relative: str, document: Mapping[str, Any]) -> None:
    expected_schema = WP15_CONTROL_EVIDENCE_SCHEMAS[relative]
    _verify_tagged_snapshot(relative, WP15_1_TAG, WP15_1_COMMIT)
    content_binding = document.get("content_binding")
    payload = dict(document)
    payload.pop("content_binding", None)
    source_manifest = _wp15_1_source_manifest_snapshot()
    source_manifest_sha256 = canonical_sha256(source_manifest)
    if len(source_manifest) != 119 or source_manifest_sha256 != "189e9ae6e5db1e6faf9321697d571ea2e09bfd911e0c6eedd5922da6bfb6ccf6":
        raise ConformanceError("WP15.1 accepted source manifest cannot be reproduced from its exact tag snapshot")
    evidence_paths = sorted(WP15_CONTROL_EVIDENCE_SCHEMAS)
    common_expected = {
        "actual_effect": "NONE",
        "authority_effect": "NONE",
        "canon_effect": "NONE",
        "evidence_kind": "WP15_CONTROL_PLANE_INTEGRATION_HARDENING",
        "official_execution_effect": "NONE",
        "qualification_effect": "NONE",
        "release_date_context": "2026-08-25",
        "remediation_effect": "NONE",
        "schema": expected_schema,
        "status": "PASS_NONOFFICIAL_CONFORMANCE",
        "work_package": "WP15.1",
    }
    test_attestation = document.get("test_attestation")
    expected_test_attestation = {
        "measured_matrix": [
            {
                "command": "python -m pytest tests/python/unit/control tests/python/integration/test_control_plane_end_to_end.py -q",
                "deselected": 0,
                "failed": 0,
                "passed": 68,
                "skipped": 0,
                "suite": "WP15_1_OWNED_CONTROL_AND_SERVER_INTEGRATION",
            },
            {
                "command": "python -m pytest tests/python/unit -q",
                "deselected": 0,
                "failed": 0,
                "passed": 213,
                "skipped": 0,
                "suite": "COMPLETE_PYTHON_UNIT_REGRESSION",
            },
            {
                "command": "python -m pytest tests/python/contract -q",
                "deselected": 0,
                "failed": 0,
                "passed": 27,
                "skipped": 0,
                "suite": "COMPLETE_PYTHON_CONTRACT_REGRESSION",
            },
            {
                "command": "python -m pytest tests/python/integration/test_control_plane_end_to_end.py -q",
                "deselected": 0,
                "failed": 0,
                "passed": 4,
                "skipped": 0,
                "suite": "CONTROL_SERVER_INTEGRATION",
            },
            {
                "command": "python -m pytest tests/python/unit/control/test_command_result_write_plan_contract.py tests/python/contract/test_command_result_write_plan_contract.py -q",
                "deselected": 0,
                "failed": 0,
                "passed": 6,
                "skipped": 0,
                "suite": "COMMAND_RESULT_SCHEMA_AND_RUNTIME",
            },
        ],
        "official_run_executed": False,
        "requalification_performed": False,
        "simulation_executed": False,
        "status": "PASS",
        "suite_counts_overlap": True,
        "total_passed": 68,
        "total_passed_semantics": "PRIMARY_OWNED_SUITE_NONADDITIVE",
    }
    if (
        any(document.get(key) != value for key, value in common_expected.items())
        or document.get("predecessor")
        != {
            "commit": WP15_COMMIT,
            "tag": WP15_TAG,
        }
        or document.get("source_file_count") != len(source_manifest)
        or document.get("source_manifest_sha256") != source_manifest_sha256
        or document.get("successor_patch_binding")
        != {
            "commit_binding": "ANNOTATED_TAG_BINDS_POST_COMMIT_TREE",
            "kind": "SOURCE_MANIFEST_CONTENT_ROOT",
            "required_checkpoint_tag": WP15_1_TAG,
            "source_manifest_sha256": source_manifest_sha256,
        }
        or document.get("supersedes")
        != {
            "artifact_paths": evidence_paths,
            "preserved_at_tag": {"commit": WP15_COMMIT, "tag": WP15_TAG},
            "work_package": "WP15",
        }
        or content_binding
        != {
            "algorithm": "SHA-256/RFC8785",
            "payload_sha256": canonical_sha256(payload),
        }
        or test_attestation != expected_test_attestation
    ):
        raise ConformanceError(f"WP15 control evidence common binding mismatch: {relative}")

    route_catalog_relative = "contracts/v3/protocol/route-catalog.json"
    route_catalog_bytes = _git_blob(WP15_1_COMMIT, route_catalog_relative)
    route_catalog = json.loads(route_catalog_bytes.decode("utf-8"))
    routes = route_catalog.get("routes") if isinstance(route_catalog, dict) else None
    if not isinstance(routes, list):
        raise ConformanceError("WP15 route catalog is not a bound route list")
    query_routes = [row for row in routes if isinstance(row, dict) and row.get("kind") == "QUERY"]
    command_routes = [row for row in routes if isinstance(row, dict) and row.get("kind") == "COMMAND"]

    if relative == "evidence/conformance/control-plane-authority.json":
        expected_route_binding = {
            "commands": len(command_routes),
            "path": route_catalog_relative,
            "queries": len(query_routes),
            "sha256": _sha256_bytes(route_catalog_bytes),
        }
        expected_doctor = {
            "comparison_counts": {"added": 0, "modified": 4, "removed": 1, "unchanged": 36},
            "drift_binding_sha256": _sha256_file(ROOT / "evidence/migrations/controller-drift-binding.json"),
            "external_authority_reconciliation_required": True,
            "live_file_count": 40,
            "qualified_file_count": 41,
            "qualified_successor": False,
            "source_drift_detected": True,
            "status": "DRIFT_CONFIRMED_NOT_A_QUALIFIED_SUCCESSOR",
        }
        if (
            document.get("protocol")
            != {"listener": False, "maximum_frame_bytes": 16_777_216, "transport": "STDIO_LENGTH_PREFIXED_UTF8"}
            or document.get("route_catalog") != expected_route_binding
            or document.get("canonical_wire_contracts")
            != ["ClientHello", "ServerHello", "Request", "Response", "CommandEnvelope", "CommandResult", "TypedRef", "ProposalEnvelope"]
            or document.get("command_security")
            != {
                "append_only_receipts": True,
                "authoritative_write_plan_result": True,
                "closed_action_map": True,
                "closed_write_plan_disposition_count": 69,
                "completion_receipt_preserves_confirmed_plan_and_validation_ref": True,
                "default_deny": True,
                "durable_idempotency": True,
                "durable_validation_receipt": True,
                "durable_validation_receipt_kind": "control.write-plan.validated",
                "exact_confirmation_binding": True,
                "expected_revision": True,
                "fresh_commit_plan_recomputation": True,
                "signature_verification": "ED25519/JCS-SHA256/v1",
            }
            or document.get("state_root_policy")
            != {
                "external_local_boundary": "EXPLICIT_FLAG_AND_OS_TEMP_ONLY",
                "protected_project_tree_allowed": False,
                "workspace_boundary": "runtime/scratch/control-plane",
            }
            or document.get("independent_status_clock_count") != 8
            or document.get("independent_frontier_count") != 8
            or document.get("controller_doctor") != expected_doctor
            or document.get("legacy_adapter_mode") != "READ_ONLY_EVIDENCE_PROJECTION"
            or document.get("ehs_execution_grant_or_veto") != "NONE"
        ):
            raise ConformanceError("WP15 control-plane authority evidence is not exact and fail-closed")

    elif relative == "evidence/conformance/successor-tranche-admission.json":
        required_bindings = [
            "execution_authority",
            "controller_runtime",
            "simulation_qualification",
            "branch",
            "run_profile",
            "input_checkpoint",
        ]
        valid_refs = document.get("valid_admission_refs")
        variants = document.get("variant_results")
        unresolved = document.get("each_unresolved_execution_binding_denies")
        expected_ignored = {
            "absent": [],
            "hash_different": ["EHS", "PUBLICATION", "SOURCE_ECOLOGY"],
            "stale": ["EHS", "SOURCE_ECOLOGY"],
            "unavailable": ["EHS", "SOURCE_ECOLOGY"],
        }
        ref_keys = {
            "artifact_path_hint",
            "object_id",
            "ref_type",
            "revision_id",
            "schema_sha256",
            "selector",
            "sha256",
            "valid_time",
        }
        refs_are_exact = isinstance(valid_refs, dict) and set(valid_refs) == set(required_bindings)
        if refs_are_exact:
            for name, ref in valid_refs.items():
                refs_are_exact = refs_are_exact and (
                    isinstance(ref, dict)
                    and set(ref) == ref_keys
                    and ref.get("ref_type") == "object"
                    and str(ref.get("object_id", "")).startswith(f"urn:elba:successor-admission:{name}:")
                    and ref.get("revision_id") == "1"
                    and ref.get("artifact_path_hint") is None
                    and ref.get("schema_sha256") is None
                    and ref.get("selector") is None
                    and ref.get("valid_time") is None
                    and re.fullmatch(r"[0-9a-f]{64}", str(ref.get("sha256", ""))) is not None
                )
        variant_hashes = {
            row.get("binding_sha256")
            for row in variants.values()
            if isinstance(variants, dict) and isinstance(row, dict)
        } if isinstance(variants, dict) else set()
        variants_are_exact = (
            isinstance(variants, dict)
            and set(variants) == set(expected_ignored)
            and len(variant_hashes) == 1
            and all(re.fullmatch(r"[0-9a-f]{64}", str(value)) is not None for value in variant_hashes)
            and all(
                variants[name].get("decision") == "ALLOW"
                and variants[name].get("ignored_non_execution_inputs") == ignored
                for name, ignored in expected_ignored.items()
            )
        )
        unresolved_are_exact = (
            isinstance(unresolved, dict)
            and set(unresolved) == set(required_bindings)
            and all(
                unresolved[name]
                == {"decision": "DENY", "reason_keys": [f"{name.upper()}_EVIDENCE_UNRESOLVED"]}
                for name in required_bindings
            )
        )
        profile_gate = document.get("nonexecution_profile_gate")
        if (
            document.get("required_bindings") != required_bindings
            or not refs_are_exact
            or not variants_are_exact
            or document.get("all_nonexecution_variants_same_binding") is not True
            or not unresolved_are_exact
            or not isinstance(profile_gate, dict)
            or profile_gate.get("simulation_progression_allowed") is not True
            or set(profile_gate.get("reason_keys", ()))
            != {
                "NON_EXECUTION_PROFILE_INFORMATIONAL:Causal Model:FAILED",
                "NON_EXECUTION_PROFILE_INFORMATIONAL:EHS:MISSING",
                "NON_EXECUTION_PROFILE_INFORMATIONAL:Historical World:SUSPENDED",
                "NON_EXECUTION_PROFILE_INFORMATIONAL:Historiographical Product:EXPIRED",
            }
            or document.get("ehs_grant_effect") != "NONE"
            or document.get("ehs_veto_effect") != "NONE"
        ):
            raise ConformanceError("WP15 successor-tranche admission evidence is not exact and non-transitive")

    elif relative == "evidence/conformance/legacy-tranche-hash-projection.json":
        legacy_bindings = {
            "tranchectl": ("HWS/tools/tranchectl/tranchectl.py", "3b446f98512ae828b973193ea70ba814f49a98c0b87d7bd1cf7f7fce11aa5253"),
            "standing_delegation": ("HWS/governance/ELBA_WORLD_MAIN_GOVERNANCE_STANDING_DELEGATION_v1.0.json", "46909f362e7f8ca4236495984942da626d0d0e187f49303f76e5296323b18af6"),
            "workflow_decision": ("Governance/Methodology/Tranche/ELBA_WORLD_PROJECT_AUTHOR_TRANCHE_WORKFLOW_DECISION_v1.0.json", "5b936557be36b6a3d7511ec7a74a80ba815fc732a7ee9a477824ea5a3a4f80ac"),
            "standing_delegation_addendum": ("Governance/Methodology/Tranche/ELBA_WORLD_MAIN_GOVERNANCE_STANDING_DELEGATION_ADDENDUM_v1.1.json", "90d98016f479ba74e28b04ba8690b52adc253c056305618388c73e3985c4c844"),
            "continuation_qualification": ("HWS/governance/ELBA_WORLD_OFFICIAL_LOCAL_CONTINUATION_AUTHORITY_QUALIFICATION_v1.0.json", "0f11006795a5a0a19ee4970ef8b26c9f1ee74ff634cbd540aca3e25b2964e48f"),
            "parent_authority": ("HWS/official_tranches/tranchectl/ELBA1890_TRANCHE_1891_03_08_001/TRANCHE_AUTHORITY.json", "0a454f3cc5d9239737b57af63d92debaab196cd6eebe9a1925e91234bc3c890f"),
            "terminal_state": ("HWS/official_tranches/tranchectl/ELBA1890_TRANCHE_1891_03_08_001/TRANCHE_STATE.json", "1542f96a8fbdbab5e2d381fcb645883bb834f0ef4a13bd76ffc83cc98db7d27e"),
        }
        members = document.get("members")
        member_map = {
            row.get("name"): row
            for row in members
            if isinstance(members, list) and isinstance(row, dict)
        } if isinstance(members, list) else {}
        members_are_exact = len(member_map) == len(legacy_bindings) and set(member_map) == set(legacy_bindings)
        for name, (source_path, digest) in legacy_bindings.items():
            row = member_map.get(name, {})
            source = (PROJECT_ROOT / source_path).resolve()
            members_are_exact = members_are_exact and (
                set(row) == {"actual_sha256", "expected_sha256", "name", "source_path", "status"}
                and row.get("source_path") == source_path
                and row.get("expected_sha256") == digest
                and row.get("actual_sha256") == digest
                and row.get("status") == "MATCH"
                and source.is_relative_to(PROJECT_ROOT)
                and source.is_file()
                and _sha256_file(source) == digest
            )
        if (
            document.get("projection_status") != "MATCH"
            or document.get("historical_only") is not True
            or document.get("reusable_authority") is not False
            or document.get("member_count") != len(legacy_bindings)
            or not members_are_exact
            or document.get("declared_hash_binding_sha256")
            != canonical_sha256({name: list(value) for name, value in legacy_bindings.items()})
        ):
            raise ConformanceError("WP15 legacy-tranche projection evidence is not exact historical-only evidence")

    elif relative == "evidence/conformance/control-command-permission-matrix.json":
        gateway_kinds = {
            "IArtifactExportService": "EXPORT",
            "IOperationsCommandGateway": "OPERATIONS",
            "ICanonDeliveryGateway": "CANON",
            "IProposalCommandGateway": "PROPOSAL",
            "IEhsCommandGateway": "EHS",
            "IGovernancePackageGateway": "GOVERNANCE",
        }
        try:
            expected_core = {
                row["command_type"]: {
                    "authority_inference_from_role_label": False,
                    "command_type": row["command_type"],
                    "default_decision": "DENY",
                    "exact_subject_lane_branch_binding_required": True,
                    "fixed_requested_action": f"CONTROL_COMMAND::{row['command_type']}",
                    "gateway": gateway_kinds[row["gateway"]],
                    "route": {"method": row["method"], "path": row["path"]},
                    "signature_required": True,
                }
                for row in command_routes
            }
            observed_matrix = {
                row["command_type"]: row
                for row in document.get("matrix", ())
                if isinstance(row, dict) and isinstance(row.get("command_type"), str)
            }
            matrix_is_exact = (
                len(observed_matrix) == len(command_routes)
                and set(observed_matrix) == set(expected_core)
                and all(
                    {key: observed_matrix[command_type].get(key) for key in expected}
                    == expected
                    and isinstance(observed_matrix[command_type].get("plan_producing_validator"), bool)
                    and observed_matrix[command_type].get("write_plan_disposition")
                    in {"AUTHORITATIVE_PLAN_REQUIRED", "ZERO_DOMAIN_WRITE", "PLAN_PRODUCING_VALIDATOR"}
                    and (
                        observed_matrix[command_type].get("commit_validation_receipt_required")
                        is (observed_matrix[command_type].get("write_plan_disposition") == "AUTHORITATIVE_PLAN_REQUIRED")
                    )
                    and (
                        observed_matrix[command_type].get("plan_producing_validator")
                        is (command_type in {"canon_delivery.validate", "governance_package.validate"})
                    )
                    and (
                        (observed_matrix[command_type].get("write_plan_disposition") == "PLAN_PRODUCING_VALIDATOR")
                        is observed_matrix[command_type].get("plan_producing_validator")
                    )
                    for command_type, expected in expected_core.items()
                )
            )
            expected_matrix = [
                {
                    "authority_inference_from_role_label": False,
                    "command_type": row["command_type"],
                    "default_decision": "DENY",
                    "exact_subject_lane_branch_binding_required": True,
                    "fixed_requested_action": f"CONTROL_COMMAND::{row['command_type']}",
                    "gateway": gateway_kinds[row["gateway"]],
                    "route": {"method": row["method"], "path": row["path"]},
                    "signature_required": True,
                }
                for row in sorted(command_routes, key=lambda item: str(item["command_type"]))
            ]
        except (KeyError, TypeError) as error:
            raise ConformanceError(f"WP15 route catalog command surface is not exact: {error}") from error
        command_actions = {
            row["command_type"]: f"CONTROL_COMMAND::{row['command_type']}"
            for row in command_routes
        }
        if (
            document.get("query_route_count") != len(query_routes)
            or document.get("command_route_count") != len(command_routes)
            or document.get("route_catalog_sha256") != _sha256_bytes(route_catalog_bytes)
            or document.get("closed_action_map_sha256") != canonical_sha256(command_actions)
            or document.get("unknown_command_policy") != "NO_CAPABILITY_FAIL_CLOSED"
            or not matrix_is_exact
        ):
            raise ConformanceError("WP15 control-command permission evidence is not an exact default-deny matrix")

    elif relative == "evidence/conformance/control-rejection-receipts.json":
        rejections = document.get("rejections")
        receipts = document.get("receipt_hash_chain")
        expected_errors = {
            "command-action-spoof": ("EW-AUTH-403-ACCESS_DENIED", "correlation-spoof"),
            "command-untrusted": ("EW-TRUST-403-SIGNER_UNTRUSTED", "correlation-untrusted"),
        }
        receipt_map: dict[str, Mapping[str, Any]] = {}
        previous: str | None = None
        receipts_are_exact = isinstance(receipts, list) and len(receipts) == 2
        if isinstance(receipts, list):
            for receipt in receipts:
                if not isinstance(receipt, dict):
                    receipts_are_exact = False
                    continue
                unsigned = {key: value for key, value in receipt.items() if key not in {"content_sha256", "signature"}}
                payload_item = receipt.get("payload")
                command_id = payload_item.get("command_id") if isinstance(payload_item, dict) else None
                receipts_are_exact = receipts_are_exact and (
                    receipt.get("receipt_version") == "3.0.0"
                    and receipt.get("kind") == "command.rejected"
                    and receipt.get("recorded_at") == "2099-01-01T00:00:00+00:00"
                    and receipt.get("previous_receipt_sha256") == previous
                    and receipt.get("content_sha256") == canonical_sha256(unsigned)
                    and receipt.get("signature") is None
                    and command_id in expected_errors
                    and payload_item.get("zero_domain_writes") is True
                    and payload_item.get("command_type") == "diagnostics_bundle.export"
                    and payload_item.get("error", {}).get("code") == expected_errors.get(command_id, (None, None))[0]
                    and receipt.get("correlation_id") == expected_errors.get(command_id, (None, None))[1]
                )
                if isinstance(command_id, str):
                    receipt_map[command_id] = receipt
                previous = str(receipt.get("content_sha256"))
        rejection_map = {
            row.get("command_id"): row
            for row in rejections
            if isinstance(rejections, list) and isinstance(row, dict)
        } if isinstance(rejections, list) else {}
        rejections_are_exact = len(rejection_map) == 2 and set(rejection_map) == set(expected_errors)
        for command_id, (error_code, correlation_id) in expected_errors.items():
            row = rejection_map.get(command_id, {})
            receipt = receipt_map.get(command_id, {})
            audit_ref = row.get("audit_receipt_ref")
            rejections_are_exact = rejections_are_exact and (
                row.get("status") == "REJECTED"
                and row.get("error_code") == error_code
                and row.get("correlation_id") == correlation_id
                and row.get("changed_destinations") == []
                and row.get("committed_revision_refs") == []
                and all(row.get(key) is None for key in ("authorization_decision_ref", "execution_ref", "outcome", "post_state_ref", "pre_state_ref", "validation_receipt_ref"))
                and isinstance(audit_ref, dict)
                and audit_ref.get("sha256") == receipt.get("content_sha256")
                and audit_ref.get("object_id") == f"urn:elba:audit-receipt:{receipt.get('content_sha256')}"
            )
        if (
            document.get("durable_idempotency_reload") != [True, True]
            or document.get("zero_domain_writes") is not True
            or not receipts_are_exact
            or set(receipt_map) != set(expected_errors)
            or not rejections_are_exact
        ):
            raise ConformanceError("WP15 rejection-receipt evidence is not exact, durable and zero-write")


@lru_cache(maxsize=1)
def _validate_wp16_evidence_closure() -> None:
    checkpoint = _verify_annotated_tag(
        WP16_TAG,
        WP16_ACCEPTANCE_COMMIT,
        expected_subject="feat(gui): implement complete V3 Control Center",
    )
    if _git("rev-parse", f"{WP16_SOURCE_COMMIT}^{{tree}}") != WP16_SOURCE_TREE:
        raise ConformanceError("WP16 implementation source tree does not match its recorded commit")
    if subprocess.run(
        ["git", "-c", f"safe.directory={ROOT.as_posix()}", "merge-base", "--is-ancestor", WP16_SOURCE_COMMIT, checkpoint["commit"]],
        cwd=ROOT,
        capture_output=True,
        check=False,
    ).returncode != 0:
        raise ConformanceError("WP16 implementation source commit is not an ancestor of its acceptance checkpoint")

    documents: dict[str, Mapping[str, Any]] = {}
    for relative in WP16_CONTROL_CENTER_EVIDENCE_PATHS:
        snapshot = _verify_tagged_snapshot(relative, WP16_TAG, WP16_ACCEPTANCE_COMMIT)
        try:
            value = json.loads(snapshot.decode("utf-8"))
        except (UnicodeError, json.JSONDecodeError) as error:
            raise ConformanceError(f"invalid WP16 accepted evidence JSON: {relative}: {error}") from error
        if not isinstance(value, dict):
            raise ConformanceError(f"WP16 accepted evidence is not an object: {relative}")
        documents[relative] = value

    manifest = documents["evidence/builds/control-center-wp16-evidence-manifest.json"]
    evidence_files = manifest.get("evidence_files")
    expected_json_members = set(WP16_CONTROL_CENTER_EVIDENCE_PATHS) - {
        "evidence/builds/control-center-wp16-evidence-manifest.json"
    }
    expected_screenshot_members = {
        f"evidence/builds/ui-screenshots/{index:02d}-{name}.png"
        for index, name in enumerate(
            (
                "overview", "world", "entities", "events", "branches", "observations",
                "questions", "submissions", "operations", "governance", "provenance", "diagnostics",
            ),
            start=1,
        )
    }
    expected_members = expected_json_members | expected_screenshot_members
    if not isinstance(evidence_files, list):
        raise ConformanceError("WP16 evidence manifest has no closed evidence-file list")
    member_paths = [row.get("path") for row in evidence_files if isinstance(row, dict)]
    if (
        manifest.get("schema") != "ELBA-V3-WP16-EVIDENCE-MANIFEST-2"
        or manifest.get("status") != "PASS_IMPLEMENTATION_ACCEPTED_EXTERNAL_RELEASE_AND_A0_GATES_UNGRANTED"
        or manifest.get("evidence_file_count") != 17
        or len(evidence_files) != 17
        or len(member_paths) != 17
        or len(set(member_paths)) != 17
        or set(member_paths) != expected_members
        or manifest.get("content_root_sha256") != canonical_sha256(evidence_files)
        or manifest.get("release_eligible") is not False
        or manifest.get("release_acceptance") != RELEASE_ACCEPTANCE_GATE
        or manifest.get("activation_gate_status") != "NOT_AUTHORIZED_IN_CURRENT_ROUND"
    ):
        raise ConformanceError("WP16 accepted evidence manifest is incomplete or not fail-closed")

    member_map = {str(row["path"]): row for row in evidence_files if isinstance(row, dict)}
    for relative, record in member_map.items():
        snapshot = _verify_tagged_snapshot(relative, WP16_TAG, WP16_ACCEPTANCE_COMMIT)
        if record != {"bytes": len(snapshot), "path": relative, "sha256": _sha256_bytes(snapshot)}:
            raise ConformanceError(f"WP16 evidence member binding mismatch: {relative}")

    common_bound_paths = (
        "evidence/builds/control-center-gui-protocol-conformance.json",
        "evidence/builds/control-center-principal-view-captures.json",
        "evidence/builds/control-center-ui-test-summary.json",
        "evidence/builds/control-center-wp16-evidence-manifest.json",
    )
    source_manifest_roots = set()
    for relative in common_bound_paths:
        document = documents[relative]
        if (
            document.get("work_package") != "WP16"
            or document.get("predecessor_commit") != WP15_1_COMMIT
            or document.get("predecessor_tag") != WP15_1_TAG
            or document.get("implementation_source_commit") != WP16_SOURCE_COMMIT
            or document.get("implementation_source_tree") != WP16_SOURCE_TREE
            or document.get("acceptance_tag") != WP16_TAG
            or document.get("authority_effect") != "NONE"
            or document.get("qualification_effect") != "NONE"
            or document.get("canon_effect") != "NONE"
            or document.get("official_run_executed") is not False
            or document.get("simulation_executed") is not False
            or document.get("requalification_performed") is not False
            or document.get("production_activation_performed") is not False
        ):
            raise ConformanceError(f"WP16 evidence authority/source binding mismatch: {relative}")
        source_manifest_roots.add(document.get("source_manifest_sha256"))
    if len(source_manifest_roots) != 1 or re.fullmatch(r"[0-9a-f]{64}", str(next(iter(source_manifest_roots), ""))) is None:
        raise ConformanceError("WP16 evidence does not share one exact source-manifest root")

    ui_summary = documents["evidence/builds/control-center-ui-test-summary.json"]
    source_manifest_document = ui_summary.get("source_manifest")
    source_manifest = source_manifest_document.get("files") if isinstance(source_manifest_document, dict) else None
    if (
        not isinstance(source_manifest_document, dict)
        or not isinstance(source_manifest, list)
        or not source_manifest
        or len({row.get("path") for row in source_manifest if isinstance(row, dict)}) != len(source_manifest)
        or source_manifest_document.get("commit") != WP16_SOURCE_COMMIT
        or source_manifest_document.get("tree") != WP16_SOURCE_TREE
        or source_manifest_document.get("file_count") != len(source_manifest)
        or source_manifest_document.get("manifest_sha256")
        != canonical_sha256({
            key: value for key, value in source_manifest_document.items()
            if key != "manifest_sha256"
        })
        or ui_summary.get("source_manifest_sha256") != source_manifest_document.get("manifest_sha256")
        or ui_summary.get("source_manifest_sha256") != next(iter(source_manifest_roots))
    ):
        raise ConformanceError("WP16 accepted source manifest is absent, duplicated or content-root inconsistent")
    for record in source_manifest:
        if not isinstance(record, dict) or not isinstance(record.get("path"), str):
            raise ConformanceError("WP16 accepted source-manifest row is malformed")
        payload = _git_blob(WP16_SOURCE_COMMIT, record["path"])
        if record != {
            "bytes": len(payload),
            "path": record["path"],
            "sha256": _sha256_bytes(payload),
        }:
            raise ConformanceError(f"WP16 source-manifest snapshot drift: {record['path']}")

    build = documents["evidence/builds/control-center-build.json"]
    gui = documents["evidence/builds/control-center-gui-protocol-conformance.json"]
    install = documents["evidence/builds/control-center-install-rehearsal.json"]
    candidate_hashes = {
        build.get("candidate_sha256"), gui.get("candidate_sha256"),
        install.get("candidate_sha256"), manifest.get("candidate_sha256"),
    }
    if (
        candidate_hashes != {"d2ff11c9763543e342b81719972d21620b1e68073f9ce5816320853b0a2a7ae6"}
        or any(
            document.get("implementation_source_commit") != WP16_SOURCE_COMMIT
            or document.get("implementation_source_tree") != WP16_SOURCE_TREE
            or document.get("predecessor_commit") != WP15_1_COMMIT
            or document.get("predecessor_tag") != WP15_1_TAG
            or document.get("acceptance_tag") != WP16_TAG
            for document in (build, install)
        )
        or build.get("status") != "PASS_WITH_EXTERNAL_RELEASE_BLOCKERS"
        or build.get("signature_status") != "UNSIGNED_DEVELOPMENT_CANDIDATE"
        or build.get("activation_authorized") is not False
        or install.get("status") != "PASS"
        or any(install.get(key) != "PASS" for key in ("install", "rollback", "uninstall"))
        or install.get("production_write") is not False
        or install.get("production_pointer_changed") is not False
        or install.get("A0") is not False
    ):
        raise ConformanceError("WP16 candidate/build/install evidence is not one exact nonactivated acceptance subject")

    capture_document = documents["evidence/builds/control-center-principal-view-captures.json"]
    captures = capture_document.get("captures")
    if (
        capture_document.get("status") != "PASS_TWELVE_REAL_PRODUCTION_VIEWS_CAPTURED"
        or capture_document.get("capture_count") != 12
        or not isinstance(captures, list)
        or len(captures) != 12
        or {row.get("path") for row in captures if isinstance(row, dict)} != expected_screenshot_members
        or len({row.get("route") for row in captures if isinstance(row, dict)}) != 12
        or any(
            not isinstance(row, dict)
            or row.get("pixel_width") != 1600
            or row.get("pixel_height") != 1000
            or row.get("nonblank") is not True
            or row.get("nonidentical") is not True
            or row.get("placeholder_free") is not True
            or row.get("bytes") != member_map.get(str(row.get("path")), {}).get("bytes")
            or row.get("sha256") != member_map.get(str(row.get("path")), {}).get("sha256")
            for row in captures
        )
    ):
        raise ConformanceError("WP16 principal-view capture closure is incomplete")
    if (
        gui.get("status") != "PASS_NONOFFICIAL_EXACT_PROTOCOL_CONFORMANCE"
        or gui.get("release_eligible") is not False
        or ui_summary.get("status") != "PASS_NONOFFICIAL_GUI_ACCEPTANCE"
        or ui_summary.get("total_assertions_passed") != 294
    ):
        raise ConformanceError("WP16 GUI protocol/UI acceptance evidence is incomplete")


@lru_cache(maxsize=None)
def _historical_evidence_snapshot_binding(relative: str) -> tuple[str, str]:
    commit = _git("log", "-1", "--format=%H", "--", relative)
    if re.fullmatch(r"[0-9a-f]{40}", commit) is None:
        raise ConformanceError(f"historical evidence has no committed provenance: {relative}")
    checkpoint = _accepted_checkpoint_commits().get(commit)
    if checkpoint is None:
        raise ConformanceError(f"historical evidence origin commit has no accepted WP checkpoint: {relative}:{commit}")
    origin_package, tag, expected_subject = checkpoint
    if _git("cat-file", "-t", tag) != "tag":
        raise ConformanceError(f"historical evidence checkpoint tag is absent or not annotated: {tag}")
    if _git("show", "-s", "--format=%s", commit) != expected_subject:
        raise ConformanceError(f"historical evidence checkpoint subject drift: {tag}")
    snapshot = _git_blob(commit, relative)
    if (ROOT / relative).read_bytes() != snapshot:
        raise ConformanceError(f"evidence is not the exact {origin_package} tag snapshot: {relative}")
    return commit, origin_package


@lru_cache(maxsize=1)
def _accepted_checkpoint_commits() -> Mapping[str, tuple[str, str, str]]:
    records: dict[str, tuple[str, str, str]] = {}
    for package, tag, expected_subject in WP_TAG_LEDGER:
        result = subprocess.run(
            ["git", "-c", f"safe.directory={ROOT.as_posix()}", "rev-parse", f"{tag}^{{commit}}"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="strict",
            check=False,
        )
        if result.returncode == 0:
            records[result.stdout.strip()] = (package, tag, expected_subject)
    return records


def _historical_evidence_source_commit(relative: str, document: Mapping[str, Any]) -> str | None:
    work_package = document.get("work_package")
    if not isinstance(work_package, str) or work_package == "WP15.1":
        return None
    commit, _ = _historical_evidence_snapshot_binding(relative)
    return commit


def _validate_evidence_document(path: Path) -> Mapping[str, Any]:
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ConformanceError(f"invalid evidence JSON {_relative(path)}: {error}") from error
    if not isinstance(document, dict):
        raise ConformanceError(f"evidence object is not a JSON object: {_relative(path)}")

    relative = _relative(path)
    expected_statuses = {
        "evidence/migrations/controller-drift-binding.json": "DRIFT_CONFIRMED_NOT_A_QUALIFIED_SUCCESSOR",
        "evidence/migrations/europe1890-hws35-mapping-preflight.json": "PASS_DRAFT_MAPPING_PREFLIGHT_NOT_MIGRATED_WORLD_ACCEPTANCE",
        "evidence/migrations/legacy-replay-regression.json": "BOUND_PREEXISTING_REPLAY_PASS_NOT_REEXECUTED",
        "evidence/tests/nonofficial-e2e-summary.json": "PASS_I4_INTEGRATION_ACCEPTED_NONOFFICIAL",
    }
    expected_status = expected_statuses.get(relative)
    if relative.startswith("evidence/conformance/") and relative not in {
        CONFORMANCE_PATH,
        REPRODUCIBILITY_PATH,
    }:
        expected_status = "PASS_NONOFFICIAL_CONFORMANCE"
    if expected_status is not None and document.get("status") != expected_status:
        raise ConformanceError(
            f"evidence status mismatch for {relative}: expected {expected_status!r}, got {document.get('status')!r}"
        )

    historical_source_commit = _historical_evidence_source_commit(relative, document)
    source_bindings = document.get("artifact_source_hashes")
    if source_bindings is not None:
        if not isinstance(source_bindings, dict) or source_bindings.get("hash_algorithm") != "SHA-256":
            raise ConformanceError(f"evidence source bindings are malformed: {relative}")
        declared_source_root = source_bindings.get("source_set_sha256")
        source_root_payload = dict(source_bindings)
        source_root_payload.pop("source_set_sha256", None)
        if (
            not isinstance(declared_source_root, str)
            or declared_source_root != canonical_sha256(source_root_payload)
        ):
            raise ConformanceError(f"evidence source-set identity mismatch: {relative}")
        bound_records: list[Mapping[str, Any]] = []

        def collect_artifact_records(value: Any) -> None:
            if isinstance(value, dict):
                if {"bytes", "kind", "path", "sha256"} <= set(value):
                    bound_records.append(value)
                else:
                    for child in value.values():
                        collect_artifact_records(child)
            elif isinstance(value, list):
                for child in value:
                    collect_artifact_records(child)

        collect_artifact_records(source_bindings)
        if not bound_records:
            raise ConformanceError(f"evidence has no exact source artifacts: {relative}")
        allowed_roots = (ROOT.resolve(), ROUND1.resolve())
        for record in bound_records:
            path_hint = record.get("path")
            if not isinstance(path_hint, str) or not path_hint:
                raise ConformanceError(f"evidence source artifact has no path: {relative}")
            source_path = _resolve_bound_source_path(path_hint)
            if not any(source_path.is_relative_to(allowed) for allowed in allowed_roots):
                raise ConformanceError(f"evidence source artifact escapes approved inputs: {relative}:{path_hint}")
            if historical_source_commit is not None and source_path.is_relative_to(ROOT.resolve()):
                snapshot = _git_blob(historical_source_commit, _relative(source_path))
                source_matches = (
                    record.get("bytes") == len(snapshot)
                    and record.get("sha256") == _sha256_bytes(snapshot)
                )
            else:
                source_matches = (
                    source_path.is_file()
                    and record.get("bytes") == source_path.stat().st_size
                    and record.get("sha256") == _sha256_file(source_path)
                )
            if not source_matches:
                raise ConformanceError(f"evidence source artifact drift: {relative}:{path_hint}")
        verification_result = source_bindings.get("verification_result")
        if verification_result is not None and (
            not isinstance(verification_result, dict)
            or verification_result.get("status") != "PASS"
            or not isinstance(verification_result.get("passed"), int)
            or verification_result.get("passed", 0) <= 0
            or verification_result.get("failed") != 0
            or verification_result.get("errors") != 0
        ):
            raise ConformanceError(f"evidence-bound test execution is not an exact zero-failure PASS: {relative}")

    prohibited_true_authority_fields = (
        "official_run_performed",
        "simulation_performed",
        "qualification_performed",
        "requalification_performed",
        "official",
        "qualification_granted",
        "activation_authorized",
        "production_write",
        "actual_mutated",
        "canon_mutated",
        "publication_performed",
        "production_pointer_changed",
        "A0",
        "official_execution_performed",
        "official_execution_authorized",
        "activation_performed",
        "publication_authorized",
        "canon_admitted",
        "actual_replaced",
    )
    prohibited_set = {item.casefold() for item in prohibited_true_authority_fields}
    escalated: list[str] = []

    def find_escalation(value: Any, pointer: str = "") -> None:
        if isinstance(value, dict):
            for key, child in value.items():
                child_pointer = f"{pointer}/{key}"
                if str(key).casefold() in prohibited_set and child is True:
                    escalated.append(child_pointer)
                find_escalation(child, child_pointer)
        elif isinstance(value, list):
            for index, child in enumerate(value):
                find_escalation(child, f"{pointer}/{index}")

    find_escalation(document)
    if escalated:
        raise ConformanceError(f"evidence claims unauthorized authority effects in {relative}: {escalated}")

    if relative in WP16_CONTROL_CENTER_EVIDENCE_PATHS:
        _validate_wp16_evidence_closure()
    elif relative in CONTROL_PLANE_EVIDENCE_PATHS:
        _validate_wp15_control_evidence(relative, document)
    elif relative == "evidence/migrations/controller-drift-binding.json":
        counts = document.get("counts")
        files = document.get("files")
        doctor = document.get("doctor_source_drift_detection")
        successor = document.get("qualification_successor_semantics")
        current_import = json.loads(
            (ROOT / "migrations/import-manifests/current-controller-source.json").read_text(encoding="utf-8")
        )
        qualification_import = json.loads(
            (ROOT / "migrations/import-manifests/controller-activation-evidence.json").read_text(encoding="utf-8")
        )
        exact_counts = {"added": 0, "modified": 4, "removed": 1, "unchanged": 36}
        allowed_classifications = {
            "CONFIRMED_DEFECT",
            "POTENTIAL_MATERIAL_CHANGE",
            "NONMATERIAL_CHANGE",
            "PROVENANCE_UNRESOLVED",
        }
        if (
            document.get("schema") != "ELBA-V3-LEGACY-CONTROLLER-DRIFT-BINDING-1"
            or counts != exact_counts
            or document.get("qualified_file_count") != 41
            or document.get("current_file_count") != 40
            or not isinstance(files, list)
            or len(files) != 41
            or {status: sum(row.get("status") == status.upper() for row in files) for status in exact_counts} != exact_counts
            or any(row.get("classification") not in allowed_classifications for row in files)
            or document.get("current_inventory_sha256") != current_import.get("manifest", {}).get("sha256")
            or document.get("qualification_evidence_zip_sha256") != qualification_import.get("content_sha256")
            or doctor != {
                "classification": "CONFIRMED_DEFECT",
                "compares_live_source_tree": False,
                "compares_qualification_subject": False,
                "reads_project_inventory": False,
            }
            or not isinstance(successor, dict)
            or successor.get("automatic_successor_clause_found") is not False
            or successor.get("current_inventory_rebinding_hits") != []
            or successor.get("classification") != "PROVENANCE_UNRESOLVED"
            or successor.get("external_status") != "EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED"
            or document.get("official_execution_admission_impact") != "POTENTIAL_MATERIAL_CHANGE"
            or document.get("remediation_performed") is not False
            or document.get("requalification_performed") is not False
        ):
            raise ConformanceError("legacy controller drift evidence is not the exact 41-to-40 non-successor finding")
        current_records = {
            row["path"]: (row["bytes"], row["sha256"])
            for row in current_import.get("files", ())
        }
        observed_current_records = {
            row["path"]: (row["current_bytes"], row["current_sha256"])
            for row in files
            if row.get("status") != "REMOVED"
        }
        if current_records != observed_current_records:
            raise ConformanceError("legacy controller drift rows do not bind the imported current 40-file subject")
        for row in files:
            status = row["status"]
            qualified = (row.get("qualified_bytes"), row.get("qualified_sha256"))
            current = (row.get("current_bytes"), row.get("current_sha256"))
            valid = (
                (status == "UNCHANGED" and qualified == current and qualified[0] is not None)
                or (status == "MODIFIED" and qualified != current and None not in (*qualified, *current))
                or (status == "REMOVED" and qualified[0] is not None and current == (None, None))
                or (status == "ADDED" and qualified == (None, None) and current[0] is not None)
            )
            if not valid:
                raise ConformanceError(f"legacy controller drift row semantics are invalid: {row.get('path')}")
    elif relative == "evidence/migrations/europe1890-hws35-mapping-preflight.json":
        _verify_tagged_snapshot(relative, WP03_TAG, WP03_COMMIT)
        historical_catalog = json.loads(_git_blob(WP03_COMMIT, "contracts/v3/schema_catalog.json").decode("utf-8"))
        source_hashes = {
            "capability_sha256": "f0ac5c258612ae2cdbb14ef8febcd6e33649f7eb557250836ffe7aa9bdd0880d",
            "source_checkpoint_sha256": "2af580449ccb623ef29aece11a67abedf30e76bde73fa1e7e1d6bc1e1c5d4fde",
            "source_state_sha256": "948fb1489743f743c62f3a834a2cf82fa16dfc1f3265ed0adabcb7c166f6cd19",
            "source_state_canonical_sha256": "57630f0e8781274d8b34e1d5c0796ebcd8236dc727ee7e60aee28f552ed4b32b",
        }
        exact_mapping_statuses = {
            "ehs-v1-object-map.json": "MECHANICAL_IMPORT_BINDING_NOT_RESEARCH_ADJUDICATION",
            "europe1890-actor-agency-map.json": "MECHANICAL_IMPORT_BINDING_NOT_HISTORICAL_ASSERTION",
            "europe1890-country-entity-facets.json": "MECHANICAL_IMPORT_BINDING_NOT_HISTORICAL_ASSERTION",
            "europe1890-legacy-id-map.json": "MECHANICAL_IMPORT_BINDING_NOT_HISTORICAL_ASSERTION",
            "europe1890-relation-map.json": "MECHANICAL_IMPORT_BINDING_NOT_HISTORICAL_ASSERTION",
        }
        coverage = document.get("field_coverage")
        mapping = document.get("mapping_coverage")
        parity = document.get("wheel_installed_source_parity")
        identities = document.get("proposed_identities")
        adapter_records = document.get("adapter_artifacts")
        if (
            document.get("schema") != "ELBA-V3-EUROPE1890-HWS35-MAPPING-PREFLIGHT-1"
            or any(document.get(key) != value for key, value in source_hashes.items())
            or document.get("official") is not False
            or document.get("integrated_migration_accepted") is not False
            or document.get("schema_catalog_sha256")
            != historical_catalog["catalog_sha256"]
            or document.get("migration_plan_sha256")
            != _sha256_bytes(_git_blob(WP03_COMMIT, "migrations/plans/europe1890-hws35-to-world-v3.json"))
            or document.get("migration_tool_sha256")
            != _sha256_bytes(_git_blob(WP03_COMMIT, "tools/migrate_europe1890_hws35_to_v3.py"))
            or document.get("preflight_generator_sha256")
            != _sha256_bytes(_git_blob(WP03_COMMIT, "tools/generate_legacy_preflight_evidence.py"))
            or not isinstance(coverage, dict)
            or coverage.get("country_count") != 64
            or coverage.get("actor_count") != 233
            or coverage.get("agency_episode_count") != 233
            or coverage.get("unaccounted_top_level_keys") != []
            or set(coverage.get("source_top_level_keys", ()))
            != set(coverage.get("accounted_top_level_keys", {}))
            or mapping != {
                "actor_ids": 233,
                "agency_registry_objects": 999,
                "country_facets": 64,
                "country_ids": 64,
                "relations": 17,
            }
            or document.get("mapping_statuses") != exact_mapping_statuses
            or not isinstance(parity, dict)
            or parity.get("status") != "PASS"
            or parity.get("wheel_sha256") != "466fe279754241be69dabe3b816c9e69d70a3c2a6ed20623d691a5683e8144f2"
            or parity.get("added") != []
            or parity.get("changed") != []
            or parity.get("removed") != []
            or parity.get("execution_performed") is not False
            or not isinstance(identities, dict)
            or identities.get("lane") != "DERIVED_NONOFFICIAL_MIGRATION"
            or not document.get("proposed_loss_ledger")
            or not isinstance(adapter_records, list)
            or not adapter_records
            or not isinstance(document.get("adapter_boundary_test"), dict)
        ):
            raise ConformanceError("Europe-1890 migration evidence is not an exact nonofficial path-preservation preflight")
        for record in (*adapter_records, document.get("adapter_boundary_test", {})):
            bound_path = str(record.get("path", ""))
            snapshot = _git_blob(WP03_COMMIT, bound_path)
            if (
                record.get("sha256") != _sha256_bytes(snapshot)
                or ("bytes" in record and record.get("bytes") != len(snapshot))
            ):
                raise ConformanceError(f"Europe-1890 migration evidence source drift: {record.get('path')}")
    elif relative == "evidence/migrations/legacy-replay-regression.json":
        qualification_import = json.loads(
            (ROOT / "migrations/import-manifests/controller-activation-evidence.json").read_text(encoding="utf-8")
        )
        if (
            document.get("schema") != "ELBA-V3-LEGACY-REPLAY-REGRESSION-EVIDENCE-1"
            or document.get("qualification_evidence_zip_sha256") != qualification_import.get("content_sha256")
            or document.get("recorded_exit_code") != 0
            or document.get("legacy_execution_performed_by_round2") is not False
            or document.get("simulation_performed_by_round2") is not False
            or any(
                not re.fullmatch(r"[0-9a-f]{64}", str(document.get(key, "")))
                for key in ("process_record_sha256", "stdout_sha256")
            )
        ):
            raise ConformanceError("legacy replay evidence is not an exact bound preexisting PASS/nonexecution record")
    elif relative == "evidence/builds/control-center-build.json":
        required = {
            "configuration": "Release",
            "signature_status": "UNSIGNED_DEVELOPMENT_CANDIDATE",
            "activation_authorized": False,
            "production_write": False,
            "deterministic_archive_metadata": True,
        }
        mismatches = {key: (value, document.get(key)) for key, value in required.items() if document.get(key) != value}
        if mismatches or not re.fullmatch(r"[0-9a-f]{64}", str(document.get("candidate_sha256", ""))):
            raise ConformanceError(f"Control Center build evidence is not an exact nonactivated Release candidate: {mismatches}")
    elif relative == "evidence/builds/control-center-install-rehearsal.json":
        required = {
            "install": "PASS",
            "rollback": "PASS",
            "uninstall": "PASS",
            "production_write": False,
            "production_pointer_changed": False,
            "A0": False,
        }
        mismatches = {key: (value, document.get(key)) for key, value in required.items() if document.get(key) != value}
        if mismatches:
            raise ConformanceError(f"Control Center isolated install rehearsal is not PASS/nonactivated: {mismatches}")
    elif relative == "evidence/tests/nonofficial-e2e-summary.json":
        required = {
            "gate": "I4_INTEGRATION_ACCEPTED",
            "authority_effect": "NONE",
            "official": False,
            "qualification_granted": False,
            "requalification_performed": False,
            "actual_mutated": False,
            "canon_mutated": False,
            "publication_performed": False,
        }
        mismatches = {key: (value, document.get(key)) for key, value in required.items() if document.get(key) != value}
        protected = document.get("protected_roots", {})
        containment = document.get("failure_containment", {})
        containment_required = {
            "all_outputs_disposable": True,
            "diagnostic_zero_write": True,
            "protected_hash_size_mtime_verified": True,
            "old_actual_canon_ehs_run_tranche_gui_artifacts_changed": False,
        }
        containment_mismatches = {
            key: (value, containment.get(key) if isinstance(containment, dict) else None)
            for key, value in containment_required.items()
            if not isinstance(containment, dict) or containment.get(key) != value
        }
        if (
            mismatches
            or containment_mismatches
            or not isinstance(protected, dict)
            or protected.get("protected_equality") is not True
        ):
            raise ConformanceError(
                "WP17 E2E evidence is not exact, protected and nonofficial: "
                f"fields={mismatches} containment={containment_mismatches}"
            )
    elif relative in EHS_WORKFLOW_EVIDENCE_PATHS:
        schema_by_path = {
            "evidence/conformance/ehs-workflow.json": "ELBA-V3-EHS-WORKFLOW-CONFORMANCE-1",
            "evidence/conformance/ehs-reviewer-independence-matrix.json": "ELBA-V3-EHS-REVIEWER-INDEPENDENCE-MATRIX-1",
            "evidence/conformance/ehs-agent-provenance-sample.json": "ELBA-V3-EHS-AGENT-PROVENANCE-SAMPLE-1",
            "evidence/conformance/ehs-dependency-propagation-graph.json": "ELBA-V3-EHS-DEPENDENCY-PROPAGATION-GRAPH-1",
        }
        dependency = document.get("dependency_binding")
        authority = document.get("authority")
        authority_required = {
            "classification": "NONOFFICIAL_IMPLEMENTATION_EVIDENCE",
            "authority_inference": "NO_AUTHORITY_INFERRED",
            "grants_official_execution": False,
            "grants_activation": False,
            "grants_canon": False,
            "grants_publication": False,
            "grants_qualification": False,
            "requalification_performed": False,
            "simulation_performed": False,
            "official_run_performed": False,
        }
        if (
            document.get("schema") != schema_by_path[relative]
            or document.get("work_package") != "WP14"
            or not isinstance(dependency, dict)
            or dependency.get("exact_predecessor_tag") != "round2/wp13-observation-boundary-complete"
            or dependency.get("completion_tag_candidate") != "round2/wp14-ehs-complete"
            or dependency.get("predecessor_verified_as_ancestor") is not True
            or not isinstance(authority, dict)
            or any(authority.get(key) != value for key, value in authority_required.items())
        ):
            raise ConformanceError(f"WP14 EHS evidence boundary mismatch: {relative}")
        if relative == "evidence/conformance/ehs-workflow.json":
            required_chain = {
                "RESEARCH_CHARTER",
                "RESEARCH_QUESTION",
                "CANONICAL_OBSERVATION_BINDING",
                "EVIDENCE_ADMISSION",
                "EVIDENCE_ITEM",
                "CLAIM_EVIDENCE_LINK",
                "CLAIM",
                "HYPOTHESIS",
                "CAUSAL_EXPLANATION",
                "COUNTERFACTUAL_COMPARISON",
                "IMMUTABLE_REVIEW_SUBMISSION",
                "STRUCTURAL_INDEPENDENCE_ASSESSMENT",
                "SIGNED_REVIEW_ASSIGNMENT",
                "REVIEW_REPORT",
                "AUTHORIZED_ADJUDICATION",
                "CLOSED_REVIEW_RECORD",
                "SYNTHESIS",
                "REVISION_AND_DEPENDENCY_IMPACT",
                "HISTORIOGRAPHICAL_PRODUCT_CANDIDATE",
            }
            if not required_chain <= set(document.get("workflow_chain", ())):
                raise ConformanceError("WP14 EHS workflow evidence omits a governed chain stage")
        elif relative == "evidence/conformance/ehs-reviewer-independence-matrix.json":
            expected_matrix = {
                "DISTINCT_FROZEN_PACKET_NO_DECLARED_CONFLICT": "PASS",
                "SAME_REVIEWER_AGENT_INSTANCE": "FAIL",
                "SAME_REVIEWER_PRINCIPAL": "FAIL",
                "SHARED_MUTABLE_SESSION": "FAIL",
                "SHARED_MUTABLE_MEMORY_OR_SCRATCH": "FAIL",
                "PACKET_HASH_OR_SUBMISSION_BINDING_MISMATCH": "FAIL",
                "UNKNOWN_CONFLICT_DECLARATION": "UNRESOLVED",
                "DIRECT_ORGANIZATIONAL_OR_PERSONNEL_CONFLICT": "FAIL",
                "PROHIBITED_MODEL_OR_PROVIDER_OVERLAP": "FAIL",
                "MISSING_INDEPENDENT_PERMISSION_OR_EXECUTION_PROVENANCE": "UNRESOLVED",
            }
            observed_matrix = {
                row.get("case"): row.get("expected")
                for row in document.get("matrix", ())
                if isinstance(row, dict)
            }
            if (
                document.get("structural_not_persona_only") is not True
                or len(document.get("matrix", ())) != len(expected_matrix)
                or observed_matrix != expected_matrix
            ):
                raise ConformanceError("WP14 reviewer-independence evidence is not structurally fail-closed")
        elif relative == "evidence/conformance/ehs-agent-provenance-sample.json":
            sample = document.get("sample")
            required_provenance = {
                "activity_plan",
                "agent_identity",
                "provider_identity",
                "model_revision_or_digest",
                "system_prompt",
                "instruction_bundles",
                "input_bundle",
                "tool_registry_and_policy",
                "tool_invocations",
                "permission_snapshot",
                "agent_outputs",
                "agent_run",
                "retry",
                "credentials",
            }
            prohibited_capabilities = {
                "WORLD_TRUTH_READ",
                "ACTUAL_WRITE",
                "CANON_WRITE",
                "SIMULATION_CONTROL",
                "REROLL",
                "QUALIFICATION_SIGN",
                "PUBLICATION_SIGN",
            }
            if (
                not isinstance(sample, dict)
                or set(sample) != required_provenance
                or document.get("sample_sha256") != canonical_sha256(sample)
                or set(document.get("prohibited_capabilities", ())) != prohibited_capabilities
            ):
                raise ConformanceError("WP14 Agent provenance evidence is incomplete or unbound")
        else:
            graph = document.get("graph")
            if (
                not isinstance(graph, dict)
                or document.get("graph_sha256") != canonical_sha256(graph)
                or graph.get("old_objects_rewritten") is not False
                or graph.get("canonical_revision_impact_emitted") is not True
                or graph.get("change_and_replacement_refs_preserved_in_provenance") is not True
                or graph.get("material_change_result", {}).get("PRODUCT_REVISION") != "SUSPENDED"
            ):
                raise ConformanceError("WP14 dependency-propagation evidence is incomplete or unbound")
    return document


def _evidence_artifacts(paths: Iterable[str]) -> tuple[dict[str, Any], ...]:
    artifacts = []
    for relative in sorted(set(paths)):
        path = ROOT / relative
        _validate_evidence_document(path)
        artifacts.append(_artifact(path, "EVIDENCE_OBJECT"))
    return tuple(artifacts)


def build_architecture_index(
    tag_chain: Sequence[Mapping[str, Any]],
    test_run: TestRun,
    dotnet_test_run: DotnetTestRun,
    generation_source: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    if generation_source is None:
        generation_source = generation_source_binding(require_clean=False)
    mappings = []
    for record in ARCHITECTURE_RECORDS:
        mappings.append({
            "architecture_record": record.record_id,
            "evidence_objects": list(_evidence_artifacts(record.evidence_paths)),
            "evidence_validation": "EXACT_NONOFFICIAL_STATUS_AND_AUTHORITY_BOUNDARY_PASS",
            "executable_tests": [
                {
                    "canonical_test_id": test_id,
                    "selectors": list(TEST_BINDINGS[test_id].selectors),
                }
                for test_id in record.test_ids
            ],
            "implementation_artifacts": [_artifact(path, "IMPLEMENTATION_ARTIFACT") for path in _expand_paths(record.implementation_paths)],
            "normative_surface": record.normative_surface,
            "status": "PASS_NONOFFICIAL_CONFORMANCE",
        })
    complete_test_sources = _complete_python_test_source_artifacts()
    complete_dotnet_test_sources = _complete_dotnet_test_source_artifacts()
    complete_implementation_sources = _complete_implementation_source_artifacts()
    authority_gate = {
        "activation": "NOT_AUTHORIZED_IN_CURRENT_ROUND",
        "canon": "NOT_AUTHORIZED_IN_CURRENT_ROUND",
        "deployment_ready": False,
        "external_authority_reconciliation": "EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED",
        "official_execution": "NOT_AUTHORIZED_IN_CURRENT_ROUND",
        "publication": "NOT_AUTHORIZED_IN_CURRENT_ROUND",
        "q0_qualification_ready": "QUALIFICATION_CANDIDATE_PACKAGE_COMPLETE",
        "q1_qualification_granted": "NOT_AUTHORIZED_IN_CURRENT_ROUND",
        "qualification_performed": False,
        "release_acceptance": RELEASE_ACCEPTANCE_GATE,
        "signed_qualification_envelope_issued": False,
        "signed_release_candidate_available": False,
        "requalification_performed": False,
    }
    scope_conformance = [
        {
            "evidence_objects": list(_evidence_artifacts(scope.evidence_paths)),
            "evidence_validation": "EXACT_NONOFFICIAL_STATUS_AND_AUTHORITY_BOUNDARY_PASS",
            "executable_tests": [
                {
                    "canonical_test_id": test_id,
                    "selectors": list(TEST_BINDINGS[test_id].selectors),
                }
                for test_id in scope.test_ids
            ],
            "implementation_artifacts": [
                _artifact(path, "SCOPE_IMPLEMENTATION_ARTIFACT")
                for path in _expand_paths(scope.implementation_paths)
            ],
            "scope_id": scope.scope_id,
            "status": "PASS_NONOFFICIAL_SCOPE_CONFORMANCE",
            "test_execution_status": test_run.status,
        }
        for scope in SCOPES
    ]
    return {
        "architecture_records": mappings,
        "authority_gate": authority_gate,
        "candidate_plan": [
            {
                "family_id": scope.family_id,
                "primary_family": FAMILY_TITLES[scope.family_id],
                "scope_id": scope.scope_id,
                "status": "CANDIDATE",
            }
            for scope in SCOPES
        ],
        "complete_python_test_suite": {
            "source_artifacts": complete_test_sources,
            "source_count": len(complete_test_sources),
            "source_root_sha256": _artifact_set_root(complete_test_sources),
            "status": "ALL_FAMILIES_EXECUTED_ZERO_SKIP",
        },
        "complete_implementation_source": {
            "artifacts": complete_implementation_sources,
            "source_count": len(complete_implementation_sources),
            "source_root_sha256": _artifact_set_root(complete_implementation_sources),
            "status": "EXACT_CANDIDATE_IMPLEMENTATION_BOUND",
        },
        "determinism": {
            "canonical_identity_profile": "RFC8785/SHA-256",
            "filesystem_mtime_used": False,
            "volatile_test_duration_embedded": False,
            "volatile_test_timestamp_embedded": False,
        },
        "dotnet_test_execution": dotnet_test_run.to_dict(),
        "dotnet_test_suite": {
            "source_artifacts": complete_dotnet_test_sources,
            "source_count": len(complete_dotnet_test_sources),
            "source_root_sha256": _artifact_set_root(complete_dotnet_test_sources),
            "status": "ALL_FOUR_HARNESSES_EXECUTED_ZERO_SKIP",
        },
        "evidence_semantics": {
            "acceptance_evidence_status_checked": True,
            "authority_escalation_fields_fail_closed": True,
            "hash_only_evidence_acceptance": False,
        },
        "generator": _artifact(Path(__file__), "EVIDENCE_GENERATOR"),
        "generation_source": dict(generation_source),
        "official_run_performed": False,
        "qualification_scope_reconciliation": qualification_scope_reconciliation(),
        "qualification_transitivity": "PROHIBITED",
        "release_boundary": release_boundary_record(),
        "required_test_mapping": [
            {
                "canonical_test_id": binding.canonical_id,
                "selectors": list(binding.selectors),
                "source_artifacts": list(_test_artifacts((binding.canonical_id,))),
                "status": "PASS",
            }
            for binding in REQUIRED_TESTS
        ],
        "additional_exact_test_mapping": [
            {
                "exact_test_id": binding.canonical_id,
                "selectors": list(binding.selectors),
                "source_artifacts": list(_test_artifacts((binding.canonical_id,))),
                "status": "PASS",
            }
            for binding in ADDITIONAL_EXACT_TESTS
        ],
        "round1_authority_sources": [_artifact(SPEC, "AUTHORITATIVE_ROUND1_SOURCE"), _artifact(BLUEPRINT, "AUTHORITATIVE_ROUND1_SOURCE")],
        "schema": "ELBA-V3-WP18-ARCHITECTURE-CONFORMANCE-INDEX-1",
        "simulation_performed": False,
        "status": "PASS_NONOFFICIAL_ARCHITECTURE_CONFORMANCE",
        "scope_conformance": scope_conformance,
        "test_execution": test_run.to_dict(),
        "version": SCHEMA_VERSION,
        "wp_checkpoint_chain": list(tag_chain),
        "work_package": "WP18",
    }


def _environment_record() -> dict[str, Any]:
    lock_paths = [
        "uv.lock",
        "pyproject.toml",
        "global.json",
        "Directory.Packages.props",
        "Directory.Build.props",
    ]
    lock_paths.extend(sorted(_relative(path) for path in (ROOT / "src/dotnet/ElbaWorld.ControlCenter").rglob("packages.lock.json")))
    artifacts = [_artifact(ROOT / path, "ENVIRONMENT_BINDING") for path in lock_paths]
    python_executable = Path(sys.executable)
    artifacts.append({
        "bytes": python_executable.stat().st_size,
        "kind": "TOOLCHAIN_EXECUTABLE",
        "path": "toolchain/python-executable",
        "sha256": _sha256_file(python_executable),
    })
    base_python_executable = Path(getattr(sys, "_base_executable", sys.executable))
    artifacts.append({
        "bytes": base_python_executable.stat().st_size,
        "kind": "TOOLCHAIN_BASE_EXECUTABLE",
        "path": "toolchain/python-base-executable",
        "sha256": _sha256_file(base_python_executable),
    })
    dotnet_value = shutil.which("dotnet")
    if dotnet_value is None:
        raise ConformanceError("dotnet executable is required for the exact WP18 environment binding")
    dotnet_executable = Path(dotnet_value)
    artifacts.append({
        "bytes": dotnet_executable.stat().st_size,
        "kind": "TOOLCHAIN_EXECUTABLE",
        "path": "toolchain/dotnet-executable",
        "sha256": _sha256_file(dotnet_executable),
    })
    dotnet_version_result = subprocess.run(
        [dotnet_value, "--version"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="strict",
        check=False,
    )
    if dotnet_version_result.returncode != 0 or not dotnet_version_result.stdout.strip():
        raise ConformanceError(f"dotnet version binding failed: {dotnet_version_result.stderr.strip()}")
    machine = platform.machine()
    operating_system = platform.system()
    if operating_system != "Windows" or machine.casefold() not in {"amd64", "x86_64"}:
        raise ConformanceError(
            f"WP18 environment is outside the approved Windows x64 boundary: os={operating_system!r} machine={machine!r}"
        )
    toolchain = {
        "dotnet_sdk_version": dotnet_version_result.stdout.strip(),
        "machine": machine,
        "operating_system": operating_system,
        "operating_system_release": platform.release(),
        "python_cache_tag": sys.implementation.cache_tag,
        "python_implementation": sys.implementation.name,
        "python_version": platform.python_version(),
    }
    identity_payload = {
        "artifacts": artifacts,
        "platform_boundary": "WINDOWS_X64_ROUND2_LOCKED_BUILD",
        "toolchain": toolchain,
    }
    return {
        "artifacts": artifacts,
        "environment_id": "urn:elba:v3:environment:round2-candidate",
        "identity_sha256": canonical_sha256(identity_payload),
        "platform_boundary": "WINDOWS_X64_ROUND2_LOCKED_BUILD",
        "status": "CANDIDATE_ONLY",
        "toolchain": toolchain,
    }


def _selected_ref(object_id: str, manifest_path: str, selector: str, value: Any, revision: str = SCHEMA_VERSION) -> dict[str, Any]:
    return {
        "artifact_path_hint": manifest_path,
        "object_id": object_id,
        "ref_type": "object",
        "revision_id": revision,
        "schema_sha256": None,
        "selector": selector,
        "sha256": canonical_sha256(value),
        "valid_time": None,
    }


def _artifact_ref(path: str, *, object_id: str | None = None) -> dict[str, Any]:
    resolved = ROOT / path
    if path.startswith("evidence/") and resolved.suffix.lower() == ".json":
        _validate_evidence_document(resolved)
    artifact = _artifact(resolved, "BOUND_ARTIFACT")
    return {
        "artifact_path_hint": path,
        "object_id": object_id or f"urn:elba:v3:artifact:{path}",
        "ref_type": "artifact",
        "revision_id": artifact["sha256"],
        "schema_sha256": None,
        "selector": None,
        "sha256": artifact["sha256"],
        "valid_time": None,
    }


def _generated_artifact_ref(path: str, data: bytes, *, object_id: str) -> dict[str, Any]:
    """Bind an in-memory generated artifact without mutating the workspace."""
    digest = _sha256_bytes(data)
    return {
        "artifact_path_hint": path,
        "object_id": object_id,
        "ref_type": "artifact",
        "revision_id": digest,
        "schema_sha256": None,
        "selector": None,
        "sha256": digest,
        "valid_time": None,
    }


def build_subject_manifest(generation_source: Mapping[str, Any] | None = None) -> dict[str, Any]:
    if generation_source is None:
        generation_source = generation_source_binding(require_clean=False)
    environment = _environment_record()
    authority_boundary = {
        "authority_effect": "NONE",
        "external_authority_reconciliation": "EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED",
        "q1_status": "NOT_AUTHORIZED_IN_CURRENT_ROUND",
        "qualification_performed": False,
        "requalification_performed": False,
    }
    assessor_boundary = {
        "assessor_identity": "EXTERNAL_ASSESSOR_IDENTITY_UNRECONCILED_LOCALLY",
        "conflict_disclosure_status": "EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED",
        "independence_class": "UNASSESSED_EXTERNAL_AUTHORITY_REQUIRED",
        "status": "EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED",
    }
    issuer = {
        "identity": "urn:elba:v3:tool:architecture-conformance:v1",
        "role": "CANDIDATE_EVIDENCE_ASSEMBLER_ONLY",
        "authority_effect": "NONE",
    }
    successor = {
        "identity": "urn:elba:v3:qualification-successor:unresolved",
        "status": "EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED",
    }
    validity_boundary = {
        "candidate_evidence_validity": "EXACT_BINDINGS_ONLY",
        "external_authority_validity_events": "EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED",
        "grants_qualification_validity": False,
    }
    status_transition_boundary = {
        "authority_effect": "NONE",
        "status": "CANDIDATE_ASSEMBLED_NO_AUTHORITY_TRANSITION_PERFORMED",
    }
    subjects = []
    for scope in SCOPES:
        artifacts = [_artifact(path, "QUALIFICATION_SUBJECT_ARTIFACT") for path in _expand_paths(scope.implementation_paths)]
        tests = list(_test_artifacts(scope.test_ids))
        subject_value = {
            "artifacts": artifacts,
            "family_id": scope.family_id,
            "scope_id": scope.scope_id,
            "tests": tests,
        }
        subjects.append({
            **subject_value,
            "subject_id": f"urn:elba:v3:qualification-subject:{scope.scope_id}",
            "subject_sha256": canonical_sha256(subject_value),
        })
    return {
        "assessor_boundary": assessor_boundary,
        "authority_boundary": authority_boundary,
        "environment": environment,
        "generation_source": dict(generation_source),
        "issuer": issuer,
        "release_boundary": release_boundary_record(),
        "schema": "ELBA-V3-WP18-QUALIFICATION-SUBJECT-MANIFEST-1",
        "status_transition_boundary": status_transition_boundary,
        "subjects": subjects,
        "successor_boundary": successor,
        "validity_boundary": validity_boundary,
        "version": SCHEMA_VERSION,
    }


def _profile_document(family_id: str, authority_ref: Mapping[str, Any]) -> dict[str, Any]:
    family_scopes = tuple(scope for scope in SCOPES if scope.family_id == family_id)
    progression_blocking = family_id == "simulation"
    document = {
        "acceptance_criteria": [
            {
                "acceptance_rule": "ALL_MAPPED_TESTS_AND_EVIDENCE_PASS_FOR_EXACT_SCOPE",
                "criterion_id": f"{scope.scope_id}.mapped-conformance",
                "criterion_revision": SCHEMA_VERSION,
                "scope_id": scope.scope_id,
            }
            for scope in family_scopes
        ],
        "authority_ref": dict(authority_ref),
        "failure_effects": [
            {
                "affected_scope": {"scope_id": scope.scope_id},
                "authority_ref": dict(authority_ref),
                "effect": "LIMIT_EXACT_NAMED_SCOPE_AND_CLAIMS",
                "finding_class": "SCOPE_CONFORMANCE_FAILURE",
                "progression_blocking": False,
            }
            for scope in family_scopes
        ] + ([{
            "affected_scope": {"family_id": family_id, "exact_subject_required": True},
            "authority_ref": dict(authority_ref),
            "effect": "SIMULATION_PROGRESSION_MAY_BE_DENIED_ONLY_BY_SEPARATELY_AUTHORIZED_EXACT_EXECUTION_QUALIFICATION",
            "finding_class": "EXECUTION_INVALID_TECHNICAL_INTEGRITY_OR_STATE_CORRUPTION",
            "progression_blocking": True,
        }] if progression_blocking else []),
        "intended_uses": [scope.intended_use for scope in family_scopes],
        "primary_family": [FAMILY_TITLES[family_id]],
        "profile_id": f"urn:elba:v3:qualification-profile:{family_id}",
        "requalification_triggers": [
            {
                "affected_scope": {"scope_id": scope.scope_id},
                "trigger_id": f"{scope.scope_id}.exact-binding-drift",
                "trigger_condition": "SUBJECT_DEPENDENCY_ENVIRONMENT_SCOPE_CRITERIA_OR_EVIDENCE_HASH_CHANGED",
            }
            for scope in family_scopes
        ],
        "status": "CANDIDATE",
        "subject_types": [scope.scope_id for scope in family_scopes],
    }
    # A profile family ID is stable, but a profile revision must never identify
    # two different criteria/authority/failure-policy byte sets.  Derive the
    # immutable revision from every non-self field instead of reusing the
    # document schema version as a mutable semantic revision.
    document["profile_revision"] = canonical_sha256(document)
    return document


def _profile_file(family_id: str, document: Mapping[str, Any]) -> str:
    digest = _sha256_bytes(_json_bytes(document))
    return f"evidence/qualification-candidates/profiles/profile-{family_id}-{digest[:16]}.json"


def build_profiles(subject_manifest: Mapping[str, Any]) -> tuple[dict[str, Any], ...]:
    authority_ref = _selected_ref(
        "urn:elba:v3:authority:external-qualification:unresolved",
        SUBJECT_MANIFEST_PATH,
        "/authority_boundary",
        subject_manifest["authority_boundary"],
    )
    return tuple(_profile_document(family_id, authority_ref) for family_id in FAMILY_TITLES)


def _candidate_failure_effects(scope: ScopeDefinition, authority_ref: Mapping[str, Any]) -> list[dict[str, Any]]:
    effects = [{
        "affected_scope": {"scope_id": scope.scope_id},
        "authority_ref": dict(authority_ref),
        "effect": "CANDIDATE_OR_SCOPE_CLAIM_IS_NOT_ACCEPTED; NO_OTHER_SCOPE_IS_CHANGED",
        "finding_class": "CANDIDATE_NOT_GRANTED_OR_SCOPE_CONFORMANCE_FAILURE",
        "progression_blocking": False,
    }]
    if scope.family_id == "simulation":
        effects.append({
            "affected_scope": {"scope_id": scope.scope_id, "exact_subject_required": True},
            "authority_ref": dict(authority_ref),
            "effect": "MAY_BLOCK_ONLY_AFTER_A_SEPARATELY_AUTHORIZED_EXACT_SIMULATION_QUALIFICATION_DECISION",
            "finding_class": "EXECUTION_INVALID_TECHNICAL_INTEGRITY_OR_STATE_CORRUPTION",
            "progression_blocking": True,
        })
    return effects


def build_candidates(
    architecture_index: Mapping[str, Any],
    architecture_index_bytes: bytes,
    subject_manifest: Mapping[str, Any],
    profiles: Sequence[Mapping[str, Any]],
    profile_paths: Sequence[str],
) -> tuple[dict[str, Any], ...]:
    by_scope = {item["scope_id"]: item for item in subject_manifest["subjects"]}
    subject_indexes = {item["scope_id"]: index for index, item in enumerate(subject_manifest["subjects"])}
    by_family = {family_id: (profile, path) for family_id, profile, path in zip(FAMILY_TITLES, profiles, profile_paths)}
    environment_ref = _selected_ref(
        subject_manifest["environment"]["environment_id"],
        SUBJECT_MANIFEST_PATH,
        "/environment",
        subject_manifest["environment"],
    )
    authority_ref = _selected_ref(
        "urn:elba:v3:authority:external-qualification:unresolved",
        SUBJECT_MANIFEST_PATH,
        "/authority_boundary",
        subject_manifest["authority_boundary"],
    )
    assessor_ref = _selected_ref(
        "urn:elba:v3:assessor:external:unresolved",
        SUBJECT_MANIFEST_PATH,
        "/assessor_boundary",
        subject_manifest["assessor_boundary"],
    )
    issuer_ref = _selected_ref(
        subject_manifest["issuer"]["identity"],
        SUBJECT_MANIFEST_PATH,
        "/issuer",
        subject_manifest["issuer"],
    )
    successor_ref = _selected_ref(
        subject_manifest["successor_boundary"]["identity"],
        SUBJECT_MANIFEST_PATH,
        "/successor_boundary",
        subject_manifest["successor_boundary"],
    )
    validity_ref = _selected_ref(
        "urn:elba:v3:qualification-validity:external:unresolved",
        SUBJECT_MANIFEST_PATH,
        "/validity_boundary",
        subject_manifest["validity_boundary"],
    )
    status_transition_ref = _selected_ref(
        "urn:elba:v3:qualification-transition:candidate-assembly",
        SUBJECT_MANIFEST_PATH,
        "/status_transition_boundary",
        subject_manifest["status_transition_boundary"],
    )
    release_ref = _selected_ref(
        "urn:elba:v3:release-boundary:external-signing-and-activation:unresolved",
        SUBJECT_MANIFEST_PATH,
        "/release_boundary",
        subject_manifest["release_boundary"],
    )
    del architecture_index_bytes  # candidates bind selected scope values, never the global index bytes
    scope_conformance_indexes = {
        item["scope_id"]: index
        for index, item in enumerate(architecture_index["scope_conformance"])
    }
    scope_conformance_by_id = {
        item["scope_id"]: item
        for item in architecture_index["scope_conformance"]
    }
    issued_at = str(architecture_index["generation_source"]["commit_time_utc"])
    spec_ref = {
        "artifact_path_hint": "../ROUND_1/ELBA_WORLD_V3_FINAL_ENGINEERING_SPECIFICATION_v1.0.md",
        "object_id": "urn:elba:v3:specification:final-engineering:v1",
        "ref_type": "artifact",
        "revision_id": SCHEMA_VERSION,
        "schema_sha256": None,
        "selector": "/18/qualification-architecture",
        "sha256": _sha256_file(SPEC),
        "valid_time": None,
    }
    blueprint_ref = {
        "artifact_path_hint": "../ROUND_1/ELBA_WORLD_V3_ROUND2_IMPLEMENTATION_BLUEPRINT_v1.0.md",
        "object_id": "urn:elba:v3:specification:round2-implementation-blueprint:v1",
        "ref_type": "artifact",
        "revision_id": SCHEMA_VERSION,
        "schema_sha256": None,
        "selector": "/WP18/architecture-conformance-long-horizon-qualification-candidates",
        "sha256": _sha256_file(BLUEPRINT),
        "valid_time": None,
    }
    scope_reconciliation = architecture_index["qualification_scope_reconciliation"]
    if scope_reconciliation != qualification_scope_reconciliation():
        raise ConformanceError("architecture qualification scope reconciliation drifted during candidate assembly")
    candidates = []
    for scope in SCOPES:
        subject = by_scope[scope.scope_id]
        profile, profile_path = by_family[scope.family_id]
        profile_ref = {
            "artifact_path_hint": profile_path,
            "object_id": profile["profile_id"],
            "ref_type": "object",
            "revision_id": profile["profile_revision"],
            "schema_sha256": None,
            "selector": None,
            "sha256": _sha256_bytes(_json_bytes(profile)),
            "valid_time": None,
        }
        subject_ref = _selected_ref(
            subject["subject_id"],
            SUBJECT_MANIFEST_PATH,
            f"/subjects/{subject_indexes[scope.scope_id]}",
            subject,
        )
        scope_conformance_value = scope_conformance_by_id[scope.scope_id]
        scope_conformance_selector = f"/scope_conformance/{scope_conformance_indexes[scope.scope_id]}"
        scope_conformance_ref = _selected_ref(
            f"urn:elba:v3:evidence:wp18:scope-conformance:{scope.scope_id}",
            CONFORMANCE_PATH,
            scope_conformance_selector,
            scope_conformance_value,
        )
        test_result_ref = _selected_ref(
            f"urn:elba:v3:evidence:wp18:scope-test-execution:{scope.scope_id}",
            CONFORMANCE_PATH,
            f"{scope_conformance_selector}/executable_tests",
            scope_conformance_value["executable_tests"],
        )
        evidence_refs = [_artifact_ref(path) for path in scope.evidence_paths]
        scope_authority_refs = [
            source_ref
            for source_ids, source_ref in (
                (FINAL_SPEC_NAMED_SCOPE_IDS, spec_ref),
                (BLUEPRINT_NAMED_SCOPE_IDS, blueprint_ref),
            )
            if scope.scope_id in source_ids
        ]
        if not scope_authority_refs:
            raise ConformanceError(f"qualification scope has no authoritative named-scope source: {scope.scope_id}")
        scope_test_source_paths = sorted({
            selector.split("::", 1)[0]
            for test_id in scope.test_ids
            for selector in TEST_BINDINGS[test_id].selectors
        })
        dependency_refs = [
            _artifact_ref(path)
            for path in sorted({artifact["path"] for artifact in subject["artifacts"] + subject["tests"]})
        ] + evidence_refs + [scope_conformance_ref, *scope_authority_refs] + (
            [release_ref]
            if scope.scope_id == "simulation.control-plane-gui-live-conformance"
            else []
        )
        criterion = {
            "acceptance_rule": {
                "operator": "ALL",
                "required_status": "PASS",
                "test_ids": list(scope.test_ids),
            },
            "criterion_id": f"{scope.scope_id}.mapped-conformance",
            "authority_source_refs": scope_authority_refs,
            "criterion_ref": scope_authority_refs[0],
            "criterion_revision": SCHEMA_VERSION,
            "required_evidence_refs": evidence_refs + [scope_conformance_ref, test_result_ref],
        }
        candidate = {
            "acceptance_criteria": [criterion],
            "assessor": {
                "conflict_disclosure_refs": [assessor_ref],
                "identity_ref": assessor_ref,
                "independence_assessment_ref": assessor_ref,
                "independence_class": "UNASSESSED_EXTERNAL_AUTHORITY_REQUIRED",
            },
            "assessor_ref": assessor_ref,
            "assumptions": [
                {"assumption_id": "exact-hash-bindings-remain-unchanged", "status": "REQUIRES_RECHECK_AT_EXTERNAL_ASSESSMENT"},
                {"assumption_id": "nonofficial-test-evidence-only", "status": "BOUND"},
                {
                    "assumption_id": "round1-authority-named-scope-reconciliation",
                    "authority_inference": scope_reconciliation["authority_inference"],
                    "blueprint_named_scope_count": scope_reconciliation["blueprint_named_scope_count"],
                    "blueprint_named_scope_ids": scope_reconciliation["blueprint_named_scope_ids"],
                    "final_spec_named_scope_count": scope_reconciliation["final_spec_named_scope_count"],
                    "final_spec_named_scope_ids": scope_reconciliation["final_spec_named_scope_ids"],
                    "new_primary_family_created": scope_reconciliation["new_primary_family_created"],
                    "reconciled_scope_count": scope_reconciliation["reconciled_scope_count"],
                    "reconciliation_rule": scope_reconciliation["reconciliation_rule"],
                    "scope_source_membership": {
                        "blueprint": scope.scope_id in BLUEPRINT_NAMED_SCOPE_IDS,
                        "final_spec": scope.scope_id in FINAL_SPEC_NAMED_SCOPE_IDS,
                    },
                    "status": "BOUND",
                },
            ],
            "authority_ref": authority_ref,
            "claims_excluded": list(scope.claims_excluded),
            "claims_permitted": list(scope.claims_permitted),
            "dependency_refs": dependency_refs,
            "environment_ref": environment_ref,
            "evidence_refs": evidence_refs + [scope_conformance_ref],
            "failure_effects": _candidate_failure_effects(scope, authority_ref),
            "independence_assessment_ref": assessor_ref,
            "intended_use": {"candidate_only": True, "description": scope.intended_use, "official_use_authorized": False},
            "issued_at": issued_at,
            "issuer_ref": issuer_ref,
            "known_limitations": [
                "External assessor identity, independence, conflicts and qualification authority are unresolved in this round.",
                "Mapped tests are synthetic, migration, nonofficial integration, deterministic or engineering-conformance evidence; they are not historical trajectory truth or calibrated probability.",
                "The 23 candidate scopes are the strict union of the Final Specification and Round-2 Blueprint named scope sets; no scope is collapsed, no new primary family is created, and no authority is inferred.",
            ] + ([
                "The signing implementation and verification pipeline is an engineering surface only; no external signing identity/tool is available, so signed release and deployment readiness remain blocked.",
            ] if scope.scope_id == "simulation.control-plane-gui-live-conformance" else []),
            "limitations": [
                "Q1 qualification, requalification, activation, official execution, Canon and publication are not authorized in the current round.",
            ],
            "profile_ref": profile_ref,
            "requalification_triggers": [
                {
                    "affected_scope": {"scope_id": scope.scope_id},
                    "detection_evidence_refs": dependency_refs,
                    "trigger_condition": {"any_exact_binding_changed": list(CANDIDATE_EXACT_BINDING_DIMENSIONS)},
                    "trigger_id": f"{scope.scope_id}.exact-binding-drift",
                }
            ],
            "revocation_conditions": [{
                "authority_ref": authority_ref,
                "condition": {"condition_id": "separately-authorized-revocation-of-this-exact-subject-scope"},
                "evidence_refs": [],
            }],
            "scope": {"family_id": scope.family_id, "primary_family": FAMILY_TITLES[scope.family_id], "scope_id": scope.scope_id, "title": scope.title},
            "status": "CANDIDATE",
            "status_transition_refs": [status_transition_ref],
            "subject_ref": subject_ref,
            "supersession_conditions": [{
                "authority_ref": authority_ref,
                "condition": {"condition_id": "explicit-exact-qualified-successor-only", "inheritance": False},
                "evidence_refs": [],
                "successor_ref": successor_ref,
            }],
            "suspension_conditions": [{
                "authority_ref": authority_ref,
                "condition": {"condition_id": "material-exact-binding-or-integrity-change", "affected_scope": scope.scope_id},
                "evidence_refs": dependency_refs,
            }],
            "test_evidence_refs": [test_result_ref] + [_artifact_ref(path) for path in scope_test_source_paths],
            "uncertainty_quantification": {
                "limitations": [
                    {"limitation_id": "not-calibrated-historical-probability"},
                    {"limitation_id": "external-assessment-not-performed"},
                ],
                "method_refs": scope_authority_refs,
                "source_scope_authority_refs": scope_authority_refs,
                "result_refs": evidence_refs,
                "status": "ENGINEERING_EVIDENCE_ONLY",
            },
            "valid_from": issued_at,
            "valid_until": None,
            "validity_event_refs": [validity_ref],
        }
        # The candidate identity and revision are derived from every exact
        # non-self field, not merely from the runtime subject.  Changes to use,
        # criteria, evidence, assessor/authority, UQ, claims, validity, failure,
        # revocation, supersession or requalification conditions therefore
        # create a distinct immutable candidate revision.
        identity = canonical_sha256(candidate)
        candidate["candidate_id"] = f"urn:elba:v3:qualification-candidate:{scope.scope_id}:{identity}"
        candidate["revision_id"] = identity
        candidates.append(candidate)
    return tuple(candidates)


def _candidate_file(candidate: Mapping[str, Any]) -> str:
    scope_id = str(candidate["scope"]["scope_id"])
    slug = re.sub(r"[^a-z0-9]+", "-", scope_id.lower()).strip("-")
    digest = _sha256_bytes(_json_bytes(candidate))
    return f"evidence/qualification-candidates/candidate-{slug}-{digest[:16]}.json"


def validate_candidate_documents(profiles: Sequence[Mapping[str, Any]], candidates: Sequence[Mapping[str, Any]]) -> None:
    if len(profiles) != 5 or {tuple(item["primary_family"]) for item in profiles} != {(title,) for title in FAMILY_TITLES.values()}:
        raise ConformanceError("qualification profile primary-family set is not exact")
    if any(item["status"] != "CANDIDATE" for item in profiles):
        raise ConformanceError("a qualification profile is not candidate-only")
    for profile in profiles:
        profile_identity_payload = {
            key: value
            for key, value in profile.items()
            if key != "profile_revision"
        }
        if profile["profile_revision"] != canonical_sha256(profile_identity_payload):
            raise ConformanceError(f"qualification profile revision is not content-bound: {profile['profile_id']}")
    if len(candidates) != 23 or {item["scope"]["scope_id"] for item in candidates} != {item.scope_id for item in SCOPES}:
        raise ConformanceError("qualification candidate scope set is not exact")
    for candidate in candidates:
        if candidate["status"] != "CANDIDATE" or candidate["intended_use"]["official_use_authorized"] is not False:
            raise ConformanceError(f"candidate authority escalation: {candidate['candidate_id']}")
        if not any("No signed release, deployment readiness" in claim for claim in candidate.get("claims_excluded", ())):
            raise ConformanceError(f"candidate omits the external release-signing boundary: {candidate['candidate_id']}")
        scope_id = candidate.get("scope", {}).get("scope_id")
        release_dependency_ids = [
            ref.get("object_id")
            for ref in candidate.get("dependency_refs", ())
            if isinstance(ref, dict)
            and ref.get("object_id") == "urn:elba:v3:release-boundary:external-signing-and-activation:unresolved"
        ]
        if scope_id == "simulation.control-plane-gui-live-conformance":
            if (
                not any(
                    "no external signing identity/tool is available" in limitation
                    for limitation in candidate.get("known_limitations", ())
                )
                or release_dependency_ids
                != ["urn:elba:v3:release-boundary:external-signing-and-activation:unresolved"]
            ):
                raise ConformanceError(f"Control Plane/GUI candidate omits the signing gate: {candidate['candidate_id']}")
        elif release_dependency_ids:
            raise ConformanceError(f"release-signing gate leaked into an unrelated candidate: {candidate['candidate_id']}")
        identity_payload = {
            key: value
            for key, value in candidate.items()
            if key not in {"candidate_id", "revision_id"}
        }
        expected_identity = canonical_sha256(identity_payload)
        if (
            candidate["revision_id"] != expected_identity
            or candidate["candidate_id"]
            != f"urn:elba:v3:qualification-candidate:{candidate['scope']['scope_id']}:{expected_identity}"
        ):
            raise ConformanceError(f"candidate exact-record identity mismatch: {candidate['candidate_id']}")
        family = candidate["scope"]["family_id"]
        blocking = [item for item in candidate["failure_effects"] if item["progression_blocking"]]
        if family == "simulation":
            if len(blocking) != 1 or blocking[0]["finding_class"] != "EXECUTION_INVALID_TECHNICAL_INTEGRITY_OR_STATE_CORRUPTION":
                raise ConformanceError(f"simulation failure effect is not exact: {candidate['candidate_id']}")
        elif blocking:
            raise ConformanceError(f"non-execution qualification can block simulation: {candidate['candidate_id']}")
        if any("qualification-candidate" in str(ref.get("object_id", "")) for ref in candidate["dependency_refs"]):
            raise ConformanceError(f"qualification inheritance/candidate dependency detected: {candidate['candidate_id']}")
        referenced_object_ids: list[str] = []

        def collect_object_ids(value: Any) -> None:
            if isinstance(value, dict):
                object_id = value.get("object_id")
                if object_id is not None:
                    referenced_object_ids.append(str(object_id))
                for child in value.values():
                    collect_object_ids(child)
            elif isinstance(value, list):
                for child in value:
                    collect_object_ids(child)

        collect_object_ids(candidate)
        if any("qualification-candidate" in object_id for object_id in referenced_object_ids):
            raise ConformanceError(f"qualification candidate inheritance/reference detected: {candidate['candidate_id']}")
        if (
            len(candidate["requalification_triggers"]) != 1
            or candidate["requalification_triggers"][0].get("affected_scope") != {
                "scope_id": candidate["scope"]["scope_id"]
            }
            or candidate["requalification_triggers"][0].get("trigger_condition", {}).get(
                "any_exact_binding_changed"
            ) != list(CANDIDATE_EXACT_BINDING_DIMENSIONS)
        ):
            raise ConformanceError(f"candidate requalification trigger is not exact: {candidate['candidate_id']}")
        reconciliation_assumptions = [
            assumption
            for assumption in candidate["assumptions"]
            if assumption.get("assumption_id") == "round1-authority-named-scope-reconciliation"
        ]
        if len(reconciliation_assumptions) != 1:
            raise ConformanceError(f"candidate scope reconciliation binding is absent: {candidate['candidate_id']}")
        reconciliation = reconciliation_assumptions[0]
        scope_id = candidate["scope"]["scope_id"]
        if (
            set(reconciliation.get("final_spec_named_scope_ids", ())) != FINAL_SPEC_NAMED_SCOPE_IDS
            or set(reconciliation.get("blueprint_named_scope_ids", ())) != BLUEPRINT_NAMED_SCOPE_IDS
            or reconciliation.get("reconciled_scope_count") != 23
            or reconciliation.get("reconciliation_rule") != "STRICT_UNION_NO_SCOPE_COLLAPSED_NO_NEW_PRIMARY_FAMILY"
            or reconciliation.get("authority_inference") != "NONE"
            or reconciliation.get("new_primary_family_created") is not False
            or reconciliation.get("scope_source_membership") != {
                "blueprint": scope_id in BLUEPRINT_NAMED_SCOPE_IDS,
                "final_spec": scope_id in FINAL_SPEC_NAMED_SCOPE_IDS,
            }
        ):
            raise ConformanceError(f"candidate scope reconciliation binding is inexact: {candidate['candidate_id']}")
        expected_authority_source_ids = [
            object_id
            for source_ids, object_id in (
                (FINAL_SPEC_NAMED_SCOPE_IDS, "urn:elba:v3:specification:final-engineering:v1"),
                (BLUEPRINT_NAMED_SCOPE_IDS, "urn:elba:v3:specification:round2-implementation-blueprint:v1"),
            )
            if scope_id in source_ids
        ]
        criteria = candidate.get("acceptance_criteria")
        if not isinstance(criteria, list) or len(criteria) != 1 or not isinstance(criteria[0], dict):
            raise ConformanceError(f"candidate acceptance-criterion cardinality is not exact: {candidate['candidate_id']}")
        criterion = criteria[0]
        authority_source_refs = criterion.get("authority_source_refs", [])
        if not isinstance(authority_source_refs, list) or any(not isinstance(ref, dict) for ref in authority_source_refs):
            raise ConformanceError(f"candidate scope authority-source refs are malformed: {candidate['candidate_id']}")
        if (
            [ref.get("object_id") for ref in authority_source_refs] != expected_authority_source_ids
            or criterion.get("criterion_ref") != authority_source_refs[0]
            or candidate["uncertainty_quantification"].get("method_refs") != authority_source_refs
            or candidate["uncertainty_quantification"].get("source_scope_authority_refs")
            != authority_source_refs
            or any(
                ref.get("sha256")
                != (
                    _sha256_file(SPEC)
                    if ref.get("object_id") == "urn:elba:v3:specification:final-engineering:v1"
                    else _sha256_file(BLUEPRINT)
                )
                for ref in authority_source_refs
            )
        ):
            raise ConformanceError(f"candidate scope authority-source refs are inexact: {candidate['candidate_id']}")
    serialized = json.dumps({"profiles": profiles, "candidates": candidates}, sort_keys=True).upper()
    forbidden_keys = {"OVERALL_STATUS", "ELBA_PASS", "AGGREGATE_QUALIFICATION_STATUS"}
    observed_keys: set[str] = set()

    def collect_keys(value: Any) -> None:
        if isinstance(value, dict):
            for key, child in value.items():
                observed_keys.add(str(key).upper())
                collect_keys(child)
        elif isinstance(value, list):
            for child in value:
                collect_keys(child)

    collect_keys({"profiles": profiles, "candidates": candidates})
    if forbidden_keys & observed_keys or '"STATUS": "QUALIFIED"' in serialized:
        raise ConformanceError("forbidden aggregate or granted qualification status detected")
    try:
        from generate_schema_models import Catalog
        catalog = Catalog.load()
        profile_schema = catalog.schemas["https://schemas.elba.world/v3/qualification/qualification-profile.schema.json"]
        candidate_schema = catalog.schemas["https://schemas.elba.world/v3/qualification/qualification-candidate.schema.json"]
        for profile in profiles:
            errors = catalog.validate(profile, profile_schema, root=profile_schema)
            if errors:
                raise ConformanceError(f"qualification profile schema failure: {errors[:8]}")
        for candidate in candidates:
            errors = catalog.validate(candidate, candidate_schema, root=candidate_schema)
            if errors:
                raise ConformanceError(f"qualification candidate schema failure: {errors[:8]}")
    except KeyError as error:
        raise ConformanceError(f"qualification schema absent from catalog: {error}") from error


def build_invalidation_graph(candidates: Sequence[Mapping[str, Any]], candidate_paths: Sequence[str], subject_manifest: Mapping[str, Any]) -> dict[str, Any]:
    if len(candidates) != len(candidate_paths):
        raise ConformanceError("qualification candidate/path cardinality mismatch")
    reverse: dict[tuple[str, str], set[str]] = {}
    entries = []
    for candidate, path in zip(candidates, candidate_paths):
        dependencies = []
        all_refs = [candidate["subject_ref"], candidate["environment_ref"], *candidate["dependency_refs"]]
        for key in (
            "profile_ref",
            "authority_ref",
            "assessor_ref",
            "independence_assessment_ref",
            "issuer_ref",
        ):
            if key in candidate:
                all_refs.append(candidate[key])
        for key in ("validity_event_refs", "status_transition_refs"):
            all_refs.extend(candidate.get(key, ()))
        for condition_key in (
            "revocation_conditions",
            "supersession_conditions",
            "suspension_conditions",
        ):
            for condition in candidate.get(condition_key, ()):
                for ref_key in ("authority_ref", "successor_ref"):
                    if ref_key in condition:
                        all_refs.append(condition[ref_key])
        seen_ref_keys: set[tuple[str, str]] = set()
        for ref in all_refs:
            key = (str(ref["object_id"]), str(ref["sha256"]))
            if key in seen_ref_keys:
                continue
            seen_ref_keys.add(key)
            reverse.setdefault(key, set()).add(str(candidate["candidate_id"]))
            dependencies.append({"binding_class": "EXACT_OBJECT_OR_ARTIFACT_REF", "object_id": key[0], "sha256": key[1]})

        # Fields that are values rather than TypedRefs are still exact parts of
        # the qualification subject.  Give each one a scope-local identity so
        # drift invalidates this candidate without leaking into unrelated
        # scopes.  Shared refs above naturally invalidate only their actual
        # reverse-dependency set (for example a family profile or environment).
        local_binding_fields = (
            "scope",
            "intended_use",
            "acceptance_criteria",
            "assessor",
            "evidence_refs",
            "test_evidence_refs",
            "assumptions",
            "uncertainty_quantification",
            "claims_permitted",
            "claims_excluded",
            "known_limitations",
            "limitations",
            "failure_effects",
            "revocation_conditions",
            "supersession_conditions",
            "suspension_conditions",
            "requalification_triggers",
            "valid_from",
            "valid_until",
            "issued_at",
            "status",
        )
        scope_id = str(candidate["scope"]["scope_id"])
        for field in local_binding_fields:
            if field not in candidate:
                continue
            object_id = f"urn:elba:v3:qualification-binding:{scope_id}:{field}"
            digest = canonical_sha256(candidate[field])
            reverse.setdefault((object_id, digest), set()).add(str(candidate["candidate_id"]))
            dependencies.append({
                "binding_class": "EXACT_SCOPE_LOCAL_VALUE",
                "field": field,
                "object_id": object_id,
                "sha256": digest,
            })
        entries.append({
            "candidate_id": candidate["candidate_id"],
            "candidate_path": path,
            "dependencies": dependencies,
            "invalidation_rule": "ONLY_THIS_CANDIDATE_AND_OTHER_CANDIDATES_WITH_THE_SAME_CHANGED_EXACT_BINDING",
            "scope_id": candidate["scope"]["scope_id"],
        })
    return {
        "binding_dimensions": list(CANDIDATE_EXACT_BINDING_DIMENSIONS),
        "candidates": entries,
        "environment_identity_sha256": subject_manifest["environment"]["identity_sha256"],
        "non_transitive": True,
        "requalification_performed": False,
        "reverse_dependency_edges": [
            {
                "affected_candidate_ids": sorted(candidate_ids),
                "changed_object_id": object_id,
                "changed_sha256": digest,
            }
            for (object_id, digest), candidate_ids in sorted(reverse.items())
        ],
        "schema": "ELBA-V3-WP18-QUALIFICATION-INVALIDATION-GRAPH-1",
        "status": "CANDIDATE_INVALIDATION_GRAPH_COMPLETE",
        "version": SCHEMA_VERSION,
    }


def build_qualification_index(
    architecture_index: Mapping[str, Any],
    architecture_index_bytes: bytes,
    subject_manifest: Mapping[str, Any],
    profiles: Sequence[Mapping[str, Any]],
    profile_paths: Sequence[str],
    candidates: Sequence[Mapping[str, Any]],
    candidate_paths: Sequence[str],
    invalidation_graph: Mapping[str, Any],
) -> dict[str, Any]:
    release_handoff = build_wp19_release_handoff(architecture_index, subject_manifest)
    validate_wp19_release_handoff(release_handoff, architecture_index, subject_manifest)
    return {
        "architecture_conformance_ref": _generated_artifact_ref(
            CONFORMANCE_PATH,
            architecture_index_bytes,
            object_id="urn:elba:v3:evidence:wp18:architecture-conformance",
        ),
        "authority_gate": architecture_index["authority_gate"],
        "candidate_only": True,
        "candidates": [
            {
                "artifact": {"path": path, "sha256": _sha256_bytes(_json_bytes(candidate))},
                "candidate_id": candidate["candidate_id"],
                "family_id": candidate["scope"]["family_id"],
                "primary_family": candidate["scope"]["primary_family"],
                "scope_id": candidate["scope"]["scope_id"],
                "status": candidate["status"],
            }
            for candidate, path in zip(candidates, candidate_paths)
        ],
        "invalidation_graph": {
            "path": INVALIDATION_GRAPH_PATH,
            "sha256": _sha256_bytes(_json_bytes(invalidation_graph)),
        },
        "external_authority_reconciliation": "EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED",
        "deployment_ready": False,
        "qualification_authority_inference": "NONE",
        "primary_profiles": [
            {
                "artifact": {"path": path, "sha256": _sha256_bytes(_json_bytes(profile))},
                "primary_family": profile["primary_family"][0],
                "profile_id": profile["profile_id"],
                "status": profile["status"],
            }
            for profile, path in zip(profiles, profile_paths)
        ],
        "qualification_scope_reconciliation": architecture_index["qualification_scope_reconciliation"],
        "qualification_performed": False,
        "release_acceptance": RELEASE_ACCEPTANCE_GATE,
        "requalification_performed": False,
        "signed_release_candidate_available": False,
        "schema": "ELBA-V3-WP18-QUALIFICATION-CANDIDATE-INDEX-1",
        "status": "Q0_QUALIFICATION_READY_CANDIDATE_ONLY",
        "subject_manifest": {
            "path": SUBJECT_MANIFEST_PATH,
            "sha256": _sha256_bytes(_json_bytes(subject_manifest)),
        },
        "transitivity": "PROHIBITED",
        "version": SCHEMA_VERSION,
        "wp19_release_handoff": release_handoff,
    }


def build_reproducibility_evidence(
    architecture_index: Mapping[str, Any],
    qualification_index: Mapping[str, Any],
) -> dict[str, Any]:
    long_horizon = list(dict.fromkeys((
        *TEST_BINDINGS["test_long_horizon_entity_ecology_10y_50y_100y"].selectors,
        *TEST_BINDINGS["test_long_horizon_formation_succession_stale_product_10y_50y_100plus"].selectors,
        *PLATFORM_BOUNDARY_EXECUTION_SELECTORS[:3],
        *TEST_BINDINGS["test_entity_lifecycle_atomicity"].selectors,
        *TEST_BINDINGS["test_office_succession_actor_rebinding"].selectors,
        *TEST_BINDINGS["test_revision_dependency_invalidation"].selectors,
        *TEST_BINDINGS["test_schema_migration_forward_and_rollback"].selectors,
    )))
    long_horizon_dimension_coverage = {
        "archives": [
            "tests/python/conformance/test_long_horizon_semantics_and_archive.py::test_archived_schema_objects_at_10_50_100_years_remain_readable_and_rollback_selects_parent",
        ],
        "entity_ecology": [
            "tests/python/conformance/test_required_named_conformance.py::test_long_horizon_entity_ecology_10y_50y_100y",
        ],
        "formation": [
            "tests/python/conformance/test_long_horizon_semantics_and_archive.py::test_formation_succession_and_stale_product_at_10_50_101_year_horizons",
        ],
        "migrations": [
            "tests/python/conformance/test_long_horizon_semantics_and_archive.py::test_archived_schema_objects_at_10_50_100_years_remain_readable_and_rollback_selects_parent",
            "tests/python/migration/test_migration_forward_and_rollback.py::test_forward_migration_is_repeatable_and_rollback_selects_immutable_parent",
        ],
        "process_persistence": [
            "tests/python/conformance/test_long_horizon_semantics_and_archive.py::test_process_persistence_at_10_50_100_years_preserves_delayed_transition_identity",
        ],
        "resolution": [
            "tests/python/conformance/test_long_horizon_semantics_and_archive.py::test_resolution_transitions_at_10_50_100_years_preserve_floor_ceiling_and_loss_debt",
        ],
        "semantic_change": [
            "tests/python/conformance/test_long_horizon_semantics_and_archive.py::test_semantic_revisions_at_10_50_100_years_preserve_mapping_and_perspective",
        ],
        "split_merge_dissolution": [
            "tests/python/conformance/test_required_named_conformance.py::test_long_horizon_entity_ecology_10y_50y_100y",
        ],
        "stale_products": [
            "tests/python/conformance/test_long_horizon_semantics_and_archive.py::test_formation_succession_and_stale_product_at_10_50_101_year_horizons",
        ],
        "succession": [
            "tests/python/conformance/test_long_horizon_semantics_and_archive.py::test_formation_succession_and_stale_product_at_10_50_101_year_horizons",
        ],
    }
    for reference in long_horizon:
        path, name = _selector_parts(reference)
        if name not in _python_test_names(path):
            raise ConformanceError(f"long-horizon test function absent: {reference}")
    deterministic_replay = [
        selector
        for test_id in (
            "test_legacy_replay_regression",
            "test_rng_address_stability_under_roster_change",
            "test_process_survives_checkpoint",
        )
        for selector in TEST_BINDINGS[test_id].selectors
    ]
    platform_boundary = list(PLATFORM_BOUNDARY_EXECUTION_SELECTORS[3:])
    for selector in platform_boundary:
        path, name = _selector_parts(selector)
        if name not in _python_test_names(path):
            raise ConformanceError(f"platform-boundary test function absent: {selector}")
    source_paths = sorted(
        {
            selector.split("::", 1)[0]
            for selector in (*long_horizon, *deterministic_replay, *platform_boundary)
        }
    )
    complete_test_source_artifacts = _complete_python_test_source_artifacts()
    return {
        "architecture_conformance_sha256": _sha256_bytes(_json_bytes(architecture_index)),
        "complete_implementation_source_root_sha256": architecture_index["complete_implementation_source"]["source_root_sha256"],
        "complete_python_test_source_artifacts": complete_test_source_artifacts,
        "complete_python_test_source_root_sha256": _artifact_set_root(complete_test_source_artifacts),
        "deterministic_replay_test_refs": deterministic_replay,
        "dotnet_test_execution": architecture_index["dotnet_test_execution"],
        "dotnet_test_source_artifacts": architecture_index["dotnet_test_suite"]["source_artifacts"],
        "dotnet_test_source_root_sha256": architecture_index["dotnet_test_suite"]["source_root_sha256"],
        "explicit_horizons_years": [10, 50, 101],
        "long_horizon_dimension_coverage": long_horizon_dimension_coverage,
        "long_horizon_test_refs": long_horizon,
        "mapped_test_execution": architecture_index["test_execution"],
        "platform_boundary_test_refs": platform_boundary,
        "qualification_candidate_index_sha256": _sha256_bytes(_json_bytes(qualification_index)),
        "wp19_release_handoff_sha256": canonical_sha256(qualification_index["wp19_release_handoff"]),
        "rom_stress_claim_boundary": "ENGINEERING_CONFORMANCE_ONLY_NOT_HISTORICAL_TRAJECTORY_TRUTH_OR_CALIBRATED_PROBABILITY",
        "schema": "ELBA-V3-WP18-REPRODUCIBILITY-EVIDENCE-1",
        "status": "PASS_NONOFFICIAL_REPRODUCIBILITY_CONFORMANCE",
        "test_source_artifacts": [
            _artifact(ROOT / relative, "REPRODUCIBILITY_TEST_SOURCE")
            for relative in source_paths
        ],
        "version": SCHEMA_VERSION,
    }


def _json_bytes(value: Mapping[str, Any] | Sequence[Any]) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def build_outputs(
    tag_chain: Sequence[Mapping[str, Any]],
    test_run: TestRun,
    dotnet_test_run: DotnetTestRun,
    generation_source: Mapping[str, Any] | None = None,
) -> dict[str, bytes]:
    if generation_source is None:
        generation_source = generation_source_binding(require_clean=False)
    _validate_generation_source_binding(generation_source)
    architecture_index = build_architecture_index(tag_chain, test_run, dotnet_test_run, generation_source)
    conformance_bytes = _json_bytes(architecture_index)
    subject_manifest = build_subject_manifest(generation_source)
    profiles = build_profiles(subject_manifest)
    profile_paths = tuple(_profile_file(family_id, profile) for family_id, profile in zip(FAMILY_TITLES, profiles))

    candidates = build_candidates(
        architecture_index,
        conformance_bytes,
        subject_manifest,
        profiles,
        profile_paths,
    )

    validate_candidate_documents(profiles, candidates)
    candidate_paths = tuple(_candidate_file(candidate) for candidate in candidates)
    invalidation_graph = build_invalidation_graph(candidates, candidate_paths, subject_manifest)

    qualification_index = build_qualification_index(
        architecture_index,
        conformance_bytes,
        subject_manifest,
        profiles,
        profile_paths,
        candidates,
        candidate_paths,
        invalidation_graph,
    )

    reproducibility = build_reproducibility_evidence(architecture_index, qualification_index)
    outputs: dict[str, bytes] = {
        CONFORMANCE_PATH: conformance_bytes,
        SUBJECT_MANIFEST_PATH: _json_bytes(subject_manifest),
        INVALIDATION_GRAPH_PATH: _json_bytes(invalidation_graph),
        QUALIFICATION_INDEX_PATH: _json_bytes(qualification_index),
        REPRODUCIBILITY_PATH: _json_bytes(reproducibility),
    }
    outputs.update({path: _json_bytes(profile) for path, profile in zip(profile_paths, profiles)})
    outputs.update({path: _json_bytes(candidate) for path, candidate in zip(candidate_paths, candidates)})
    first_root = canonical_sha256({path: _sha256_bytes(data) for path, data in sorted(outputs.items())})
    second_root = canonical_sha256({path: _sha256_bytes(data) for path, data in sorted(outputs.items())})
    if first_root != second_root:
        raise ConformanceError("in-memory output root is nondeterministic")
    return outputs


def _write_atomic(path: Path, data: bytes, *, immutable_candidate: bool) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_file():
        existing = path.read_bytes()
        if existing == data:
            return
        if immutable_candidate:
            raise ConformanceError(f"refusing to alter prior qualification candidate/profile: {_relative(path)}")
    temporary = path.with_name(f".{path.name}.tmp-{os.getpid()}")
    try:
        temporary.write_bytes(data)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def materialize(outputs: Mapping[str, bytes], *, check: bool) -> None:
    mismatches = []
    for relative, expected in sorted(outputs.items()):
        path = ROOT / relative
        if check:
            if not path.is_file():
                mismatches.append(f"missing:{relative}")
            elif path.read_bytes() != expected:
                mismatches.append(f"drift:{relative}")
            continue
        immutable_candidate = relative.startswith("evidence/qualification-candidates/candidate-") or "/profiles/profile-" in relative
        _write_atomic(path, expected, immutable_candidate=immutable_candidate)
    if mismatches:
        raise ConformanceError("WP18 evidence check failed: " + ", ".join(mismatches))


def reconcile_evidence_index(*, check: bool) -> None:
    mode = "--check" if check else "--write"
    command = [sys.executable, str(ROOT / "tools/generate_evidence_index.py"), mode, "--phase", "WP18"]
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    if result.returncode != 0:
        detail = (result.stdout + "\n" + result.stderr).strip()
        raise ConformanceError(f"complete evidence index reconciliation failed: {detail}")


def _evidence_index_canonical_sha256(value: Any) -> str:
    return _sha256_bytes(
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    )


def _recorded_evidence_entry(relative: str, payload: bytes) -> dict[str, Any]:
    suffix = Path(relative).suffix.casefold()
    result: dict[str, Any] = {
        "artifact_id": f"urn:elba:v3:evidence:{_sha256_bytes(payload)}",
        "path": relative,
        "bytes": len(payload),
        "sha256": _sha256_bytes(payload),
        "media_type": {
            ".json": "application/json",
            ".md": "text/markdown",
            ".png": "image/png",
            ".zip": "application/zip",
        }.get(suffix, "application/octet-stream"),
    }
    if suffix == ".json":
        try:
            document = json.loads(payload.decode("utf-8-sig"))
        except (UnicodeError, json.JSONDecodeError) as error:
            raise ConformanceError(f"WP18 recorded evidence JSON is invalid: {relative}: {error}") from error
        result["canonical_sha256"] = _evidence_index_canonical_sha256(document)
        if isinstance(document, dict):
            result["schema"] = document.get("schema")
            result["status"] = document.get("status")
            result["official"] = document.get("official")
    return result


def _walk_recorded_json(value: Any) -> Iterable[Mapping[str, Any]]:
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from _walk_recorded_json(child)
    elif isinstance(value, list):
        for child in value:
            yield from _walk_recorded_json(child)


def _select_recorded_json_pointer(document: Any, selector: str) -> Any:
    if selector == "":
        return document
    if not selector.startswith("/"):
        raise ConformanceError(f"WP18 recorded evidence JSON pointer is not absolute: {selector!r}")
    current = document
    for raw in selector[1:].split("/"):
        token = raw.replace("~1", "/").replace("~0", "~")
        if isinstance(current, list):
            try:
                current = current[int(token)]
            except (ValueError, IndexError) as error:
                raise ConformanceError(f"WP18 recorded evidence JSON pointer is invalid: {selector!r}") from error
        elif isinstance(current, dict) and token in current:
            current = current[token]
        else:
            raise ConformanceError(f"WP18 recorded evidence JSON pointer does not resolve: {selector!r}")
    return current


def _validate_recorded_wp18_evidence_index(
    evidence_index: Mapping[str, Any],
    commit: str,
    required_paths: Iterable[str],
) -> dict[str, Mapping[str, Any]]:
    entries = evidence_index.get("entries")
    if not isinstance(entries, list) or any(not isinstance(row, dict) for row in entries):
        raise ConformanceError("WP18 recorded evidence index entries are malformed")
    paths = [row.get("path") for row in entries]
    if (
        any(not isinstance(path, str) for path in paths)
        or paths != sorted(paths, key=str.casefold)
        or len(paths) != len(set(path.casefold() for path in paths))
        or any(
            not path.startswith("evidence/")
            or path == "evidence/EVIDENCE_INDEX.json"
            or path.startswith("evidence/release/")
            or Path(path).is_absolute()
            or ".." in Path(path).parts
            for path in paths
        )
    ):
        raise ConformanceError("WP18 recorded evidence-index paths are unsafe, duplicated or out of order")

    entry_map: dict[str, Mapping[str, Any]] = {}
    payload_map: dict[str, bytes] = {}
    json_documents: dict[str, Any] = {}
    for row, relative in zip(entries, paths):
        payload = _git_blob(commit, relative)
        expected = _recorded_evidence_entry(relative, payload)
        if row != expected:
            raise ConformanceError(f"WP18 recorded evidence-index entry is stale or inexact: {relative}")
        entry_map[relative] = row
        payload_map[relative] = payload
        if Path(relative).suffix.casefold() == ".json":
            json_documents[relative] = json.loads(payload.decode("utf-8-sig"))

    for source_relative, document in json_documents.items():
        for record in _walk_recorded_json(document):
            artifact_hint = record.get("artifact_path_hint")
            if isinstance(artifact_hint, str) and artifact_hint.startswith("evidence/"):
                target = payload_map.get(artifact_hint)
                declared = record.get("sha256")
                selector = record.get("selector")
                if target is None or re.fullmatch(r"[0-9a-f]{64}", str(declared)) is None:
                    raise ConformanceError(
                        f"WP18 recorded evidence reference is missing or unbound: {source_relative}:{artifact_hint}"
                    )
                if selector is None:
                    observed = _sha256_bytes(target)
                elif isinstance(selector, str) and Path(artifact_hint).suffix.casefold() == ".json":
                    target_document = json_documents.get(artifact_hint)
                    if target_document is None:
                        raise ConformanceError(
                            f"WP18 recorded selected evidence target is not JSON: {source_relative}:{artifact_hint}"
                        )
                    observed = _evidence_index_canonical_sha256(
                        _select_recorded_json_pointer(target_document, selector)
                    )
                else:
                    raise ConformanceError(
                        f"WP18 recorded selected evidence reference is malformed: {source_relative}:{artifact_hint}"
                    )
                if declared != observed:
                    raise ConformanceError(
                        f"WP18 recorded evidence reference drift: {source_relative}:{artifact_hint}:{selector}"
                    )
                continue

            direct_path = record.get("path")
            declared = record.get("sha256")
            if (
                isinstance(direct_path, str)
                and direct_path.startswith("evidence/")
                and re.fullmatch(r"[0-9a-f]{64}", str(declared)) is not None
            ):
                target = payload_map.get(direct_path)
                if target is None or declared != _sha256_bytes(target):
                    raise ConformanceError(
                        f"WP18 recorded direct evidence reference drift: {source_relative}:{direct_path}"
                    )
                if "bytes" in record and record.get("bytes") != len(target):
                    raise ConformanceError(
                        f"WP18 recorded direct evidence byte-count drift: {source_relative}:{direct_path}"
                    )

    required = set(required_paths) | set(WP18_EVIDENCE_REQUIRED_FIXED_PATHS)
    missing = sorted(required - set(entry_map))
    if missing:
        raise ConformanceError(f"WP18 recorded evidence-index closure is incomplete: {missing}")
    root_records = [{"path": row["path"], "sha256": row["sha256"]} for row in entries]
    content_root = _evidence_index_canonical_sha256(root_records)
    expected_completion_basis = {
        "candidate_artifact_count": 23,
        "fixed_artifact_paths": sorted(WP18_EVIDENCE_REQUIRED_FIXED_PATHS),
        "primary_profile_artifact_count": 5,
        "release_artifact_count": 0,
        "status": "EXACT_PHASE_COMPLETION_CONTRACT_SATISFIED",
    }
    if (
        evidence_index.get("schema") != "ELBA-V3-EVIDENCE-INDEX-2"
        or evidence_index.get("version") != "2.0.0"
        or evidence_index.get("status") != "COMPLETE"
        or evidence_index.get("completion_phase") != "WP18"
        or evidence_index.get("completion_basis") != expected_completion_basis
        or evidence_index.get("entry_count") != len(entries)
        or evidence_index.get("preterminal_content_root_sha256") != content_root
        or evidence_index.get("content_root_sha256") != content_root
        or evidence_index.get("terminal_layer")
        != {"included_paths": [], "status": "NO_TERMINAL_RELEASE_LAYER_IN_WP18"}
        or evidence_index.get("authority_disclaimer")
        != {
            "implementation_evidence_grants_activation": False,
            "implementation_evidence_grants_canon": False,
            "implementation_evidence_grants_official_execution": False,
            "implementation_evidence_grants_publication": False,
            "implementation_evidence_grants_qualification": False,
        }
    ):
        raise ConformanceError("WP18 recorded evidence index does not have exact WP18 completion semantics")
    return entry_map


def verify_recorded_wp18_ref(tag: str) -> dict[str, Any]:
    if tag != "round2/wp18-conformance-complete":
        raise ConformanceError(f"only the immutable WP18 checkpoint may be verified here: {tag}")
    if _git("cat-file", "-t", tag) != "tag":
        raise ConformanceError(f"WP18 recorded ref is absent or not annotated: {tag}")
    commit = _git("rev-parse", f"{tag}^{{commit}}")
    subject = _git("show", "-s", "--format=%s", commit)
    if subject != "test(conformance): complete architecture and qualification evidence":
        raise ConformanceError(f"WP18 recorded-ref subject mismatch: {subject!r}")

    def snapshot_json(relative: str) -> Mapping[str, Any]:
        try:
            value = json.loads(_git_blob(commit, relative).decode("utf-8"))
        except (UnicodeError, json.JSONDecodeError) as error:
            raise ConformanceError(f"WP18 recorded artifact is invalid JSON: {relative}: {error}") from error
        if not isinstance(value, dict):
            raise ConformanceError(f"WP18 recorded artifact is not an object: {relative}")
        return value

    architecture = snapshot_json(CONFORMANCE_PATH)
    qualification = snapshot_json(QUALIFICATION_INDEX_PATH)
    subject_manifest = snapshot_json(SUBJECT_MANIFEST_PATH)
    evidence_index = snapshot_json("evidence/EVIDENCE_INDEX.json")
    generation_source = architecture.get("generation_source")
    if (
        not isinstance(generation_source, dict)
        or generation_source != subject_manifest.get("generation_source")
        or generation_source.get("relevant_worktree_clean") is not True
        or generation_source.get("relevant_pathspec") != list(RELEVANT_SOURCE_PATHS)
        or re.fullmatch(r"[0-9a-f]{40}", str(generation_source.get("commit", ""))) is None
        or re.fullmatch(r"[0-9a-f]{40}", str(generation_source.get("tree", ""))) is None
        or generation_source.get("tree") != _git("rev-parse", f"{generation_source.get('commit')}^{{tree}}")
        or generation_source.get("commit_time_utc")
        != _normalise_git_commit_time(_git("show", "-s", "--format=%cI", str(generation_source.get("commit"))))
    ):
        raise ConformanceError("WP18 recorded generation source commit/tree/time/clean binding is invalid")
    if subprocess.run(
        [
            "git", "-c", f"safe.directory={ROOT.as_posix()}", "merge-base", "--is-ancestor",
            str(generation_source["commit"]), commit,
        ],
        cwd=ROOT,
        capture_output=True,
        check=False,
    ).returncode != 0:
        raise ConformanceError("WP18 generation source commit is not an ancestor of the recorded evidence checkpoint")
    _verify_relevant_snapshot_unchanged(str(generation_source["commit"]), commit)

    output_paths = {
        CONFORMANCE_PATH,
        SUBJECT_MANIFEST_PATH,
        INVALIDATION_GRAPH_PATH,
        QUALIFICATION_INDEX_PATH,
        REPRODUCIBILITY_PATH,
    }
    for collection_name in ("candidates", "primary_profiles"):
        collection = qualification.get(collection_name)
        expected_count = 23 if collection_name == "candidates" else 5
        if not isinstance(collection, list) or len(collection) != expected_count:
            raise ConformanceError(f"WP18 recorded qualification index lacks {collection_name}")
        for record in collection:
            artifact = record.get("artifact") if isinstance(record, dict) else None
            if not isinstance(artifact, dict) or not isinstance(artifact.get("path"), str):
                raise ConformanceError(f"WP18 recorded {collection_name} artifact is malformed")
            payload = _git_blob(commit, artifact["path"])
            if artifact.get("sha256") != _sha256_bytes(payload):
                raise ConformanceError(f"WP18 recorded {collection_name} artifact hash mismatch: {artifact['path']}")
            output_paths.add(artifact["path"])

    if (
        len(output_paths) != 33
        or qualification.get("schema") != "ELBA-V3-WP18-QUALIFICATION-CANDIDATE-INDEX-1"
        or qualification.get("status") != "Q0_QUALIFICATION_READY_CANDIDATE_ONLY"
        or qualification.get("candidate_only") is not True
        or qualification.get("qualification_performed") is not False
        or qualification.get("requalification_performed") is not False
    ):
        raise ConformanceError("WP18 recorded qualification artifact set or authority status is inexact")

    architecture_ref = qualification.get("architecture_conformance_ref")
    if (
        not isinstance(architecture_ref, dict)
        or architecture_ref.get("artifact_path_hint") != CONFORMANCE_PATH
        or architecture_ref.get("sha256") != _sha256_bytes(_git_blob(commit, CONFORMANCE_PATH))
        or qualification.get("subject_manifest", {}).get("sha256")
        != _sha256_bytes(_git_blob(commit, SUBJECT_MANIFEST_PATH))
        or qualification.get("invalidation_graph", {}).get("sha256")
        != _sha256_bytes(_git_blob(commit, INVALIDATION_GRAPH_PATH))
    ):
        raise ConformanceError("WP18 recorded qualification core references are not exact")

    _validate_recorded_wp18_evidence_index(evidence_index, commit, output_paths)
    return {
        "commit": commit,
        "generation_source_commit": generation_source["commit"],
        "output_count": len(output_paths),
        "status": "PASS_RECORDED_WP18_REF",
        "tag": tag,
    }


def _validate_output_argument(output: Path) -> None:
    resolved = output.resolve()
    if not resolved.is_relative_to(ROOT.resolve()):
        raise ConformanceError("output must remain inside the isolated Round-2 workspace")
    expected = (ROOT / "evidence/conformance").resolve()
    if resolved != expected:
        raise ConformanceError(f"WP18 output must be exactly {_relative(expected)}")


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "evidence/conformance")
    parser.add_argument("--check", action="store_true", help="verify exact generated bytes instead of writing")
    parser.add_argument(
        "--verify-recorded-ref",
        metavar="TAG",
        help="verify immutable WP18 tag evidence without regenerating against a later working tree",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        if args.verify_recorded_ref:
            result = verify_recorded_wp18_ref(args.verify_recorded_ref)
            print(json.dumps(result, indent=2, sort_keys=True))
            return 0
        _validate_output_argument(args.output)
        validate_definitions()
        tag_chain = verify_tag_chain()
        generation_source = generation_source_binding(require_clean=True)
        pretest_source_root = _artifact_set_root(_complete_python_test_source_artifacts())
        predotnet_test_source_root = _artifact_set_root(_complete_dotnet_test_source_artifacts())
        preimplementation_source_root = _artifact_set_root(_complete_implementation_source_artifacts())
        test_run = run_mapped_tests()
        dotnet_test_run = run_dotnet_tests()
        posttest_source_root = _artifact_set_root(_complete_python_test_source_artifacts())
        postdotnet_test_source_root = _artifact_set_root(_complete_dotnet_test_source_artifacts())
        postimplementation_source_root = _artifact_set_root(_complete_implementation_source_artifacts())
        if pretest_source_root != posttest_source_root:
            raise ConformanceError("Python test source set changed while the WP18 conformance suite was executing")
        if predotnet_test_source_root != postdotnet_test_source_root:
            raise ConformanceError(".NET test source set changed while the WP18 conformance suite was executing")
        if preimplementation_source_root != postimplementation_source_root:
            raise ConformanceError("implementation source set changed while the WP18 conformance suite was executing")
        if generation_source_binding(require_clean=True) != generation_source:
            raise ConformanceError("committed source identity or relevant clean state changed during WP18 tests")
        outputs = build_outputs(tag_chain, test_run, dotnet_test_run, generation_source)
        verification_outputs = build_outputs(tag_chain, test_run, dotnet_test_run, generation_source)
        if outputs != verification_outputs:
            raise ConformanceError("independent WP18 generation passes differ; input drift or nondeterminism detected")
        materialize(outputs, check=args.check)
        reconcile_evidence_index(check=args.check)
    except ConformanceError as error:
        print(f"WP18 CONFORMANCE FAILED: {error}", file=sys.stderr)
        return 1
    print(
        f"WP18 PASS_NONOFFICIAL_ARCHITECTURE_CONFORMANCE: {len(outputs) + 1} artifacts including EVIDENCE_INDEX; "
        f"{test_run.passed} Python tests and {dotnet_test_run.assertions_passed} .NET assertions passed; "
        f"Q1={json.loads(outputs[CONFORMANCE_PATH])['authority_gate']['q1_qualification_granted']}; "
        f"RELEASE={json.loads(outputs[CONFORMANCE_PATH])['authority_gate']['release_acceptance']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
