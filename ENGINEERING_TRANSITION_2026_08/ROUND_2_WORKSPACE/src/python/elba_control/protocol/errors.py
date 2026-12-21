from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True, slots=True)
class ErrorDescriptor:
    code: str
    reason_key: str
    summary: str
    severity: str = "ERROR"
    component: str = "elba_control"
    details: dict[str, Any] = field(default_factory=dict)
    retry_policy: str = "DO_NOT_RETRY_AUTOMATICALLY"
    allowed_next_actions: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        # Import lazily to keep the descriptor type independent while making
        # every wire emission fail closed against the shared V3 catalog.
        from .error_catalog import require_pair

        require_pair(self.code, self.reason_key)
        return {
            "code": self.code,
            "reason_key": self.reason_key,
            "summary": self.summary,
            "severity": self.severity,
            "component": self.component,
            "details": self.details,
            "retry_policy": self.retry_policy,
            "allowed_next_actions": list(self.allowed_next_actions),
        }


class ControlError(Exception):
    """A stable wire error.  The exception text never contains secrets."""

    def __init__(self, descriptor: ErrorDescriptor):
        super().__init__(descriptor.summary)
        self.descriptor = descriptor


def error(code: str, reason_key: str, summary: str, **details: Any) -> ControlError:
    return ControlError(ErrorDescriptor(code, reason_key, summary, details=details))


MALFORMED_FRAME = ErrorDescriptor(
    "EW-PROTO-400-MALFORMED_FRAME", "MALFORMED_FRAME", "Malformed protocol frame."
)
FRAME_TOO_LARGE = ErrorDescriptor(
    "EW-PROTO-413-FRAME_TOO_LARGE", "FRAME_TOO_LARGE", "Protocol frame exceeds the configured limit."
)
HANDSHAKE_INCOMPATIBLE = ErrorDescriptor(
    "EW-PROTO-409-HANDSHAKE_INCOMPATIBLE",
    "HANDSHAKE_INCOMPATIBLE",
    "Protocol or contract identity is incompatible.",
)
ACCESS_DENIED = ErrorDescriptor(
    "EW-AUTH-403-ACCESS_DENIED", "ACCESS_DENIED", "No effective capability grants this action."
)
SNAPSHOT_STALE = ErrorDescriptor(
    "EW-STATE-409-SNAPSHOT_STALE", "SNAPSHOT_STALE", "The expected snapshot is no longer current."
)
CONFLICT = ErrorDescriptor(
    "EW-CMD-409-CONFLICT", "IDEMPOTENCY_CONFLICT", "The idempotency binding conflicts with an earlier request."
)
PROPOSAL_KIND_MISMATCH = ErrorDescriptor(
    "EW-SCHEMA-422-PROPOSAL_KIND_MISMATCH",
    "PROPOSAL_KIND_MISMATCH",
    "Proposal command, kind, payload schema, or logical store does not match.",
)
