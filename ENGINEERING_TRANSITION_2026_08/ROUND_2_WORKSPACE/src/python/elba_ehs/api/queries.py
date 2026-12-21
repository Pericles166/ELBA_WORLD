from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from ..catalog.store import EHSObjectStore
from ..core import ObjectRef, utc_now
from ..synthesis.dependency_invalidation import DependencyGraph


@dataclass(frozen=True, slots=True)
class QueryPage:
    items: tuple[Any, ...]
    refs: tuple[ObjectRef, ...]
    source_refs: tuple[ObjectRef, ...]
    projection_build_id: str
    as_of_transaction_time: datetime
    staleness: str
    next_cursor: int | None


class EHSQueryService:
    def __init__(
        self,
        store: EHSObjectStore,
        *,
        projection_build_id: str = "ehs-v3-direct-ledger",
        dependency_graph: DependencyGraph | None = None,
    ) -> None:
        self.store = store
        self.projection_build_id = projection_build_id
        self.dependency_graph = dependency_graph

    def query_kind(self, kind: str, *, cursor: int = 0, page_size: int = 100) -> QueryPage:
        if cursor < 0 or page_size < 1:
            raise ValueError("cursor/page_size invalid")
        records = self.store.records(kind=kind)
        page = records[cursor : cursor + page_size]
        next_cursor = cursor + page_size if cursor + page_size < len(records) else None
        if not page:
            staleness = "NOT_APPLICABLE"
        elif self.dependency_graph is None:
            staleness = "UNKNOWN"
        else:
            statuses = {
                self.dependency_graph.projection_status(record.ref) or "UNKNOWN"
                for record in page
            }
            staleness = (
                "SUSPENDED"
                if "SUSPENDED" in statuses
                else "STALE_PENDING_REVIEW"
                if "STALE_PENDING_REVIEW" in statuses
                else "CURRENT"
                if statuses == {"CURRENT"}
                else "UNKNOWN"
            )
        return QueryPage(
            items=tuple(record.value for record in page),
            refs=tuple(record.ref for record in page),
            source_refs=tuple(record.ref for record in page),
            projection_build_id=self.projection_build_id,
            as_of_transaction_time=utc_now(),
            staleness=staleness,
            next_cursor=next_cursor,
        )

    def resolve(self, ref: ObjectRef) -> Any:
        return self.store.resolve(ref)
