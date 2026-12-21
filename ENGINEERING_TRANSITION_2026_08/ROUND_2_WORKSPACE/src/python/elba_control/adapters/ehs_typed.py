from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Mapping, Protocol

from elba_world_runtime.canonical_json import canonical_sha256


_QUERY_KIND = {
    "query-charters": "research-charter",
    "query-questions": "research-question",
    "query-activity-plans": "activity-plan",
    "query-sources": "source-instance",
    "query-access-events": "access-event",
    "query-observations": "observation-binding",
    "query-evidence-items": "evidence-item",
    "query-citations": "citation",
    "query-hypotheses": "hypothesis",
    "query-claims": "claim",
    "query-claim-evidence-links": "claim-evidence-link",
    "query-explanations": "causal-explanation",
    "query-counterfactual-comparisons": "counterfactual-comparison",
    "query-agent-runs": "agent-run",
    "query-review-submissions": "review-submission",
    "query-independence-assessments": "independence-assessment",
    "query-review-assignments": "review-assignment",
    "query-review-reports": "review-report",
    "query-adjudications": "adjudication",
    "query-syntheses": "synthesis",
    "query-revisions": "revision",
    "query-products": "historiographical-product",
    "query-revision-impacts": "revision-impact",
    "query-harm-representations": "harm-representation",
}


class CanonicalEhsStore(Protocol):
    def canonical_records(self, *, kind: str | None = None) -> tuple[Any, ...]: ...


class EhsQueryPort(Protocol):
    def query(self, operation: str, request: Mapping[str, Any]) -> Mapping[str, Any]: ...


@dataclass(frozen=True, slots=True)
class EhsControlCommand:
    command_type: str
    object_kind: str
    object_id: str
    revision: int
    canonical_object: Mapping[str, Any]
    predecessor_ref: Mapping[str, Any] | None
    permission_snapshot_ref: Mapping[str, Any]
    authority_ref: Mapping[str, Any]
    correlation_id: str


class EhsCommandPort(Protocol):
    def validate(self, command: EhsControlCommand) -> Mapping[str, Any]: ...
    def submit(self, command: EhsControlCommand) -> Mapping[str, Any]: ...
    def current_revision(self, object_kind: str, object_id: str) -> int: ...


class EhsStoreQueryPort:
    """Typed read projection over WP14's canonical governed EHS ledger."""

    def __init__(self, store: CanonicalEhsStore, *, projection_build_id: str = "elba-control-ehs-v3") -> None:
        self.store = store
        self.projection_build_id = projection_build_id

    def query(self, operation: str, request: Mapping[str, Any]) -> Mapping[str, Any]:
        kind = _QUERY_KIND.get(operation)
        if kind is None:
            raise ValueError(f"unsupported EHS query operation: {operation}")
        page = request.get("page", {})
        cursor_value = page.get("cursor") if isinstance(page, Mapping) else None
        cursor = int(cursor_value or 0)
        limit = int(page.get("limit", 100)) if isinstance(page, Mapping) else 100
        if cursor < 0 or limit < 1 or limit > 500:
            raise ValueError("invalid EHS query page")
        records = self.store.canonical_records(kind=kind)
        selected = records[cursor : cursor + limit]
        items = [dict(record.value) for record in selected]
        refs = [
            {
                "ref_type": "object",
                "object_id": record.ref.object_id,
                "revision_id": str(record.ref.revision),
                "sha256": record.ref.sha256,
                "schema_sha256": None,
                "artifact_path_hint": None,
                "valid_time": None,
                "selector": None,
            }
            for record in selected
        ]
        as_of = max((record.committed_at for record in selected), default=datetime.now(timezone.utc))
        return {
            "status": "READY",
            "items": items,
            "source_refs": refs,
            "next_cursor": cursor + limit if cursor + limit < len(records) else None,
            "partial": False,
            "restricted": False,
            "stable_ordering_key": "object_id/revision",
            "projection_build_id": self.projection_build_id,
            "as_of_transaction_time": as_of.isoformat(),
            "staleness": "FRESH",
            "integrity_summary": "WP14_CANONICAL_EHS_LEDGER",
            "projection_sha256": canonical_sha256({"kind": kind, "items": items, "refs": refs}),
        }


class EhsCtlAdapter:
    """EHS adapter exposing typed query/command ports and no HWS handle."""

    def __init__(self, query_port: EhsQueryPort | None, command_port: EhsCommandPort | None = None) -> None:
        self.query_port = query_port
        self.command_port = command_port

    def query(self, operation: str, request: Mapping[str, Any]) -> Mapping[str, Any]:
        if self.query_port is None:
            return {"status": "DEGRADED", "reason_key": "EHS_UNAVAILABLE", "items": [], "partial": True}
        return self.query_port.query(operation, request)
