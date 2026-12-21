from __future__ import annotations

from collections import defaultdict, deque

from ..core import EHSValidationError, ObjectRef


class ResearchGraph:
    """Acyclic question decomposition and research-dependency graph."""

    def __init__(self) -> None:
        self._children: dict[ObjectRef, set[ObjectRef]] = defaultdict(set)

    def add_decomposition(self, parent: ObjectRef, child: ObjectRef) -> None:
        if parent == child:
            raise EHSValidationError("EHS_RESEARCH_GRAPH_CYCLE", "question cannot decompose into itself")
        self._children[parent].add(child)
        if self._reachable(child, parent):
            self._children[parent].remove(child)
            raise EHSValidationError("EHS_RESEARCH_GRAPH_CYCLE", "decomposition would create a cycle")

    def _reachable(self, start: ObjectRef, target: ObjectRef) -> bool:
        queue = deque([start])
        seen: set[ObjectRef] = set()
        while queue:
            node = queue.popleft()
            if node == target:
                return True
            if node not in seen:
                seen.add(node)
                queue.extend(self._children.get(node, ()))
        return False

    def descendants(self, parent: ObjectRef) -> tuple[ObjectRef, ...]:
        found: set[ObjectRef] = set()
        queue = deque(self._children.get(parent, ()))
        while queue:
            node = queue.popleft()
            if node not in found:
                found.add(node)
                queue.extend(self._children.get(node, ()))
        return tuple(sorted(found))
