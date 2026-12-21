import tempfile
import unittest
from pathlib import Path

from hwsctl.bootstrap import initialize


class BootstrapTests(unittest.TestCase):
    def test_init_is_idempotent(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            first = initialize(root)
            second = initialize(root)
            self.assertTrue(first["passed"])
            self.assertEqual(first["config"]["status"], "INSTALLED")
            self.assertEqual(second["config"]["status"], "UNCHANGED_EXISTING_CONFIG")
            self.assertTrue(
                all(
                    row["status"] == "UNCHANGED_ALREADY_EXACT"
                    for row in second["governance_resources"].values()
                )
            )


if __name__ == "__main__":
    unittest.main()
