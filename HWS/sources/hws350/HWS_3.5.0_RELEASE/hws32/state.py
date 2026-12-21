from __future__ import annotations

"""State primitives for HWS 3.5.

The immutable canonical anchor, mutable true structural state, actor-local
perceptions, epistemic configuration and runtime state are deliberately kept in
separate top-level branches.  All hashing uses canonical JSON so that archives
remain portable across Python versions and operating systems.
"""

import copy
import hashlib
import json
from typing import Any, Iterable

from .version import MODEL_VERSION


SCHEMA_VERSION = "HWS-STATE-3.5"


def canonical_json_bytes(obj: Any) -> bytes:
    return json.dumps(
        obj,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def canonical_json_hash(obj: Any) -> str:
    return hashlib.sha256(canonical_json_bytes(obj)).hexdigest()


def deep_get(obj: dict, path: str, default=None):
    cur: Any = obj
    for token in path.split(".") if path else ():
        if not isinstance(cur, dict) or token not in cur:
            return default
        cur = cur[token]
    return cur


def deep_set(obj: dict, path: str, value: Any) -> None:
    tokens = path.split(".")
    if not tokens or any(not token for token in tokens):
        raise ValueError(f"invalid dotted path: {path!r}")
    cur = obj
    for token in tokens[:-1]:
        nxt = cur.setdefault(token, {})
        if not isinstance(nxt, dict):
            raise TypeError(f"cannot traverse non-object at {token!r} in {path!r}")
        cur = nxt
    cur[tokens[-1]] = value


def deep_add(obj: dict, path: str, delta: float) -> None:
    old = deep_get(obj, path, 0.0)
    deep_set(obj, path, float(old) + float(delta))


def numeric_diff(before: Any, after: Any, prefix: str = "") -> dict[str, float]:
    """Compatibility diagnostic; event sourcing uses full JSON patches."""
    out: dict[str, float] = {}
    if isinstance(before, dict) and isinstance(after, dict):
        for key in sorted(set(before) | set(after)):
            path = f"{prefix}.{key}" if prefix else key
            if key in before and key in after:
                out.update(numeric_diff(before[key], after[key], path))
        return out
    if (
        isinstance(before, (int, float))
        and isinstance(after, (int, float))
        and not isinstance(before, bool)
        and not isinstance(after, bool)
    ):
        delta = float(after) - float(before)
        if abs(delta) > 1e-15:
            out[prefix] = delta
    return out


def iter_countries(state: dict) -> Iterable[tuple[str, dict]]:
    """Yield countries in lexical order; ordering is never a causal input."""
    countries = state.get("structural", {}).get("countries", {})
    for name in sorted(countries):
        yield name, countries[name]


def initialize_production_scales(
    structural: dict,
    *,
    capital_elasticity: float | None = None,
) -> None:
    """Calibrate the dimensional Cobb-Douglas scale once at bootstrap.

    HWS 3.1 accidentally recalibrated this scale every step, cancelling the
    capital channel. HWS stores it as an immutable scenario input.
    """
    for _, country in sorted(structural.get("countries", {}).items()):
        economy = country.setdefault("economy", {})
        gdp = max(1e-12, float(economy.get("real_gdp", 1.0)))
        capital = max(1e-12, float(economy.get("capital_stock", 2.5 * gdp)))
        alpha = float(
            capital_elasticity
            if capital_elasticity is not None
            else economy.get("capital_elasticity", 0.32)
        )
        tfp = max(1e-12, float(economy.get("tfp", 1.0)))
        demography = country.get("demography", {})
        working = float(
            demography.get("age_cohorts", {}).get(
                "15-64", 0.63 * float(demography.get("population", 1.0))
            )
        )
        participation = float(country.get("labor", {}).get("participation_rate", 0.72))
        unemployment = float(economy.get("unemployment", 0.08))
        human = float(country.get("education", {}).get("human_capital", 0.55))
        infrastructure = float(country.get("infrastructure", {}).get("effective_index", 0.55))
        effective_labor = max(
            1e-12,
            working
            * max(0.0, participation)
            * max(0.0, 1.0 - unemployment)
            * max(0.05, human)
            * max(0.05, 0.5 + 0.5 * infrastructure),
        )
        unscaled = tfp * capital**alpha * effective_labor ** (1.0 - alpha)
        economy.setdefault("production_scale", gdp / max(1e-12, unscaled))
        economy.setdefault("production_scale_origin", "bootstrap_calibration")


def make_hws32_state(
    canonical_anchor: dict,
    structural: dict,
    *,
    actors: dict | None = None,
    agency: dict | None = None,
    epistemic: dict | None = None,
    provenance: dict | None = None,
    realization_id: str = "UNASSIGNED",
) -> dict:
    if not isinstance(structural, dict):
        raise TypeError("structural must be an object")
    structural_copy = copy.deepcopy(structural)
    structural_copy.setdefault("countries", {})
    structural_copy.setdefault("world", {})
    world = structural_copy["world"]
    world.setdefault("multilateral_treaties", {})
    world.setdefault("treaty_obligations", [])
    world.setdefault("crises", {})
    world.setdefault("diplomatic_action_ledger", [])
    world.setdefault("force_action_ledger", [])
    initialize_production_scales(structural_copy)
    anchor_copy = copy.deepcopy(canonical_anchor)
    anchor_hash = canonical_json_hash(anchor_copy)
    state = {
        "schema_version": SCHEMA_VERSION,
        "model_version": MODEL_VERSION,
        "time": anchor_copy.get("freeze_point", "unknown"),
        "canonical_anchor": anchor_copy,
        "canonical_anchor_sha256": anchor_hash,
        "structural": structural_copy,
        "actors": copy.deepcopy(actors or {}),
        "agency": copy.deepcopy(agency or {}),
        "epistemic": copy.deepcopy(
            epistemic
            or {
                "parameter_draw": {},
                "parameter_registry_sha256": None,
                "model_forms": {},
                "model_form_registry_sha256": None,
                "output_confidence": {},
            }
        ),
        "runtime": {
            "month_index": 0,
            "realization_id": str(realization_id),
            "regimes": {},
            "resolution": {},
            "warnings": [],
            "event_sequence": 0,
            "last_event_hash": "GENESIS",
        },
        "provenance": copy.deepcopy(provenance or {}),
    }
    state["provenance"].setdefault("canonical_anchor_sha256", anchor_hash)
    return state


# Compatibility alias used by a small amount of 3.1 client code.
make_hws31_state = make_hws32_state
