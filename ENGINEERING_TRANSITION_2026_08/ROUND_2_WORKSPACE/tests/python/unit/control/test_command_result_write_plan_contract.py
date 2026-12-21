from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest

from elba_control.protocol.messages import CommandResult
from elba_world_runtime.canonical_json import canonical_sha256


WORKSPACE = Path(__file__).resolve().parents[4]


def test_command_result_authoritative_write_plan_round_trip_and_exact_hash() -> None:
    document = json.loads(
        (WORKSPACE / "contracts/v3/fixtures/valid/operation__command-result.json").read_text(encoding="utf-8")
    )
    plan = {
        "boundary_id": "USER_SELECTED_EXPORT",
        "command_type": "diagnostics_bundle.export",
        "destination": "diagnostics.json",
        "payload_sha256": "1" * 64,
    }
    document.update({
        "status": "COMPLETED",
        "outcome": "NO_OP",
        "write_plan": plan,
        "write_plan_hash": canonical_sha256(plan),
    })
    result = CommandResult.from_dict(document)
    assert result.to_dict() == document

    with pytest.raises(ValueError, match="exact canonical plan digest"):
        replace(result, write_plan_hash="f" * 64).to_dict()


@pytest.mark.parametrize(
    ("plan", "digest"),
    (({"boundary_id": "TEST"}, None), (None, "0" * 64)),
)
def test_command_result_schema_rejects_half_bound_write_plan(plan, digest) -> None:
    document = json.loads(
        (WORKSPACE / "contracts/v3/fixtures/valid/operation__command-result.json").read_text(encoding="utf-8")
    )
    document.update({"write_plan": plan, "write_plan_hash": digest})
    with pytest.raises(Exception):
        CommandResult.from_dict(document)


def test_rejection_paths_carry_required_null_write_plan_fields() -> None:
    document = json.loads(
        (WORKSPACE / "contracts/v3/fixtures/valid/operation__command-result.json").read_text(encoding="utf-8")
    )
    document.update({
        "status": "REJECTED",
        "outcome": None,
        "error_code": "EW-CMD-422-COMMAND_REJECTED",
        "write_plan": {"boundary_id": "FORGED"},
        "write_plan_hash": canonical_sha256({"boundary_id": "FORGED"}),
    })
    with pytest.raises(Exception):
        CommandResult.from_dict(document)
