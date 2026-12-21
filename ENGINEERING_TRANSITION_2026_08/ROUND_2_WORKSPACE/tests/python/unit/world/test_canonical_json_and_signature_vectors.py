from __future__ import annotations

import json
from pathlib import Path

import pytest

from elba_world_runtime.authority import ed25519_public_from_seed, ed25519_sign, ed25519_verify
from elba_world_runtime.canonical_json import CanonicalizationError, canonical_bytes


def test_rfc8785_numeric_boundaries_and_unicode():
    assert [canonical_bytes(v).decode() for v in (1e-7,1e-6,1e20,1e21,-0.0,333333333.33333329)] == ["1e-7","0.000001","100000000000000000000","1e+21","0","333333333.3333333"]
    assert canonical_bytes({"\u20ac":"Euro","\r":"CR","1":"one"}).decode() == '{"\\r":"CR","1":"one","€":"Euro"}'
    with pytest.raises(CanonicalizationError): canonical_bytes("\ud800")


def test_rfc8032_vector_and_tamper_rejection():
    vector_path = Path(__file__).resolve().parents[4] / "contracts" / "v3" / "authority" / "signature-test-vectors.json"
    vectors = json.loads(vector_path.read_text(encoding="utf-8"))["rfc8032_vectors"]
    assert vectors, "the governed authority-vector catalog cannot be empty"
    for vector in vectors:
        seed = bytes.fromhex(vector["seed_hex"])
        public = bytes.fromhex(vector["public_key_hex"])
        message = bytes.fromhex(vector["message_hex"])
        signature = bytes.fromhex(vector["signature_hex"])
        assert ed25519_public_from_seed(seed) == public, vector["vector_id"]
        assert ed25519_sign(seed, message) == signature, vector["vector_id"]
        assert ed25519_verify(public, message, signature), vector["vector_id"]
        assert not ed25519_verify(public, message + b"tampered", signature), vector["vector_id"]
