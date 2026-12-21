"""Failure-atomic world transaction orchestration."""

from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping

from .canonical_json import canonical_sha256
from .identity import HistoricalInstant
from .scheduler import SchedulePlan, Scheduler, TransactionCandidate


@dataclass(frozen=True)
class AttemptReceipt:
    attempt_id: str
    parent_hash: str
    status: str
    error_code: str | None
    details: Mapping[str, object]


@dataclass(frozen=True)
class CommitResult:
    candidate: TransactionCandidate
    checkpoint_hash: str
    receipt: AttemptReceipt


class WorldTransactionEngine:
    def __init__(self, scheduler: Scheduler):
        self.scheduler = scheduler

    def execute(self, *, attempt_id: str, snapshot_values: Mapping[str, object], parent_hash: str, due_items: tuple[object, ...], at: HistoricalInstant, expected_parent_hash: str) -> CommitResult:
        if parent_hash != expected_parent_hash:
            raise ValueError("EW-STATE-409-PARENT_CHANGED")
        try:
            plan = self.scheduler.plan(due_items, at)
            candidate = self.scheduler.execute(plan, MappingProxyType(dict(snapshot_values)), parent_hash)
            checkpoint_hash = canonical_sha256({"candidate_hash": candidate.content_hash, "parent_hash": parent_hash, "valid_time": at.to_dict()})
            receipt = AttemptReceipt(attempt_id, parent_hash, "COMMITTED", None, MappingProxyType({"checkpoint_hash": checkpoint_hash, "scheduler_manifest_hash": plan.manifest_hash}))
            return CommitResult(candidate, checkpoint_hash, receipt)
        except Exception as error:
            code = getattr(error, "code", None) or (str(error) if str(error).startswith("EW-") else "EW-RUNTIME-500-FAILED_ROLLED_BACK")
            # Receipt contains diagnostics only; no candidate or world-state object escapes.
            raise TransactionFailure(AttemptReceipt(attempt_id, parent_hash, "FAILED_ROLLED_BACK", code, MappingProxyType({"error_type": type(error).__name__}))) from error


class TransactionFailure(RuntimeError):
    def __init__(self, receipt: AttemptReceipt):
        self.receipt = receipt
        super().__init__(receipt.error_code)
