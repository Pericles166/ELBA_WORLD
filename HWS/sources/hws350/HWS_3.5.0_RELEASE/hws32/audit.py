from __future__ import annotations

"""Structural, dimensional and referential state audits."""

import math
from typing import Any

from .state import SCHEMA_VERSION, canonical_json_hash, deep_get, iter_countries
from .parameters import REGISTRY_SHA256, validate_parameter_draw
from .model_forms import MODEL_FORM_REGISTRY_SHA256
from .agency import validate_agency_state
from .multilateral import validate_crisis_document, validate_treaty_document
from .version import MODEL_VERSION
from .temporal import parse_hws_time


class AuditError(RuntimeError):
    pass


REQUIRED_COUNTRY_DOMAINS = (
    "demography",
    "economy",
    "fiscal",
    "finance",
    "labor",
    "education",
    "technology",
    "infrastructure",
    "social",
    "politics",
    "diplomacy",
    "military",
    "health",
    "agriculture",
    "trade",
    "peace",
)


def _walk(obj: Any, path: str = "root"):
    if isinstance(obj, dict):
        for key in sorted(obj):
            yield from _walk(obj[key], f"{path}.{key}")
    elif isinstance(obj, list):
        for index, value in enumerate(obj):
            yield from _walk(value, f"{path}[{index}]")
    else:
        yield path, obj


def _bounded(errors: list[str], name: str, value: Any, low: float, high: float) -> None:
    if isinstance(value, bool):
        errors.append(f"{name}: expected numeric value, got boolean")
        return
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        errors.append(f"{name}: expected numeric value, got {value!r}")
        return
    if not (low - 1e-12 <= numeric <= high + 1e-12):
        errors.append(f"{name}: {numeric} outside [{low}, {high}]")


def _edge_countries(edge: dict, edge_type: str) -> tuple[str | None, str | None]:
    if edge_type == "migration_edges":
        return edge.get("from"), edge.get("to")
    return edge.get("a"), edge.get("b")


def validate_state(state: dict, canonical_hash: str | None = None) -> list[str]:
    errors: list[str] = []
    if not isinstance(state, dict):
        return ["root: state must be an object"]
    for required in (
        "schema_version",
        "model_version",
        "canonical_anchor",
        "canonical_anchor_sha256",
        "structural",
        "actors",
        "agency",
        "epistemic",
        "runtime",
        "provenance",
    ):
        if required not in state:
            errors.append(f"root.{required}: required field missing")
    if state.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"schema_version must be {SCHEMA_VERSION}")
    if state.get("model_version") != MODEL_VERSION:
        errors.append(f"model_version must be {MODEL_VERSION}")
    if not isinstance(state.get("time"), str) or not state["time"]:
        errors.append("time must be a non-empty string")

    epistemic = state.get("epistemic", {})
    if isinstance(epistemic, dict):
        if epistemic.get("parameter_registry_sha256") != REGISTRY_SHA256:
            errors.append("epistemic.parameter_registry_sha256 does not match HWS 3.2 registry")
        if epistemic.get("model_form_registry_sha256") != MODEL_FORM_REGISTRY_SHA256:
            errors.append("epistemic.model_form_registry_sha256 does not match HWS 3.4 registry")
        draw = epistemic.get("parameter_draw", {})
        if not isinstance(draw, dict):
            errors.append("epistemic.parameter_draw must be an object")
        else:
            errors.extend(validate_parameter_draw(draw))

    anchor = state.get("canonical_anchor", {})
    stored_hash = state.get("canonical_anchor_sha256")
    actual_hash = canonical_json_hash(anchor)
    if stored_hash != actual_hash:
        errors.append("canonical anchor hash mismatch: frozen history was mutated")
    if canonical_hash is not None and actual_hash != canonical_hash:
        errors.append("canonical anchor differs from core initialization anchor")

    structural = state.get("structural")
    if not isinstance(structural, dict):
        errors.append("structural must be an object")
        structural = {}
    countries = structural.get("countries")
    world = structural.get("world")
    if not isinstance(countries, dict) or not countries:
        errors.append("structural.countries must be a non-empty object")
        countries = {}
    if not isinstance(world, dict):
        errors.append("structural.world must be an object")
        world = {}
    else:
        required_world = {
            "multilateral_treaties": dict,
            "treaty_obligations": list,
            "crises": dict,
            "diplomatic_action_ledger": list,
            "force_action_ledger": list,
        }
        for field, expected_type in required_world.items():
            if not isinstance(world.get(field), expected_type):
                errors.append(
                    f"structural.world.{field} must be a {expected_type.__name__}"
                )

    for path, value in _walk(state):
        if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
            errors.append(f"{path}: NaN/Inf")

    for name, country in iter_countries(state):
        if not isinstance(country, dict):
            errors.append(f"{name}: country state must be an object")
            continue
        for domain in REQUIRED_COUNTRY_DOMAINS:
            if not isinstance(country.get(domain), dict):
                errors.append(f"{name}.{domain}: required domain missing or not an object")

        demography = country.get("demography", {})
        population = demography.get("population")
        if population is None or float(population) <= 0:
            errors.append(f"{name}.demography.population must be positive")
            population_value = 0.0
        else:
            population_value = float(population)
        cohorts = demography.get("age_cohorts", {})
        if not isinstance(cohorts, dict) or not cohorts:
            errors.append(f"{name}.demography.age_cohorts must be non-empty")
        else:
            if any(float(value) < 0 for value in cohorts.values()):
                errors.append(f"{name}: negative population cohort")
            cohort_sum = sum(float(value) for value in cohorts.values())
            tolerance = max(1.0, 2e-6 * max(1.0, population_value))
            if abs(cohort_sum - population_value) > tolerance:
                errors.append(f"{name}: cohort sum {cohort_sum} != population {population_value}")

        economy = country.get("economy", {})
        for key in ("real_gdp", "capital_stock", "tfp", "price_index", "production_scale"):
            if key not in economy or float(economy.get(key, 0.0)) <= 0:
                errors.append(f"{name}.economy.{key} must be positive")
        _bounded(errors, f"{name}.economy.unemployment", economy.get("unemployment"), 0, 1)
        _bounded(errors, f"{name}.economy.capacity_utilization", economy.get("capacity_utilization"), 0, 1.25)
        if "inflation" in economy:
            _bounded(errors, f"{name}.economy.inflation", economy["inflation"], -0.50, 5.0)
        shares = economy.get("sector_shares", {})
        if not isinstance(shares, dict) or not shares:
            errors.append(f"{name}.economy.sector_shares must be non-empty")
        else:
            share_sum = sum(float(value) for value in shares.values())
            if abs(share_sum - 1.0) > 1e-8:
                errors.append(f"{name}: sector shares sum to {share_sum}, not 1")
            if any(float(value) < -1e-12 for value in shares.values()):
                errors.append(f"{name}: negative sector share")

        fiscal = country.get("fiscal", {})
        _bounded(errors, f"{name}.fiscal.debt_ratio", fiscal.get("debt_ratio"), 0, 8.0)
        _bounded(errors, f"{name}.fiscal.revenue_ratio", fiscal.get("revenue_ratio"), 0, 0.85)
        _bounded(errors, f"{name}.fiscal.spending_ratio", fiscal.get("spending_ratio"), 0, 1.0)

        finance = country.get("finance", {})
        _bounded(errors, f"{name}.finance.stress", finance.get("stress"), 0, 1)
        _bounded(errors, f"{name}.finance.bank_capital_ratio", finance.get("bank_capital_ratio"), 0, 1)
        if "money_growth" in finance:
            _bounded(errors, f"{name}.finance.money_growth", finance["money_growth"], -0.5, 5.0)
        if "interest_rate" in finance:
            _bounded(errors, f"{name}.finance.interest_rate", finance["interest_rate"], -0.2, 5.0)
        if all(key in finance for key in ("bank_assets", "bank_liabilities", "bank_equity")):
            lhs = float(finance["bank_assets"])
            rhs = float(finance["bank_liabilities"]) + float(finance["bank_equity"])
            if abs(lhs - rhs) > max(1e-8, 1e-8 * max(1.0, abs(lhs))):
                errors.append(f"{name}: bank balance-sheet identity violated")

        for path in (
            "politics.legitimacy",
            "politics.state_capacity",
            "politics.elite_competition",
            "politics.mass_grievance",
            "politics.mass_mobilization",
            "social.urbanization",
            "social.inequality",
            "social.cohesion",
            "education.literacy",
            "education.human_capital",
            "health.susceptible_share",
            "health.infectious_share",
            "health.recovered_share",
            "military.mobilization",
            "military.readiness",
            "military.conflict_intensity",
        ):
            value = deep_get(country, path)
            if value is None:
                errors.append(f"{name}.{path}: required bounded value missing")
            else:
                _bounded(errors, f"{name}.{path}", value, 0, 1)

        health = country.get("health", {})
        sir_keys = ("susceptible_share", "infectious_share", "recovered_share")
        if all(key in health for key in sir_keys):
            total = sum(float(health[key]) for key in sir_keys)
            if abs(total - 1.0) > 1e-8:
                errors.append(f"{name}: S+I+R must equal 1, got {total}")

        military = country.get("military", {})
        personnel = float(military.get("personnel", -1))
        if personnel < 0:
            errors.append(f"{name}.military.personnel must be nonnegative")
        if population_value and personnel > population_value:
            errors.append(f"{name}.military.personnel exceeds population")
        if personnel <= 1e-12 and float(military.get("mobilization", 0.0)) > 1e-12:
            errors.append(f"{name}: zero personnel with nonzero mobilization")

        labor = country.get("labor", {})
        if "labor_force" in labor:
            working = float(cohorts.get("15-64", population_value)) if isinstance(cohorts, dict) else population_value
            if not (0 <= float(labor["labor_force"]) <= working * 1.001):
                errors.append(f"{name}.labor.labor_force exceeds working-age population")

        peace = country.get("peace", {})
        implementation_gap = float(peace.get("implementation_gap", 0.0))
        demobilization_gap = float(peace.get("demobilization_gap", 0.0))
        _bounded(errors, f"{name}.peace.implementation_gap", implementation_gap, 0, 1)
        _bounded(errors, f"{name}.peace.demobilization_gap", demobilization_gap, 0, 1)
        if peace.get("treaty_execution_active") and max(implementation_gap, demobilization_gap) <= 1e-12:
            errors.append(f"{name}: treaty execution active although all execution gaps are closed")

    country_names = set(countries)
    for edge_type in ("diplomatic_edges", "trade_edges", "migration_edges"):
        edges = world.get(edge_type, [])
        if not isinstance(edges, list):
            errors.append(f"structural.world.{edge_type} must be a list")
            continue
        for index, edge in enumerate(edges):
            if not isinstance(edge, dict):
                errors.append(f"{edge_type}[{index}] must be an object")
                continue
            a, b = _edge_countries(edge, edge_type)
            if a not in country_names or b not in country_names or a == b:
                errors.append(f"{edge_type}[{index}] has invalid endpoints {a!r}, {b!r}")

    territorial = world.get("territorial_owner", {})
    if not isinstance(territorial, dict):
        errors.append("structural.world.territorial_owner must be an object")
    else:
        for territory, owner in territorial.items():
            if isinstance(owner, list) or owner not in country_names:
                errors.append(f"territory {territory!r} must have one valid owner")

    conflicts = world.get("conflicts", {})
    if not isinstance(conflicts, dict):
        errors.append("structural.world.conflicts must be an object")
    else:
        valid_status = {"latent", "crisis", "war", "armistice", "settled"}
        for conflict_id, conflict in conflicts.items():
            if conflict.get("status") not in valid_status:
                errors.append(f"conflict {conflict_id}: invalid status {conflict.get('status')!r}")
            participants = conflict.get("participants", [])
            if len(set(participants)) < 2 or any(p not in country_names for p in participants):
                errors.append(f"conflict {conflict_id}: invalid participants")

    treaties = world.get("multilateral_treaties", {})
    if not isinstance(treaties, dict):
        errors.append("structural.world.multilateral_treaties must be an object")
    else:
        for treaty_id, treaty in treaties.items():
            if not isinstance(treaty, dict) or treaty.get("treaty_id") != treaty_id:
                errors.append(f"multilateral treaty {treaty_id}: identity mismatch")
                continue
            try:
                validate_treaty_document(treaty, country_names)
            except (TypeError, ValueError) as exc:
                errors.append(f"multilateral treaty {treaty_id}: {exc}")
    crises = world.get("crises", {})
    if not isinstance(crises, dict):
        errors.append("structural.world.crises must be an object")
    else:
        for crisis_id, crisis in crises.items():
            if not isinstance(crisis, dict) or crisis.get("crisis_id") != crisis_id:
                errors.append(f"multilateral crisis {crisis_id}: identity mismatch")
                continue
            try:
                validate_crisis_document(crisis, country_names)
            except (TypeError, ValueError) as exc:
                errors.append(f"multilateral crisis {crisis_id}: {exc}")

    obligations = world.get("treaty_obligations", [])
    obligation_ids: set[str] = set()
    if isinstance(obligations, list):
        for index, obligation in enumerate(obligations):
            if not isinstance(obligation, dict):
                errors.append(f"treaty obligation {index}: record must be an object")
                continue
            obligation_id = obligation.get("obligation_id")
            if (
                not isinstance(obligation_id, str)
                or not obligation_id
                or obligation_id in obligation_ids
            ):
                errors.append(f"treaty obligation {index}: duplicate or missing identity")
            obligation_ids.add(obligation_id)
            treaty = treaties.get(obligation.get("treaty_id")) if isinstance(treaties, dict) else None
            clause_ids = {
                clause.get("clause_id")
                for clause in treaty.get("clauses", [])
                if isinstance(clause, dict)
            } if isinstance(treaty, dict) else set()
            if not isinstance(treaty, dict):
                errors.append(f"treaty obligation {obligation_id}: unknown treaty")
            elif obligation.get("clause_id") not in clause_ids:
                errors.append(f"treaty obligation {obligation_id}: unknown clause")
            if obligation.get("party") not in country_names:
                errors.append(f"treaty obligation {obligation_id}: unknown obligated party")
            if obligation.get("beneficiary") not in country_names:
                errors.append(f"treaty obligation {obligation_id}: unknown beneficiary")
            if obligation.get("status") not in {"pending", "honored", "not_performed"}:
                errors.append(f"treaty obligation {obligation_id}: invalid status")

    proposal_ledger = state.get("agency", {}).get("proposal_ledger", {})
    for ledger_name in ("diplomatic_action_ledger", "force_action_ledger"):
        ledger = world.get(ledger_name, [])
        if not isinstance(ledger, list):
            continue
        for index, record in enumerate(ledger):
            if not isinstance(record, dict):
                errors.append(f"{ledger_name}[{index}] must be an object")
                continue
            proposal_id = record.get("proposal_id")
            proposal = proposal_ledger.get(proposal_id) if isinstance(proposal_ledger, dict) else None
            if not isinstance(proposal, dict) or proposal.get("status") != "effect_applied":
                errors.append(
                    f"{ledger_name}[{index}] does not reference an effect-applied proposal"
                )

    actors = state.get("actors", {})
    if not isinstance(actors, dict):
        errors.append("actors must be an object")
    else:
        for actor_id, actor in actors.items():
            if not isinstance(actor, dict):
                errors.append(f"actor {actor_id}: actor record must be an object")
                continue
            if actor.get("country") not in country_names:
                errors.append(f"actor {actor_id}: unknown country {actor.get('country')!r}")
            perceptions = actor.get("perceptions", {})
            if not isinstance(perceptions, dict):
                errors.append(f"actor {actor_id}: perceptions must be an object")
            elif "true_state" in perceptions or "structural" in perceptions:
                errors.append(f"actor {actor_id}: true state leaked into perceived state")
            _bounded(errors, f"actor {actor_id}.risk_tolerance", actor.get("risk_tolerance", 0.5), 0, 1)
            _bounded(errors, f"actor {actor_id}.authority", actor.get("authority", 0.5), 0, 1)

    errors.extend(
        validate_agency_state(
            state.get("agency", {}), actors if isinstance(actors, dict) else {}, country_names
        )
    )

    for authorization_id, authorization in state.get("agency", {}).get(
        "temporary_authorizations", {}
    ).items():
        if not isinstance(authorization, dict) or authorization.get("status") != "TEMPORARY_ACTIVE":
            continue
        try:
            if parse_hws_time(state.get("time")) >= parse_hws_time(
                authorization.get("expiry_deadline")
            ):
                errors.append(
                    f"temporary authorization {authorization_id}: active at or after expiry instant"
                )
        except (TypeError, ValueError):
            errors.append(f"temporary authorization {authorization_id}: cannot compare state time")

    runtime = state.get("runtime", {})
    if not isinstance(runtime, dict):
        errors.append("runtime must be an object")
    else:
        for field in ("month_index", "event_sequence"):
            value = runtime.get(field)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                errors.append(f"runtime.{field} must be a non-negative integer")
        if not isinstance(runtime.get("realization_id"), str) or not runtime["realization_id"]:
            errors.append("runtime.realization_id must be a non-empty string")

    # At bootstrap, every declared anchor binding must prove equality.  Later
    # simulation is allowed to evolve the structural value.
    if int(state.get("runtime", {}).get("month_index", 0)) == 0:
        for index, binding in enumerate(state.get("provenance", {}).get("anchor_bindings", [])):
            anchor_value = deep_get(anchor, binding.get("anchor_path", ""), object())
            structural_value = deep_get(structural, binding.get("structural_path", ""), object())
            if anchor_value != structural_value:
                errors.append(
                    f"anchor binding {index} mismatch: {binding.get('anchor_path')} -> "
                    f"{binding.get('structural_path')}"
                )

    return errors


def audit_report(state: dict, canonical_hash: str | None = None) -> dict:
    errors = validate_state(state, canonical_hash)
    countries = state.get("structural", {}).get("countries", {})
    metrics = {
        "countries": len(countries) if isinstance(countries, dict) else 0,
        "actors": len(state.get("actors", {})) if isinstance(state.get("actors"), dict) else 0,
        "max_debt_ratio": max(
            (float(c.get("fiscal", {}).get("debt_ratio", 0.0)) for c in countries.values()),
            default=0.0,
        )
        if isinstance(countries, dict)
        else 0.0,
        "max_abs_inflation": max(
            (abs(float(c.get("economy", {}).get("inflation", 0.0))) for c in countries.values()),
            default=0.0,
        )
        if isinstance(countries, dict)
        else 0.0,
    }
    return {"passed": not errors, "errors": errors, "metrics": metrics}


def assert_valid_state(state: dict, canonical_hash: str | None = None) -> None:
    errors = validate_state(state, canonical_hash)
    if errors:
        raise AuditError("; ".join(errors))
