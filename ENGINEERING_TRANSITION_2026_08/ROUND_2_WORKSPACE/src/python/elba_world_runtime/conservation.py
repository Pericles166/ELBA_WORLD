"""Conservation accounts, explicit boundary sources/sinks, and residual limits."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AccountMovement:
    movement_id: str
    account_id: str
    amount: float
    unit: str
    source_id: str | None
    target_id: str | None
    external_boundary: bool = False


@dataclass(frozen=True)
class ConservationContract:
    account_id: str
    unit: str
    tolerance: float
    initial_balance: float
    permitted_external_sources: frozenset[str] = frozenset()
    permitted_external_sinks: frozenset[str] = frozenset()


@dataclass(frozen=True)
class ConservationReport:
    account_id: str
    debits: float
    credits: float
    external_net: float
    residual: float
    passed: bool


def validate_conservation(contract: ConservationContract, movements: tuple[AccountMovement, ...]) -> ConservationReport:
    debits = credits = external = 0.0
    for movement in movements:
        if movement.account_id != contract.account_id or movement.unit != contract.unit:
            raise ValueError("conservation account/unit mismatch")
        if movement.source_id is not None:
            debits += movement.amount
        if movement.target_id is not None:
            credits += movement.amount
        if movement.external_boundary:
            if movement.source_id is None:
                if (movement.target_id or "") not in contract.permitted_external_sources:
                    raise ValueError("undeclared external source")
                external += movement.amount
            elif movement.target_id is None:
                if (movement.source_id or "") not in contract.permitted_external_sinks:
                    raise ValueError("undeclared external sink")
                external -= movement.amount
    residual = credits - debits - external
    return ConservationReport(contract.account_id, debits, credits, external, residual, abs(residual) <= contract.tolerance)


def require_conservation(report: ConservationReport) -> None:
    if not report.passed:
        raise ValueError(f"material conservation residual: {report.residual}")
