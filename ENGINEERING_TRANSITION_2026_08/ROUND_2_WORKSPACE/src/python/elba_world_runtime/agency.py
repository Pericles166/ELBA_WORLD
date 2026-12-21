"""Time-bounded agency, perception, strategic adaptation, and decision traces."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from types import MappingProxyType
from typing import Mapping

from .identity import HistoricalInstant, TypedRef
from .memory import MemoryState
from .state import ValidInterval


class TruthAccessDenied(PermissionError):
    code = "EW-OBS-403-TRUTH_ACCESS_DENIED"


@dataclass(frozen=True)
class Belief:
    predicate: str
    value: object
    confidence: float
    knowledge_cutoff: HistoricalInstant
    observation_refs: tuple[TypedRef, ...] = ()

    def __post_init__(self) -> None:
        if not 0 <= self.confidence <= 1:
            raise ValueError("belief confidence must be in [0,1]")


@dataclass(frozen=True)
class BeliefState:
    belief_state_id: str
    revision: int
    beliefs: Mapping[str, Belief]

    def __post_init__(self):
        object.__setattr__(self, "beliefs", MappingProxyType(dict(self.beliefs)))

    def revise(self, belief: Belief) -> "BeliefState":
        values = dict(self.beliefs); values[belief.predicate] = belief
        return BeliefState(self.belief_state_id, self.revision + 1, values)


@dataclass(frozen=True)
class ActorProjection:
    entity_id: str
    belief_state: BeliefState
    memory_state: MemoryState
    relationship_values: Mapping[str, object]
    observation_refs: tuple[TypedRef, ...]
    information_cutoff: HistoricalInstant

    def __post_init__(self) -> None:
        object.__setattr__(self, "relationship_values", MappingProxyType(dict(self.relationship_values)))

    @property
    def world_truth(self):
        raise TruthAccessDenied(TruthAccessDenied.code)


@dataclass(frozen=True)
class AgencyEpisode:
    agency_episode_id: str
    entity_id: str
    representation_id: str
    valid_interval: ValidInterval
    authority_scope: frozenset[str]
    decision_capacity: Mapping[str, object]
    belief_state: BeliefState
    memory_state: MemoryState
    relationship_values: Mapping[str, object]
    action_repertoire: tuple[str, ...]
    decision_policy_id: str
    office_or_mandate_id: str | None = None
    active: bool = True
    uncertainty_refs: tuple[TypedRef, ...] = ()
    provenance_refs: tuple[TypedRef, ...] = ()
    evidence_ceiling_refs: tuple[TypedRef, ...] = ()
    strategic_culture: Mapping[str, object] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.entity_id or not self.representation_id:
            raise ValueError("agency episode requires entity and representation identities")
        if not self.action_repertoire and self.active:
            # An active entity may still have no agency, but that state is
            # represented by the absence of an active AgencyEpisode.
            if self.decision_capacity:
                raise ValueError("active decision capacity requires an action repertoire")
        if self.memory_state.entity_id != self.entity_id:
            raise ValueError("agency memory state belongs to a different entity")
        object.__setattr__(self, "decision_capacity", MappingProxyType(dict(self.decision_capacity)))
        object.__setattr__(self, "relationship_values", MappingProxyType(dict(self.relationship_values)))
        object.__setattr__(self, "strategic_culture", MappingProxyType(dict(self.strategic_culture)))

    def projection(self, cutoff: HistoricalInstant) -> ActorProjection:
        beliefs = {key: value for key, value in self.belief_state.beliefs.items() if value.knowledge_cutoff <= cutoff}
        refs = tuple(ref for belief in beliefs.values() for ref in belief.observation_refs)
        memory_items = tuple(
            item
            for item in self.memory_state.items
            if item.learned_at <= cutoff and item.available(cutoff)
        )
        memory = MemoryState(
            self.memory_state.memory_state_id,
            self.memory_state.entity_id,
            self.memory_state.revision,
            memory_items,
        )
        return ActorProjection(self.entity_id, BeliefState(self.belief_state.belief_state_id, self.belief_state.revision, beliefs), memory, self.relationship_values, refs, cutoff)


@dataclass(frozen=True)
class DecisionOption:
    action_id: str
    base_utility: float
    required_capabilities: frozenset[str] = frozenset()
    belief_weights: Mapping[str, float] = None
    memory_subject_weights: Mapping[str, float] = None


@dataclass(frozen=True)
class DecisionTrace:
    decision_id: str
    agency_episode_id: str
    decision_time: HistoricalInstant
    knowledge_cutoff: HistoricalInstant
    observation_refs: tuple[TypedRef, ...]
    memory_input_ids: tuple[str, ...]
    perceived_option_ids: tuple[str, ...]
    selected_action_id: str
    score_by_action: Mapping[str, float]
    authorization_ref: TypedRef


class DecisionEngine:
    def decide(self, *, decision_id: str, episode: AgencyEpisode, at: HistoricalInstant, cutoff: HistoricalInstant, options: tuple[DecisionOption, ...], authorization_ref: TypedRef) -> DecisionTrace:
        if not episode.active or not episode.valid_interval.contains(at):
            raise ValueError("agency episode is not active")
        if cutoff > at:
            raise TruthAccessDenied("information cutoff cannot be later than decision time")
        if len({option.action_id for option in options}) != len(options):
            raise ValueError("decision option IDs must be unique")
        projection = episode.projection(cutoff)
        scores, used_memory = {}, set()
        for option in options:
            if option.action_id not in episode.action_repertoire:
                continue
            if not option.required_capabilities <= episode.authority_scope:
                continue
            score = option.base_utility
            for predicate, weight in (option.belief_weights or {}).items():
                belief = projection.belief_state.beliefs.get(predicate)
                if belief and isinstance(belief.value, (int, float)):
                    score += float(belief.value) * belief.confidence * weight
            for subject, weight in (option.memory_subject_weights or {}).items():
                memories = projection.memory_state.recall(subject, cutoff)
                for memory in memories:
                    if isinstance(memory.value, (int, float)):
                        score += float(memory.value) * memory.confidence * weight
                        used_memory.add(memory.memory_item_id)
            scores[option.action_id] = score
        if not scores:
            raise ValueError("no authorized perceived option")
        selected = min(scores, key=lambda action: (-scores[action], action))
        return DecisionTrace(decision_id, episode.agency_episode_id, at, cutoff, projection.observation_refs, tuple(sorted(used_memory)), tuple(sorted(scores)), selected, MappingProxyType(scores), authorization_ref)


def office_succession(episodes: Mapping[str, AgencyEpisode], *, office_id: str, predecessor_episode_id: str, successor: AgencyEpisode, at: HistoricalInstant) -> dict[str, AgencyEpisode]:
    values = dict(episodes)
    predecessor = values.get(predecessor_episode_id)
    if predecessor is None or predecessor.office_or_mandate_id != office_id:
        raise ValueError("holder/decision-actor mismatch")
    if successor.office_or_mandate_id != office_id or successor.valid_interval.start != at:
        raise ValueError("successor episode is not atomically bound to office")
    if successor.agency_episode_id in values:
        raise ValueError("successor agency episode already exists")
    values[predecessor_episode_id] = replace(predecessor, valid_interval=ValidInterval(predecessor.valid_interval.start, at), active=False)
    values[successor.agency_episode_id] = successor
    return values
