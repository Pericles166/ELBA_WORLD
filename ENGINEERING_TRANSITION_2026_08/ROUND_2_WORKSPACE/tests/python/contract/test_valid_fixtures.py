"""Positive contract fixtures are executable examples, not documentation samples."""

from __future__ import annotations

import pytest

from generate_schema_models import Catalog, CONTRACT_ROOT, fixture_name, load_json


@pytest.mark.contract
def test_each_catalog_schema_accepts_its_named_positive_fixture() -> None:
    catalog = Catalog.load()
    accepted: set[str] = set()
    for schema_id, schema in catalog.schemas.items():
        schema_path = catalog.paths[schema_id]
        fixture_path = CONTRACT_ROOT / "fixtures" / "valid" / fixture_name(schema_path)
        fixture = load_json(fixture_path)
        errors = catalog.validate(fixture, schema, root=schema)
        assert not errors, f"{schema_path}: {errors[:8]}"
        accepted.add(fixture_path.name)

    assert len(accepted) == len(catalog.schemas) == 117
