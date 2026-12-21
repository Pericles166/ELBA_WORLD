import unittest
from pathlib import Path

from hwsctl.config import load_project_config
from hwsctl.jobs import validate_job_document


class JobPolicyTests(unittest.TestCase):
    def setUp(self):
        self.cfg = load_project_config(Path(r"D:\HWS"))

    def test_replay_job(self):
        result = validate_job_document(
            self.cfg,
            {
                "schema": "HWSCTL-JOB-1",
                "job_id": "x",
                "project": "ELBA_WORLD_EUROPE_1890",
                "operation": "REPLAY",
                "policy": {"automatic_retry": False, "reroll": False, "canon_authority": False},
            },
        )
        self.assertTrue(result["passed"])

    def test_official_month_requires_qualified_policy_and_exact_authority(self):
        result = validate_job_document(
            self.cfg,
            {
                "schema": "HWSCTL-JOB-1",
                "job_id": "x",
                "project": "ELBA_WORLD_EUROPE_1890",
                "operation": "OFFICIAL_MONTH_RUN",
                "months": 1,
                "input": {"checkpoint": "x", "checkpoint_sha256": "0" * 64},
                "authority": {"path": "missing.json", "sha256": "0" * 64},
                "policy": {
                    "automatic_retry": False,
                    "reroll": False,
                    "outcome_selection": False,
                    "canon_authority": False,
                },
            },
        )
        self.assertFalse(result["passed"])

    def test_noncanonical_requires_authority(self):
        result = validate_job_document(
            self.cfg,
            {
                "schema": "HWSCTL-JOB-1",
                "job_id": "x",
                "project": "ELBA_WORLD_EUROPE_1890",
                "operation": "NONCANONICAL_RUN",
                "months": 1,
                "input": {"checkpoint": "x", "checkpoint_sha256": "0" * 64},
                "policy": {"automatic_retry": False, "reroll": False, "canon_authority": False},
            },
        )
        self.assertFalse(result["passed"])


if __name__ == "__main__":
    unittest.main()
