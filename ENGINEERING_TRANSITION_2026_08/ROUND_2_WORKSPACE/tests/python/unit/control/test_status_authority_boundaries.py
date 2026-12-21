from __future__ import annotations

import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from elba_control.authority.models import AuthorityRecord
from elba_control.authority.resolver import AuthorityResolver
from elba_control.security.authorization import AuthorizationEvaluator, CapabilityGrant
from elba_control.security.write_boundary import WriteBoundaryPolicy
from elba_control.status.clocks import ClockKind, HistoricalClock, StatusFrontier
from elba_control.status.reducer import ProjectStatusReducer, StatusContribution
from elba_world_runtime.identity import TypedRef


class StatusAuthorityBoundaryTests(unittest.TestCase):
    def test_all_eight_clocks_and_frontiers_remain_separate(self) -> None:
        now = datetime.now(timezone.utc).isoformat()
        clocks = tuple(HistoricalClock(kind, f"value-{index}", "MONTH", None, None, "READY") for index, kind in enumerate(ClockKind))
        frontiers = (
            StatusFrontier("EXECUTION_ACTUAL", "1891-08", "CURRENT", None, (), now),
            StatusFrontier("CANON", "1891-02", "CURRENT", None, (), now),
            StatusFrontier("EHS_RESEARCH", "1891-02", "DEGRADED", None, (), now),
        )
        snapshot = ProjectStatusReducer().reduce([StatusContribution("fixture", "AVAILABLE", clocks, frontiers)])
        self.assertEqual(8, len(snapshot["clocks"]))
        self.assertEqual("1891-08", snapshot["frontiers"]["EXECUTION_ACTUAL"]["value"])
        self.assertEqual("1891-02", snapshot["frontiers"]["CANON"]["value"])
        self.assertNotIn("current_month", snapshot)

    def test_local_absence_does_not_deny_external_authority_existence(self) -> None:
        result = AuthorityResolver([], external_inventory_complete=False).resolve("subject", "RUN")
        self.assertEqual("EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED", result.status)

    def test_default_deny_ignores_role_labels(self) -> None:
        evaluator = AuthorizationEvaluator([])
        result = evaluator.evaluate(principal_id="role:administrator", requested_action="WORLD_EXECUTION_START", subject_id="world", lane="ACTUAL")
        self.assertEqual("DENY", result.decision)
        self.assertEqual("NO_EFFECTIVE_LOCAL_AUTHORITY", result.reason_key)

    def test_scope_exact_valid_grant_allows(self) -> None:
        now = datetime.now(timezone.utc)
        verification = TypedRef("object", "a" * 64, "urn:elba:grant-verification:g1", "1")
        grant = CapabilityGrant("g1", "p1", ("PREFLIGHT",), ("world",), ("DIAGNOSTIC",), (), now - timedelta(minutes=1), now + timedelta(minutes=1), verification)
        result = AuthorizationEvaluator([grant]).evaluate(principal_id="p1", requested_action="PREFLIGHT", subject_id="world", lane="DIAGNOSTIC")
        self.assertEqual("ALLOW", result.decision)

    def test_write_boundary_rejects_absolute_and_parent_escape(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            policy = WriteBoundaryPolicy({"TEST": directory})
            self.assertFalse(policy.resolve("TEST", "../escape.json").allowed)
            self.assertFalse(policy.resolve("TEST", Path(directory).anchor + "escape.json").allowed)
            self.assertTrue(policy.resolve("TEST", "safe/object.json").allowed)


if __name__ == "__main__":
    unittest.main()
