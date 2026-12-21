from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from ..core import EHSValidationError, ObjectRef, require_nonempty, require_sha256


@dataclass(frozen=True, slots=True)
class Revision:
    revision_id: str
    subject_ref: ObjectRef
    predecessor_ref: ObjectRef
    changed_fields: tuple[str, ...]
    change_reason: str
    author_principal_id: str
    agent_run_ref: ObjectRef | None
    dependency_refs: tuple[ObjectRef, ...]
    impact_preview_ref: ObjectRef
    supersedes_refs: tuple[ObjectRef, ...]
    created_at: datetime
    successor_content_sha256: str

    def __post_init__(self) -> None:
        for name in ("revision_id", "change_reason", "author_principal_id"):
            require_nonempty(getattr(self, name), name)
        if not self.changed_fields:
            raise EHSValidationError("EHS_REVISION_CHANGE_REQUIRED", "revision must name changed fields")
        if self.subject_ref != self.predecessor_ref:
            raise EHSValidationError("EHS_REVISION_PREDECESSOR_MISMATCH", "subject must be the exact predecessor")
        if self.created_at.tzinfo is None:
            raise EHSValidationError("EHS_NAIVE_TIME", "created_at must be timezone-aware")
        require_sha256(self.successor_content_sha256, "successor_content_sha256")


def create_revision(
    *,
    revision_id: str,
    predecessor_ref: ObjectRef,
    changed_fields: tuple[str, ...],
    change_reason: str,
    author_principal_id: str,
    agent_run_ref: ObjectRef | None,
    dependency_refs: tuple[ObjectRef, ...],
    impact_preview_ref: ObjectRef,
    supersedes_refs: tuple[ObjectRef, ...],
    created_at: datetime,
    successor_ref: ObjectRef,
    successor_value: object,
) -> Revision:
    if successor_ref.kind != predecessor_ref.kind or successor_ref.object_id != predecessor_ref.object_id:
        raise EHSValidationError(
            "EHS_REVISION_SUCCESSOR_SUBJECT_MISMATCH",
            "successor must retain the predecessor kind and stable object identity",
        )
    if successor_ref.revision != predecessor_ref.revision + 1:
        raise EHSValidationError(
            "EHS_REVISION_SUCCESSOR_SEQUENCE_INVALID",
            "successor revision must immediately follow the predecessor",
        )
    from ..validation.schemas import canonical_object_ref_for

    exact_successor_ref = canonical_object_ref_for(
        successor_ref.kind,
        successor_ref.object_id,
        successor_ref.revision,
        successor_value,
    )
    if successor_ref != exact_successor_ref:
        raise EHSValidationError(
            "EHS_REVISION_SUCCESSOR_HASH_MISMATCH",
            "successor ref does not bind the exact canonical contract payload",
        )
    return Revision(
        revision_id,
        predecessor_ref,
        predecessor_ref,
        changed_fields,
        change_reason,
        author_principal_id,
        agent_run_ref,
        dependency_refs,
        impact_preview_ref,
        supersedes_refs,
        created_at,
        successor_ref.sha256,
    )
