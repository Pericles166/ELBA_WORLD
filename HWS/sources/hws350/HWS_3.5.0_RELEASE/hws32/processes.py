from __future__ import annotations

"""Versioned stochastic-process contract for HWS 3.4."""

from dataclasses import asdict, dataclass

from .state import canonical_json_hash
from .version import MODEL_VERSION, RNG_ADDRESS_SCHEMA


class ProcessRegistryError(ValueError):
    pass


@dataclass(frozen=True)
class StochasticProcessSpec:
    process_id: str
    version: str
    coupling_class: str
    primitive: str
    rom_implemented: bool
    detailed_federates: tuple[str, ...]
    required_when: str
    description: str


_SPECS = (
    StochasticProcessSpec(
        "economy.output", "1", "shared_exact", "normal", True, ("ECONOMY",),
        "economy federate executes", "Monthly country output innovation primitive",
    ),
    StochasticProcessSpec(
        "finance.stress", "1", "shared_exact", "normal", True, ("FINANCE",),
        "finance federate executes", "Monthly country financial-stress primitive",
    ),
    StochasticProcessSpec(
        "actors.observation", "1", "detailed_only", "normal", False, ("PERCEPTION",),
        "actors and perception federate exist", "Actor-local domestic and foreign observation error",
    ),
    StochasticProcessSpec(
        "actors.choice", "1", "detailed_only", "categorical_uniform", False, ("ACTOR_DECISIONS",),
        "actors and decision federate exist", "Bounded-rational action selection primitive",
    ),
    StochasticProcessSpec(
        "agriculture.harvest", "1", "detailed_only", "normal", False, ("AGRICULTURE",),
        "agriculture federate executes", "Country harvest disturbance",
    ),
    StochasticProcessSpec(
        "conflict.escalation", "2", "detailed_only", "normal", False,
        ("CONFLICT", "MULTILATERAL_CONFLICT"),
        "a conflict edge exists", "Bilateral escalation disturbance",
    ),
    StochasticProcessSpec(
        "enterprise.innovation", "1", "detailed_only", "normal", False, ("ENTERPRISE_MESO",),
        "enterprise cohorts exist", "Firm-cohort innovation primitive",
    ),
    StochasticProcessSpec(
        "environment.weather", "1", "detailed_only", "normal", False, ("ENVIRONMENT",),
        "environment federate executes", "Country weather anomaly innovation",
    ),
    StochasticProcessSpec(
        "technology.knowledge", "1", "detailed_only", "normal", False, ("TECHNOLOGY",),
        "technology federate executes", "Country knowledge-stock innovation",
    ),
    StochasticProcessSpec(
        "technology.adoption", "1", "detailed_only", "normal", False, ("TECHNOLOGY",),
        "a technology catalog entry exists", "Country-technology adoption disturbance",
    ),
    StochasticProcessSpec(
        "politics.transition_outcome", "1", "detailed_only", "categorical_uniform", False,
        ("POLITICAL_TRANSITION",), "a political crisis resolves",
        "Country political-transition outcome selection primitive",
    ),
    StochasticProcessSpec(
        "contingency.hazard", "1", "detailed_only", "uniform", False,
        ("CONTINGENCY",), "a configured contingency is evaluated",
        "Configured exogenous-contingency hazard primitive",
    ),
)

PROCESS_REGISTRY = {spec.process_id: spec for spec in _SPECS}


def process_registry_document() -> dict:
    payload = {
        "schema": "HWS34-STOCHASTIC-PROCESS-REGISTRY-1",
        "model_version": MODEL_VERSION,
        "address_schema": RNG_ADDRESS_SCHEMA,
        "processes": {
            process_id: {
                **asdict(spec),
                "detailed_federates": list(spec.detailed_federates),
            }
            for process_id, spec in sorted(PROCESS_REGISTRY.items())
        },
    }
    payload["registry_sha256"] = canonical_json_hash(payload)
    return payload


PROCESS_REGISTRY_SHA256 = process_registry_document()["registry_sha256"]


def resolve_process(federate_name: str, channel: str) -> StochasticProcessSpec:
    federate = str(federate_name).upper()
    channel = str(channel)
    if federate == "ECONOMY" and channel == "output":
        process_id = "economy.output"
    elif federate == "FINANCE" and channel == "stress":
        process_id = "finance.stress"
    elif federate == "PERCEPTION":
        process_id = "actors.observation"
    elif federate == "ACTOR_DECISIONS" and channel == "choice":
        process_id = "actors.choice"
    elif federate == "AGRICULTURE" and channel == "harvest":
        process_id = "agriculture.harvest"
    elif federate in {"CONFLICT", "MULTILATERAL_CONFLICT"} and channel == "escalation":
        process_id = "conflict.escalation"
    elif federate == "ENTERPRISE_MESO" and channel == "innovation":
        process_id = "enterprise.innovation"
    elif federate == "ENVIRONMENT" and channel == "weather":
        process_id = "environment.weather"
    elif federate == "TECHNOLOGY" and channel == "knowledge":
        process_id = "technology.knowledge"
    elif federate == "TECHNOLOGY" and channel == "adoption":
        process_id = "technology.adoption"
    elif federate == "POLITICAL_TRANSITION" and channel == "transition_outcome":
        process_id = "politics.transition_outcome"
    elif federate == "CONTINGENCY" and channel == "hazard":
        process_id = "contingency.hazard"
    else:
        raise ProcessRegistryError(
            f"unregistered stochastic access: federate={federate_name!r}, channel={channel!r}"
        )
    return PROCESS_REGISTRY[process_id]
