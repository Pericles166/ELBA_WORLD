from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from ..core import EHSValidationError, ObjectRef, object_ref_for, require_nonempty


@dataclass(frozen=True, slots=True)
class CapabilityGrant:
    grant_id: str
    principal_id: str
    capability: str
    scope: tuple[str, ...]
    valid_from: datetime
    valid_until: datetime
    authority_ref: ObjectRef
    delegation_depth: int = 0
    revoked: bool = False

    def __post_init__(self) -> None:
        for field in ("grant_id", "principal_id", "capability"):
            require_nonempty(getattr(self, field), field)
        if self.valid_from.tzinfo is None or self.valid_until.tzinfo is None:
            raise EHSValidationError("EHS_NAIVE_TIME", "grant validity must be timezone-aware")
        if self.valid_until <= self.valid_from:
            raise EHSValidationError("EHS_INVALID_VALIDITY", "grant valid_until must follow valid_from")
        if self.delegation_depth < 0:
            raise EHSValidationError("EHS_INVALID_DELEGATION", "delegation_depth cannot be negative")
        if not self.scope or any(not isinstance(item, str) or not item.strip() for item in self.scope):
            raise EHSValidationError("EHS_INVALID_GRANT_SCOPE", "grant scope requires non-empty subjects")

    def covers(self, *, principal_id: str, capability: str, subject: str, at: datetime) -> bool:
        scope_ok = "*" in self.scope or subject in self.scope
        return (
            not self.revoked
            and self.principal_id == principal_id
            and self.capability == capability
            and self.valid_from <= at < self.valid_until
            and scope_ok
        )


@dataclass(frozen=True, slots=True)
class PermissionSnapshot:
    snapshot_id: str
    principal_id: str
    session_id: str
    captured_at: datetime
    grants: tuple[CapabilityGrant, ...] = ()
    source_refs: tuple[ObjectRef, ...] = ()

    def __post_init__(self) -> None:
        require_nonempty(self.snapshot_id, "snapshot_id")
        require_nonempty(self.principal_id, "principal_id")
        require_nonempty(self.session_id, "session_id")
        if self.captured_at.tzinfo is None:
            raise EHSValidationError("EHS_NAIVE_TIME", "captured_at must be timezone-aware")
        if any(grant.principal_id != self.principal_id for grant in self.grants):
            raise EHSValidationError("EHS_GRANT_PRINCIPAL_MISMATCH", "snapshot contains another principal's grant")
        authorities = set(self.source_refs)
        if any(grant.authority_ref not in authorities for grant in self.grants):
            raise EHSValidationError(
                "EHS_GRANT_AUTHORITY_UNBOUND", "every grant authority must be retained in snapshot source refs"
            )

    def ref(self, *, revision: int = 1) -> ObjectRef:
        return object_ref_for("permission-snapshot", self.snapshot_id, revision, self)
