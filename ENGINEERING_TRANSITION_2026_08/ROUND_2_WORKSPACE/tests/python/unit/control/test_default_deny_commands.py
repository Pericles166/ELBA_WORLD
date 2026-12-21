import unittest
from elba_control.security.authorization import AuthorizationEvaluator

class DefaultDenyTest(unittest.TestCase):
    def test_ui_role_label_confers_no_capability(self):
        result = AuthorizationEvaluator().evaluate(principal_id="Governance Administrator", requested_action="CANON_COMMIT", subject_id="canon", lane="CANON")
        self.assertEqual(("DENY", "NO_EFFECTIVE_LOCAL_AUTHORITY"), (result.decision, result.reason_key))
