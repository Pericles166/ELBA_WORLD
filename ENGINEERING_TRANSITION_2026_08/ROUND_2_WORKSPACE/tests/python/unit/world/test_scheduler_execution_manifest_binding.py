from __future__ import annotations

from dataclasses import replace

import pytest

from elba_world_runtime.scheduler import (
    ComponentContract,
    FeedbackGroup,
    RuntimeComponent,
    Scheduler,
    SchedulerError,
)

from .helpers import instant


def _component(component_id="component", feedback_group=None):
    return RuntimeComponent(
        ComponentContract(
            component_id,
            "3.0.0",
            frozenset(),
            frozenset(),
            frozenset(),
            "MONTHLY",
            feedback_group,
            frozenset({"delayed-process"}),
            frozenset({"world-state"}),
            frozenset({"effect-proposal"}),
            frozenset({"historical-event"}),
        ),
        lambda projection, due, at: (),
    )


def test_scheduler_manifest_binds_model_configuration_random_policy_and_component_contract():
    base = Scheduler((_component(),)).plan((), instant())
    changed = Scheduler(
        (_component(),),
        execution_bindings={"configuration_sha256": "1" * 64},
    ).plan((), instant())
    assert base.manifest_hash != changed.manifest_hash
    assert base.execution_manifest["bindings"]["random_address_policy_id"] == "HMAC-SHA256/U53/v1"
    assert len(base.execution_manifest["due_item_sha256"]) == 0
    component = base.execution_manifest["components"][0]
    assert component["owned_process_types"] == ["delayed-process"]
    assert component["emitted_event_types"] == ["historical-event"]
    tampered = replace(base, manifest_hash="f" * 64)
    with pytest.raises(SchedulerError, match="schedule plan identity mismatch"):
        Scheduler((_component(),)).execute(tampered, {}, "0" * 64)


def test_feedback_group_membership_must_be_exact_and_explicit():
    group = FeedbackGroup("feedback", frozenset({"component", "missing"}), 0.1, 3, lambda left, right: 0.0)
    with pytest.raises(SchedulerError, match="feedback membership mismatch"):
        Scheduler((_component(feedback_group="feedback"),), (group,))
