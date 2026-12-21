from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from elba_control.audit.receipts import AuditReceiptService
from elba_control.commands.proposal_gateway import ProposalGateway
from elba_control.integrity.canon_binding import CanonAdmission, verify_canon_binding
from elba_control.protocol.errors import ControlError
from elba_control.security.write_boundary import WriteBoundaryPolicy
from elba_world_runtime.canonical_json import canonical_sha256


WORKSPACE = Path(__file__).resolve().parents[4]


def _resolution_proposal() -> dict:
    value = json.loads((WORKSPACE / "contracts/v3/fixtures/valid/proposal__proposal-envelope.json").read_text(encoding="utf-8"))
    value["proposal_id"] = "p1"
    value["payload_sha256"] = canonical_sha256(value["payload"])
    return value


class CanonProposalAuditTests(unittest.TestCase):
    def test_exact_canon_binding_rejects_same_month_wrong_checkpoint(self) -> None:
        admission = CanonAdmission("a" * 64, "b" * 64, "c" * 64, "d" * 64, "e" * 64, "f" * 64, "1891-02", "ACTIVE")
        candidate = {name: getattr(admission, name) for name in ("decision_sha256", "branch_sha256", "realization_sha256", "run_sha256", "input_checkpoint_sha256", "output_checkpoint_sha256", "target_frontier")}
        self.assertEqual("CANON_VERIFIED", verify_canon_binding(admission, candidate, canon_frontier="1891-02")[0])
        candidate["output_checkpoint_sha256"] = "0" * 64
        self.assertEqual("CANON_BINDING_INVALID", verify_canon_binding(admission, candidate, canon_frontier="1891-02")[0])

    def test_proposal_kind_store_mismatch_has_zero_writes(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            roots = {name: Path(directory) / name for name in ("PROPOSAL_RESOLUTION_STORE", "PROPOSAL_ENTITY_STORE", "PROPOSAL_BRANCH_STORE")}
            gateway = ProposalGateway(WriteBoundaryPolicy(roots))
            value = {"proposal_id": "p1", "revision": 1, "predecessor_ref": None, "base_snapshot_ref": {"sha256": "1" * 64}, "proposal_kind": "ENTITY_CHANGE", "logical_store": "PROPOSAL_RESOLUTION_STORE", "payload": {"schema": "resolution-change-proposal.schema.json"}}
            with self.assertRaises(ControlError) as raised:
                gateway.dispatch("resolution_proposal.create", value)
            self.assertEqual("EW-SCHEMA-422-PROPOSAL_KIND_MISMATCH", raised.exception.descriptor.code)
            self.assertFalse(any(Path(directory).rglob("*.json")))

    def test_proposal_create_changes_only_kind_partition(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            roots = {name: Path(directory) / name for name in ("PROPOSAL_RESOLUTION_STORE", "PROPOSAL_ENTITY_STORE", "PROPOSAL_BRANCH_STORE")}
            gateway = ProposalGateway(WriteBoundaryPolicy(roots))
            value = _resolution_proposal()
            validation = gateway.create_resolution(value, dry_run=True)
            result = gateway.create_resolution(value, confirmed_write_plan_hash=validation["write_plan_hash"])
            self.assertEqual(["PROPOSAL_RESOLUTION_STORE"], result["changed_destinations"])
            self.assertEqual(1, len(list(roots["PROPOSAL_RESOLUTION_STORE"].rglob("*.json"))))
            self.assertFalse(roots["PROPOSAL_ENTITY_STORE"].exists())

    def test_audit_receipt_is_content_bound_and_redacts_tokens(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            service = AuditReceiptService(Path(directory) / "audit.jsonl")
            reference = service.append("test", {"confirmation_token": "secret-value", "safe": "value"}, correlation_id="c1")
            record = json.loads((Path(directory) / "audit.jsonl").read_text(encoding="utf-8"))
            self.assertEqual(reference["sha256"], record["content_sha256"])
            self.assertNotIn("secret-value", json.dumps(record))


if __name__ == "__main__":
    unittest.main()
