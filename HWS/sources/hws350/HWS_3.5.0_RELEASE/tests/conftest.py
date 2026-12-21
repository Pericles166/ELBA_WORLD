from __future__ import annotations

import copy

import pytest

from hws32.bootstrap import bootstrap_from_anchor


@pytest.fixture
def base_state():
    anchor = {
        "schema_version": "HWS32-ANCHOR-1",
        "canonical": False,
        "freeze_point": "1890-01-31T24:00:00",
        "major_states": {"A": {}, "B": {}},
    }
    priors = {
        "scenario_id": "HWS32-TEST-TWO-STATE",
        "countries": {
            "A": {
                "demography": {
                    "population": 1_000_000,
                    "age_cohorts": {"0-14": 300_000, "15-64": 630_000, "65+": 70_000},
                },
                "economy": {"real_gdp": 100.0, "capital_stock": 250.0},
            },
            "B": {
                "demography": {
                    "population": 1_200_000,
                    "age_cohorts": {"0-14": 360_000, "15-64": 756_000, "65+": 84_000},
                },
                "economy": {"real_gdp": 92.0, "capital_stock": 225.0},
            },
        },
        "world": {
            "diplomatic_edges": [
                {"a": "A", "b": "B", "trust": 0.52, "threat": 0.25, "territorial_dispute": 0.05}
            ],
            "trade_edges": [
                {"a": "A", "b": "B", "distance": 500, "relation": 0.72, "openness": 0.80, "scale": 0.03}
            ],
            "migration_edges": [{"from": "B", "to": "A", "distance": 500, "openness": 0.5}],
        },
    }
    return bootstrap_from_anchor(anchor, priors, realization_id="TEST")


@pytest.fixture
def copy_state(base_state):
    return lambda: copy.deepcopy(base_state)
