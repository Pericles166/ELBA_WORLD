"""Deterministic compatibility projections for SR-1 and SR-6 inputs.

This module preserves the established SR-1 projection exactly.  An SR-6 world
package may select it, but cannot introduce a second historical model or alter
the projected values under the same adapter identity.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .initial_state import InitialState, Numeric

if TYPE_CHECKING:
    from .canon_package import HistoricalWorldPackage


SR2_ACTOR_ADAPTER_SCHEMA = "ELBA-SR2-ACTOR-ADAPTER-MANIFEST/1"


def actor_adapter_manifest(initial_state_sha256: str) -> dict[str, object]:
    """Describe every checkpoint actor field as an InitialState transform."""

    rules = {
        "calibration_version": {
            "input": "PROTOCOL_CONSTANT",
            "transform": "ELBA_SR2_SCHEMA_VERSION_1_0",
        },
        "goal_security": {"input": "goals/security", "transform": "IDENTITY_ALIAS_V1"},
        "goal_stability": {
            "input": "goals/fiscal_stability",
            "transform": "FISCAL_STABILITY_COMPATIBILITY_ALIAS_V1",
        },
        "goal_growth": {"input": "goals/growth", "transform": "IDENTITY_ALIAS_V1"},
        "goal_legitimacy": {
            "input": "goals/legitimacy",
            "transform": "IDENTITY_ALIAS_V1",
        },
        "goal_peace": {"input": "goals/peace", "transform": "IDENTITY_ALIAS_V1"},
        "constraint_authority": {
            "input": "constraints/state_capacity",
            "transform": "STATE_CAPACITY_PROXY_V1",
        },
        "constraint_resources": {
            "input": "constraints/finance_stress",
            "transform": "ONE_MINUS_FINANCE_STRESS_PROXY_V1",
        },
        "constraint_escalation": {
            "input": "runtime_values/risk_tolerance",
            "transform": "ONE_MINUS_RISK_TOLERANCE_PROXY_V1",
        },
        "political_tendency": {
            "inputs": ["goals/security", "goals/peace"],
            "transform": "SECURITY_MINUS_PEACE_ORIENTATION_PROXY_V1",
        },
        "diplomatic_memory_threat": {
            "input": "diplomatic_memory/entries",
            "transform": "EMPTY_MEMORY_SENTINEL_ZERO_V1",
        },
        "diplomatic_memory_trust": {
            "input": "diplomatic_memory/entries",
            "transform": "EMPTY_MEMORY_SENTINEL_ZERO_V1",
        },
        "military_posture_readiness": {
            "input": "military_posture/readiness",
            "transform": "IDENTITY_ALIAS_V1",
        },
        "military_posture_mobilization": {
            "input": "military_posture/mobilization",
            "transform": "IDENTITY_ALIAS_V1",
        },
        "military_posture_threat": {
            "input": "military_posture/threat",
            "transform": "IDENTITY_ALIAS_V1",
        },
        "military_posture_war_exhaustion": {
            "input": "military_posture/war_exhaustion",
            "transform": "IDENTITY_ALIAS_V1",
        },
    }
    for rule in rules.values():
        input_value = rule.get("input")
        input_values = rule.get("inputs")
        if input_value == "PROTOCOL_CONSTANT":
            rule["source_kind"] = "PROTOCOL_CONSTANT"
            rule["source_pointers"] = []
        elif input_value == "diplomatic_memory/entries":
            rule["source_kind"] = "INITIAL_STATE_EMPTY_MEMORY"
            rule["source_pointers"] = [
                "/actors/{actor_id}/diplomatic_memory/entries"
            ]
        else:
            relative_inputs = (
                [input_value] if isinstance(input_value, str) else list(input_values)
            )
            rule["source_kind"] = "INITIAL_STATE_NUMERIC_PROJECTION"
            rule["source_pointers"] = [
                f"/actors/{{actor_id}}/{relative}/value"
                for relative in relative_inputs
            ]
    return {
        "schema": SR2_ACTOR_ADAPTER_SCHEMA,
        "classification": "DERIVED_NONOFFICIAL_MODEL_ENCODING",
        "official": False,
        "initial_state_sha256": initial_state_sha256,
        "rules": rules,
        "limitations": [
            "Aliases and proxies are runtime model encodings, not historical findings.",
            "Empty-memory zeros are initialization sentinels, not observed neutrality.",
        ],
    }


def project_initial_state(
    initial_state: InitialState,
) -> tuple[dict[str, Numeric], dict[str, dict[str, Numeric]]]:
    """Project established SR-1 values into checkpoint-native numerics."""

    if not isinstance(initial_state, InitialState):
        raise TypeError("compatibility input must be a validated InitialState")
    world = dict(initial_state.runtime_world_values)
    actors: dict[str, dict[str, Numeric]] = {}
    for actor_id, source in initial_state.actors.items():
        values = {
            key: projection.value for key, projection in source.runtime_values.items()
        }
        values.update(
            {
                "calibration_version": 1.0,
                "goal_security": source.goals["security"].value,
                "goal_stability": source.goals["fiscal_stability"].value,
                "goal_growth": source.goals["growth"].value,
                "goal_legitimacy": source.goals["legitimacy"].value,
                "goal_peace": source.goals["peace"].value,
                "constraint_authority": source.constraints["state_capacity"].value,
                "constraint_resources": 1.0 - source.constraints["finance_stress"].value,
                "constraint_escalation": 1.0 - source.runtime_values["risk_tolerance"].value,
                "political_tendency": (
                    source.goals["security"].value - source.goals["peace"].value
                ),
                "diplomatic_memory_threat": 0.0,
                "diplomatic_memory_trust": 0.0,
                "military_posture_readiness": source.military_posture["readiness"].value,
                "military_posture_mobilization": source.military_posture[
                    "mobilization"
                ].value,
                "military_posture_threat": source.military_posture["threat"].value,
                "military_posture_war_exhaustion": source.military_posture[
                    "war_exhaustion"
                ].value,
            }
        )
        actors[actor_id] = values
    return world, actors


def project_world_package(
    package: "HistoricalWorldPackage",
) -> tuple[dict[str, Numeric], dict[str, dict[str, Numeric]]]:
    """Convert one validated package without changing the existing projection."""

    from .canon_package import COMPATIBILITY_ADAPTER, HistoricalWorldPackage

    if type(package) is not HistoricalWorldPackage:
        raise TypeError("compatibility input must be an exact HistoricalWorldPackage")
    if package.conversion.adapter != COMPATIBILITY_ADAPTER:
        raise ValueError("world package selected an unsupported compatibility adapter")
    return project_initial_state(package.initial_state)


__all__ = [
    "SR2_ACTOR_ADAPTER_SCHEMA",
    "actor_adapter_manifest",
    "project_initial_state",
    "project_world_package",
]
