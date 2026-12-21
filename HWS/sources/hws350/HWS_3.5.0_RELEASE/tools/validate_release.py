from __future__ import annotations

"""Reproduce the HWS 3.5.0 Core candidate qualification evidence."""

import argparse
import json
import os
import platform
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import scipy
import sklearn
from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from hws32.adapters import adapter_registry_document
from hws32.agency import action_contract_registry_document, procedure_registry_document
from hws32.audit import audit_report
from hws32.bootstrap import bootstrap_from_anchor, load_json
from hws32.canonical import select_joint_canonical
from hws32.core import HWS32Core
from hws32.ensemble import (
    ReducedOrderEnsemble,
    detailed_state_to_rom_initial,
    replay_rom_candidate,
)
from hws32.federates import DEFAULT_FEDERATES
from hws32.federates.economy import EconomyFederate
from hws32.federates.finance import FinanceFederate
from hws32.federates.fiscal import FiscalFederate
from hws32.identity import (
    build_execution_manifest,
    build_realization_manifest,
    build_scenario_manifest,
    lift_realization_manifest,
)
from hws32.model_forms import model_form_registry_document
from hws32.multilateral import treaty_clause_registry_document
from hws32.parameters import registry_document
from hws32.processes import process_registry_document
from hws32.rng import validate_rng_access_trace
from hws32.version import (
    CANONICAL_FREEZE_POLICY,
    MODEL_VERSION,
    RELEASE_CANONICAL_ACCREDITATION,
)


def _write(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _full_test_run() -> tuple[dict, dict]:
    with tempfile.TemporaryDirectory(prefix="hws350-validation-") as temp_name:
        capture = Path(temp_name) / "long_run.json"
        environment = dict(os.environ)
        environment["PYTHONPATH"] = str(ROOT)
        environment["PYTHONDONTWRITEBYTECODE"] = "1"
        environment["HWS32_VALIDATION_CAPTURE"] = str(capture)
        process = subprocess.run(
            [
                sys.executable,
                "-m",
                "pytest",
                "-q",
                "-p",
                "no:cacheprovider",
                "--disable-warnings",
            ],
            cwd=ROOT,
            env=environment,
            capture_output=True,
            text=True,
            check=False,
        )
        if process.returncode != 0:
            print(process.stdout)
            print(process.stderr, file=sys.stderr)
            raise SystemExit(process.returncode)
        matches = re.findall(r"(\d+) passed", process.stdout)
        passed = int(matches[-1]) if matches else 0
        evidence = {
            "schema": "HWS350-TEST-EVIDENCE-1",
            "command": "python -m pytest -q -p no:cacheprovider --disable-warnings",
            "selection": "COMPLETE_TEST_SUITE",
            "returncode": process.returncode,
            "passed": passed,
            "failed": 0,
            "deselected": 0,
            "complete": process.returncode == 0 and passed > 0,
        }
        if not capture.is_file():
            raise SystemExit("full suite did not produce 360-month validation capture")
        long_run = load_json(capture)
    long_run = {
        "schema": "HWS350-LONG-RUN-EVIDENCE-1",
        "version": MODEL_VERSION,
        **long_run,
    }
    return evidence, long_run


def _identified_smoke(base_state: dict) -> dict:
    scenario = build_scenario_manifest(base_state, months=24)
    realization = build_realization_manifest(
        base_state,
        scenario,
        master_seed=3_500_001,
        sample_index=0,
    )
    execution = build_execution_manifest(
        realization,
        fidelity="DETAILED",
        federates=DEFAULT_FEDERATES,
    )
    lifted = lift_realization_manifest(base_state, realization)
    core = HWS32Core(
        lifted,
        master_seed=3_500_001,
        realization_manifest=realization,
        execution_manifest=execution,
    )
    core.run(DEFAULT_FEDERATES, 24)
    rng_document = core.rng_access_trace.to_document()
    rng_validation = validate_rng_access_trace(
        rng_document,
        realization_id=realization["realization_id"],
        fidelity="DETAILED",
    )
    return {
        "schema": "HWS350-IDENTIFIED-DETAILED-EVIDENCE-1",
        "version": MODEL_VERSION,
        "months": 24,
        "scenario_id": scenario["scenario_id"],
        "realization_id": realization["realization_id"],
        "execution_id": execution["execution_id"],
        "coverage": realization["coverage"],
        "audit": audit_report(core.state, core._anchor_hash),
        "trace_manifest": core.trace_manifest(),
        "rng_access_count": rng_validation["access_count"],
        "rng_access_trace_sha256": rng_validation["trace_sha256"],
        "observed_processes": sorted(
            {access["address"]["process"] for access in rng_document["accesses"]}
        ),
        "semantic_event_count": sum(
            len(event.get("semantic_events", [])) for event in core.event_log
        ),
    }


def _rom_evidence(base_state: dict, samples: int) -> tuple[dict, dict]:
    initial = detailed_state_to_rom_initial(base_state)
    ensemble = ReducedOrderEnsemble(
        initial,
        initial,
        samples,
        seed=3_500_001,
        scenario_sha256=base_state["provenance"]["scenario_sha256"],
        base_state=base_state,
    ).run(120)
    labels = ensemble.macrostate()
    selector = select_joint_canonical(
        ensemble.feature_matrix(),
        labels,
        n_clusters=20,
        seed=3_500_001,
        feature_names=ensemble.feature_names(),
    )
    candidate = ensemble.rom_candidate(selector["sample_index"])
    coupled_core, coupled = replay_rom_candidate(
        base_state,
        candidate,
        [EconomyFederate(), FinanceFederate(), FiscalFederate()],
    )
    comparisons = coupled["trajectory_comparison"]["comparisons"]
    failed = [item for item in comparisons if not item["passed"]]
    values, counts = np.unique(labels, return_counts=True)
    benchmark = {
        "schema": "HWS350-ROM-BENCHMARK-EVIDENCE-1",
        "version": MODEL_VERSION,
        "samples": samples,
        "months": 120,
        "finite": all(np.isfinite(item).all() for item in ensemble.x.values()),
        "macrostate_counts": {
            str(label): int(count) for label, count in zip(values, counts)
        },
        "selector": selector,
        "candidate_sha256": candidate["candidate_sha256"],
        "realization_id": candidate["realization_id"],
        "coverage": candidate["realization_manifest"]["coverage"],
        "rom_rng_access_count": len(candidate["rom_rng_access_trace"]["accesses"]),
    }
    coupled_summary = {
        "schema": "HWS350-ROM-DETAILED-EVIDENCE-1",
        "identity_passed": coupled["identity_passed"],
        "trajectory_accuracy_status": "NOT_QUALIFIED",
        "trajectory_comparison_passed": coupled["trajectory_comparison_passed"],
        "trajectory_comparison_count": len(comparisons),
        "trajectory_failed_count": len(failed),
        "trajectory_max_relative_error": max(
            (item["relative_error"] for item in comparisons), default=0.0
        ),
        "same_scenario_id": coupled["same_scenario_id"],
        "same_realization_id": coupled["same_realization_id"],
        "same_parameter_values": coupled["same_parameter_values"],
        "same_model_forms": coupled["same_model_forms"],
        "execution_ids_distinct": coupled["execution_ids_distinct"],
        "rng_coupling": coupled["rng_coupling"],
        "detailed_trace_manifest": coupled_core.trace_manifest(),
    }
    return benchmark, coupled_summary


def _rom_stress(base_state: dict) -> dict:
    initial = detailed_state_to_rom_initial(base_state)
    ensemble = ReducedOrderEnsemble(initial, initial, 400, seed=88).run(1200)
    finite = all(np.isfinite(value).all() for value in ensemble.x.values())
    bounds = {
        "max_debt_ratio": float(ensemble.x["debt_ratio"].max()),
        "max_abs_inflation": float(np.abs(ensemble.x["inflation"]).max()),
        "min_population": float(ensemble.x["population"].min()),
    }
    passed = bool(
        finite
        and bounds["max_debt_ratio"] < 8.0
        and bounds["max_abs_inflation"] < 2.0
        and bounds["min_population"] > 0.0
    )
    return {
        "schema": "HWS350-ROM-STRESS-EVIDENCE-1",
        "version": MODEL_VERSION,
        "samples": 400,
        "months": 1200,
        "finite": finite,
        "bounds": bounds,
        "passed": passed,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "provenance" / "RELEASE_VALIDATION_3.5.0.json",
    )
    parser.add_argument("--rom-samples", type=int, default=2_000)
    args = parser.parse_args()

    tests, long_run = _full_test_run()
    anchor = load_json(ROOT / "examples" / "SYNTHETIC_1890_ANCHOR_NONCANONICAL.json")
    scenario_source = load_json(
        ROOT / "examples" / "SYNTHETIC_1890_SCENARIO_NONCANONICAL.json"
    )
    base_state = bootstrap_from_anchor(anchor, scenario_source, realization_id="UNASSIGNED")
    identified = _identified_smoke(base_state)
    rom, coupled = _rom_evidence(base_state, args.rom_samples)
    stress = _rom_stress(base_state)

    exported = {
        "parameter": load_json(ROOT / "config" / "HWS32_PARAMETER_REGISTRY.json"),
        "model_form": load_json(ROOT / "config" / "HWS32_MODEL_FORM_REGISTRY.json"),
        "stochastic_process": load_json(
            ROOT / "config" / "HWS34_STOCHASTIC_PROCESS_REGISTRY.json"
        ),
        "procedure": load_json(ROOT / "config" / "HWS35_PROCEDURE_REGISTRY.json"),
        "action_contract": load_json(
            ROOT / "config" / "HWS35_ACTION_CONTRACT_REGISTRY.json"
        ),
        "treaty_clause": load_json(ROOT / "config" / "HWS34_TREATY_CLAUSE_REGISTRY.json"),
        "adapter": load_json(ROOT / "config" / "HWS34_ADAPTER_REGISTRY.json"),
    }
    generated = {
        "parameter": registry_document(),
        "model_form": model_form_registry_document(),
        "stochastic_process": process_registry_document(),
        "procedure": procedure_registry_document(),
        "action_contract": action_contract_registry_document(),
        "treaty_clause": treaty_clause_registry_document(),
        "adapter": adapter_registry_document(),
    }
    registry_checks = {name: exported[name] == generated[name] for name in exported}

    schema_checks = {}
    for path in sorted((ROOT / "schemas").glob("hws35_*.schema.json")):
        try:
            Draft202012Validator.check_schema(load_json(path))
            schema_checks[path.name] = True
        except Exception as exc:
            schema_checks[path.name] = str(exc)

    audit = load_json(ROOT / "provenance" / "AUDIT_3.5.0.json")
    mutation = load_json(ROOT / "provenance" / "MUTATION_REVIEW_3.5.0.json")
    default_names = [federate.name for federate in DEFAULT_FEDERATES]
    institution_pipeline = all(
        name in default_names
        for name in (
            "INSTITUTION_PROPOSAL",
            "INSTITUTION_PROCEDURE",
            "AUTHORIZED_ACTION_EXECUTION",
            "MULTILATERAL_DIPLOMACY",
            "MULTILATERAL_CONFLICT",
        )
    ) and all(
        name not in default_names for name in ("ACTION_RESOLUTION", "DIPLOMACY", "CONFLICT")
    )

    passed = bool(
        tests["complete"]
        and long_run.get("months") == 360
        and long_run.get("audit", {}).get("passed") is True
        and long_run.get("trace_manifest", {}).get("replay_verified") is True
        and identified["audit"]["passed"]
        and identified["trace_manifest"]["replay_verified"]
        and identified["coverage"]["complete"]
        and rom["finite"]
        and rom["coverage"]["complete"]
        and coupled["identity_passed"]
        and coupled["rng_coupling"]["passed"]
        and stress["passed"]
        and all(registry_checks.values())
        and len(schema_checks) >= 10
        and all(value is True for value in schema_checks.values())
        and institution_pipeline
        and audit.get("passed") is True
        and mutation.get("passed") is True
        and RELEASE_CANONICAL_ACCREDITATION
        == "TECHNICALLY_QUALIFIED_CANDIDATE_PENDING_GOVERNANCE"
        and CANONICAL_FREEZE_POLICY == "DISABLED_PENDING_EUROPE_1890_CAPABILITY_PACK"
    )
    report = {
        "schema": "HWS350-RELEASE-VALIDATION-1",
        "version": MODEL_VERSION,
        "generated_on": "2026-08-13",
        "candidate_status": "TECHNICALLY_QUALIFIED_CANDIDATE / PENDING_GOVERNANCE_ACCEPTANCE",
        "authoritative_predecessor": "HWS 3.4.1 = FROZEN AUTHORITATIVE CORE",
        "canonical_accreditation": RELEASE_CANONICAL_ACCREDITATION,
        "canonical_freeze_policy": CANONICAL_FREEZE_POLICY,
        "passed": passed,
        "environment": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "scipy": scipy.__version__,
            "scikit_learn": sklearn.__version__,
        },
        "tests": tests,
        "detailed_360_month": long_run,
        "identified_detailed_24_month": identified,
        "rom_benchmark": rom,
        "rom_detailed_realization_integrity": coupled,
        "rom_stress_100_year": stress,
        "registry_checks": registry_checks,
        "registry_sha256": {
            name: document["registry_sha256"] for name, document in exported.items()
        },
        "schema_checks": schema_checks,
        "institution_pipeline_passed": institution_pipeline,
        "independent_audit": {
            "passed": audit.get("passed"),
            "check_count": audit.get("check_count"),
            "failed_checks": audit.get("failed_checks"),
        },
        "mutation_review": {
            "passed": mutation.get("passed"),
            "mutation_count": mutation.get("mutation_count"),
            "killed_count": mutation.get("killed_count"),
            "survived_count": mutation.get("survived_count"),
        },
        "qualification_scope": (
            "Generic backward-compatible HWS 3.5.0 Core candidate: explicit compound "
            "institutional procedures, affected-member consent, exact deadlines, temporary "
            "authorization lifecycle, event replay, checkpoint restore, and HWS 3.4.1 state migration."
        ),
        "explicit_exclusions": [
            "governance acceptance",
            "Europe-1890 pack qualification",
            "EP-7 acceptance",
            "1891+ work",
            "Canonical Freeze",
            "ROM trajectory accuracy",
            "new historical content",
        ],
    }

    evidence_dir = ROOT / "provenance"
    _write(evidence_dir / "TEST_RESULTS_3.5.0.json", tests)
    _write(evidence_dir / "LONG_RUN_360_VALIDATION_3.5.0.json", long_run)
    _write(evidence_dir / "IDENTIFIED_24_VALIDATION_3.5.0.json", identified)
    _write(evidence_dir / "ROM_STRESS_3.5.0.json", stress)
    _write(args.output, report)
    print(
        json.dumps(
            {
                "passed": passed,
                "test_count": tests["passed"],
                "long_run_months": long_run.get("months"),
                "rom_stress_months": stress["months"],
                "audit_checks": audit.get("check_count"),
            },
            indent=2,
        )
    )
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
