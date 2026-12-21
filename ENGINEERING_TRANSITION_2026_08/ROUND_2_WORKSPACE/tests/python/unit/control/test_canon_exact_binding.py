import unittest
from elba_control.integrity.canon_binding import CanonAdmission, verify_canon_binding

class CanonExactBindingTest(unittest.TestCase):
    def test_same_month_wrong_branch_or_checkpoint_is_invalid(self):
        admission = CanonAdmission("a"*64,"b"*64,"c"*64,"d"*64,"e"*64,"f"*64,"1891-02","ACTIVE")
        candidate = {name:getattr(admission,name) for name in ("decision_sha256","branch_sha256","realization_sha256","run_sha256","input_checkpoint_sha256","output_checkpoint_sha256","target_frontier")}
        self.assertEqual("CANON_VERIFIED", verify_canon_binding(admission,candidate,canon_frontier="1891-02")[0])
        candidate["branch_sha256"]="0"*64
        self.assertEqual("CANON_BINDING_INVALID", verify_canon_binding(admission,candidate,canon_frontier="1891-02")[0])
