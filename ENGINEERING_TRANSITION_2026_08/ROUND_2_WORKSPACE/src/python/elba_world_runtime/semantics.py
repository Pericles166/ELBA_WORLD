"""Immutable semantic vocabularies and compatibility mappings."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping


@dataclass(frozen=True)
class VocabularyTerm:
    term_id: str
    label: str
    definition: str
    historical_self_description_allowed: bool = False


@dataclass(frozen=True)
class SemanticVocabulary:
    vocabulary_id: str
    revision_id: str
    terms: Mapping[str, VocabularyTerm]
    replaces_revision_id: str | None = None

    def __post_init__(self) -> None:
        copied = dict(self.terms)
        if any(key != term.term_id for key, term in copied.items()):
            raise ValueError("vocabulary keys must match term IDs")
        object.__setattr__(self, "terms", copied)


@dataclass(frozen=True)
class SemanticMapping:
    mapping_id: str
    source_vocabulary_revision: str
    target_vocabulary_revision: str
    term_map: Mapping[str, tuple[str, ...]]
    compatibility: str
    limitations: tuple[str, ...] = ()

    def map_term(self, source_term: str) -> tuple[str, ...]:
        if source_term not in self.term_map:
            raise KeyError(f"unmapped semantic term: {source_term}")
        return tuple(self.term_map[source_term])
