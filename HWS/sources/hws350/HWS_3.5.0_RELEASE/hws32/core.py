from __future__ import annotations

"""Transactional, event-sourced Detailed Engine."""

import calendar
import copy
import fnmatch
import re
from dataclasses import dataclass
from typing import Iterable

from .audit import assert_valid_state
from .events import build_transition_event
from .regime import RegimeDetector
from .replay import replay_events
from .resolution import ResolutionManager
from .rng import RNGAccessTrace, RNGRegistry, RandomGateway
from .scheduler import AdaptiveScheduler
from .state import canonical_json_hash, numeric_diff
from .version import MODEL_VERSION, TRACE_MANIFEST_SCHEMA
from .identity import (
    assert_lifted_state_matches_manifest,
    federate_descriptor,
    trace_identity,
    validate_execution_manifest,
    validate_realization_manifest,
)
from .agency import apply_authorization_deadline, pending_authorization_deadlines




def _decay_policy_impulses(state: dict, factor: float = 0.70) -> None:
    """Decay inherited policy impulses as core dynamics, not as a new actor action."""
    for country in state.get("structural", {}).get("countries", {}).values():
        policy = country.setdefault("policy", {})
        for key in (
            "fiscal_stance", "reform_effort", "repression", "conciliation",
            "deterrence", "opposition_pressure",
        ):
            policy[key] = float(factor) * float(policy.get(key, 0.0))

def _advance_time_label(anchor_time: str, month_index: int) -> str:
    match = re.match(r"(\d{4})-(\d{2})-(\d{2})", str(anchor_time))
    if not match:
        return f"month+{month_index}"
    year, month, _ = map(int, match.groups())
    total = year * 12 + (month - 1) + int(month_index)
    new_year, zero_month = divmod(total, 12)
    new_month = zero_month + 1
    day = calendar.monthrange(new_year, new_month)[1]
    return f"{new_year:04d}-{new_month:02d}-{day:02d}T24:00:00"


@dataclass(frozen=True)
class FederateContract:
    reads: tuple[str, ...] = ()
    writes: tuple[str, ...] = ()
    stochastic_entities: str = "none"
    canonical_status: str = "unassessed"


class Federate:
    name = "BASE"
    domain = "base"
    cadence_months = 1
    accelerate_on: tuple[str, ...] = ()
    acceleration_threshold = 0.65
    contract = FederateContract()

    def step(self, state: dict, rng, context: dict) -> tuple[dict, list[dict]]:
        return state, []




def _changed_paths(before, after, prefix="") -> set[str]:
    """Return stable dotted paths whose values changed; lists are treated atomically."""
    if isinstance(before, dict) and isinstance(after, dict):
        paths: set[str] = set()
        for key in sorted(set(before) | set(after), key=str):
            path = f"{prefix}.{key}" if prefix else str(key)
            if key not in before or key not in after:
                paths.add(path)
                continue
            paths.update(_changed_paths(before[key], after[key], path))
        return paths
    if before != after:
        return {prefix}
    return set()


def _contract_path_allowed(path: str, patterns: tuple[str, ...]) -> bool:
    path_segments = path.split(".")
    for pattern in patterns:
        pattern_segments = pattern.split(".")
        if len(path_segments) >= len(pattern_segments):
            prefix = ".".join(path_segments[: len(pattern_segments)])
            if fnmatch.fnmatchcase(prefix, pattern):
                return True
    return False


def validate_federate_write_contract(before: dict, after: dict, contract: FederateContract) -> set[str]:
    changed = _changed_paths(before, after)
    # runtime event_sequence is written by CORE after federate validation, not by the federate.
    unauthorized = sorted(path for path in changed if not _contract_path_allowed(path, contract.writes))
    if unauthorized:
        raise ValueError(f"federate write-contract violation: {unauthorized[:8]}")
    return changed

class HWS32Core:
    """Detailed engine with month-atomic commit and executable provenance.

    Every committed transition is an executable JSON patch with before/after
    state hashes and a hash-chain link.  If any federate or audit fails, neither
    state nor logs are changed.
    """

    def __init__(
        self,
        state: dict,
        master_seed: int = 0,
        scheduler=None,
        *,
        existing_events: list[dict] | None = None,
        genesis_state: dict | None = None,
        realization_manifest: dict | None = None,
        execution_manifest: dict | None = None,
    ):
        self.state = copy.deepcopy(state)
        self.master_seed = int(master_seed)
        realization_id = self.state.get("runtime", {}).get("realization_id", "0")
        self.rngs = RNGRegistry(master_seed, realization_id=realization_id)
        self.realization_manifest = copy.deepcopy(realization_manifest)
        self.execution_manifest = copy.deepcopy(execution_manifest)
        if self.realization_manifest is not None:
            validate_realization_manifest(self.realization_manifest)
            if self.realization_manifest["realization_id"] != realization_id:
                raise ValueError("core state/realization manifest identity mismatch")
            if int(self.realization_manifest["stochastic_root"]["master_seed"]) != self.master_seed:
                raise ValueError("core master seed/realization manifest mismatch")
            if not existing_events:
                assert_lifted_state_matches_manifest(self.state, self.realization_manifest)
        if existing_events:
            if genesis_state is None:
                raise ValueError("existing event logs require an explicit genesis_state")
            replayed = replay_events(copy.deepcopy(genesis_state), copy.deepcopy(existing_events))
            if canonical_json_hash(replayed.state) != canonical_json_hash(self.state):
                raise ValueError("existing event log does not replay to supplied state")
        if self.execution_manifest is not None:
            if self.realization_manifest is None:
                raise ValueError("execution manifest requires a realization manifest")
            validate_execution_manifest(self.execution_manifest, self.realization_manifest)
            if self.execution_manifest.get("fidelity") != "DETAILED":
                raise ValueError("HWS32Core requires a DETAILED execution manifest")
        self.rng_access_trace = RNGAccessTrace("DETAILED", realization_id)
        self.event_log: list[dict] = copy.deepcopy(existing_events or [])
        self.contribution_log: list[dict] = []
        self.genesis_state = copy.deepcopy(genesis_state or state)
        self.regime_detector = RegimeDetector()
        self.resolution_manager = ResolutionManager()
        self.scheduler = scheduler or AdaptiveScheduler()
        self._anchor_hash = canonical_json_hash(self.state["canonical_anchor"])
        self._sequence = int(self.state.get("runtime", {}).get("event_sequence", 0))
        self._last_event_hash = self.event_log[-1]["event_sha256"] if self.event_log else "GENESIS"
        if self.event_log and int(self.event_log[-1]["sequence"]) != self._sequence:
            raise ValueError("state event_sequence does not match supplied event log")
        assert_valid_state(self.state, self._anchor_hash)

    def _make_event(
        self,
        before: dict,
        after: dict,
        *,
        event_type: str,
        producer: str,
        month_index: int,
        rng_scope: str | None = None,
        semantic_events: list[dict] | None = None,
        previous_hash: str,
        sequence: int,
    ) -> tuple[dict, dict]:
        after = copy.deepcopy(after)
        after.setdefault("runtime", {})["event_sequence"] = int(sequence)
        if canonical_json_hash(after.get("canonical_anchor")) != self._anchor_hash:
            raise RuntimeError(f"{producer} attempted to mutate the canonical anchor")
        event = build_transition_event(
            sequence=sequence,
            time=after.get("time", "unknown"),
            month_index=month_index,
            event_type=event_type,
            producer=producer,
            before=before,
            after=after,
            previous_event_sha256=previous_hash,
            rng_scope=rng_scope,
            semantic_events=semantic_events,
        )
        return after, event

    def tick(self, federates: Iterable[Federate], context: dict | None = None):
        federate_list = list(federates)
        if self.execution_manifest is not None:
            actual = [federate_descriptor(federate) for federate in federate_list]
            if actual != self.execution_manifest["federates"]:
                raise ValueError("executed federates do not match the execution manifest")
        base_context = dict(context or {})
        month_index = int(self.state.get("runtime", {}).get("month_index", 0)) + 1
        pending_events: list[dict] = []
        pending_contributions: list[dict] = []
        working = copy.deepcopy(self.state)
        sequence = self._sequence
        previous_hash = self._last_event_hash
        rng_trace_snapshot = self.rng_access_trace.snapshot()

        next_month_time = _advance_time_label(
            self.state["canonical_anchor"].get("freeze_point", "unknown"), month_index
        )

        # Exact authorization deadlines are inserted as separate replayable
        # transitions before the newly crossed month boundary opens.  Monthly
        # structural dynamics remain monthly; deadline timestamps do not.
        for deadline in pending_authorization_deadlines(
            working, str(self.state.get("time")), next_month_time
        ):
            deadline_before = copy.deepcopy(working)
            working["time"] = deadline["deadline"]
            lifecycle = apply_authorization_deadline(
                working,
                deadline["deadline_id"],
                effective_time=deadline["deadline"],
            )
            sequence += 1
            working, deadline_event = self._make_event(
                deadline_before,
                working,
                event_type="AUTHORIZATION_DEADLINE",
                producer="CORE_TEMPORAL",
                month_index=month_index,
                semantic_events=[
                    {
                        "category": "temporary_authorization_expired",
                        "actor": lifecycle["temporary_authorization_id"],
                        "description": "Temporary authorization reached its exact expiry deadline.",
                        "mechanism": "exact_deadline_lifecycle",
                        "metadata": copy.deepcopy(lifecycle),
                    }
                ],
                previous_hash=previous_hash,
                sequence=sequence,
            )
            pending_events.append(deadline_event)
            previous_hash = deadline_event["event_sha256"]

        # Opening the month is itself a replayable state transition.
        tick_before = copy.deepcopy(working)
        working.setdefault("runtime", {})["month_index"] = month_index
        _decay_policy_impulses(working)
        working["time"] = next_month_time
        regimes = self.regime_detector.detect(working)
        resolution = self.resolution_manager.choose(regimes)
        working["runtime"]["regimes"] = regimes
        working["runtime"]["resolution"] = resolution
        sequence += 1
        working, tick_event = self._make_event(
            tick_before,
            working,
            event_type="TICK_OPEN",
            producer="CORE",
            month_index=month_index,
            previous_hash=previous_hash,
            sequence=sequence,
        )
        pending_events.append(tick_event)
        previous_hash = tick_event["event_sha256"]

        try:
            for federate in federate_list:
                if not self.scheduler.should_run(federate, month_index, regimes, resolution):
                    continue
                before = copy.deepcopy(working)
                scope_name = f"month:{month_index}:federate:{federate.name}"
                rng = (
                    RandomGateway(
                        self.realization_manifest,
                        month_index,
                        federate.name,
                        self.rng_access_trace,
                    )
                    if self.realization_manifest is not None
                    else self.rngs.scope("month", month_index, "federate", federate.name)
                )
                federate_context = dict(base_context)
                federate_context.update(
                    {
                        "month_index": month_index,
                        "regimes": regimes,
                        "resolution": resolution,
                        "realization_id": self.state.get("runtime", {}).get("realization_id"),
                        "rng_scope": scope_name,
                    }
                )
                stepped, semantic_events = federate.step(copy.deepcopy(working), rng, federate_context)
                contract = getattr(federate, "contract", FederateContract())
                if (
                    self.execution_manifest is not None
                    and getattr(contract, "canonical_status", "unassessed") == "qualified_contract"
                ):
                    validate_federate_write_contract(before, stepped, contract)
                sequence += 1
                working, transition = self._make_event(
                    before,
                    stepped,
                    event_type="FEDERATE_TRANSITION",
                    producer=federate.name,
                    month_index=month_index,
                    rng_scope=scope_name,
                    semantic_events=semantic_events,
                    previous_hash=previous_hash,
                    sequence=sequence,
                )
                pending_events.append(transition)
                previous_hash = transition["event_sha256"]
                pending_contributions.append(
                    {
                        "month_index": month_index,
                        "federate": federate.name,
                        "transition_event_sha256": transition["event_sha256"],
                        "delta": numeric_diff(
                            before.get("structural", {}), working.get("structural", {})
                        ),
                    }
                )

            # Independent reducer verification before the transaction commits.
            replayed = replay_events(
                self.state,
                pending_events,
                start_sequence=self._sequence + 1,
                previous_event_sha256=self._last_event_hash,
            )
            if replayed.state != working:
                raise RuntimeError("transaction replay did not reconstruct pending final state")
            assert_valid_state(working, self._anchor_hash)
        except Exception:
            # All mutations live in local copies; rollback is automatic.
            self.rng_access_trace.restore(rng_trace_snapshot)
            raise

        self.state = working
        self.event_log.extend(pending_events)
        self.contribution_log.extend(pending_contributions)
        self._sequence = sequence
        self._last_event_hash = previous_hash
        return self.state

    def run(self, federates: Iterable[Federate], months: int, context: dict | None = None):
        federate_list = list(federates)
        for _ in range(int(months)):
            self.tick(federate_list, context=context)
        return self.state

    def verify_full_replay(self) -> bool:
        result = replay_events(self.genesis_state, self.event_log)
        return result.state == self.state and result.final_event_sha256 == self._last_event_hash

    def trace_manifest(self) -> dict:
        payload = {
            "schema": TRACE_MANIFEST_SCHEMA if self.execution_manifest else "HWS32-TRACE-1",
            "model_version": MODEL_VERSION,
            "master_seed": self.master_seed,
            "realization_id": self.state.get("runtime", {}).get("realization_id"),
            "execution_id": self.execution_manifest.get("execution_id") if self.execution_manifest else None,
            "genesis_state_sha256": canonical_json_hash(self.genesis_state),
            "final_state_sha256": canonical_json_hash(self.state),
            "event_count": len(self.event_log),
            "final_event_sha256": self._last_event_hash,
            "replay_verified": self.verify_full_replay(),
            "rng_access_trace_sha256": self.rng_access_trace.to_document()["trace_sha256"],
        }
        if self.execution_manifest is not None:
            payload["trace_id"] = trace_identity(payload)
        return payload


# Compatibility alias for source-level migrations.
HWS31Core = HWS32Core
