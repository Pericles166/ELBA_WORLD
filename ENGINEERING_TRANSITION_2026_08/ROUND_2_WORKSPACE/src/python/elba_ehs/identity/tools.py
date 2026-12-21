from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from ..core import EHSValidationError, ObjectRef, object_ref_for, require_nonempty, require_sha256


@dataclass(frozen=True, slots=True)
class ToolIdentity:
    tool_id: str
    version: str
    implementation_sha256: str
    capability: str

    def __post_init__(self) -> None:
        require_nonempty(self.tool_id, "tool_id")
        require_nonempty(self.version, "version")
        require_sha256(self.implementation_sha256, "implementation_sha256")
        require_nonempty(self.capability, "capability")

    def ref(self, *, revision: int = 1) -> ObjectRef:
        return object_ref_for("tool-identity", self.tool_id, revision, self)


class ToolCallStatus(str, Enum):
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    DENIED = "DENIED"


@dataclass(frozen=True, slots=True)
class ToolReceipt:
    call_id: str
    attempt_id: str
    tool_ref: ObjectRef
    permission_snapshot_ref: ObjectRef
    input_sha256: str
    output_sha256: str
    status: ToolCallStatus
    started_at: datetime
    ended_at: datetime
    limitations: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        require_nonempty(self.call_id, "call_id")
        require_nonempty(self.attempt_id, "attempt_id")
        require_sha256(self.input_sha256, "input_sha256")
        require_sha256(self.output_sha256, "output_sha256")
        if self.started_at.tzinfo is None or self.ended_at.tzinfo is None:
            raise EHSValidationError("EHS_NAIVE_TIME", "tool receipt clocks must be timezone-aware")
        if self.ended_at < self.started_at:
            raise EHSValidationError("EHS_TOOL_RECEIPT_TIME_INVALID", "tool call ended before it started")

    @property
    def ref(self) -> ObjectRef:
        return object_ref_for("tool-call-receipt", self.call_id, 1, self)
