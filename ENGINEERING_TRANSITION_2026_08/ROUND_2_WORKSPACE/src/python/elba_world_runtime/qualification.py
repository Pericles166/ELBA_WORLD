"""Exact-subject, non-transitive qualification records and resolution."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from .identity import TypedRef, system_instant


@dataclass(frozen=True)
class QualificationRecord:
    qualification_id: str
    profile_id: str
    profile_revision: str
    subject_ref: TypedRef
    subject_dependency_refs: tuple[TypedRef, ...]
    environment_ref: TypedRef
    scope: frozenset[str]
    intended_use: frozenset[str]
    claims_permitted: tuple[str, ...]
    claims_excluded: tuple[str, ...]
    status: str
    issued_at: str
    valid_from: str
    valid_until: str | None
    issuer_ref: TypedRef
    authority_ref: TypedRef
    requalification_triggers: tuple[str, ...] = ()


@dataclass(frozen=True)
class QualificationDecision:
    status: str
    subject_ref: TypedRef
    profile_id: str
    use: str
    reasons: tuple[str, ...]


class QualificationResolver:
    def evaluate(self, records: tuple[QualificationRecord, ...], subject_ref: TypedRef, profile_id: str, use: str, at_time: str, *, observed_dependency_refs: tuple[TypedRef, ...] | None = None, observed_environment_ref: TypedRef | None = None) -> QualificationDecision:
        matches = [r for r in records if r.profile_id == profile_id and r.subject_ref == subject_ref and use in r.intended_use]
        if not matches: return QualificationDecision("NOT_QUALIFIED", subject_ref, profile_id, use, ("no exact-subject/profile/use record",))
        if len(matches) > 1: return QualificationDecision("CONFLICT", subject_ref, profile_id, use, ("multiple qualification records",))
        record = matches[0]
        if observed_dependency_refs is not None:
            expected = {(ref.object_id, ref.revision_id, ref.sha256) for ref in record.subject_dependency_refs}
            observed = {(ref.object_id, ref.revision_id, ref.sha256) for ref in observed_dependency_refs}
            if observed != expected:
                return QualificationDecision("SUBJECT_DRIFT", subject_ref, profile_id, use, ("exact dependency binding changed",))
        if observed_environment_ref is not None and observed_environment_ref != record.environment_ref:
            return QualificationDecision("SUBJECT_DRIFT", subject_ref, profile_id, use, ("exact environment binding changed",))
        now = datetime.fromisoformat(system_instant(at_time).replace("Z", "+00:00")); start = datetime.fromisoformat(system_instant(record.valid_from).replace("Z", "+00:00")); end = datetime.fromisoformat(system_instant(record.valid_until).replace("Z", "+00:00")) if record.valid_until else None
        if now < start or (end and now >= end): return QualificationDecision("EXPIRED", subject_ref, profile_id, use, ("outside validity interval",))
        return QualificationDecision(record.status, subject_ref, profile_id, use, ())

    @staticmethod
    def successor_inherits(_: QualificationRecord, __: TypedRef) -> bool:
        return False
