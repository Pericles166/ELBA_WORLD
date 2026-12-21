from __future__ import annotations

from datetime import datetime, timezone
from typing import Iterable

from .models import AuthorityRecord, AuthorityResolution


class AuthorityResolver:
    """Resolve explicit authority lineage; timestamps never choose a winner."""

    def __init__(self, records: Iterable[AuthorityRecord], *, external_inventory_complete: bool = False) -> None:
        materialized = tuple(records)
        self._records = {record.record_id: record for record in materialized}
        if len(self._records) != len(materialized):
            raise ValueError("duplicate authority record id")
        self.external_inventory_complete = external_inventory_complete

    def resolve(self, subject_id: str, requested_scope: str, *, at: datetime | None = None) -> AuthorityResolution:
        instant = at or datetime.now(timezone.utc)
        candidates = [record for record in self._records.values() if record.subject_id == subject_id and requested_scope in record.scope]
        evidence = tuple(record.ref for record in sorted(candidates, key=lambda item: item.record_id))
        if not candidates:
            if not self.external_inventory_complete:
                return AuthorityResolution(
                    "EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED", subject_id, requested_scope, None, evidence,
                    ("No scope-matching local record establishes completeness of external authority.",),
                    "LOCAL_WORKSPACE_ONLY",
                )
            return AuthorityResolution("INACTIVE", subject_id, requested_scope, None, evidence, ("No effective record.",))

        invalid = [r for r in candidates if not r.signature_valid or not r.trust_valid]
        valid = [r for r in candidates if r.signature_valid and r.trust_valid]
        active = [r for r in valid if r.status == "ACTIVE" and r.valid_from <= instant and (r.valid_until is None or instant < r.valid_until)]
        revoked_ids = {target for record in valid for target in record.revokes if record.valid_from <= instant}
        superseded_ids = {target for record in valid for target in record.supersedes if record.valid_from <= instant}
        active = [record for record in active if record.record_id not in revoked_ids and record.record_id not in superseded_ids]

        if len(active) > 1:
            return AuthorityResolution("CONFLICT", subject_id, requested_scope, None, evidence, ("Multiple non-superseding active records.",))
        if len(active) == 1:
            selected = active[0]
            if selected.delegation_parent:
                parent = self._records.get(selected.delegation_parent)
                if not parent or not parent.signature_valid or not parent.trust_valid or requested_scope not in parent.scope:
                    return AuthorityResolution("INCOMPLETE", subject_id, requested_scope, None, evidence, ("Delegation parent is absent or invalid.",))
            return AuthorityResolution("EFFECTIVE", subject_id, requested_scope, selected.ref, evidence)
        if any(record.record_id in revoked_ids for record in candidates):
            return AuthorityResolution("REVOKED", subject_id, requested_scope, None, evidence)
        if any(record.record_id in superseded_ids for record in candidates):
            return AuthorityResolution("SUPERSEDED", subject_id, requested_scope, None, evidence)
        if invalid:
            return AuthorityResolution("INCOMPLETE", subject_id, requested_scope, None, evidence, ("Signature or trust validation failed.",))
        return AuthorityResolution("INACTIVE", subject_id, requested_scope, None, evidence)
