from __future__ import annotations

import base64

from elba_world_runtime.authority import (
    SignatureEnvelope,
    TrustKey,
    TrustPolicy,
    ed25519_public_from_seed,
    ed25519_sign,
    verify_authority_envelope,
)
from elba_world_runtime.canonical_json import authority_signing_message
from elba_world_runtime.identity import TypedRef

from .helpers import ref


ROOT_SEED = bytes.fromhex(
    "9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60"
)
CHILD_SEED = bytes.fromhex(
    "4ccd089b28ff96da9db6c346ec114e0f5b8a319f35aba624da8cf6ed4fb8a6fb"
)


def _policy(*, child_revocations=(), root_revocations=()):
    root = TrustKey(
        "root",
        ed25519_public_from_seed(ROOT_SEED),
        "urn:elba:authority:root",
        frozenset({"DELEGATE"}),
        "2026-01-01T00:00:00Z",
        None,
        tuple(root_revocations),
    )
    child = TrustKey(
        "child",
        ed25519_public_from_seed(CHILD_SEED),
        "urn:elba:authority:round2",
        frozenset({"SIGN"}),
        "2026-01-01T00:00:00Z",
        None,
        tuple(child_revocations),
        "root",
        ("urn:elba:world:",),
        frozenset({"EXECUTION_ADMISSION"}),
    )
    return TrustPolicy("trust-v1", "rev1", {"root": root, "child": child}, frozenset({"root"}))


def _signature(unsigned, signed_at="2026-08-25T00:00:00Z"):
    raw = ed25519_sign(CHILD_SEED, authority_signing_message(unsigned))
    encoded = base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")
    return SignatureEnvelope(
        "ED25519/JCS-SHA256/v1",
        "child",
        "urn:elba:authority:round2",
        encoded,
        signed_at,
        TypedRef("object", "0" * 64, "trust-v1", "rev1"),
    )


def test_delegated_signature_is_bound_to_governed_subject_action_and_signing_time():
    unsigned = {"authority_id": "authority-1", "status": "AUTHORIZED"}
    signature = _signature(unsigned)
    policy = _policy()
    assert verify_authority_envelope(
        unsigned,
        signature,
        policy,
        governed_subject="urn:elba:world:baseline:v3",
        action="EXECUTION_ADMISSION",
    )
    assert not verify_authority_envelope(
        unsigned,
        signature,
        policy,
        governed_subject="urn:external:world:baseline",
        action="EXECUTION_ADMISSION",
    )
    assert not verify_authority_envelope(
        unsigned,
        signature,
        policy,
        governed_subject="urn:elba:world:baseline:v3",
        action="UNDELEGATED_ACTION",
    )


def test_signing_time_revocation_applies_to_leaf_and_delegation_chain():
    unsigned = {"authority_id": "authority-1", "status": "AUTHORIZED"}
    signature = _signature(unsigned)
    leaf_revoked = _policy(child_revocations=(("2026-08-24T00:00:00Z", None),))
    root_revoked = _policy(root_revocations=(("2026-08-24T00:00:00Z", None),))
    for policy in (leaf_revoked, root_revoked):
        assert not verify_authority_envelope(
            unsigned,
            signature,
            policy,
            governed_subject="urn:elba:world:baseline:v3",
            action="EXECUTION_ADMISSION",
        )

    # Revocation is evaluated at signing time; a signature made before the
    # interval remains cryptographically and temporally valid.
    before = _signature(unsigned, "2026-08-23T00:00:00Z")
    assert verify_authority_envelope(
        unsigned,
        before,
        leaf_revoked,
        governed_subject="urn:elba:world:baseline:v3",
        action="EXECUTION_ADMISSION",
    )
