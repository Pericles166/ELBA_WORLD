from __future__ import annotations

"""Explicit legacy-state migrations without Canonical promotion."""

import copy
from typing import Any

from .audit import validate_state
from .bootstrap import DEFAULT_COUNTRY, DEFAULT_WORLD, _apply_anchor_bindings, _merge, default_actors
from .parameters import REGISTRY_SHA256
from .model_forms import MODEL_FORM_REGISTRY_SHA256
from .state import canonical_json_hash, make_hws32_state
from .agency import (
    ACTION_SCOPES,
    AGENCY_SCHEMA,
    PROCEDURE_SEMANTICS_LEGACY,
    build_synthetic_agency,
)
from .state import SCHEMA_VERSION
from .version import MODEL_VERSION


class MigrationError(RuntimeError):
    pass


def migrate_hws341_state(legacy_state: dict) -> tuple[dict, dict]:
    """Deterministically lift an HWS 3.4.1 state into the 3.5 state contract.

    Legacy procedure calculations are retained.  Historical event logs and
    identity manifests are not claimed compatible; the migrated state starts a
    newly identified, non-Canonical execution branch.
    """

    if legacy_state.get("schema_version") != "HWS-STATE-3.4" or legacy_state.get(
        "model_version"
    ) != "3.4.1":
        raise MigrationError("input is not an HWS 3.4.1 state document")
    source_hash = canonical_json_hash(legacy_state)
    migrated = copy.deepcopy(legacy_state)
    migrated["schema_version"] = SCHEMA_VERSION
    migrated["model_version"] = MODEL_VERSION
    agency = migrated.get("agency")
    if not isinstance(agency, dict):
        raise MigrationError("HWS 3.4.1 state has no agency object")
    agency["schema"] = AGENCY_SCHEMA
    for procedure_id, procedure in agency.get("procedures", {}).items():
        if not isinstance(procedure, dict) or procedure.get("procedure_id") != procedure_id:
            raise MigrationError(f"legacy procedure identity mismatch: {procedure_id}")
        forbidden = {
            "threshold_clauses",
            "member_identity_by_office",
            "member_vote_weights",
            "member_count_threshold",
            "authorization_lifecycle",
            "affected_member_consent",
        }
        if forbidden & set(procedure):
            raise MigrationError(
                f"legacy procedure {procedure_id} contains ambiguous pre-3.5 extension fields"
            )
        procedure["procedure_semantics"] = PROCEDURE_SEMANTICS_LEGACY
    action_contracts = agency.setdefault("action_contracts", {})
    for action_type, scope in ACTION_SCOPES.items():
        action_contracts.setdefault(
            action_type,
            {
                "action_type": action_type,
                "authority_scope": scope,
                "executor": "builtin_policy_executor",
                "status": "active",
            },
        )
    offices = agency.get("offices", {})
    countries = set(migrated.get("structural", {}).get("countries", {}))
    agency["members"] = {
        f"{country}::member": {
            "member_id": f"{country}::member",
            "country": country,
            "status": "active",
            "offices": sorted(
                office_id
                for office_id, office in offices.items()
                if isinstance(office, dict) and office.get("country") == country
            ),
            "consent_offices": sorted(
                office_id
                for office_id, office in offices.items()
                if isinstance(office, dict) and office.get("country") == country
            ),
        }
        for country in sorted(countries)
    }
    agency.setdefault("protected_target_registry", {})
    agency.setdefault("temporary_authorizations", {})
    agency.setdefault("deadline_queue", {})
    agency.setdefault("authorization_lifecycle_history", [])
    for proposal in agency.get("proposal_ledger", {}).values():
        if isinstance(proposal, dict):
            proposal.setdefault("member_consents", {})
    migrated.setdefault("epistemic", {})["parameter_registry_sha256"] = REGISTRY_SHA256
    migrated["epistemic"]["model_form_registry_sha256"] = MODEL_FORM_REGISTRY_SHA256
    migrated.setdefault("runtime", {})["realization_id"] = f"MIGRATED-HWS341-{source_hash[:16]}"
    migrated["runtime"].pop("realization_identity_scope", None)
    provenance = migrated.setdefault("provenance", {})
    provenance["migration_hws341_to_hws350"] = {
        "source_state_sha256": source_hash,
        "source_schema": "HWS-STATE-3.4",
        "source_model_version": "3.4.1",
        "procedure_semantics": PROCEDURE_SEMANTICS_LEGACY,
        "event_log_compatibility": "NOT_CLAIMED_START_NEW_EXECUTION",
        "checkpoint_compatibility": "STATE_MIGRATION_ONLY",
        "canonical_promotion_allowed": False,
    }
    provenance.pop("realization_manifest_sha256", None)
    provenance["realization_integrity_status"] = "REQUIRES_NEW_HWS35_REALIZATION_MANIFEST"
    errors = validate_state(migrated)
    report = {
        "schema": "HWS35-MIGRATION-HWS341-1",
        "source_state_sha256": source_hash,
        "migrated_state_sha256": canonical_json_hash(migrated),
        "legacy_procedure_count": len(agency.get("procedures", {})),
        "legacy_semantics_preserved": True,
        "validation_passed": not errors,
        "validation_errors": errors,
        "binary_checkpoint_compatibility": "NOT_CLAIMED",
        "event_trace_compatibility": "NOT_CLAIMED",
        "canonical_status": "BLOCKED_PENDING_NEW_HWS35_IDENTITY_AND_GOVERNANCE",
    }
    if errors:
        raise MigrationError("migrated HWS 3.4.1 state failed HWS 3.5 validation: " + "; ".join(errors))
    return migrated, report


def migrate_hws31_state(
    legacy_state: dict,
    *,
    anchor_bindings: list[dict] | None = None,
    allow_structural_repairs: bool = True,
) -> tuple[dict, dict]:
    if legacy_state.get("schema_version") != "HWS-STATE-3.1":
        raise MigrationError("input is not an HWS-STATE-3.1 document")
    anchor = copy.deepcopy(legacy_state.get("canonical_anchor", {}))
    legacy_countries = legacy_state.get("structural", {}).get("countries", {})
    if not isinstance(legacy_countries, dict) or not legacy_countries:
        raise MigrationError("legacy state has no structural countries")
    repairs: list[dict[str, Any]] = []
    countries = {}
    for name in sorted(legacy_countries):
        country = copy.deepcopy(DEFAULT_COUNTRY)
        _merge(country, legacy_countries[name])
        if allow_structural_repairs:
            fiscal = country["fiscal"]
            if float(fiscal.get("debt_ratio", 0.0)) < 0:
                repairs.append({"path": f"countries.{name}.fiscal.debt_ratio", "old": fiscal["debt_ratio"], "new": 0.0})
                fiscal["debt_ratio"] = 0.0
            military = country["military"]
            if float(military.get("personnel", 0.0)) <= 0 and float(military.get("mobilization", 0.0)) > 0:
                repairs.append({"path": f"countries.{name}.military.mobilization", "old": military["mobilization"], "new": 0.0})
                military["mobilization"] = 0.0
            peace = country["peace"]
            if peace.get("treaty_execution_active") and max(
                float(peace.get("implementation_gap", 0.0)),
                float(peace.get("demobilization_gap", 0.0)),
            ) <= 0:
                repairs.append({"path": f"countries.{name}.peace.treaty_execution_active", "old": True, "new": False})
                peace["treaty_execution_active"] = False
            population = float(country["demography"]["population"])
            cohorts = country["demography"].get("age_cohorts", {})
            cohort_sum = sum(float(value) for value in cohorts.values()) if isinstance(cohorts, dict) else 0.0
            if not cohorts or abs(cohort_sum - population) > max(1.0, 2e-6 * population):
                new_cohorts = {"0-14": 0.30 * population, "15-64": 0.63 * population, "65+": 0.07 * population}
                repairs.append({"path": f"countries.{name}.demography.age_cohorts", "old": cohorts, "new": new_cohorts})
                country["demography"]["age_cohorts"] = new_cohorts
        countries[name] = country
    world = copy.deepcopy(DEFAULT_WORLD)
    _merge(world, legacy_state.get("structural", {}).get("world", {}))
    epistemic = {
        "parameter_draw": copy.deepcopy(legacy_state.get("epistemic", {}).get("parameter_draw", {})),
        "parameter_registry_sha256": REGISTRY_SHA256,
        "model_forms": copy.deepcopy(legacy_state.get("epistemic", {}).get("model_forms", {})),
        "model_form_registry_sha256": MODEL_FORM_REGISTRY_SHA256,
        "output_confidence": copy.deepcopy(legacy_state.get("epistemic", {}).get("output_confidence", {})),
    }
    structural = {"countries": countries, "world": world}
    applied_bindings = _apply_anchor_bindings(anchor, structural, list(anchor_bindings or []))
    provenance = {
        "migration": {
            "source_schema": "HWS-STATE-3.1",
            "source_model_version": legacy_state.get("model_version"),
            "source_state_sha256": canonical_json_hash(legacy_state),
            "legacy_event_log_status": "NOT_EVENT_SOURCED_DO_NOT_IMPORT",
            "repairs": repairs,
        },
        "bootstrap_status": "NONCANONICAL_MIGRATED_REQUIRES_NEW_CAMPAIGN",
        "canonical_promotion_allowed": False,
        "hws31_result_leakage": True,
        "anchor_bindings": applied_bindings,
        "scenario_sha256": None,
    }
    migrated_actors = default_actors(list(countries))
    migrated = make_hws32_state(
        anchor,
        structural,
        actors=migrated_actors,
        agency=build_synthetic_agency(migrated_actors, list(countries)),
        epistemic=epistemic,
        provenance=provenance,
        realization_id="MIGRATED-HWS31",
    )
    errors = validate_state(migrated)
    report = {
        "schema": "HWS35-MIGRATION-REPORT-1",
        "source_state_sha256": canonical_json_hash(legacy_state),
        "migrated_state_sha256": canonical_json_hash(migrated),
        "repairs": repairs,
        "validation_passed": not errors,
        "validation_errors": errors,
        "canonical_status": "BLOCKED_PENDING_NEW_EVIDENCE_CAMPAIGN_AND_FREEZE_GATE",
    }
    if errors:
        raise MigrationError("migrated state failed HWS 3.5 validation: " + "; ".join(errors))
    return migrated, report
