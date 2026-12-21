"""Content-bound SR-3 decision/effect/event evolution records.

These records are deterministic, deeply immutable projections.  They carry no
Actual, Canon, qualification, or publication authority and always serialize
as nonofficial development artifacts.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass, field
from datetime import date
from types import MappingProxyType
from typing import Any, Final, Mapping


NONOFFICIAL_LANE: Final = "NONOFFICIAL_DEVELOPMENT"
DECISION_SCHEMA: Final = "ELBA-SR3-ACTOR-DECISION/1"
EFFECT_SCHEMA: Final = "ELBA-SR3-EFFECT-PROPOSAL/1"
EVENT_SCHEMA: Final = "ELBA-SR3-CAUSAL-EVENT/1"
EVOLUTION_FRAME_SCHEMA: Final = "ELBA-SR3-EVOLUTION-FRAME/1"
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_REFERENCE_KINDS: Final = frozenset(
    {"actor-decision", "effect-proposal", "causal-event"}
)
_EFFECT_SOURCE_KINDS: Final = frozenset({"ACTOR_DECISION", "SYSTEM_COMPONENT"})


def _canonical_sha256(value: object) -> str:
    encoded = json.dumps(
        value,
        allow_nan=False,
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _exact(value: Mapping[str, Any], expected: frozenset[str], label: str) -> None:
    if not isinstance(value, Mapping):
        raise TypeError(f"{label} must be a mapping")
    if any(not isinstance(key, str) for key in value):
        raise TypeError(f"{label} keys must be strings")
    actual = frozenset(value)
    missing = sorted(expected - actual)
    unknown = sorted(actual - expected)
    if missing or unknown:
        details: list[str] = []
        if missing:
            details.append(f"missing {missing}")
        if unknown:
            details.append(f"unknown {unknown}")
        raise ValueError(f"{label} has invalid fields: {', '.join(details)}")


def _text(value: object, label: str) -> str:
    if not isinstance(value, str) or not value or value != value.strip():
        raise ValueError(f"{label} must be a non-empty trimmed string")
    return value


def _digest(value: object, label: str) -> str:
    if not isinstance(value, str) or _SHA256.fullmatch(value) is None:
        raise ValueError(f"{label} must be a lowercase SHA-256")
    return value


def _iso_date(value: object, label: str) -> str:
    if not isinstance(value, str):
        raise TypeError(f"{label} must be an ISO date string")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as error:
        raise ValueError(f"{label} must use YYYY-MM-DD") from error
    if parsed.isoformat() != value:
        raise ValueError(f"{label} must use YYYY-MM-DD")
    return value


def _finite_number(value: object, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{label} must be numeric")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{label} must be finite")
    return result


def _freeze_json(value: object, label: str) -> object:
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"{label} contains a non-finite number")
        return value
    if isinstance(value, Mapping):
        frozen: dict[str, object] = {}
        for key, item in value.items():
            if not isinstance(key, str) or not key:
                raise ValueError(f"{label} object keys must be non-empty strings")
            frozen[key] = _freeze_json(item, f"{label}.{key}")
        return MappingProxyType(frozen)
    if isinstance(value, (list, tuple)):
        return tuple(
            _freeze_json(item, f"{label}[{index}]")
            for index, item in enumerate(value)
        )
    raise TypeError(f"{label} contains a non-JSON value")


def _thaw_json(value: object) -> object:
    if isinstance(value, Mapping):
        return {key: _thaw_json(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [_thaw_json(item) for item in value]
    return value


def _verify_fixed_policy(value: Mapping[str, Any], schema: str, label: str) -> None:
    if value["schema_version"] != schema:
        raise ValueError(f"unsupported {label} schema")
    if value["lane"] != NONOFFICIAL_LANE:
        raise ValueError(f"{label} must remain in the nonofficial development lane")
    if value["official"] is not False:
        raise ValueError(f"{label} must explicitly set official=false")


@dataclass(frozen=True, slots=True)
class EvolutionReference:
    kind: str
    object_id: str
    content_sha256: str

    def __post_init__(self) -> None:
        if self.kind not in _REFERENCE_KINDS:
            raise ValueError(f"unsupported evolution reference kind: {self.kind!r}")
        object.__setattr__(self, "object_id", _text(self.object_id, "reference object_id"))
        object.__setattr__(
            self,
            "content_sha256",
            _digest(self.content_sha256, "reference content_sha256"),
        )

    def to_dict(self) -> dict[str, str]:
        return {
            "kind": self.kind,
            "object_id": self.object_id,
            "content_sha256": self.content_sha256,
        }

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "EvolutionReference":
        _exact(
            value,
            frozenset({"kind", "object_id", "content_sha256"}),
            "evolution reference",
        )
        return cls(value["kind"], value["object_id"], value["content_sha256"])


@dataclass(frozen=True, slots=True)
class DecisionRecord:
    decision_id: str
    actor_id: str
    historical_date: str
    knowledge_cutoff: str
    selected_action: str
    scores: Mapping[str, float]
    calibration_sha256: str
    lane: str = field(default=NONOFFICIAL_LANE, init=False)
    official: bool = field(default=False, init=False)

    def __post_init__(self) -> None:
        for name in ("decision_id", "actor_id", "selected_action"):
            object.__setattr__(self, name, _text(getattr(self, name), name))
        object.__setattr__(
            self, "historical_date", _iso_date(self.historical_date, "historical_date")
        )
        object.__setattr__(
            self, "knowledge_cutoff", _iso_date(self.knowledge_cutoff, "knowledge_cutoff")
        )
        if self.knowledge_cutoff > self.historical_date:
            raise ValueError("knowledge_cutoff cannot be later than the decision date")
        if not isinstance(self.scores, Mapping) or not self.scores:
            raise ValueError("decision scores must be a non-empty mapping")
        scores: dict[str, float] = {}
        for action_id, score in self.scores.items():
            action = _text(action_id, "decision score action_id")
            if action in scores:
                raise ValueError("decision score action IDs must be unique")
            scores[action] = _finite_number(score, f"decision score {action}")
        if self.selected_action not in scores:
            raise ValueError("selected_action must be present in decision scores")
        expected = min(scores, key=lambda action_id: (-scores[action_id], action_id))
        if self.selected_action != expected:
            raise ValueError("selected_action differs from deterministic score ordering")
        object.__setattr__(self, "scores", MappingProxyType(dict(sorted(scores.items()))))
        object.__setattr__(
            self,
            "calibration_sha256",
            _digest(self.calibration_sha256, "calibration_sha256"),
        )

    @property
    def content_sha256(self) -> str:
        return _canonical_sha256(self.to_dict(include_hash=False))

    @property
    def reference(self) -> EvolutionReference:
        return EvolutionReference("actor-decision", self.decision_id, self.content_sha256)

    def to_dict(self, *, include_hash: bool = True) -> dict[str, object]:
        value: dict[str, object] = {
            "schema_version": DECISION_SCHEMA,
            "lane": self.lane,
            "official": self.official,
            "decision_id": self.decision_id,
            "actor_id": self.actor_id,
            "historical_date": self.historical_date,
            "knowledge_cutoff": self.knowledge_cutoff,
            "selected_action": self.selected_action,
            "scores": dict(self.scores),
            "calibration_sha256": self.calibration_sha256,
        }
        if include_hash:
            value["content_sha256"] = _canonical_sha256(value)
        return value

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "DecisionRecord":
        expected = frozenset(
            {
                "schema_version",
                "lane",
                "official",
                "decision_id",
                "actor_id",
                "historical_date",
                "knowledge_cutoff",
                "selected_action",
                "scores",
                "calibration_sha256",
                "content_sha256",
            }
        )
        _exact(value, expected, "decision record")
        _verify_fixed_policy(value, DECISION_SCHEMA, "decision record")
        recorded = _digest(value["content_sha256"], "decision content_sha256")
        body = {key: item for key, item in value.items() if key != "content_sha256"}
        if _canonical_sha256(body) != recorded:
            raise ValueError("decision record content hash mismatch")
        record = cls(
            decision_id=value["decision_id"],
            actor_id=value["actor_id"],
            historical_date=value["historical_date"],
            knowledge_cutoff=value["knowledge_cutoff"],
            selected_action=value["selected_action"],
            scores=value["scores"],
            calibration_sha256=value["calibration_sha256"],
        )
        if record.content_sha256 != recorded:
            raise ValueError("decision record did not round-trip canonically")
        return record


@dataclass(frozen=True, slots=True)
class EffectProposalRecord:
    effect_id: str
    component_id: str
    effective_date: str
    scheduler_phase: int
    dependency_layer: int
    selector: str
    operation: str
    value: float | None
    source_id: str
    source_kind: str
    source_decision_ref: EvolutionReference | None = None
    lane: str = field(default=NONOFFICIAL_LANE, init=False)
    official: bool = field(default=False, init=False)

    def __post_init__(self) -> None:
        for name in ("effect_id", "component_id", "selector", "source_id"):
            object.__setattr__(self, name, _text(getattr(self, name), name))
        object.__setattr__(
            self, "effective_date", _iso_date(self.effective_date, "effective_date")
        )
        for name in ("scheduler_phase", "dependency_layer"):
            value = getattr(self, name)
            if type(value) is not int or value < 0:
                raise ValueError(f"{name} must be a non-negative integer")
        if self.operation not in {"SET", "ADD", "DELETE"}:
            raise ValueError("unsupported effect operation")
        if self.operation == "DELETE":
            if self.value is not None:
                raise ValueError("DELETE effect value must be null")
        else:
            object.__setattr__(self, "value", _finite_number(self.value, "effect value"))
        if self.source_kind not in _EFFECT_SOURCE_KINDS:
            raise ValueError("unsupported effect source_kind")
        if self.source_kind == "ACTOR_DECISION":
            if not isinstance(self.source_decision_ref, EvolutionReference):
                raise TypeError(
                    "ACTOR_DECISION effects require a source_decision_ref"
                )
            if self.source_decision_ref.kind != "actor-decision":
                raise ValueError("effect source must reference an actor decision")
            if self.source_id != self.source_decision_ref.object_id:
                raise ValueError("effect source_id differs from its actor decision")
        elif self.source_decision_ref is not None:
            raise ValueError(
                "SYSTEM_COMPONENT effects cannot claim an actor decision reference"
            )

    @property
    def content_sha256(self) -> str:
        return _canonical_sha256(self.to_dict(include_hash=False))

    @property
    def reference(self) -> EvolutionReference:
        return EvolutionReference("effect-proposal", self.effect_id, self.content_sha256)

    @property
    def commit_key(self) -> tuple[object, ...]:
        return (
            self.effective_date,
            self.scheduler_phase,
            self.dependency_layer,
            self.component_id,
            self.effect_id,
        )

    def to_dict(self, *, include_hash: bool = True) -> dict[str, object]:
        value: dict[str, object] = {
            "schema_version": EFFECT_SCHEMA,
            "lane": self.lane,
            "official": self.official,
            "effect_id": self.effect_id,
            "component_id": self.component_id,
            "effective_date": self.effective_date,
            "scheduler_phase": self.scheduler_phase,
            "dependency_layer": self.dependency_layer,
            "selector": self.selector,
            "operation": self.operation,
            "value": self.value,
            "source_id": self.source_id,
            "source_kind": self.source_kind,
            "source_decision_ref": (
                self.source_decision_ref.to_dict()
                if self.source_decision_ref is not None
                else None
            ),
        }
        if include_hash:
            value["content_sha256"] = _canonical_sha256(value)
        return value

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "EffectProposalRecord":
        expected = frozenset(
            {
                "schema_version",
                "lane",
                "official",
                "effect_id",
                "component_id",
                "effective_date",
                "scheduler_phase",
                "dependency_layer",
                "selector",
                "operation",
                "value",
                "source_id",
                "source_kind",
                "source_decision_ref",
                "content_sha256",
            }
        )
        _exact(value, expected, "effect proposal record")
        _verify_fixed_policy(value, EFFECT_SCHEMA, "effect proposal record")
        recorded = _digest(value["content_sha256"], "effect content_sha256")
        body = {key: item for key, item in value.items() if key != "content_sha256"}
        if _canonical_sha256(body) != recorded:
            raise ValueError("effect proposal content hash mismatch")
        record = cls(
            effect_id=value["effect_id"],
            component_id=value["component_id"],
            effective_date=value["effective_date"],
            scheduler_phase=value["scheduler_phase"],
            dependency_layer=value["dependency_layer"],
            selector=value["selector"],
            operation=value["operation"],
            value=value["value"],
            source_id=value["source_id"],
            source_kind=value["source_kind"],
            source_decision_ref=(
                EvolutionReference.from_dict(value["source_decision_ref"])
                if value["source_decision_ref"] is not None
                else None
            ),
        )
        if record.content_sha256 != recorded:
            raise ValueError("effect proposal did not round-trip canonically")
        return record


@dataclass(frozen=True, slots=True)
class EventRecord:
    event_id: str
    event_type: str
    historical_date: str
    participant_ids: tuple[str, ...]
    decision_refs: tuple[EvolutionReference, ...]
    effect_refs: tuple[EvolutionReference, ...]
    metadata: Mapping[str, object] = field(default_factory=dict)
    lane: str = field(default=NONOFFICIAL_LANE, init=False)
    official: bool = field(default=False, init=False)

    def __post_init__(self) -> None:
        for name in ("event_id", "event_type"):
            object.__setattr__(self, name, _text(getattr(self, name), name))
        object.__setattr__(
            self, "historical_date", _iso_date(self.historical_date, "historical_date")
        )
        participants = tuple(_text(item, "participant_id") for item in self.participant_ids)
        if not participants or len(participants) != len(set(participants)):
            raise ValueError("participant_ids must be non-empty and unique")
        object.__setattr__(self, "participant_ids", tuple(sorted(participants)))
        decision_refs = self._refs(
            self.decision_refs,
            "actor-decision",
            "event decision_refs",
            allow_empty=True,
        )
        effect_refs = self._refs(
            self.effect_refs, "effect-proposal", "event effect_refs"
        )
        object.__setattr__(self, "decision_refs", decision_refs)
        object.__setattr__(self, "effect_refs", effect_refs)
        if not isinstance(self.metadata, Mapping):
            raise TypeError("event metadata must be a mapping")
        object.__setattr__(self, "metadata", _freeze_json(self.metadata, "event metadata"))

    @staticmethod
    def _refs(
        values: tuple[EvolutionReference, ...],
        expected_kind: str,
        label: str,
        *,
        allow_empty: bool = False,
    ) -> tuple[EvolutionReference, ...]:
        refs = tuple(values)
        if (not refs and not allow_empty) or any(
            not isinstance(item, EvolutionReference) for item in refs
        ):
            raise ValueError(f"{label} must contain references")
        if any(item.kind != expected_kind for item in refs):
            raise ValueError(f"{label} contains the wrong reference kind")
        keys = tuple((item.object_id, item.content_sha256) for item in refs)
        if len(keys) != len(set(keys)):
            raise ValueError(f"{label} contains duplicate references")
        return tuple(sorted(refs, key=lambda item: (item.object_id, item.content_sha256)))

    @property
    def content_sha256(self) -> str:
        return _canonical_sha256(self.to_dict(include_hash=False))

    @property
    def reference(self) -> EvolutionReference:
        return EvolutionReference("causal-event", self.event_id, self.content_sha256)

    def to_dict(self, *, include_hash: bool = True) -> dict[str, object]:
        value: dict[str, object] = {
            "schema_version": EVENT_SCHEMA,
            "lane": self.lane,
            "official": self.official,
            "event_id": self.event_id,
            "event_type": self.event_type,
            "historical_date": self.historical_date,
            "participant_ids": list(self.participant_ids),
            "decision_refs": [item.to_dict() for item in self.decision_refs],
            "effect_refs": [item.to_dict() for item in self.effect_refs],
            "metadata": _thaw_json(self.metadata),
        }
        if include_hash:
            value["content_sha256"] = _canonical_sha256(value)
        return value

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "EventRecord":
        expected = frozenset(
            {
                "schema_version",
                "lane",
                "official",
                "event_id",
                "event_type",
                "historical_date",
                "participant_ids",
                "decision_refs",
                "effect_refs",
                "metadata",
                "content_sha256",
            }
        )
        _exact(value, expected, "event record")
        _verify_fixed_policy(value, EVENT_SCHEMA, "event record")
        recorded = _digest(value["content_sha256"], "event content_sha256")
        body = {key: item for key, item in value.items() if key != "content_sha256"}
        if _canonical_sha256(body) != recorded:
            raise ValueError("event record content hash mismatch")
        for name in ("participant_ids", "decision_refs", "effect_refs"):
            if not isinstance(value[name], list):
                raise TypeError(f"event {name} must be an array")
        record = cls(
            event_id=value["event_id"],
            event_type=value["event_type"],
            historical_date=value["historical_date"],
            participant_ids=tuple(value["participant_ids"]),
            decision_refs=tuple(
                EvolutionReference.from_dict(item) for item in value["decision_refs"]
            ),
            effect_refs=tuple(
                EvolutionReference.from_dict(item) for item in value["effect_refs"]
            ),
            metadata=value["metadata"],
        )
        if record.content_sha256 != recorded:
            raise ValueError("event record did not round-trip canonically")
        return record


@dataclass(frozen=True, slots=True)
class EvolutionFrame:
    """One content-bound ``State -> Decision -> Effect -> Event -> State`` step."""

    tick_index: int
    historical_date: str
    parent_state_sha256: str
    resulting_state_sha256: str
    decisions: tuple[DecisionRecord, ...]
    effect_proposals: tuple[EffectProposalRecord, ...]
    events: tuple[EventRecord, ...]
    lane: str = field(default=NONOFFICIAL_LANE, init=False)
    official: bool = field(default=False, init=False)

    def __post_init__(self) -> None:
        if type(self.tick_index) is not int or self.tick_index < 0:
            raise ValueError("tick_index must be a non-negative integer")
        object.__setattr__(
            self, "historical_date", _iso_date(self.historical_date, "historical_date")
        )
        for name in ("parent_state_sha256", "resulting_state_sha256"):
            object.__setattr__(self, name, _digest(getattr(self, name), name))

        decisions = tuple(self.decisions)
        effects = tuple(self.effect_proposals)
        events = tuple(self.events)
        if not decisions or any(not isinstance(item, DecisionRecord) for item in decisions):
            raise ValueError("evolution frame requires decision records")
        if not effects or any(not isinstance(item, EffectProposalRecord) for item in effects):
            raise ValueError("evolution frame requires effect proposal records")
        if not events or any(not isinstance(item, EventRecord) for item in events):
            raise ValueError("evolution frame requires event records")

        self._unique_ids(decisions, "decision_id", "decision")
        self._unique_ids(effects, "effect_id", "effect")
        self._unique_ids(events, "event_id", "event")
        for item in (*decisions, *effects, *events):
            item_date = (
                item.effective_date
                if isinstance(item, EffectProposalRecord)
                else item.historical_date
            )
            if item_date != self.historical_date:
                raise ValueError("evolution record date differs from its frame")

        decisions = tuple(sorted(decisions, key=lambda item: (item.actor_id, item.decision_id)))
        effects = tuple(sorted(effects, key=lambda item: item.commit_key))
        events = tuple(sorted(events, key=lambda item: (item.event_type, item.event_id)))
        decision_refs = {
            (item.reference.object_id, item.reference.content_sha256): item
            for item in decisions
        }
        effect_refs = {
            (item.reference.object_id, item.reference.content_sha256): item
            for item in effects
        }
        sourced_decisions = {
            (
                item.source_decision_ref.object_id,
                item.source_decision_ref.content_sha256,
            )
            for item in effects
            if item.source_kind == "ACTOR_DECISION"
            and item.source_decision_ref is not None
        }
        if sourced_decisions != set(decision_refs):
            raise ValueError("effects do not bind every exact actor decision")

        observed_decisions: set[tuple[str, str]] = set()
        observed_effects: set[tuple[str, str]] = set()
        for event in events:
            for reference in event.decision_refs:
                key = (reference.object_id, reference.content_sha256)
                if key not in decision_refs:
                    raise ValueError("event references an unknown or altered decision")
                observed_decisions.add(key)
            for reference in event.effect_refs:
                key = (reference.object_id, reference.content_sha256)
                if key not in effect_refs:
                    raise ValueError("event references an unknown or altered effect")
                observed_effects.add(key)
        if observed_decisions != set(decision_refs) or observed_effects != set(effect_refs):
            raise ValueError("events do not bind every exact decision and effect")

        object.__setattr__(self, "decisions", decisions)
        object.__setattr__(self, "effect_proposals", effects)
        object.__setattr__(self, "events", events)

    @staticmethod
    def _unique_ids(items: tuple[object, ...], name: str, label: str) -> None:
        values = tuple(getattr(item, name) for item in items)
        if len(values) != len(set(values)):
            raise ValueError(f"evolution frame contains duplicate {label} IDs")

    @property
    def content_sha256(self) -> str:
        return _canonical_sha256(self.to_dict(include_hash=False))

    def to_dict(self, *, include_hash: bool = True) -> dict[str, object]:
        value: dict[str, object] = {
            "schema_version": EVOLUTION_FRAME_SCHEMA,
            "lane": self.lane,
            "official": self.official,
            "tick_index": self.tick_index,
            "historical_date": self.historical_date,
            "parent_state_sha256": self.parent_state_sha256,
            "resulting_state_sha256": self.resulting_state_sha256,
            "decisions": [item.to_dict() for item in self.decisions],
            "effect_proposals": [item.to_dict() for item in self.effect_proposals],
            "events": [item.to_dict() for item in self.events],
        }
        if include_hash:
            value["content_sha256"] = _canonical_sha256(value)
        return value

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "EvolutionFrame":
        expected = frozenset(
            {
                "schema_version",
                "lane",
                "official",
                "tick_index",
                "historical_date",
                "parent_state_sha256",
                "resulting_state_sha256",
                "decisions",
                "effect_proposals",
                "events",
                "content_sha256",
            }
        )
        _exact(value, expected, "evolution frame")
        _verify_fixed_policy(value, EVOLUTION_FRAME_SCHEMA, "evolution frame")
        recorded = _digest(value["content_sha256"], "evolution frame content_sha256")
        body = {key: item for key, item in value.items() if key != "content_sha256"}
        if _canonical_sha256(body) != recorded:
            raise ValueError("evolution frame content hash mismatch")
        for name in ("decisions", "effect_proposals", "events"):
            if not isinstance(value[name], list):
                raise TypeError(f"evolution frame {name} must be an array")
        frame = cls(
            tick_index=value["tick_index"],
            historical_date=value["historical_date"],
            parent_state_sha256=value["parent_state_sha256"],
            resulting_state_sha256=value["resulting_state_sha256"],
            decisions=tuple(DecisionRecord.from_dict(item) for item in value["decisions"]),
            effect_proposals=tuple(
                EffectProposalRecord.from_dict(item) for item in value["effect_proposals"]
            ),
            events=tuple(EventRecord.from_dict(item) for item in value["events"]),
        )
        if frame.content_sha256 != recorded:
            raise ValueError("evolution frame did not round-trip canonically")
        return frame
