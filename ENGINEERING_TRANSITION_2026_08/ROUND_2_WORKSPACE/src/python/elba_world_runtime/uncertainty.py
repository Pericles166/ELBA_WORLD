"""Canonical uncertainty contracts and explicit path-dependence dynamics."""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum
from typing import Mapping

from .canonical_json import canonical_sha256
from .identity import TypedRef


class FrozenDict(dict):
    """Small JSON-compatible mapping that rejects mutation after construction."""

    def _immutable(self, *_args, **_kwargs):
        raise TypeError("frozen mapping cannot be mutated")

    __setitem__ = __delitem__ = clear = pop = popitem = setdefault = update = _immutable


def _freeze_json(value: object) -> object:
    if isinstance(value, Mapping):
        return FrozenDict({str(key): _freeze_json(item) for key, item in value.items()})
    if isinstance(value, (list, tuple)):
        return tuple(_freeze_json(item) for item in value)
    return value


def _thaw_json(value: object) -> object:
    if isinstance(value, Mapping):
        return {str(key): _thaw_json(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_thaw_json(item) for item in value]
    return value


def _refs(values: tuple[TypedRef, ...]) -> list[dict[str, object]]:
    return [value.to_dict() for value in values]


def _unique_refs(values: tuple[TypedRef, ...], label: str) -> None:
    identities = [canonical_sha256(value.to_dict()) for value in values]
    if len(identities) != len(set(identities)):
        raise ValueError(f"duplicate {label} reference")


class UncertaintyType(str, Enum):
    ALEATORY = "ALEATORY"
    EPISTEMIC = "EPISTEMIC"
    MODEL_FORM = "MODEL_FORM"
    MEASUREMENT = "MEASUREMENT"
    STRUCTURAL = "STRUCTURAL"
    SEMANTIC = "SEMANTIC"


class UncertaintyRepresentation(str, Enum):
    DISTRIBUTION = "DISTRIBUTION"
    INTERVAL = "INTERVAL"
    SET = "SET"
    CATEGORICAL = "CATEGORICAL"
    NARRATIVE_LIMIT = "NARRATIVE_LIMIT"


class Reducibility(str, Enum):
    REDUCIBLE = "REDUCIBLE"
    PARTLY_REDUCIBLE = "PARTLY_REDUCIBLE"
    IRREDUCIBLE = "IRREDUCIBLE"
    UNKNOWN = "UNKNOWN"


@dataclass(frozen=True)
class UncertaintyCarrier:
    uncertainty_id: str
    uncertainty_type: UncertaintyType
    carrier_ref: TypedRef
    representation: UncertaintyRepresentation
    parameters: Mapping[str, object]
    dependence_refs: tuple[TypedRef, ...]
    evidence_refs: tuple[TypedRef, ...]
    reducibility: Reducibility
    propagation_rule_ref: TypedRef
    sensitivity_ref: TypedRef | None
    claim_effect: Mapping[str, object]
    provenance_refs: tuple[TypedRef, ...]

    def __post_init__(self) -> None:
        if not self.uncertainty_id:
            raise ValueError("uncertainty identity is required")
        if not isinstance(self.uncertainty_type, UncertaintyType):
            object.__setattr__(self, "uncertainty_type", UncertaintyType(self.uncertainty_type))
        if not isinstance(self.representation, UncertaintyRepresentation):
            object.__setattr__(self, "representation", UncertaintyRepresentation(self.representation))
        if not isinstance(self.reducibility, Reducibility):
            object.__setattr__(self, "reducibility", Reducibility(self.reducibility))
        parameters = _freeze_json(self.parameters)
        claim_effect = _freeze_json(self.claim_effect)
        canonical_sha256(parameters)
        canonical_sha256(claim_effect)
        object.__setattr__(self, "parameters", parameters)
        object.__setattr__(self, "claim_effect", claim_effect)
        for values, label in (
            (self.dependence_refs, "dependence"),
            (self.evidence_refs, "evidence"),
            (self.provenance_refs, "provenance"),
        ):
            _unique_refs(values, label)
        if not self.dependence_refs and parameters.get("dependence_status") not in {"UNKNOWN", "NOT_APPLICABLE"}:
            raise ValueError("missing dependence data must be explicitly UNKNOWN or NOT_APPLICABLE")
        if (
            self.representation is UncertaintyRepresentation.DISTRIBUTION
            and self.uncertainty_type is UncertaintyType.EPISTEMIC
            and parameters.get("explicit_modeling_choice") is not True
        ):
            raise ValueError("epistemic unknown is not automatically a probability distribution")

    def to_dict(self) -> dict[str, object]:
        return {
            "uncertainty_id": self.uncertainty_id,
            "uncertainty_type": self.uncertainty_type.value,
            "carrier_ref": self.carrier_ref.to_dict(),
            "representation": self.representation.value,
            "parameters": _thaw_json(self.parameters),
            "dependence_refs": _refs(self.dependence_refs),
            "evidence_refs": _refs(self.evidence_refs),
            "reducibility": self.reducibility.value,
            "propagation_rule_ref": self.propagation_rule_ref.to_dict(),
            "sensitivity_ref": self.sensitivity_ref.to_dict() if self.sensitivity_ref else None,
            "claim_effect": _thaw_json(self.claim_effect),
            "provenance_refs": _refs(self.provenance_refs),
        }


def _merged_refs(inputs: tuple[UncertaintyCarrier, ...], attribute: str) -> tuple[TypedRef, ...]:
    by_hash: dict[str, TypedRef] = {}
    for item in inputs:
        for reference in getattr(item, attribute):
            by_hash[canonical_sha256(reference.to_dict())] = reference
    return tuple(by_hash[key] for key in sorted(by_hash))


def propagate_uncertainty(
    output_id: str,
    inputs: tuple[UncertaintyCarrier, ...],
    output_ref: TypedRef,
    propagation_rule_ref: TypedRef,
    *,
    sensitivity_ref: TypedRef | None = None,
) -> UncertaintyCarrier:
    if not inputs:
        raise ValueError("uncertainty propagation requires at least one input carrier")
    if not output_id:
        raise ValueError("uncertainty propagation output identity is required")
    kinds = sorted({item.uncertainty_type.value for item in inputs})
    dependence_refs = _merged_refs(inputs, "dependence_refs")
    parameters: dict[str, object] = {
        "source_types": kinds,
        "source_uncertainty_ids": sorted(item.uncertainty_id for item in inputs),
    }
    if not dependence_refs:
        parameters["dependence_status"] = "UNKNOWN"
    return UncertaintyCarrier(
        output_id,
        UncertaintyType.STRUCTURAL if len(kinds) > 1 else inputs[0].uncertainty_type,
        output_ref,
        UncertaintyRepresentation.SET,
        parameters,
        dependence_refs,
        _merged_refs(inputs, "evidence_refs"),
        Reducibility.UNKNOWN,
        propagation_rule_ref,
        sensitivity_ref,
        {"material_sources": sorted(item.uncertainty_id for item in inputs)},
        _merged_refs(inputs, "provenance_refs"),
    )


PATH_CARRIER_TYPES = frozenset(
    {
        "COMMITMENT",
        "INVESTMENT",
        "LEGAL_PRECEDENT",
        "ORGANIZATIONAL_ROUTINE",
        "LEARNING",
        "NETWORK_EFFECT",
        "TRAUMA_MEMORY",
        "TECHNOLOGY",
        "DEMOGRAPHY",
        "EXTENSIBLE",
    }
)


@dataclass(frozen=True)
class PathDependenceCarrier:
    path_dependence_carrier_id: str
    carrier_type: str
    subject_refs: tuple[TypedRef, ...]
    origin_event_or_process_refs: tuple[TypedRef, ...]
    state_ref: TypedRef
    persistence_rule_ref: TypedRef
    decay_rule_ref: TypedRef | None
    reinforcement_rule_ref: TypedRef | None
    disruption_conditions: tuple[Mapping[str, object], ...]
    cross_resolution_preservation_rule_ref: TypedRef
    uncertainty_refs: tuple[TypedRef, ...]
    evidence_refs: tuple[TypedRef, ...]
    claim_effect: Mapping[str, object]

    def __post_init__(self) -> None:
        if not self.path_dependence_carrier_id or self.carrier_type not in PATH_CARRIER_TYPES:
            raise ValueError("invalid path-dependence carrier identity or type")
        if not self.subject_refs or not self.origin_event_or_process_refs:
            raise ValueError("path-dependence carrier requires subject and origin references")
        for values, label in (
            (self.subject_refs, "subject"),
            (self.origin_event_or_process_refs, "origin"),
            (self.uncertainty_refs, "uncertainty"),
            (self.evidence_refs, "evidence"),
        ):
            _unique_refs(values, label)
        conditions = tuple(_freeze_json(condition) for condition in self.disruption_conditions)
        if any(not condition for condition in conditions):
            raise ValueError("disruption conditions cannot be empty objects")
        claim_effect = _freeze_json(self.claim_effect)
        canonical_sha256(conditions)
        canonical_sha256(claim_effect)
        object.__setattr__(self, "disruption_conditions", conditions)
        object.__setattr__(self, "claim_effect", claim_effect)

    def to_dict(self) -> dict[str, object]:
        return {
            "path_dependence_carrier_id": self.path_dependence_carrier_id,
            "carrier_type": self.carrier_type,
            "subject_refs": _refs(self.subject_refs),
            "origin_event_or_process_refs": _refs(self.origin_event_or_process_refs),
            "state_ref": self.state_ref.to_dict(),
            "persistence_rule_ref": self.persistence_rule_ref.to_dict(),
            "decay_rule_ref": self.decay_rule_ref.to_dict() if self.decay_rule_ref else None,
            "reinforcement_rule_ref": self.reinforcement_rule_ref.to_dict() if self.reinforcement_rule_ref else None,
            "disruption_conditions": [_thaw_json(item) for item in self.disruption_conditions],
            "cross_resolution_preservation_rule_ref": self.cross_resolution_preservation_rule_ref.to_dict(),
            "uncertainty_refs": _refs(self.uncertainty_refs),
            "evidence_refs": _refs(self.evidence_refs),
            "claim_effect": _thaw_json(self.claim_effect),
        }


@dataclass(frozen=True)
class PathDependenceRules:
    persistence_rule_ref: TypedRef
    persistence_rate: float
    decay_rule_ref: TypedRef | None
    decay_rate: float
    reinforcement_rule_ref: TypedRef | None
    reinforcement_rate: float
    disruption_threshold: float | None

    def __post_init__(self) -> None:
        numeric = (self.persistence_rate, self.decay_rate, self.reinforcement_rate)
        if any(not math.isfinite(value) for value in numeric):
            raise ValueError("path-dependence rates must be finite")
        if not 0 <= self.persistence_rate <= 1 or not 0 <= self.decay_rate <= 1 or self.reinforcement_rate < 0:
            raise ValueError("invalid path-dependence rates")
        if self.disruption_threshold is not None and (
            not math.isfinite(self.disruption_threshold) or self.disruption_threshold < 0
        ):
            raise ValueError("invalid path-dependence disruption threshold")


@dataclass(frozen=True)
class PathDependenceState:
    state_id: str
    carrier_id: str
    state_ref: TypedRef
    checkpoint_ref: TypedRef
    resolution_profile_ref: TypedRef
    value: float
    disrupted: bool = False

    def __post_init__(self) -> None:
        if not self.state_id or not self.carrier_id or not math.isfinite(self.value) or self.value < 0:
            raise ValueError("invalid path-dependence state")

    def to_dict(self) -> dict[str, object]:
        return {
            "state_id": self.state_id,
            "carrier_id": self.carrier_id,
            "state_ref": self.state_ref.to_dict(),
            "checkpoint_ref": self.checkpoint_ref.to_dict(),
            "resolution_profile_ref": self.resolution_profile_ref.to_dict(),
            "value": self.value,
            "disrupted": self.disrupted,
        }


def advance_path_dependence(
    carrier: PathDependenceCarrier,
    current: PathDependenceState,
    rules: PathDependenceRules,
    *,
    next_state_id: str,
    next_state_ref: TypedRef,
    checkpoint_ref: TypedRef,
    resolution_profile_ref: TypedRef,
    reinforcement: float = 0.0,
    disruption: float = 0.0,
) -> PathDependenceState:
    if current.carrier_id != carrier.path_dependence_carrier_id:
        raise ValueError("path-dependence state belongs to another carrier")
    if rules.persistence_rule_ref != carrier.persistence_rule_ref:
        raise ValueError("persistence rule binding mismatch")
    if rules.decay_rule_ref != carrier.decay_rule_ref or rules.reinforcement_rule_ref != carrier.reinforcement_rule_ref:
        raise ValueError("path-dependence rule binding mismatch")
    if any(not math.isfinite(value) or value < 0 for value in (reinforcement, disruption)):
        raise ValueError("reinforcement and disruption inputs must be finite and nonnegative")
    disrupted = rules.disruption_threshold is not None and disruption >= rules.disruption_threshold
    value = 0.0 if disrupted else max(
        0.0,
        current.value * rules.persistence_rate * (1 - rules.decay_rate)
        + reinforcement * rules.reinforcement_rate,
    )
    return PathDependenceState(
        next_state_id,
        carrier.path_dependence_carrier_id,
        next_state_ref,
        checkpoint_ref,
        resolution_profile_ref,
        value,
        disrupted,
    )
