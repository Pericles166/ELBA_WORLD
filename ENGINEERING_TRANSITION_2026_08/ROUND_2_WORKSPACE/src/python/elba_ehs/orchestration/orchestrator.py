from __future__ import annotations

from typing import Any

from ..core import EHSValidationError, ObjectRef
from .activity_plan import ActivityPlan
from .agent_executor import AgentExecutor, ExecutionResult
from .queue import ActivityQueue, QueueAttempt, QueueStatus


class ActivityOrchestrator:
    """Synchronous authority-safe entry point for executing a versioned DAG."""

    def __init__(self, executor: AgentExecutor, queue: ActivityQueue) -> None:
        self.executor = executor
        self.queue = queue

    def execute_ready_node(
        self,
        *,
        job_id: str,
        run_id: str,
        attempt_id: str,
        plan: ActivityPlan,
        plan_ref: ObjectRef,
        node_id: str,
        **execution_arguments: Any,
    ) -> tuple[ExecutionResult, QueueAttempt]:
        readiness = self.queue.node_readiness(plan, plan_ref, node_id)
        if readiness.status not in {QueueStatus.READY, QueueStatus.RETRY_READY}:
            raise EHSValidationError("EHS_ACTIVITY_NODE_NOT_READY", ":".join(readiness.reason_codes))
        result = self.executor.execute(
            run_id=run_id,
            attempt_id=attempt_id,
            previous_run_ref=readiness.latest_run_ref,
            plan=plan,
            plan_ref=plan_ref,
            node_id=node_id,
            **execution_arguments,
        )
        if result.persisted is None:
            raise EHSValidationError(
                "EHS_AGENT_RUN_NOT_PERSISTED", "orchestrated execution requires immutable run persistence"
            )
        attempt = self.queue.record_run(
            job_id=job_id,
            plan=plan,
            plan_ref=plan_ref,
            run=result.run,
            run_ref=result.persisted.run_ref,
        )
        return result, attempt
