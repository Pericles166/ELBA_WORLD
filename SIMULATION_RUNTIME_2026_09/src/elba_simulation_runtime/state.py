"""Deterministic simulation state persisted at every safe checkpoint."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from datetime import date
import math
import re
from types import MappingProxyType
from typing import Any, Mapping


ZERO_SHA256 = "0" * 64


@dataclass(frozen=True, slots=True)
class SimulationState:
    run_id: str
    scenario_name: str
    scenario_sha256: str
    baseline_revision: str
    baseline_source_sha256: str
    start_date: str
    end_date: str
    resolution: str
    tick: int
    total_ticks: int
    current_date: str
    world: Mapping[str, float]
    actors: Mapping[str, Mapping[str, float]]
    event_count: int
    event_chain_head: str
    random_state: Mapping[str, object]
    warnings: tuple[str, ...]
    scheduler_manifest_sha256: str = ZERO_SHA256
    transaction_candidate_sha256: str = ZERO_SHA256
    transaction_checkpoint_sha256: str = ZERO_SHA256

    def __post_init__(self) -> None:
        for name in (
            "run_id",
            "scenario_name",
            "baseline_revision",
            "start_date",
            "end_date",
            "current_date",
            "resolution",
        ):
            if not isinstance(getattr(self, name), str) or not getattr(self, name):
                raise ValueError(f"{name} must be a non-empty string")
        if type(self.tick) is not int or type(self.total_ticks) is not int:
            raise TypeError("simulation tick fields must be integers")
        if self.tick < 0 or self.total_ticks <= 0 or self.tick > self.total_ticks:
            raise ValueError("invalid simulation tick position")
        if type(self.event_count) is not int or self.event_count < 0:
            raise ValueError("event count cannot be negative")
        if self.event_count < self.tick:
            raise ValueError("event count cannot be lower than completed tick count")
        if not self.actors:
            raise ValueError("simulation requires at least one actor")
        try:
            for name in ("start_date", "end_date", "current_date"):
                if re.fullmatch(r"\d{4}-\d{2}-\d{2}", getattr(self, name)) is None:
                    raise ValueError("simulation dates must use YYYY-MM-DD")
            start = date.fromisoformat(self.start_date)
            end = date.fromisoformat(self.end_date)
            current = date.fromisoformat(self.current_date)
        except ValueError as error:
            raise ValueError("simulation dates must use YYYY-MM-DD") from error
        if not start <= current <= end:
            raise ValueError("current simulation date lies outside the requested window")
        if self.resolution not in {"daily", "weekly", "monthly", "annual"}:
            raise ValueError("unsupported simulation resolution")
        if re.fullmatch(r"[0-9a-f]{40}", self.baseline_revision) is None:
            raise ValueError("baseline revision must be a lowercase Git SHA-1")
        for value in (
            self.scenario_sha256,
            self.baseline_source_sha256,
            self.event_chain_head,
            self.scheduler_manifest_sha256,
            self.transaction_candidate_sha256,
            self.transaction_checkpoint_sha256,
        ):
            if len(value) != 64 or any(character not in "0123456789abcdef" for character in value):
                raise ValueError("simulation hash fields must be lowercase SHA-256")
        world: dict[str, float] = {}
        for key, value in self.world.items():
            if not isinstance(key, str) or not key:
                raise ValueError("world-state keys must be non-empty strings")
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
                raise ValueError(f"world-state value must be finite numeric: {key}")
            world[key] = float(value)
        actors: dict[str, Mapping[str, float]] = {}
        for actor_id, actor in self.actors.items():
            if not isinstance(actor_id, str) or not actor_id or not isinstance(actor, Mapping):
                raise ValueError("actor state requires a non-empty actor ID and mapping")
            values: dict[str, float] = {}
            for key, value in actor.items():
                if not isinstance(key, str) or not key:
                    raise ValueError("actor-state keys must be non-empty strings")
                if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
                    raise ValueError(f"actor-state value must be finite numeric: {actor_id}.{key}")
                values[key] = float(value)
            actors[actor_id] = MappingProxyType(values)
        required_random = {
            "seed",
            "random_root",
            "algorithm",
            "profile",
            "next_draw_index",
            "trace_head",
        }
        if set(self.random_state) != required_random:
            raise ValueError("random state fields are incomplete or unknown")
        if not isinstance(self.random_state["seed"], str) or not self.random_state["seed"]:
            raise ValueError("random seed must be a non-empty string")
        if self.random_state["algorithm"] != "HMAC-SHA256" or self.random_state["profile"] != "UNIFORM-U53/v1":
            raise ValueError("unsupported semantic random algorithm/profile")
        if type(self.random_state["next_draw_index"]) is not int or self.random_state["next_draw_index"] != self.tick:
            raise ValueError("random draw frontier must equal the simulation tick")
        for name in ("random_root", "trace_head"):
            value = self.random_state[name]
            if not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{64}", value) is None:
                raise ValueError(f"random state {name} must be a lowercase SHA-256")
        frontier_hashes = (
            self.event_chain_head,
            str(self.random_state["trace_head"]),
            self.scheduler_manifest_sha256,
            self.transaction_candidate_sha256,
            self.transaction_checkpoint_sha256,
        )
        if self.tick == 0:
            if self.event_count != 0 or any(value != ZERO_SHA256 for value in frontier_hashes):
                raise ValueError("initial state must have empty event, RNG, and transaction frontiers")
        elif any(value == ZERO_SHA256 for value in frontier_hashes):
            raise ValueError("advanced state must have committed event, RNG, and transaction frontiers")
        warnings = tuple(self.warnings)
        if any(not isinstance(item, str) or not item for item in warnings):
            raise ValueError("warnings must contain non-empty strings")
        object.__setattr__(self, "world", MappingProxyType(world))
        object.__setattr__(self, "actors", MappingProxyType(actors))
        object.__setattr__(
            self, "random_state", MappingProxyType(deepcopy(dict(self.random_state)))
        )
        object.__setattr__(self, "warnings", warnings)

    def to_dict(self) -> dict[str, object]:
        return {
            "schema_version": "ELBA-SR0-SIMULATION-STATE/1",
            "run_id": self.run_id,
            "scenario_name": self.scenario_name,
            "scenario_sha256": self.scenario_sha256,
            "baseline_revision": self.baseline_revision,
            "baseline_source_sha256": self.baseline_source_sha256,
            "start_date": self.start_date,
            "end_date": self.end_date,
            "resolution": self.resolution,
            "tick": self.tick,
            "total_ticks": self.total_ticks,
            "current_date": self.current_date,
            "world": {key: float(value) for key, value in sorted(self.world.items())},
            "actors": {
                actor_id: {key: float(value) for key, value in sorted(actor.items())}
                for actor_id, actor in sorted(self.actors.items())
            },
            "event_count": self.event_count,
            "event_chain_head": self.event_chain_head,
            "random_state": deepcopy(dict(self.random_state)),
            "warnings": list(self.warnings),
            "scheduler_manifest_sha256": self.scheduler_manifest_sha256,
            "transaction_candidate_sha256": self.transaction_candidate_sha256,
            "transaction_checkpoint_sha256": self.transaction_checkpoint_sha256,
        }

    def reproducibility_dict(self) -> dict[str, object]:
        """Return scientific state without the local operator run identity."""

        value = self.to_dict()
        value.pop("run_id")
        return value

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "SimulationState":
        if value.get("schema_version") != "ELBA-SR0-SIMULATION-STATE/1":
            raise ValueError("unsupported simulation state schema")
        required = {
            "schema_version",
            "run_id",
            "scenario_name",
            "scenario_sha256",
            "baseline_revision",
            "baseline_source_sha256",
            "start_date",
            "end_date",
            "resolution",
            "tick",
            "total_ticks",
            "current_date",
            "world",
            "actors",
            "event_count",
            "event_chain_head",
            "random_state",
            "warnings",
            "scheduler_manifest_sha256",
            "transaction_candidate_sha256",
            "transaction_checkpoint_sha256",
        }
        if set(value) != required:
            raise ValueError("simulation state fields are incomplete or unknown")
        for name in (
            "run_id",
            "scenario_name",
            "scenario_sha256",
            "baseline_revision",
            "baseline_source_sha256",
            "start_date",
            "end_date",
            "resolution",
            "current_date",
            "event_chain_head",
            "scheduler_manifest_sha256",
            "transaction_candidate_sha256",
            "transaction_checkpoint_sha256",
        ):
            if not isinstance(value[name], str):
                raise TypeError(f"simulation state {name} must be a string")
        for name in ("tick", "total_ticks", "event_count"):
            if type(value[name]) is not int:
                raise TypeError(f"simulation state {name} must be an integer")
        if not isinstance(value["world"], Mapping) or not isinstance(value["actors"], Mapping):
            raise TypeError("simulation world and actor states must be objects")
        if not isinstance(value["random_state"], Mapping) or not isinstance(value["warnings"], list):
            raise TypeError("simulation random state and warnings have invalid types")
        return cls(
            run_id=value["run_id"],
            scenario_name=value["scenario_name"],
            scenario_sha256=value["scenario_sha256"],
            baseline_revision=value["baseline_revision"],
            baseline_source_sha256=value["baseline_source_sha256"],
            start_date=value["start_date"],
            end_date=value["end_date"],
            resolution=value["resolution"],
            tick=value["tick"],
            total_ticks=value["total_ticks"],
            current_date=value["current_date"],
            world=dict(value["world"]),
            actors={
                actor_id: dict(actor)
                for actor_id, actor in dict(value["actors"]).items()
            },
            event_count=value["event_count"],
            event_chain_head=value["event_chain_head"],
            random_state=deepcopy(dict(value["random_state"])),
            warnings=tuple(value["warnings"]),
            scheduler_manifest_sha256=value["scheduler_manifest_sha256"],
            transaction_candidate_sha256=value["transaction_candidate_sha256"],
            transaction_checkpoint_sha256=value["transaction_checkpoint_sha256"],
        )
