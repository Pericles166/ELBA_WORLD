from __future__ import annotations

"""Machine-computed coverage evidence for the corrective 3.2.1 ROM plan.

The 3.2.0 object named ``RealizationPlan`` covered only a subset of the active
parameter, model-form, and stochastic-process space.  This module makes that
boundary executable.  It does not try to implement the complete HWS 3.3
RealizationManifest.
"""

import copy
from typing import Any

from .parameters import PARAMETERS
from .state import canonical_json_hash
MODEL_FORM_DOMAINS = (
    "actors",
    "conflict",
    "demography",
    "diplomacy",
    "economy",
    "finance",
    "fiscal",
    "health",
    "politics",
    "technology",
)

# Processes are registered here only to expose the 3.2.x coverage gap.  HWS
# 3.3 must replace this inventory with a versioned process contract and actual
# access traces.
DETAILED_STOCHASTIC_PROCESSES = (
    "actors.choice",
    "actors.observation",
    "agriculture.harvest",
    "conflict.escalation",
    "economy.output",
    "enterprise.innovation",
    "environment.weather",
    "finance.stress",
    "technology.adoption",
    "technology.knowledge",
)
ROM_SHARED_SHOCK_MAPPINGS = (
    "economy.output",
    "finance.stress",
)


def partial_plan_coverage(
    parameter_draw: dict[str, Any], model_forms: dict[str, str]
) -> dict[str, Any]:
    """Return coverage from registries and supplied keys; trust no plan flags."""

    parameter_keys = set(parameter_draw)
    registered_parameters = set(PARAMETERS)
    form_keys = set(model_forms)
    registered_forms = set(MODEL_FORM_DOMAINS)
    payload: dict[str, Any] = {
        "schema": "HWS321-REALIZATION-COVERAGE-1",
        "qualification_status": "NOT_QUALIFIED",
        "parameters": {
            "registered_count": len(registered_parameters),
            "explicit_count": len(parameter_keys & registered_parameters),
            "missing": sorted(registered_parameters - parameter_keys),
            "unknown": sorted(parameter_keys - registered_parameters),
        },
        "model_forms": {
            "registered_domain_count": len(registered_forms),
            "explicit_domain_count": len(form_keys & registered_forms),
            "missing_domains": sorted(registered_forms - form_keys),
            "unknown_domains": sorted(form_keys - registered_forms),
        },
        "stochastic_processes": {
            "detailed_inventory_count": len(DETAILED_STOCHASTIC_PROCESSES),
            "rom_shared_mapping_count": len(ROM_SHARED_SHOCK_MAPPINGS),
            "rom_shared_mappings": list(ROM_SHARED_SHOCK_MAPPINGS),
            "without_rom_shared_mapping": sorted(
                set(DETAILED_STOCHASTIC_PROCESSES) - set(ROM_SHARED_SHOCK_MAPPINGS)
            ),
            "complete_access_trace": "ABSENT",
            "counter_schema_version": "UNBOUND",
        },
        "complete_realization_manifest": "ABSENT",
    }
    payload["parameters"]["coverage_fraction"] = (
        payload["parameters"]["explicit_count"] / payload["parameters"]["registered_count"]
    )
    payload["model_forms"]["coverage_fraction"] = (
        payload["model_forms"]["explicit_domain_count"]
        / payload["model_forms"]["registered_domain_count"]
    )
    payload["coverage_sha256"] = canonical_json_hash(payload)
    return payload


def validate_embedded_coverage(document: dict[str, Any]) -> dict[str, Any]:
    """Recompute an embedded coverage record and reject optimistic alteration."""

    supplied = copy.deepcopy(document.get("coverage"))
    computed = partial_plan_coverage(
        document.get("parameter_draw", {}), document.get("model_forms", {})
    )
    if supplied != computed:
        raise ValueError("partial ROM plan coverage does not match machine-computed coverage")
    return computed
