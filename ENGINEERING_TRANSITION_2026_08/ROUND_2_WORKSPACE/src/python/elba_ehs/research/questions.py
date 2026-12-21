from __future__ import annotations

from dataclasses import dataclass, replace
from enum import Enum

from ..core import EHSValidationError, ObjectRef, require_nonempty


class QuestionStatus(str, Enum):
    DRAFT = "DRAFT"
    APPROVED_FOR_RESEARCH = "APPROVED_FOR_RESEARCH"
    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"
    ANSWERED = "ANSWERED"
    CLOSED = "CLOSED"


_TRANSITIONS: dict[QuestionStatus, frozenset[QuestionStatus]] = {
    QuestionStatus.DRAFT: frozenset({QuestionStatus.APPROVED_FOR_RESEARCH, QuestionStatus.CLOSED}),
    QuestionStatus.APPROVED_FOR_RESEARCH: frozenset({QuestionStatus.ACTIVE, QuestionStatus.SUSPENDED, QuestionStatus.CLOSED}),
    QuestionStatus.ACTIVE: frozenset({QuestionStatus.SUSPENDED, QuestionStatus.ANSWERED, QuestionStatus.CLOSED}),
    QuestionStatus.SUSPENDED: frozenset({QuestionStatus.ACTIVE, QuestionStatus.CLOSED}),
    QuestionStatus.ANSWERED: frozenset({QuestionStatus.CLOSED, QuestionStatus.ACTIVE}),
    QuestionStatus.CLOSED: frozenset(),
}


@dataclass(frozen=True, slots=True)
class ResearchQuestion:
    question_id: str
    revision: int
    charter_ref: ObjectRef
    wording: str
    parent_question_ref: ObjectRef | None
    decomposition_refs: tuple[ObjectRef, ...]
    scope: str
    horizon: str
    vocabulary_refs: tuple[ObjectRef, ...]
    required_evidence: tuple[str, ...]
    evaluation_criteria: tuple[str, ...]
    comparison_requirements: tuple[str, ...]
    falsification_conditions: tuple[str, ...]
    claim_language_ceiling: str
    status: QuestionStatus
    dependency_refs: tuple[ObjectRef, ...]
    creator_principal_id: str
    provenance_refs: tuple[ObjectRef, ...]

    def __post_init__(self) -> None:
        for name in ("question_id", "wording", "scope", "horizon", "claim_language_ceiling", "creator_principal_id"):
            require_nonempty(getattr(self, name), name)
        if self.revision < 1:
            raise EHSValidationError("EHS_INVALID_REVISION", "question revision must be >= 1")
        if not self.evaluation_criteria:
            raise EHSValidationError("EHS_QUESTION_CRITERIA_REQUIRED", "question requires evaluation criteria")


def transition_question(question: ResearchQuestion, target: QuestionStatus) -> ResearchQuestion:
    if target not in _TRANSITIONS[question.status]:
        raise EHSValidationError(
            "EHS_INVALID_QUESTION_TRANSITION", f"{question.status.value} cannot transition to {target.value}"
        )
    return replace(question, revision=question.revision + 1, status=target)
