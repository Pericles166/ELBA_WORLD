from __future__ import annotations

"""Scenario, realization, execution, and trace identity contracts for HWS 3.4."""

import copy
import hashlib
import importlib.util
import platform
from pathlib import Path
from dataclasses import asdict, is_dataclass
from typing import Any, Iterable

import numpy as np

from .adapters import ADAPTER_REGISTRY_SHA256
from .agency import (
    ACTION_CONTRACT_REGISTRY_SHA256,
    PROCEDURE_REGISTRY_SHA256,
)
from .model_forms import (
    MODEL_FORM_REGISTRY,
    MODEL_FORM_REGISTRY_SHA256,
    resolve_model_forms,
)
from .parameters import PARAMETERS, REGISTRY_SHA256, validate_parameter_draw
from .processes import PROCESS_REGISTRY, PROCESS_REGISTRY_SHA256
from .multilateral import TREATY_CLAUSE_REGISTRY_SHA256
from .state import SCHEMA_VERSION, canonical_json_hash, initialize_production_scales
from .version import (
    EXECUTION_MANIFEST_SCHEMA,
    MODEL_VERSION,
    REALIZATION_INTEGRITY_STATUS,
    REALIZATION_MANIFEST_SCHEMA,
    RNG_ADDRESS_SCHEMA,
    SCENARIO_MANIFEST_SCHEMA,
)




def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def engine_source_sha256() -> str:
    """Hash the installed executable Python source tree for Execution identity."""
    root = Path(__file__).resolve().parent
    digest = hashlib.sha256()
    files = sorted(path for path in root.rglob("*.py") if path.is_file())
    if not files:
        raise ValueError("HWS executable source tree is unavailable")
    for path in files:
        rel = path.relative_to(root).as_posix().encode("utf-8")
        data = path.read_bytes()
        digest.update(len(rel).to_bytes(4, "big"))
        digest.update(rel)
        digest.update(len(data).to_bytes(8, "big"))
        digest.update(data)
    return digest.hexdigest()


def module_source_sha256(module_name: str) -> str:
    spec = importlib.util.find_spec(module_name)
    origin = getattr(spec, "origin", None) if spec is not None else None
    if not origin or not str(origin).endswith(".py"):
        raise ValueError(f"federate module source unavailable: {module_name}")
    return _sha256_file(Path(origin))

def _payload_without(document: dict, key: str) -> dict:
    return {name: copy.deepcopy(value) for name, value in document.items() if name != key}


def _require_exact_fields(document: dict, expected: set[str], label: str) -> None:
    if not isinstance(document, dict):
        raise ValueError(f"{label} must be an object")
    actual = set(document)
    if actual != expected:
        raise ValueError(
            f"{label} field coverage mismatch; "
            f"missing={sorted(expected - actual)}, unknown={sorted(actual - expected)}"
        )


def _validate_sha256(value: Any, label: str) -> None:
    if not isinstance(value, str) or len(value) != 64 or any(ch not in "0123456789abcdef" for ch in value):
        raise ValueError(f"{label} must be a lowercase SHA-256")


def _normalized_descriptors(values: Iterable[dict] | None, label: str) -> list[dict]:
    normalized = []
    for value in values or ():
        if not isinstance(value, dict):
            raise ValueError(f"{label} descriptor must be an object")
        identifier = value.get("id")
        digest = value.get("sha256")
        if not isinstance(identifier, str) or not identifier:
            raise ValueError(f"{label} descriptor id missing")
        _validate_sha256(digest, f"{label} {identifier} sha256")
        normalized.append({key: copy.deepcopy(value[key]) for key in sorted(value)})
    identifiers = [item["id"] for item in normalized]
    if len(identifiers) != len(set(identifiers)):
        raise ValueError(f"duplicate {label} descriptor id")
    return sorted(normalized, key=lambda item: item["id"])


def _realization_structural_state(base_state: dict, parameters: dict[str, float]) -> dict:
    structural = copy.deepcopy(base_state["structural"])
    for country in structural.get("countries", {}).values():
        country.setdefault("economy", {}).pop("production_scale", None)
        country["economy"].pop("production_scale_origin", None)
    initialize_production_scales(
        structural,
        capital_elasticity=parameters["economy.capital_elasticity"],
    )
    return structural


def build_scenario_manifest(
    base_state: dict,
    *,
    months: int,
    datasets: Iterable[dict] | None = None,
    boundary: dict | None = None,
) -> dict:
    if base_state.get("model_version") != MODEL_VERSION:
        raise ValueError(f"scenario state must identify HWS {MODEL_VERSION}")
    if base_state.get("schema_version") != SCHEMA_VERSION:
        raise ValueError(f"scenario state must use {SCHEMA_VERSION}")
    months = int(months)
    if months < 0:
        raise ValueError("scenario months must be non-negative")
    payload = {
        "schema": SCENARIO_MANIFEST_SCHEMA,
        "model_version": MODEL_VERSION,
        "state_schema": base_state.get("schema_version"),
        "start_time": base_state.get("time"),
        "months": months,
        "country_names": sorted(base_state.get("structural", {}).get("countries", {})),
        "canonical_anchor_sha256": canonical_json_hash(base_state.get("canonical_anchor")),
        "initial_structural_state_sha256": canonical_json_hash(base_state.get("structural")),
        "initial_actor_state_sha256": canonical_json_hash(base_state.get("actors", {})),
        "initial_agency_state_sha256": canonical_json_hash(base_state.get("agency", {})),
        "procedure_registry_sha256": canonical_json_hash(
            base_state.get("agency", {}).get("procedures", {})
        ),
        "action_contract_registry_sha256": canonical_json_hash(
            base_state.get("agency", {}).get("action_contracts", {})
        ),
        "agency_semantics_registry_sha256": PROCEDURE_REGISTRY_SHA256,
        "action_semantics_registry_sha256": ACTION_CONTRACT_REGISTRY_SHA256,
        "treaty_clause_registry_sha256": TREATY_CLAUSE_REGISTRY_SHA256,
        "adapter_registry_sha256": ADAPTER_REGISTRY_SHA256,
        "scenario_source_sha256": base_state.get("provenance", {}).get("scenario_sha256")
        or canonical_json_hash(base_state.get("structural")),
        "datasets": _normalized_descriptors(datasets, "dataset"),
        "boundary": copy.deepcopy(boundary or {"calendar_step": "month", "world_scope": "declared_state"}),
    }
    _validate_sha256(payload["scenario_source_sha256"], "scenario source sha256")
    payload["scenario_id"] = canonical_json_hash(payload)
    return payload


def validate_scenario_manifest(document: dict) -> dict:
    _require_exact_fields(
        document,
        {
            "schema",
            "model_version",
            "state_schema",
            "start_time",
            "months",
            "country_names",
            "canonical_anchor_sha256",
            "initial_structural_state_sha256",
            "initial_actor_state_sha256",
            "initial_agency_state_sha256",
            "procedure_registry_sha256",
            "action_contract_registry_sha256",
            "agency_semantics_registry_sha256",
            "action_semantics_registry_sha256",
            "treaty_clause_registry_sha256",
            "adapter_registry_sha256",
            "scenario_source_sha256",
            "datasets",
            "boundary",
            "scenario_id",
        },
        "scenario manifest",
    )
    if document.get("schema") != SCENARIO_MANIFEST_SCHEMA:
        raise ValueError("unsupported scenario manifest schema")
    if document.get("model_version") != MODEL_VERSION:
        raise ValueError("scenario manifest model version mismatch")
    if document.get("state_schema") != SCHEMA_VERSION:
        raise ValueError("scenario manifest state schema mismatch")
    months = document.get("months")
    if isinstance(months, bool) or not isinstance(months, int) or months < 0:
        raise ValueError("scenario months must be a non-negative integer")
    names = document.get("country_names")
    if (
        not isinstance(names, list)
        or not names
        or any(not isinstance(name, str) or not name for name in names)
        or names != sorted(set(names))
    ):
        raise ValueError("scenario country names must be a non-empty sorted unique array")
    if not isinstance(document.get("boundary"), dict):
        raise ValueError("scenario boundary must be an object")
    expected = canonical_json_hash(_payload_without(document, "scenario_id"))
    if document.get("scenario_id") != expected:
        raise ValueError("scenario_id hash mismatch")
    _validate_sha256(document.get("canonical_anchor_sha256"), "canonical anchor sha256")
    _validate_sha256(document.get("initial_structural_state_sha256"), "structural state sha256")
    _validate_sha256(document.get("initial_actor_state_sha256"), "actor state sha256")
    _validate_sha256(document.get("initial_agency_state_sha256"), "agency state sha256")
    _validate_sha256(document.get("procedure_registry_sha256"), "procedure registry sha256")
    for field, label in (
        ("action_contract_registry_sha256", "action contract registry sha256"),
        ("agency_semantics_registry_sha256", "agency semantics registry sha256"),
        ("action_semantics_registry_sha256", "action semantics registry sha256"),
        ("treaty_clause_registry_sha256", "treaty clause registry sha256"),
        ("adapter_registry_sha256", "adapter registry sha256"),
    ):
        _validate_sha256(document.get(field), label)
    expected_registries = {
        "agency_semantics_registry_sha256": PROCEDURE_REGISTRY_SHA256,
        "action_semantics_registry_sha256": ACTION_CONTRACT_REGISTRY_SHA256,
        "treaty_clause_registry_sha256": TREATY_CLAUSE_REGISTRY_SHA256,
        "adapter_registry_sha256": ADAPTER_REGISTRY_SHA256,
    }
    if any(document.get(field) != digest for field, digest in expected_registries.items()):
        raise ValueError("scenario semantics-registry identity mismatch")
    _validate_sha256(document.get("scenario_source_sha256"), "scenario source sha256")
    if _normalized_descriptors(document.get("datasets"), "dataset") != document.get(
        "datasets"
    ):
        raise ValueError("scenario dataset descriptors are not normalized")
    return {"passed": True, "scenario_id": expected}


def assert_scenario_matches_state(base_state: dict, scenario: dict) -> None:
    validate_scenario_manifest(scenario)
    comparisons = {
        "canonical anchor": (
            canonical_json_hash(base_state.get("canonical_anchor")),
            scenario.get("canonical_anchor_sha256"),
        ),
        "structural state": (
            canonical_json_hash(base_state.get("structural")),
            scenario.get("initial_structural_state_sha256"),
        ),
        "actor state": (
            canonical_json_hash(base_state.get("actors", {})),
            scenario.get("initial_actor_state_sha256"),
        ),
        "agency state": (
            canonical_json_hash(base_state.get("agency", {})),
            scenario.get("initial_agency_state_sha256"),
        ),
        "procedure registry": (
            canonical_json_hash(base_state.get("agency", {}).get("procedures", {})),
            scenario.get("procedure_registry_sha256"),
        ),
        "action-contract registry": (
            canonical_json_hash(base_state.get("agency", {}).get("action_contracts", {})),
            scenario.get("action_contract_registry_sha256"),
        ),
        "agency semantics registry": (
            PROCEDURE_REGISTRY_SHA256,
            scenario.get("agency_semantics_registry_sha256"),
        ),
        "action semantics registry": (
            ACTION_CONTRACT_REGISTRY_SHA256,
            scenario.get("action_semantics_registry_sha256"),
        ),
        "treaty clause registry": (
            TREATY_CLAUSE_REGISTRY_SHA256,
            scenario.get("treaty_clause_registry_sha256"),
        ),
        "adapter registry": (
            ADAPTER_REGISTRY_SHA256,
            scenario.get("adapter_registry_sha256"),
        ),
        "country set": (
            sorted(base_state.get("structural", {}).get("countries", {})),
            scenario.get("country_names"),
        ),
        "model version": (base_state.get("model_version"), scenario.get("model_version")),
        "state schema": (base_state.get("schema_version"), scenario.get("state_schema")),
        "start time": (base_state.get("time"), scenario.get("start_time")),
        "scenario source": (
            base_state.get("provenance", {}).get("scenario_sha256")
            or canonical_json_hash(base_state.get("structural")),
            scenario.get("scenario_source_sha256"),
        ),
    }
    mismatches = [name for name, (actual, expected) in comparisons.items() if actual != expected]
    if mismatches:
        raise ValueError("scenario does not match base state: " + ", ".join(mismatches))


def resolve_parameters(base_state: dict, *overrides: dict[str, Any] | None) -> dict[str, float]:
    resolved = {name: float(spec.default) for name, spec in PARAMETERS.items()}
    sources = [base_state.get("epistemic", {}).get("parameter_draw", {}), *overrides]
    for source in sources:
        if source:
            errors = validate_parameter_draw(source)
            if errors:
                raise ValueError("; ".join(errors))
            resolved.update({str(name): float(value) for name, value in source.items()})
    if set(resolved) != set(PARAMETERS):
        raise ValueError("parameter coverage mismatch")
    return dict(sorted(resolved.items()))


def build_realization_manifest(
    base_state: dict,
    scenario: dict,
    *,
    master_seed: int,
    sample_index: int,
    parameter_overrides: dict[str, Any] | None = None,
    model_form_overrides: dict[str, str] | None = None,
    exogenous_inputs: Iterable[dict] | None = None,
    policy_descriptors: Iterable[dict] | None = None,
) -> dict:
    assert_scenario_matches_state(base_state, scenario)
    parameters = resolve_parameters(base_state, parameter_overrides)
    model_forms = resolve_model_forms(
        base_state.get("epistemic", {}).get("model_forms", {}), model_form_overrides
    )
    payload = {
        "schema": REALIZATION_MANIFEST_SCHEMA,
        "model_version": MODEL_VERSION,
        "scenario": copy.deepcopy(scenario),
        "scenario_id": scenario["scenario_id"],
        "parameters": parameters,
        "parameter_registry_sha256": REGISTRY_SHA256,
        "realization_initial_structural_sha256": canonical_json_hash(
            _realization_structural_state(base_state, parameters)
        ),
        "model_forms": model_forms,
        "model_form_registry_sha256": MODEL_FORM_REGISTRY_SHA256,
        "exogenous_inputs": _normalized_descriptors(exogenous_inputs, "exogenous input"),
        "actor_policy": {
            "actor_configuration_sha256": canonical_json_hash(base_state.get("actors", {})),
            "agency_configuration_sha256": canonical_json_hash(base_state.get("agency", {})),
            "procedure_registry_sha256": canonical_json_hash(
                base_state.get("agency", {}).get("procedures", {})
            ),
            "action_contract_registry_sha256": canonical_json_hash(
                base_state.get("agency", {}).get("action_contracts", {})
            ),
            "agency_semantics_registry_sha256": PROCEDURE_REGISTRY_SHA256,
            "action_semantics_registry_sha256": ACTION_CONTRACT_REGISTRY_SHA256,
            "treaty_clause_registry_sha256": TREATY_CLAUSE_REGISTRY_SHA256,
            "adapter_registry_sha256": ADAPTER_REGISTRY_SHA256,
            "decision_model_form": model_forms["actors"],
            "policy_descriptors": _normalized_descriptors(policy_descriptors, "policy"),
            "policy_semantics": f"hws32.actors@{MODEL_VERSION}",
        },
        "stochastic_root": {
            "master_seed": int(master_seed),
            "sample_index": int(sample_index),
            "address_schema": RNG_ADDRESS_SCHEMA,
            "process_registry_sha256": PROCESS_REGISTRY_SHA256,
            "process_versions": {
                process_id: spec.version for process_id, spec in sorted(PROCESS_REGISTRY.items())
            },
        },
        "coverage": {
            "status": REALIZATION_INTEGRITY_STATUS,
            "parameter_count": len(parameters),
            "parameter_registry_count": len(PARAMETERS),
            "model_form_domain_count": len(model_forms),
            "model_form_registry_domain_count": len(MODEL_FORM_REGISTRY),
            "stochastic_process_count": len(PROCESS_REGISTRY),
            "complete": True,
        },
    }
    payload["realization_id"] = canonical_json_hash(payload)
    return payload


def validate_realization_manifest(document: dict) -> dict:
    _require_exact_fields(
        document,
        {
            "schema",
            "model_version",
            "scenario",
            "scenario_id",
            "parameters",
            "parameter_registry_sha256",
            "realization_initial_structural_sha256",
            "model_forms",
            "model_form_registry_sha256",
            "exogenous_inputs",
            "actor_policy",
            "stochastic_root",
            "coverage",
            "realization_id",
        },
        "realization manifest",
    )
    if document.get("schema") != REALIZATION_MANIFEST_SCHEMA:
        raise ValueError("unsupported realization manifest schema")
    if document.get("model_version") != MODEL_VERSION:
        raise ValueError("realization manifest model version mismatch")
    validate_scenario_manifest(document.get("scenario", {}))
    if document.get("scenario_id") != document["scenario"].get("scenario_id"):
        raise ValueError("scenario identity mismatch")
    parameters = document.get("parameters", {})
    if set(parameters) != set(PARAMETERS):
        missing = sorted(set(PARAMETERS) - set(parameters))
        unknown = sorted(set(parameters) - set(PARAMETERS))
        raise ValueError(f"parameter coverage mismatch; missing={missing}, unknown={unknown}")
    errors = validate_parameter_draw(parameters)
    if errors:
        raise ValueError("; ".join(errors))
    try:
        resolved_forms = resolve_model_forms(document.get("model_forms", {}))
    except ValueError as exc:
        raise ValueError(f"model form validation failed: {exc}") from exc
    if resolved_forms != document.get("model_forms"):
        raise ValueError("model form coverage is not fully resolved")
    if document.get("parameter_registry_sha256") != REGISTRY_SHA256:
        raise ValueError("parameter registry identity mismatch")
    _validate_sha256(
        document.get("realization_initial_structural_sha256"),
        "realization initial structural sha256",
    )
    if document.get("model_form_registry_sha256") != MODEL_FORM_REGISTRY_SHA256:
        raise ValueError("model form registry identity mismatch")
    stochastic = document.get("stochastic_root", {})
    if isinstance(stochastic.get("master_seed"), bool) or not isinstance(
        stochastic.get("master_seed"), int
    ):
        raise ValueError("stochastic master seed must be an integer")
    if (
        isinstance(stochastic.get("sample_index"), bool)
        or not isinstance(stochastic.get("sample_index"), int)
        or stochastic["sample_index"] < 0
    ):
        raise ValueError("stochastic sample index must be a non-negative integer")
    if stochastic.get("address_schema") != RNG_ADDRESS_SCHEMA:
        raise ValueError("counter address schema mismatch")
    if stochastic.get("process_registry_sha256") != PROCESS_REGISTRY_SHA256:
        raise ValueError("stochastic process registry mismatch")
    if stochastic.get("process_versions") != {
        process_id: spec.version for process_id, spec in sorted(PROCESS_REGISTRY.items())
    }:
        raise ValueError("stochastic process-version coverage mismatch")
    if _normalized_descriptors(
        document.get("exogenous_inputs"), "exogenous input"
    ) != document.get("exogenous_inputs"):
        raise ValueError("exogenous-input descriptors are not normalized")
    actor_policy = document.get("actor_policy", {})
    normalized_policies = _normalized_descriptors(
        actor_policy.get("policy_descriptors"), "policy"
    )
    expected_actor_policy = {
        "actor_configuration_sha256": document["scenario"]["initial_actor_state_sha256"],
        "agency_configuration_sha256": document["scenario"]["initial_agency_state_sha256"],
        "procedure_registry_sha256": document["scenario"]["procedure_registry_sha256"],
        "action_contract_registry_sha256": document["scenario"][
            "action_contract_registry_sha256"
        ],
        "agency_semantics_registry_sha256": PROCEDURE_REGISTRY_SHA256,
        "action_semantics_registry_sha256": ACTION_CONTRACT_REGISTRY_SHA256,
        "treaty_clause_registry_sha256": TREATY_CLAUSE_REGISTRY_SHA256,
        "adapter_registry_sha256": ADAPTER_REGISTRY_SHA256,
        "decision_model_form": document["model_forms"]["actors"],
        "policy_descriptors": normalized_policies,
        "policy_semantics": f"hws32.actors@{MODEL_VERSION}",
    }
    if actor_policy != expected_actor_policy:
        raise ValueError("actor-policy identity mismatch")
    for field in (
        "procedure_registry_sha256",
        "action_contract_registry_sha256",
        "agency_semantics_registry_sha256",
        "action_semantics_registry_sha256",
        "treaty_clause_registry_sha256",
        "adapter_registry_sha256",
    ):
        _validate_sha256(actor_policy.get(field), field.replace("_", " "))
    expected_coverage = {
        "status": REALIZATION_INTEGRITY_STATUS,
        "parameter_count": len(PARAMETERS),
        "parameter_registry_count": len(PARAMETERS),
        "model_form_domain_count": len(MODEL_FORM_REGISTRY),
        "model_form_registry_domain_count": len(MODEL_FORM_REGISTRY),
        "stochastic_process_count": len(PROCESS_REGISTRY),
        "complete": True,
    }
    if document.get("coverage") != expected_coverage:
        raise ValueError("realization coverage record mismatch")
    expected = canonical_json_hash(_payload_without(document, "realization_id"))
    if document.get("realization_id") != expected:
        raise ValueError("realization_id hash mismatch")
    return {
        "passed": True,
        "realization_id": expected,
        "parameter_count": len(PARAMETERS),
        "model_form_domain_count": len(MODEL_FORM_REGISTRY),
        "stochastic_process_count": len(PROCESS_REGISTRY),
    }




def _code_semantics_payload(code) -> dict:
    constants = []
    for value in code.co_consts:
        if hasattr(value, "co_code") and hasattr(value, "co_consts"):
            constants.append({"code": _code_semantics_payload(value)})
        elif isinstance(value, (str, int, float, bool, type(None), bytes)):
            constants.append(value.hex() if isinstance(value, bytes) else value)
        else:
            constants.append({"type": type(value).__name__})
    return {
        "bytecode": code.co_code.hex(),
        "names": list(code.co_names),
        "varnames": list(code.co_varnames),
        "freevars": list(code.co_freevars),
        "cellvars": list(code.co_cellvars),
        "constants": constants,
    }


def callable_semantics_sha256(callable_obj: Any) -> str:
    function = getattr(callable_obj, "__func__", callable_obj)
    code = getattr(function, "__code__", None)
    if code is None:
        raise ValueError("federate step callable has no inspectable Python code")
    return canonical_json_hash(_code_semantics_payload(code))

def federate_descriptor(federate: Any) -> dict:
    if isinstance(federate, str):
        return {"name": federate, "kind": "named_component"}
    descriptor = {
        "name": str(federate.name),
        "domain": str(federate.domain),
        "module": federate.__class__.__module__,
        "class": federate.__class__.__qualname__,
        "cadence_months": int(federate.cadence_months),
        "implementation_module_sha256": module_source_sha256(federate.__class__.__module__),
        "implementation_runtime_sha256": callable_semantics_sha256(federate.step),
    }
    contract = getattr(federate, "contract", None)
    if contract is not None:
        descriptor["contract"] = asdict(contract) if is_dataclass(contract) else copy.deepcopy(contract)
    return descriptor


def build_execution_manifest(
    realization: dict,
    *,
    fidelity: str,
    federates: Iterable[Any],
    adapters: Iterable[dict] | None = None,
    numerical_settings: dict | None = None,
    environment: dict | None = None,
) -> dict:
    validate_realization_manifest(realization)
    fidelity = str(fidelity).upper()
    if fidelity not in {"ROM", "DETAILED"}:
        raise ValueError("fidelity must be ROM or DETAILED")
    environment_record = copy.deepcopy(
        environment
        or {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "numpy": np.__version__,
        }
    )
    payload = {
        "schema": EXECUTION_MANIFEST_SCHEMA,
        "model_version": MODEL_VERSION,
        "realization_id": realization["realization_id"],
        "fidelity": fidelity,
        "federates": [federate_descriptor(federate) for federate in federates],
        "adapters": _normalized_descriptors(adapters, "adapter"),
        "numerical_settings": copy.deepcopy(
            numerical_settings or {"time_step": "1 month", "float_semantics": "IEEE-754 binary64"}
        ),
        "environment": environment_record,
        "engine_semantics": {
            "model_version": MODEL_VERSION,
            "state_schema": realization["scenario"]["state_schema"],
            "rng_address_schema": RNG_ADDRESS_SCHEMA,
            "process_registry_sha256": PROCESS_REGISTRY_SHA256,
            "procedure_registry_sha256": PROCEDURE_REGISTRY_SHA256,
            "action_contract_registry_sha256": ACTION_CONTRACT_REGISTRY_SHA256,
            "treaty_clause_registry_sha256": TREATY_CLAUSE_REGISTRY_SHA256,
            "adapter_registry_sha256": ADAPTER_REGISTRY_SHA256,
            "engine_source_sha256": engine_source_sha256(),
        },
    }
    payload["execution_id"] = canonical_json_hash(payload)
    names = [item["name"] for item in payload["federates"]]
    if not names or len(names) != len(set(names)):
        raise ValueError("execution federates must be non-empty and uniquely named")
    return payload


def validate_execution_manifest(document: dict, realization: dict | None = None) -> dict:
    _require_exact_fields(
        document,
        {
            "schema",
            "model_version",
            "realization_id",
            "fidelity",
            "federates",
            "adapters",
            "numerical_settings",
            "environment",
            "engine_semantics",
            "execution_id",
        },
        "execution manifest",
    )
    if document.get("schema") != EXECUTION_MANIFEST_SCHEMA:
        raise ValueError("unsupported execution manifest schema")
    if document.get("model_version") != MODEL_VERSION:
        raise ValueError("execution manifest model version mismatch")
    if document.get("fidelity") not in {"ROM", "DETAILED"}:
        raise ValueError("execution fidelity must be ROM or DETAILED")
    federates = document.get("federates")
    if not isinstance(federates, list) or not federates:
        raise ValueError("execution federates must be a non-empty array")
    names = [item.get("name") for item in federates if isinstance(item, dict)]
    if len(names) != len(federates) or any(not isinstance(name, str) or not name for name in names):
        raise ValueError("invalid execution federate descriptor")
    if len(names) != len(set(names)):
        raise ValueError("execution federate names must be unique")
    if _normalized_descriptors(document.get("adapters"), "adapter") != document.get("adapters"):
        raise ValueError("execution adapter descriptors are not normalized")
    if not isinstance(document.get("numerical_settings"), dict) or not isinstance(
        document.get("environment"), dict
    ):
        raise ValueError("execution numerical settings and environment must be objects")
    if realization is not None:
        validate_realization_manifest(realization)
        if document.get("realization_id") != realization.get("realization_id"):
            raise ValueError("execution/realization identity mismatch")
        expected_engine = {
            "model_version": MODEL_VERSION,
            "state_schema": realization["scenario"]["state_schema"],
            "rng_address_schema": RNG_ADDRESS_SCHEMA,
            "process_registry_sha256": PROCESS_REGISTRY_SHA256,
            "procedure_registry_sha256": PROCEDURE_REGISTRY_SHA256,
            "action_contract_registry_sha256": ACTION_CONTRACT_REGISTRY_SHA256,
            "treaty_clause_registry_sha256": TREATY_CLAUSE_REGISTRY_SHA256,
            "adapter_registry_sha256": ADAPTER_REGISTRY_SHA256,
            "engine_source_sha256": engine_source_sha256(),
        }
        if document.get("engine_semantics") != expected_engine:
            raise ValueError("execution engine-semantics identity mismatch")
    expected = canonical_json_hash(_payload_without(document, "execution_id"))
    if document.get("execution_id") != expected:
        raise ValueError("execution_id hash mismatch")
    return {"passed": True, "execution_id": expected}


def lift_realization_manifest(base_state: dict, manifest: dict) -> dict:
    validate_realization_manifest(manifest)
    assert_scenario_matches_state(base_state, manifest["scenario"])
    state = copy.deepcopy(base_state)
    state.setdefault("runtime", {})["realization_id"] = manifest["realization_id"]
    state["runtime"]["realization_identity_scope"] = "COMPLETE"
    state.setdefault("epistemic", {})["parameter_draw"] = copy.deepcopy(manifest["parameters"])
    state["epistemic"]["parameter_registry_sha256"] = REGISTRY_SHA256
    state["epistemic"]["model_forms"] = copy.deepcopy(manifest["model_forms"])
    state["epistemic"]["model_form_registry_sha256"] = MODEL_FORM_REGISTRY_SHA256
    state.setdefault("provenance", {})["scenario_id"] = manifest["scenario_id"]
    state["provenance"]["realization_manifest_sha256"] = canonical_json_hash(manifest)
    state["provenance"]["realization_integrity_status"] = REALIZATION_INTEGRITY_STATUS
    state["provenance"]["process_registry_sha256"] = PROCESS_REGISTRY_SHA256
    state["provenance"]["rom_sample_index"] = int(
        manifest["stochastic_root"]["sample_index"]
    )
    state["structural"] = _realization_structural_state(base_state, manifest["parameters"])
    if canonical_json_hash(state["structural"]) != manifest["realization_initial_structural_sha256"]:
        raise ValueError("lifted structural-state identity mismatch")
    return state


def assert_lifted_state_matches_manifest(state: dict, manifest: dict) -> None:
    validate_realization_manifest(manifest)
    comparisons = {
        "model version": (state.get("model_version"), MODEL_VERSION),
        "state schema": (state.get("schema_version"), SCHEMA_VERSION),
        "start time": (state.get("time"), manifest["scenario"]["start_time"]),
        "canonical anchor": (
            canonical_json_hash(state.get("canonical_anchor")),
            manifest["scenario"]["canonical_anchor_sha256"],
        ),
        "structural state": (
            canonical_json_hash(state.get("structural")),
            manifest["realization_initial_structural_sha256"],
        ),
        "actor state": (
            canonical_json_hash(state.get("actors", {})),
            manifest["scenario"]["initial_actor_state_sha256"],
        ),
        "agency state": (
            canonical_json_hash(state.get("agency", {})),
            manifest["scenario"]["initial_agency_state_sha256"],
        ),
        "realization id": (
            state.get("runtime", {}).get("realization_id"),
            manifest["realization_id"],
        ),
        "parameters": (state.get("epistemic", {}).get("parameter_draw"), manifest["parameters"]),
        "model forms": (state.get("epistemic", {}).get("model_forms"), manifest["model_forms"]),
        "parameter registry": (
            state.get("epistemic", {}).get("parameter_registry_sha256"),
            manifest["parameter_registry_sha256"],
        ),
        "model-form registry": (
            state.get("epistemic", {}).get("model_form_registry_sha256"),
            manifest["model_form_registry_sha256"],
        ),
        "scenario provenance": (
            state.get("provenance", {}).get("scenario_id"),
            manifest["scenario_id"],
        ),
        "manifest provenance": (
            state.get("provenance", {}).get("realization_manifest_sha256"),
            canonical_json_hash(manifest),
        ),
        "initial month": (state.get("runtime", {}).get("month_index"), 0),
        "initial event sequence": (state.get("runtime", {}).get("event_sequence"), 0),
    }
    mismatches = [name for name, (actual, expected) in comparisons.items() if actual != expected]
    if mismatches:
        raise ValueError("lifted state does not match realization manifest: " + ", ".join(mismatches))


def trace_identity(payload: dict) -> str:
    return canonical_json_hash(_payload_without(payload, "trace_id"))
