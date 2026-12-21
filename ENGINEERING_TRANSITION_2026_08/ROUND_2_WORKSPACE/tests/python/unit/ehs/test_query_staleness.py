from __future__ import annotations

from elba_ehs.api.queries import EHSQueryService
from elba_ehs.catalog.store import EHSObjectStore
from elba_ehs.synthesis.dependency_invalidation import DependencyGraph

from .fixtures import charter


def test_query_staleness_is_derived_and_never_assumed_current() -> None:
    store = EHSObjectStore()
    value = charter()
    value_ref = store.append(
        kind="research-charter",
        object_id=value.charter_id,
        revision=value.revision,
        value=value,
    ).ref

    assert EHSQueryService(store).query_kind("research-charter").staleness == "UNKNOWN"
    assert EHSQueryService(store).query_kind("claim").staleness == "NOT_APPLICABLE"

    stale_graph = DependencyGraph()
    stale_graph.register(
        value_ref,
        classification="RESEARCH_CHARTER",
        status="STALE_PENDING_REVIEW",
    )
    assert (
        EHSQueryService(store, dependency_graph=stale_graph)
        .query_kind("research-charter")
        .staleness
        == "STALE_PENDING_REVIEW"
    )

    current_graph = DependencyGraph()
    current_graph.register(value_ref, classification="RESEARCH_CHARTER", status="CURRENT")
    assert (
        EHSQueryService(store, dependency_graph=current_graph)
        .query_kind("research-charter")
        .staleness
        == "CURRENT"
    )
