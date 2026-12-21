from __future__ import annotations

from dataclasses import dataclass

from ..core import EHSConflictError, EHSValidationError, ObjectRef, content_sha256, object_ref_for, require_nonempty
from ..identity.tools import ToolIdentity
from ..permissions.capabilities import EHS_FORBIDDEN_CAPABILITIES


@dataclass(frozen=True, slots=True)
class ToolPolicy:
    policy_id: str
    revision: int
    allowed_tool_refs: tuple[ObjectRef, ...]
    denied_capabilities: tuple[str, ...] = tuple(sorted(EHS_FORBIDDEN_CAPABILITIES))

    def __post_init__(self) -> None:
        require_nonempty(self.policy_id, "policy_id")
        if self.revision < 1:
            raise EHSValidationError("EHS_INVALID_REVISION", "tool policy revision must be >= 1")
        if not EHS_FORBIDDEN_CAPABILITIES.issubset(set(self.denied_capabilities)):
            raise EHSValidationError("EHS_TOOL_POLICY_BOUNDARY_WEAKENED", "forbidden capability set is mandatory")

    @property
    def ref(self) -> ObjectRef:
        return object_ref_for("tool-policy", self.policy_id, self.revision, self)


class ToolRegistry:
    def __init__(self, registry_id: str = "ehs-tool-registry", revision: int = 1) -> None:
        require_nonempty(registry_id, "registry_id")
        if revision < 1:
            raise EHSValidationError("EHS_INVALID_REVISION", "tool registry revision must be >= 1")
        self.registry_id = registry_id
        self.revision = revision
        self._tools: dict[ObjectRef, ToolIdentity] = {}

    def register(self, ref: ObjectRef, identity: ToolIdentity) -> None:
        if ref in self._tools:
            raise EHSConflictError("EHS_TOOL_ALREADY_REGISTERED", identity.tool_id)
        if identity.capability in EHS_FORBIDDEN_CAPABILITIES:
            raise EHSConflictError("EHS_FORBIDDEN_TOOL", identity.capability)
        if ref.kind != "tool-identity" or ref.object_id != identity.tool_id:
            raise EHSValidationError("EHS_TOOL_REF_MISMATCH", "tool ref names another tool")
        if ref.sha256 != content_sha256(identity):
            raise EHSValidationError("EHS_TOOL_HASH_MISMATCH", "tool ref has stale identity content")
        self._tools[ref] = identity

    def validate(self, refs: tuple[ObjectRef, ...], policy: ToolPolicy) -> None:
        for ref in refs:
            if ref not in self._tools:
                raise EHSConflictError("EHS_TOOL_NOT_REGISTERED", ref.object_id)
            if ref not in policy.allowed_tool_refs:
                raise EHSConflictError("EHS_TOOL_NOT_PERMITTED", ref.object_id)

    def identity(self, ref: ObjectRef) -> ToolIdentity:
        try:
            return self._tools[ref]
        except KeyError as exc:
            raise EHSConflictError("EHS_TOOL_NOT_REGISTERED", ref.object_id) from exc

    @property
    def refs(self) -> set[ObjectRef]:
        return set(self._tools)

    @property
    def ref(self) -> ObjectRef:
        ordered_refs = tuple(sorted(self._tools))
        return ObjectRef("tool-registry", self.registry_id, self.revision, content_sha256(ordered_refs))
