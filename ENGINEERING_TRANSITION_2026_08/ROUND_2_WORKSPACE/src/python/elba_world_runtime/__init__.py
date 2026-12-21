"""ELBA WORLD V3 historical-world runtime.

The package deliberately contains no production activation or official-run entry point.
It exposes immutable contracts and a deterministic, authority-neutral execution core.
"""

from .canonical_json import canonical_bytes, canonical_sha256
from .identity import HistoricalInstant, ObjectEnvelope, TypedRef
from .state import FactStatus, SpecialValue, StateFact, WorldState

__all__ = [
    "HistoricalInstant",
    "ObjectEnvelope",
    "TypedRef",
    "FactStatus",
    "SpecialValue",
    "StateFact",
    "WorldState",
    "canonical_bytes",
    "canonical_sha256",
]

__version__ = "3.0.0"
