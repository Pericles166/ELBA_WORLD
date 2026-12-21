from __future__ import annotations

import json
from pathlib import Path

from .replay import replay_events
from .state import canonical_json_bytes, canonical_json_hash
from .version import MODEL_VERSION


class CheckpointError(RuntimeError):
    pass


def write_checkpoint(
    state,
    events,
    contributions,
    path,
    *,
    master_seed: int = 0,
    genesis_state: dict | None = None,
):
    genesis = genesis_state if genesis_state is not None else state
    replayed = replay_events(genesis, events) if events else None
    if replayed is not None and replayed.state != state:
        raise CheckpointError("events do not replay from genesis to checkpoint state")
    payload = {
        "schema": "HWS32-CHECKPOINT-1",
        "model_version": MODEL_VERSION,
        "master_seed": int(master_seed),
        "genesis_state": genesis,
        "state": state,
        "events": events,
        "contributions": contributions,
        "genesis_state_sha256": canonical_json_hash(genesis),
        "state_sha256": canonical_json_hash(state),
        "final_event_sha256": replayed.final_event_sha256 if replayed else "GENESIS",
    }
    payload["checkpoint_payload_sha256"] = canonical_json_hash(payload)
    raw = canonical_json_bytes(payload)
    Path(path).write_bytes(raw)
    import hashlib

    return hashlib.sha256(raw).hexdigest()


def read_checkpoint(path):
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise CheckpointError(f"cannot read checkpoint: {exc}") from exc
    if payload.get("schema") != "HWS32-CHECKPOINT-1":
        raise CheckpointError("unsupported checkpoint schema")
    expected = payload.get("checkpoint_payload_sha256")
    unsigned = {key: value for key, value in payload.items() if key != "checkpoint_payload_sha256"}
    if expected != canonical_json_hash(unsigned):
        raise CheckpointError("checkpoint payload hash mismatch")
    if canonical_json_hash(payload["genesis_state"]) != payload.get("genesis_state_sha256"):
        raise CheckpointError("checkpoint genesis-state hash mismatch")
    if canonical_json_hash(payload["state"]) != payload.get("state_sha256"):
        raise CheckpointError("checkpoint state hash mismatch")
    replayed = replay_events(payload["genesis_state"], payload.get("events", []))
    if replayed.state != payload["state"]:
        raise CheckpointError("checkpoint event replay does not reconstruct state")
    if replayed.final_event_sha256 != payload.get("final_event_sha256"):
        raise CheckpointError("checkpoint final-event hash mismatch")
    return payload


def restore_core(path):
    from .core import HWS32Core

    payload = read_checkpoint(path)
    core = HWS32Core(
        payload["state"],
        master_seed=int(payload.get("master_seed", 0)),
        existing_events=payload.get("events", []),
        genesis_state=payload["genesis_state"],
    )
    core.contribution_log = payload.get("contributions", [])
    return core
