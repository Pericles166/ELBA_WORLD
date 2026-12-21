"""Immutable traces admitted only from verifiably committed checkpoints."""

from __future__ import annotations

import re
from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping

from .canonical_json import canonical_sha256
from .checkpoint import CheckpointRepository
from .identity import HistoricalInstant, TypedRef

VISIBILITY_CLASSES = frozenset(
    {"PUBLIC_SOURCE_ELIGIBLE", "RESTRICTED_SOURCE_ELIGIBLE", "OMNISCIENT_DIAGNOSTIC", "NONOBSERVABLE"}
)
PERMITTED_CONVERSIONS = frozenset({"HISTORICAL_SOURCE", "DIAGNOSTIC_SOURCE", "TRACE_TO_OBSERVATION"})
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


def _instant_dict(value: HistoricalInstant) -> dict[str, object]:
    result = value.to_dict()
    if result["uncertainty"] is None:
        result["uncertainty"] = {}
    return result


@dataclass(frozen=True)
class WorldTrace:
    trace_id: str
    checkpoint_ref: TypedRef
    event_or_process_ref: TypedRef
    visibility_class: str
    emitted_content_sha256: str
    trace_time: HistoricalInstant
    permitted_conversions: tuple[str, ...]
    provenance_refs: tuple[TypedRef, ...]

    def __post_init__(self) -> None:
        if not self.trace_id or self.visibility_class not in VISIBILITY_CLASSES:
            raise ValueError("invalid trace identity or visibility")
        if _SHA256.fullmatch(self.emitted_content_sha256) is None:
            raise ValueError("trace content must be SHA-256 bound")
        conversions = tuple(sorted(self.permitted_conversions))
        if len(conversions) != len(set(conversions)) or not set(conversions) <= PERMITTED_CONVERSIONS:
            raise ValueError("invalid or duplicate trace conversion")
        object.__setattr__(self, "permitted_conversions", conversions)
        if self.visibility_class == "OMNISCIENT_DIAGNOSTIC" and set(conversions) & {"HISTORICAL_SOURCE", "TRACE_TO_OBSERVATION"}:
            raise ValueError("omniscient diagnostics cannot become ordinary evidence")
        if self.visibility_class == "NONOBSERVABLE" and conversions:
            raise ValueError("non-observable trace cannot declare downstream conversion")
        if self.visibility_class in {"PUBLIC_SOURCE_ELIGIBLE", "RESTRICTED_SOURCE_ELIGIBLE"} and "DIAGNOSTIC_SOURCE" in conversions:
            raise ValueError("ordinary trace cannot masquerade as a diagnostic source")

    def to_dict(self) -> dict[str, object]:
        return {
            "trace_id": self.trace_id,
            "checkpoint_ref": self.checkpoint_ref.to_dict(),
            "event_or_process_ref": self.event_or_process_ref.to_dict(),
            "visibility_class": self.visibility_class,
            "emitted_content_sha256": self.emitted_content_sha256,
            "trace_time": _instant_dict(self.trace_time),
            "permitted_conversions": list(self.permitted_conversions),
            "provenance_refs": [item.to_dict() for item in self.provenance_refs],
        }

    @property
    def object_ref(self) -> TypedRef:
        digest = canonical_sha256(self.to_dict())
        return TypedRef("object", digest, self.trace_id, f"{self.trace_id}:{digest}")


class TraceLedger:
    """Append-only trace index whose checkpoint binding is verified from disk."""

    def __init__(self, checkpoint_repository: CheckpointRepository, branch_id: str):
        if not branch_id:
            raise ValueError("trace ledger branch identity is required")
        self._repository = checkpoint_repository
        self._branch_id = branch_id
        self._traces: dict[str, WorldTrace] = {}

    @property
    def traces(self) -> Mapping[str, WorldTrace]:
        return MappingProxyType(self._traces)

    def append_committed(self, trace: WorldTrace) -> None:
        checkpoint_id = trace.checkpoint_ref.object_id
        if not checkpoint_id:
            raise ValueError("trace checkpoint reference requires an object identity")
        committed = self._repository.load_manifest(self._branch_id, checkpoint_id)
        if committed["content_sha256"] != trace.checkpoint_ref.sha256:
            raise ValueError("trace does not bind an exact committed checkpoint")
        if committed["checkpoint_id"] != checkpoint_id or committed["branch_id"] != self._branch_id:
            raise ValueError("trace checkpoint branch/identity mismatch")
        if trace.trace_id in self._traces:
            raise ValueError("trace identity is immutable")
        self._traces[trace.trace_id] = trace

    def contains_exact(self, trace: WorldTrace) -> bool:
        return self._traces.get(trace.trace_id) == trace

    def get(self, trace_id: str) -> WorldTrace:
        return self._traces[trace_id]
