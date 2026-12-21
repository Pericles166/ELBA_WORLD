from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Mapping

from elba_world_runtime.canonical_json import canonical_bytes, canonical_sha256

from .adapters.ehs import EhsCommandPort, EhsQueryPort
from .audit.receipts import AuditReceiptService
from .commands.base import CommandProcessor
from .commands.canon_delivery import CanonDeliveryGateway
from .commands.ehs_gateway import EhsCommandGateway
from .commands.export import ArtifactExportService
from .commands.governance_package import GovernancePackageGateway
from .commands.operations import LegacyRuntime, OperationsCommandGateway, SuccessorRuntime, VerifiedExecutionGateBinding
from .commands.proposal_gateway import ProposalGateway
from .commands.idempotency import DurableIdempotencyStore
from .commands.tranche_admission import AdmissionEvidenceRegistry, SuccessorTrancheAdmissionInput
from .integrity.canon_binding import CanonAdmission
from .protocol.errors import ControlError, ErrorDescriptor
from .protocol.messages import CommandEnvelope
from .protocol.routes import RouteCatalog
from .queries.branch import BranchQueryService, OPERATIONS as BRANCH_OPERATIONS, SERVICE_ID as BRANCH_SERVICE
from .queries.component_identity import ComponentIdentityQueryService, OPERATIONS as COMPONENT_OPERATIONS, SERVICE_ID as COMPONENT_SERVICE
from .queries.ehs import EhsQueryService, OPERATIONS as EHS_OPERATIONS, SERVICE_ID as EHS_SERVICE
from .queries.entity import EntityQueryService, OPERATIONS as ENTITY_OPERATIONS, SERVICE_ID as ENTITY_SERVICE
from .queries.governance import GovernanceQueryService, OPERATIONS as GOVERNANCE_OPERATIONS, SERVICE_ID as GOVERNANCE_SERVICE
from .queries.hws import HwsQueryService, OPERATIONS as HWS_OPERATIONS, SERVICE_ID as HWS_SERVICE
from .queries.project_status import ProjectStatusQueryService, OPERATIONS as STATUS_OPERATIONS, SERVICE_ID as STATUS_SERVICE
from .queries.proposal import ProposalQueryService, OPERATIONS as PROPOSAL_OPERATIONS, SERVICE_ID as PROPOSAL_SERVICE
from .queries.provenance import ProvenanceQueryService, OPERATIONS as PROVENANCE_OPERATIONS, SERVICE_ID as PROVENANCE_SERVICE
from .queries.qualification import QualificationQueryService, OPERATIONS as QUALIFICATION_OPERATIONS, SERVICE_ID as QUALIFICATION_SERVICE
from .queries.registry import QueryRegistry
from .queries.timeline import TimelineQueryService, OPERATIONS as TIMELINE_OPERATIONS, SERVICE_ID as TIMELINE_SERVICE
from .queries.world import WorldQueryService, OPERATIONS as WORLD_OPERATIONS, SERVICE_ID as WORLD_SERVICE
from .security.authorization import AuthorizationEvaluator
from .security.signatures import AuthorityEnvelopeVerifier, CommandSignatureVerifier
from .security.write_boundary import WriteBoundaryPolicy
from .status.clocks import REQUIRED_FRONTIER_KINDS, StatusFrontier
from .status.reducer import ProjectStatusReducer, StatusContribution


PROFILE_NONOFFICIAL = "NONOFFICIAL_DEVELOPMENT"
PROFILE_READ_ONLY = "READ_ONLY_INSPECTION"


def _kebab(value: str) -> str:
    return re.sub(r"(?<!^)(?=[A-Z])", "-", value).lower()


def _within(root: Path, candidate: Path, *, reason: str) -> Path:
    resolved_root = root.resolve(strict=True)
    resolved = candidate.resolve(strict=False)
    try:
        resolved.relative_to(resolved_root)
    except ValueError as exc:
        raise ValueError(reason) from exc
    return resolved


def _workspace_artifact_path(workspace: Path, source: Path) -> str:
    resolved_workspace = workspace.resolve(strict=True)
    resolved_source = source.resolve(strict=True)
    try:
        return resolved_source.relative_to(resolved_workspace).as_posix()
    except ValueError as exc:
        raise ValueError("artifact source must be workspace-local") from exc


def _is_reparse_point(path: Path) -> bool:
    if path.is_symlink():
        return True
    if os.name != "nt":
        return False
    try:
        return bool(path.lstat().st_file_attributes & 0x400)
    except (AttributeError, OSError):
        return False


def _reject_reparse_path(candidate: Path, root: Path) -> None:
    relative = candidate.relative_to(root)
    cursor = root
    for part in relative.parts:
        cursor = cursor / part
        if cursor.exists() and _is_reparse_point(cursor):
            raise ValueError("control state root cannot traverse a symlink or reparse point")


def _discover_project_root(workspace: Path) -> Path:
    for candidate in (workspace, *workspace.parents):
        if (
            candidate.name.casefold() == "round_2_workspace"
            and candidate.parent.name.casefold() == "engineering_transition_2026_08"
        ):
            return candidate.parents[1]
    return workspace.parents[1]


def _within_state_boundary(workspace: Path, candidate: Path, *, allow_local_state_root: bool) -> tuple[Path, str]:
    resolved_workspace = workspace.resolve(strict=True)
    resolved = candidate.resolve(strict=False)
    workspace_state_root = (resolved_workspace / "runtime" / "scratch" / "control-plane").resolve(strict=False)
    if _is_relative_to(resolved, workspace_state_root):
        _reject_reparse_path(resolved, resolved_workspace)
        return resolved, "WORKSPACE_CONTROL_STATE"

    if allow_local_state_root:
        local_root = Path(tempfile.gettempdir()).resolve(strict=True)
        project_root = _discover_project_root(resolved_workspace)
        if (
            resolved != local_root
            and _is_relative_to(resolved, local_root)
            and not _is_relative_to(resolved, project_root)
        ):
            _reject_reparse_path(resolved, local_root)
            return resolved, "EXPLICIT_LOCAL_TEMP_CONTROL_STATE"
    raise ValueError(
        "control state root must remain under runtime/scratch/control-plane, or under the OS temp root when explicit local state is enabled"
    )


def _is_relative_to(candidate: Path, root: Path) -> bool:
    try:
        candidate.relative_to(root)
        return True
    except ValueError:
        return False


@dataclass(frozen=True, slots=True)
class ControlPlaneConfiguration:
    workspace_root: Path
    state_root: Path
    profile: str
    projection_catalog: Path | None
    configuration_sha256: str
    state_boundary_kind: str
    state_root_binding_sha256: str

    @classmethod
    def load(
        cls,
        *,
        workspace_root: str | Path,
        state_root: str | Path,
        configuration_path: str | Path | None = None,
        allow_local_state_root: bool = False,
    ) -> "ControlPlaneConfiguration":
        workspace = Path(workspace_root).resolve(strict=True)
        state, state_boundary_kind = _within_state_boundary(
            workspace,
            Path(state_root),
            allow_local_state_root=allow_local_state_root,
        )
        profile = PROFILE_NONOFFICIAL
        projection: Path | None = None
        digest = canonical_sha256({"profile": profile, "projection_catalog": None})
        if configuration_path is not None:
            source = _within(workspace, Path(configuration_path), reason="control configuration must be workspace-local")
            raw = source.read_bytes()
            document = json.loads(raw.decode("utf-8", "strict"))
            if not isinstance(document, dict):
                raise ValueError("control configuration must be a JSON object")
            unknown = set(document) - {"configuration_version", "profile", "projection_catalog"}
            if unknown:
                raise ValueError(f"unknown control configuration keys: {sorted(unknown)}")
            profile = str(document.get("profile", PROFILE_NONOFFICIAL))
            if profile not in {PROFILE_NONOFFICIAL, PROFILE_READ_ONLY}:
                raise ValueError("control configuration profile is not permitted")
            relative_projection = document.get("projection_catalog")
            if relative_projection is not None:
                if not isinstance(relative_projection, str) or not relative_projection:
                    raise ValueError("projection_catalog must be one non-empty relative path")
                projection = _within(workspace, workspace / relative_projection, reason="projection catalog must be workspace-local")
                if not projection.is_file():
                    raise ValueError("projection catalog does not exist")
            digest = hashlib.sha256(raw).hexdigest()
        state_binding = canonical_sha256({
            "boundary_kind": state_boundary_kind,
            "resolved_state_root": str(state),
            "configuration_sha256": digest,
            "profile": profile,
        })
        return cls(workspace, state, profile, projection, digest, state_boundary_kind, state_binding)


_FIXTURE_BY_SERVICE_OPERATION: dict[tuple[str, str], str] = {
    (WORLD_SERVICE, "get-world"): "world__world-summary.json",
    (WORLD_SERVICE, "query-regions"): "world__region-resolution.json",
    (WORLD_SERVICE, "query-coverage"): "world__coverage-manifest.json",
    (WORLD_SERVICE, "get-resolution-history"): "world__resolution-transition.json",
    (WORLD_SERVICE, "get-residual-boundary"): "world__frontier-contract.json",
    (ENTITY_SERVICE, "query-entities"): "world__entity-summary.json",
    (ENTITY_SERVICE, "get-entity"): "world__entity-detail.json",
    (ENTITY_SERVICE, "get-lifecycle"): "world__lifecycle-event.json",
    (ENTITY_SERVICE, "get-lineage"): "world__lifecycle-lineage.json",
    (ENTITY_SERVICE, "get-agency-episodes"): "world__agency-episode.json",
    (ENTITY_SERVICE, "get-political-facets"): "world__political-facets.json",
    (ENTITY_SERVICE, "get-relationships"): "world__relationship-view.json",
    (TIMELINE_SERVICE, "query-timeline"): "world__timeline-event.json",
    (TIMELINE_SERVICE, "get-event"): "world__causal-event.json",
    (TIMELINE_SERVICE, "get-process"): "world__causal-process.json",
    (TIMELINE_SERVICE, "query-causal-edges"): "world__causal-edge.json",
    (TIMELINE_SERVICE, "trace-cause"): "world__causal-effect.json",
    (TIMELINE_SERVICE, "trace-effect"): "world__causal-effect.json",
    (TIMELINE_SERVICE, "get-execution-order"): "world__scheduler-manifest.json",
    (BRANCH_SERVICE, "list-branches"): "world__branch-summary.json",
    (BRANCH_SERVICE, "get-branch"): "world__branch-manifest.json",
    (BRANCH_SERVICE, "compare-branches"): "world__branch-summary.json",
    (BRANCH_SERVICE, "get-uncertainty"): "world__uncertainty.json",
    (PROPOSAL_SERVICE, "query-proposals"): "proposal__proposal-envelope.json",
    (PROPOSAL_SERVICE, "get-proposal"): "proposal__proposal-envelope.json",
    (PROPOSAL_SERVICE, "get-proposal-history"): "proposal__proposal-envelope.json",
    (GOVERNANCE_SERVICE, "query-authorities"): "authority__authority-envelope.json",
    (GOVERNANCE_SERVICE, "get-capability-decision"): "authority__authorization-decision.json",
    (GOVERNANCE_SERVICE, "query-assignments"): "authority__permission-decision.json",
    (GOVERNANCE_SERVICE, "query-decision-lineage"): "authority__supersession-edge.json",
    (GOVERNANCE_SERVICE, "get-unassigned-docket"): "authority__authority-resolution-result.json",
    (QUALIFICATION_SERVICE, "query-qualifications"): "qualification__qualification-envelope.json",
    (QUALIFICATION_SERVICE, "get-qualification"): "qualification__qualification-envelope.json",
    (QUALIFICATION_SERVICE, "get-profile"): "qualification__qualification-profile.json",
    (QUALIFICATION_SERVICE, "get-subject-drift"): "qualification__qualification-candidate.json",
}

class LocalProjectionRepository:
    """Read-only projections bound to local V3 evidence or explicit local data.

    The built-in objects are contract fixtures and remain prominently labelled
    nonofficial.  They demonstrate a working installed control session without
    pretending that an execution, Canon or research authority exists.
    """

    def __init__(
        self,
        configuration: ControlPlaneConfiguration,
        catalog: RouteCatalog,
        *,
        ehs_query_port: EhsQueryPort | None = None,
        proposal_gateway: ProposalGateway | None = None,
    ) -> None:
        self.configuration = configuration
        self.catalog = catalog
        self.fixture_root = configuration.workspace_root / "contracts" / "v3" / "fixtures" / "valid"
        self.schema_catalog = configuration.workspace_root / "contracts" / "v3" / "schema_catalog.json"
        self.ehs_query_port = ehs_query_port
        self.proposal_gateway = proposal_gateway
        self._configured: Mapping[str, Any] = {}
        if configuration.projection_catalog is not None:
            document = json.loads(configuration.projection_catalog.read_text(encoding="utf-8"))
            if not isinstance(document, dict) or set(document) - {"projection_version", "services"}:
                raise ValueError("projection catalog has unsupported structure")
            services = document.get("services", {})
            if not isinstance(services, dict):
                raise ValueError("projection catalog services must be an object")
            self._configured = services
        self.snapshot = self._create_snapshot()

    def _create_snapshot(self) -> dict[str, Any]:
        as_of = datetime.now(timezone.utc).isoformat()
        frontiers = tuple(
            StatusFrontier(
                kind=kind,
                value="3.0.0" if kind == "CONTROL_PLANE_RUNTIME" else None,
                status="AVAILABLE" if kind == "CONTROL_PLANE_RUNTIME" else "UNKNOWN",
                subject_ref=None,
                evidence_refs=(),
                as_of=as_of,
                reason_key=None if kind == "CONTROL_PLANE_RUNTIME" else "NO_LOCAL_AUTHORITY_INFERRED",
            )
            for kind in REQUIRED_FRONTIER_KINDS
        )
        return ProjectStatusReducer().reduce((StatusContribution(
            component_id="elba-control-v3",
            component_status="AVAILABLE",
            frontiers=frontiers,
            source_refs=({
                "ref_type": "artifact", "object_id": "urn:elba:protocol:route-catalog:v3.0.0",
                "revision_id": self.catalog.version, "sha256": self.catalog.source_sha256,
                "schema_sha256": None, "artifact_path_hint": "contracts/v3/protocol/route-catalog.json",
                "valid_time": None, "selector": None,
            },),
        ),), as_of=as_of)

    def query(self, service_id: str, operation_id: str, request: Mapping[str, Any]) -> dict[str, Any]:
        requested_snapshot = request.get("snapshot_token")
        current_snapshot = self.snapshot["snapshot_id"]
        if requested_snapshot not in {"BOOTSTRAP", current_snapshot}:
            raise ControlError(ErrorDescriptor(
                "EW-STATE-409-SNAPSHOT_STALE",
                "SNAPSHOT_STALE",
                "The requested projection snapshot is no longer current.",
                details={"requested_snapshot_id": requested_snapshot, "current_snapshot_id": current_snapshot},
            ))
        if service_id == EHS_SERVICE:
            if self.ehs_query_port is None:
                return {
                    "status": "DEGRADED", "reason_key": "EHS_UNAVAILABLE", "items": [],
                    "source_refs": [], "partial": True, "integrity_summary": "NO_EHS_FIXTURE_SUBSTITUTION",
                }
            return dict(self.ehs_query_port.query(operation_id, request))
        if service_id == PROPOSAL_SERVICE:
            if self.proposal_gateway is None:
                return {"status": "DEGRADED", "reason_key": "GATEWAY_NOT_CONFIGURED", "items": [], "partial": True}
            return self.proposal_gateway.query(operation_id, request)
        configured_service = self._configured.get(service_id, {})
        if isinstance(configured_service, Mapping) and operation_id in configured_service:
            value = configured_service[operation_id]
            if not isinstance(value, Mapping):
                raise ValueError("configured operation projection must be an object")
            return {"status": "READY", "integrity_summary": "WORKSPACE_LOCAL_PROJECTION", **dict(value)}

        if service_id == STATUS_SERVICE:
            if operation_id == "get-lane-evidence":
                return {**self.snapshot, "status": "READY", "items": list(self.snapshot["frontiers"].values()), "integrity_summary": "CONTENT_BOUND_LOCAL_STATUS"}
            return {**self.snapshot, "status": "READY", "items": self.snapshot["components"], "integrity_summary": "CONTENT_BOUND_LOCAL_STATUS"}
        if service_id == COMPONENT_SERVICE:
            return self._component_projection(operation_id)
        if service_id == HWS_SERVICE:
            return {
                "status": "READY", "items": [{
                    "projection_kind": "READ_ONLY_UNBOUND_HWS_SUCCESSOR",
                    "operation": operation_id,
                    "execution_authorized": False,
                    "reason_key": "EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED",
                }], "integrity_summary": "NO_EXECUTION_PERFORMED",
            }
        if service_id == PROVENANCE_SERVICE:
            return self._artifact_projection(operation_id)

        fixture_name = _FIXTURE_BY_SERVICE_OPERATION.get((service_id, operation_id))
        if fixture_name is None:
            return {
                "status": "READY", "items": [], "partial": False,
                "integrity_summary": "OPERATIONAL_EMPTY_NONOFFICIAL_PROJECTION",
            }
        return self._fixture_projection(service_id, operation_id, fixture_name)

    def _component_projection(self, operation_id: str) -> dict[str, Any]:
        source = Path(__file__)
        source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
        source_ref = {
            "ref_type": "artifact", "object_id": "urn:elba:component:elba-control-v3:module",
            "revision_id": "3.0.0", "sha256": source_hash, "schema_sha256": None,
            "artifact_path_hint": _workspace_artifact_path(self.configuration.workspace_root, source),
            "valid_time": None, "selector": None,
        }
        items = [{
            "component_id": "elba-control-v3", "component_version": "3.0.0",
            "module_path": str(source), "module_sha256": source_hash,
            "profile": self.configuration.profile, "operation": operation_id,
        }]
        return {"status": "READY", "items": items, "source_refs": [source_ref], "integrity_summary": "MODULE_HASHED"}

    def _artifact_projection(self, operation_id: str) -> dict[str, Any]:
        items = []
        source_refs = []
        for source, identity in ((self.schema_catalog, "schema-catalog"),):
            reference = {
                "ref_type": "artifact", "object_id": f"urn:elba:{identity}:v3", "revision_id": "3.0.0",
                "sha256": hashlib.sha256(source.read_bytes()).hexdigest(), "schema_sha256": None,
                "artifact_path_hint": _workspace_artifact_path(self.configuration.workspace_root, source),
                "valid_time": None, "selector": None,
            }
            source_refs.append(reference)
            items.append({"artifact_ref": reference, "operation": operation_id, "read_only": True})
        return {"status": "READY", "items": items, "source_refs": source_refs, "integrity_summary": "ARTIFACT_HASH_VERIFIED"}

    def _fixture_projection(self, service_id: str, operation_id: str, fixture_name: str) -> dict[str, Any]:
        source = self.fixture_root / fixture_name
        raw = source.read_bytes()
        value = json.loads(raw.decode("utf-8", "strict"))
        source_ref = {
            "ref_type": "artifact", "object_id": f"urn:elba:contract-fixture:{fixture_name}",
            "revision_id": "3.0.0", "sha256": hashlib.sha256(raw).hexdigest(), "schema_sha256": None,
            "artifact_path_hint": f"contracts/v3/fixtures/valid/{fixture_name}", "valid_time": None, "selector": None,
        }
        return {
            "status": "READY",
            "items": [{
                "projection_kind": "NONOFFICIAL_CONTRACT_FIXTURE",
                "authority_effect": "NONE",
                "service_id": service_id,
                "operation_id": operation_id,
                "object": value,
            }],
            "source_refs": [source_ref],
            "integrity_summary": "VERIFIED_NONOFFICIAL_CONTRACT_FIXTURE",
        }


_TYPED_QUERY_SERVICES: tuple[tuple[type, str, tuple[str, ...]], ...] = (
    (ProjectStatusQueryService, STATUS_SERVICE, STATUS_OPERATIONS),
    (ComponentIdentityQueryService, COMPONENT_SERVICE, COMPONENT_OPERATIONS),
    (HwsQueryService, HWS_SERVICE, HWS_OPERATIONS),
    (WorldQueryService, WORLD_SERVICE, WORLD_OPERATIONS),
    (EntityQueryService, ENTITY_SERVICE, ENTITY_OPERATIONS),
    (TimelineQueryService, TIMELINE_SERVICE, TIMELINE_OPERATIONS),
    (BranchQueryService, BRANCH_SERVICE, BRANCH_OPERATIONS),
    (ProposalQueryService, PROPOSAL_SERVICE, PROPOSAL_OPERATIONS),
    (EhsQueryService, EHS_SERVICE, EHS_OPERATIONS),
    (GovernanceQueryService, GOVERNANCE_SERVICE, GOVERNANCE_OPERATIONS),
    (QualificationQueryService, QUALIFICATION_SERVICE, QUALIFICATION_OPERATIONS),
    (ProvenanceQueryService, PROVENANCE_SERVICE, PROVENANCE_OPERATIONS),
)


@dataclass(slots=True)
class ControlComposition:
    queries: QueryRegistry
    command_handlers: Mapping[str, Callable[[CommandEnvelope], Any]]
    audit_receipts: AuditReceiptService
    snapshot_id: str
    configuration: ControlPlaneConfiguration


EXPORT_COMMANDS = frozenset({
    "status_evidence.export", "review_bundle.export", "branch_comparison.export",
    "authority_evidence.export", "provenance_graph.export", "audit_bundle.export",
    "diagnostics_bundle.export",
})
OPERATIONS_COMMANDS = frozenset({
    "world_execution.preflight", "world_execution.start", "world_execution.cancel_safe_boundary",
    "legacy_run_package.validate", "legacy_tranche_package.validate", "legacy_hws_run.request",
    "legacy_tranche.request", "legacy_hws_stop_safe_boundary.request",
})
CANON_COMMANDS = frozenset({"canon_delivery.validate", "canon_delivery.commit"})
PROPOSAL_COMMANDS = frozenset({
    "resolution_proposal.create", "resolution_proposal.revise",
    "entity_change_proposal.create", "entity_change_proposal.revise",
    "branch_proposal.create", "branch_proposal.revise",
})
GOVERNANCE_COMMANDS = frozenset({"governance_package.validate", "governance_package.commit"})
EHS_COMMANDS = frozenset({
    "observation.create", "observation.revise", "evidence_admission.validate", "evidence_admission.commit",
    "research_charter.create_draft", "research_charter.revise", "research_question.create_draft",
    "research_question.revise", "research_question.decompose", "research_question.transition",
    "activity_plan.create_draft", "activity_plan.revise", "activity_plan.validate", "agent_activity.submit",
    "citation.create_draft", "citation.revise", "citation.validate_binding", "hypothesis.create_draft",
    "hypothesis.revise", "claim.create_draft", "claim.revise", "claim_evidence_link.create",
    "claim_evidence_link.revise", "causal_explanation.create_draft", "causal_explanation.revise",
    "counterfactual_comparison.create_draft", "counterfactual_comparison.revise", "review_submission.seal",
    "review_submission.reseal_after_revision", "independence_assessment.request", "review_assignment.evaluate",
    "review_assignment.commit", "review_report.submit", "adjudication.record", "synthesis.create_draft",
    "synthesis.revise", "revision.create_draft", "revision.validate", "dependency_impact.preview",
    "dependency_impact.record", "product.create_revision", "product.request_publication", "product.publish",
    "product.suspend",
})

_COMMAND_GATEWAY_GROUPS = {
    "EXPORT": EXPORT_COMMANDS,
    "OPERATIONS": OPERATIONS_COMMANDS,
    "CANON": CANON_COMMANDS,
    "PROPOSAL": PROPOSAL_COMMANDS,
    "EHS": EHS_COMMANDS,
    "GOVERNANCE": GOVERNANCE_COMMANDS,
}


def command_gateway_kind(command_type: str) -> str:
    matches = [kind for kind, commands in _COMMAND_GATEWAY_GROUPS.items() if command_type in commands]
    if len(matches) != 1:
        raise ValueError(f"command must map to exactly one typed gateway: {command_type}")
    return matches[0]


@dataclass(frozen=True, slots=True)
class ControlGatewayBindings:
    operations: OperationsCommandGateway
    canon: CanonDeliveryGateway
    ehs: EhsCommandGateway
    governance: GovernancePackageGateway
    proposals: ProposalGateway
    exports: ArtifactExportService
    canon_admission: CanonAdmission | None = None
    canon_candidate_binding: Mapping[str, str] | None = None
    canon_frontier: str | None = None

    @classmethod
    def workspace_local(
        cls,
        configuration: ControlPlaneConfiguration,
        *,
        authority_verifier: AuthorityEnvelopeVerifier | None = None,
        successor_runtime: SuccessorRuntime | None = None,
        legacy_runtime: LegacyRuntime | None = None,
        execution_gate_binding: VerifiedExecutionGateBinding | None = None,
        canon_admission: CanonAdmission | None = None,
        canon_candidate_binding: Mapping[str, str] | None = None,
        canon_frontier: str | None = None,
        admission_registry: AdmissionEvidenceRegistry | None = None,
        ehs_command_port: EhsCommandPort | None = None,
    ) -> "ControlGatewayBindings":
        boundaries = WriteBoundaryPolicy({
            "PROPOSAL_RESOLUTION_STORE": configuration.state_root / "proposals" / "resolution",
            "PROPOSAL_ENTITY_STORE": configuration.state_root / "proposals" / "entity",
            "PROPOSAL_BRANCH_STORE": configuration.state_root / "proposals" / "branch",
            "EHS_STORE": configuration.state_root / "ehs",
            "GOVERNANCE_STORE": configuration.state_root / "governance",
            "CANON_STORE": configuration.state_root / "canon-candidate",
        })
        project_root = _discover_project_root(configuration.workspace_root)
        protected = [configuration.workspace_root / "contracts", configuration.workspace_root / "src"]
        protected.extend(project_root / name for name in (
            "HWS", "EHS", "Governance", "History", "Archive", "Packages", "ARCH_REVIEW_2026_08",
        ))
        protected.append(project_root / "ENGINEERING_TRANSITION_2026_08" / "ROUND_1")
        return cls(
            operations=OperationsCommandGateway(
                successor_runtime,
                legacy_runtime=legacy_runtime,
                execution_gate_binding=execution_gate_binding,
                admission_registry=admission_registry,
            ),
            canon=CanonDeliveryGateway(boundaries, authority_verifier=authority_verifier),
            ehs=EhsCommandGateway(ehs_command_port),
            governance=GovernancePackageGateway(boundaries, authority_verifier=authority_verifier),
            proposals=ProposalGateway(boundaries),
            exports=ArtifactExportService(protected),
            canon_admission=canon_admission,
            canon_candidate_binding=dict(canon_candidate_binding or {}),
            canon_frontier=canon_frontier,
        )


class _ConfiguredCommandDispatcher:
    def __init__(self, configuration: ControlPlaneConfiguration, bindings: ControlGatewayBindings) -> None:
        self.bindings = bindings
        self.configuration = configuration

    @staticmethod
    def _mapping(value: Any, field: str) -> Mapping[str, Any]:
        if not isinstance(value, Mapping):
            raise ControlError(ErrorDescriptor("EW-PROTO-400-PAYLOAD_INVALID", "PAYLOAD_INVALID", f"Command field {field} must be an object."))
        return value

    @classmethod
    def _admission_input(cls, value: Any) -> SuccessorTrancheAdmissionInput:
        source = cls._mapping(value, "admission")
        try:
            return SuccessorTrancheAdmissionInput.from_dict(source)
        except (KeyError, TypeError, ValueError) as exc:
            raise ControlError(ErrorDescriptor("EW-PROTO-400-PAYLOAD_INVALID", "PAYLOAD_INVALID", "Successor admission requires six exact registry refs and no self-attested validity.")) from exc

    def dispatch(self, envelope: CommandEnvelope) -> Mapping[str, Any]:
        command_type = envelope.command_type
        gateway = command_gateway_kind(command_type)
        if gateway == "PROPOSAL":
            return self.bindings.proposals.dispatch(
                command_type,
                envelope.parameters,
                dry_run=envelope.dry_run,
                confirmed_write_plan_hash=envelope.write_plan_hash,
                expected_snapshot_id=envelope.expected_snapshot_id,
                permission_context_ref=envelope.permission_context_ref,
            )
        if gateway == "EHS":
            return self.bindings.ehs.dispatch(
                command_type,
                envelope.parameters,
                dry_run=envelope.dry_run,
                confirmed_write_plan_hash=envelope.write_plan_hash,
                correlation_id=envelope.correlation_id,
                permission_context_ref=envelope.permission_context_ref,
            )
        if gateway == "GOVERNANCE":
            package = self._mapping(envelope.parameters.get("package"), "package")
            if command_type == "governance_package.validate":
                return self.bindings.governance.validate(package)
            return self.bindings.governance.commit(package, write_plan_hash=str(envelope.write_plan_hash or ""), dry_run=envelope.dry_run)
        if gateway == "CANON":
            package = self._mapping(envelope.parameters.get("package"), "package")
            allowed_parameters = {"package", "expected_package_sha256", "authority_envelope"}
            if set(envelope.parameters) != allowed_parameters:
                raise ControlError(ErrorDescriptor(
                    "EW-PROTO-400-PAYLOAD_INVALID",
                    "PAYLOAD_INVALID",
                    "Canon validate and commit require the exact same package, expected digest and authority envelope caller material.",
                    details={"required_parameters": sorted(allowed_parameters)},
                ))
            expected_package_sha256 = str(envelope.parameters.get("expected_package_sha256") or "")
            authority_value = envelope.parameters.get("authority_envelope")
            authority_envelope = self._mapping(authority_value, "authority_envelope")
            # Structural validation is always gateway-derived from the exact
            # caller package.  A caller-supplied validation record is neither
            # accepted nor trusted on either side of the receipt boundary.
            validation = self.bindings.canon.validate(package, current_frontier=self.bindings.canon_frontier)
            if command_type == "canon_delivery.validate":
                result = self.bindings.canon.commit(
                    package,
                    validation,
                    confirmation_write_plan_hash=str(validation["write_plan_hash"]),
                    expected_package_sha256=expected_package_sha256,
                    authority_envelope=authority_envelope,
                    admission=self.bindings.canon_admission,
                    candidate_binding=self.bindings.canon_candidate_binding or {},
                    canon_frontier=self.bindings.canon_frontier,
                    dry_run=True,
                )
                return {**result, "status": "WRITE_PLAN_READY"}
            return self.bindings.canon.commit(
                package,
                validation,
                confirmation_write_plan_hash=str(
                    validation.get("write_plan_hash") if envelope.dry_run else envelope.write_plan_hash or ""
                ),
                expected_package_sha256=expected_package_sha256,
                authority_envelope=authority_envelope,
                admission=self.bindings.canon_admission,
                candidate_binding=self.bindings.canon_candidate_binding or {},
                canon_frontier=self.bindings.canon_frontier,
                dry_run=envelope.dry_run,
            )
        if gateway == "OPERATIONS":
            if command_type == "world_execution.preflight":
                return self.bindings.operations.preflight(self._admission_input(envelope.parameters.get("admission")))
            if command_type == "world_execution.start":
                return self.bindings.operations.start(
                    self._admission_input(envelope.parameters.get("admission")),
                    envelope.parameters,
                    target_subject_ref=envelope.target_subject_ref,
                    dry_run=envelope.dry_run,
                    confirmed_write_plan_hash=envelope.write_plan_hash,
                )
            if command_type == "world_execution.cancel_safe_boundary":
                return self.bindings.operations.cancel_safe_boundary(
                    self._mapping(envelope.parameters.get("execution_ref"), "execution_ref"),
                    dry_run=envelope.dry_run,
                    confirmed_write_plan_hash=envelope.write_plan_hash,
                )
            if command_type in {"legacy_run_package.validate", "legacy_tranche_package.validate"}:
                return self.bindings.operations.validate_legacy_package(command_type, self._mapping(envelope.parameters.get("package"), "package"))
            return self.bindings.operations.request_legacy(
                command_type,
                envelope.parameters,
                dry_run=envelope.dry_run,
                confirmed_write_plan_hash=envelope.write_plan_hash,
            )
        if gateway == "EXPORT":
            payload_value = envelope.parameters.get("payload", {
                "profile": self.configuration.profile,
                "command_type": command_type,
                "diagnostic": "NONOFFICIAL_CONTROL_PLANE",
            })
            payload = canonical_bytes(payload_value)
            digest = hashlib.sha256(payload).hexdigest()
            expected = str(envelope.parameters.get("payload_sha256", digest if envelope.dry_run else ""))
            destination = envelope.parameters.get("destination")
            write_plan = {
                "boundary_id": "USER_SELECTED_EXPORT",
                "command_type": command_type,
                "destination": destination,
                "payload_sha256": digest,
            }
            write_plan_hash = canonical_sha256(write_plan)
            if envelope.dry_run:
                if expected != digest:
                    raise ControlError(ErrorDescriptor("EW-INTEGRITY-422-EXPORT_HASH_MISMATCH", "EXPORT_HASH_MISMATCH", "Export payload hash does not match the confirmed artifact."))
                return {
                    "status": "COMPLETED", "outcome": "NO_OP", "sha256": digest,
                    "write_plan": write_plan,
                    "write_plan_hash": write_plan_hash,
                    "changed_destinations": [],
                }
            if not isinstance(destination, str) or not destination:
                raise ControlError(ErrorDescriptor("EW-WB-422-EXPORT_DESTINATION_REQUIRED", "EXPORT_DESTINATION_REQUIRED", "A user-selected export destination is required."))
            if envelope.write_plan_hash != write_plan_hash:
                raise ControlError(ErrorDescriptor("EW-WB-409-WRITE_PLAN_CHANGED", "WRITE_PLAN_CHANGED", "Fresh export plan differs from the confirmed plan."))
            return self.bindings.exports.export(payload, destination, expected_sha256=expected, dry_run=False)
        raise AssertionError("unreachable typed gateway")

    def current_revision(self, envelope: CommandEnvelope) -> int:
        gateway = command_gateway_kind(envelope.command_type)
        if gateway == "PROPOSAL":
            proposal_id = str(envelope.parameters.get("proposal_id") or "")
            return self.bindings.proposals.current_revision(envelope.command_type, proposal_id)
        if gateway == "EHS":
            return self.bindings.ehs.current_revision(
                str(envelope.parameters.get("object_kind") or ""),
                str(envelope.parameters.get("object_id") or ""),
            )
        # Other gateways perform their own exact state bindings.  Their control
        # envelope revision is the immutable gateway subject revision.
        return 0


def compose_control_plane(
    catalog: RouteCatalog,
    configuration: ControlPlaneConfiguration,
    *,
    authorization: AuthorizationEvaluator | None = None,
    gateway_bindings: ControlGatewayBindings | None = None,
    command_signature_verifier: CommandSignatureVerifier | None = None,
    ehs_query_port: EhsQueryPort | None = None,
) -> ControlComposition:
    bindings = gateway_bindings or ControlGatewayBindings.workspace_local(configuration)
    repository = LocalProjectionRepository(
        configuration,
        catalog,
        ehs_query_port=ehs_query_port,
        proposal_gateway=bindings.proposals,
    )
    queries = QueryRegistry()
    catalog_queries = {(entry.service_id, entry.operation_id) for entry in catalog.entries if entry.kind == "query"}
    typed_queries: set[tuple[str, str]] = set()
    for service_type, service_id, operations in _TYPED_QUERY_SERVICES:
        providers = {}
        for operation in operations:
            operation_id = _kebab(operation)
            typed_queries.add((service_id, operation_id))
            providers[operation_id] = lambda request, selected_service=service_id, selected_operation=operation_id: {
                **repository.query(selected_service, selected_operation, request),
                "snapshot_id": repository.snapshot["snapshot_id"],
                "snapshot_as_of": repository.snapshot["snapshot_as_of"],
            }
        queries.register(service_id, service_type(providers))
    if catalog_queries != typed_queries:
        missing = sorted(catalog_queries - typed_queries)
        orphaned = sorted(typed_queries - catalog_queries)
        raise ValueError(f"typed query surface differs from route catalog: missing={missing}, orphaned={orphaned}")

    receipts = AuditReceiptService(configuration.state_root / "audit" / "receipts.jsonl")
    dispatcher = _ConfiguredCommandDispatcher(configuration, bindings)
    executor_source = Path(__file__)
    executor_ref = {
        "ref_type": "object",
        "object_id": "urn:elba:component:elba-control-v3",
        "revision_id": "3.0.0",
        "sha256": hashlib.sha256(executor_source.read_bytes()).hexdigest(),
        "schema_sha256": None,
        "artifact_path_hint": _workspace_artifact_path(configuration.workspace_root, executor_source),
        "valid_time": None,
        "selector": None,
    }
    processor = CommandProcessor(
        authorization=authorization or AuthorizationEvaluator(),
        receipts=receipts,
        idempotency=DurableIdempotencyStore(configuration.state_root / "audit" / "idempotency.jsonl"),
        snapshot_provider=lambda: repository.snapshot["snapshot_id"],
        revision_provider=dispatcher.current_revision,
        executor_ref=executor_ref,
        signature_verifier=command_signature_verifier,
    )

    def handler(envelope: CommandEnvelope) -> dict[str, Any]:
        return processor.execute(envelope, dispatcher.dispatch).to_dict()

    catalog_commands = {str(entry.command_type) for entry in catalog.entries if entry.kind == "command"}
    mapped_commands = set().union(*_COMMAND_GATEWAY_GROUPS.values())
    if catalog_commands != mapped_commands:
        raise ValueError(f"typed command surface differs from route catalog: missing={sorted(catalog_commands - mapped_commands)}, orphaned={sorted(mapped_commands - catalog_commands)}")
    command_handlers = {command_type: handler for command_type in catalog_commands}
    return ControlComposition(queries, command_handlers, receipts, repository.snapshot["snapshot_id"], configuration)


def compose_authority_bound_control_plane(
    catalog: RouteCatalog,
    configuration: ControlPlaneConfiguration,
    *,
    authorization: AuthorizationEvaluator,
    gateway_bindings: ControlGatewayBindings,
    command_signature_verifier: CommandSignatureVerifier,
    ehs_query_port: EhsQueryPort | None = None,
) -> ControlComposition:
    """Compose typed gateways from explicit immutable authority/runtime bindings.

    Configuration and role labels cannot create grants.  Callers must supply an
    evaluator and exact bindings; missing runtime, A0/A1, Canon admission or
    signed package authority continues to fail closed in its typed gateway.
    """
    return compose_control_plane(
        catalog,
        configuration,
        authorization=authorization,
        gateway_bindings=gateway_bindings,
        command_signature_verifier=command_signature_verifier,
        ehs_query_port=ehs_query_port,
    )
