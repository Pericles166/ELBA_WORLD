"""WP16 cross-language command-signature conformance probe.

Reads one fully materialized command envelope from stdin, signs its exact
unsigned canonical bytes with a synthetic test-only Ed25519 identity, verifies
it through the canonical WP15 verifier, and proves signature rejection after
each material-field mutation. It never writes domain or authority state.
"""
from __future__ import annotations

import base64
import copy
import json
import sys
from datetime import datetime, timedelta, timezone

from elba_control.protocol.messages import CommandEnvelope
from elba_control.security.signatures import CommandSignatureVerifier, signing_message, trust_policy_sha256
from elba_control.protocol.errors import ControlError
from elba_world_runtime.authority import TrustKey, TrustPolicy, ed25519_public_from_seed, ed25519_sign


SEED = bytes.fromhex("000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f")


def _b64(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")


def _policy(action: str, principal: str, requested_at: datetime) -> TrustPolicy:
    key = TrustKey(
        "wp16-synthetic-command-key",
        ed25519_public_from_seed(SEED),
        principal,
        frozenset({"SIGN"}),
        (requested_at - timedelta(hours=1)).isoformat(),
        (requested_at + timedelta(hours=1)).isoformat(),
        permitted_subject_prefixes=("urn:elba:test:",),
        permitted_actions=frozenset({action}),
    )
    return TrustPolicy("urn:elba:test:trust:wp16", "1", {key.key_id: key}, frozenset({key.key_id}))


def _signed(document: dict, policy: TrustPolicy, requested_at: datetime) -> dict:
    unsigned = {key: value for key, value in document.items() if key != "signature"}
    principal = str(document["principal_ref"]["object_id"])
    return {
        **unsigned,
        "signature": {
            "profile": "ED25519/JCS-SHA256/v1",
            "key_id": "wp16-synthetic-command-key",
            "signer_subject": principal,
            "signature_base64url": _b64(ed25519_sign(SEED, signing_message(unsigned))),
            "signed_at": requested_at.isoformat(),
            "trust_policy_ref": {
                "ref_type": "object",
                "object_id": policy.policy_id,
                "revision_id": policy.revision_id,
                "sha256": trust_policy_sha256(policy),
                "schema_sha256": None,
                "artifact_path_hint": None,
                "valid_time": None,
                "selector": None,
            },
        },
    }


def _mutations(document: dict) -> dict[str, dict]:
    changed: dict[str, dict] = {}
    for name, value in (
        ("command_id", "urn:elba:test:command:mutated"),
        ("requested_at", (datetime.fromisoformat(document["requested_at"]) + timedelta(seconds=1)).isoformat()),
        ("nonce", "mutated-nonce"),
        ("target_lane", "CANON"),
    ):
        candidate = copy.deepcopy(document)
        candidate[name] = value
        changed[name] = candidate
    ref_candidate = copy.deepcopy(document)
    ref_candidate["target_subject_ref"]["sha256"] = "f" * 64
    changed["target_subject_ref.sha256"] = ref_candidate
    hash_candidate = copy.deepcopy(document)
    hash_candidate["parameters_sha256"] = "e" * 64
    changed["parameters_sha256"] = hash_candidate
    return changed


def main() -> int:
    document = json.load(sys.stdin)
    requested_at = datetime.fromisoformat(str(document["requested_at"]).replace("Z", "+00:00"))
    if requested_at.tzinfo is None:
        raise ValueError("requested_at must be timezone-aware")
    principal = str(document["principal_ref"]["object_id"])
    policy = _policy(str(document["requested_action"]), principal, requested_at)
    signed = _signed(document, policy, requested_at)
    verifier = CommandSignatureVerifier(policy)
    verified = verifier.verify(CommandEnvelope.from_dict(signed))
    rejected: dict[str, str] = {}
    for field, mutated in _mutations(signed).items():
        try:
            verifier.verify(CommandEnvelope.from_dict(mutated))
        except (ControlError, ValueError, TypeError, KeyError):
            rejected[field] = "REJECTED"
        else:
            rejected[field] = "ACCEPTED_INVALID"
    json.dump(
        {
            "schema_version": "1.0.0",
            "profile": "ED25519/JCS-SHA256/v1",
            "verified_key_id": verified.key_id,
            "verified_principal": verified.principal_id,
            "signed_envelope": signed,
            "mutation_checks": rejected,
        },
        sys.stdout,
        sort_keys=True,
        separators=(",", ":"),
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
