import hashlib
import tempfile
import unittest
import zipfile
from pathlib import Path

from hwsctl.evidence import verify_evidence_zip


class EvidenceTests(unittest.TestCase):
    def test_valid_zip(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "evidence.zip"
            payload = b"abc"
            digest = hashlib.sha256(payload).hexdigest()
            with zipfile.ZipFile(p, "w") as zf:
                zf.writestr("a.txt", payload)
                zf.writestr("SHA256SUMS.txt", f"{digest}  a.txt\n")
            result = verify_evidence_zip(p)
            self.assertTrue(result["passed"])


if __name__ == "__main__":
    unittest.main()
