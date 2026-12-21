from __future__ import annotations

import pytest

from elba_world_runtime.identity import HistoricalInstant
from elba_world_runtime.scheduler import ComponentContract, EffectProposal, RuntimeComponent, Scheduler
from elba_world_runtime.transaction import WorldTransactionEngine


pytestmark = pytest.mark.reproducibility


def _component(component_id: str, selector: str, value: int, dependencies=()):
    contract = ComponentContract(
        component_id,
        "3.0.0",
        frozenset(),
        frozenset({selector}),
        frozenset(dependencies),
        "EVENT",
    )

    def evaluate(projection, due_items, at):
        layer = 0 if not dependencies else 1
        return (
            EffectProposal(
                at,
                1,
                layer,
                component_id,
                f"effect:{component_id}",
                selector,
                "SET",
                value,
                component_id,
            ),
        )

    return RuntimeComponent(contract, evaluate)


def test_v3_deterministic_repeat_is_roster_order_invariant():
    at = HistoricalInstant.parse("1891-01-01T00:00:00")
    components = (
        _component("resources", "world.resources", 7),
        _component("population", "world.population", 11),
        _component("institutions", "world.institutions", 13, ("resources", "population")),
    )
    left = WorldTransactionEngine(Scheduler(components)).execute(
        attempt_id="repeat-left",
        snapshot_values={},
        parent_hash="0" * 64,
        due_items=(),
        at=at,
        expected_parent_hash="0" * 64,
    )
    right = WorldTransactionEngine(Scheduler(reversed(components))).execute(
        attempt_id="repeat-right",
        snapshot_values={},
        parent_hash="0" * 64,
        due_items=(),
        at=at,
        expected_parent_hash="0" * 64,
    )
    assert left.candidate.content_hash == right.candidate.content_hash
    assert left.checkpoint_hash == right.checkpoint_hash
    assert dict(left.candidate.resulting_values) == dict(right.candidate.resulting_values)
