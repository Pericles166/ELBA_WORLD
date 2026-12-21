"""Immutable persistence boundary for Agent execution artifacts.

Provider output is not authoritative merely because it exists in memory.  This
module persists output payloads through the governed activity-output boundary,
then persists the canonical AgentRun and canonical ToolInvocation records in
the same EHS object store.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol, TYPE_CHECKING, runtime_checkable

from ..core import AppendReceipt, EHSValidationError, ObjectRef, ToolInvocationRecord, content_sha256

if TYPE_CHECKING:  # avoid an import cycle at runtime
    from .agent_executor import ExecutionResult


@runtime_checkable
class GovernedAgentStore(Protocol):
    def append(
        self,
        *,
        kind: str,
        object_id: str,
        revision: int,
        value: Any,
        predecessor_ref: ObjectRef | None = None,
    ) -> AppendReceipt: ...

    def append_activity_output(self, *, expected_ref: ObjectRef, value: Any) -> AppendReceipt: ...

    def resolve_activity_output(self, ref: ObjectRef) -> Any: ...

    def append_tool_receipt(self, *, expected_ref: ObjectRef, value: Any) -> AppendReceipt: ...

    def resolve_tool_receipt(self, ref: ObjectRef) -> Any: ...


@dataclass(frozen=True, slots=True)
class PersistedExecution:
    run_ref: ObjectRef
    output_refs: tuple[ObjectRef, ...]
    tool_receipt_refs: tuple[ObjectRef, ...]
    tool_invocation_refs: tuple[ObjectRef, ...]
    append_receipts: tuple[AppendReceipt, ...]


@runtime_checkable
class AgentRunPersistence(Protocol):
    def persist(self, result: "ExecutionResult") -> PersistedExecution: ...


class AppendOnlyAgentRunPersistence:
    """Persist one completed or failed attempt without rewriting any artifact."""

    def __init__(self, store: GovernedAgentStore) -> None:
        self.store = store

    def persist(self, result: "ExecutionResult") -> PersistedExecution:
        run = result.run
        if len(run.output_refs) != len(result.outputs):
            raise EHSValidationError("EHS_AGENT_OUTPUT_BINDING_MISMATCH", "run output refs/payloads differ")
        if len(run.tool_call_refs) != len(result.tool_receipts):
            raise EHSValidationError("EHS_TOOL_RECEIPT_BINDING_MISMATCH", "run tool refs/receipts differ")

        receipts: list[AppendReceipt] = []
        for expected_ref, output in zip(run.output_refs, result.outputs, strict=True):
            if expected_ref.kind != "agent-output" or content_sha256(output) != expected_ref.sha256:
                raise EHSValidationError("EHS_AGENT_OUTPUT_HASH_MISMATCH", expected_ref.object_id)
            output_receipt = self.store.append_activity_output(expected_ref=expected_ref, value=output)
            if output_receipt.ref != expected_ref or self.store.resolve_activity_output(expected_ref) != output:
                raise EHSValidationError("EHS_AGENT_OUTPUT_PERSISTENCE_MISMATCH", expected_ref.object_id)
            receipts.append(output_receipt)

        # A provider-returned ToolReceipt causally precedes the AgentRun that
        # names it.  Persist it as an exact raw CAS value before the run, then
        # create the canonical run-bound ToolInvocationRecord below.  The raw
        # receipt is not an EHS domain object and does not form a second ledger.
        tool_refs: list[ObjectRef] = []
        for expected_ref, tool_receipt in zip(run.tool_call_refs, result.tool_receipts, strict=True):
            actual_ref = tool_receipt.ref
            if actual_ref != expected_ref or content_sha256(tool_receipt) != expected_ref.sha256:
                raise EHSValidationError("EHS_TOOL_RECEIPT_HASH_MISMATCH", tool_receipt.call_id)
            receipt = self.store.append_tool_receipt(expected_ref=expected_ref, value=tool_receipt)
            if receipt.ref != expected_ref or self.store.resolve_tool_receipt(expected_ref) != tool_receipt:
                raise EHSValidationError("EHS_TOOL_RECEIPT_PERSISTENCE_MISMATCH", tool_receipt.call_id)
            receipts.append(receipt)
            tool_refs.append(actual_ref)

        from ..validation.schemas import canonical_object_ref_for

        run_ref = canonical_object_ref_for("agent-run", run.run_id, 1, run)
        run_receipt = self.store.append(
            kind=run_ref.kind, object_id=run_ref.object_id, revision=run_ref.revision, value=run
        )
        if run_receipt.ref != run_ref:
            raise EHSValidationError("EHS_AGENT_RUN_CANONICAL_REF_MISMATCH", run.run_id)
        receipts.append(run_receipt)
        invocation_refs: list[ObjectRef] = []
        for tool_receipt in result.tool_receipts:
            invocation = ToolInvocationRecord(
                invocation_id=tool_receipt.call_id,
                revision=1,
                agent_run_ref=run_ref,
                tool_ref=tool_receipt.tool_ref,
                input_sha256=tool_receipt.input_sha256,
                output_sha256=tool_receipt.output_sha256,
                started_at=tool_receipt.started_at,
                ended_at=tool_receipt.ended_at,
                permission_snapshot_ref=tool_receipt.permission_snapshot_ref,
                status=tool_receipt.status.value,
                limitations=tool_receipt.limitations,
                provenance_refs=(tool_receipt.ref,),
            )
            invocation_ref = canonical_object_ref_for(
                "tool-invocation", invocation.invocation_id, invocation.revision, invocation
            )
            invocation_receipt = self.store.append(
                kind=invocation_ref.kind,
                object_id=invocation_ref.object_id,
                revision=invocation_ref.revision,
                value=invocation,
            )
            if invocation_receipt.ref != invocation_ref:
                raise EHSValidationError("EHS_TOOL_INVOCATION_CANONICAL_REF_MISMATCH", invocation.invocation_id)
            receipts.append(invocation_receipt)
            invocation_refs.append(invocation_ref)
        return PersistedExecution(
            run_ref,
            run.output_refs,
            tuple(tool_refs),
            tuple(invocation_refs),
            tuple(receipts),
        )
