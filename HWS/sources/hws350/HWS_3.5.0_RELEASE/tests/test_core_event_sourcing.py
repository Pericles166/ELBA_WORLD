from __future__ import annotations

import copy
import json

import pytest

from hws32.audit import AuditError
from hws32.checkpoint import read_checkpoint, restore_core, write_checkpoint
from hws32.core import Federate, HWS32Core
from hws32.events import apply_json_patch, json_patch_diff
from hws32.federates import DEFAULT_FEDERATES
from hws32.replay import ReplayError, replay_events
from hws32.state import canonical_json_hash


def test_executable_patch_covers_categorical_and_network_changes(base_state):
    after = copy.deepcopy(base_state)
    after["structural"]["countries"]["A"]["politics"]["regime_type"] = "new_regime"
    after["structural"]["world"]["treaties"]["A::B"] = {
        "parties": ["A", "B"],
        "legal_status": "signed",
    }
    patch = json_patch_diff(base_state, after)
    assert apply_json_patch(base_state, patch) == after
    assert any("regime_type" in operation["path"] for operation in patch)
    assert any("treaties" in operation["path"] for operation in patch)


def test_detailed_trace_reconstructs_state_and_detects_tampering(base_state):
    core = HWS32Core(base_state, master_seed=42)
    core.run(DEFAULT_FEDERATES, 4)
    result = replay_events(core.genesis_state, core.event_log)
    assert result.state == core.state
    assert core.verify_full_replay()
    tampered = copy.deepcopy(core.event_log)
    tampered[-1]["operations"][0]["value"] = 999999
    with pytest.raises(ReplayError):
        replay_events(core.genesis_state, tampered)


class InvalidFederate(Federate):
    name = "INVALID"

    def step(self, state, rng, context):
        state["structural"]["countries"]["A"]["fiscal"]["debt_ratio"] = -9
        return state, []


class AnchorMutator(Federate):
    name = "ANCHOR_MUTATOR"

    def step(self, state, rng, context):
        state["canonical_anchor"]["freeze_point"] = "MUTATED"
        return state, []


@pytest.mark.parametrize("federate", [InvalidFederate(), AnchorMutator()])
def test_failed_month_rolls_back_state_and_logs(base_state, federate):
    core = HWS32Core(base_state, master_seed=1)
    before = copy.deepcopy(core.state)
    with pytest.raises((AuditError, RuntimeError)):
        core.tick([federate])
    assert core.state == before
    assert core.event_log == []


def test_checkpoint_resume_is_identical_to_continuous_run(base_state, tmp_path):
    continuous = HWS32Core(base_state, master_seed=77)
    continuous.run(DEFAULT_FEDERATES, 8)

    first = HWS32Core(base_state, master_seed=77)
    first.run(DEFAULT_FEDERATES, 3)
    path = tmp_path / "checkpoint.json"
    digest = write_checkpoint(
        first.state,
        first.event_log,
        first.contribution_log,
        path,
        master_seed=77,
        genesis_state=first.genesis_state,
    )
    assert len(digest) == 64
    loaded = read_checkpoint(path)
    assert loaded["state"] == first.state
    resumed = restore_core(path)
    resumed.run(DEFAULT_FEDERATES, 5)
    assert resumed.state == continuous.state
    assert resumed.event_log == continuous.event_log
    assert resumed.verify_full_replay()


def test_checkpoint_payload_tampering_is_rejected(base_state, tmp_path):
    core = HWS32Core(base_state, master_seed=3)
    core.run(DEFAULT_FEDERATES, 1)
    path = tmp_path / "checkpoint.json"
    write_checkpoint(
        core.state,
        core.event_log,
        core.contribution_log,
        path,
        master_seed=3,
        genesis_state=core.genesis_state,
    )
    document = json.loads(path.read_text())
    document["state"]["time"] = "tampered"
    path.write_text(json.dumps(document))
    with pytest.raises(Exception):
        read_checkpoint(path)


def test_existing_event_constructor_requires_genesis_and_replay_consistency(base_state):
    core = HWS32Core(base_state, master_seed=91)
    core.run(DEFAULT_FEDERATES, 1)
    with pytest.raises(ValueError, match="explicit genesis_state"):
        HWS32Core(core.state, master_seed=91, existing_events=core.event_log)
    tampered = copy.deepcopy(core.state)
    tampered["time"] = "tampered-after-valid-log"
    with pytest.raises(ValueError, match="does not replay to supplied state"):
        HWS32Core(
            tampered,
            master_seed=91,
            existing_events=core.event_log,
            genesis_state=core.genesis_state,
        )


def test_policy_impulse_decay_is_a_core_tick_open_dynamic_not_an_actor_action(base_state):
    state = copy.deepcopy(base_state)
    state["structural"]["countries"]["A"].setdefault("policy", {})["fiscal_stance"] = 1.0
    core = HWS32Core(state, master_seed=92)
    core.tick([])
    assert core.state["structural"]["countries"]["A"]["policy"]["fiscal_stance"] == pytest.approx(0.70)
    assert core.event_log[0]["producer"] == "CORE"
    assert core.event_log[0]["event_type"] == "TICK_OPEN"
    assert core.state["agency"]["proposal_ledger"] == state["agency"]["proposal_ledger"]
