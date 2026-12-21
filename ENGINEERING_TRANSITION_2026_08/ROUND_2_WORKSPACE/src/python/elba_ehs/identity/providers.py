from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from ..core import EHSValidationError, ObjectRef, require_nonempty


class ProviderStatus(str, Enum):
    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"
    RETIRED = "RETIRED"


@dataclass(frozen=True, slots=True)
class ProviderIdentity:
    provider_id: str
    revision: int
    provider_name: str
    service_class: str
    model_registry_ref: ObjectRef
    data_policy_ref: ObjectRef
    status: ProviderStatus
    adapter_ref: ObjectRef
    provenance_refs: tuple[ObjectRef, ...]

    def __post_init__(self) -> None:
        require_nonempty(self.provider_id, "provider_id")
        require_nonempty(self.provider_name, "provider_name")
        require_nonempty(self.service_class, "service_class")
        if self.revision < 1:
            raise EHSValidationError("EHS_INVALID_REVISION", "provider revision must be >= 1")
        if self.adapter_ref.kind != "provider-adapter":
            raise EHSValidationError("EHS_PROVIDER_ADAPTER_REF_INVALID", self.adapter_ref.kind)
        if self.adapter_ref not in self.provenance_refs:
            raise EHSValidationError("EHS_PROVIDER_ADAPTER_UNBOUND", "adapter ref must be retained in provenance")

    def ref(self) -> ObjectRef:
        from ..validation.schemas import canonical_object_ref_for

        return canonical_object_ref_for("ai-provider-identity", self.provider_id, self.revision, self)
