from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from ..core import EHSValidationError, ObjectRef, require_nonempty, require_sha256


class AuthenticityState(str, Enum):
    VERIFIED = "VERIFIED"
    CONTESTED = "CONTESTED"
    UNRESOLVED = "UNRESOLVED"
    KNOWN_FABRICATION = "KNOWN_FABRICATION"


@dataclass(frozen=True, slots=True)
class SourceFamily:
    family_id: str
    revision: int
    production_model: str
    survival_model: str
    access_model: str
    selection_model: str
    silence_model: str
    actor_refs: tuple[ObjectRef, ...] = ()
    institution_refs: tuple[ObjectRef, ...] = ()
    region_refs: tuple[ObjectRef, ...] = ()
    temporal_scope: str = "UNSPECIFIED"
    limitations: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for name in (
            "family_id",
            "production_model",
            "survival_model",
            "access_model",
            "selection_model",
            "silence_model",
            "temporal_scope",
        ):
            require_nonempty(getattr(self, name), name)
        if self.revision < 1:
            raise EHSValidationError("EHS_INVALID_REVISION", "source family revision must be >= 1")


@dataclass(frozen=True, slots=True)
class SourceInstance:
    source_id: str
    revision: int
    family_ref: ObjectRef
    provenance_refs: tuple[ObjectRef, ...]
    custody_refs: tuple[ObjectRef, ...]
    content_sha256: str
    produced_at: datetime | None
    survived_until: datetime | None
    access_class: str
    restrictions: tuple[str, ...]
    authenticity_state: AuthenticityState
    source_silence_refs: tuple[ObjectRef, ...] = ()

    def __post_init__(self) -> None:
        require_nonempty(self.source_id, "source_id")
        require_sha256(self.content_sha256, "content_sha256")
        require_nonempty(self.access_class, "access_class")
        if self.revision < 1:
            raise EHSValidationError("EHS_INVALID_REVISION", "source revision must be >= 1")
        for value in (self.produced_at, self.survived_until):
            if value is not None and value.tzinfo is None:
                raise EHSValidationError("EHS_NAIVE_TIME", "source clocks must be timezone-aware")


@dataclass(frozen=True, slots=True)
class AccessEvent:
    access_event_id: str
    observer_principal_id: str
    source_ref: ObjectRef
    accessed_at: datetime
    mechanism: str
    authorization_ref: ObjectRef
    completeness: str
    redactions: tuple[str, ...]
    custody_refs: tuple[ObjectRef, ...]
    result_sha256: str

    def __post_init__(self) -> None:
        require_nonempty(self.access_event_id, "access_event_id")
        require_nonempty(self.observer_principal_id, "observer_principal_id")
        require_nonempty(self.mechanism, "mechanism")
        require_nonempty(self.completeness, "completeness")
        require_sha256(self.result_sha256, "result_sha256")
        if self.accessed_at.tzinfo is None:
            raise EHSValidationError("EHS_NAIVE_TIME", "accessed_at must be timezone-aware")
