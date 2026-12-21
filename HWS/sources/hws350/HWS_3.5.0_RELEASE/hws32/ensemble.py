from __future__ import annotations

"""Identity-preserving Reduced-Order Ensemble and Detailed lifting."""

import copy
from dataclasses import asdict, dataclass
from typing import Any

import numpy as np

from .parameters import PARAMETERS
from .integrity import partial_plan_coverage, validate_embedded_coverage
from .identity import (
    build_execution_manifest,
    build_realization_manifest,
    build_scenario_manifest,
    lift_realization_manifest,
    resolve_parameters,
    validate_execution_manifest,
    validate_realization_manifest,
)
from .processes import PROCESS_REGISTRY
from .rng import (
    CounterRNG,
    RNGAccessTrace,
    RandomGateway,
    compare_rng_access_traces,
    semantic_counter_scope,
    validate_rng_access_trace,
)
from .state import canonical_json_hash, initialize_production_scales
from .version import (
    MODEL_VERSION,
    PARTIAL_REALIZATION_PLAN_SCHEMA,
    REALIZATION_INTEGRITY_STATUS,
    ROM_CANDIDATE_SCHEMA,
)


def _clip(values, low=0.0, high=1.0):
    return np.clip(values, low, high)


@dataclass(frozen=True)
class RealizationPlan:
    schema: str
    model_version: str
    sample_index: int
    realization_id: str
    master_seed: int
    months: int
    scenario_sha256: str
    country_names: list[str]
    parameter_draw: dict[str, float]
    model_forms: dict[str, str]
    coverage: dict[str, Any]
    terminal_reference: dict[str, dict[str, float]]

    def to_dict(self) -> dict[str, Any]:
        document = asdict(self)
        document["plan_sha256"] = canonical_json_hash(document)
        return document


class ReducedOrderEnsemble:
    """Vector search model with a replayable realization identity.

    Parameter draws are sample-level (not marginal country draws), country
    identity is retained in the feature vector, and all shocks are addressed by
    ``master_seed/sample/month/country/channel``.
    """

    STATE_KEYS = (
        "population",
        "real_gdp",
        "capital_stock",
        "tfp",
        "human_capital",
        "infrastructure",
        "unemployment",
        "inflation",
        "money_growth",
        "debt_ratio",
        "financial_stress",
        "legitimacy",
        "state_capacity",
        "mass_grievance",
        "elite_competition",
        "mobilization",
        "threat",
        "health_stress",
        "food_stress",
    )

    def __init__(
        self,
        country_names,
        initial: dict[str, dict[str, float]],
        samples: int,
        seed: int = 0,
        *,
        scenario_sha256: str | None = None,
        base_state: dict | None = None,
    ):
        self.country_names = sorted(str(name) for name in country_names)
        self.n = len(self.country_names)
        self.samples = int(samples)
        self.seed = int(seed)
        if self.samples <= 0 or self.n <= 0:
            raise ValueError("samples and country_names must be non-empty")
        if set(self.country_names) != set(initial):
            raise ValueError("initial state must contain exactly country_names")
        self.initial = copy.deepcopy(initial)
        self.base_state = copy.deepcopy(base_state)
        if base_state is not None:
            expected_initial = detailed_state_to_rom_initial(base_state)
            if canonical_json_hash(expected_initial) != canonical_json_hash(self.initial):
                raise ValueError("ROM initial state does not match the complete base_state")
            expected_scenario_sha = base_state.get("provenance", {}).get("scenario_sha256")
            if scenario_sha256 is not None and expected_scenario_sha not in (None, scenario_sha256):
                raise ValueError("ROM scenario hash does not match the complete base_state")
        self.base_parameters = (
            resolve_parameters(base_state)
            if base_state is not None
            else {name: float(spec.default) for name, spec in PARAMETERS.items()}
        )
        self.scenario_sha256 = scenario_sha256 or canonical_json_hash(initial)
        self.counter = CounterRNG(seed)
        self.sample_ids = np.arange(self.samples, dtype=np.uint64)
        shape = (self.samples, self.n)

        def array(key: str, default: float) -> np.ndarray:
            row = np.asarray([float(initial[name].get(key, default)) for name in self.country_names])
            return np.tile(row, (self.samples, 1))

        self.x = {
            "population": array("population", 1_000_000.0),
            "real_gdp": array("real_gdp", 100.0),
            "capital_stock": array("capital_stock", 250.0),
            "tfp": np.tile(
                np.asarray(
                    [
                        float(initial[name].get("tfp", initial[name].get("tech_index", 1.0)))
                        for name in self.country_names
                    ]
                ),
                (self.samples, 1),
            ),
            "human_capital": array("human_capital", 0.55),
            "infrastructure": array("infrastructure", 0.55),
            "unemployment": array("unemployment", 0.08),
            "inflation": array("inflation", 0.025),
            "money_growth": array("money_growth", 0.045),
            "debt_ratio": array("debt_ratio", 0.45),
            "financial_stress": array("financial_stress", 0.10),
            "legitimacy": array("legitimacy", 0.65),
            "state_capacity": array("state_capacity", 0.65),
            "mass_grievance": array("mass_grievance", 0.25),
            "elite_competition": array("elite_competition", 0.25),
            "mobilization": array("mobilization", 0.15),
            "threat": array("threat", 0.25),
            "health_stress": array("health_stress", 0.0),
            "food_stress": array("food_stress", 0.10),
        }
        # One epistemic draw per world realization; broadcast across countries.
        def normal_param(name: str, relative_sd: float) -> np.ndarray:
            spec = PARAMETERS[name]
            z = self.counter.normal(self.sample_ids, f"parameter:{name}")
            values = self.base_parameters[name] * np.exp(relative_sd * z)
            return np.clip(values, spec.minimum, spec.maximum)[:, None]

        self.p = {
            "economy.output_adjustment": normal_param("economy.output_adjustment", 0.16),
            "economy.base_investment_rate": normal_param("economy.base_investment_rate", 0.14),
            "economy.tfp_base_growth": normal_param("economy.tfp_base_growth", 0.22),
            "finance.stress_persistence": normal_param("finance.stress_persistence", 0.06),
            "fiscal.revenue_feedback": normal_param("fiscal.revenue_feedback", 0.20),
            "actors.choice_temperature": normal_param("actors.choice_temperature", 0.18),
        }
        form_u = self.counter.uniform(self.sample_ids, "model_form:economy")
        self.economy_form = np.where(form_u < 1 / 3, 0, np.where(form_u < 2 / 3, 1, 2))[:, None]
        alpha = self.base_parameters["economy.capital_elasticity"]
        effective_labor = (
            0.63
            * self.x["population"]
            * 0.72
            * (1.0 - self.x["unemployment"])
            * self.x["human_capital"]
            * (0.5 + 0.5 * self.x["infrastructure"])
        )
        self.production_scale = self.x["real_gdp"] / np.maximum(
            1e-12,
            self.x["tfp"]
            * self.x["capital_stock"] ** alpha
            * np.maximum(1e-12, effective_labor) ** (1.0 - alpha),
        )
        self.month = 0

    def _shock(self, country: str, channel: str) -> np.ndarray:
        process_id = "economy.output" if channel == "output" else "finance.stress"
        spec = PROCESS_REGISTRY[process_id]
        address = {
            "process": process_id,
            "process_version": spec.version,
            "time": self.month,
            "entity": str(country),
            "counterparty": None,
            "event": "step",
            "channel": str(channel),
            "draw_index": 0,
        }
        return self.counter.normal(self.sample_ids, semantic_counter_scope(address))

    def step(self):
        self.month += 1
        x, p = self.x, self.p
        dt = 1.0 / 12.0
        alpha = self.base_parameters["economy.capital_elasticity"]
        investment = _clip(
            p["economy.base_investment_rate"]
            - self.base_parameters["economy.investment_stress_response"] * x["financial_stress"],
            0.01,
            0.55,
        )
        x["capital_stock"] = np.maximum(
            1e-9,
            x["capital_stock"]
            + dt
            * (
                investment * x["real_gdp"]
                - self.base_parameters["economy.depreciation_rate"] * x["capital_stock"]
            ),
        )
        x["tfp"] *= np.exp(p["economy.tfp_base_growth"] * dt)
        effective_labor = (
            0.63
            * x["population"]
            * 0.72
            * (1.0 - x["unemployment"])
            * x["human_capital"]
            * (0.5 + 0.5 * x["infrastructure"])
        )
        potential = self.production_scale * x["tfp"] * x["capital_stock"] ** alpha * np.maximum(
            1e-12, effective_labor
        ) ** (1.0 - alpha)
        demand_drag = (
            self.base_parameters["economy.demand_finance_drag"] * x["financial_stress"]
            + self.base_parameters["economy.demand_health_drag"] * x["health_stress"]
            + self.base_parameters["economy.demand_food_drag"] * x["food_stress"]
        )
        supply_target = potential * np.maximum(0.35, 1.0 - 0.45 * demand_drag)
        demand_target = np.minimum(potential * 1.05, x["real_gdp"] * np.maximum(0.60, 1.025 - demand_drag))
        hybrid_target = potential * np.clip(1.0 - demand_drag, 0.30, 1.10)
        target = np.where(self.economy_form == 0, hybrid_target, np.where(self.economy_form == 1, supply_target, demand_target))
        adjustment = p["economy.output_adjustment"] * np.where(
            self.economy_form == 0, 1.0, np.where(self.economy_form == 1, 0.80, 1.20)
        )
        shocks = np.column_stack(
            [
                self._shock(country, "output") * self.base_parameters["economy.output_shock_sd"]
                for country in self.country_names
            ]
        )
        old_gdp = x["real_gdp"].copy()
        x["real_gdp"] *= np.exp(
            adjustment * dt * np.log(np.maximum(1e-12, target) / x["real_gdp"]) + shocks
        )
        growth = np.power(np.maximum(1e-12, x["real_gdp"] / old_gdp), 12) - 1.0
        output_gap = np.clip(x["real_gdp"] / np.maximum(1e-12, potential) - 1.0, -0.95, 3.0)
        x["unemployment"] = _clip(
            x["unemployment"]
            - self.base_parameters["economy.okun_response"] * (growth - 0.01) * dt,
            0.005,
            0.65,
        )
        inflation_target = (
            self.base_parameters["economy.inflation_target"]
            + self.base_parameters["economy.phillips_response"] * output_gap
            + self.base_parameters["economy.money_inflation_response"]
            * (x["money_growth"] - self.base_parameters["finance.money_potential_growth"])
            + self.base_parameters["economy.food_inflation_response"] * x["food_stress"]
        )
        x["inflation"] = np.clip(
            self.base_parameters["economy.inflation_persistence"] * x["inflation"]
            + (1.0 - self.base_parameters["economy.inflation_persistence"]) * inflation_target,
            -0.30,
            2.0,
        )
        stress_shocks = np.column_stack(
            [
                self._shock(country, "stress") * self.base_parameters["finance.stress_shock_sd"]
                for country in self.country_names
            ]
        )
        stress_target = (
            self.base_parameters["finance.output_gap_response"] * np.maximum(0.0, -output_gap)
            + self.base_parameters["finance.debt_response"] * np.maximum(0.0, x["debt_ratio"] - 1.0)
        )
        x["financial_stress"] = _clip(
            p["finance.stress_persistence"] * x["financial_stress"]
            + (1.0 - p["finance.stress_persistence"]) * stress_target
            + stress_shocks
        )
        money_target = (
            self.base_parameters["economy.inflation_target"]
            + self.base_parameters["finance.money_potential_growth"]
            + self.base_parameters["finance.money_stress_response"] * x["financial_stress"]
        )
        x["money_growth"] = (
            self.base_parameters["finance.money_persistence"] * x["money_growth"]
            + (1.0 - self.base_parameters["finance.money_persistence"]) * money_target
        )
        debt_excess = np.maximum(
            0.0, x["debt_ratio"] - self.base_parameters["fiscal.debt_feedback_threshold"]
        )
        revenue = 0.18 + p["fiscal.revenue_feedback"] * debt_excess
        spending = 0.19 - self.base_parameters["fiscal.spending_feedback"] * debt_excess + 0.05 * np.maximum(0.0, -output_gap)
        primary = revenue - spending
        real_rate = self.base_parameters["finance.neutral_real_rate"]
        x["debt_ratio"] = np.maximum(
            0.0,
            (x["debt_ratio"] * (1.0 + real_rate * dt) - primary * dt)
            / np.maximum(0.2, 1.0 + growth * dt),
        )
        grievance_target = _clip(
            0.10 + 0.55 * x["unemployment"] + 0.20 * np.maximum(0.0, x["inflation"] - 0.05)
        )
        x["mass_grievance"] = _clip(0.91 * x["mass_grievance"] + 0.09 * grievance_target)
        x["elite_competition"] = _clip(
            0.96 * x["elite_competition"] + 0.04 * (0.12 + 0.20 * np.maximum(0.0, x["debt_ratio"] - 1.0))
        )
        x["legitimacy"] = _clip(
            x["legitimacy"]
            + (0.04 * growth - 0.04 * x["unemployment"] - 0.02 * x["mass_grievance"]) * dt
        )
        x["state_capacity"] = _clip(
            x["state_capacity"] + (0.002 - 0.012 * x["mass_grievance"] - 0.008 * x["financial_stress"]) * dt
        )
        target_mobilization = _clip(0.06 + 0.38 * x["threat"])
        x["mobilization"] = _clip(x["mobilization"] + 0.10 * (target_mobilization - x["mobilization"]))
        x["health_stress"] = _clip(0.94 * x["health_stress"])
        x["food_stress"] = _clip(0.95 * x["food_stress"])
        x["population"] = np.maximum(1.0, x["population"] * (1.0 + (0.010 - 0.008 * x["health_stress"]) * dt))
        return self

    def run(self, months: int):
        for _ in range(int(months)):
            self.step()
        return self

    def macrostate(self) -> np.ndarray:
        x = self.x
        crisis = (
            0.28 * x["mass_grievance"]
            + 0.22 * x["elite_competition"]
            + 0.20 * (1.0 - x["legitimacy"])
            + 0.15 * (1.0 - x["state_capacity"])
            + 0.15 * x["unemployment"]
        )
        security = (x["mobilization"] > 0.60) & (x["threat"] > 0.60)
        finance = x["financial_stress"] > 0.65
        politics = crisis > 0.66
        epidemic = x["health_stress"] > 0.65
        output = np.full(self.samples, "NORMAL", dtype=object)
        output[np.any(epidemic, axis=1)] = "EPIDEMIC"
        output[np.any(finance, axis=1)] = "FINANCIAL_CRISIS"
        output[np.any(politics, axis=1)] = "POLITICAL_CRISIS"
        output[np.any(security, axis=1)] = "SECURITY_CRISIS"
        return output

    def feature_names(self) -> list[str]:
        names: list[str] = []
        for country in self.country_names:
            for key in self.STATE_KEYS:
                names.append(f"country:{country}:{key}")
        return names

    def feature_matrix(self) -> np.ndarray:
        # Country-labelled columns preserve geopolitical identity.  Swapping A
        # and B therefore cannot yield the same canonical feature vector.
        columns = []
        for country_index, _ in enumerate(self.country_names):
            for key in self.STATE_KEYS:
                columns.append(self.x[key][:, country_index])
        return np.column_stack(columns)

    def sample_state(self, sample_index: int) -> dict[str, dict[str, float]]:
        index = int(sample_index)
        if not (0 <= index < self.samples):
            raise IndexError(index)
        return {
            country: {key: float(self.x[key][index, ci]) for key in self.STATE_KEYS}
            for ci, country in enumerate(self.country_names)
        }

    def realization_plan(self, sample_index: int) -> RealizationPlan:
        """Deprecated 3.2.1 partial-plan export; never realization-qualified."""
        index = int(sample_index)
        if not (0 <= index < self.samples):
            raise IndexError(index)
        form = int(self.economy_form[index, 0])
        forms = {0: "hybrid_stock_flow", 1: "supply_led", 2: "demand_constrained"}
        draw = {name: float(values[index, 0]) for name, values in self.p.items()}
        return RealizationPlan(
            schema=PARTIAL_REALIZATION_PLAN_SCHEMA,
            model_version=MODEL_VERSION,
            sample_index=index,
            realization_id=f"ROM-{index}",
            master_seed=self.seed,
            months=self.month,
            scenario_sha256=self.scenario_sha256,
            country_names=list(self.country_names),
            parameter_draw=draw,
            model_forms={"economy": forms[form]},
            coverage=partial_plan_coverage(draw, {"economy": forms[form]}),
            terminal_reference=self.sample_state(index),
        )

    def rom_candidate(self, sample_index: int) -> dict[str, Any]:
        """Export an actual ROM row with a complete HWS 3.4 realization identity."""

        index = int(sample_index)
        if not (0 <= index < self.samples):
            raise IndexError(index)
        if self.base_state is None:
            raise ValueError("HWS 3.4 ROM candidates require the complete base_state")
        form_index = int(self.economy_form[index, 0])
        forms = {0: "hybrid_stock_flow", 1: "supply_led", 2: "demand_constrained"}
        parameter_overrides = {
            name: float(values[index, 0]) for name, values in self.p.items()
        }
        scenario = build_scenario_manifest(self.base_state, months=self.month)
        manifest = build_realization_manifest(
            self.base_state,
            scenario,
            master_seed=self.seed,
            sample_index=index,
            parameter_overrides=parameter_overrides,
            model_form_overrides={"economy": forms[form_index]},
        )
        execution = build_execution_manifest(
            manifest,
            fidelity="ROM",
            federates=["REDUCED_ORDER_ENSEMBLE"],
            numerical_settings={
                "time_step": "1 month",
                "state_representation": "vectorized binary64",
                "sample_count": self.samples,
            },
        )
        rng_trace = build_rom_shared_access_trace(manifest)
        payload = {
            "schema": ROM_CANDIDATE_SCHEMA,
            "model_version": MODEL_VERSION,
            "sample_index": index,
            "scenario_id": scenario["scenario_id"],
            "realization_id": manifest["realization_id"],
            "execution_id": execution["execution_id"],
            "realization_manifest": manifest,
            "execution_manifest": execution,
            "rom_rng_access_trace": rng_trace,
            "terminal_reference": self.sample_state(index),
        }
        payload["candidate_sha256"] = canonical_json_hash(payload)
        return payload

    def summary(self) -> dict:
        return {
            key: {
                "mean": np.mean(values, axis=0).tolist(),
                "p10": np.quantile(values, 0.1, axis=0).tolist(),
                "p50": np.quantile(values, 0.5, axis=0).tolist(),
                "p90": np.quantile(values, 0.9, axis=0).tolist(),
            }
            for key, values in self.x.items()
        }


def build_rom_shared_access_trace(realization_manifest: dict) -> dict:
    validate_realization_manifest(realization_manifest)
    scenario = realization_manifest["scenario"]
    trace = RNGAccessTrace("ROM", realization_manifest["realization_id"])
    for month in range(1, int(scenario["months"]) + 1):
        economy = RandomGateway(realization_manifest, month, "ECONOMY", trace)
        finance = RandomGateway(realization_manifest, month, "FINANCE", trace)
        for country in scenario["country_names"]:
            economy.for_entity(country, "output").normal()
            finance.for_entity(country, "stress").normal()
    return trace.to_document()


def validate_rom_candidate(candidate: dict, base_state: dict | None = None) -> dict:
    expected_fields = {
        "schema",
        "model_version",
        "sample_index",
        "scenario_id",
        "realization_id",
        "execution_id",
        "realization_manifest",
        "execution_manifest",
        "rom_rng_access_trace",
        "terminal_reference",
        "candidate_sha256",
    }
    if not isinstance(candidate, dict) or set(candidate) != expected_fields:
        raise ValueError("ROM candidate field coverage mismatch")
    if candidate.get("schema") != ROM_CANDIDATE_SCHEMA:
        raise ValueError("unsupported ROM candidate schema")
    if candidate.get("model_version") != MODEL_VERSION:
        raise ValueError("ROM candidate model version mismatch")
    unsigned = {key: copy.deepcopy(value) for key, value in candidate.items() if key != "candidate_sha256"}
    if candidate.get("candidate_sha256") != canonical_json_hash(unsigned):
        raise ValueError("ROM candidate hash mismatch")
    manifest = candidate.get("realization_manifest", {})
    execution = candidate.get("execution_manifest", {})
    validate_realization_manifest(manifest)
    validate_execution_manifest(execution, manifest)
    if execution.get("fidelity") != "ROM":
        raise ValueError("ROM candidate execution fidelity mismatch")
    identities = {
        candidate.get("scenario_id"),
        manifest.get("scenario_id"),
    }
    if len(identities) != 1:
        raise ValueError("ROM candidate scenario identity mismatch")
    if candidate.get("realization_id") != manifest.get("realization_id"):
        raise ValueError("ROM candidate realization identity mismatch")
    if candidate.get("execution_id") != execution.get("execution_id"):
        raise ValueError("ROM candidate execution identity mismatch")
    if candidate.get("sample_index") != manifest["stochastic_root"]["sample_index"]:
        raise ValueError("ROM candidate sample/realization identity mismatch")
    trace = candidate.get("rom_rng_access_trace", {})
    validate_rng_access_trace(
        trace,
        realization_id=manifest["realization_id"],
        fidelity="ROM",
    )
    if trace != build_rom_shared_access_trace(manifest):
        raise ValueError("ROM RNG access trace is not the manifest-derived trace")
    if set(candidate.get("terminal_reference", {})) != set(manifest["scenario"]["country_names"]):
        raise ValueError("ROM candidate terminal country coverage mismatch")
    if base_state is not None:
        samples = execution.get("numerical_settings", {}).get("sample_count")
        if isinstance(samples, bool) or not isinstance(samples, int) or samples <= 0:
            raise ValueError("ROM candidate sample_count must be a positive integer")
        rebuilt = ReducedOrderEnsemble(
            manifest["scenario"]["country_names"],
            detailed_state_to_rom_initial(base_state),
            samples,
            seed=int(manifest["stochastic_root"]["master_seed"]),
            scenario_sha256=manifest["scenario"]["scenario_source_sha256"],
            base_state=base_state,
        ).run(int(manifest["scenario"]["months"]))
        expected = rebuilt.rom_candidate(int(candidate["sample_index"]))
        comparisons = {
            "realization manifest": (
                candidate["realization_manifest"], expected["realization_manifest"]
            ),
            "terminal ROM row": (
                candidate["terminal_reference"], expected["terminal_reference"]
            ),
            "ROM RNG trace": (
                candidate["rom_rng_access_trace"], expected["rom_rng_access_trace"]
            ),
        }
        mismatches = [name for name, (actual, expected_value) in comparisons.items() if actual != expected_value]
        if mismatches:
            raise ValueError(
                "ROM candidate is not the reproducible selected ensemble row: "
                + ", ".join(mismatches)
            )
    return {
        "passed": True,
        "candidate_sha256": candidate["candidate_sha256"],
        "realization_id": candidate["realization_id"],
        "execution_id": candidate["execution_id"],
    }


def lift_realization_plan(base_state: dict, plan: RealizationPlan | dict) -> dict:
    document = plan.to_dict() if isinstance(plan, RealizationPlan) else copy.deepcopy(plan)
    if document.get("schema") != PARTIAL_REALIZATION_PLAN_SCHEMA:
        raise ValueError("unsupported partial ROM plan schema")
    expected_hash = document.pop("plan_sha256", None)
    if expected_hash is not None and canonical_json_hash(document) != expected_hash:
        raise ValueError("partial ROM plan hash mismatch")
    coverage = validate_embedded_coverage(document)
    state = copy.deepcopy(base_state)
    if sorted(state["structural"]["countries"]) != sorted(document["country_names"]):
        raise ValueError("realization plan country set does not match Detailed state")
    if state.get("provenance", {}).get("scenario_sha256") not in (
        None,
        document.get("scenario_sha256"),
    ):
        raise ValueError("realization plan scenario hash mismatch")
    state["runtime"]["realization_id"] = document["realization_id"]
    state["runtime"]["realization_identity_scope"] = "PARTIAL_ROM_CANDIDATE"
    state["epistemic"].setdefault("parameter_draw", {}).update(
        copy.deepcopy(document["parameter_draw"])
    )
    state["epistemic"].setdefault("model_forms", {}).update(
        copy.deepcopy(document["model_forms"])
    )
    state["provenance"]["partial_rom_plan_sha256"] = canonical_json_hash(document)
    # This compatibility path intentionally remains outside the HWS 3.4
    # realization-integrity contract.  A six-parameter/one-form plan cannot
    # inherit the release-level qualification merely because it is executed by
    # the newer engine.
    state["provenance"]["realization_integrity_status"] = "NOT_QUALIFIED"
    state["provenance"]["realization_coverage"] = coverage
    state["provenance"]["rom_sample_index"] = int(document["sample_index"])
    # A changed production exponent requires one explicit lifting calibration,
    # never per-step recalibration.
    for country in state["structural"]["countries"].values():
        country["economy"].pop("production_scale", None)
    initialize_production_scales(state["structural"])
    return state


def detailed_state_to_rom_initial(state: dict) -> dict[str, dict[str, float]]:
    out: dict[str, dict[str, float]] = {}
    for name, country in sorted(state["structural"]["countries"].items()):
        out[name] = {
            "population": float(country["demography"]["population"]),
            "real_gdp": float(country["economy"]["real_gdp"]),
            "capital_stock": float(country["economy"]["capital_stock"]),
            "tfp": float(country["economy"]["tfp"]),
            "human_capital": float(country["education"]["human_capital"]),
            "infrastructure": float(country["infrastructure"]["effective_index"]),
            "unemployment": float(country["economy"]["unemployment"]),
            "inflation": float(country["economy"].get("inflation", 0.025)),
            "money_growth": float(country["finance"].get("money_growth", 0.045)),
            "debt_ratio": float(country["fiscal"]["debt_ratio"]),
            "financial_stress": float(country["finance"]["stress"]),
            "legitimacy": float(country["politics"]["legitimacy"]),
            "state_capacity": float(country["politics"]["state_capacity"]),
            "mass_grievance": float(country["politics"]["mass_grievance"]),
            "elite_competition": float(country["politics"]["elite_competition"]),
            "mobilization": float(country["military"]["mobilization"]),
            "threat": float(country["diplomacy"].get("threat_mean", 0.25)),
            "health_stress": float(country["health"].get("system_stress", 0.0)),
            "food_stress": float(country["agriculture"].get("food_stress", 0.0)),
        }
    return out


def compare_detailed_to_plan(
    detailed_state: dict,
    plan: RealizationPlan | dict,
    *,
    relative_tolerances: dict[str, float] | None = None,
) -> dict:
    document = plan.to_dict() if isinstance(plan, RealizationPlan) else plan
    tolerances = {
        "population": 0.08,
        "real_gdp": 0.25,
        "capital_stock": 0.20,
        "unemployment": 0.30,
        "debt_ratio": 0.35,
        "financial_stress": 0.50,
        "legitimacy": 0.25,
        "mobilization": 0.40,
    }
    tolerances.update(relative_tolerances or {})
    path_map = {
        "population": ("demography", "population"),
        "real_gdp": ("economy", "real_gdp"),
        "capital_stock": ("economy", "capital_stock"),
        "unemployment": ("economy", "unemployment"),
        "debt_ratio": ("fiscal", "debt_ratio"),
        "financial_stress": ("finance", "stress"),
        "legitimacy": ("politics", "legitimacy"),
        "mobilization": ("military", "mobilization"),
    }
    records = []
    passed = True
    for country, reference in document["terminal_reference"].items():
        current = detailed_state["structural"]["countries"][country]
        for key, tolerance in tolerances.items():
            domain, field = path_map[key]
            actual = float(current[domain][field])
            expected = float(reference[key])
            relative_error = abs(actual - expected) / max(1e-9, abs(expected), abs(actual))
            ok = relative_error <= tolerance
            passed &= ok
            records.append(
                {
                    "country": country,
                    "variable": key,
                    "expected_rom": expected,
                    "actual_detailed": actual,
                    "relative_error": relative_error,
                    "tolerance": tolerance,
                    "passed": ok,
                }
            )
    return {
        "schema": "HWS32-ROM-DETAILED-CONSISTENCY-1",
        "passed": bool(passed),
        "plan_sha256": document.get("plan_sha256") or canonical_json_hash(document),
        "comparisons": records,
    }


def replay_realization_plan(
    base_state: dict,
    plan: RealizationPlan | dict,
    federates,
    *,
    relative_tolerances: dict[str, float] | None = None,
):
    """Execute a partial ROM candidate through Detailed for non-Canonical comparison."""
    from .core import HWS32Core

    document = plan.to_dict() if isinstance(plan, RealizationPlan) else copy.deepcopy(plan)
    lifted = lift_realization_plan(base_state, document)
    core = HWS32Core(lifted, master_seed=int(document["master_seed"]))
    core.run(list(federates), int(document["months"]), context={"realization_plan": document})
    report = compare_detailed_to_plan(
        core.state, document, relative_tolerances=relative_tolerances
    )
    report.update(
        {
            "detailed_trace_manifest": core.trace_manifest(),
            "candidate_id_preserved":
                core.state["runtime"]["realization_id"] == document["realization_id"],
            "planned_parameter_values_preserved": all(
                core.state["epistemic"]["parameter_draw"].get(key) == value
                for key, value in document["parameter_draw"].items()
            ),
            "planned_model_forms_preserved": all(
                core.state["epistemic"]["model_forms"].get(key) == value
                for key, value in document["model_forms"].items()
            ),
            "coverage": partial_plan_coverage(
                document["parameter_draw"], document["model_forms"]
            ),
            "realization_integrity_status": "NOT_QUALIFIED",
        }
    )
    report["trajectory_comparison_passed"] = bool(report.pop("passed"))
    report["noncanonical_execution_complete"] = bool(
        report["trajectory_comparison_passed"]
        and report["candidate_id_preserved"]
        and report["planned_parameter_values_preserved"]
        and report["planned_model_forms_preserved"]
        and report["detailed_trace_manifest"]["replay_verified"]
    )
    # This key remains the conventional qualification result.  It is computed
    # from the explicit interlock, never copied from a caller-supplied claim.
    report["passed"] = False
    return core, report


def replay_rom_candidate(
    base_state: dict,
    candidate: dict,
    federates,
    *,
    relative_tolerances: dict[str, float] | None = None,
):
    """Lift a complete realization and verify ROM/Detailed stochastic coupling."""

    from .core import HWS32Core

    validate_rom_candidate(candidate, base_state=base_state)
    manifest = copy.deepcopy(candidate["realization_manifest"])
    federate_list = list(federates)
    lifted = lift_realization_manifest(base_state, manifest)
    execution = build_execution_manifest(
        manifest,
        fidelity="DETAILED",
        federates=federate_list,
    )
    core = HWS32Core(
        lifted,
        master_seed=int(manifest["stochastic_root"]["master_seed"]),
        realization_manifest=manifest,
        execution_manifest=execution,
    )
    core.run(federate_list, int(manifest["scenario"]["months"]))
    reference_document = {
        "terminal_reference": candidate["terminal_reference"],
        "candidate_sha256": candidate["candidate_sha256"],
    }
    trajectory = compare_detailed_to_plan(
        core.state,
        reference_document,
        relative_tolerances=relative_tolerances,
    )
    detailed_rng_trace = core.rng_access_trace.to_document()
    coupling = compare_rng_access_traces(
        candidate["rom_rng_access_trace"], detailed_rng_trace
    )
    trace = core.trace_manifest()
    report = {
        "schema": "HWS35-ROM-DETAILED-INTEGRITY-1",
        "realization_integrity_status": REALIZATION_INTEGRITY_STATUS,
        "same_scenario_id": manifest["scenario_id"] == candidate["scenario_id"],
        "same_realization_id": (
            core.state["runtime"]["realization_id"]
            == manifest["realization_id"]
            == candidate["realization_id"]
        ),
        "same_parameter_values": core.state["epistemic"]["parameter_draw"] == manifest["parameters"],
        "same_model_forms": core.state["epistemic"]["model_forms"] == manifest["model_forms"],
        "execution_ids_distinct": execution["execution_id"] != candidate["execution_id"],
        "trajectory_comparison": trajectory,
        "rng_coupling": coupling,
        "rom_rng_access_trace": candidate["rom_rng_access_trace"],
        "detailed_rng_access_trace": detailed_rng_trace,
        "execution_manifest": execution,
        "detailed_trace_manifest": trace,
    }
    report["identity_passed"] = bool(
        report["same_scenario_id"]
        and report["same_realization_id"]
        and report["same_parameter_values"]
        and report["same_model_forms"]
        and report["execution_ids_distinct"]
        and coupling["passed"]
        and trace["replay_verified"]
    )
    report["trajectory_comparison_passed"] = bool(trajectory["passed"])
    report["passed"] = bool(
        report["identity_passed"] and report["trajectory_comparison_passed"]
    )
    report["report_sha256"] = canonical_json_hash(report)
    return core, report
