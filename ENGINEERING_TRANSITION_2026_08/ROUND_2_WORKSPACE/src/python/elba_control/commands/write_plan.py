"""Closed control-route write-plan and validation-receipt policy."""

from __future__ import annotations

from typing import Any, Mapping

from elba_world_runtime.canonical_json import canonical_sha256

from ..protocol.command_actions import NORMATIVE_COMMAND_TYPES


ZERO_DOMAIN_WRITE_COMMANDS = frozenset(
    {
        "world_execution.preflight",
        "legacy_run_package.validate",
        "legacy_tranche_package.validate",
        "canon_delivery.validate",
        "evidence_admission.validate",
        "activity_plan.validate",
        "citation.validate_binding",
        "review_assignment.evaluate",
        "revision.validate",
        "dependency_impact.preview",
        "governance_package.validate",
    }
)

PLAN_REQUIRED_COMMANDS = frozenset(NORMATIVE_COMMAND_TYPES) - ZERO_DOMAIN_WRITE_COMMANDS
PLAN_PRODUCING_VALIDATORS = frozenset({"canon_delivery.validate", "governance_package.validate"})
NULL_PLAN_ZERO_WRITE_COMMANDS = ZERO_DOMAIN_WRITE_COMMANDS - PLAN_PRODUCING_VALIDATORS
WRITE_PLAN_DISPOSITION = {
    command_type: (
        "PLAN_PRODUCING_VALIDATOR"
        if command_type in PLAN_PRODUCING_VALIDATORS
        else "AUTHORITATIVE_PLAN_REQUIRED"
        if command_type in PLAN_REQUIRED_COMMANDS
        else "ZERO_DOMAIN_WRITE"
    )
    for command_type in NORMATIVE_COMMAND_TYPES
}

_FAMILY = {
    "canon_delivery.validate": "canon_delivery",
    "canon_delivery.commit": "canon_delivery",
    "governance_package.validate": "governance_package",
    "governance_package.commit": "governance_package",
}
_COMMIT_COMMANDS = {
    "canon_delivery.validate": ("canon_delivery.commit",),
    "canon_delivery.commit": ("canon_delivery.commit",),
    "governance_package.validate": ("governance_package.commit",),
    "governance_package.commit": ("governance_package.commit",),
}


def command_family(command_type: str) -> str:
    if command_type not in NORMATIVE_COMMAND_TYPES:
        raise ValueError(f"unknown command has no write-plan family: {command_type}")
    return _FAMILY.get(command_type, command_type)


def commit_command_types(command_type: str) -> tuple[str, ...]:
    if command_type not in NORMATIVE_COMMAND_TYPES:
        raise ValueError(f"unknown command has no commit binding: {command_type}")
    return _COMMIT_COMMANDS.get(command_type, (command_type,))


def planned_parameters(command_type: str, parameters: Mapping[str, Any]) -> Mapping[str, Any]:
    """Return the exact intent material which must survive validate-to-commit.

    Governance authority is inside the exact package.  Canon validation and
    commit carry the identical caller-owned package, expected digest and
    authority envelope; structural validation is recomputed inside the typed
    gateway and is never accepted as caller input.  Every other route binds
    its complete parameter object.
    """

    if command_type.startswith("governance_package."):
        return {"package": parameters.get("package")}
    if command_type.startswith("canon_delivery."):
        return dict(parameters)
    return dict(parameters)


def planned_parameters_sha256(command_type: str, parameters: Mapping[str, Any]) -> str:
    return canonical_sha256(planned_parameters(command_type, parameters))


if len(ZERO_DOMAIN_WRITE_COMMANDS | PLAN_REQUIRED_COMMANDS) != 69:
    raise RuntimeError("every normative command must have one closed write-plan disposition")
if ZERO_DOMAIN_WRITE_COMMANDS & PLAN_REQUIRED_COMMANDS:
    raise RuntimeError("zero-write and plan-required commands must be disjoint")
if len(WRITE_PLAN_DISPOSITION) != 69:
    raise RuntimeError("every normative command must have exactly one write-plan disposition")
