from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from elba_world_runtime.identity import TypedRef


@dataclass(frozen=True, slots=True)
class AuthorityRecord:
    record_id: str
    revision: str
    sha256: str
    subject_id: str
    scope: tuple[str, ...]
    valid_from: datetime
    valid_until: datetime | None
    transaction_time: datetime
    status: str
    signature_verification_ref: TypedRef | None
    trust_verification_ref: TypedRef | None
    supersedes: tuple[str, ...] = ()
    revokes: tuple[str, ...] = ()
    delegation_parent: str | None = None
    source_ref: TypedRef | None = None

    @property
    def signature_valid(self) -> bool:
        return self.signature_verification_ref is not None

    @property
    def trust_valid(self) -> bool:
        return self.trust_verification_ref is not None

    @property
    def ref(self) -> dict:
        return TypedRef("object", self.sha256, self.record_id, self.revision).to_dict()


@dataclass(frozen=True, slots=True)
class AuthorityResolution:
    status: str
    subject_id: str
    requested_scope: str
    effective_ref: dict | None
    evidence_path: tuple[dict, ...]
    reasons: tuple[str, ...] = ()
    external_evidence_boundary: str | None = None
