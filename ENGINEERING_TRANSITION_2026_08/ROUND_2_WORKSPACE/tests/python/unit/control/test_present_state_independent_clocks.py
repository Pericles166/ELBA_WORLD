import unittest
from datetime import datetime, timezone
from elba_control.status.clocks import ClockKind, HistoricalClock, StatusFrontier
from elba_control.status.reducer import ProjectStatusReducer, StatusContribution

class IndependentClockTest(unittest.TestCase):
    def test_august_actual_february_canon_and_ehs_do_not_merge(self):
        now = datetime.now(timezone.utc).isoformat()
        clocks = tuple(HistoricalClock(kind, str(index), "MONTH", None, None, "READY") for index, kind in enumerate(ClockKind))
        frontiers = tuple(StatusFrontier(kind, value, "CURRENT", None, (), now) for kind, value in (("EXECUTION_ACTUAL", "1891-08"), ("CANON", "1891-02"), ("EHS_RESEARCH", "1891-02")))
        result = ProjectStatusReducer().reduce([StatusContribution("fixture", "AVAILABLE", clocks, frontiers)])
        self.assertEqual(8, len(result["clocks"]))
        self.assertNotIn("current_month", result)
        self.assertEqual({"1891-08", "1891-02"}, {result["frontiers"][key]["value"] for key in ("EXECUTION_ACTUAL", "CANON", "EHS_RESEARCH")})
