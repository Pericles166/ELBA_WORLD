from __future__ import annotations

import copy
from dataclasses import dataclass

from .events import PatchError, apply_json_patch, event_payload_hash
from .state import canonical_json_hash


class ReplayError(RuntimeError):
    pass


@dataclass(frozen=True)
class ReplayResult:
    state: dict
    event_count: int
    final_state_sha256: str
    final_event_sha256: str


def replay_events(
    initial_state: dict,
    events: list[dict],
    *,
    verify: bool = True,
    start_sequence: int = 1,
    previous_event_sha256: str = "GENESIS",
) -> ReplayResult:
    state = copy.deepcopy(initial_state)
    previous = str(previous_event_sha256)
    expected_sequence = int(start_sequence)
    for event in events:
        if verify:
            if int(event.get("sequence", -1)) != expected_sequence:
                raise ReplayError(
                    f"event sequence mismatch: expected {expected_sequence}, got {event.get('sequence')}"
                )
            if event.get("previous_event_sha256") != previous:
                raise ReplayError(f"event chain broken at sequence {expected_sequence}")
            if event_payload_hash(event) != event.get("event_sha256"):
                raise ReplayError(f"event payload hash mismatch at sequence {expected_sequence}")
            if canonical_json_hash(state) != event.get("before_state_sha256"):
                raise ReplayError(f"before-state hash mismatch at sequence {expected_sequence}")
        try:
            state = apply_json_patch(state, event.get("operations", []), copy_document=False)
        except PatchError as exc:
            raise ReplayError(f"patch failed at sequence {expected_sequence}: {exc}") from exc
        if verify and canonical_json_hash(state) != event.get("after_state_sha256"):
            raise ReplayError(f"after-state hash mismatch at sequence {expected_sequence}")
        previous = str(event.get("event_sha256"))
        expected_sequence += 1
    return ReplayResult(
        state=state,
        event_count=len(events),
        final_state_sha256=canonical_json_hash(state),
        final_event_sha256=previous,
    )


def replay_hash(events: list[dict]) -> str:
    previous = "GENESIS"
    for i, event in enumerate(events, start=1):
        if event.get("sequence") != i or event.get("previous_event_sha256") != previous:
            raise ReplayError(f"invalid event chain at sequence {i}")
        digest = event_payload_hash(event)
        if digest != event.get("event_sha256"):
            raise ReplayError(f"event hash mismatch at sequence {i}")
        previous = digest
    return previous


def compare_event_logs(a: list[dict], b: list[dict]) -> bool:
    return a == b and replay_hash(a) == replay_hash(b)
