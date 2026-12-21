from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Iterable, Mapping

from elba_world_runtime.canonical_json import canonical_sha256
from elba_world_runtime.identity import TypedRef


@dataclass(frozen=True, slots=True)
class CapabilityGrant:
    grant_id: str
    principal_id: str
    capabilities: tuple[str, ...]
    subject_ids: tuple[str, ...]
    lanes: tuple[str, ...]
    branches: tuple[str, ...]
    valid_from: datetime
    valid_until: datetime
    verification_receipt_ref: TypedRef | None
    revoked: bool = False
    delegation_depth: int = 0
    maximum_delegation_depth: int = 0

    @property
    def signature_valid(self) -> bool:
        return isinstance(self.verification_receipt_ref, TypedRef)


@dataclass(frozen=True, slots=True)
class PermissionDecision:
    decision: str
    reason_key: str
    requested_action: str
    principal_id: str
    grant_refs: tuple[str, ...]
    evaluated_at: str
    decision_sha256: str


class AuthorizationEvaluator:
    def __init__(self, grants: Iterable[CapabilityGrant] = ()) -> None:
        self._grants = tuple(grants)

    def evaluate(
        self,
        *,
        principal_id: str,
        requested_action: str,
        subject_id: str,
        lane: str,
        branch_id: str | None = None,
        at: datetime | None = None,
    ) -> PermissionDecision:
        instant = at or datetime.now(timezone.utc)
        accepted: list[str] = []
        reasons: list[str] = []
        for grant in self._grants:
            if grant.principal_id != principal_id:
                continue
            if not grant.signature_valid:
                reasons.append("SIGNATURE_INVALID")
                continue
            if grant.revoked:
                reasons.append("AUTHORITY_REVOKED")
                continue
            if not (grant.valid_from <= instant < grant.valid_until):
                reasons.append("AUTHORITY_EXPIRED")
                continue
            if grant.delegation_depth > grant.maximum_delegation_depth:
                reasons.append("DELEGATION_INVALID")
                continue
            if requested_action not in grant.capabilities:
                reasons.append("CAPABILITY_MISSING")
                continue
            if subject_id not in grant.subject_ids or lane not in grant.lanes:
                reasons.append("SCOPE_MISMATCH")
                continue
            if branch_id is not None and branch_id not in grant.branches:
                reasons.append("BRANCH_MISMATCH")
                continue
            accepted.append(grant.grant_id)
        allowed = bool(accepted)
        reason = "EFFECTIVE_CAPABILITY" if allowed else (sorted(set(reasons))[0] if reasons else "NO_EFFECTIVE_LOCAL_AUTHORITY")
        body = {
            "decision": "ALLOW" if allowed else "DENY",
            "reason_key": reason,
            "requested_action": requested_action,
            "principal_id": principal_id,
            "grant_refs": sorted(accepted),
            "evaluated_at": instant.isoformat(),
        }
        digest = canonical_sha256(body)
        return PermissionDecision(**body, decision_sha256=digest)
