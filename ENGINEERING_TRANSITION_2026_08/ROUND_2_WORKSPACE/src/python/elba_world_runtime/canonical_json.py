"""Deterministic JSON serialization and ELBA content hashes.

The implementation follows the RFC 8785 data model: finite JSON numbers only,
UTF-16 property ordering, shortest stable numeric rendering, and no insignificant
whitespace.  It rejects data that JSON/JCS cannot represent instead of coercing it.
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import asdict, is_dataclass
from decimal import Decimal
from enum import Enum
from typing import Any, Mapping


class CanonicalizationError(ValueError):
    """The supplied value is outside the canonical JSON domain."""


def _normalize(value: Any) -> Any:
    if is_dataclass(value):
        return _normalize(asdict(value))
    if isinstance(value, Enum):
        return _normalize(value.value)
    if isinstance(value, Mapping):
        if not all(isinstance(key, str) for key in value):
            raise CanonicalizationError("JSON object keys must be strings")
        return {key: _normalize(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_normalize(item) for item in value]
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise CanonicalizationError("non-finite Decimal")
        return value
    if value is None or isinstance(value, (str, bool, int, float)):
        return value
    raise CanonicalizationError(f"unsupported JSON value: {type(value).__name__}")


def _render_number(value: int | float | Decimal) -> str:
    if isinstance(value, bool):
        raise CanonicalizationError("boolean is not a number here")
    if isinstance(value, int):
        return str(value)
    if isinstance(value, Decimal):
        text = format(value.normalize(), "f")
        if "." in text:
            text = text.rstrip("0").rstrip(".")
        return "0" if text in {"", "-0"} else text
    if not math.isfinite(value):
        raise CanonicalizationError("non-finite float")
    if value == 0:
        return "0"
    # Python and ECMAScript choose different fixed/exponential thresholds.
    # Python's repr already provides the shortest round-tripping significand;
    # Decimal(repr(x)) lets us apply the RFC 8785/ECMAScript notation window.
    shortest = repr(value).lower()
    decimal = Decimal(shortest)
    adjusted = decimal.adjusted()
    if -6 <= adjusted < 21:
        text = format(decimal, "f")
        if "." in text:
            text = text.rstrip("0").rstrip(".")
        return text
    if "e" not in shortest:
        shortest = format(decimal.normalize(), "e")
    mantissa, exponent = shortest.split("e")
    if "." in mantissa:
        mantissa = mantissa.rstrip("0").rstrip(".")
    exponent_value = int(exponent)
    sign = "+" if exponent_value >= 0 else "-"
    return f"{mantissa}e{sign}{abs(exponent_value)}"


def _utf16_sort_key(value: str) -> bytes:
    _validate_unicode(value)
    return value.encode("utf-16-be")


def _validate_unicode(value: str) -> None:
    if any(0xD800 <= ord(character) <= 0xDFFF for character in value):
        raise CanonicalizationError("lone UTF-16 surrogate is not valid Unicode/JCS")


def _encode(value: Any) -> str:
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, (int, float, Decimal)):
        return _render_number(value)
    if isinstance(value, str):
        _validate_unicode(value)
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    if isinstance(value, list):
        return "[" + ",".join(_encode(item) for item in value) + "]"
    if isinstance(value, dict):
        pairs = []
        for key in sorted(value, key=_utf16_sort_key):
            pairs.append(_encode(key) + ":" + _encode(value[key]))
        return "{" + ",".join(pairs) + "}"
    raise CanonicalizationError(f"unsupported normalized value: {type(value).__name__}")


def canonical_bytes(value: Any) -> bytes:
    return _encode(_normalize(value)).encode("utf-8")


def canonical_sha256(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def authority_signing_message(unsigned_envelope: Any) -> bytes:
    digest = hashlib.sha256(canonical_bytes(unsigned_envelope)).digest()
    return b"ELBA-WORLD-AUTHORITY-v1\x00" + digest
