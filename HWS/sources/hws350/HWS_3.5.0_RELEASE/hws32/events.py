from __future__ import annotations

"""Executable, hash-chained state transitions.

The patch format is the add/remove/replace subset of RFC 6902.  HWS records
every committed mutable transition, including categorical and network changes;
semantic events are annotations on those executable transitions.
"""

import copy
from dataclasses import asdict, dataclass, field
from typing import Any

from .state import canonical_json_hash


class PatchError(RuntimeError):
    pass


def _escape(token: str) -> str:
    return str(token).replace("~", "~0").replace("/", "~1")


def _unescape(token: str) -> str:
    return token.replace("~1", "/").replace("~0", "~")


def json_patch_diff(before: Any, after: Any, path: str = "") -> list[dict[str, Any]]:
    if type(before) is not type(after):
        return [{"op": "replace", "path": path or "", "value": copy.deepcopy(after)}]
    if isinstance(before, dict):
        operations: list[dict[str, Any]] = []
        before_keys, after_keys = set(before), set(after)
        for key in sorted(before_keys - after_keys, reverse=True):
            operations.append({"op": "remove", "path": f"{path}/{_escape(key)}"})
        for key in sorted(after_keys - before_keys):
            operations.append(
                {"op": "add", "path": f"{path}/{_escape(key)}", "value": copy.deepcopy(after[key])}
            )
        for key in sorted(before_keys & after_keys):
            operations.extend(json_patch_diff(before[key], after[key], f"{path}/{_escape(key)}"))
        return operations
    if isinstance(before, list):
        if before != after:
            return [{"op": "replace", "path": path or "", "value": copy.deepcopy(after)}]
        return []
    if before != after:
        return [{"op": "replace", "path": path or "", "value": copy.deepcopy(after)}]
    return []


def _resolve_parent(document: Any, pointer: str) -> tuple[Any, str]:
    if not pointer.startswith("/"):
        raise PatchError(f"invalid JSON pointer: {pointer!r}")
    tokens = [_unescape(t) for t in pointer[1:].split("/")]
    cur = document
    for token in tokens[:-1]:
        if isinstance(cur, list):
            try:
                cur = cur[int(token)]
            except (ValueError, IndexError) as exc:
                raise PatchError(f"invalid list pointer segment {token!r}") from exc
        elif isinstance(cur, dict) and token in cur:
            cur = cur[token]
        else:
            raise PatchError(f"missing pointer segment {token!r} in {pointer!r}")
    return cur, tokens[-1]


def apply_json_patch(
    document: Any, operations: list[dict[str, Any]], *, copy_document: bool = True
) -> Any:
    out = copy.deepcopy(document) if copy_document else document
    for operation in operations:
        op = operation.get("op")
        path = operation.get("path")
        if path == "":
            if op not in ("add", "replace"):
                raise PatchError("root operation must be add or replace")
            out = copy.deepcopy(operation.get("value"))
            continue
        parent, token = _resolve_parent(out, str(path))
        if isinstance(parent, list):
            try:
                index = int(token)
            except ValueError as exc:
                raise PatchError(f"list index is not an integer: {token!r}") from exc
            if op == "remove":
                if not (0 <= index < len(parent)):
                    raise PatchError(f"remove index out of range: {index}")
                parent.pop(index)
            elif op == "add":
                if not (0 <= index <= len(parent)):
                    raise PatchError(f"add index out of range: {index}")
                parent.insert(index, copy.deepcopy(operation.get("value")))
            elif op == "replace":
                if not (0 <= index < len(parent)):
                    raise PatchError(f"replace index out of range: {index}")
                parent[index] = copy.deepcopy(operation.get("value"))
            else:
                raise PatchError(f"unsupported patch operation: {op!r}")
        elif isinstance(parent, dict):
            if op == "remove":
                if token not in parent:
                    raise PatchError(f"remove target missing: {path}")
                del parent[token]
            elif op == "add":
                if token in parent:
                    raise PatchError(f"add target already exists: {path}")
                parent[token] = copy.deepcopy(operation.get("value"))
            elif op == "replace":
                if token not in parent:
                    raise PatchError(f"replace target missing: {path}")
                parent[token] = copy.deepcopy(operation.get("value"))
            else:
                raise PatchError(f"unsupported patch operation: {op!r}")
        else:
            raise PatchError(f"patch parent is not a container at {path}")
    return out


@dataclass(frozen=True)
class TransitionEvent:
    sequence: int
    event_id: str
    time: str
    month_index: int
    event_type: str
    producer: str
    operations: list[dict[str, Any]]
    before_state_sha256: str
    after_state_sha256: str
    previous_event_sha256: str
    rng_scope: str | None = None
    semantic_events: list[dict[str, Any]] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    event_sha256: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def event_payload_hash(event: dict[str, Any]) -> str:
    payload = {key: value for key, value in event.items() if key != "event_sha256"}
    return canonical_json_hash(payload)


def build_transition_event(
    *,
    sequence: int,
    time: str,
    month_index: int,
    event_type: str,
    producer: str,
    before: dict,
    after: dict,
    previous_event_sha256: str,
    rng_scope: str | None = None,
    semantic_events: list[dict[str, Any]] | None = None,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    operations = json_patch_diff(before, after)
    before_hash = canonical_json_hash(before)
    after_hash = canonical_json_hash(after)
    base = {
        "sequence": int(sequence),
        "event_id": f"HWS32-{int(sequence):010d}",
        "time": str(time),
        "month_index": int(month_index),
        "event_type": str(event_type),
        "producer": str(producer),
        "operations": operations,
        "before_state_sha256": before_hash,
        "after_state_sha256": after_hash,
        "previous_event_sha256": str(previous_event_sha256),
        "rng_scope": rng_scope,
        "semantic_events": copy.deepcopy(semantic_events or []),
        "metadata": copy.deepcopy(metadata or {}),
    }
    base["event_sha256"] = event_payload_hash(base)
    return base


# Compatibility semantic-event container for specialist adapters.
@dataclass
class Event:
    event_id: str
    time: str
    category: str
    actor: str
    description: str
    mechanism: str
    evidence_grade: str = "C"
    historical_confidence: str = "HC-C"
    parents: list[str] = field(default_factory=list)
    delta: dict[str, Any] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)
