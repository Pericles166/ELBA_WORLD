"""ELBA WORLD V3 governed historiography subsystem.

The package is intentionally controller-independent.  It consumes immutable
world/source/observation references and can never admit or veto a simulation.
"""

from .core import (
    AppendOnlyStore,
    AppendReceipt,
    EHSConflictError,
    EHSValidationError,
    ObjectRef,
    canonical_json,
    content_sha256,
)

__all__ = [
    "AppendOnlyStore",
    "AppendReceipt",
    "EHSConflictError",
    "EHSValidationError",
    "ObjectRef",
    "canonical_json",
    "content_sha256",
]

__version__ = "3.0.0"
