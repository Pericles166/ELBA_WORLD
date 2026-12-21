from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from .audit import audit_report
from .bootstrap import bootstrap_from_anchor, load_json
from .canonical import select_joint_canonical
from .core import HWS32Core
from .ensemble import ReducedOrderEnsemble, detailed_state_to_rom_initial
from .federates import DEFAULT_FEDERATES
from .freezegate import evaluate_freeze_gate
from .migration import migrate_hws31_state, migrate_hws341_state
from .parameters import registry_document
from .identity import (
    build_execution_manifest,
    build_realization_manifest,
    build_scenario_manifest,
    lift_realization_manifest,
)
from .replay import replay_events
from .state import canonical_json_hash
from .version import MODEL_VERSION


def _write_json(path: str | Path, value) -> None:
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _state(args):
    anchor = load_json(args.anchor)
    scenario = load_json(args.scenario)
    return bootstrap_from_anchor(anchor, scenario, realization_id="UNASSIGNED")


def _identified_core(state: dict, *, months: int, seed: int, sample_index: int = 0):
    scenario = build_scenario_manifest(state, months=months)
    realization = build_realization_manifest(
        state,
        scenario,
        master_seed=seed,
        sample_index=sample_index,
    )
    execution = build_execution_manifest(
        realization,
        fidelity="DETAILED",
        federates=DEFAULT_FEDERATES,
    )
    lifted = lift_realization_manifest(state, realization)
    core = HWS32Core(
        lifted,
        master_seed=seed,
        realization_manifest=realization,
        execution_manifest=execution,
    )
    return core, scenario, realization, execution


def cmd_selftest(args):
    state = _state(args)
    core, scenario, realization, execution = _identified_core(
        state,
        months=args.months,
        seed=args.seed,
        sample_index=args.sample_index,
    )
    core.run(DEFAULT_FEDERATES, args.months)
    report = audit_report(core.state, core._anchor_hash)
    output = {
        "ok": report["passed"] and core.verify_full_replay(),
        "version": MODEL_VERSION,
        "months": args.months,
        "events": len(core.event_log),
        "event_replay_verified": core.verify_full_replay(),
        "audit": report,
        "trace_manifest": core.trace_manifest(),
        "scenario_id": scenario["scenario_id"],
        "realization_id": realization["realization_id"],
        "execution_id": execution["execution_id"],
        "rng_access_trace": core.rng_access_trace.to_document(),
    }
    print(json.dumps(output, ensure_ascii=False, indent=2))
    if not output["ok"]:
        raise SystemExit(1)


def cmd_run(args):
    state = _state(args)
    core, scenario, realization, execution = _identified_core(
        state,
        months=args.months,
        seed=args.seed,
        sample_index=args.sample_index,
    )
    core.run(DEFAULT_FEDERATES, args.months)
    output = {
        "schema": "HWS35-DETAILED-TRACE-BUNDLE-1",
        "scenario_manifest": scenario,
        "realization_manifest": realization,
        "execution_manifest": execution,
        "genesis_state": core.genesis_state,
        "state": core.state,
        "events": core.event_log,
        "contributions": core.contribution_log,
        "trace_manifest": core.trace_manifest(),
        "rng_access_trace": core.rng_access_trace.to_document(),
        "audit": audit_report(core.state, core._anchor_hash),
    }
    _write_json(args.output, output)
    print(args.output)


def cmd_replay(args):
    trace = load_json(args.trace)
    result = replay_events(trace["genesis_state"], trace["events"])
    passed = result.state == trace["state"]
    output = {
        "passed": passed,
        "event_count": result.event_count,
        "final_state_sha256": result.final_state_sha256,
        "final_event_sha256": result.final_event_sha256,
    }
    print(json.dumps(output, ensure_ascii=False, indent=2))
    if not passed:
        raise SystemExit(1)


def cmd_ensemble(args):
    state = _state(args)
    initial = detailed_state_to_rom_initial(state)
    ensemble = ReducedOrderEnsemble(
        list(initial),
        initial,
        args.samples,
        args.seed,
        scenario_sha256=state["provenance"]["scenario_sha256"],
        base_state=state,
    ).run(args.months)
    labels = ensemble.macrostate()
    selector = select_joint_canonical(
        ensemble.feature_matrix(),
        labels,
        n_clusters=args.clusters,
        seed=args.seed,
        feature_names=ensemble.feature_names(),
    )
    candidate = ensemble.rom_candidate(selector["sample_index"])
    values, counts = np.unique(labels, return_counts=True)
    output = {
        "schema": "HWS35-ROM-CAMPAIGN-1",
        "samples": args.samples,
        "months": args.months,
        "seed": args.seed,
        "scenario_sha256": state["provenance"]["scenario_sha256"],
        "macrostate_counts": {str(key): int(value) for key, value in zip(values, counts)},
        "selector": selector,
        "rom_candidate": candidate,
        "feature_names": ensemble.feature_names(),
        "summary": ensemble.summary(),
    }
    _write_json(args.output, output)
    print(args.output)


def cmd_verify_freeze(args):
    result = evaluate_freeze_gate(args.manifest, root=args.root)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if not result["passed"]:
        raise SystemExit(1)


def cmd_migrate31(args):
    migrated, report = migrate_hws31_state(load_json(args.state))
    _write_json(args.output, migrated)
    if args.report:
        _write_json(args.report, report)
    print(args.output)


def cmd_migrate341(args):
    migrated, report = migrate_hws341_state(load_json(args.state))
    _write_json(args.output, migrated)
    if args.report:
        _write_json(args.report, report)
    print(args.output)


def cmd_export_registry(args):
    _write_json(args.output, registry_document())
    print(args.output)


def main():
    parser = argparse.ArgumentParser(prog="hws32")
    sub = parser.add_subparsers(required=True)

    def scenario_arguments(command):
        command.add_argument("--anchor", required=True)
        command.add_argument("--scenario", required=True)

    command = sub.add_parser("selftest")
    scenario_arguments(command)
    command.add_argument("--months", type=int, default=24)
    command.add_argument("--seed", type=int, default=3200001)
    command.add_argument("--sample-index", type=int, default=0)
    command.set_defaults(func=cmd_selftest)

    command = sub.add_parser("run")
    scenario_arguments(command)
    command.add_argument("--months", type=int, required=True)
    command.add_argument("--seed", type=int, default=3200001)
    command.add_argument("--sample-index", type=int, default=0)
    command.add_argument("--output", required=True)
    command.set_defaults(func=cmd_run)

    command = sub.add_parser("replay")
    command.add_argument("--trace", required=True)
    command.set_defaults(func=cmd_replay)

    command = sub.add_parser("ensemble")
    scenario_arguments(command)
    command.add_argument("--samples", type=int, default=10_000)
    command.add_argument("--months", type=int, default=120)
    command.add_argument("--seed", type=int, default=3200001)
    command.add_argument("--clusters", type=int, default=20)
    command.add_argument("--output", required=True)
    command.set_defaults(func=cmd_ensemble)

    command = sub.add_parser("verify-freeze")
    command.add_argument("--manifest", required=True)
    command.add_argument("--root")
    command.set_defaults(func=cmd_verify_freeze)

    command = sub.add_parser("migrate31")
    command.add_argument("--state", required=True)
    command.add_argument("--output", required=True)
    command.add_argument("--report")
    command.set_defaults(func=cmd_migrate31)

    command = sub.add_parser("migrate341")
    command.add_argument("--state", required=True)
    command.add_argument("--output", required=True)
    command.add_argument("--report")
    command.set_defaults(func=cmd_migrate341)

    command = sub.add_parser("export-registry")
    command.add_argument("--output", required=True)
    command.set_defaults(func=cmd_export_registry)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
