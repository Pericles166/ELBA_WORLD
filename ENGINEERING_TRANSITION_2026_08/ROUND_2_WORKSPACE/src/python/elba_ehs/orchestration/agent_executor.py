from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
import hashlib
from time import monotonic
from typing import Any, Callable

from ..core import EHSValidationError, ObjectRef, bundle_sha256, content_sha256, require_nonempty, require_sha256, utc_now
from ..identity.agents import AgentIdentity, AgentProvenanceStatus
from ..identity.tools import ToolCallStatus, ToolReceipt
from ..permissions.authorization import Authorizer
from ..permissions.policy import PermissionSnapshot
from .activity_plan import ActivityPlan, ActivityPlanValidator
from .provider_registry import ProviderRegistry, ProviderRequest, payload_matches_ref
from .persistence import AgentRunPersistence, PersistedExecution
from .roles import AgentRole, ROLE_ACTIVITY_PERMISSIONS
from .tool_policy import ToolPolicy, ToolRegistry


class AgentRunStatus(str, Enum):
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


@dataclass(frozen=True, slots=True)
class AgentRun:
    run_id: str
    attempt_id: str
    previous_run_ref: ObjectRef | None
    plan_ref: ObjectRef
    node_id: str
    activity_type: str
    principal_id: str
    agent_ref: ObjectRef
    agent_instance_id: str
    agent_role: str
    provider_id: str
    provider_ref: ObjectRef
    model_id: str
    model_revision_or_digest: str
    inference_configuration: tuple[tuple[str, Any], ...]
    system_prompt_sha256: str
    instruction_bundle_refs: tuple[ObjectRef, ...]
    tool_registry_ref: ObjectRef
    tool_policy_ref: ObjectRef
    tool_call_refs: tuple[ObjectRef, ...]
    permission_snapshot_ref: ObjectRef
    input_refs: tuple[ObjectRef, ...]
    input_bundle_sha256: str
    output_refs: tuple[ObjectRef, ...]
    output_bundle_sha256: str
    environment_ref: ObjectRef
    started_at: datetime
    ended_at: datetime
    nondeterminism_disclosure: tuple[tuple[str, Any], ...]
    human_intervention_refs: tuple[ObjectRef, ...]
    failure_or_limitations: tuple[str, ...]
    status: AgentRunStatus
    provider_response_id: str | None
    token_usage: tuple[tuple[str, int], ...]
    resource_usage: tuple[tuple[str, int], ...]
    failure_reason_code: str | None

    def __post_init__(self) -> None:
        for name in ("run_id", "attempt_id", "node_id", "activity_type", "principal_id", "agent_instance_id", "agent_role", "provider_id", "model_id"):
            require_nonempty(getattr(self, name), name)
        require_sha256(self.system_prompt_sha256, "system_prompt_sha256")
        require_sha256(self.input_bundle_sha256, "input_bundle_sha256")
        require_sha256(self.output_bundle_sha256, "output_bundle_sha256")
        if self.ended_at < self.started_at:
            raise EHSValidationError("EHS_AGENT_RUN_TIME_INVALID", "run ended before it started")
        if len(dict(self.token_usage)) != len(self.token_usage):
            raise EHSValidationError("EHS_PROVIDER_USAGE_DUPLICATE", "run usage keys must be unique")
        if len(dict(self.resource_usage)) != len(self.resource_usage):
            raise EHSValidationError("EHS_RESOURCE_USAGE_DUPLICATE", "resource usage keys must be unique")
        if self.status is AgentRunStatus.FAILED and not self.failure_reason_code:
            raise EHSValidationError("EHS_AGENT_FAILURE_REASON_REQUIRED", "failed run requires a reason code")
        if self.status is AgentRunStatus.COMPLETED and self.failure_reason_code is not None:
            raise EHSValidationError("EHS_AGENT_FAILURE_REASON_INVALID", "completed run cannot retain a failure code")

    @property
    def official_provenance_complete(self) -> bool:
        critical = {
            "PROVIDER_MODEL_REVISION_MISMATCH",
            "RESOURCE_BUDGET_EXCEEDED",
            "TOOL_CALL_FAILED",
        }
        return (
            self.status is AgentRunStatus.COMPLETED
            and self.provider_response_id is not None
            and bool(self.output_refs)
            and not critical.intersection(self.failure_or_limitations)
        )


@dataclass(frozen=True, slots=True)
class ExecutionResult:
    run: AgentRun
    outputs: tuple[Any, ...]
    tool_receipts: tuple[ToolReceipt, ...] = ()
    persisted: PersistedExecution | None = None

    @property
    def authoritative(self) -> bool:
        if self.persisted is None:
            return False
        from ..validation.schemas import canonical_object_ref_for

        return self.persisted.run_ref == canonical_object_ref_for(
            "agent-run", self.run.run_id, 1, self.run, at=self.run.ended_at
        )


class AgentExecutor:
    def __init__(
        self,
        providers: ProviderRegistry,
        tools: ToolRegistry,
        tool_policy: ToolPolicy,
        tool_registry_ref: ObjectRef,
        tool_policy_ref: ObjectRef | None = None,
        authorizer: Authorizer | None = None,
        persistence: AgentRunPersistence | None = None,
        clock: Callable[[], datetime] = utc_now,
        monotonic_clock: Callable[[], float] = monotonic,
    ) -> None:
        self.providers = providers
        self.tools = tools
        self.tool_policy = tool_policy
        self.tool_registry_ref = tool_registry_ref
        self.tool_policy_ref = tool_policy_ref or tool_policy.ref
        self.authorizer = authorizer or Authorizer()
        self.persistence = persistence
        self.clock = clock
        self.monotonic_clock = monotonic_clock
        self._attempt_ids: set[str] = set()
        self._run_ids: set[str] = set()
        self._attempt_counts: dict[tuple[ObjectRef, str], int] = {}

        if self.tool_registry_ref != self.tools.ref:
            raise EHSValidationError("EHS_TOOL_REGISTRY_HASH_MISMATCH", "executor binds a stale tool registry")
        if self.tool_policy_ref != self.tool_policy.ref:
            raise EHSValidationError("EHS_TOOL_POLICY_HASH_MISMATCH", "executor binds a stale tool policy")

    def execute(
        self,
        *,
        run_id: str,
        attempt_id: str,
        previous_run_ref: ObjectRef | None,
        plan: ActivityPlan,
        plan_ref: ObjectRef,
        node_id: str,
        principal_id: str,
        agent: AgentIdentity,
        agent_ref: ObjectRef,
        agent_instance_id: str,
        agent_role: str,
        provider_id: str,
        permission_snapshot: PermissionSnapshot,
        permission_snapshot_ref: ObjectRef,
        input_payloads: tuple[Any, ...],
        system_prompt: str,
        system_prompt_sha256: str,
        instruction_bundle_payloads: tuple[Any, ...],
        environment_ref: ObjectRef,
        inference_configuration: tuple[tuple[str, Any], ...] = (),
        human_intervention_refs: tuple[ObjectRef, ...] = (),
    ) -> ExecutionResult:
        require_nonempty(run_id, "run_id")
        require_nonempty(attempt_id, "attempt_id")
        if run_id in self._run_ids:
            raise EHSValidationError("EHS_AGENT_RUN_IMMUTABLE", "run ID has already been used")
        if attempt_id in self._attempt_ids:
            raise EHSValidationError("EHS_ATTEMPT_IMMUTABLE", "attempt ID has already been used")
        if agent.provenance_status is not AgentProvenanceStatus.COMPLETE:
            raise EHSValidationError("EHS_AGENT_PROVENANCE_INCOMPLETE", "agent identity is incomplete")
        from ..validation.schemas import canonical_object_ref_for

        exact_plan_ref = canonical_object_ref_for("activity-plan", plan.plan_id, plan.revision, plan)
        if plan_ref != exact_plan_ref:
            raise EHSValidationError("EHS_PLAN_HASH_MISMATCH", "plan ref does not bind exact canonical plan")
        if plan_ref.kind != "activity-plan" or plan_ref.object_id != plan.plan_id or plan_ref.revision != plan.revision:
            raise EHSValidationError("EHS_PLAN_REF_MISMATCH", "plan ref names another plan")
        if agent_ref != agent.ref:
            raise EHSValidationError("EHS_AGENT_HASH_MISMATCH", "agent ref does not bind exact identity")
        if permission_snapshot_ref != permission_snapshot.ref(revision=permission_snapshot_ref.revision):
            raise EHSValidationError(
                "EHS_PERMISSION_SNAPSHOT_HASH_MISMATCH", "execution uses a stale permission snapshot ref"
            )
        if permission_snapshot_ref != plan.permission_snapshot_ref:
            raise EHSValidationError("EHS_PLAN_PERMISSION_MISMATCH", "execution snapshot differs from plan")
        try:
            node = next(candidate for candidate in plan.nodes if candidate.node_id == node_id)
        except StopIteration as exc:
            raise EHSValidationError("EHS_ACTIVITY_NODE_UNKNOWN", node_id) from exc
        attempt_key = (plan_ref, node_id)
        if self._attempt_counts.get(attempt_key, 0) >= node.retry_policy.max_attempts:
            raise EHSValidationError("EHS_RETRY_LIMIT_EXCEEDED", node_id)
        if self._attempt_counts.get(attempt_key, 0) == 0 and previous_run_ref is not None:
            raise EHSValidationError("EHS_RETRY_PREDECESSOR_INVALID", "first attempt cannot name a predecessor")
        if self._attempt_counts.get(attempt_key, 0) > 0 and previous_run_ref is None:
            raise EHSValidationError("EHS_RETRY_PREDECESSOR_REQUIRED", "retry must bind its predecessor run")
        if len(input_payloads) != len(node.input_refs):
            raise EHSValidationError("EHS_ACTIVITY_INPUT_UNBOUND", "payload count differs from declared inputs")
        for ref, payload in zip(node.input_refs, input_payloads, strict=True):
            if not payload_matches_ref(ref, payload):
                raise EHSValidationError("EHS_ACTIVITY_INPUT_HASH_MISMATCH", ref.object_id)
        if hashlib.sha256(system_prompt.encode("utf-8")).hexdigest() != system_prompt_sha256:
            raise EHSValidationError("EHS_SYSTEM_PROMPT_HASH_MISMATCH", "prompt payload differs from declared hash")
        if len(instruction_bundle_payloads) != len(plan.instruction_bundle_refs):
            raise EHSValidationError(
                "EHS_INSTRUCTION_BUNDLE_UNBOUND", "instruction payload count differs from plan refs"
            )
        for ref, payload in zip(plan.instruction_bundle_refs, instruction_bundle_payloads, strict=True):
            if not payload_matches_ref(ref, payload):
                raise EHSValidationError("EHS_INSTRUCTION_BUNDLE_HASH_MISMATCH", ref.object_id)

        ActivityPlanValidator.validate_permissions(plan, permission_snapshot, self.tools.refs)
        self.tools.validate(node.tool_refs, self.tool_policy)
        now = self.clock()
        for capability in node.required_capabilities:
            self.authorizer.require(permission_snapshot, capability, plan.plan_id, at=now)
        if principal_id != permission_snapshot.principal_id or principal_id != plan.responsible_principal_id:
            raise EHSValidationError("EHS_AGENT_PRINCIPAL_MISMATCH", "activity principal bindings differ")
        if agent.owner_principal_id != principal_id:
            raise EHSValidationError("EHS_AGENT_OWNER_MISMATCH", "agent is owned by another principal")
        if agent.role != agent_role:
            raise EHSValidationError("EHS_AGENT_ROLE_MISMATCH", "run role differs from AgentIdentity")
        try:
            approved_role = AgentRole(agent_role)
        except ValueError as exc:
            raise EHSValidationError("EHS_AGENT_ROLE_UNKNOWN", agent_role) from exc
        if node.activity_type not in ROLE_ACTIVITY_PERMISSIONS[approved_role]:
            raise EHSValidationError(
                "EHS_AGENT_ROLE_ACTIVITY_MISMATCH",
                f"{approved_role.value} cannot execute {node.activity_type.value}",
            )
        if not set(node.required_capabilities).issubset(set(agent.allowed_capabilities)):
            raise EHSValidationError("EHS_AGENT_CAPABILITY_MISMATCH", "agent identity does not allow node capabilities")
        if agent.tool_policy_ref != self.tool_policy_ref:
            raise EHSValidationError("EHS_AGENT_TOOL_POLICY_MISMATCH", "agent binds another tool policy")
        if agent.tool_registry_ref != self.tool_registry_ref:
            raise EHSValidationError("EHS_AGENT_TOOL_REGISTRY_MISMATCH", "agent binds another tool registry")
        registered_provider, registered_provider_ref = self.providers.binding(provider_id)
        if agent.provider_ref != registered_provider_ref:
            raise EHSValidationError("EHS_AGENT_PROVIDER_MISMATCH", "provider is not the exact identity bound by agent")
        from ..identity.providers import ProviderStatus

        if registered_provider.status is not ProviderStatus.ACTIVE:
            raise EHSValidationError("EHS_PROVIDER_NOT_ACTIVE", provider_id)
        if now < agent.valid_from or (agent.valid_until is not None and now >= agent.valid_until):
            raise EHSValidationError("EHS_AGENT_IDENTITY_EXPIRED", "agent identity is not currently valid")

        self._attempt_ids.add(attempt_id)
        self._run_ids.add(run_id)
        self._attempt_counts[attempt_key] = self._attempt_counts.get(attempt_key, 0) + 1
        started = self.clock()
        started_monotonic = self.monotonic_clock()
        request = ProviderRequest(
            request_id=attempt_id,
            model_id=agent.model_id,
            model_revision_or_digest=agent.model_revision_or_digest,
            system_prompt=system_prompt,
            system_prompt_sha256=system_prompt_sha256,
            instruction_bundle_refs=plan.instruction_bundle_refs,
            instruction_bundle_payloads=instruction_bundle_payloads,
            input_refs=node.input_refs,
            input_payloads=input_payloads,
            inference_configuration=inference_configuration,
            allowed_tool_refs=node.tool_refs,
        )
        provider = self.providers.get(provider_id)
        outputs: tuple[Any, ...] = ()
        output_refs: tuple[ObjectRef, ...] = ()
        limitations: tuple[str, ...] = ()
        nondeterminism: tuple[tuple[str, Any], ...] = ()
        response_id: str | None = None
        status = AgentRunStatus.COMPLETED
        tool_refs: tuple[ObjectRef, ...] = ()
        tool_receipts: tuple[ToolReceipt, ...] = ()
        token_usage: tuple[tuple[str, int], ...] = ()
        failure_reason_code: str | None = None
        try:
            response = provider.invoke(request)
            token_usage = response.token_usage
            if response.provider_model_revision != agent.model_revision_or_digest:
                limitations = ("PROVIDER_MODEL_REVISION_MISMATCH",) + response.limitations
            else:
                limitations = response.limitations
            if len(node.output_kinds) == 1:
                outputs = (response.output,)
            elif isinstance(response.output, tuple) and len(response.output) == len(node.output_kinds):
                outputs = response.output
            else:
                raise EHSValidationError(
                    "EHS_AGENT_OUTPUT_ARITY_MISMATCH", "provider outputs do not match declared output kinds"
                )
            output_refs = tuple(
                ObjectRef("agent-output", f"{run_id}:{index}:{kind}", 1, content_sha256(output))
                for index, (kind, output) in enumerate(zip(node.output_kinds, outputs, strict=True))
            )
            nondeterminism = response.nondeterminism_disclosure
            response_id = response.response_id
            tool_receipts = response.tool_receipts
            if len({receipt.call_id for receipt in tool_receipts}) != len(tool_receipts):
                raise EHSValidationError("EHS_TOOL_RECEIPT_DUPLICATE", "tool call IDs must be unique per attempt")
            for receipt in tool_receipts:
                if receipt.attempt_id != attempt_id:
                    raise EHSValidationError("EHS_TOOL_RECEIPT_ATTEMPT_MISMATCH", receipt.call_id)
                if receipt.permission_snapshot_ref != permission_snapshot_ref:
                    raise EHSValidationError("EHS_TOOL_RECEIPT_PERMISSION_MISMATCH", receipt.call_id)
                if receipt.tool_ref not in node.tool_refs:
                    raise EHSValidationError("EHS_TOOL_RECEIPT_TOOL_MISMATCH", receipt.call_id)
                self.tools.validate((receipt.tool_ref,), self.tool_policy)
            tool_refs = tuple(receipt.ref for receipt in tool_receipts)
            usage = response.usage
            elapsed_milliseconds = max(0, int((self.monotonic_clock() - started_monotonic) * 1000))
            if (
                usage.get("input_units", 0) > node.budget.max_input_units
                or usage.get("output_units", 0) > node.budget.max_output_units
                or len(tool_receipts) > node.budget.max_tool_calls
                or elapsed_milliseconds > node.budget.max_wall_seconds * 1000
            ):
                status = AgentRunStatus.FAILED
                failure_reason_code = "RESOURCE_BUDGET_EXCEEDED"
                limitations = ("RESOURCE_BUDGET_EXCEEDED",) + limitations
                outputs = ()
                output_refs = ()
            elif any(receipt.status is not ToolCallStatus.COMPLETED for receipt in tool_receipts):
                status = AgentRunStatus.FAILED
                failure_reason_code = "TOOL_CALL_FAILED"
                limitations = ("TOOL_CALL_FAILED",) + limitations
                outputs = ()
                output_refs = ()
        except Exception as exc:  # provider failures become immutable failed attempts
            status = AgentRunStatus.FAILED
            failure_reason_code = exc.code if isinstance(exc, EHSValidationError) else "PROVIDER_FAILURE"
            limitations = (failure_reason_code, f"failure_type:{type(exc).__name__}")
            outputs = ()
            output_refs = ()
            tool_receipts = ()
            tool_refs = ()
        ended = self.clock()
        elapsed_milliseconds = max(0, int((self.monotonic_clock() - started_monotonic) * 1000))
        usage_map = dict(token_usage)
        resource_usage = (
            ("input_units", usage_map.get("input_units", 0)),
            ("output_units", usage_map.get("output_units", 0)),
            ("tool_calls", len(tool_receipts)),
            ("wall_milliseconds", elapsed_milliseconds),
        )
        run = AgentRun(
            run_id=run_id,
            attempt_id=attempt_id,
            previous_run_ref=previous_run_ref,
            plan_ref=plan_ref,
            node_id=node_id,
            activity_type=node.activity_type.value,
            principal_id=principal_id,
            agent_ref=agent_ref,
            agent_instance_id=agent_instance_id,
            agent_role=agent_role,
            provider_id=provider_id,
            provider_ref=registered_provider_ref,
            model_id=agent.model_id,
            model_revision_or_digest=agent.model_revision_or_digest,
            inference_configuration=inference_configuration,
            system_prompt_sha256=system_prompt_sha256,
            instruction_bundle_refs=plan.instruction_bundle_refs,
            tool_registry_ref=self.tool_registry_ref,
            tool_policy_ref=self.tool_policy_ref,
            tool_call_refs=tool_refs,
            permission_snapshot_ref=permission_snapshot_ref,
            input_refs=node.input_refs,
            input_bundle_sha256=bundle_sha256(node.input_refs),
            output_refs=output_refs,
            output_bundle_sha256=bundle_sha256(output_refs),
            environment_ref=environment_ref,
            started_at=started,
            ended_at=ended,
            nondeterminism_disclosure=nondeterminism,
            human_intervention_refs=human_intervention_refs,
            failure_or_limitations=limitations,
            status=status,
            provider_response_id=response_id,
            token_usage=token_usage,
            resource_usage=resource_usage,
            failure_reason_code=failure_reason_code,
        )
        result = ExecutionResult(run, outputs, tool_receipts)
        if self.persistence is not None:
            result = ExecutionResult(run, outputs, tool_receipts, self.persistence.persist(result))
        return result
