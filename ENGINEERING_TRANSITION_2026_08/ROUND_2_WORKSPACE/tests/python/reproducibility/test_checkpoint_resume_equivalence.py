from __future__ import annotations

import json

import pytest

from elba_world_runtime.canonical_json import canonical_bytes
from elba_world_runtime.identity import HistoricalInstant
from elba_world_runtime.scheduler import ComponentContract, EffectProposal, RuntimeComponent, Scheduler
from elba_world_runtime.transaction import WorldTransactionEngine


pytestmark = pytest.mark.reproducibility


def _incrementer() -> RuntimeComponent:
    contract = ComponentContract(
        "incrementer",
        "3.0.0",
        frozenset({"world.counter"}),
        frozenset({"world.counter"}),
        frozenset(),
        "DAILY",
    )

    def evaluate(projection, due_items, at):
        return (
            EffectProposal(
                at,
                1,
                0,
                "incrementer",
                f"increment:{at.normalized_ordinal}",
                "world.counter",
                "SET",
                projection.get("world.counter", 0) + 1,
                "incrementer",
            ),
        )

    return RuntimeComponent(contract, evaluate)


def _step(engine, values, parent_hash, at, attempt):
    return engine.execute(
        attempt_id=attempt,
        snapshot_values=values,
        parent_hash=parent_hash,
        due_items=(),
        at=at,
        expected_parent_hash=parent_hash,
    )


def test_checkpoint_resume_equivalence_uses_only_canonical_committed_state():
    engine = WorldTransactionEngine(Scheduler((_incrementer(),)))
    first = _step(engine, {"world.counter": 0}, "0" * 64, HistoricalInstant.parse("1891-01-01T00:00:00"), "first")
    uninterrupted = _step(engine, first.candidate.resulting_values, first.checkpoint_hash, HistoricalInstant.parse("1891-01-02T00:00:00"), "second-live")

    restored_values = json.loads(canonical_bytes(dict(first.candidate.resulting_values)))
    resumed = _step(engine, restored_values, first.checkpoint_hash, HistoricalInstant.parse("1891-01-02T00:00:00"), "second-resumed")

    assert uninterrupted.candidate.content_hash == resumed.candidate.content_hash
    assert uninterrupted.checkpoint_hash == resumed.checkpoint_hash
    assert resumed.candidate.resulting_values["world.counter"] == 2
