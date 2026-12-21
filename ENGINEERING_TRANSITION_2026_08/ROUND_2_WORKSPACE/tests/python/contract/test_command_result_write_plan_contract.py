"""Direct JSON Schema checks for the successor CommandResult write-plan pair."""

from __future__ import annotations

from generate_schema_models import Catalog, CONTRACT_ROOT, load_json


SCHEMA_ID = "https://schemas.elba.world/v3/operation/command-result.schema.json"


def _fixture() -> dict:
    return load_json(CONTRACT_ROOT / "fixtures/valid/operation__command-result.json")


def test_schema_v2_requires_nullable_write_plan_pair() -> None:
    catalog = Catalog.load()
    schema = catalog.schemas[SCHEMA_ID]
    assert schema["x-elba-schema-version"] == "2.0.0"
    assert schema["x-elba-change-record"]["classification"] == "BREAKING_REQUIRED_WIRE_FIELDS"
    assert {"write_plan", "write_plan_hash"} <= set(schema["required"])
    for plan, digest in (({"boundary_id": "TEST"}, None), (None, "0" * 64)):
        document = _fixture()
        document.update({"write_plan": plan, "write_plan_hash": digest})
        assert catalog.validate(document, schema, root=schema)


def test_schema_v2_rejection_cannot_carry_write_plan() -> None:
    catalog = Catalog.load()
    schema = catalog.schemas[SCHEMA_ID]
    document = _fixture()
    document.update({
        "status": "REJECTED",
        "outcome": None,
        "error_code": "EW-CMD-422-COMMAND_REJECTED",
        "write_plan": {"boundary_id": "FORGED"},
        "write_plan_hash": "0" * 64,
    })
    assert catalog.validate(document, schema, root=schema)
