import unittest
from datetime import datetime, timedelta, timezone
from elba_control.status.staleness import evaluate

class StaleDeclarationTest(unittest.TestCase):
    def test_supersession_and_dependency_are_evidence_not_filename_recency(self):
        now = datetime.now(timezone.utc)
        result = evaluate(valid_until=now + timedelta(days=1), transaction_time=now - timedelta(days=1), superseded=True, dependencies_current=False, at=now)
        self.assertEqual("STALE", result.status)
        self.assertEqual({"SUPERSEDED", "DEPENDENCY_STALE"}, set(result.reasons))
