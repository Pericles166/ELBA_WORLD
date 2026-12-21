"""Provenance-chain helpers that never promote path hints to authority."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from .identity import TypedRef, system_instant


@dataclass(frozen=True)
class ProvenanceEdge:
    source_ref: TypedRef
    target_ref: TypedRef
    transformation: str
    tool_ref: TypedRef | None = None


def assert_hash_bound(refs: tuple[TypedRef, ...]) -> None:
    for ref in refs:
        if not ref.sha256:
            raise ValueError("all provenance references must be hash-bound")


def trace_back(target: TypedRef, edges: tuple[ProvenanceEdge, ...]) -> tuple[TypedRef, ...]:
    by_target = {}
    for edge in edges:
        by_target.setdefault((edge.target_ref.object_id, edge.target_ref.revision_id, edge.target_ref.sha256), []).append(edge.source_ref)
    seen, ordered, stack = set(), [], [target]
    while stack:
        current = stack.pop()
        key = (current.object_id, current.revision_id, current.sha256)
        if key in seen:
            continue
        seen.add(key); ordered.append(current); stack.extend(by_target.get(key, ()))
    return tuple(ordered)


@dataclass(frozen=True)
class StateDeclaration:
    """A hash/authority-bound state claim; filesystem metadata is excluded."""

    declaration_id: str
    subject_id: str
    declared_state: str
    effective_from: str
    valid_until: str | None
    recorded_at: str
    supersedes_ids: tuple[str, ...]
    authority_refs: tuple[TypedRef, ...]
    source_ref: TypedRef

    def __post_init__(self) -> None:
        system_instant(self.effective_from)
        system_instant(self.recorded_at)
        if self.valid_until is not None:
            system_instant(self.valid_until)
        if not self.authority_refs:
            raise ValueError("state declaration requires authority evidence")


@dataclass(frozen=True)
class DeclarationResolution:
    status: str
    subject_id: str
    current_declaration_id: str | None
    stale_declaration_ids: tuple[str, ...]
    evidence_path: tuple[str, ...]
    reasons: tuple[str, ...]


class StaleDeclarationEvaluator:
    """Reduces only explicit time and supersession evidence, never mtime/name."""

    def evaluate(self, declarations: tuple[StateDeclaration, ...], subject_id: str, as_of_transaction_time: str) -> DeclarationResolution:
        as_of = datetime.fromisoformat(system_instant(as_of_transaction_time).replace("Z", "+00:00"))
        candidates = tuple(
            declaration
            for declaration in declarations
            if declaration.subject_id == subject_id
            and datetime.fromisoformat(system_instant(declaration.recorded_at).replace("Z", "+00:00")) <= as_of
        )
        if not candidates:
            return DeclarationResolution("EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED", subject_id, None, (), (), ("no locally recorded declaration at the requested transaction frontier",))
        by_id = {declaration.declaration_id: declaration for declaration in candidates}
        if len(by_id) != len(candidates):
            return DeclarationResolution("CONFLICT", subject_id, None, (), tuple(sorted(by_id)), ("duplicate declaration identity",))
        superseded: set[str] = set()
        for declaration in candidates:
            for predecessor_id in declaration.supersedes_ids:
                if predecessor_id not in by_id:
                    return DeclarationResolution("EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED", subject_id, None, (), tuple(sorted(by_id)), ("supersession predecessor is not locally recorded",))
                superseded.add(predecessor_id)
        terminal = tuple(sorted(set(by_id) - superseded))
        if len(terminal) != 1:
            return DeclarationResolution("CONFLICT", subject_id, None, tuple(sorted(superseded)), tuple(sorted(by_id)), ("multiple or cyclic terminal declarations",))
        current = by_id[terminal[0]]
        start = datetime.fromisoformat(system_instant(current.effective_from).replace("Z", "+00:00"))
        end = datetime.fromisoformat(system_instant(current.valid_until).replace("Z", "+00:00")) if current.valid_until else None
        if as_of < start:
            status = "NOT_YET_EFFECTIVE"
        elif end is not None and as_of >= end:
            status = "STALE"
        else:
            status = "CURRENT"
        path = [current.declaration_id]
        cursor = current
        seen = {current.declaration_id}
        while cursor.supersedes_ids:
            if len(cursor.supersedes_ids) != 1:
                return DeclarationResolution("CONFLICT", subject_id, None, tuple(sorted(superseded)), tuple(path), ("ambiguous supersession ancestry",))
            predecessor = cursor.supersedes_ids[0]
            if predecessor in seen:
                return DeclarationResolution("CONFLICT", subject_id, None, tuple(sorted(superseded)), tuple(path), ("supersession cycle",))
            seen.add(predecessor); path.append(predecessor); cursor = by_id[predecessor]
        return DeclarationResolution(status, subject_id, current.declaration_id, tuple(sorted(superseded)), tuple(path), ())
