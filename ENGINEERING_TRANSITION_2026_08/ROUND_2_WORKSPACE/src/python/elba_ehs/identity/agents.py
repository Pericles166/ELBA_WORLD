from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from ..core import EHSValidationError, ObjectRef, require_nonempty, require_sha256


class AgentProvenanceStatus(str, Enum):
    COMPLETE = "COMPLETE"
    AGENT_PROVENANCE_INCOMPLETE = "AGENT_PROVENANCE_INCOMPLETE"


@dataclass(frozen=True, slots=True)
class AgentIdentity:
    agent_id: str
    revision: int
    owner_principal_id: str
    role: str
    provider_ref: ObjectRef
    model_id: str
    model_revision_or_digest: str
    system_configuration_sha256: str
    tool_registry_ref: ObjectRef
    tool_policy_ref: ObjectRef
    retrieval_index_refs: tuple[ObjectRef, ...]
    allowed_capabilities: tuple[str, ...]
    valid_from: datetime
    valid_until: datetime | None = None

    def __post_init__(self) -> None:
        require_nonempty(self.agent_id, "agent_id")
        require_nonempty(self.owner_principal_id, "owner_principal_id")
        require_nonempty(self.role, "role")
        require_nonempty(self.model_id, "model_id")
        require_nonempty(self.model_revision_or_digest, "model_revision_or_digest")
        require_sha256(self.system_configuration_sha256, "system_configuration_sha256")
        if self.revision < 1:
            raise EHSValidationError("EHS_INVALID_REVISION", "agent revision must be >= 1")
        if self.valid_from.tzinfo is None or (self.valid_until is not None and self.valid_until.tzinfo is None):
            raise EHSValidationError("EHS_NAIVE_TIME", "agent validity must be timezone-aware")
        if self.valid_until is not None and self.valid_until <= self.valid_from:
            raise EHSValidationError("EHS_INVALID_VALIDITY", "agent valid_until must follow valid_from")

    @property
    def provenance_status(self) -> AgentProvenanceStatus:
        unknown_markers = {"UNKNOWN", "UNRESOLVED", "UNPINNED"}
        complete = (
            bool(self.provider_ref.sha256)
            and self.model_id.upper() not in unknown_markers
            and self.model_revision_or_digest.upper() not in unknown_markers
            and bool(self.system_configuration_sha256)
            and bool(self.tool_registry_ref.sha256)
            and bool(self.tool_policy_ref.sha256)
        )
        return AgentProvenanceStatus.COMPLETE if complete else AgentProvenanceStatus.AGENT_PROVENANCE_INCOMPLETE

    @property
    def ref(self) -> ObjectRef:
        from ..validation.schemas import canonical_object_ref_for

        return canonical_object_ref_for("agent-identity", self.agent_id, self.revision, self)
