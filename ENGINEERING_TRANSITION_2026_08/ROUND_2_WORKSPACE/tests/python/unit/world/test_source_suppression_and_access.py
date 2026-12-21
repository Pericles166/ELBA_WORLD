from __future__ import annotations

from pathlib import Path

import pytest

from elba_world_runtime.canonical_json import canonical_sha256

from .helpers import instant, ref
from .test_source_observation_evidence_chain import source_chain


def test_source_lifecycle_is_append_only_and_suppression_produces_silence(tmp_path: Path):
    chain = source_chain(tmp_path, include_access=False)
    original_ref = chain.source_ref

    first_access = chain.archive.access(
        source_id=chain.source.source_id,
        observer_ref=chain.observer_ref,
        observer_roles=frozenset(),
        historical_access_time=instant("1891-01-02T00:00:00"),
        recorded_access_time="2026-08-25T02:00:00Z",
        mechanism="archive-reading-room",
        authorization_ref=ref("access-authorization"),
        result_sha256=canonical_sha256({"visible": "redacted copy"}),
        access_event_id="access-before-suppression",
        custody_refs=(ref("custody"),),
    )
    assert first_access.access_time == instant("1891-01-02T00:00:00")
    assert chain.archive.access_transaction_time(first_access.access_event_id) == "2026-08-25T02:00:00Z"
    assert first_access.redactions == ({"selector": "$.private_note", "reason": "ACCESS_POLICY"},)

    suppressed = chain.source.suppress(ref("suppression-event"))
    suppressed_ref = chain.archive.add(suppressed, previous_revision_ref=original_ref)
    assert suppressed_ref != original_ref
    assert chain.archive.get(original_ref) == chain.source
    assert chain.archive.get(suppressed_ref).preservation_state == "SUPPRESSED"
    with pytest.raises(PermissionError, match="unavailable"):
        chain.archive.access(
            source_id=chain.source.source_id,
            observer_ref=chain.observer_ref,
            observer_roles=frozenset(),
            historical_access_time=instant("1891-01-03T00:00:00"),
            recorded_access_time="2026-08-25T03:00:00Z",
            mechanism="archive-reading-room",
            authorization_ref=ref("access-authorization"),
            result_sha256=canonical_sha256({"visible": "none"}),
            access_event_id="access-after-suppression",
        )

    destroyed = suppressed.destroy(ref("destruction-event"))
    destroyed_ref = chain.archive.add(destroyed, previous_revision_ref=suppressed_ref)
    assert chain.archive.get(destroyed_ref).preservation_state == "DESTROYED"
    assert chain.archive.get(suppressed_ref).preservation_state == "SUPPRESSED"


def test_access_cannot_precede_source_production(tmp_path: Path):
    chain = source_chain(tmp_path, include_access=False)
    with pytest.raises(ValueError, match="predates source production"):
        chain.archive.access(
            source_id=chain.source.source_id,
            observer_ref=chain.observer_ref,
            observer_roles=frozenset(),
            historical_access_time=instant("1890-12-31T00:00:00"),
            recorded_access_time="2026-08-25T03:00:00Z",
            mechanism="archive-reading-room",
            authorization_ref=ref("access-authorization"),
            result_sha256=canonical_sha256({"visible": "impossible"}),
            access_event_id="access-before-production",
        )
