from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from ..core import EHSValidationError, require_nonempty


@dataclass(frozen=True, slots=True)
class PrincipalIdentity:
    principal_id: str
    identity_provider: str
    credential_key_id: str
    authenticated_at: datetime
    assurance_level: str
    session_id: str

    def __post_init__(self) -> None:
        for name in ("principal_id", "identity_provider", "credential_key_id", "assurance_level", "session_id"):
            require_nonempty(getattr(self, name), name)
        if self.authenticated_at.tzinfo is None:
            raise EHSValidationError("EHS_NAIVE_TIME", "authenticated_at must be timezone-aware")
