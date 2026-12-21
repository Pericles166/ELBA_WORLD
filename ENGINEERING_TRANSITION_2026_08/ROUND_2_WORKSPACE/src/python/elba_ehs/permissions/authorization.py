from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from ..core import EHSValidationError, utc_now
from .capabilities import EHS_FORBIDDEN_CAPABILITIES, Capability
from .policy import PermissionSnapshot


@dataclass(frozen=True, slots=True)
class AuthorizationDecision:
    allowed: bool
    capability: str
    principal_id: str
    subject: str
    reason_code: str
    grant_id: str | None = None


class Authorizer:
    """Capability-only, default-deny authorization for EHS actions."""

    def evaluate(
        self,
        snapshot: PermissionSnapshot,
        capability: Capability | str,
        subject: str,
        *,
        at: datetime | None = None,
    ) -> AuthorizationDecision:
        name = capability.value if isinstance(capability, Capability) else capability
        now = at or utc_now()
        if name in EHS_FORBIDDEN_CAPABILITIES:
            return AuthorizationDecision(False, name, snapshot.principal_id, subject, "EHS_BOUNDARY_FORBIDS_CAPABILITY")
        for grant in snapshot.grants:
            if grant.covers(principal_id=snapshot.principal_id, capability=name, subject=subject, at=now):
                return AuthorizationDecision(True, name, snapshot.principal_id, subject, "EXPLICIT_GRANT", grant.grant_id)
        return AuthorizationDecision(False, name, snapshot.principal_id, subject, "DEFAULT_DENY")

    def require(
        self,
        snapshot: PermissionSnapshot,
        capability: Capability | str,
        subject: str,
        *,
        at: datetime | None = None,
    ) -> AuthorizationDecision:
        decision = self.evaluate(snapshot, capability, subject, at=at)
        if not decision.allowed:
            raise EHSValidationError("EHS_PERMISSION_DENIED", decision.reason_code)
        return decision
