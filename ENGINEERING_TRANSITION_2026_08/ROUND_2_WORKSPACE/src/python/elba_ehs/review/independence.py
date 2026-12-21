from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any, Callable

from ..core import EHSValidationError, ObjectRef, content_sha256, require_nonempty, utc_now


class IndependenceResult(str, Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    UNRESOLVED = "UNRESOLVED"


@dataclass(frozen=True, slots=True)
class IndependenceProfile:
    profile_id: str
    revision: int
    require_distinct_principal: bool = True
    require_distinct_agent_instance: bool = True
    require_distinct_session: bool = True
    require_distinct_provider: bool = False
    require_distinct_model: bool = False
    required_conflict_attributes: tuple[str, ...] = (
        "personnel",
        "organization",
        "provider",
        "model",
        "tooling",
    )

    def __post_init__(self) -> None:
        require_nonempty(self.profile_id, "profile_id")
        if self.revision < 1:
            raise EHSValidationError("EHS_INVALID_REVISION", "profile revision must be >= 1")


@dataclass(frozen=True, slots=True)
class IndependenceInputs:
    submission_ref: ObjectRef
    frozen_packet_sha256: str
    submitter_principal_id: str
    submitter_agent_instance_id: str | None
    submitter_session_id: str
    submitter_provider_id: str | None
    submitter_model_id: str | None
    reviewer_principal_id: str
    reviewer_agent_instance_id: str | None
    reviewer_session_id: str
    reviewer_provider_id: str | None
    reviewer_model_id: str | None
    shared_mutable_conversation: bool
    shared_hidden_scratch_state: bool
    shared_mutable_memory: bool
    reviewer_permission_snapshot_ref: ObjectRef | None
    reviewer_execution_ref: ObjectRef | None
    conflict_declarations: tuple[tuple[str, str], ...]
    frozen_packet_refs: tuple[ObjectRef, ...]
    supplemental_evidence_refs: tuple[ObjectRef, ...]
    supplemental_access_log_refs: tuple[ObjectRef, ...]

    def __post_init__(self) -> None:
        for name in ("submitter_principal_id", "submitter_session_id", "reviewer_principal_id", "reviewer_session_id"):
            require_nonempty(getattr(self, name), name)
        if content_sha256(self.frozen_packet_refs) != self.frozen_packet_sha256:
            raise EHSValidationError("EHS_REVIEW_PACKET_HASH_MISMATCH", "packet references do not match frozen hash")
        names = [name for name, _ in self.conflict_declarations]
        if len(names) != len(set(names)):
            raise EHSValidationError("EHS_CONFLICT_DECLARATION_DUPLICATE", "conflict attributes must be unique")


@dataclass(frozen=True, slots=True)
class IndependenceAssessment:
    assessment_id: str
    profile_ref: ObjectRef
    submission_ref: ObjectRef
    inputs: IndependenceInputs
    input_sha256: str
    result: IndependenceResult
    reason_codes: tuple[str, ...]
    assessed_by: str
    assessed_at: datetime
    assessment_sha256: str

    def __post_init__(self) -> None:
        require_nonempty(self.assessment_id, "assessment_id")
        require_nonempty(self.assessed_by, "assessed_by")
        if self.assessed_at.tzinfo is None:
            raise EHSValidationError("EHS_NAIVE_TIME", "assessment time must be timezone-aware")
        if not self.reason_codes:
            raise EHSValidationError("EHS_INDEPENDENCE_REASON_REQUIRED", "assessment requires machine reasons")
        if content_sha256(self.inputs) != self.input_sha256:
            raise EHSValidationError("EHS_INDEPENDENCE_INPUT_HASH_MISMATCH", "assessment input binding failed")
        expected = content_sha256(
            (
                self.assessment_id,
                self.profile_ref,
                self.submission_ref,
                self.input_sha256,
                self.result,
                self.reason_codes,
                self.assessed_by,
                self.assessed_at,
            )
        )
        if self.assessment_sha256 != expected:
            raise EHSValidationError("EHS_INDEPENDENCE_HASH_MISMATCH", "assessment hash is invalid")


def assess_independence(
    *,
    assessment_id: str,
    profile: IndependenceProfile,
    profile_ref: ObjectRef,
    inputs: IndependenceInputs,
    assessed_by: str,
    profile_resolver: Callable[[ObjectRef], Any],
    assessed_at: datetime | None = None,
) -> IndependenceAssessment:
    try:
        resolved_profile = profile_resolver(profile_ref)
    except KeyError as exc:
        raise EHSValidationError("EHS_INDEPENDENCE_PROFILE_UNRESOLVED", profile_ref.object_id) from exc
    if resolved_profile != profile:
        raise EHSValidationError("EHS_INDEPENDENCE_PROFILE_HASH_MISMATCH", "assessment binds another profile")
    failures: list[str] = []
    unresolved: list[str] = []
    if profile.require_distinct_principal and inputs.submitter_principal_id == inputs.reviewer_principal_id:
        failures.append("SAME_PRINCIPAL")
    if (
        profile.require_distinct_agent_instance
        and inputs.submitter_agent_instance_id is not None
        and inputs.submitter_agent_instance_id == inputs.reviewer_agent_instance_id
    ):
        failures.append("SAME_AGENT_INSTANCE")
    if profile.require_distinct_session and inputs.submitter_session_id == inputs.reviewer_session_id:
        failures.append("SAME_SESSION")
    if inputs.shared_mutable_conversation:
        failures.append("SHARED_MUTABLE_CONVERSATION")
    if inputs.shared_hidden_scratch_state:
        failures.append("SHARED_HIDDEN_SCRATCH_STATE")
    if inputs.shared_mutable_memory:
        failures.append("SHARED_MUTABLE_MEMORY")
    if profile.require_distinct_provider:
        if inputs.submitter_provider_id is None or inputs.reviewer_provider_id is None:
            unresolved.append("PROVIDER_ID_UNRESOLVED")
        elif inputs.submitter_provider_id == inputs.reviewer_provider_id:
            failures.append("SAME_PROVIDER")
    if profile.require_distinct_model:
        if inputs.submitter_model_id is None or inputs.reviewer_model_id is None:
            unresolved.append("MODEL_ID_UNRESOLVED")
        elif inputs.submitter_model_id == inputs.reviewer_model_id:
            failures.append("SAME_MODEL")
    declarations = dict(inputs.conflict_declarations)
    for attribute in profile.required_conflict_attributes:
        declaration = declarations.get(attribute, "").strip().casefold()
        if declaration in {"", "unknown", "unresolved", "not disclosed", "pending"}:
            unresolved.append(f"CONFLICT_ATTRIBUTE_MISSING:{attribute}")
        elif declaration not in {"none", "clear", "no conflict", "not applicable", "n/a"}:
            failures.append(f"CONFLICT_DECLARED:{attribute}")
    if inputs.reviewer_permission_snapshot_ref is None:
        unresolved.append("REVIEWER_PERMISSION_SNAPSHOT_MISSING")
    if inputs.reviewer_execution_ref is None:
        unresolved.append("REVIEWER_EXECUTION_RECORD_MISSING")
    if len(inputs.supplemental_evidence_refs) != len(inputs.supplemental_access_log_refs):
        failures.append("UNLOGGED_SUPPLEMENTAL_EVIDENCE")

    if failures:
        result = IndependenceResult.FAIL
        reasons = tuple(sorted(set(failures + unresolved)))
    elif unresolved:
        result = IndependenceResult.UNRESOLVED
        reasons = tuple(sorted(set(unresolved)))
    else:
        result = IndependenceResult.PASS
        reasons = ("STRUCTURAL_INDEPENDENCE_SATISFIED",)
    input_digest = content_sha256(inputs)
    effective_time = assessed_at or utc_now()
    unsigned = (
        assessment_id,
        profile_ref,
        inputs.submission_ref,
        input_digest,
        result,
        reasons,
        assessed_by,
        effective_time,
    )
    return IndependenceAssessment(
        assessment_id=assessment_id,
        profile_ref=profile_ref,
        submission_ref=inputs.submission_ref,
        inputs=inputs,
        input_sha256=input_digest,
        result=result,
        reason_codes=reasons,
        assessed_by=assessed_by,
        assessed_at=effective_time,
        assessment_sha256=content_sha256(unsigned),
    )
