"""Deterministic dependency scheduler with projected reads and staged writes."""

from __future__ import annotations

import math
from copy import deepcopy
from dataclasses import dataclass
from decimal import Decimal
from types import MappingProxyType
from typing import Callable, Iterable, Mapping

from .canonical_json import canonical_sha256
from .identity import HistoricalInstant


class SchedulerError(RuntimeError):
    def __init__(self, code: str, message: str):
        self.code = code
        super().__init__(message)


def _immutable_value(value: object) -> object:
    if isinstance(value, Mapping):
        return MappingProxyType({key: _immutable_value(item) for key, item in value.items()})
    if isinstance(value, (list, tuple)):
        return tuple(_immutable_value(item) for item in value)
    return deepcopy(value)


def _mutable_value(value: object) -> object:
    if isinstance(value, Mapping):
        return {key: _mutable_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_mutable_value(item) for item in value]
    return deepcopy(value)


@dataclass(frozen=True)
class EffectProposal:
    effective_time: HistoricalInstant
    scheduler_phase: int
    dependency_layer: int
    component_id: str
    effect_id: str
    selector: str
    operation: str
    value: object
    source_id: str
    resolver_id: str | None = None

    def __post_init__(self) -> None:
        if not all((self.component_id, self.effect_id, self.selector, self.source_id)):
            raise ValueError("effect identity, selector and source are required")
        if self.scheduler_phase < 0 or self.dependency_layer < 0:
            raise ValueError("effect phase and dependency layer must be nonnegative")
        if self.operation not in {"SET", "ADD", "DELETE"}:
            raise ValueError("unsupported effect operation")
        if self.operation == "ADD":
            if isinstance(self.value, bool) or not isinstance(self.value, (int, float, Decimal)):
                raise ValueError("ADD effect value must be numeric")
            if isinstance(self.value, float) and not math.isfinite(self.value):
                raise ValueError("ADD effect value must be finite")
            if isinstance(self.value, Decimal) and not self.value.is_finite():
                raise ValueError("ADD effect value must be finite")

    @property
    def commit_key(self):
        return (self.effective_time.normalized_ordinal, self.effective_time.subday_fraction, self.scheduler_phase, self.dependency_layer, self.component_id, self.effect_id)


class ReadProjection:
    def __init__(self, values: Mapping[str, object], allowed: frozenset[str]):
        self._values = MappingProxyType({key: _immutable_value(value) for key, value in values.items()})
        self._allowed = allowed
        self.reads: set[str] = set()

    def get(self, selector: str, default=None):
        if selector not in self._allowed:
            raise SchedulerError("EW-SCHED-403-UNDECLARED_READ", selector)
        self.reads.add(selector)
        return self._values.get(selector, default)


@dataclass(frozen=True)
class ComponentContract:
    component_id: str
    component_version: str
    reads: frozenset[str]
    writes: frozenset[str]
    dependencies: frozenset[str]
    cadence: str
    feedback_group: str | None = None
    owns_process_types: frozenset[str] = frozenset()
    input_types: frozenset[str] = frozenset()
    output_types: frozenset[str] = frozenset()
    emitted_event_types: frozenset[str] = frozenset()

    def __post_init__(self) -> None:
        if not all((self.component_id, self.component_version, self.cadence)):
            raise ValueError("component identity, version and cadence are required")
        selectors = self.reads | self.writes
        if any(not selector for selector in selectors):
            raise ValueError("component selectors cannot be empty")
        if self.cadence not in {"EVENT", "DAILY", "WEEKLY", "MONTHLY", "ANNUAL", "CONTINUOUS_APPROXIMATION"}:
            raise ValueError("unsupported component cadence")


@dataclass(frozen=True)
class RuntimeComponent:
    contract: ComponentContract
    evaluator: Callable[[ReadProjection, tuple[object, ...], HistoricalInstant], Iterable[EffectProposal]]


@dataclass(frozen=True)
class FeedbackGroup:
    group_id: str
    component_ids: frozenset[str]
    tolerance: float
    iteration_cap: int
    convergence_metric: Callable[[Mapping[str, object], Mapping[str, object]], float]
    solver_id: str = "FIXED_POINT/v1"
    convergence_metric_id: str = "MAX_ABSOLUTE_DELTA/v1"
    initial_state_rule_id: str = "SNAPSHOT_AT_TRANSACTION_START/v1"
    rollback_policy_id: str = "FAIL_TRANSACTION_NO_PARTIAL_COMMIT/v1"

    def __post_init__(self) -> None:
        if not self.group_id or any(not component_id for component_id in self.component_ids):
            raise ValueError("feedback group identity and component identities are required")
        if not math.isfinite(self.tolerance) or self.tolerance < 0 or self.iteration_cap <= 0:
            raise ValueError("invalid feedback convergence bounds")
        if not all((self.solver_id, self.convergence_metric_id, self.initial_state_rule_id, self.rollback_policy_id)):
            raise ValueError("feedback solver declaration is incomplete")


@dataclass(frozen=True)
class SchedulePlan:
    layers: tuple[tuple[str, ...], ...]
    feedback_layer_ids: tuple[str | None, ...]
    due_items: tuple[object, ...]
    at: HistoricalInstant
    execution_manifest: Mapping[str, object]
    manifest_hash: str


@dataclass(frozen=True)
class TransactionCandidate:
    parent_hash: str
    effects: tuple[EffectProposal, ...]
    resulting_values: Mapping[str, object]
    schedule_manifest_hash: str

    @property
    def content_hash(self) -> str:
        return canonical_sha256({"parent_hash": self.parent_hash, "effects": self.effects, "result": dict(self.resulting_values), "scheduler": self.schedule_manifest_hash})


class Scheduler:
    def __init__(self, components: Iterable[RuntimeComponent], feedback_groups: Iterable[FeedbackGroup] = (), execution_bindings: Mapping[str, str] | None = None):
        component_items = tuple(components)
        group_items = tuple(feedback_groups)
        self.components = {item.contract.component_id: item for item in component_items}
        self.feedback_groups = {item.group_id: item for item in group_items}
        bindings = {
            "schema_version": "3.0.0",
            "model_version": "3.0.0",
            "configuration_sha256": "0" * 64,
            "random_address_policy_id": "HMAC-SHA256/U53/v1",
            "execution_profile": "DIAGNOSTIC_NONOFFICIAL",
        }
        if execution_bindings is not None:
            bindings.update(dict(execution_bindings))
        required_bindings = {"schema_version", "model_version", "configuration_sha256", "random_address_policy_id", "execution_profile"}
        if required_bindings - bindings.keys() or any(not str(bindings[name]) for name in required_bindings):
            raise ValueError("execution manifest bindings are incomplete")
        configuration_hash = bindings["configuration_sha256"]
        if len(configuration_hash) != 64 or any(character not in "0123456789abcdef" for character in configuration_hash):
            raise ValueError("execution configuration must be SHA-256 bound")
        self.execution_bindings = MappingProxyType(bindings)
        if len(self.components) != len(component_items):
            raise ValueError("duplicate component ID")
        if len(self.feedback_groups) != len(group_items):
            raise ValueError("duplicate feedback group ID")
        for component in self.components.values():
            missing = component.contract.dependencies - self.components.keys()
            if missing:
                raise SchedulerError("EW-SCHEMA-422-INCOMPATIBLE_REVISION", f"missing dependencies: {sorted(missing)}")
            if component.contract.feedback_group is not None and component.contract.feedback_group not in self.feedback_groups:
                raise SchedulerError("EW-SCHEMA-422-INCOMPATIBLE_REVISION", f"unresolved feedback group: {component.contract.feedback_group}")
        self.access_dependencies = {
            component_id: frozenset(
                writer_id
                for writer_id, writer in self.components.items()
                if writer_id != component_id
                and bool(component.contract.reads & writer.contract.writes)
            )
            for component_id, component in self.components.items()
        }
        self.dependencies = {
            component_id: component.contract.dependencies | self.access_dependencies[component_id]
            for component_id, component in self.components.items()
        }
        for group in self.feedback_groups.values():
            unknown = group.component_ids - self.components.keys()
            declared = frozenset(
                component.contract.component_id
                for component in self.components.values()
                if component.contract.feedback_group == group.group_id
            )
            if unknown or declared != group.component_ids:
                raise SchedulerError("EW-SCHEMA-422-INCOMPATIBLE_REVISION", f"feedback membership mismatch: {group.group_id}")

    def plan(self, due_items: Iterable[object], at: HistoricalInstant) -> SchedulePlan:
        try:
            ordered_due_items = tuple(sorted(tuple(due_items), key=canonical_sha256))
            due_item_hashes = [canonical_sha256(item) for item in ordered_due_items]
        except Exception as error:
            raise SchedulerError("EW-SCHEMA-422-INCOMPATIBLE_REVISION", "due items are not canonically serializable") from error
        remaining = set(self.components); completed: set[str] = set(); layers = []; feedback_layer_ids: list[str | None] = []
        while remaining:
            ready = sorted(
                node
                for node in remaining
                if self.components[node].contract.feedback_group is None
                and self.dependencies[node] <= completed
            )
            feedback_id = None
            if not ready:
                ready_groups = sorted(
                    (
                        group
                        for group in self.feedback_groups.values()
                        if group.component_ids <= remaining
                        and all(
                            (self.dependencies[node] - group.component_ids) <= completed
                            for node in group.component_ids
                        )
                    ),
                    key=lambda group: group.group_id,
                )
                if not ready_groups:
                    raise SchedulerError("EW-SCHED-422-FEEDBACK_NONCONVERGENCE", "undeclared dependency cycle")
                group = ready_groups[0]
                ready = sorted(group.component_ids)
                feedback_id = group.group_id
            layer = tuple(ready); layers.append(layer); feedback_layer_ids.append(feedback_id); remaining -= set(layer); completed |= set(layer)
        execution_manifest = {
            "manifest_version": "1.0.0",
            "bindings": dict(self.execution_bindings),
            "components": [
                {
                    "id": component.contract.component_id,
                    "version": component.contract.component_version,
                    "reads": sorted(component.contract.reads),
                    "writes": sorted(component.contract.writes),
                    "dependencies": sorted(component.contract.dependencies),
                    "access_dependencies": sorted(self.access_dependencies[component.contract.component_id]),
                    "cadence": component.contract.cadence,
                    "feedback_group": component.contract.feedback_group,
                    "owned_process_types": sorted(component.contract.owns_process_types),
                    "input_types": sorted(component.contract.input_types),
                    "output_types": sorted(component.contract.output_types),
                    "emitted_event_types": sorted(component.contract.emitted_event_types),
                }
                for component in sorted(self.components.values(), key=lambda item: item.contract.component_id)
            ],
            "feedback_groups": [
                {
                    "group_id": group.group_id,
                    "component_ids": sorted(group.component_ids),
                    "solver_id": group.solver_id,
                    "convergence_metric_id": group.convergence_metric_id,
                    "initial_state_rule_id": group.initial_state_rule_id,
                    "rollback_policy_id": group.rollback_policy_id,
                    "tolerance": group.tolerance,
                    "iteration_cap": group.iteration_cap,
                }
                for group in sorted(self.feedback_groups.values(), key=lambda item: item.group_id)
            ],
            "layers": layers,
            "feedback_layer_ids": feedback_layer_ids,
            "schedule_at": at.to_dict(),
            "due_item_sha256": due_item_hashes,
        }
        manifest_hash = canonical_sha256(execution_manifest)
        return SchedulePlan(tuple(layers), tuple(feedback_layer_ids), ordered_due_items, at, MappingProxyType(execution_manifest), manifest_hash)

    def execute(self, plan: SchedulePlan, snapshot_values: Mapping[str, object], parent_hash: str) -> TransactionCandidate:
        expected_plan = self.plan(plan.due_items, plan.at)
        if (
            canonical_sha256(plan.execution_manifest) != plan.manifest_hash
            or plan.manifest_hash != expected_plan.manifest_hash
            or plan.layers != expected_plan.layers
            or plan.feedback_layer_ids != expected_plan.feedback_layer_ids
        ):
            raise SchedulerError("EW-SCHEMA-422-INCOMPATIBLE_REVISION", "schedule plan identity mismatch")
        canonical_sha256(snapshot_values)
        current = {key: _mutable_value(value) for key, value in snapshot_values.items()}
        effects: list[EffectProposal] = []
        prior_layer_max_phase = -1
        for layer_index, layer in enumerate(plan.layers):
            frozen = MappingProxyType({key: _immutable_value(value) for key, value in current.items()})
            feedback_id = plan.feedback_layer_ids[layer_index]
            if feedback_id is not None:
                layer_effects = self._solve_feedback_layer(self.feedback_groups[feedback_id], layer, frozen, plan.due_items, plan.at, layer_index)
            else:
                proposed: list[EffectProposal] = []
                for component_id in layer:
                    component = self.components[component_id]
                    projection = ReadProjection(frozen, component.contract.reads)
                    proposals = tuple(component.evaluator(projection, plan.due_items, plan.at))
                    for proposal in proposals:
                        self._validate_proposal(proposal, component_id, component.contract, plan.at, layer_index)
                    proposed.extend(proposals)
                layer_effects = tuple(proposed)
            ordered_layer = tuple(sorted(layer_effects, key=lambda effect: effect.commit_key))
            if ordered_layer and min(effect.scheduler_phase for effect in ordered_layer) < prior_layer_max_phase:
                raise SchedulerError("EW-SCHEMA-422-INCOMPATIBLE_REVISION", "scheduler phase reverses dependency order")
            self._validate_conflicts(ordered_layer)
            for effect in ordered_layer:
                self._apply_effect(current, effect)
            effects.extend(ordered_layer)
            if ordered_layer:
                prior_layer_max_phase = max(prior_layer_max_phase, max(effect.scheduler_phase for effect in ordered_layer))
        ordered = tuple(sorted(effects, key=lambda effect: effect.commit_key))
        self._validate_conflicts(ordered)
        immutable_result = MappingProxyType({key: _immutable_value(value) for key, value in current.items()})
        return TransactionCandidate(parent_hash, ordered, immutable_result, plan.manifest_hash)

    def _solve_feedback_layer(self, group: FeedbackGroup, layer: tuple[str, ...], frozen: Mapping[str, object], due_items: tuple[object, ...], at: HistoricalInstant, layer_index: int) -> tuple[EffectProposal, ...]:
        prior = dict(frozen)
        last_writers: dict[str, EffectProposal] = {}
        for _ in range(group.iteration_cap):
            proposals: list[EffectProposal] = []
            for component_id in layer:
                component = self.components[component_id]
                projection = ReadProjection(MappingProxyType(prior), component.contract.reads)
                for proposal in component.evaluator(projection, due_items, at):
                    self._validate_proposal(proposal, component_id, component.contract, at, layer_index)
                    proposals.append(proposal)
            ordered = tuple(sorted(proposals, key=lambda effect: effect.commit_key)); self._validate_conflicts(ordered)
            current = dict(prior)
            for proposal in ordered:
                self._apply_effect(current, proposal)
                last_writers[proposal.selector] = proposal
            if group.convergence_metric(prior, current) <= group.tolerance:
                synthesized = []
                for selector in sorted(set(current) | set(frozen)):
                    if current.get(selector) == frozen.get(selector): continue
                    writer = last_writers.get(selector)
                    if writer is None: continue
                    synthesized.append(EffectProposal(at, writer.scheduler_phase, layer_index, writer.component_id, f"feedback:{group.group_id}:{selector}", selector, "SET", current.get(selector), f"feedback:{group.group_id}", group.group_id))
                return tuple(synthesized)
            prior = current
        raise SchedulerError("EW-SCHED-422-FEEDBACK_NONCONVERGENCE", group.group_id)

    @staticmethod
    def _validate_proposal(proposal: EffectProposal, component_id: str, contract: ComponentContract, at: HistoricalInstant, layer_index: int) -> None:
        if proposal.component_id != component_id or proposal.selector not in contract.writes:
            raise SchedulerError("EW-SCHED-403-UNDECLARED_WRITE", proposal.selector)
        if proposal.dependency_layer != layer_index:
            raise SchedulerError("EW-SCHEMA-422-INCOMPATIBLE_REVISION", "component declared wrong dependency layer")
        if (
            proposal.effective_time.normalized_ordinal,
            proposal.effective_time.subday_fraction,
        ) != (at.normalized_ordinal, at.subday_fraction):
            raise SchedulerError("EW-SCHEMA-422-INCOMPATIBLE_REVISION", "effect is not due at the transaction time")

    @staticmethod
    def _validate_conflicts(effects: tuple[EffectProposal, ...]) -> None:
        by_target: dict[tuple[int, float, int, int, str], list[EffectProposal]] = {}
        for effect in effects:
            by_target.setdefault((effect.effective_time.normalized_ordinal, effect.effective_time.subday_fraction, effect.scheduler_phase, effect.dependency_layer, effect.selector), []).append(effect)
        for proposals in by_target.values():
            if len(proposals) > 1:
                resolvers = {item.resolver_id for item in proposals}
                if None in resolvers or len(resolvers) != 1 or any(item.operation != "ADD" for item in proposals):
                    raise SchedulerError("EW-SCHED-409-WRITE_CONFLICT", proposals[0].selector)

    @staticmethod
    def _apply_effect(values: dict[str, object], effect: EffectProposal) -> None:
        if effect.operation == "SET":
            values[effect.selector] = _mutable_value(effect.value)
        elif effect.operation == "ADD":
            try:
                values[effect.selector] = values.get(effect.selector, 0) + effect.value
            except TypeError as exc:
                raise SchedulerError("EW-SCHEMA-422-INCOMPATIBLE_REVISION", "ADD effect operands are incompatible") from exc
        elif effect.operation == "DELETE":
            values.pop(effect.selector, None)
        else:
            raise SchedulerError("EW-SCHEMA-422-INCOMPATIBLE_REVISION", f"unknown effect operation {effect.operation}")

    @staticmethod
    def solve_feedback(group: FeedbackGroup, initial: Mapping[str, object], step: Callable[[Mapping[str, object]], Mapping[str, object]]) -> Mapping[str, object]:
        prior = dict(initial)
        for _ in range(group.iteration_cap):
            current = dict(step(MappingProxyType(prior)))
            if group.convergence_metric(prior, current) <= group.tolerance:
                return MappingProxyType(current)
            prior = current
        raise SchedulerError("EW-SCHED-422-FEEDBACK_NONCONVERGENCE", group.group_id)
