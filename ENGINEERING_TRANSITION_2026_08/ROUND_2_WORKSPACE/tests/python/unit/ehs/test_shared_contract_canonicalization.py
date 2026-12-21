from __future__ import annotations

import hashlib

import pytest

from elba_ehs.core import EHSValidationError, canonical_json, content_sha256
from elba_world_runtime.canonical_json import canonical_bytes, canonical_sha256


def test_ehs_uses_shared_jcs_numeric_and_utf16_ordering() -> None:
    value = {"\ue000": 1e-6, "\U00010000": 1e-7}

    assert canonical_json(value).encode("utf-8") == canonical_bytes(value)
    assert content_sha256(value) == canonical_sha256(value)
    assert canonical_json(value) == '{"\U00010000":1e-7,"\ue000":0.000001}'


def test_ehs_rejects_nonstring_object_keys_instead_of_coercing_identity() -> None:
    with pytest.raises(EHSValidationError, match="EHS_NONCANONICAL_OBJECT_KEY"):
        content_sha256({1: "one", "1": "string-one"})


def test_ehs_digest_is_sha256_of_shared_canonical_bytes() -> None:
    value = {"claim": "bounded", "confidence": 0.5}

    assert content_sha256(value) == hashlib.sha256(canonical_bytes(value)).hexdigest()
