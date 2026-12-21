from __future__ import annotations

"""Fail-closed specialist-kernel adapter boundary for HWS 3.4."""

import copy
import fnmatch
import math
from dataclasses import asdict, dataclass
from typing import Any

from .state import canonical_json_hash
from .version import MODEL_VERSION


FORBIDDEN_OUTPUT_PREFIXES = (
    "canonical_anchor",
    "canonical_anchor_sha256",
    "schema_version",
    "model_version",
    "time",
    "agency",
    "runtime",
    "provenance",
    "epistemic",
)
ALLOWED_INPUT_ROOTS = {"structural", "actors"}
ALLOWED_OUTPUT_ROOTS = {"structural"}


@dataclass(frozen=True)
class AdapterContract:
    adapter_id: str
    domain: str
    version: str
    input_paths: tuple[str, ...]
    output_paths: tuple[str, ...]
    event_types: tuple[str, ...]
    conservation_rules: tuple[str, ...]
    input_schema_sha256: str
    output_schema_sha256: str
    validation_artifact_sha256: str
    canonical_status: str = "experimental"


@dataclass
class SpecialistKernelResult:
    state_patch: dict[str, Any]
    events: list[dict]
    diagnostics: dict


class SpecialistKernelAdapter:
    """Base interface for operational, spatial and other specialist kernels."""

    contract: AdapterContract | None = None
    required_resolution = "micro"

    def available(self, state, context) -> bool:
        return False

    def run(self, state, rng, context) -> SpecialistKernelResult:
        raise NotImplementedError


def _is_sha256(value: Any) -> bool:
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(character in "0123456789abcdef" for character in value)
    )


def adapter_contract_document(contract: AdapterContract) -> dict:
    payload = {
        "schema": "HWS34-ADAPTER-CONTRACT-1",
        "model_version": MODEL_VERSION,
        **asdict(contract),
        "input_paths": list(contract.input_paths),
        "output_paths": list(contract.output_paths),
        "event_types": list(contract.event_types),
        "conservation_rules": list(contract.conservation_rules),
    }
    payload["contract_sha256"] = canonical_json_hash(payload)
    return payload


def adapter_registry_document() -> dict:
    payload = {
        "schema": "HWS34-ADAPTER-REGISTRY-1",
        "model_version": MODEL_VERSION,
        "required_contract_fields": list(AdapterContract.__dataclass_fields__),
        "protected_output_prefixes": list(FORBIDDEN_OUTPUT_PREFIXES),
        "recognized_domain_classes": [
            "logistics",
            "rail",
            "ports",
            "naval",
            "theater",
            "supply",
            "operations",
            "enterprise",
            "spatial",
        ],
    }
    payload["registry_sha256"] = canonical_json_hash(payload)
    return payload


ADAPTER_REGISTRY_SHA256 = adapter_registry_document()["registry_sha256"]


def validate_adapter_contract(contract: AdapterContract) -> dict:
    if not isinstance(contract, AdapterContract):
        raise ValueError("adapter must declare an AdapterContract")
    for label, value in (
        ("adapter_id", contract.adapter_id),
        ("domain", contract.domain),
        ("version", contract.version),
    ):
        if not isinstance(value, str) or not value:
            raise ValueError(f"adapter contract {label} is missing")
    for label, values in (
        ("input_paths", contract.input_paths),
        ("output_paths", contract.output_paths),
        ("event_types", contract.event_types),
    ):
        if not isinstance(values, tuple) or not values or any(
            not isinstance(item, str) or not item for item in values
        ):
            raise ValueError(f"adapter contract {label} must be a non-empty tuple")
        if len(set(values)) != len(values):
            raise ValueError(f"adapter contract {label} contains duplicates")
    if not isinstance(contract.conservation_rules, tuple):
        raise ValueError("adapter conservation_rules must be a tuple")
    for label, value in (
        ("input_schema_sha256", contract.input_schema_sha256),
        ("output_schema_sha256", contract.output_schema_sha256),
        ("validation_artifact_sha256", contract.validation_artifact_sha256),
    ):
        if not _is_sha256(value):
            raise ValueError(f"adapter contract {label} must be a lowercase SHA-256")
    if contract.canonical_status not in {
        "experimental",
        "qualified_contract",
        "campaign_qualified",
    }:
        raise ValueError("adapter contract has invalid canonical_status")
    for path in contract.input_paths:
        segments = path.split(".")
        if (
            len(segments) < 2
            or any(not segment or segment == "**" for segment in segments)
            or segments[0] not in ALLOWED_INPUT_ROOTS
        ):
            raise ValueError(f"adapter contract declares invalid input path: {path}")
    for path in contract.output_paths:
        segments = path.split(".")
        if (
            len(segments) < 3
            or any(not segment or segment == "**" for segment in segments)
            or segments[0] not in ALLOWED_OUTPUT_ROOTS
            or any(character in segments[-1] for character in "*?[")
        ):
            raise ValueError(f"adapter contract declares invalid output path: {path}")
        if any(
            path == prefix or path.startswith(prefix + ".")
            for prefix in FORBIDDEN_OUTPUT_PREFIXES
        ):
            raise ValueError(f"adapter contract declares protected output path: {path}")
    return {
        "passed": True,
        "contract_sha256": adapter_contract_document(contract)["contract_sha256"],
    }


def _walk_values(value: Any, path: str = "result"):
    if isinstance(value, dict):
        for key in sorted(value):
            yield from _walk_values(value[key], f"{path}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from _walk_values(item, f"{path}[{index}]")
    else:
        yield path, value


def _validate_finite_json(value: Any) -> None:
    for path, item in _walk_values(value):
        if isinstance(item, float) and not math.isfinite(item):
            raise ValueError(f"adapter result contains non-finite number at {path}")
        if not isinstance(item, (str, int, float, bool, type(None))):
            raise ValueError(f"adapter result contains non-JSON value at {path}")
    canonical_json_hash(value)


def _path_allowed(path: str, patterns: tuple[str, ...]) -> bool:
    path_segments = path.split(".")
    return any(
        len(path_segments) == len(pattern.split("."))
        and all(
            fnmatch.fnmatchcase(segment, pattern_segment)
            for segment, pattern_segment in zip(path_segments, pattern.split("."))
        )
        for pattern in patterns
    )


_MISSING = object()


def _project_pattern(value: Any, segments: list[str], index: int = 0):
    if index == len(segments):
        return copy.deepcopy(value), 1
    if not isinstance(value, dict):
        return _MISSING, 0
    projected: dict[str, Any] = {}
    match_count = 0
    pattern = segments[index]
    for key in sorted(value):
        if not isinstance(key, str) or not fnmatch.fnmatchcase(key, pattern):
            continue
        child, child_count = _project_pattern(value[key], segments, index + 1)
        if child_count:
            projected[key] = child
            match_count += child_count
    if not match_count:
        return _MISSING, 0
    return projected, match_count


def _merge_projection(target: dict, source: dict) -> None:
    for key, value in source.items():
        if key not in target:
            target[key] = copy.deepcopy(value)
        elif isinstance(target[key], dict) and isinstance(value, dict):
            _merge_projection(target[key], value)
        elif target[key] != value:
            raise ValueError(f"overlapping adapter input projections disagree at {key}")


def project_declared_inputs(state: dict, patterns: tuple[str, ...]) -> dict:
    """Return only contract-declared state subtrees, preserving nesting."""

    projected: dict[str, Any] = {}
    for pattern in patterns:
        value, match_count = _project_pattern(state, pattern.split("."))
        if not match_count:
            raise ValueError(f"declared input path matched no host state: {pattern}")
        _merge_projection(projected, value)
    return projected




def _verify_validation_artifact(contract: AdapterContract, context: dict) -> None:
    if contract.canonical_status == "experimental":
        return
    registry = context.get("adapter_validation_artifacts") if isinstance(context, dict) else None
    expected = registry.get(contract.adapter_id) if isinstance(registry, dict) else None
    if expected != contract.validation_artifact_sha256:
        raise ValueError(
            f"qualified adapter validation artifact is not host-verified: {contract.adapter_id}"
        )


def _host_verify_conservation(rule: str, result: SpecialistKernelResult) -> bool:
    values = list(result.state_patch.values())
    if rule == "bounded_0_1":
        return all(
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            and math.isfinite(float(value))
            and 0.0 <= float(value) <= 1.0
            for value in values
        )
    if rule == "bounded":
        return all(
            not isinstance(value, float) or math.isfinite(value)
            for value in values
        )
    raise ValueError(f"unknown host conservation rule: {rule}")

def execute_specialist_adapter(
    adapter: SpecialistKernelAdapter,
    state: dict,
    rng,
    context: dict,
) -> SpecialistKernelResult:
    contract = getattr(adapter, "contract", None)
    validation = validate_adapter_contract(contract)
    _verify_validation_artifact(contract, context)
    declared_input = project_declared_inputs(state, contract.input_paths)
    declared_input_sha256 = canonical_json_hash(declared_input)
    if not adapter.available(copy.deepcopy(declared_input), copy.deepcopy(context)):
        raise ValueError(f"specialist adapter {contract.adapter_id} is unavailable")
    before_hash = canonical_json_hash(state)
    result = adapter.run(copy.deepcopy(declared_input), rng, copy.deepcopy(context))
    if canonical_json_hash(state) != before_hash:
        raise ValueError("specialist adapter mutated host state outside its result")
    if not isinstance(result, SpecialistKernelResult):
        raise ValueError("specialist adapter returned the wrong result type")
    if not isinstance(result.state_patch, dict):
        raise ValueError("adapter state_patch must be an object of dotted paths")
    for path in result.state_patch:
        if not isinstance(path, str) or not path:
            raise ValueError("adapter patch path must be a non-empty string")
        if any(character in path for character in "*?["):
            raise ValueError(f"adapter patch path must be concrete: {path}")
        if not _path_allowed(path, contract.output_paths):
            raise ValueError(f"undeclared output path: {path}")
        if any(path == prefix or path.startswith(prefix + ".") for prefix in FORBIDDEN_OUTPUT_PREFIXES):
            raise ValueError(f"adapter attempted protected output path: {path}")
    if not isinstance(result.events, list):
        raise ValueError("adapter events must be an array")
    for item in result.events:
        if not isinstance(item, dict) or item.get("event_type") not in contract.event_types:
            raise ValueError("adapter emitted an undeclared event type")
        sources = item.get("causal_sources")
        if not isinstance(sources, list) or not sources or any(
            not isinstance(source, str) or not source for source in sources
        ):
            raise ValueError("adapter event must declare causal_sources")
    if not isinstance(result.diagnostics, dict):
        raise ValueError("adapter diagnostics must be an object")
    adapter_conservation = result.diagnostics.get("conservation", {})
    host_conservation = {}
    for rule in contract.conservation_rules:
        if adapter_conservation.get(rule) is not True:
            raise ValueError(f"adapter conservation rule did not pass: {rule}")
        host_passed = _host_verify_conservation(rule, result)
        host_conservation[rule] = host_passed
        if not host_passed:
            raise ValueError(f"host conservation rule did not pass: {rule}")
    _validate_finite_json(
        {
            "state_patch": result.state_patch,
            "events": result.events,
            "diagnostics": result.diagnostics,
        }
    )
    output = copy.deepcopy(result)
    output.diagnostics.update(
        {
            "adapter_id": contract.adapter_id,
            "adapter_version": contract.version,
            "contract_sha256": validation["contract_sha256"],
            "host_input_sha256": declared_input_sha256,
            "host_state_sha256": before_hash,
            "host_conservation": host_conservation,
            "validation_artifact_verified": contract.canonical_status != "experimental",
        }
    )
    output.diagnostics["result_sha256"] = canonical_json_hash(
        {
            "state_patch": output.state_patch,
            "events": output.events,
            "diagnostics": output.diagnostics,
        }
    )
    return output
