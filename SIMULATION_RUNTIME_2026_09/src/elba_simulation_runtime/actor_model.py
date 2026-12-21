"""Strict, deterministic SR-2 actor calibration primitives.

The module deliberately contains no runtime I/O and no authority-bearing
objects.  Calibrated actors remain nonofficial model inputs.  An actor state
that contains none of the reserved calibration fields is an SR-0 legacy actor
and is left untouched by this layer.
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from types import MappingProxyType
from typing import Final, Mapping


ACTOR_CALIBRATION_SCHEMA: Final = "ELBA-SR2-CALIBRATED-ACTOR/1"
CALIBRATION_VERSION_FIELD: Final = "calibration_version"
CALIBRATION_VERSION: Final = 1.0
LEGACY_ACTOR_PROFILE: Final = "SR0_LEGACY"
CALIBRATED_ACTOR_PROFILE: Final = "SR2_CALIBRATED_V1"
NONOFFICIAL_LANE: Final = "NONOFFICIAL_DEVELOPMENT"

GOAL_FIELDS: Final = (
    "goal_security",
    "goal_stability",
    "goal_growth",
    "goal_legitimacy",
    "goal_peace",
)
CONSTRAINT_FIELDS: Final = (
    "constraint_authority",
    "constraint_resources",
    "constraint_escalation",
)
POLITICAL_TENDENCY_FIELD: Final = "political_tendency"
DIPLOMATIC_MEMORY_FIELDS: Final = (
    "diplomatic_memory_threat",
    "diplomatic_memory_trust",
)
MILITARY_POSTURE_FIELDS: Final = (
    "military_posture_readiness",
    "military_posture_mobilization",
    "military_posture_threat",
    "military_posture_war_exhaustion",
)
CALIBRATED_NUMERIC_FIELDS: Final = frozenset(
    {
        CALIBRATION_VERSION_FIELD,
        *GOAL_FIELDS,
        *CONSTRAINT_FIELDS,
        POLITICAL_TENDENCY_FIELD,
        *DIPLOMATIC_MEMORY_FIELDS,
        *MILITARY_POSTURE_FIELDS,
    }
)
_RESERVED_PREFIXES: Final = (
    "goal_",
    "constraint_",
    "political_",
    "diplomatic_memory_",
    "military_posture_",
    "calibration_",
)


def _canonical_sha256(value: object) -> str:
    encoded = json.dumps(
        value,
        allow_nan=False,
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _number(value: object, field_name: str, *, lower: float, upper: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{field_name} must be numeric")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{field_name} must be finite")
    if not lower <= result <= upper:
        raise ValueError(f"{field_name} must be in [{lower}, {upper}]")
    return result


def _unit(value: object, field_name: str) -> float:
    return _number(value, field_name, lower=0.0, upper=1.0)


def _required_actor_id(actor_id: object) -> str:
    if not isinstance(actor_id, str) or not actor_id or actor_id != actor_id.strip():
        raise ValueError("actor_id must be a non-empty trimmed string")
    return actor_id


@dataclass(frozen=True, slots=True)
class ActorGoals:
    security: float
    stability: float
    growth: float
    legitimacy: float
    peace: float

    def __post_init__(self) -> None:
        for name in ("security", "stability", "growth", "legitimacy", "peace"):
            object.__setattr__(self, name, _unit(getattr(self, name), f"goals.{name}"))
        if math.fsum(
            (self.security, self.stability, self.growth, self.legitimacy, self.peace)
        ) <= 0.0:
            raise ValueError("at least one actor goal weight must be positive")


@dataclass(frozen=True, slots=True)
class ActorConstraints:
    authority: float
    resources: float
    escalation: float

    def __post_init__(self) -> None:
        for name in ("authority", "resources", "escalation"):
            object.__setattr__(
                self, name, _unit(getattr(self, name), f"constraints.{name}")
            )


@dataclass(frozen=True, slots=True)
class DiplomaticMemory:
    threat: float
    trust: float

    def __post_init__(self) -> None:
        object.__setattr__(self, "threat", _unit(self.threat, "diplomatic_memory.threat"))
        object.__setattr__(self, "trust", _unit(self.trust, "diplomatic_memory.trust"))


@dataclass(frozen=True, slots=True)
class MilitaryPosture:
    readiness: float
    mobilization: float
    threat: float
    war_exhaustion: float

    def __post_init__(self) -> None:
        for name in ("readiness", "mobilization", "threat", "war_exhaustion"):
            object.__setattr__(
                self, name, _unit(getattr(self, name), f"military_posture.{name}")
            )


@dataclass(frozen=True, slots=True)
class CalibratedActorModel:
    """A validated view of the reserved numeric actor calibration fields."""

    actor_id: str
    goals: ActorGoals
    constraints: ActorConstraints
    political_tendency: float
    diplomatic_memory: DiplomaticMemory
    military_posture: MilitaryPosture

    def __post_init__(self) -> None:
        object.__setattr__(self, "actor_id", _required_actor_id(self.actor_id))
        for name, expected in (
            ("goals", ActorGoals),
            ("constraints", ActorConstraints),
            ("diplomatic_memory", DiplomaticMemory),
            ("military_posture", MilitaryPosture),
        ):
            if not isinstance(getattr(self, name), expected):
                raise TypeError(f"{name} must be {expected.__name__}")
        object.__setattr__(
            self,
            "political_tendency",
            _number(
                self.political_tendency,
                POLITICAL_TENDENCY_FIELD,
                lower=-1.0,
                upper=1.0,
            ),
        )

    @property
    def content_sha256(self) -> str:
        return _canonical_sha256(self.to_dict(include_hash=False))

    def to_numeric_fields(self) -> Mapping[str, float]:
        return MappingProxyType(
            {
                CALIBRATION_VERSION_FIELD: CALIBRATION_VERSION,
                "goal_security": self.goals.security,
                "goal_stability": self.goals.stability,
                "goal_growth": self.goals.growth,
                "goal_legitimacy": self.goals.legitimacy,
                "goal_peace": self.goals.peace,
                "constraint_authority": self.constraints.authority,
                "constraint_resources": self.constraints.resources,
                "constraint_escalation": self.constraints.escalation,
                POLITICAL_TENDENCY_FIELD: self.political_tendency,
                "diplomatic_memory_threat": self.diplomatic_memory.threat,
                "diplomatic_memory_trust": self.diplomatic_memory.trust,
                "military_posture_readiness": self.military_posture.readiness,
                "military_posture_mobilization": self.military_posture.mobilization,
                "military_posture_threat": self.military_posture.threat,
                "military_posture_war_exhaustion": self.military_posture.war_exhaustion,
            }
        )

    def to_dict(self, *, include_hash: bool = True) -> dict[str, object]:
        value: dict[str, object] = {
            "schema_version": ACTOR_CALIBRATION_SCHEMA,
            "lane": NONOFFICIAL_LANE,
            "official": False,
            "actor_id": self.actor_id,
            "numeric_fields": dict(self.to_numeric_fields()),
        }
        if include_hash:
            value["content_sha256"] = _canonical_sha256(value)
        return value

    @classmethod
    def from_numeric_state(
        cls, actor_id: str, state: Mapping[str, object]
    ) -> "CalibratedActorModel":
        _required_actor_id(actor_id)
        profile = actor_profile_kind(state)
        if profile != CALIBRATED_ACTOR_PROFILE:
            raise ValueError("SR-0 legacy actor has no SR-2 calibration")
        values = {name: state[name] for name in CALIBRATED_NUMERIC_FIELDS}
        if values[CALIBRATION_VERSION_FIELD] != CALIBRATION_VERSION or type(
            values[CALIBRATION_VERSION_FIELD]
        ) is not float:
            # JSON integers such as ``1`` must not silently select a schema.
            raise ValueError("calibration_version must be the numeric literal 1.0")
        return cls(
            actor_id=actor_id,
            goals=ActorGoals(
                values["goal_security"],
                values["goal_stability"],
                values["goal_growth"],
                values["goal_legitimacy"],
                values["goal_peace"],
            ),
            constraints=ActorConstraints(
                values["constraint_authority"],
                values["constraint_resources"],
                values["constraint_escalation"],
            ),
            political_tendency=values[POLITICAL_TENDENCY_FIELD],
            diplomatic_memory=DiplomaticMemory(
                values["diplomatic_memory_threat"],
                values["diplomatic_memory_trust"],
            ),
            military_posture=MilitaryPosture(
                values["military_posture_readiness"],
                values["military_posture_mobilization"],
                values["military_posture_threat"],
                values["military_posture_war_exhaustion"],
            ),
        )


def actor_profile_kind(state: Mapping[str, object]) -> str:
    """Classify an actor without silently accepting partial SR-2 data."""

    if not isinstance(state, Mapping):
        raise TypeError("actor state must be a mapping")
    keys = tuple(state)
    if any(not isinstance(key, str) or not key for key in keys):
        raise ValueError("actor state keys must be non-empty strings")
    reserved = {key for key in keys if key.startswith(_RESERVED_PREFIXES)}
    if not reserved:
        return LEGACY_ACTOR_PROFILE
    missing = sorted(CALIBRATED_NUMERIC_FIELDS - set(keys))
    unknown = sorted(reserved - CALIBRATED_NUMERIC_FIELDS)
    if missing or unknown:
        details: list[str] = []
        if missing:
            details.append(f"missing {missing}")
        if unknown:
            details.append(f"unknown reserved fields {unknown}")
        raise ValueError("invalid SR-2 actor calibration: " + ", ".join(details))
    for name in CALIBRATED_NUMERIC_FIELDS:
        value = state[name]
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise TypeError(f"actor calibration field {name} must be numeric")
        if not math.isfinite(float(value)):
            raise ValueError(f"actor calibration field {name} must be finite")
    return CALIBRATED_ACTOR_PROFILE


def calibrated_actor_or_none(
    actor_id: str, state: Mapping[str, object]
) -> CalibratedActorModel | None:
    """Return a calibrated view, or ``None`` for an unambiguously legacy actor."""

    profile = actor_profile_kind(state)
    if profile == LEGACY_ACTOR_PROFILE:
        return None
    return CalibratedActorModel.from_numeric_state(actor_id, state)


def deterministic_decision_utilities(
    actor: CalibratedActorModel, world_tension: float
) -> Mapping[str, float]:
    """Score ``hold`` and ``respond`` with no stochastic draw.

    Every required calibration dimension has a non-zero coefficient.  The
    values are model utilities, not observations or historical assertions.
    """

    if not isinstance(actor, CalibratedActorModel):
        raise TypeError("actor must be a CalibratedActorModel")
    tension = _unit(world_tension, "world_tension")
    goals = actor.goals
    constraints = actor.constraints
    memory = actor.diplomatic_memory
    posture = actor.military_posture
    respond = math.fsum(
        (
            0.10,
            0.20 * tension,
            0.30 * goals.security,
            0.04 * goals.stability,
            -0.03 * goals.growth,
            0.02 * goals.legitimacy,
            -0.25 * goals.peace,
            0.15 * constraints.authority,
            0.13 * constraints.resources,
            -0.22 * constraints.escalation,
            0.08 * actor.political_tendency,
            0.18 * memory.threat,
            -0.12 * memory.trust,
            0.15 * posture.readiness,
            0.10 * posture.mobilization,
            0.14 * posture.threat,
            -0.16 * posture.war_exhaustion,
        )
    )
    hold = math.fsum(
        (
            0.10,
            0.20 * (1.0 - tension),
            -0.08 * goals.security,
            0.16 * goals.stability,
            0.13 * goals.growth,
            0.12 * goals.legitimacy,
            0.25 * goals.peace,
            0.04 * constraints.authority,
            0.06 * constraints.resources,
            0.18 * constraints.escalation,
            -0.06 * actor.political_tendency,
            -0.10 * memory.threat,
            0.16 * memory.trust,
            0.04 * posture.readiness,
            -0.08 * posture.mobilization,
            -0.11 * posture.threat,
            0.14 * posture.war_exhaustion,
        )
    )
    return MappingProxyType({"hold": hold, "respond": respond})


def select_deterministic_action(scores: Mapping[str, float]) -> str:
    """Select maximum utility with a stable lexical tie-break."""

    if not isinstance(scores, Mapping) or not scores:
        raise ValueError("decision scores must be a non-empty mapping")
    checked: dict[str, float] = {}
    for action_id, score in scores.items():
        if not isinstance(action_id, str) or not action_id:
            raise ValueError("action IDs must be non-empty strings")
        checked[action_id] = _number(
            score, f"decision score {action_id}", lower=-math.inf, upper=math.inf
        )
    return min(checked, key=lambda action_id: (-checked[action_id], action_id))


def deterministic_actor_update(
    actor: CalibratedActorModel,
    *,
    selected_action: str,
    world_tension: float,
) -> Mapping[str, float]:
    """Return the next exact calibration field set at a safe tick boundary."""

    if not isinstance(actor, CalibratedActorModel):
        raise TypeError("actor must be a CalibratedActorModel")
    if selected_action not in {"hold", "respond"}:
        raise ValueError("selected_action must be 'hold' or 'respond'")
    tension = _unit(world_tension, "world_tension")
    current = dict(actor.to_numeric_fields())
    posture = actor.military_posture
    memory = actor.diplomatic_memory
    constraints = actor.constraints

    if selected_action == "respond":
        current["military_posture_readiness"] = min(
            1.0,
            posture.readiness
            + 0.025 * constraints.authority * (1.0 - posture.war_exhaustion),
        )
        current["military_posture_mobilization"] = min(
            1.0, posture.mobilization + 0.03 * constraints.resources
        )
        current["diplomatic_memory_trust"] = max(
            0.0, memory.trust - 0.02 * (tension + constraints.escalation) / 2.0
        )
        current["military_posture_war_exhaustion"] = min(
            1.0, posture.war_exhaustion + 0.01 * posture.mobilization
        )
    else:
        current["military_posture_readiness"] = max(
            0.0, posture.readiness - 0.01 * (1.0 + posture.war_exhaustion)
        )
        current["military_posture_mobilization"] = max(
            0.0, posture.mobilization - 0.015 * (1.0 + constraints.escalation)
        )
        current["diplomatic_memory_trust"] = min(
            1.0,
            memory.trust
            + 0.01
            * (actor.goals.peace + actor.goals.stability)
            * (1.0 - tension),
        )
        current["military_posture_war_exhaustion"] = max(
            0.0, posture.war_exhaustion - 0.0125
        )

    current["diplomatic_memory_threat"] = 0.85 * memory.threat + 0.15 * tension
    current["military_posture_threat"] = 0.80 * posture.threat + 0.20 * tension
    # Reparse before returning so update arithmetic cannot bypass the contract.
    updated = CalibratedActorModel.from_numeric_state(actor.actor_id, current)
    return updated.to_numeric_fields()
