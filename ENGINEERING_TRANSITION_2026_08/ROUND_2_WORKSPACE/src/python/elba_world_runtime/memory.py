"""Actor-specific episodic, institutional, inherited, and suppressed memory."""

from __future__ import annotations

from dataclasses import dataclass, replace

from .identity import HistoricalInstant, TypedRef


@dataclass(frozen=True)
class MemoryItem:
    memory_item_id: str
    subject: str
    value: object
    learned_at: HistoricalInstant
    recall_start: HistoricalInstant
    recall_end: HistoricalInstant | None
    confidence: float
    kind: str = "EPISODIC"
    suppressed: bool = False
    derivation_refs: tuple[TypedRef, ...] = ()

    def __post_init__(self) -> None:
        if not 0 <= self.confidence <= 1:
            raise ValueError("memory confidence must be in [0,1]")
        if self.learned_at > self.recall_start:
            raise ValueError("memory cannot be recalled before it is learned")
        if self.recall_end is not None and self.recall_end < self.recall_start:
            raise ValueError("memory recall interval is inverted")
        if self.kind not in {"EPISODIC", "INSTITUTIONAL", "INHERITED", "COLLECTIVE", "STRATEGIC_CULTURE"}:
            raise ValueError("unsupported memory kind")

    def available(self, at: HistoricalInstant) -> bool:
        return not self.suppressed and self.recall_start <= at and (self.recall_end is None or at < self.recall_end)


@dataclass(frozen=True)
class MemoryState:
    memory_state_id: str
    entity_id: str
    revision: int
    items: tuple[MemoryItem, ...] = ()

    def recall(self, subject: str, at: HistoricalInstant) -> tuple[MemoryItem, ...]:
        return tuple(item for item in self.items if item.subject == subject and item.available(at))

    def remember(self, item: MemoryItem) -> "MemoryState":
        if any(prior.memory_item_id == item.memory_item_id for prior in self.items):
            raise ValueError("memory item ID is immutable")
        return replace(self, revision=self.revision + 1, items=self.items + (item,))

    def suppress(self, memory_item_id: str) -> "MemoryState":
        found = False; updated = []
        for item in self.items:
            if item.memory_item_id == memory_item_id:
                found = True; item = replace(item, suppressed=True)
            updated.append(item)
        if not found:
            raise KeyError(memory_item_id)
        return replace(self, revision=self.revision + 1, items=tuple(updated))
