from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Callable

from ..core import EHSConflictError, EHSValidationError, ObjectRef, content_sha256, require_nonempty, utc_now
from .activity_plan import ActivityPlan
from .agent_executor import AgentRun, AgentRunStatus


class QueueStatus(str, Enum):
    PENDING = "PENDING"
    READY = "READY"
    RETRY_READY = "RETRY_READY"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    BLOCKED = "BLOCKED"


@dataclass(frozen=True, slots=True)
class NodeReadiness:
    node_id: str
    status: QueueStatus
    reason_codes: tuple[str, ...]
    attempt_count: int
    latest_attempt_ref: ObjectRef | None
    latest_run_ref: ObjectRef | None


@dataclass(frozen=True, slots=True)
class QueueAttempt:
    job_id: str
    attempt_id: str
    plan_ref: ObjectRef
    node_id: str
    run_ref: ObjectRef
    status: QueueStatus
    recorded_at: datetime
    predecessor_attempt_ref: ObjectRef | None = None
    failure_reason_code: str | None = None

    def __post_init__(self) -> None:
        require_nonempty(self.job_id, "job_id")
        require_nonempty(self.attempt_id, "attempt_id")
        require_nonempty(self.node_id, "node_id")
        if self.status not in {QueueStatus.COMPLETED, QueueStatus.FAILED}:
            raise EHSValidationError("EHS_QUEUE_TERMINAL_STATUS_REQUIRED", self.status.value)
        if self.status is QueueStatus.FAILED and not self.failure_reason_code:
            raise EHSValidationError("EHS_QUEUE_FAILURE_REASON_REQUIRED", self.node_id)
        if self.status is QueueStatus.COMPLETED and self.failure_reason_code is not None:
            raise EHSValidationError("EHS_QUEUE_FAILURE_REASON_INVALID", self.node_id)

    @property
    def ref(self) -> ObjectRef:
        # Queue attempts are rebuildable scheduling projections associated with
        # immutable AgentRuns.  They are deliberately not a second authority.
        return ObjectRef("activity-attempt", self.attempt_id, 1, content_sha256(self))


class ActivityQueue:
    """DAG scheduling projection backed by immutable terminal attempt records."""

    def __init__(self, *, clock: Callable[[], datetime] = utc_now) -> None:
        self._attempts: list[QueueAttempt] = []
        self._attempt_ids: set[str] = set()
        self._clock = clock

    @staticmethod
    def _bind_plan(plan: ActivityPlan, plan_ref: ObjectRef) -> None:
        from ..validation.schemas import canonical_object_ref_for

        exact = canonical_object_ref_for("activity-plan", plan.plan_id, plan.revision, plan)
        if (
            plan_ref.kind != "activity-plan"
            or plan_ref.object_id != plan.plan_id
            or plan_ref.revision != plan.revision
            or plan_ref != exact
        ):
            raise EHSValidationError("EHS_PLAN_HASH_MISMATCH", "queue requires the exact activity plan")

    def _node_attempts(self, plan_ref: ObjectRef, node_id: str) -> tuple[QueueAttempt, ...]:
        return tuple(
            attempt
            for attempt in self._attempts
            if attempt.plan_ref == plan_ref and attempt.node_id == node_id
        )

    def node_readiness(self, plan: ActivityPlan, plan_ref: ObjectRef, node_id: str) -> NodeReadiness:
        self._bind_plan(plan, plan_ref)
        nodes = {node.node_id: node for node in plan.nodes}
        if node_id not in nodes:
            raise EHSValidationError("EHS_ACTIVITY_NODE_UNKNOWN", node_id)
        attempts = self._node_attempts(plan_ref, node_id)
        latest = attempts[-1] if attempts else None
        if latest is not None and latest.status is QueueStatus.COMPLETED:
            return NodeReadiness(node_id, QueueStatus.COMPLETED, ("NODE_COMPLETED",), len(attempts), latest.ref, latest.run_ref)
        if latest is not None and latest.status is QueueStatus.FAILED:
            retryable = latest.failure_reason_code in nodes[node_id].retry_policy.retryable_reason_codes
            attempts_remain = len(attempts) < nodes[node_id].retry_policy.max_attempts
            if retryable and attempts_remain:
                return NodeReadiness(
                    node_id,
                    QueueStatus.RETRY_READY,
                    (f"RETRYABLE_FAILURE:{latest.failure_reason_code}",),
                    len(attempts),
                    latest.ref,
                    latest.run_ref,
                )
            reasons = [f"NODE_FAILED:{latest.failure_reason_code}"]
            if not retryable:
                reasons.append("FAILURE_NOT_RETRYABLE")
            if not attempts_remain:
                reasons.append("RETRY_LIMIT_EXHAUSTED")
            return NodeReadiness(node_id, QueueStatus.FAILED, tuple(reasons), len(attempts), latest.ref, latest.run_ref)

        predecessors = tuple(source for source, target in plan.edges if target == node_id)
        predecessor_states = tuple(self.node_readiness(plan, plan_ref, source) for source in predecessors)
        blocking = tuple(
            state
            for state in predecessor_states
            if state.status in {QueueStatus.FAILED, QueueStatus.RETRY_READY, QueueStatus.BLOCKED}
        )
        if blocking:
            return NodeReadiness(
                node_id,
                QueueStatus.BLOCKED,
                tuple(f"UPSTREAM_NOT_COMPLETED:{state.node_id}:{state.status.value}" for state in blocking),
                0,
                None,
                None,
            )
        if all(state.status is QueueStatus.COMPLETED for state in predecessor_states):
            return NodeReadiness(node_id, QueueStatus.READY, ("PREDECESSORS_COMPLETED",), 0, None, None)
        return NodeReadiness(
            node_id,
            QueueStatus.PENDING,
            tuple(f"UPSTREAM_PENDING:{state.node_id}" for state in predecessor_states),
            0,
            None,
            None,
        )

    def ready_nodes(self, plan: ActivityPlan, plan_ref: ObjectRef) -> tuple[NodeReadiness, ...]:
        states = tuple(self.node_readiness(plan, plan_ref, node.node_id) for node in plan.nodes)
        return tuple(state for state in states if state.status in {QueueStatus.READY, QueueStatus.RETRY_READY})

    def record_run(
        self,
        *,
        job_id: str,
        plan: ActivityPlan,
        plan_ref: ObjectRef,
        run: AgentRun,
        run_ref: ObjectRef,
    ) -> QueueAttempt:
        state = self.node_readiness(plan, plan_ref, run.node_id)
        if state.status not in {QueueStatus.READY, QueueStatus.RETRY_READY}:
            raise EHSConflictError("EHS_ACTIVITY_NODE_NOT_READY", ":".join(state.reason_codes))
        from ..validation.schemas import canonical_object_ref_for

        expected_run_ref = canonical_object_ref_for("agent-run", run.run_id, 1, run)
        if run.plan_ref != plan_ref or run_ref != expected_run_ref:
            raise EHSValidationError("EHS_AGENT_RUN_BINDING_MISMATCH", run.node_id)
        if run.attempt_id in self._attempt_ids:
            raise EHSConflictError("EHS_ATTEMPT_IMMUTABLE", run.attempt_id)
        if state.status is QueueStatus.RETRY_READY and run.previous_run_ref != state.latest_run_ref:
            raise EHSValidationError("EHS_RETRY_PREDECESSOR_MISMATCH", run.node_id)
        if state.status is QueueStatus.READY and run.previous_run_ref is not None:
            raise EHSValidationError("EHS_RETRY_PREDECESSOR_INVALID", run.node_id)

        terminal = QueueStatus.COMPLETED if run.status is AgentRunStatus.COMPLETED else QueueStatus.FAILED
        attempt = QueueAttempt(
            job_id=job_id,
            attempt_id=run.attempt_id,
            plan_ref=plan_ref,
            node_id=run.node_id,
            run_ref=run_ref,
            status=terminal,
            recorded_at=self._clock(),
            predecessor_attempt_ref=state.latest_attempt_ref,
            failure_reason_code=run.failure_reason_code,
        )
        self._attempt_ids.add(run.attempt_id)
        self._attempts.append(attempt)
        return attempt

    def history(self, job_id: str) -> tuple[QueueAttempt, ...]:
        return tuple(attempt for attempt in self._attempts if attempt.job_id == job_id)
