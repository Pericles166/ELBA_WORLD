import tempfile, unittest
from pathlib import Path
from elba_control.commands.proposal_gateway import ProposalGateway
from elba_control.protocol.errors import ControlError
from elba_control.security.write_boundary import WriteBoundaryPolicy

class ProposalIsolationTest(unittest.TestCase):
    def test_cross_kind_payload_writes_no_partition(self):
        with tempfile.TemporaryDirectory() as root:
            roots={name:Path(root)/name for name in ("PROPOSAL_RESOLUTION_STORE","PROPOSAL_ENTITY_STORE","PROPOSAL_BRANCH_STORE")}
            gateway=ProposalGateway(WriteBoundaryPolicy(roots))
            value={"proposal_id":"p","revision":1,"predecessor_ref":None,"base_snapshot_ref":{"sha256":"1"*64},"proposal_kind":"BRANCH_INTERVENTION","logical_store":"PROPOSAL_RESOLUTION_STORE","payload":{"schema":"resolution-change-proposal.schema.json"}}
            with self.assertRaises(ControlError): gateway.dispatch("resolution_proposal.create",value)
            self.assertFalse(any(Path(root).rglob("*.json")))
