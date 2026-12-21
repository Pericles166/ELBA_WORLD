from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Callable, Mapping

from ..protocol.errors import ControlError, ErrorDescriptor


def validate_page_request(value: Mapping[str, Any] | None) -> dict[str, Any]:
    page = dict(value or {})
    limit = int(page.get("limit", 100))
    if limit < 1 or limit > 500:
        raise ControlError(ErrorDescriptor("EW-QUERY-422-PAGE_LIMIT_INVALID", "PAGE_LIMIT_INVALID", "Page limit must be between 1 and 500."))
    return {"cursor": page.get("cursor"), "limit": limit, "sort": page.get("sort"), "filter": page.get("filter")}


class QueryService:
    def __init__(self, service_id: str, providers: Mapping[str, Callable[[Mapping[str, Any]], Any]] | None = None) -> None:
        self.service_id = service_id
        self.providers = dict(providers or {})

    def execute(self, operation_id: str, request: Mapping[str, Any]) -> dict[str, Any]:
        snapshot = request.get("snapshot_token")
        if not snapshot:
            raise ControlError(ErrorDescriptor("EW-QUERY-422-SNAPSHOT_REQUIRED", "SNAPSHOT_REQUIRED", "Query requires one snapshot token."))
        page = validate_page_request(request.get("page")) if operation_id.lower().startswith(("list", "query")) else None
        provider = self.providers.get(operation_id)
        as_of = datetime.now(timezone.utc).isoformat()
        if provider is None:
            return {
                "schema_version": "3.0.0", "snapshot_id": snapshot, "snapshot_as_of": as_of,
                "source_refs": [], "items": [], "next_cursor": None, "partial": True, "restricted": False,
                "stable_ordering_key": "identity", "status": "DEGRADED", "reason_key": "COMPONENT_UNAVAILABLE",
                "service_id": self.service_id, "operation_id": operation_id, "page": page,
            }
        result = provider(request)
        projection = dict(result) if isinstance(result, Mapping) else {"result": result}
        response = {
            "schema_version": "3.0.0",
            "snapshot_id": projection.get("snapshot_id", snapshot),
            "snapshot_as_of": projection.get("snapshot_as_of", as_of),
            "source_refs": list(projection.get("source_refs", [])),
            "items": list(projection.get("items", [])),
            "next_cursor": projection.get("next_cursor"),
            "partial": bool(projection.get("partial", False)),
            "restricted": bool(projection.get("restricted", False)),
            "stable_ordering_key": str(projection.get("stable_ordering_key", "identity")),
            "status": str(projection.get("status", "READY")),
            "service_id": self.service_id,
            "operation_id": operation_id,
            "page": page,
            "result": result,
        }
        for field in ("reason_key", "frontiers", "clocks", "components", "errors", "integrity_summary", "permissions"):
            if field in projection:
                response[field] = projection[field]
        return response
