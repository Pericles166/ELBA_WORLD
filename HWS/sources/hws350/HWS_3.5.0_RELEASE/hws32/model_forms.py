from __future__ import annotations

"""Executable model-form registry used by complete realization resolution."""

from .state import canonical_json_hash
from .version import MODEL_VERSION


MODEL_FORM_REGISTRY = {
    "economy": {
        "default": "hybrid_stock_flow",
        "forms": ("hybrid_stock_flow", "supply_led", "demand_constrained"),
        "selection": "epistemic draw",
        "implemented_in": "hws32.federates.economy",
    },
    "actors": {
        "default": "softmax_bounded_rationality",
        "forms": ("softmax_bounded_rationality", "satisficing", "best_response_with_tremble"),
        "selection": "epistemic draw",
        "implemented_in": "hws32.actors",
    },
    "politics": {
        "default": "hybrid_legitimacy_pressure",
        "forms": ("hybrid_legitimacy_pressure", "structural_pressure", "performance_legitimacy"),
        "selection": "epistemic draw",
        "implemented_in": "hws32.federates.politics",
    },
    "conflict": {
        "default": "misperception_escalation",
        "forms": ("misperception_escalation", "rational_deterrence", "power_transition"),
        "selection": "epistemic draw",
        "implemented_in": "hws32.federates.conflict",
    },
    "diplomacy": {
        "default": "reciprocity_security",
        "forms": ("reciprocity_security", "commercial_peace", "security_dilemma"),
        "selection": "epistemic draw",
        "implemented_in": "hws32.federates.diplomacy",
    },
    "finance": {
        "default": "adaptive_taylor_credit",
        "forms": ("adaptive_taylor_credit", "credit_cycle_accelerator", "gold_constraint"),
        "selection": "epistemic draw",
        "implemented_in": "hws32.federates.finance",
    },
    "fiscal": {
        "default": "debt_feedback",
        "forms": ("debt_feedback", "balanced_budget", "debt_tolerance"),
        "selection": "epistemic draw",
        "implemented_in": "hws32.federates.fiscal",
    },
    "demography": {
        "default": "cohort_component",
        "forms": ("cohort_component", "demographic_transition", "shock_sensitive_cohort"),
        "selection": "epistemic draw",
        "implemented_in": "hws32.federates.demography",
    },
    "health": {
        "default": "sir_capacity_feedback",
        "forms": ("sir_capacity_feedback", "sir_mass_action", "network_import_pressure"),
        "selection": "epistemic draw",
        "implemented_in": "hws32.federates.health",
    },
    "technology": {
        "default": "hybrid_capability_knowledge",
        "forms": ("hybrid_capability_knowledge", "knowledge_push", "capability_diffusion"),
        "selection": "epistemic draw",
        "implemented_in": "hws32.federates.technology",
    },
}


def model_form_registry_document() -> dict:
    payload = {
        "schema": "HWS32-MODEL-FORM-REGISTRY-1",
        "model_version": MODEL_VERSION,
        "domains": {
            domain: {
                **spec,
                "forms": list(spec["forms"]),
            }
            for domain, spec in MODEL_FORM_REGISTRY.items()
        },
    }
    payload["registry_sha256"] = canonical_json_hash(payload)
    return payload


MODEL_FORM_REGISTRY_SHA256 = model_form_registry_document()["registry_sha256"]


def resolve_model_forms(*sources: dict[str, str] | None) -> dict[str, str]:
    resolved = {domain: spec["default"] for domain, spec in MODEL_FORM_REGISTRY.items()}
    for source in sources:
        if source:
            resolved.update({str(key): str(value) for key, value in source.items()})
    if set(resolved) != set(MODEL_FORM_REGISTRY):
        unknown = sorted(set(resolved) - set(MODEL_FORM_REGISTRY))
        missing = sorted(set(MODEL_FORM_REGISTRY) - set(resolved))
        raise ValueError(f"model form coverage mismatch; missing={missing}, unknown={unknown}")
    invalid = {
        domain: value
        for domain, value in resolved.items()
        if value not in MODEL_FORM_REGISTRY[domain]["forms"]
    }
    if invalid:
        raise ValueError(f"unsupported model form values: {invalid}")
    return dict(sorted(resolved.items()))
