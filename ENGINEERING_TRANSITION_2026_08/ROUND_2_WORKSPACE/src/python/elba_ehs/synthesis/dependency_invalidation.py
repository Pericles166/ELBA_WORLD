from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass, fields, is_dataclass
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Protocol

from ..core import EHSValidationError, ObjectRef, content_sha256, object_ref_for, require_nonempty, utc_now


class DependencyRelation(str, Enum):
    EVIDENCE = "EVIDENCE"
    MODEL = "MODEL"
    SEMANTIC_CATEGORY = "SEMANTIC_CATEGORY"
    QUALIFICATION = "QUALIFICATION"
    UPSTREAM_CLAIM = "UPSTREAM_CLAIM"
    CITATION = "CITATION"
    REVIEW = "REVIEW"
    PRODUCT = "PRODUCT"
    DECLARED = "DECLARED"


class DependencyChangeKind(str, Enum):
    SUPERSEDED = "SUPERSEDED"
    REVOKED = "REVOKED"
    CORRUPTED = "CORRUPTED"
    RECLASSIFIED = "RECLASSIFIED"
    MATERIALLY_CHANGED = "MATERIALLY_CHANGED"


class Materiality(str, Enum):
    MATERIAL = "MATERIAL"
    NONMATERIAL = "NONMATERIAL"
    UNRESOLVED = "UNRESOLVED"


class StalePolicy(str, Enum):
    MARK_STALE = "MARK_STALE"
    SUSPEND_IF_OFFICIAL = "SUSPEND_IF_OFFICIAL"
    REQUIRE_MATERIALITY_DECISION = "REQUIRE_MATERIALITY_DECISION"


class ImpactDecision(str, Enum):
    STALE_PENDING_REVIEW = "STALE_PENDING_REVIEW"
    STALE_PENDING_EVALUATION = "STALE_PENDING_REVIEW"  # compatibility alias
    SUSPENDED = "SUSPENDED"
    UNAFFECTED_WITH_MATERIALITY_DECISION = "UNAFFECTED_WITH_MATERIALITY_DECISION"


class ClaimDependencyStatus(str, Enum):
    ACTIVE = "ACTIVE"
    DIRTY = "DIRTY"
    INVALIDATED = "INVALIDATED"
    SUPERSEDED = "SUPERSEDED"


@dataclass(frozen=True, slots=True)
class ClaimDependency:
    """Immutable governed declaration that one exact claim depends on one exact object."""

    claim_dependency_id: str
    revision: int
    claim_ref: ObjectRef
    dependency_ref: ObjectRef
    dependency_kind: DependencyRelation
    materiality: Materiality
    status: ClaimDependencyStatus
    provenance_refs: tuple[ObjectRef, ...]

    def __post_init__(self) -> None:
        require_nonempty(self.claim_dependency_id, "claim_dependency_id")
        if self.revision < 1:
            raise EHSValidationError("EHS_INVALID_REVISION", "claim dependency revision must be >= 1")
        if self.claim_ref.kind != "claim":
            raise EHSValidationError("EHS_CLAIM_DEPENDENCY_CLAIM_REF_INVALID", self.claim_ref.kind)
        if self.claim_ref == self.dependency_ref:
            raise EHSValidationError("EHS_DEPENDENCY_SELF_EDGE", self.claim_ref.object_id)
        if not self.provenance_refs:
            raise EHSValidationError(
                "EHS_CLAIM_DEPENDENCY_PROVENANCE_REQUIRED",
                "claim dependency requires declaration provenance",
            )

    @property
    def ref(self) -> ObjectRef:
        from ..validation.schemas import canonical_object_ref_for

        return canonical_object_ref_for(
            "claim-dependency", self.claim_dependency_id, self.revision, self
        )


@dataclass(frozen=True, slots=True)
class DependencyEdge:
    dependency_ref: ObjectRef
    dependent_ref: ObjectRef
    relation: DependencyRelation
    materiality: Materiality
    stale_policy: StalePolicy
    rationale: str

    def __post_init__(self) -> None:
        require_nonempty(self.rationale, "rationale")
        if self.dependency_ref == self.dependent_ref:
            raise EHSValidationError("EHS_DEPENDENCY_SELF_EDGE", self.dependent_ref.object_id)


@dataclass(frozen=True, slots=True)
class DependencyChange:
    change_id: str
    changed_ref: ObjectRef
    replacement_ref: ObjectRef | None
    change_kind: DependencyChangeKind
    reason_code: str
    authority_ref: ObjectRef
    recorded_at: datetime

    def __post_init__(self) -> None:
        require_nonempty(self.change_id, "change_id")
        require_nonempty(self.reason_code, "reason_code")
        if self.recorded_at.tzinfo is None:
            raise EHSValidationError("EHS_NAIVE_TIME", "dependency change time must be timezone-aware")
        if self.change_kind is DependencyChangeKind.SUPERSEDED and self.replacement_ref is None:
            raise EHSValidationError("EHS_DEPENDENCY_REPLACEMENT_REQUIRED", self.changed_ref.object_id)

    @property
    def ref(self) -> ObjectRef:
        return object_ref_for("dependency-change", self.change_id, 1, self)


@dataclass(frozen=True, slots=True)
class RevisionImpact:
    impact_id: str
    change_ref: ObjectRef
    changed_ref: ObjectRef
    replacement_ref: ObjectRef | None
    dependent_ref: ObjectRef
    path: tuple[ObjectRef, ...]
    relation_path: tuple[DependencyRelation, ...]
    decision: ImpactDecision
    reason_code: str
    prior_projection_status: str
    resulting_projection_status: str
    recorded_at: datetime
    impact_sha256: str

    def __post_init__(self) -> None:
        require_nonempty(self.impact_id, "impact_id")
        require_nonempty(self.reason_code, "reason_code")
        if self.recorded_at.tzinfo is None:
            raise EHSValidationError("EHS_NAIVE_TIME", "impact time must be timezone-aware")
        unsigned = (
            self.change_ref,
            self.changed_ref,
            self.replacement_ref,
            self.dependent_ref,
            self.path,
            self.relation_path,
            self.decision,
            self.reason_code,
            self.prior_projection_status,
            self.resulting_projection_status,
            self.recorded_at,
        )
        if content_sha256(unsigned) != self.impact_sha256:
            raise EHSValidationError("EHS_DEPENDENCY_IMPACT_HASH_MISMATCH", self.impact_id)

    @property
    def ref(self) -> ObjectRef:
        from ..validation.schemas import canonical_object_ref_for

        return canonical_object_ref_for(
            "revision-impact", self.impact_id, 1, self, at=self.recorded_at
        )


class DependencyGraph:
    """Content-bound graph with immutable impacts and mutable rebuildable statuses."""

    def __init__(self) -> None:
        self._forward: dict[ObjectRef, list[DependencyEdge]] = defaultdict(list)
        self._reverse: dict[ObjectRef, list[DependencyEdge]] = defaultdict(list)
        self._classification: dict[ObjectRef, str] = {}
        self._projection_status: dict[ObjectRef, str] = {}
        self._impacts: list[RevisionImpact] = []

    def register(self, ref: ObjectRef, *, classification: str, status: str) -> None:
        require_nonempty(classification, "classification")
        require_nonempty(status, "status")
        existing = self._classification.get(ref)
        if existing is not None and existing != classification:
            raise EHSValidationError("EHS_DEPENDENCY_CLASSIFICATION_CONFLICT", ref.object_id)
        self._classification[ref] = classification
        self._projection_status.setdefault(ref, status)

    def add_edge(self, edge: DependencyEdge) -> None:
        if edge not in self._forward[edge.dependency_ref]:
            self._forward[edge.dependency_ref].append(edge)
            self._forward[edge.dependency_ref].sort(key=lambda item: item.dependent_ref)
            self._reverse[edge.dependent_ref].append(edge)
            self._reverse[edge.dependent_ref].sort(key=lambda item: item.dependency_ref)

    def add_claim_dependency(self, declaration: ClaimDependency) -> None:
        if declaration.status is not ClaimDependencyStatus.ACTIVE:
            raise EHSValidationError(
                "EHS_CLAIM_DEPENDENCY_NOT_ACTIVE", declaration.claim_dependency_id
            )
        stale_policy = (
            StalePolicy.REQUIRE_MATERIALITY_DECISION
            if declaration.materiality is Materiality.UNRESOLVED
            else StalePolicy.MARK_STALE
        )
        self.add_edge(
            DependencyEdge(
                dependency_ref=declaration.dependency_ref,
                dependent_ref=declaration.claim_ref,
                relation=declaration.dependency_kind,
                materiality=declaration.materiality,
                stale_policy=stale_policy,
                rationale=f"governed declaration {declaration.claim_dependency_id}",
            )
        )

    def forward_edges(self, ref: ObjectRef) -> tuple[DependencyEdge, ...]:
        return tuple(self._forward.get(ref, ()))

    def reverse_edges(self, ref: ObjectRef) -> tuple[DependencyEdge, ...]:
        return tuple(self._reverse.get(ref, ()))

    def projection_status(self, ref: ObjectRef) -> str | None:
        return self._projection_status.get(ref)

    def propagate_change(
        self,
        changed_ref: ObjectRef,
        *,
        reason_code: str,
        replacement_ref: ObjectRef | None = None,
        change_ref: ObjectRef | None = None,
        recorded_at: datetime | None = None,
    ) -> tuple[RevisionImpact, ...]:
        require_nonempty(reason_code, "reason_code")
        synthetic_change_ref = change_ref or ObjectRef(
            "dependency-change",
            f"change-{content_sha256((changed_ref, replacement_ref, reason_code))[:24]}",
            1,
            content_sha256((changed_ref, replacement_ref, reason_code)),
        )
        impact_time = recorded_at or utc_now()
        impacts: list[RevisionImpact] = []
        queue = deque([(changed_ref, (changed_ref,), tuple())])
        seen_dependents: set[ObjectRef] = set()
        while queue:
            source, path, relations = queue.popleft()
            for edge in self._forward.get(source, ()):
                dependent = edge.dependent_ref
                if dependent in seen_dependents:
                    continue
                seen_dependents.add(dependent)
                next_path = path + (dependent,)
                next_relations = relations + (edge.relation,)
                prior = self._projection_status.get(dependent, "CURRENT")
                classification = self._classification.get(dependent, dependent.kind)
                if edge.materiality is Materiality.NONMATERIAL:
                    decision = ImpactDecision.UNAFFECTED_WITH_MATERIALITY_DECISION
                    resulting = prior
                elif edge.stale_policy is StalePolicy.SUSPEND_IF_OFFICIAL and classification in {
                    "OFFICIAL_PRODUCT",
                    "PUBLIC_PRODUCT",
                }:
                    decision = ImpactDecision.SUSPENDED
                    resulting = "SUSPENDED"
                else:
                    decision = ImpactDecision.STALE_PENDING_REVIEW
                    resulting = "STALE_PENDING_REVIEW"
                unsigned = (
                    synthetic_change_ref,
                    changed_ref,
                    replacement_ref,
                    dependent,
                    next_path,
                    next_relations,
                    decision,
                    reason_code,
                    prior,
                    resulting,
                    impact_time,
                )
                digest = content_sha256(unsigned)
                impact = RevisionImpact(
                    impact_id=f"impact-{digest[:24]}",
                    change_ref=synthetic_change_ref,
                    changed_ref=changed_ref,
                    replacement_ref=replacement_ref,
                    dependent_ref=dependent,
                    path=next_path,
                    relation_path=next_relations,
                    decision=decision,
                    reason_code=reason_code,
                    prior_projection_status=prior,
                    resulting_projection_status=resulting,
                    recorded_at=impact_time,
                    impact_sha256=digest,
                )
                impacts.append(impact)
                self._impacts.append(impact)
                self._projection_status[dependent] = resulting
                if decision is not ImpactDecision.UNAFFECTED_WITH_MATERIALITY_DECISION:
                    queue.append((dependent, next_path, next_relations))
        return tuple(impacts)

    @property
    def impacts(self) -> tuple[RevisionImpact, ...]:
        return tuple(self._impacts)


class AppendStore(Protocol):
    def append(
        self,
        *,
        kind: str,
        object_id: str,
        revision: int,
        value: Any,
        predecessor_ref: ObjectRef | None = None,
    ) -> Any: ...

    def latest_ref(self, kind: str, object_id: str) -> ObjectRef | None: ...


def _iter_object_refs(value: Any) -> tuple[tuple[DependencyRelation, ObjectRef], ...]:
    """Extract declared dependency-bearing fields without treating every ref as causal."""

    if not is_dataclass(value):
        return ()
    relations = {
        "dependency_refs": DependencyRelation.DECLARED,
        "support_link_refs": DependencyRelation.EVIDENCE,
        "opposition_link_refs": DependencyRelation.EVIDENCE,
        "evidence_refs": DependencyRelation.EVIDENCE,
        "claim_refs": DependencyRelation.UPSTREAM_CLAIM,
        "citation_refs": DependencyRelation.CITATION,
        "review_report_refs": DependencyRelation.REVIEW,
        "harm_review_refs": DependencyRelation.REVIEW,
        "synthesis_ref": DependencyRelation.UPSTREAM_CLAIM,
        "review_submission_ref": DependencyRelation.REVIEW,
        "adjudication_ref": DependencyRelation.REVIEW,
    }
    result: list[tuple[DependencyRelation, ObjectRef]] = []
    for field in fields(value):
        relation = relations.get(field.name)
        if relation is None:
            continue
        item = getattr(value, field.name)
        refs = (item,) if isinstance(item, ObjectRef) else item if isinstance(item, tuple) else ()
        result.extend((relation, ref) for ref in refs if isinstance(ref, ObjectRef))
    return tuple(result)


def _classification(kind: str, value: Any) -> tuple[str, str]:
    level = getattr(getattr(value, "claim_level", None), "value", getattr(value, "claim_level", None))
    status = getattr(getattr(value, "status", None), "value", getattr(value, "status", "CURRENT"))
    if kind == "historiographical-product":
        if status in {"RELEASED", "PUBLICATION_CANDIDATE"}:
            return "PUBLIC_PRODUCT", str(status)
        return "OFFICIAL_PRODUCT", str(status)
    if kind == "claim" and level in {"OFFICIAL_NONPUBLIC", "OFFICIAL_PUBLIC"}:
        return "OFFICIAL_CLAIM", str(status)
    return kind.upper().replace("-", "_"), str(status)


class DependencyTrackingStore:
    """Store adapter that turns successful mutations into immutable impacts.

    The underlying store remains unchanged.  WP14 composition must inject this
    adapter anywhere writes may supersede dependency-bearing objects.
    """

    def __init__(
        self,
        store: AppendStore,
        *,
        mutation_authority_ref: ObjectRef,
        graph: DependencyGraph | None = None,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        self.store = store
        self.mutation_authority_ref = mutation_authority_ref
        self.graph = graph or DependencyGraph()
        self.clock = clock

    def append(
        self,
        *,
        kind: str,
        object_id: str,
        revision: int,
        value: Any,
        predecessor_ref: ObjectRef | None = None,
    ) -> Any:
        prior_latest = self.store.latest_ref(kind, object_id)
        receipt = self.store.append(
            kind=kind,
            object_id=object_id,
            revision=revision,
            value=value,
            predecessor_ref=predecessor_ref,
        )
        is_new_commit = prior_latest != receipt.ref
        if not is_new_commit:
            return receipt

        classification, status = _classification(kind, value)
        self.graph.register(receipt.ref, classification=classification, status=status)
        if isinstance(value, ClaimDependency):
            self.graph.add_claim_dependency(value)
        for relation, dependency_ref in _iter_object_refs(value):
            stale_policy = (
                StalePolicy.SUSPEND_IF_OFFICIAL
                if classification in {"OFFICIAL_PRODUCT", "PUBLIC_PRODUCT"}
                else StalePolicy.MARK_STALE
            )
            self.graph.add_edge(
                DependencyEdge(
                    dependency_ref,
                    receipt.ref,
                    relation,
                    Materiality.MATERIAL,
                    stale_policy,
                    f"declared by {kind}/{object_id}@{revision}",
                )
            )

        if predecessor_ref is not None:
            change = DependencyChange(
                change_id=f"supersede-{content_sha256((predecessor_ref, receipt.ref))[:24]}",
                changed_ref=predecessor_ref,
                replacement_ref=receipt.ref,
                change_kind=DependencyChangeKind.SUPERSEDED,
                reason_code="DEPENDENCY_SUPERSEDED",
                authority_ref=self.mutation_authority_ref,
                recorded_at=self.clock(),
            )
            self._persist_change_and_impacts(change)
        return receipt

    def record_change(self, change: DependencyChange) -> tuple[RevisionImpact, ...]:
        return self._persist_change_and_impacts(change)

    def _persist_change_and_impacts(self, change: DependencyChange) -> tuple[RevisionImpact, ...]:
        # DependencyChange is an exact, content-bound common/external change
        # receipt.  It has no EHS schema and therefore is never admitted as a
        # parallel authoritative EHS object.  Canonical RevisionImpact records
        # retain its exact ref.
        impacts = self.graph.propagate_change(
            change.changed_ref,
            reason_code=change.reason_code,
            replacement_ref=change.replacement_ref,
            change_ref=change.ref,
            recorded_at=change.recorded_at,
        )
        for impact in impacts:
            self.store.append(
                kind=impact.ref.kind,
                object_id=impact.ref.object_id,
                revision=impact.ref.revision,
                value=impact,
            )
        return impacts

    def __getattr__(self, name: str) -> Any:
        return getattr(self.store, name)
