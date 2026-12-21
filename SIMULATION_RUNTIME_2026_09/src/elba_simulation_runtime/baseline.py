"""Read-only loading and thin composition of the frozen ELBA WORLD V3 core."""

from __future__ import annotations

import importlib
import hashlib
import json
import sys
import uuid
from copy import deepcopy
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from types import ModuleType
from typing import Any, Mapping

from .actor_model import (
    CALIBRATED_NUMERIC_FIELDS,
    calibrated_actor_or_none,
    deterministic_actor_update,
    deterministic_decision_utilities,
    select_deterministic_action,
)
from .evolution import DecisionRecord, EffectProposalRecord, EventRecord


class BaselineUnavailable(RuntimeError):
    """Raised when the frozen engineering baseline cannot be loaded safely."""


EXPECTED_BASELINE_REVISION = "ebc08c17dcf4f94f445909148367f34edd586de2"
EXPECTED_SOURCE_ROOT_SHA256 = "6c7adc43bd2e3f3a1294e04001173caf0877468f25ee59fed00aeed8f44ab1a0"
EXPECTED_CONFORMANCE_INDEX_SHA256 = "0eed385dd4eb66aa6e2e598c556984b8dca2be267997b67d1c8c6aae755a41e6"
_REQUIRED_SOURCE_PATHS = frozenset(
    {
        "src/python/elba_world_runtime/__init__.py",
        "src/python/elba_world_runtime/agency.py",
        "src/python/elba_world_runtime/branches.py",
        "src/python/elba_world_runtime/canonical_json.py",
        "src/python/elba_world_runtime/causality.py",
        "src/python/elba_world_runtime/checkpoint.py",
        "src/python/elba_world_runtime/filesystem.py",
        "src/python/elba_world_runtime/identity.py",
        "src/python/elba_world_runtime/memory.py",
        "src/python/elba_world_runtime/processes.py",
        "src/python/elba_world_runtime/scheduler.py",
        "src/python/elba_world_runtime/state.py",
        "src/python/elba_world_runtime/traces.py",
        "src/python/elba_world_runtime/transaction.py",
    }
)


def default_baseline_path() -> Path:
    """Return the baseline adjacent to the runtime workspace.

    An installed runtime can override this with ``--baseline-path`` or the
    ``ELBA_ENGINEERING_BASELINE`` environment variable handled by the CLI.
    """

    repository = Path(__file__).resolve().parents[2]
    adjacent = repository.parent / "ENGINEERING_TRANSITION_2026_08" / "ROUND_2_WORKSPACE"
    if adjacent.is_dir():
        return adjacent
    return Path(r"D:\ELBA_WORLD\ENGINEERING_TRANSITION_2026_08\ROUND_2_WORKSPACE")


def _read_git_revision(root: Path) -> str:
    git_root = root / ".git"
    head_path = git_root / "HEAD"
    try:
        head = head_path.read_text(encoding="ascii").strip()
    except OSError as error:
        raise BaselineUnavailable(f"cannot read frozen baseline Git identity: {error}") from error
    if not head.startswith("ref: "):
        return head
    reference = head.removeprefix("ref: ")
    reference_path = git_root / Path(reference)
    if reference_path.is_file():
        return reference_path.read_text(encoding="ascii").strip()
    packed = git_root / "packed-refs"
    if packed.is_file():
        for line in packed.read_text(encoding="ascii").splitlines():
            if line and not line.startswith(("#", "^")):
                digest, name = line.split(" ", 1)
                if name == reference:
                    return digest
    raise BaselineUnavailable(f"cannot resolve frozen baseline Git reference {reference!r}")


def _verify_required_sources(root: Path) -> tuple[str, str]:
    index_path = root / "evidence" / "conformance" / "architecture-conformance-index.json"
    try:
        index_bytes = index_path.read_bytes()
    except OSError as error:
        raise BaselineUnavailable(f"cannot read baseline conformance index: {error}") from error
    index_sha256 = hashlib.sha256(index_bytes).hexdigest()
    if index_sha256 != EXPECTED_CONFORMANCE_INDEX_SHA256:
        raise BaselineUnavailable("frozen baseline conformance index identity changed")
    try:
        index = json.loads(index_bytes)
        source_manifest = index["complete_implementation_source"]
        source_root_sha256 = str(source_manifest["source_root_sha256"])
        artifacts = source_manifest["artifacts"]
    except (KeyError, TypeError, ValueError, json.JSONDecodeError) as error:
        raise BaselineUnavailable("invalid baseline conformance source manifest") from error
    if source_root_sha256 != EXPECTED_SOURCE_ROOT_SHA256:
        raise BaselineUnavailable("frozen baseline source-root identity changed")
    declared = {
        str(item["path"]): str(item["sha256"])
        for item in artifacts
        if isinstance(item, dict) and "path" in item and "sha256" in item
    }
    missing = _REQUIRED_SOURCE_PATHS - declared.keys()
    if missing:
        raise BaselineUnavailable(
            f"baseline source manifest lacks required modules: {sorted(missing)}"
        )
    resolved_root = root.resolve()
    for relative in sorted(_REQUIRED_SOURCE_PATHS):
        source_path = (root / Path(relative)).resolve()
        try:
            source_path.relative_to(resolved_root)
        except ValueError as error:
            raise BaselineUnavailable(f"baseline source path escapes root: {relative}") from error
        try:
            observed = hashlib.sha256(source_path.read_bytes()).hexdigest()
        except OSError as error:
            raise BaselineUnavailable(f"cannot read required baseline source {relative}") from error
        if observed != declared[relative]:
            raise BaselineUnavailable(f"frozen baseline source identity changed: {relative}")
    return source_root_sha256, index_sha256


@dataclass(frozen=True)
class FrozenBaseline:
    """Exact module handles imported from a verified read-only source root."""

    root: Path
    source_root: Path
    revision: str
    version: str
    source_root_sha256: str
    conformance_index_sha256: str
    canonical_json: ModuleType
    identity: ModuleType
    scheduler: ModuleType
    transaction: ModuleType
    branches: ModuleType
    agency: ModuleType
    memory: ModuleType
    state: ModuleType
    causality: ModuleType
    checkpoint: ModuleType
    traces: ModuleType

    @property
    def canonical_sha256(self):
        return self.canonical_json.canonical_sha256

    @property
    def canonical_bytes(self):
        return self.canonical_json.canonical_bytes


def load_frozen_baseline(path: str | Path | None = None) -> FrozenBaseline:
    """Import the V3 core without allowing bytecode writes into the baseline."""

    root = Path(path) if path is not None else default_baseline_path()
    root = root.expanduser().resolve()
    source_root = (root / "src" / "python").resolve()
    package_root = source_root / "elba_world_runtime"
    if not package_root.is_dir() or not (root / "pyproject.toml").is_file():
        raise BaselineUnavailable(f"not an ELBA WORLD V3 baseline: {root}")

    revision = _read_git_revision(root)
    if revision != EXPECTED_BASELINE_REVISION:
        raise BaselineUnavailable(
            f"unexpected frozen baseline revision {revision}; expected {EXPECTED_BASELINE_REVISION}"
        )
    source_root_sha256, conformance_index_sha256 = _verify_required_sources(root)

    # The engineering baseline is immutable. Suppress .pyc creation before the
    # first import and keep it suppressed for any lazy submodule imports.  A
    # unique, nonexistent cache prefix also prevents an old baseline-local
    # bytecode file from being selected instead of the source bytes verified
    # above.
    sys.dont_write_bytecode = True
    sys.pycache_prefix = str(
        Path(__file__).resolve().parents[2]
        / "runtime"
        / f"baseline-import-{uuid.uuid4().hex}"
    )
    source_text = str(source_root)
    if source_text not in sys.path:
        sys.path.insert(0, source_text)

    package = importlib.import_module("elba_world_runtime")
    loaded_path = Path(package.__file__ or "").resolve()
    try:
        loaded_path.relative_to(source_root)
    except ValueError as error:
        raise BaselineUnavailable(
            f"elba_world_runtime resolved outside the requested baseline: {loaded_path}"
        ) from error

    def module(name: str) -> ModuleType:
        value = importlib.import_module(f"elba_world_runtime.{name}")
        location = Path(value.__file__ or "").resolve()
        try:
            location.relative_to(source_root)
        except ValueError as error:
            raise BaselineUnavailable(f"baseline module {name!r} resolved to {location}") from error
        return value

    return FrozenBaseline(
        root=root,
        source_root=source_root,
        revision=revision,
        version=str(package.__version__),
        source_root_sha256=source_root_sha256,
        conformance_index_sha256=conformance_index_sha256,
        canonical_json=module("canonical_json"),
        identity=module("identity"),
        scheduler=module("scheduler"),
        transaction=module("transaction"),
        branches=module("branches"),
        agency=module("agency"),
        memory=module("memory"),
        state=module("state"),
        causality=module("causality"),
        checkpoint=module("checkpoint"),
        traces=module("traces"),
    )


@dataclass(frozen=True)
class TickOutcome:
    world: dict[str, float]
    actors: dict[str, dict[str, float]]
    events: tuple[dict[str, object], ...]
    rng_trace: dict[str, object]
    scheduler_manifest_sha256: str
    transaction_candidate_sha256: str
    transaction_checkpoint_sha256: str
    decisions: tuple[DecisionRecord, ...] = ()
    effect_proposals: tuple[EffectProposalRecord, ...] = ()
    causal_events: tuple[EventRecord, ...] = ()


class V3RuntimeAdapter:
    """Compose one deterministic SR-0 tick from existing V3 primitives."""

    COMPONENT_VERSION = "0.1.0"

    def __init__(
        self,
        baseline: FrozenBaseline,
        *,
        run_id: str,
        scenario_id: str,
        resolution: str,
        seed: str,
        actor_ids: tuple[str, ...],
        runtime_profile: str = "SR0_LEGACY",
        initial_state_sha256: str | None = None,
    ) -> None:
        self.baseline = baseline
        self.run_id = run_id
        self.scenario_id = scenario_id
        self.resolution = resolution
        self.seed = seed
        if runtime_profile not in {"SR0_LEGACY", "SR1_INTEGRATED"}:
            raise ValueError("unsupported runtime adapter profile")
        if runtime_profile == "SR0_LEGACY":
            if initial_state_sha256 is not None:
                raise ValueError("legacy adapter cannot claim an InitialState")
        elif (
            not isinstance(initial_state_sha256, str)
            or len(initial_state_sha256) != 64
            or any(character not in "0123456789abcdef" for character in initial_state_sha256)
        ):
            raise ValueError("integrated adapter requires an InitialState SHA-256")
        self.runtime_profile = runtime_profile
        self.initial_state_sha256 = initial_state_sha256
        supplied_actor_ids = tuple(actor_ids)
        if (
            not supplied_actor_ids
            or any(
                not isinstance(actor_id, str) or not actor_id
                for actor_id in supplied_actor_ids
            )
            or len(set(supplied_actor_ids)) != len(supplied_actor_ids)
        ):
            raise ValueError("actor IDs must be non-empty unique strings")
        self.actor_ids = tuple(sorted(supplied_actor_ids))
        self.random_root = baseline.canonical_sha256({"seed": seed})
        profile_prefix = "sr0" if runtime_profile == "SR0_LEGACY" else "sr1"
        # Preserve the SR-0 semantic-random address contract across profiles;
        # SR-1 adds no draws and binds its distinction in the adapter config.
        self.semantic_branch_id = f"sr0:{scenario_id}:{resolution}"
        self.realization_id = f"seed:{self.random_root}"
        self._actor_tokens = {
            actor_id: baseline.canonical_sha256({"actor_id": actor_id})
            for actor_id in self.actor_ids
        }
        configuration = {
                "adapter": "ELBA-SR0-V3-ADAPTER/1",
                "baseline_revision": baseline.revision,
                "baseline_source_root_sha256": baseline.source_root_sha256,
                "scenario_id": scenario_id,
                "resolution": resolution,
                "random_root": self.random_root,
                "actor_ids": self.actor_ids,
                "component_version": self.COMPONENT_VERSION,
            }
        if runtime_profile == "SR1_INTEGRATED":
            configuration.update(
                {
                    "adapter": "ELBA-SR1-SR5-V3-ADAPTER/1",
                    "runtime_profile": runtime_profile,
                    "initial_state_sha256": initial_state_sha256,
                }
            )
        self.configuration_sha256 = baseline.canonical_sha256(configuration)
        self._policy_ref = baseline.identity.TypedRef(
            "object",
            baseline.canonical_sha256({"policy": "HMAC-SHA256/U53/v1"}),
            "urn:elba:random-address-policy:HMAC-SHA256-U53-v1",
            "urn:elba:random-address-policy:HMAC-SHA256-U53-v1:1",
        )
        authority_label = (
            "SR0_DIAGNOSTIC_NONOFFICIAL"
            if runtime_profile == "SR0_LEGACY"
            else "SR1_INTEGRATED_DIAGNOSTIC_NONOFFICIAL"
        )
        self._authorization_ref = baseline.identity.TypedRef(
            "object",
            baseline.canonical_sha256({"authority": authority_label}),
            f"urn:elba:authority:{profile_prefix}-diagnostic",
            f"urn:elba:authority:{profile_prefix}-diagnostic:1",
        )

    def initial_random_state(self) -> dict[str, object]:
        return {
            "seed": self.seed,
            "random_root": self.random_root,
            "algorithm": "HMAC-SHA256",
            "profile": "UNIFORM-U53/v1",
            "next_draw_index": 0,
            "trace_head": "0" * 64,
        }

    def step(
        self,
        *,
        at: date,
        tick_index: int,
        world: Mapping[str, float],
        actors: Mapping[str, Mapping[str, float]],
        parent_state_sha256: str,
    ) -> TickOutcome:
        if tick_index < 0:
            raise ValueError("tick index must be nonnegative")
        instant = self.baseline.identity.HistoricalInstant.parse(at.isoformat())
        flat = self._flatten(world, actors)
        decisions: list[dict[str, object]] = []
        decision_records: list[DecisionRecord] = []
        rng_trace: dict[str, object] = {}
        emitted_count = 1
        scheduler_module = self.baseline.scheduler

        exogenous_contract = scheduler_module.ComponentContract(
            "sr0.exogenous-forcing",
            self.COMPONENT_VERSION,
            frozenset(),
            frozenset({"world.external_pressure"}),
            frozenset(),
            self.resolution.upper(),
            owns_process_types=frozenset({"SR0_SEMANTIC_FORCING"}),
            output_types=frozenset({"EffectProposal"}),
        )

        def evaluate_exogenous(projection, due_items, evaluated_at):
            del projection, due_items
            rng = self.baseline.branches.SemanticRng(self.random_root, self._policy_ref)
            address = self.baseline.branches.RngAddress(
                f"round2:{self.baseline.revision}",
                self.semantic_branch_id,
                self.realization_id,
                exogenous_contract.component_id,
                "urn:elba:world:sr0",
                "sr0-forcing",
                "external-pressure",
                evaluated_at,
                "SR0_TICK_FORCING",
                tick_index,
            )
            value = rng.uniform(address)
            rng_trace.update(rng.trace[0].to_dict())
            return (
                scheduler_module.EffectProposal(
                    evaluated_at,
                    0,
                    0,
                    exogenous_contract.component_id,
                    f"effect:forcing:{tick_index}",
                    "world.external_pressure",
                    "SET",
                    value,
                    "sr0.semantic-rng",
                ),
            )

        causal_contract = scheduler_module.ComponentContract(
            "sr0.causal-resolution",
            self.COMPONENT_VERSION,
            frozenset(
                {"world.external_pressure", "world.stability", "world.tension"}
            ),
            frozenset({"world.tension"}),
            frozenset({exogenous_contract.component_id}),
            self.resolution.upper(),
            input_types=frozenset({"SelectorState"}),
            output_types=frozenset({"EffectProposal"}),
        )

        def evaluate_causal(projection, due_items, evaluated_at):
            del due_items
            pressure = float(projection.get("world.external_pressure", 0.5))
            stability = float(projection.get("world.stability", 0.5))
            tension = float(projection.get("world.tension", 0.0))
            resolved = max(
                0.0,
                min(1.0, tension + (pressure - 0.5) * 0.08 + (0.5 - stability) * 0.02),
            )
            return (
                scheduler_module.EffectProposal(
                    evaluated_at,
                    1,
                    1,
                    causal_contract.component_id,
                    f"effect:tension:{tick_index}",
                    "world.tension",
                    "SET",
                    resolved,
                    "sr0.causal-model",
                ),
            )

        actor_fields = {"readiness", "sensitivity"}
        actor_writes = {"readiness", "responded"}
        if self.runtime_profile == "SR1_INTEGRATED":
            actor_fields.update(CALIBRATED_NUMERIC_FIELDS)
            actor_writes.update(
                {
                    "diplomatic_memory_threat",
                    "diplomatic_memory_trust",
                    "military_posture_readiness",
                    "military_posture_mobilization",
                    "military_posture_threat",
                    "military_posture_war_exhaustion",
                }
            )
        actor_read_selectors = {
            self._actor_selector(actor_id, field)
            for actor_id in self.actor_ids
            for field in actor_fields
        }
        actor_write_selectors = {
            self._actor_selector(actor_id, field)
            for actor_id in self.actor_ids
            for field in actor_writes
        }
        actor_contract = scheduler_module.ComponentContract(
            "sr0.actor-response",
            self.COMPONENT_VERSION,
            frozenset({"world.tension", *actor_read_selectors}),
            frozenset(actor_write_selectors),
            frozenset({causal_contract.component_id}),
            self.resolution.upper(),
            input_types=frozenset({"SelectorState"}),
            output_types=frozenset({"EffectProposal"}),
        )

        def evaluate_actors(projection, due_items, evaluated_at):
            del due_items
            tension = float(projection.get("world.tension", 0.0))
            proposals = []
            for actor_id in self.actor_ids:
                readiness_selector = self._actor_selector(actor_id, "readiness")
                sensitivity_selector = self._actor_selector(actor_id, "sensitivity")
                readiness = float(projection.get(readiness_selector, 0.0))
                sensitivity = float(projection.get(sensitivity_selector, 0.5))
                if self.runtime_profile == "SR1_INTEGRATED":
                    projected_actor = {
                        field: float(
                            projection.get(self._actor_selector(actor_id, field), 0.0)
                        )
                        for field in CALIBRATED_NUMERIC_FIELDS
                    }
                    actor_model = calibrated_actor_or_none(actor_id, projected_actor)
                    if actor_model is None:
                        raise ValueError("integrated runtime requires calibrated actors")
                    scores = deterministic_decision_utilities(actor_model, tension)
                    selected = select_deterministic_action(scores)
                    record = DecisionRecord(
                        decision_id=f"decision:{actor_id}:{tick_index}",
                        actor_id=actor_id,
                        historical_date=evaluated_at.original_label,
                        knowledge_cutoff=evaluated_at.original_label,
                        selected_action=selected,
                        scores=scores,
                        calibration_sha256=actor_model.content_sha256,
                    )
                    decision_records.append(record)
                    decisions.append(
                        {
                            "actor_id": actor_id,
                            "decision_id": record.decision_id,
                            "selected_action": selected,
                        }
                    )
                    updated_fields = deterministic_actor_update(
                        actor_model,
                        selected_action=selected,
                        world_tension=tension,
                    )
                    dynamic_fields = (
                        "diplomatic_memory_threat",
                        "diplomatic_memory_trust",
                        "military_posture_readiness",
                        "military_posture_mobilization",
                        "military_posture_threat",
                        "military_posture_war_exhaustion",
                    )
                    for field in dynamic_fields:
                        proposals.append(
                            scheduler_module.EffectProposal(
                                evaluated_at,
                                2,
                                2,
                                actor_contract.component_id,
                                f"effect:actor:{actor_id}:{tick_index}:{field}",
                                self._actor_selector(actor_id, field),
                                "SET",
                                updated_fields[field],
                                record.decision_id,
                            )
                        )
                    proposals.append(
                        scheduler_module.EffectProposal(
                            evaluated_at,
                            2,
                            2,
                            actor_contract.component_id,
                            f"effect:actor:{actor_id}:{tick_index}:readiness",
                            readiness_selector,
                            "SET",
                            updated_fields["military_posture_readiness"],
                            record.decision_id,
                        )
                    )
                    proposals.append(
                        scheduler_module.EffectProposal(
                            evaluated_at,
                            2,
                            2,
                            actor_contract.component_id,
                            f"effect:actor-response:{actor_id}:{tick_index}",
                            self._actor_selector(actor_id, "responded"),
                            "SET",
                            1.0 if selected == "respond" else 0.0,
                            record.decision_id,
                        )
                    )
                    continue
                belief = self.baseline.agency.Belief(
                    "world.tension", tension, 1.0, evaluated_at
                )
                belief_state = self.baseline.agency.BeliefState(
                    f"belief:{actor_id}", tick_index, {"world.tension": belief}
                )
                memory_state = self.baseline.memory.MemoryState(
                    f"memory:{actor_id}", actor_id, tick_index
                )
                episode = self.baseline.agency.AgencyEpisode(
                    f"agency:{actor_id}:{tick_index}",
                    actor_id,
                    "SR0_DIAGNOSTIC_ACTOR",
                    self.baseline.state.ValidInterval(evaluated_at),
                    frozenset({"respond"}),
                    {"response": 1.0},
                    belief_state,
                    memory_state,
                    {},
                    ("hold", "respond"),
                    "SR0_THRESHOLD_POLICY/v1",
                )
                options = (
                    self.baseline.agency.DecisionOption("hold", 0.42),
                    self.baseline.agency.DecisionOption(
                        "respond",
                        -0.05,
                        frozenset({"respond"}),
                        {"world.tension": sensitivity},
                    ),
                )
                trace = self.baseline.agency.DecisionEngine().decide(
                    decision_id=f"decision:{actor_id}:{tick_index}",
                    episode=episode,
                    at=evaluated_at,
                    cutoff=evaluated_at,
                    options=options,
                    authorization_ref=self._authorization_ref,
                )
                selected = trace.selected_action_id
                decisions.append(
                    {
                        "actor_id": actor_id,
                        "decision_id": trace.decision_id,
                        "selected_action": selected,
                    }
                )
                updated = min(1.0, readiness + 0.04) if selected == "respond" else max(0.0, readiness - 0.01)
                proposals.append(
                    scheduler_module.EffectProposal(
                        evaluated_at,
                        2,
                        2,
                        actor_contract.component_id,
                        f"effect:actor:{actor_id}:{tick_index}",
                        readiness_selector,
                        "SET",
                        updated,
                        trace.decision_id,
                    )
                )
                proposals.append(
                    scheduler_module.EffectProposal(
                        evaluated_at,
                        2,
                        2,
                        actor_contract.component_id,
                        f"effect:actor-response:{actor_id}:{tick_index}",
                        self._actor_selector(actor_id, "responded"),
                        "SET",
                        1.0 if selected == "respond" else 0.0,
                        trace.decision_id,
                    )
                )
            return tuple(proposals)

        event_contract = scheduler_module.ComponentContract(
            "sr0.event-emission",
            self.COMPONENT_VERSION,
            frozenset(
                {
                    *(
                        self._actor_selector(actor_id, "responded")
                        for actor_id in self.actor_ids
                    ),
                }
            ),
            frozenset({"world.last_event_count"}),
            frozenset({actor_contract.component_id}),
            self.resolution.upper(),
            input_types=frozenset({"SelectorState"}),
            output_types=frozenset({"EffectProposal"}),
        )

        def evaluate_events(projection, due_items, evaluated_at):
            del due_items
            nonlocal emitted_count
            emitted_count = 1 + sum(
                float(
                    projection.get(self._actor_selector(actor_id, "responded"), 0.0)
                )
                > 0.5
                for actor_id in self.actor_ids
            )
            return (
                scheduler_module.EffectProposal(
                    evaluated_at,
                    3,
                    3,
                    event_contract.component_id,
                    f"effect:event-count:{tick_index}",
                    "world.last_event_count",
                    "SET",
                    emitted_count,
                    "sr0.event-projector",
                ),
            )

        components = (
            scheduler_module.RuntimeComponent(exogenous_contract, evaluate_exogenous),
            scheduler_module.RuntimeComponent(causal_contract, evaluate_causal),
            scheduler_module.RuntimeComponent(actor_contract, evaluate_actors),
            scheduler_module.RuntimeComponent(event_contract, evaluate_events),
        )
        scheduler = scheduler_module.Scheduler(
            components,
            execution_bindings={
                "schema_version": self.baseline.version,
                "model_version": self.COMPONENT_VERSION,
                "configuration_sha256": self.configuration_sha256,
                "random_address_policy_id": "HMAC-SHA256/U53/v1",
                "execution_profile": "SR0_DIAGNOSTIC_NONOFFICIAL",
            },
        )
        transaction = self.baseline.transaction.WorldTransactionEngine(scheduler).execute(
            # ``run_id`` is an operator-local storage identity, not a scientific
            # branch parameter.  Keep it out of transaction content hashes so
            # equivalent runs in different local directories remain identical.
            attempt_id=f"sr0:{self.configuration_sha256}:tick:{tick_index}",
            snapshot_values=flat,
            parent_hash=parent_state_sha256,
            due_items=({"scenario_id": self.scenario_id, "tick_index": tick_index},),
            at=instant,
            expected_parent_hash=parent_state_sha256,
        )
        updated_world, updated_actors = self._unflatten(
            transaction.candidate.resulting_values, world, actors
        )
        events = self._events_for_tick(instant, tick_index, decisions)
        if len(events) != emitted_count:
            raise RuntimeError("V3 event projection count differs from scheduler output")
        effect_records: tuple[EffectProposalRecord, ...] = ()
        causal_events: tuple[EventRecord, ...] = ()
        if self.runtime_profile == "SR1_INTEGRATED":
            decision_by_id = {item.decision_id: item for item in decision_records}
            converted_effects: list[EffectProposalRecord] = []
            for effect in transaction.candidate.effects:
                source_decision = decision_by_id.get(effect.source_id)
                converted_effects.append(
                    EffectProposalRecord(
                        effect_id=effect.effect_id,
                        component_id=effect.component_id,
                        effective_date=effect.effective_time.original_label,
                        scheduler_phase=effect.scheduler_phase,
                        dependency_layer=effect.dependency_layer,
                        selector=effect.selector,
                        operation=effect.operation,
                        value=None if effect.operation == "DELETE" else float(effect.value),
                        source_id=effect.source_id,
                        source_kind=(
                            "ACTOR_DECISION"
                            if source_decision is not None
                            else "SYSTEM_COMPONENT"
                        ),
                        source_decision_ref=(
                            source_decision.reference
                            if source_decision is not None
                            else None
                        ),
                    )
                )
            effect_records = tuple(converted_effects)
            all_decision_refs = tuple(item.reference for item in decision_records)
            all_effect_refs = tuple(item.reference for item in effect_records)
            converted_events: list[EventRecord] = []
            for event in events:
                participants = tuple(str(item) for item in event["participant_ids"])
                if event["event_type"] == "PERIOD_RESOLVED":
                    event_decisions = all_decision_refs
                    event_effects = all_effect_refs
                else:
                    relevant = tuple(
                        item for item in decision_records if item.actor_id in participants
                    )
                    event_decisions = tuple(item.reference for item in relevant)
                    relevant_ids = {item.decision_id for item in relevant}
                    event_effects = tuple(
                        item.reference
                        for item in effect_records
                        if item.source_id in relevant_ids
                    )
                converted_events.append(
                    EventRecord(
                        event_id=str(event["event_id"]),
                        event_type=str(event["event_type"]),
                        historical_date=str(event["historical_date"]),
                        participant_ids=participants,
                        decision_refs=event_decisions,
                        effect_refs=event_effects,
                        metadata={
                            "tick_index": tick_index,
                            "transaction_candidate_sha256": transaction.candidate.content_hash,
                            "transaction_checkpoint_sha256": transaction.checkpoint_hash,
                        },
                    )
                )
            causal_events = tuple(converted_events)
        return TickOutcome(
            updated_world,
            updated_actors,
            events,
            rng_trace,
            transaction.candidate.schedule_manifest_hash,
            transaction.candidate.content_hash,
            transaction.checkpoint_hash,
            tuple(decision_records),
            effect_records,
            causal_events,
        )

    def _actor_selector(self, actor_id: str, field: str) -> str:
        return f"actor.{self._actor_tokens[actor_id]}.{field}"

    def _flatten(
        self, world: Mapping[str, float], actors: Mapping[str, Mapping[str, float]]
    ) -> dict[str, float]:
        values = {
            "world.external_pressure": float(world.get("external_pressure", 0.0)),
            "world.stability": float(world.get("stability", 0.5)),
            "world.tension": float(world.get("tension", 0.0)),
            "world.last_event_count": float(world.get("last_event_count", 0.0)),
        }
        for actor_id in self.actor_ids:
            actor = actors[actor_id]
            values[self._actor_selector(actor_id, "readiness")] = float(
                actor.get("readiness", 0.0)
            )
            values[self._actor_selector(actor_id, "sensitivity")] = float(
                actor.get("sensitivity", 0.5)
            )
            if self.runtime_profile == "SR1_INTEGRATED":
                calibrated = calibrated_actor_or_none(actor_id, actor)
                if calibrated is None:
                    raise ValueError("integrated runtime requires calibrated actors")
                for field, value in calibrated.to_numeric_fields().items():
                    values[self._actor_selector(actor_id, field)] = float(value)
        return values

    def _unflatten(
        self,
        values: Mapping[str, Any],
        prior_world: Mapping[str, float],
        prior_actors: Mapping[str, Mapping[str, float]],
    ) -> tuple[dict[str, float], dict[str, dict[str, float]]]:
        world = {key: float(value) for key, value in prior_world.items()}
        actors = deepcopy(
            {
                actor_id: {key: float(value) for key, value in actor.items()}
                for actor_id, actor in prior_actors.items()
            }
        )
        for selector, value in values.items():
            if selector.startswith("world."):
                world[selector.removeprefix("world.")] = float(value)
        for actor_id in self.actor_ids:
            fields = {"readiness", "sensitivity", "responded"}
            if self.runtime_profile == "SR1_INTEGRATED":
                fields.update(CALIBRATED_NUMERIC_FIELDS)
            for field in fields:
                selector = self._actor_selector(actor_id, field)
                if selector in values:
                    actors[actor_id][field] = float(values[selector])
        return world, actors

    def _events_for_tick(
        self,
        instant: Any,
        tick_index: int,
        decisions: list[dict[str, object]],
    ) -> tuple[dict[str, object], ...]:
        values: list[dict[str, object]] = []

        def append(event_id: str, event_type: str, participants: tuple[str, ...]) -> None:
            event = self.baseline.causality.CausalEvent(
                event_id,
                event_type,
                self.baseline.state.ValidInterval(instant),
                participants,
                (),
            )
            values.append(
                {
                    "event_id": event.event_id,
                    "event_type": event.event_type,
                    "historical_date": instant.original_label,
                    "participant_ids": list(event.participant_ids),
                    "tick_index": tick_index,
                }
            )

        append(
            f"event:{self.configuration_sha256}:{instant.normalized_ordinal}:{tick_index}:period",
            "PERIOD_RESOLVED",
            self.actor_ids,
        )
        for decision in decisions:
            if decision["selected_action"] == "respond":
                actor_id = str(decision["actor_id"])
                append(
                    f"event:{self.configuration_sha256}:{instant.normalized_ordinal}:{tick_index}:actor:{self._actor_tokens[actor_id]}",
                    "ACTOR_RESPONSE",
                    (actor_id,),
                )
        return tuple(values)
