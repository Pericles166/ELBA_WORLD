"""Global causal-presence manifests, boundaries, and closure debt."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math
from typing import Any, Mapping

from .identity import HistoricalInstant

REQUIRED_DOMAINS = frozenset({"diplomacy", "security", "trade", "finance", "migration", "resources", "environment", "disease", "infrastructure-technology", "information-media", "transnational"})
REQUIRED_GLOBAL_IDENTITIES = frozenset({"qing-china", "japan", "korea-joseon", "americas", "africa", "asia-outside-europe"})


class RepresentationClass(str, Enum):
    INTERNAL = "INTERNAL"
    ADAPTER = "ADAPTER"
    AGGREGATE = "AGGREGATE"
    LATENT = "LATENT"
    EXOGENOUS = "EXOGENOUS"


@dataclass(frozen=True)
class CoverageNode:
    node_id: str
    representation_class: RepresentationClass
    resolution_profile_id: str


@dataclass(frozen=True)
class CoverageEdge:
    edge_id: str
    source_id: str
    target_id: str
    representation_class: RepresentationClass
    reciprocity_rule_id: str
    direction: str


@dataclass(frozen=True)
class FlowContract:
    flow_id: str
    source_id: str
    target_id: str
    direction: str
    units: str
    cadence: str
    reciprocity_rule_id: str
    uncertainty_id: str
    residual_account_id: str
    promotion_trigger: str


@dataclass(frozen=True)
class BoundaryEffectProposal:
    """Scheduler-neutral staged effect emitted at a global model boundary."""

    effective_time: HistoricalInstant
    scheduler_phase: int
    dependency_layer: int
    component_id: str
    effect_id: str
    selector: str
    operation: str
    value: object
    source_id: str
    resolver_id: str | None = None

    @property
    def commit_key(self) -> tuple[int, float, int, int, str, str]:
        return (
            self.effective_time.normalized_ordinal,
            self.effective_time.subday_fraction,
            self.scheduler_phase,
            self.dependency_layer,
            self.component_id,
            self.effect_id,
        )


@dataclass(frozen=True)
class KnownOmission:
    description: str
    causal_effect: str
    treatment: str
    uncertainty_id: str


@dataclass(frozen=True)
class CoverageManifest:
    domain: str
    covered_nodes: tuple[CoverageNode, ...]
    covered_edges: tuple[CoverageEdge, ...]
    boundary_interfaces: tuple[FlowContract, ...]
    known_omissions: tuple[KnownOmission, ...] = ()
    residual_accounts: tuple[str, ...] = ()
    closure_metrics: Mapping[str, float] = None

    def __post_init__(self):
        if self.domain not in REQUIRED_DOMAINS:
            raise ValueError(f"unsupported global coverage domain: {self.domain}")
        if not self.covered_nodes:
            raise ValueError("EW-COVER-422-SILENT_BOUNDARY")
        node_ids = {node.node_id for node in self.covered_nodes}
        if len(node_ids) != len(self.covered_nodes):
            raise ValueError("coverage node identities must be unique")
        if any(not isinstance(node.representation_class, RepresentationClass) for node in self.covered_nodes):
            raise ValueError("coverage node representation class must be typed")
        edge_ids = {edge.edge_id for edge in self.covered_edges}
        if len(edge_ids) != len(self.covered_edges):
            raise ValueError("coverage edge identities must be unique")
        for edge in self.covered_edges:
            if edge.source_id not in node_ids or edge.target_id not in node_ids:
                raise ValueError("coverage edge endpoint is silent")
            if not edge.reciprocity_rule_id:
                raise ValueError("coverage edge requires reciprocity rule")
            if edge.direction not in {"SOURCE_TO_TARGET", "TARGET_TO_SOURCE", "BIDIRECTIONAL"}:
                raise ValueError("invalid coverage edge direction")
            if not isinstance(edge.representation_class, RepresentationClass):
                raise ValueError("coverage edge representation class must be typed")
        flow_ids = {flow.flow_id for flow in self.boundary_interfaces}
        if len(flow_ids) != len(self.boundary_interfaces):
            raise ValueError("boundary flow identities must be unique")
        for flow in self.boundary_interfaces:
            if not flow.residual_account_id or not flow.uncertainty_id:
                raise ValueError("boundary flow requires residual and uncertainty")
            if flow.source_id not in node_ids or flow.target_id not in node_ids:
                raise ValueError("boundary flow endpoint is silent")
            if not flow.reciprocity_rule_id or not flow.promotion_trigger:
                raise ValueError("boundary flow requires reciprocity and promotion rules")
            if flow.direction not in {"SOURCE_TO_TARGET", "TARGET_TO_SOURCE", "BIDIRECTIONAL"}:
                raise ValueError("invalid boundary flow direction")
            if not flow.units or not flow.cadence:
                raise ValueError("boundary flow requires units and cadence")
        if {edge.edge_id for edge in self.covered_edges} != flow_ids:
            raise ValueError("every coverage edge requires exactly one boundary flow")
        if not self.residual_accounts or len(set(self.residual_accounts)) != len(self.residual_accounts):
            raise ValueError("coverage requires unique residual accounts")
        residual_accounts = set(self.residual_accounts)
        if any(flow.residual_account_id not in residual_accounts for flow in self.boundary_interfaces):
            raise ValueError("boundary flow references an undeclared residual account")
        if not self.known_omissions:
            raise ValueError("coverage requires explicit known-omission treatment")
        for omission in self.known_omissions:
            if not all((omission.description, omission.causal_effect, omission.treatment, omission.uncertainty_id)):
                raise ValueError("known omission treatment is incomplete")
        object.__setattr__(self, "closure_metrics", dict(self.closure_metrics or {}))
        required_metrics = {
            "unresolved_material_flow",
            "unrepresented_actor_initiation",
            "unclosed_feedback",
            "unknown_reciprocity",
            "residual_magnitude",
            "evidence_limitation",
        }
        if set(self.closure_metrics) != required_metrics:
            raise ValueError("causal-closure metrics are incomplete")
        if any(
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            or value < 0
            for value in self.closure_metrics.values()
        ):
            raise ValueError("causal-closure metrics must be finite nonnegative numbers")

    def value_or_unknown(self, edge_id: str, observed: Mapping[str, float]) -> float | str:
        if edge_id in observed:
            return observed[edge_id]
        known = {edge.edge_id for edge in self.covered_edges}
        if edge_id not in known:
            return "OMITTED_UNRESOLVED"
        return "NOT_OBSERVED"


@dataclass(frozen=True)
class CausalClosureDebt:
    domain: str
    unresolved_material_flow: float
    unrepresented_actor_initiation: float
    unclosed_feedback: float
    unknown_reciprocity: float
    residual_magnitude: float
    evidence_limitation: float

    @property
    def total(self) -> float:
        return sum((self.unresolved_material_flow, self.unrepresented_actor_initiation, self.unclosed_feedback, self.unknown_reciprocity, self.residual_magnitude, self.evidence_limitation))


def validate_global_coverage(manifests: tuple[CoverageManifest, ...], identity_ids: set[str]) -> None:
    domains = {manifest.domain for manifest in manifests}
    if len(domains) != len(manifests):
        raise ValueError("global coverage domains must be unique")
    missing = REQUIRED_DOMAINS - domains
    if missing:
        raise ValueError(f"EW-COVER-422-SILENT_BOUNDARY: missing domains {sorted(missing)}")
    missing_identities = REQUIRED_GLOBAL_IDENTITIES - identity_ids
    if missing_identities:
        raise ValueError(f"EW-COVER-422-SILENT_BOUNDARY: missing global identities {sorted(missing_identities)}")
    unresolved_nodes = {
        node.node_id
        for manifest in manifests
        for node in manifest.covered_nodes
        if node.node_id not in identity_ids
    }
    if unresolved_nodes:
        raise ValueError(f"EW-COVER-422-SILENT_BOUNDARY: unresolved nodes {sorted(unresolved_nodes)}")


def coverage_manifest_from_mapping(value: Mapping[str, Any]) -> CoverageManifest:
    try:
        nodes = tuple(
            CoverageNode(
                str(item["node_id"]),
                RepresentationClass(str(item["representation_class"])),
                str(item["resolution_profile_id"]),
            )
            for item in value["covered_nodes"]
        )
        edges = tuple(
            CoverageEdge(
                str(item["edge_id"]),
                str(item["source_id"]),
                str(item["target_id"]),
                RepresentationClass(str(item["representation_class"])),
                str(item["reciprocity_rule_id"]),
                str(item["direction"]),
            )
            for item in value["covered_edges"]
        )
        flows = tuple(
            FlowContract(
                str(item["flow_id"]),
                str(item["source_id"]),
                str(item["target_id"]),
                str(item["direction"]),
                str(item["units"]),
                str(item["cadence"]),
                str(item["reciprocity_rule_id"]),
                str(item["uncertainty_id"]),
                str(item["residual_account_id"]),
                str(item["promotion_trigger"]),
            )
            for item in value["boundary_interfaces"]
        )
        omissions = tuple(
            KnownOmission(
                str(item["description"]),
                str(item["causal_effect"]),
                str(item["treatment"]),
                str(item["uncertainty_id"]),
            )
            for item in value["known_omissions"]
        )
        return CoverageManifest(
            domain=str(value["domain"]),
            covered_nodes=nodes,
            covered_edges=edges,
            boundary_interfaces=flows,
            known_omissions=omissions,
            residual_accounts=tuple(str(item) for item in value["residual_accounts"]),
            closure_metrics=dict(value["closure_metrics"]),
        )
    except (KeyError, TypeError) as exc:
        raise ValueError("coverage manifest structure is incomplete") from exc
