from __future__ import annotations

from typing import Any, Mapping

from ..contracts import typed_ref
from ..protocol.errors import ControlError


def validate_typed_ref(value: Mapping[str, Any], *, content_bound: bool = True) -> tuple[bool, tuple[str, ...]]:
    try:
        reference = typed_ref(value)
    except ControlError:
        return False, ("NONCANONICAL_TYPED_REF",)
    if content_bound and reference.sha256 == "0" * 64:
        return False, ("UNBOUND_CONTENT_SHA256",)
    return True, ()
