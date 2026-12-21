from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from enum import Enum

from ..core import EHSValidationError, ObjectRef, content_sha256, require_nonempty
from ..permissions.capabilities import EHS_FORBIDDEN_CAPABILITIES
from ..permissions.policy import PermissionSnapshot


class ActivityType(str, Enum):
    INGEST = "INGEST"
    EXTRACT = "EXTRACT"
    SEARCH = "SEARCH"
    QUESTION = "QUESTION"
    CLAIM = "CLAIM"
    EXPLAIN = "EXPLAIN"
    COMPARE = "COMPARE"
    REVIEW = "REVIEW"
    SYNTHESIZE = "SYNTHESIZE"
    WRITE = "WRITE"
    EDIT = "EDIT"


@dataclass(frozen=True, slots=True)
class ResourceBudget:
    max_input_units: int
    max_output_units: int
    max_tool_calls: int
    max_wall_seconds: int

    def __post_init__(self) -> None:
        if min(self.max_input_units, self.max_output_units, self.max_tool_calls, self.max_wall_seconds) < 0:
            raise EHSValidationError("EHS_INVALID_BUDGET", "budget values cannot be negative")
        if self.max_input_units == 0 or self.max_output_units == 0 or self.max_wall_seconds == 0:
            raise EHSValidationError("EHS_INVALID_BUDGET", "input/output/time budgets must be positive")


@dataclass(frozen=True, slots=True)
class RetryPolicy:
    max_attempts: int
    retryable_reason_codes: tuple[str, ...]
    backoff_seconds: int = 0

    def __post_init__(self) -> None:
        if self.max_attempts < 1 or self.backoff_seconds < 0:
            raise EHSValidationError("EHS_INVALID_RETRY_POLICY", "retry attempts/backoff are invalid")


@dataclass(frozen=True, slots=True)
class ActivityNode:
    node_id: str
    activity_type: ActivityType
    input_refs: tuple[ObjectRef, ...]
    output_kinds: tuple[str, ...]
    tool_refs: tuple[ObjectRef, ...]
    required_capabilities: tuple[str, ...]
    budget: ResourceBudget
    retry_policy: RetryPolicy
    review_required: bool

    def __post_init__(self) -> None:
        require_nonempty(self.node_id, "node_id")
        if not self.input_refs:
            raise EHSValidationError("EHS_ACTIVITY_INPUT_UNBOUND", "activity node requires content-bound inputs")
        if not self.output_kinds:
            raise EHSValidationError("EHS_ACTIVITY_OUTPUT_UNDECLARED", "activity node requires output kinds")
        if any(capability in EHS_FORBIDDEN_CAPABILITIES for capability in self.required_capabilities):
            raise EHSValidationError("EHS_FORBIDDEN_ACTIVITY_CAPABILITY", "plan requests a controller capability")
        if self.activity_type in {
            ActivityType.CLAIM,
            ActivityType.EXPLAIN,
            ActivityType.COMPARE,
            ActivityType.REVIEW,
            ActivityType.SYNTHESIZE,
            ActivityType.WRITE,
        } and not self.review_required:
            raise EHSValidationError("EHS_REVIEW_POLICY_REQUIRED", "material activity must declare review")


@dataclass(frozen=True, slots=True)
class ActivityPlan:
    plan_id: str
    revision: int
    charter_ref: ObjectRef
    question_refs: tuple[ObjectRef, ...]
    nodes: tuple[ActivityNode, ...]
    edges: tuple[tuple[str, str], ...]
    responsible_principal_id: str
    permission_snapshot_ref: ObjectRef
    review_profile_ref: ObjectRef
    instruction_bundle_refs: tuple[ObjectRef, ...]

    def __post_init__(self) -> None:
        require_nonempty(self.plan_id, "plan_id")
        require_nonempty(self.responsible_principal_id, "responsible_principal_id")
        if self.revision < 1:
            raise EHSValidationError("EHS_INVALID_REVISION", "activity plan revision must be >= 1")
        if not self.nodes or not self.question_refs:
            raise EHSValidationError("EHS_ACTIVITY_PLAN_INCOMPLETE", "plan requires questions and nodes")
        ActivityPlanValidator.validate_structure(self)

    @property
    def plan_sha256(self) -> str:
        return content_sha256(self)


class ActivityPlanValidator:
    @staticmethod
    def validate_structure(plan: ActivityPlan) -> None:
        identifiers = [node.node_id for node in plan.nodes]
        if len(set(identifiers)) != len(identifiers):
            raise EHSValidationError("EHS_DUPLICATE_ACTIVITY_NODE", "activity node IDs must be unique")
        known = set(identifiers)
        incoming = {node_id: 0 for node_id in known}
        children: dict[str, set[str]] = {node_id: set() for node_id in known}
        if len(plan.edges) != len(set(plan.edges)):
            raise EHSValidationError("EHS_DUPLICATE_ACTIVITY_EDGE", "DAG edges must be unique")
        for source, target in plan.edges:
            if source not in known or target not in known:
                raise EHSValidationError("EHS_ACTIVITY_EDGE_UNBOUND", "DAG edge references an unknown node")
            if target not in children[source]:
                children[source].add(target)
                incoming[target] += 1
        queue = deque(node for node, count in incoming.items() if count == 0)
        visited = 0
        while queue:
            node = queue.popleft()
            visited += 1
            for child in children[node]:
                incoming[child] -= 1
                if incoming[child] == 0:
                    queue.append(child)
        if visited != len(known):
            raise EHSValidationError("EHS_ACTIVITY_DAG_CYCLE", "activity graph must be acyclic")

    @staticmethod
    def validate_permissions(plan: ActivityPlan, snapshot: PermissionSnapshot, registered_tool_refs: set[ObjectRef]) -> None:
        if snapshot.principal_id != plan.responsible_principal_id:
            raise EHSValidationError("EHS_PLAN_PRINCIPAL_MISMATCH", "permission snapshot belongs to another principal")
        if plan.permission_snapshot_ref != snapshot.ref(revision=plan.permission_snapshot_ref.revision):
            raise EHSValidationError(
                "EHS_PERMISSION_SNAPSHOT_HASH_MISMATCH", "plan does not bind the exact permission snapshot"
            )
        explicit = {grant.capability for grant in snapshot.grants if not grant.revoked}
        for node in plan.nodes:
            missing = set(node.required_capabilities) - explicit
            if missing:
                raise EHSValidationError("EHS_ACTIVITY_CAPABILITY_MISSING", ",".join(sorted(missing)))
            unregistered = set(node.tool_refs) - registered_tool_refs
            if unregistered:
                raise EHSValidationError("EHS_ACTIVITY_TOOL_UNREGISTERED", str(sorted(unregistered)))
