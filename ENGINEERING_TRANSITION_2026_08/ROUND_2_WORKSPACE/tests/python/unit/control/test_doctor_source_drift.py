import tempfile, unittest
from pathlib import Path
from elba_control.adapters.hwsctl import HwsctlAdapter
from elba_control.commands.doctor import DoctorCommand
from elba_control.integrity.manifests import ManifestMember, file_sha256
from workspace_guard import PROJECT_ROOT

class DoctorSourceDriftTest(unittest.TestCase):
    def test_byte_changed_live_controller_is_not_qualified_successor(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "controller.py"
            path.write_text("before", encoding="utf-8")
            expected = ManifestMember("controller.py", path.stat().st_size, file_sha256(path), "qualified.zip", "installer-v1")
            path.write_text("after", encoding="utf-8")
            report = HwsctlAdapter(root, import_origin="protected-import-manifest").doctor([expected])
            self.assertEqual("DRIFTED", report["source_drift"])
            self.assertFalse(report["qualified_successor"])

    def test_v3_doctor_verifies_exact_41_40_reconciliation_against_live_read_only_tree(self):
        workspace = Path(__file__).resolve().parents[4]
        report = DoctorCommand().inspect_controller_reconciliation(
            drift_binding_path=workspace / "evidence/migrations/controller-drift-binding.json",
            live_controller_root=PROJECT_ROOT / "HWS/controller/hwsctl",
            provenance_paths=(
                workspace / "migrations/import-manifests/controller-activation-evidence.json",
                workspace / "migrations/import-manifests/current-controller-source.json",
            ),
        )
        self.assertEqual("DRIFT_CONFIRMED_NOT_A_QUALIFIED_SUCCESSOR", report["status"])
        self.assertEqual((41, 40), (report["qualified_subject"]["file_count"], report["live_subject"]["file_count"]))
        self.assertEqual({"added": 0, "removed": 1, "modified": 4, "unchanged": 36}, report["comparison_counts"])
        self.assertTrue(report["source_drift_detected"])
        self.assertFalse(report["qualified_successor"])
