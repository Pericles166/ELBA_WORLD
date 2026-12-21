from __future__ import annotations

from dataclasses import replace
import unittest

from elba_ehs.catalog.observations import AdmissionDecision
from elba_ehs.core import EHSValidationError, object_ref_for
from elba_ehs.permissions.authorization import Authorizer
from elba_ehs.permissions.capabilities import Capability

from .fixtures import admitted_evidence, charter, ref, snapshot


class EvidenceAdmissionTests(unittest.TestCase):
    def test_admitted_item_binds_exact_admission_source_and_observation(self) -> None:
        charter_ref = object_ref_for("research-charter", "charter-1", 1, charter())
        _, _, admission, admission_ref, evidence, _ = admitted_evidence(charter_ref)
        evidence.validate_against(admission, admission_ref)

        with self.assertRaisesRegex(EHSValidationError, "EHS_SOURCE_OUTSIDE_ADMISSION"):
            replace(evidence, source_ref=ref("source-instance", "different")).validate_against(admission, admission_ref)

    def test_rejected_material_cannot_become_evidence(self) -> None:
        charter_ref = object_ref_for("research-charter", "charter-1", 1, charter())
        _, _, admission, admission_ref, evidence, _ = admitted_evidence(charter_ref)
        rejected = replace(admission, decision=AdmissionDecision.REJECT)
        with self.assertRaisesRegex(EHSValidationError, "EHS_EVIDENCE_REJECTED"):
            evidence.validate_against(rejected, admission_ref)

    def test_evidence_admission_is_not_implied_by_researcher_role(self) -> None:
        authorizer = Authorizer()
        decision = authorizer.evaluate(snapshot(Capability.CLAIM_DRAFT.value), Capability.EVIDENCE_ADMIT, "admission-1")
        self.assertFalse(decision.allowed)
        self.assertEqual("DEFAULT_DENY", decision.reason_code)
