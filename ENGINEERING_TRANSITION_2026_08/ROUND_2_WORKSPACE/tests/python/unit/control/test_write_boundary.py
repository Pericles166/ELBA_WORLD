import tempfile, unittest
from pathlib import Path
from elba_control.security.write_boundary import WriteBoundaryPolicy

class WriteBoundaryTest(unittest.TestCase):
    def test_traversal_absolute_and_unknown_boundary_fail_closed(self):
        with tempfile.TemporaryDirectory() as root:
            policy = WriteBoundaryPolicy({"EHS_STORE": root})
            self.assertFalse(policy.resolve("EHS_STORE", "../Canon/x").allowed)
            self.assertFalse(policy.resolve("EHS_STORE", Path(root).anchor + "x").allowed)
            self.assertFalse(policy.resolve("CANON_STORE", "x").allowed)
            self.assertTrue(policy.resolve("EHS_STORE", "claim/c1.json").allowed)
