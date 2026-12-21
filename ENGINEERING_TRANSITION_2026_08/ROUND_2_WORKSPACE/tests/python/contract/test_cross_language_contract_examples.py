"""Language-neutral canonicalization and signature examples."""

from __future__ import annotations

import base64
import hashlib

import pytest

from elba_world_runtime.authority import ed25519_public_from_seed, ed25519_sign, ed25519_verify
from elba_world_runtime.canonical_json import authority_signing_message, canonical_bytes
from generate_schema_models import CONTRACT_ROOT, load_json


def _decode_base64url(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


@pytest.mark.contract
def test_rfc8032_ed25519_vectors_are_exact_and_verify() -> None:
    vectors = load_json(CONTRACT_ROOT / "authority/signature-test-vectors.json")
    for vector in vectors["rfc8032_vectors"]:
        seed = bytes.fromhex(vector["seed_hex"])
        public_key = bytes.fromhex(vector["public_key_hex"])
        message = bytes.fromhex(vector["message_hex"])
        signature = bytes.fromhex(vector["signature_hex"])
        assert ed25519_public_from_seed(seed) == public_key, vector["vector_id"]
        assert ed25519_sign(seed, message) == signature, vector["vector_id"]
        assert ed25519_verify(public_key, message, signature), vector["vector_id"]


@pytest.mark.contract
def test_elba_authority_profile_vector_binds_jcs_digest_context_and_signature() -> None:
    vectors = load_json(CONTRACT_ROOT / "authority/signature-test-vectors.json")
    vector = vectors["profile_vectors"][0]
    unsigned = vector["unsigned_envelope"]
    canonical = canonical_bytes(unsigned)
    message = authority_signing_message(unsigned)
    seed = bytes.fromhex(vector["seed_hex"])
    public_key = bytes.fromhex(vector["public_key_hex"])
    signature = bytes.fromhex(vector["signature_hex"])

    assert canonical.decode("utf-8") == vector["canonical_utf8"]
    assert hashlib.sha256(canonical).hexdigest() == vector["canonical_sha256"]
    assert message.hex() == vector["signing_message_hex"]
    assert ed25519_public_from_seed(seed) == public_key
    assert _decode_base64url(vector["public_key_base64url"]) == public_key
    assert ed25519_sign(seed, message) == signature
    assert _decode_base64url(vector["signature_base64url"]) == signature
    assert ed25519_verify(public_key, message, signature)


@pytest.mark.contract
def test_elba_authority_profile_rejects_all_documented_incompatible_messages() -> None:
    vectors = load_json(CONTRACT_ROOT / "authority/signature-test-vectors.json")
    vector = vectors["profile_vectors"][0]
    canonical = vector["canonical_utf8"].encode("utf-8")
    digest = bytes.fromhex(vector["canonical_sha256"])
    context = vectors["context_ascii"].encode("ascii") + bytes.fromhex(vectors["context_terminator_hex"])
    public_key = bytes.fromhex(vector["public_key_hex"])
    signature = bytes.fromhex(vector["signature_hex"])
    mutated = dict(vector["unsigned_envelope"])
    mutated["authority_id"] = "urn:elba:test:authority:2"
    bit_flipped = bytes([signature[0] ^ 1]) + signature[1:]

    incompatible = (
        canonical,
        context + vector["canonical_sha256"].encode("ascii"),
        digest,
        authority_signing_message(mutated),
    )
    assert all(not ed25519_verify(public_key, message, signature) for message in incompatible)
    assert not ed25519_verify(public_key, authority_signing_message(vector["unsigned_envelope"]), bit_flipped)
