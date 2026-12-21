from __future__ import annotations

import unittest
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from elba_ehs.catalog.store import EHSObjectStore, SQLiteEHSObjectStore
from elba_ehs.core import EHSValidationError, ObjectRef, ToolInvocationRecord, content_sha256, object_ref_for
from elba_ehs.identity.agents import AgentIdentity
from elba_ehs.identity.providers import ProviderIdentity, ProviderStatus
from elba_ehs.identity.tools import ToolCallStatus, ToolIdentity, ToolReceipt
from elba_ehs.orchestration.activity_plan import ActivityNode, ActivityPlan, ActivityType, ResourceBudget, RetryPolicy
from elba_ehs.orchestration.agent_executor import AgentExecutor, AgentRunStatus
from elba_ehs.orchestration.orchestrator import ActivityOrchestrator
from elba_ehs.orchestration.persistence import AppendOnlyAgentRunPersistence
from elba_ehs.orchestration.provider_registry import ProviderRegistry
from elba_ehs.orchestration.provider_registry import ProviderResponse
from elba_ehs.orchestration.providers.deterministic_test import DeterministicTestProvider
from elba_ehs.orchestration.tool_policy import ToolPolicy, ToolRegistry
from elba_ehs.orchestration.queue import ActivityQueue, QueueStatus
from elba_ehs.orchestration.roles import AgentRole, ROLE_ACTIVITY_PERMISSIONS
from elba_ehs.permissions.capabilities import Capability
from elba_ehs.validation.schemas import canonical_object_ref_for

from .fixtures import NOW, ref, sha, snapshot


class _ToolUsingProvider:
    provider_id = "deterministic-test"

    def __init__(self, *, tool_ref: ObjectRef, permission_snapshot_ref: ObjectRef) -> None:
        self.tool_ref = tool_ref
        self.permission_snapshot_ref = permission_snapshot_ref

    def invoke(self, request):
        tool_input = {"query": "exact bound lookup", "input_refs": request.input_refs}
        tool_output = {"result": "content-bound tool result"}
        receipt = ToolReceipt(
            call_id=f"tool-call-{request.request_id}",
            attempt_id=request.request_id,
            tool_ref=self.tool_ref,
            permission_snapshot_ref=self.permission_snapshot_ref,
            input_sha256=content_sha256(tool_input),
            output_sha256=content_sha256(tool_output),
            status=ToolCallStatus.COMPLETED,
            started_at=NOW,
            ended_at=NOW + timedelta(seconds=1),
        )
        return ProviderResponse(
            response_id=f"tool-response-{request.request_id}",
            output={"claim": "tool-assisted but source-bound"},
            provider_model_revision=request.model_revision_or_digest,
            token_usage=(("input_units", 1), ("output_units", 1)),
            tool_receipts=(receipt,),
            nondeterminism_disclosure=(("deterministic", True),),
        )


def build_execution(
    *,
    model_revision: str = "model-digest-v1",
    provider=None,
    with_tool: bool = False,
    run_store=None,
):
    input_payload = {"observation": "bound input"}
    input_ref = ObjectRef("agent-input", "evidence-1", 1, content_sha256(input_payload))
    tools = ToolRegistry()
    tool_refs: tuple[ObjectRef, ...] = ()
    required_capabilities = (Capability.AGENT_ACTIVITY_SUBMIT.value,)
    if with_tool:
        tool_identity = ToolIdentity(
            tool_id="source-lookup",
            version="1.0.0",
            implementation_sha256=sha("source-lookup-implementation"),
            capability=Capability.CLAIM_DRAFT.value,
        )
        tool_ref = tool_identity.ref()
        tools.register(tool_ref, tool_identity)
        tool_refs = (tool_ref,)
        required_capabilities += (Capability.CLAIM_DRAFT.value,)
    tool_policy = ToolPolicy("policy-1", 1, tool_refs)
    permission = snapshot(*required_capabilities)
    permission_ref = object_ref_for("permission-snapshot", "snapshot-a", 1, permission)
    node = ActivityNode(
        "node-1",
        ActivityType.CLAIM,
        (input_ref,),
        ("claim",),
        tool_refs,
        required_capabilities,
        ResourceBudget(100, 100, 2, 60),
        RetryPolicy(2, ("PROVIDER_FAILURE",)),
        True,
    )
    instruction_payload = {"rules": ["retain uncertainty", "cite exact inputs"]}
    instruction_ref = object_ref_for("instruction-bundle", "instructions", 1, instruction_payload)
    plan = ActivityPlan(
        "plan-1",
        1,
        ref("research-charter", "charter-1"),
        (ref("research-question", "question-1"),),
        (node,),
        (),
        permission.principal_id,
        permission_ref,
        ref("review-profile", "strict"),
        (instruction_ref,),
    )
    plan_ref = canonical_object_ref_for("activity-plan", "plan-1", 1, plan)
    adapter = provider or (
        _ToolUsingProvider(tool_ref=tool_refs[0], permission_snapshot_ref=permission_ref)
        if with_tool
        else DeterministicTestProvider()
    )
    adapter_ref = ref("provider-adapter", adapter.provider_id, seed="deterministic-adapter")
    provider_identity = ProviderIdentity(
        provider_id=adapter.provider_id,
        revision=1,
        provider_name="Deterministic test provider",
        service_class="LOCAL_TEST",
        model_registry_ref=ref("provider-model-registry", adapter.provider_id),
        data_policy_ref=ref("provider-data-policy", adapter.provider_id),
        status=ProviderStatus.ACTIVE,
        adapter_ref=adapter_ref,
        provenance_refs=(adapter_ref,),
    )
    provider_ref = provider_identity.ref()
    agent = AgentIdentity(
        agent_id="agent-1",
        revision=1,
        owner_principal_id=permission.principal_id,
        role="RESEARCHER",
        provider_ref=provider_ref,
        model_id="model-a",
        model_revision_or_digest=model_revision,
        system_configuration_sha256=sha("configuration"),
        tool_registry_ref=tools.ref,
        tool_policy_ref=tool_policy.ref,
        retrieval_index_refs=(),
        allowed_capabilities=required_capabilities,
        valid_from=NOW,
    )
    agent_ref = agent.ref
    registry = ProviderRegistry()
    registry.register(adapter, identity=provider_identity, identity_ref=provider_ref)
    run_store = EHSObjectStore() if run_store is None else run_store
    executor = AgentExecutor(
        registry,
        tools,
        tool_policy,
        tools.ref,
        tool_policy_ref=tool_policy.ref,
        persistence=AppendOnlyAgentRunPersistence(run_store),
        clock=lambda: NOW,
    )
    kwargs = dict(
        plan=plan,
        plan_ref=plan_ref,
        node_id="node-1",
        principal_id=permission.principal_id,
        agent=agent,
        agent_ref=agent_ref,
        agent_instance_id="agent-instance-1",
        agent_role="RESEARCHER",
        provider_id="deterministic-test",
        permission_snapshot=permission,
        permission_snapshot_ref=permission_ref,
        input_payloads=(input_payload,),
        system_prompt="system-prompt",
        system_prompt_sha256=sha("system-prompt"),
        instruction_bundle_payloads=(instruction_payload,),
        environment_ref=ref("environment", "test"),
    )
    return executor, kwargs


class AgentProvenanceTests(unittest.TestCase):
    def assert_tool_chain_resolves(self, store, result) -> None:
        self.assertEqual(1, len(result.run.tool_call_refs))
        self.assertEqual(result.run.tool_call_refs, result.persisted.tool_receipt_refs)
        self.assertEqual(1, len(result.persisted.tool_invocation_refs))
        receipt_ref = result.run.tool_call_refs[0]
        invocation_ref = result.persisted.tool_invocation_refs[0]
        receipt = store.resolve_tool_receipt(receipt_ref)
        self.assertEqual(receipt_ref, receipt.ref)
        self.assertEqual(receipt, store.resolve(receipt_ref))
        invocation = store.resolve(invocation_ref)
        self.assertIsInstance(invocation, ToolInvocationRecord)
        self.assertEqual(result.persisted.run_ref, invocation.agent_run_ref)
        self.assertEqual((receipt_ref,), invocation.provenance_refs)
        sequences = {item.ref: item.sequence for item in result.persisted.append_receipts}
        self.assertLess(sequences[receipt_ref], sequences[result.persisted.run_ref])
        self.assertLess(sequences[result.persisted.run_ref], sequences[invocation_ref])
        store.verify()

    def test_completed_run_binds_plan_inputs_model_tools_and_outputs(self) -> None:
        executor, kwargs = build_execution()
        result = executor.execute(run_id="run-1", attempt_id="attempt-1", previous_run_ref=None, **kwargs)
        self.assertEqual(AgentRunStatus.COMPLETED, result.run.status)
        self.assertEqual(kwargs["plan_ref"], result.run.plan_ref)
        self.assertEqual(kwargs["input_payloads"][0], {"observation": "bound input"})
        self.assertEqual(result.run.output_refs[0].sha256, content_sha256(result.outputs[0]))
        self.assertEqual("model-digest-v1", result.run.model_revision_or_digest)
        self.assertEqual((("input_units", 1), ("output_units", 1)), result.run.token_usage)
        self.assertTrue(result.run.official_provenance_complete)
        self.assertTrue(result.authoritative)
        self.assertEqual(result.run, executor.persistence.store.resolve(result.persisted.run_ref))
        self.assertEqual(
            result.outputs[0],
            executor.persistence.store.resolve_activity_output(result.run.output_refs[0]),
        )

    def test_all_approved_roles_have_an_explicit_activity_matrix(self) -> None:
        expected = {
            AgentRole.RESEARCHER: frozenset(
                {ActivityType.SEARCH, ActivityType.QUESTION, ActivityType.CLAIM}
            ),
            AgentRole.SOURCE_ANALYST: frozenset(
                {ActivityType.INGEST, ActivityType.EXTRACT, ActivityType.SEARCH}
            ),
            AgentRole.CAUSAL_ANALYST: frozenset(
                {ActivityType.CLAIM, ActivityType.EXPLAIN}
            ),
            AgentRole.COUNTERFACTUAL_ANALYST: frozenset({ActivityType.COMPARE}),
            AgentRole.RED_TEAM_REVIEWER: frozenset({ActivityType.REVIEW}),
            AgentRole.SYNTHESIZER: frozenset({ActivityType.SYNTHESIZE}),
            AgentRole.WRITER: frozenset({ActivityType.WRITE}),
            AgentRole.EDITOR: frozenset({ActivityType.EDIT}),
        }
        self.assertEqual(expected, dict(ROLE_ACTIVITY_PERMISSIONS))
        self.assertEqual(set(ActivityType), set().union(*ROLE_ACTIVITY_PERMISSIONS.values()))

    def test_agent_role_cannot_execute_another_roles_activity(self) -> None:
        executor, kwargs = build_execution()
        source_analyst = replace(kwargs["agent"], role=AgentRole.SOURCE_ANALYST.value)
        with self.assertRaisesRegex(EHSValidationError, "EHS_AGENT_ROLE_ACTIVITY_MISMATCH"):
            executor.execute(
                run_id="run-role-mismatch",
                attempt_id="attempt-role-mismatch",
                previous_run_ref=None,
                **(
                    kwargs
                    | {
                        "agent": source_analyst,
                        "agent_ref": source_analyst.ref,
                        "agent_role": source_analyst.role,
                    }
                ),
            )

    def test_unknown_model_revision_blocks_agent_activity(self) -> None:
        executor, kwargs = build_execution(model_revision="UNKNOWN")
        with self.assertRaisesRegex(EHSValidationError, "EHS_AGENT_PROVENANCE_INCOMPLETE"):
            executor.execute(run_id="run-1", attempt_id="attempt-1", previous_run_ref=None, **kwargs)

    def test_retry_never_overwrites_failed_attempt(self) -> None:
        executor, kwargs = build_execution(provider=DeterministicTestProvider(failures_before_success=1))
        first = executor.execute(run_id="run-1", attempt_id="attempt-1", previous_run_ref=None, **kwargs)
        self.assertEqual(AgentRunStatus.FAILED, first.run.status)
        self.assertFalse(first.run.official_provenance_complete)
        first_ref = first.persisted.run_ref
        second = executor.execute(run_id="run-2", attempt_id="attempt-2", previous_run_ref=first_ref, **kwargs)
        self.assertEqual(AgentRunStatus.COMPLETED, second.run.status)
        self.assertEqual(first_ref, second.run.previous_run_ref)
        with self.assertRaisesRegex(EHSValidationError, "EHS_ATTEMPT_IMMUTABLE"):
            executor.execute(run_id="run-3", attempt_id="attempt-1", previous_run_ref=first_ref, **kwargs)

    def test_prompt_and_instruction_payloads_must_match_exact_hashes(self) -> None:
        executor, kwargs = build_execution()
        with self.assertRaisesRegex(EHSValidationError, "EHS_SYSTEM_PROMPT_HASH_MISMATCH"):
            executor.execute(
                run_id="run-prompt",
                attempt_id="attempt-prompt",
                previous_run_ref=None,
                **(kwargs | {"system_prompt": "substituted prompt"}),
            )
        with self.assertRaisesRegex(EHSValidationError, "EHS_INSTRUCTION_BUNDLE_HASH_MISMATCH"):
            executor.execute(
                run_id="run-instruction",
                attempt_id="attempt-instruction",
                previous_run_ref=None,
                **(kwargs | {"instruction_bundle_payloads": ({"rules": ["substituted"]},)}),
            )

    def test_nonempty_tool_chain_is_resolvable_in_memory_and_after_sqlite_restart(self) -> None:
        executor, kwargs = build_execution(with_tool=True)
        result = executor.execute(
            run_id="run-tool-memory",
            attempt_id="attempt-tool-memory",
            previous_run_ref=None,
            **kwargs,
        )
        self.assert_tool_chain_resolves(executor.persistence.store, result)

        with TemporaryDirectory(prefix="elba-ehs-tool-cas-") as temporary_directory:
            database = Path(temporary_directory) / "ehs.sqlite3"
            with SQLiteEHSObjectStore(database) as durable:
                durable_executor, durable_kwargs = build_execution(
                    with_tool=True,
                    run_store=durable,
                )
                durable_result = durable_executor.execute(
                    run_id="run-tool-durable",
                    attempt_id="attempt-tool-durable",
                    previous_run_ref=None,
                    **durable_kwargs,
                )
                self.assert_tool_chain_resolves(durable, durable_result)
                durable_run_ref = durable_result.persisted.run_ref
                durable_receipt_refs = durable_result.persisted.tool_receipt_refs
                durable_invocation_refs = durable_result.persisted.tool_invocation_refs

            with SQLiteEHSObjectStore(database) as reopened:
                self.assertEqual(durable_result.run, reopened.resolve(durable_run_ref))
                for receipt_ref in durable_receipt_refs:
                    self.assertEqual(receipt_ref, reopened.resolve_tool_receipt(receipt_ref).ref)
                for invocation_ref in durable_invocation_refs:
                    invocation = reopened.resolve(invocation_ref)
                    self.assertEqual(durable_run_ref, invocation.agent_run_ref)
                    self.assertIn(invocation.provenance_refs[0], durable_receipt_refs)
                reopened.verify()

    def test_dag_failure_blocks_downstream_until_exact_retry_succeeds(self) -> None:
        executor, kwargs = build_execution(
            provider=DeterministicTestProvider(failures_before_success=1)
        )
        node_1 = kwargs["plan"].nodes[0]
        node_2 = replace(node_1, node_id="node-2")
        plan = replace(kwargs["plan"], nodes=(node_1, node_2), edges=(("node-1", "node-2"),))
        plan_ref = canonical_object_ref_for("activity-plan", plan.plan_id, plan.revision, plan)
        kwargs |= {"plan": plan, "plan_ref": plan_ref}
        queue = ActivityQueue(clock=lambda: NOW)
        orchestrator = ActivityOrchestrator(executor, queue)

        first, first_attempt = orchestrator.execute_ready_node(
            job_id="job-1",
            run_id="run-failed",
            attempt_id="attempt-failed",
            node_id="node-1",
            **{key: value for key, value in kwargs.items() if key != "node_id"},
        )
        self.assertEqual(AgentRunStatus.FAILED, first.run.status)
        blocked = queue.node_readiness(plan, plan_ref, "node-2")
        self.assertEqual(QueueStatus.BLOCKED, blocked.status)

        second, second_attempt = orchestrator.execute_ready_node(
            job_id="job-1",
            run_id="run-retry",
            attempt_id="attempt-retry",
            node_id="node-1",
            **{key: value for key, value in kwargs.items() if key != "node_id"},
        )
        self.assertEqual(AgentRunStatus.COMPLETED, second.run.status)
        self.assertEqual(first.persisted.run_ref, second.run.previous_run_ref)
        self.assertEqual(first_attempt.ref, second_attempt.predecessor_attempt_ref)
        self.assertEqual(QueueStatus.READY, queue.node_readiness(plan, plan_ref, "node-2").status)
