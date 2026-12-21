"""Every contract owns a negative example that must fail closed."""

from __future__ import annotations

import pytest

from generate_schema_models import Catalog, CONTRACT_ROOT, fixture_name, load_json


@pytest.mark.contract
def test_each_catalog_schema_rejects_its_named_negative_fixture() -> None:
    catalog = Catalog.load()
    rejected: set[str] = set()
    for schema_id, schema in catalog.schemas.items():
        schema_path = catalog.paths[schema_id]
        fixture_path = CONTRACT_ROOT / "fixtures" / "invalid" / fixture_name(schema_path)
        fixture = load_json(fixture_path)
        errors = catalog.validate(fixture, schema, root=schema)
        assert errors, f"negative fixture was accepted by {schema_path}"
        assert len(errors) == 1, (
            f"negative fixture must isolate one semantic violation for {schema_path}: {errors}"
        )
        rejected.add(fixture_path.name)

    assert len(rejected) == len(catalog.schemas) == 117


@pytest.mark.contract
def test_proposal_negative_fixture_targets_kind_payload_isolation() -> None:
    catalog = Catalog.load()
    schema_id = "https://schemas.elba.world/v3/proposal/proposal-envelope.schema.json"
    schema = catalog.schemas[schema_id]
    fixture = load_json(CONTRACT_ROOT / "fixtures/invalid/proposal__proposal-envelope.json")

    # The fixture is otherwise a sealed revision-1 proposal, but declares an
    # ENTITY_CHANGE kind while carrying a ResolutionChangeProposal payload.
    assert fixture["revision"] == 1
    assert fixture["previous_revision_ref"] is None
    assert fixture["proposal_kind"] == "ENTITY_CHANGE"
    assert "current_resolution_profile_ref" in fixture["payload"]
    errors = catalog.validate(fixture, schema, root=schema)
    assert any("oneOf" in error for error in errors)
