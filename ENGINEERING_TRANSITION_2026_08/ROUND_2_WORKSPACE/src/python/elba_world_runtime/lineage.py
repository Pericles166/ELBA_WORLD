"""Immutable predecessor/successor graph and continuity allocations."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Mapping


class AllocationDisposition(str, Enum):
    INHERITED = "INHERITED"
    DIVIDED = "DIVIDED"
    SHARED = "SHARED"
    TERMINATED = "TERMINATED"
    HELD_IN_ESCROW = "HELD_IN_ESCROW"
    UNRESOLVED = "UNRESOLVED"


@dataclass(frozen=True)
class ContinuityItem:
    item_id: str
    category: str
    source_entity_id: str
    quantity: float | None = None
    unit: str | None = None

    def __post_init__(self) -> None:
        if not self.item_id or not self.category or not self.source_entity_id:
            raise ValueError("continuity item identity is incomplete")
        if self.quantity is not None and (
            isinstance(self.quantity, bool)
            or not isinstance(self.quantity, (int, float))
            or not math.isfinite(self.quantity)
            or self.quantity < 0
        ):
            raise ValueError("continuity quantity must be finite and nonnegative")
        if self.quantity is not None and not self.unit:
            raise ValueError("quantified continuity item requires a unit")


@dataclass(frozen=True)
class LineageAllocation:
    item_id: str
    disposition: AllocationDisposition
    target_shares: Mapping[str, float] = field(default_factory=dict)

    def validate(self, item: ContinuityItem, valid_targets: set[str], tolerance: float = 1e-9) -> None:
        unknown = set(self.target_shares) - valid_targets
        if unknown:
            raise ValueError(f"allocation has unknown targets: {sorted(unknown)}")
        if any(
            isinstance(share, bool)
            or not isinstance(share, (int, float))
            or not math.isfinite(share)
            or share < 0
            for share in self.target_shares.values()
        ):
            raise ValueError("allocation shares must be finite and nonnegative")
        total = sum(self.target_shares.values())
        if self.disposition in {AllocationDisposition.INHERITED, AllocationDisposition.DIVIDED, AllocationDisposition.SHARED}:
            expected = item.quantity if item.quantity is not None else 1.0
            if abs(total - expected) > tolerance:
                raise ValueError(f"unbalanced allocation {item.item_id}: {total} != {expected}")
        elif self.target_shares:
            raise ValueError(f"{self.disposition.value} allocation cannot have target shares")


@dataclass(frozen=True)
class LineageEdge:
    source_entity_id: str
    target_entity_id: str
    event_id: str
    relation: str
    effective_ordinal: int


@dataclass(frozen=True)
class LineageGraph:
    edges: tuple[LineageEdge, ...] = ()

    def append(self, edge: LineageEdge) -> "LineageGraph":
        candidate = LineageGraph(self.edges + (edge,))
        candidate.validate_acyclic()
        return candidate

    def successors(self, entity_id: str) -> tuple[str, ...]:
        return tuple(sorted({e.target_entity_id for e in self.edges if e.source_entity_id == entity_id}))

    def predecessors(self, entity_id: str) -> tuple[str, ...]:
        return tuple(sorted({e.source_entity_id for e in self.edges if e.target_entity_id == entity_id}))

    def validate_acyclic(self) -> None:
        graph: dict[str, set[str]] = {}
        for edge in self.edges:
            if edge.source_entity_id == edge.target_entity_id:
                continue  # identity-preserving transform is explicit and not a graph cycle
            graph.setdefault(edge.source_entity_id, set()).add(edge.target_entity_id)
        visiting, done = set(), set()
        def visit(node: str) -> None:
            if node in visiting:
                raise ValueError("lineage cycle")
            if node in done:
                return
            visiting.add(node)
            for target in graph.get(node, ()):
                visit(target)
            visiting.remove(node); done.add(node)
        for node in graph:
            visit(node)
