import tempfile, unittest
from pathlib import Path
from elba_control.commands.canon_delivery import CanonDeliveryGateway
from elba_control.protocol.errors import ControlError
from elba_control.security.write_boundary import WriteBoundaryPolicy

class CanonTrustMutationTest(unittest.TestCase):
    def test_trust_root_key_rejects_whole_package_before_write(self):
        with tempfile.TemporaryDirectory() as root:
            store=Path(root)/"canon"
            gateway=CanonDeliveryGateway(WriteBoundaryPolicy({"CANON_STORE":store}))
            package={"trust_root":"attacker", "members":[{"kind":"CANON_CONTENT_INDEX","relative_path":"index.json","content":{},"sha256":"0"*64}]}
            with self.assertRaises(ControlError) as raised: gateway.validate(package,current_frontier="1891-02")
            self.assertEqual("TRUST_ROOT_MUTATION_PROHIBITED",raised.exception.descriptor.reason_key)
            self.assertFalse(store.exists())
