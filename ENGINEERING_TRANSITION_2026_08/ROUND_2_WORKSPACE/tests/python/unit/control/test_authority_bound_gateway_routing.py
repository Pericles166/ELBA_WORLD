from __future__ import annotations

import base64
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from elba_control.commands.canon_delivery import CanonDeliveryGateway
from elba_control.commands.governance_package import GovernancePackageGateway
from elba_control.composition import (
    CANON_COMMANDS,
    EHS_COMMANDS,
    EXPORT_COMMANDS,
    GOVERNANCE_COMMANDS,
    OPERATIONS_COMMANDS,
    PROPOSAL_COMMANDS,
    command_gateway_kind,
)
from elba_control.integrity.canon_binding import CanonAdmission
from elba_control.protocol.errors import ControlError
from elba_control.protocol.routes import RouteCatalog
from elba_control.security.signatures import AuthorityEnvelopeVerifier, signing_message, trust_policy_sha256
from elba_control.security.write_boundary import WriteBoundaryPolicy
from elba_world_runtime.authority import TrustKey, TrustPolicy, ed25519_public_from_seed, ed25519_sign
from elba_world_runtime.canonical_json import canonical_sha256


WORKSPACE = Path(__file__).resolve().parents[4]
NOW = datetime(2026, 8, 25, 12, 0, tzinfo=timezone.utc)
SEED = bytes.fromhex("000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f")
ZERO = "0" * 64


def _b64(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")


def _typed_ref(object_id: str, revision: str = "1", sha256: str = ZERO) -> dict:
    return {
        "ref_type": "object", "object_id": object_id, "revision_id": revision,
        "sha256": sha256, "schema_sha256": None, "artifact_path_hint": None,
        "valid_time": None, "selector": None,
    }


def _policy(*, revoked: bool = False, prefixes=("urn:elba:governance:", "urn:elba:canon:")) -> TrustPolicy:
    key = TrustKey(
        key_id="test-root",
        public_key=ed25519_public_from_seed(SEED),
        subject="urn:elba:principal:test-signer",
        roles=frozenset({"SIGN", "DELEGATE"}),
        valid_from="2026-01-01T00:00:00Z",
        valid_until="2027-01-01T00:00:00Z",
        revoked_intervals=(("2026-08-24T00:00:00Z", None),) if revoked else (),
        permitted_subject_prefixes=tuple(prefixes),
        permitted_actions=frozenset({"GOVERNANCE_PACKAGE_IMPORT", "CANON_DELIVERY_COMMIT"}),
    )
    return TrustPolicy("urn:elba:trust:test", "1", {key.key_id: key}, frozenset({key.key_id}))


def _authority(payload: dict, *, action: str, subject: str, subject_type: str, policy: TrustPolicy | None = None) -> dict:
    policy = policy or _policy()
    payload_hash = canonical_sha256(payload)
    unsigned = {
        "authority_id": "urn:elba:authority:test",
        "revision_id": "1",
        "subject_ref": _typed_ref(subject),
        "action": action,
        "scope": {"subject_type": subject_type, "payload_sha256": payload_hash},
        "status": "ACTIVE",
        "valid_from": "2026-01-01T00:00:00Z",
        "valid_until": "2027-01-01T00:00:00Z",
        "supersedes": [],
        "authority_refs": [],
        "trust_policy_ref": _typed_ref(policy.policy_id, policy.revision_id, trust_policy_sha256(policy)),
        "payload_sha256": payload_hash,
    }
    raw_signature = ed25519_sign(SEED, signing_message(unsigned))
    return {
        **unsigned,
        "signature": {
            "profile": "ED25519/JCS-SHA256/v1",
            "key_id": "test-root",
            "signer_subject": "urn:elba:principal:test-signer",
            "signature_base64url": _b64(raw_signature),
            "signed_at": "2026-08-25T10:00:00Z",
            "trust_policy_ref": _typed_ref(policy.policy_id, policy.revision_id, trust_policy_sha256(policy)),
        },
    }


def _verifier(policy: TrustPolicy | None = None) -> AuthorityEnvelopeVerifier:
    return AuthorityEnvelopeVerifier(policy or _policy(), clock=lambda: NOW)


class TypedGatewayRoutingTests(unittest.TestCase):
    def test_all_69_normative_commands_have_exactly_one_typed_gateway(self) -> None:
        catalog = RouteCatalog.load(WORKSPACE / "contracts/v3/protocol/route-catalog.json")
        commands = {str(entry.command_type) for entry in catalog.entries if entry.kind == "command"}
        groups = (EXPORT_COMMANDS, OPERATIONS_COMMANDS, CANON_COMMANDS, PROPOSAL_COMMANDS, EHS_COMMANDS, GOVERNANCE_COMMANDS)
        self.assertEqual(69, len(commands))
        self.assertEqual(commands, set().union(*groups))
        self.assertEqual(sum(map(len, groups)), len(set().union(*groups)))
        for command in commands:
            self.assertIn(command_gateway_kind(command), {"EXPORT", "OPERATIONS", "CANON", "PROPOSAL", "EHS", "GOVERNANCE"})

    def test_governance_boolean_self_attestation_tamper_revocation_and_wrong_subject_are_zero_write(self) -> None:
        records = [{"record_type": "GOVERNANCE_DECISION", "record_id": "decision-1", "value": "approved"}]
        payload = {"records": records}
        with tempfile.TemporaryDirectory() as directory:
            store = Path(directory) / "governance"
            boundaries = WriteBoundaryPolicy({"GOVERNANCE_STORE": store})
            gateway = GovernancePackageGateway(boundaries, authority_verifier=_verifier())

            forged = {"records": records, "signature_valid": True, "authority_valid": True}
            with self.assertRaises(ControlError):
                gateway.validate(forged)

            valid = {"records": records, "authority_envelope": _authority(payload, action="GOVERNANCE_PACKAGE_IMPORT", subject="urn:elba:governance:package-1", subject_type="GOVERNANCE_PACKAGE")}
            self.assertEqual("WRITE_PLAN_READY", gateway.validate(valid)["status"])

            tampered = {**valid, "records": [{**records[0], "value": "tampered"}]}
            with self.assertRaises(ControlError) as changed:
                gateway.validate(tampered)
            self.assertEqual("HASH_MISMATCH", changed.exception.descriptor.reason_key)

            revoked_policy = _policy(revoked=True)
            revoked_gateway = GovernancePackageGateway(boundaries, authority_verifier=_verifier(revoked_policy))
            revoked = {"records": records, "authority_envelope": _authority(payload, action="GOVERNANCE_PACKAGE_IMPORT", subject="urn:elba:governance:package-1", subject_type="GOVERNANCE_PACKAGE", policy=revoked_policy)}
            with self.assertRaises(ControlError):
                revoked_gateway.validate(revoked)

            wrong = {"records": records, "authority_envelope": _authority(payload, action="GOVERNANCE_PACKAGE_IMPORT", subject="urn:elba:other:package-1", subject_type="GOVERNANCE_PACKAGE")}
            with self.assertRaises(ControlError):
                gateway.validate(wrong)
            self.assertFalse(store.exists())

    def test_canon_exclusive_create_is_concurrent_and_preexisting_target_safe(self) -> None:
        content = {"frontier": "1891-03", "decision": "candidate"}
        package = {"members": [{
            "kind": "CANON_BOUNDARY_ADVANCEMENT",
            "relative_path": "1891-03/decision.json",
            "content": content,
            "sha256": canonical_sha256(content),
        }]}
        candidate = {
            "decision_sha256": "a" * 64, "branch_sha256": "b" * 64,
            "realization_sha256": "c" * 64, "run_sha256": "d" * 64,
            "input_checkpoint_sha256": "e" * 64, "output_checkpoint_sha256": "f" * 64,
            "target_frontier": "1891-03",
        }
        admission = CanonAdmission(**candidate, status="ACTIVE")
        authority = _authority(package, action="CANON_DELIVERY_COMMIT", subject="urn:elba:canon:delivery-1", subject_type="CANON_DELIVERY")
        with tempfile.TemporaryDirectory() as directory:
            store = Path(directory) / "canon"
            gateway = CanonDeliveryGateway(WriteBoundaryPolicy({"CANON_STORE": store}), authority_verifier=_verifier())
            validation = gateway.validate(package, current_frontier="1891-02")

            def commit():
                return gateway.commit(
                    package, validation,
                    confirmation_write_plan_hash=validation["write_plan_hash"],
                    expected_package_sha256=validation["package_sha256"],
                    authority_envelope=authority,
                    admission=admission,
                    candidate_binding=candidate,
                    canon_frontier="1891-02",
                )

            with ThreadPoolExecutor(max_workers=2) as executor:
                futures = [executor.submit(commit) for _ in range(2)]
                outcomes = []
                for future in futures:
                    try:
                        outcomes.append(future.result()["outcome"])
                    except ControlError as exc:
                        outcomes.append(exc.descriptor.reason_key)
            self.assertEqual(["CANON_TARGET_EXISTS", "COMMITTED"], sorted(outcomes))
            target = store / "1891-03" / "decision.json"
            self.assertEqual(canonical_sha256(content), canonical_sha256(__import__("json").loads(target.read_text(encoding="utf-8"))))

        with tempfile.TemporaryDirectory() as directory:
            store = Path(directory) / "canon"
            blocked = store / "blocked.json"
            blocked.parent.mkdir(parents=True)
            blocked.write_bytes(b"preexisting")
            two_member = {"members": [
                {"kind": "CANON_CONTENT_INDEX", "relative_path": "first.json", "content": {"n": 1}, "sha256": canonical_sha256({"n": 1})},
                {"kind": "CANON_CONTENT_INDEX", "relative_path": "blocked.json", "content": {"n": 2}, "sha256": canonical_sha256({"n": 2})},
            ]}
            gateway = CanonDeliveryGateway(WriteBoundaryPolicy({"CANON_STORE": store}), authority_verifier=_verifier())
            validation = gateway.validate(two_member, current_frontier="1891-02")
            bound_authority = _authority(two_member, action="CANON_DELIVERY_COMMIT", subject="urn:elba:canon:delivery-2", subject_type="CANON_DELIVERY")
            with self.assertRaises(ControlError):
                gateway.commit(two_member, validation, confirmation_write_plan_hash=validation["write_plan_hash"], expected_package_sha256=validation["package_sha256"], authority_envelope=bound_authority, admission=admission, candidate_binding=candidate, canon_frontier="1891-02")
            self.assertEqual(b"preexisting", blocked.read_bytes())
            self.assertFalse((store / "first.json").exists())


if __name__ == "__main__":
    unittest.main()
