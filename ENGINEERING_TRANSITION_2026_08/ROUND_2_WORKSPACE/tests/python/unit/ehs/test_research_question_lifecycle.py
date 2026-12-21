from __future__ import annotations

import unittest

from elba_ehs.core import EHSValidationError, object_ref_for
from elba_ehs.research.questions import QuestionStatus, transition_question

from .fixtures import charter, question


class ResearchQuestionLifecycleTests(unittest.TestCase):
    def test_question_transitions_create_successor_values_without_admitting_evidence(self) -> None:
        charter_value = charter()
        charter_ref = object_ref_for("research-charter", charter_value.charter_id, 1, charter_value)
        draft = question(charter_ref)
        approved = transition_question(draft, QuestionStatus.APPROVED_FOR_RESEARCH)
        active = transition_question(approved, QuestionStatus.ACTIVE)
        self.assertEqual(3, active.revision)
        self.assertEqual(QuestionStatus.DRAFT, draft.status)
        self.assertFalse(hasattr(active, "evidence_admission"))

    def test_invalid_status_skip_is_rejected(self) -> None:
        charter_value = charter()
        draft = question(object_ref_for("research-charter", charter_value.charter_id, 1, charter_value))
        with self.assertRaisesRegex(EHSValidationError, "EHS_INVALID_QUESTION_TRANSITION"):
            transition_question(draft, QuestionStatus.ANSWERED)
