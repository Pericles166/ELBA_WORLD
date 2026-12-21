from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path

def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--package-root", type=Path, required=True)
    p.add_argument("--checkpoint", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--months", type=int, default=1)
    args = p.parse_args()

    root = args.package_root.resolve()
    if args.months != 1:
        raise RuntimeError("v1 execution adapter permits exactly one month")
    if args.output.exists():
        raise RuntimeError("output target already exists; overwrite prohibited")

    tools = root / "tools" / "prelaunch"
    sys.path.insert(0, str(tools))
    import common

    launcher_path = tools / "launch_actual_realization.py"
    spec = importlib.util.spec_from_file_location("hwsctl_frozen_launcher_bridge", launcher_path)
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load frozen launcher bridge")
    launcher = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(launcher)

    launch = common.load_json(root / "launch" / "EUROPE1890_DAY1_LAUNCH_CONFIG.json")

    args.output.mkdir(parents=True, exist_ok=False)
    with common.extracted_baseline(root) as paths, common.imported_hws(paths):
        from hws32.checkpoint import read_checkpoint, write_checkpoint
        from hws32.core import HWS32Core, federate_descriptor

        federates = common.actual_federates()
        runtime_descriptors = [federate_descriptor(f) for f in federates]
        execution_manifest, bridge = launcher.build_runtime_compatible_execution_manifest(
            launch["hws_execution_manifest"], runtime_descriptors
        )
        checkpoint = read_checkpoint(args.checkpoint)
        core = HWS32Core(
            checkpoint["state"],
            master_seed=int(checkpoint["master_seed"]),
            existing_events=checkpoint["events"],
            genesis_state=checkpoint["genesis_state"],
            realization_manifest=launch["realization_manifest"],
            execution_manifest=execution_manifest,
        )
        core.contribution_log = checkpoint["contributions"]
        core.run(federates, 1)

        common.write_json(args.output / "EUROPE1890_DAY1_POST_BATCH_STATE.json", core.state)
        common.write_json(args.output / "EUROPE1890_DAY1_POST_BATCH_EVENTS.json", core.event_log)
        write_checkpoint(
            core.state,
            core.event_log,
            core.contribution_log,
            args.output / "EUROPE1890_DAY1_POST_BATCH_CHECKPOINT.json",
            master_seed=int(core.master_seed),
            genesis_state=core.genesis_state,
        )
        common.write_json(args.output / "HWSCTL_TRACE_MANIFEST.json", core.trace_manifest())
        common.write_json(args.output / "HWSCTL_RNG_ACCESS_TRACE.json", core.rng_access_trace.to_document())
        common.write_json(args.output / "HWSCTL_RUNTIME_BRIDGE_EVIDENCE.json", bridge)

    return 0

if __name__ == "__main__":
    raise SystemExit(main())
