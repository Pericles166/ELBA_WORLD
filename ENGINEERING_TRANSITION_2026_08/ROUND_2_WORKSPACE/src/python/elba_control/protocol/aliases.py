from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Mapping
from urllib.parse import unquote

from .errors import ControlError, ErrorDescriptor
from .routes import RouteCatalog


@dataclass(frozen=True, slots=True)
class AliasResolution:
    method: str
    path: str | None
    payload: Mapping[str, Any]
    special_handler: str | None = None


_QUERY_ALIASES: dict[str, str] = {
    "/api/v3/status": "/api/v3/query/project-status-aggregator/get-snapshot",
    "/api/v3/proposals": "/api/v3/query/proposal-query-service/query-proposals",
    "/api/v3/events": "/api/v3/query/timeline-causal-read-service/query-timeline",
    "/api/v3/processes": "/api/v3/query/timeline-causal-read-service/query-timeline",
    "/api/v3/resolution": "/api/v3/query/world-read-service/get-resolution-history",
    "/api/v3/coverage": "/api/v3/query/world-read-service/query-coverage",
    "/api/v3/observations": "/api/v3/query/ehs-query-service/query-observations",
    "/api/v3/ehs/questions": "/api/v3/query/ehs-query-service/query-questions",
    "/api/v3/ehs/evidence": "/api/v3/query/ehs-query-service/query-evidence-items",
    "/api/v3/ehs/claims": "/api/v3/query/ehs-query-service/query-claims",
    "/api/v3/ehs/reviews": "/api/v3/query/ehs-query-service/query-review-reports",
    "/api/v3/ehs/products": "/api/v3/query/ehs-query-service/query-products",
    "/api/v3/qualifications": "/api/v3/query/qualification-read-service/query-qualifications",
}

_QUERY_TEMPLATES: tuple[tuple[re.Pattern[str], str, str], ...] = (
    (re.compile(r"^/api/v3/baselines/([^/]+)$"), "/api/v3/query/provenance-graph-service/get-artifact", "baseline_id"),
    (re.compile(r"^/api/v3/authority/([^/]+)$"), "/api/v3/query/governance-read-service/get-capability-decision", "subject_id"),
    (re.compile(r"^/api/v3/worlds/([^/]+)/branches$"), "/api/v3/query/branch-read-service/list-branches", "world_id"),
    (re.compile(r"^/api/v3/checkpoints/([^/]+)$"), "/api/v3/query/hws-read-service/get-checkpoint-lineage", "checkpoint_id"),
    (re.compile(r"^/api/v3/entities/([^/]+)$"), "/api/v3/query/entity-read-service/get-entity", "entity_id"),
    (re.compile(r"^/api/v3/entities/([^/]+)/lineage$"), "/api/v3/query/entity-read-service/get-lineage", "entity_id"),
    (re.compile(r"^/api/v3/entities/([^/]+)/agency$"), "/api/v3/query/entity-read-service/get-agency-episodes", "entity_id"),
    (re.compile(r"^/api/v3/causal-chains/([^/]+)$"), "/api/v3/query/timeline-causal-read-service/trace-cause", "causal_chain_id"),
)

_COMMAND_ALIASES: dict[str, str] = {
    "/api/v3/commands/execution/preflight": "world_execution.preflight",
    "/api/v3/commands/execution/start": "world_execution.start",
    "/api/v3/commands/execution/cancel-safe-boundary": "world_execution.cancel_safe_boundary",
    "/api/v3/commands/canon-delivery/validate": "canon_delivery.validate",
    "/api/v3/commands/canon-delivery/commit": "canon_delivery.commit",
}

_GROUPED_COMMAND_ALIASES: dict[str, frozenset[str]] = {
    "/api/v3/commands/ehs/activities": frozenset({
        "activity_plan.create_draft", "activity_plan.revise", "activity_plan.validate", "agent_activity.submit",
    }),
    "/api/v3/commands/ehs/submissions": frozenset({
        "review_submission.seal", "review_submission.reseal_after_revision",
    }),
    "/api/v3/commands/ehs/reviews": frozenset({
        "independence_assessment.request", "review_assignment.evaluate", "review_assignment.commit",
        "review_report.submit", "adjudication.record",
    }),
    "/api/v3/commands/governance/import": frozenset({
        "governance_package.validate", "governance_package.commit",
    }),
    "/api/v3/commands/proposals": frozenset({
        "resolution_proposal.create", "resolution_proposal.revise",
        "entity_change_proposal.create", "entity_change_proposal.revise",
    }),
    "/api/v3/commands/branches/proposals": frozenset({
        "branch_proposal.create", "branch_proposal.revise",
    }),
    "/api/v3/commands/artifacts/export": frozenset({
        "status_evidence.export", "branch_comparison.export", "review_bundle.export",
        "provenance_graph.export", "audit_bundle.export", "diagnostics_bundle.export",
        "authority_evidence.export",
    }),
}


def _alias_error(detail_reason: str, **details: Any) -> ControlError:
    return ControlError(ErrorDescriptor(
        "EW-PROTO-422-ALIAS_ROUTE_INVALID",
        "ALIAS_ROUTE_INVALID",
        "Convenience route cannot be resolved to one normative operation.",
        details={"detail_reason": detail_reason, **details},
    ))


def _bind(payload: Mapping[str, Any], name: str, encoded_value: str) -> Mapping[str, Any]:
    value = unquote(encoded_value, errors="strict")
    existing = payload.get(name)
    if existing is not None and existing != value:
        raise _alias_error("ALIAS_RESOURCE_MISMATCH", field=name)
    return {**payload, name: value}


class ConvenienceRouteResolver:
    """Resolve mandatory resource aliases onto the normative route catalog.

    Group aliases inspect only the exact ``command_type`` routing field and
    then dispatch through the same normative handler; they never replace the
    command envelope's requested-action authorization or write boundary.
    """

    def __init__(self, catalog: RouteCatalog) -> None:
        self.catalog = catalog
        targets = set(_QUERY_ALIASES.values()) | {item[1] for item in _QUERY_TEMPLATES}
        targets |= {f"/api/v3/commands/{item}" for item in _COMMAND_ALIASES.values()}
        targets |= {f"/api/v3/commands/{item}" for values in _GROUPED_COMMAND_ALIASES.values() for item in values}
        for path in sorted(targets):
            catalog.resolve("POST" if "/commands/" in path else "GET", path)

    @property
    def mandatory_aliases(self) -> tuple[str, ...]:
        query_templates = tuple(item[0].pattern for item in _QUERY_TEMPLATES)
        return tuple(sorted((*_QUERY_ALIASES, *query_templates, "/api/v3/audit/receipts", *_COMMAND_ALIASES, *_GROUPED_COMMAND_ALIASES)))

    def resolve(self, method: str, path: str, payload: Mapping[str, Any]) -> AliasResolution | None:
        normalized_method = method.upper()
        if normalized_method == "GET":
            target = _QUERY_ALIASES.get(path)
            if target is not None:
                return AliasResolution("GET", target, payload)
            if path == "/api/v3/audit/receipts":
                return AliasResolution("GET", None, payload, "audit-receipts")
            for pattern, candidate, field in _QUERY_TEMPLATES:
                match = pattern.fullmatch(path)
                if match:
                    return AliasResolution("GET", candidate, _bind(payload, field, match.group(1)))
            return None
        if normalized_method == "POST":
            fixed = _COMMAND_ALIASES.get(path)
            if fixed is not None:
                return AliasResolution("POST", f"/api/v3/commands/{fixed}", payload)
            allowed = _GROUPED_COMMAND_ALIASES.get(path)
            if allowed is not None:
                command_type = payload.get("command_type")
                if not isinstance(command_type, str) or command_type not in allowed:
                    raise _alias_error("ALIAS_COMMAND_TYPE_NOT_ALLOWED", path=path, command_type=command_type)
                return AliasResolution("POST", f"/api/v3/commands/{command_type}", payload)
        return None
