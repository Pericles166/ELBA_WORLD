# ELBA WORLD Simulation Runtime Status Report

- **Mission:** SR-7 Full Historical World Initialization
- **Status:** SR-0 through SR-6 unchanged; SR-7 nonofficial candidate complete
- **Verification date:** 2026-09-09
- **Writable workspace:** `D:\ELBA_WORLD\SIMULATION_RUNTIME_2026_09`
- **Frozen baseline:** `D:\ELBA_WORLD\ENGINEERING_TRANSITION_2026_08\ROUND_2_WORKSPACE`

## SR-7 additive status

SR-7 adds a deterministic conversion boundary from the verified HWS 3.5
Day-0 realization and qualified registries to
`ELBA-SR7-WORLD-STATE-1`. The implementation authenticates complete archive
inventories and allowlisted source hashes, reconciles 873 layer-qualified
source nodes without fuzzy merging or silent dropping, preserves unknown
semantics, and emits a content-addressed nonofficial 1891-01-01 package.
In this report, provenance closure means that every emitted pointer resolves
against the exact audited conversion inputs and every deferred subtree is
hash-bound; it does not claim complete transitive historical citations.

The package represents 64/64 structural countries, 233/233 runtime actors,
68/68 ontology actors, 248/248 identity records, and 262 deliberately
layer-separated institution records. Its compatibility projection admits 64
exact government actors to the existing runtime; 169 actors and all
institutions remain explicit but non-executable. It maps 43,087 source leaves
and accounts for 520,437 additional leaves through pointer-bound canonical
subtree hashes.

| SR-7 identity | Digest |
|---|---|
| World state | `63cb5488d99c5a1704d88a8692dcb96ef5e274b137a834eeadfa0cca87baabd2` |
| Entity reconciliation | `20bc50afb679a140373170c7ce51e8d8b44feafeaaf1f7d688a78b8bce607380` |
| Runtime projection | `9994dc7752ccd5260014701df96e72c24f09dcad44bc3ad22665d7396bdf472c` |
| Initialization root | `d4bf8f54621188b9f7b4460a6af39ea1f29470b61ce640b5818442b2994cda70` |
| Full-world package | `ca7da5a2ec5bb4a2ecd18b9ac35274aacdd4f8cc4ca59a4c7dc06b1223ae2403` |
| Scenario | `5b83338fd40c25b55083803f6b7cd0a3da7462e4bc32f87b3d785d063cd88034` |

The full verification suite reports `142 passed in 34.29s`. It includes
byte-for-byte repeated conversion, protected-source before/after hashes,
authority and content-tamper rejection, fixed SR-0/SR-1/SR-6 identities, the
SR-7 CLI, and a one-tick SR-7 run that commits WorldTrace and an Observation
Package. No test or runtime operation grants Actual, Canon, publication, or
official-simulation authority.

## Historical SR-0 bootstrap snapshot (retained for provenance)

The remainder of this document records the original SR-0 handoff as a
historical snapshot. Its old version numbers, test totals, command count,
artifact hashes, and “next step” are not the current SR-7 status; the additive
SR-7 section above supersedes them operationally.

SR-0 now provides an installable `elba` terminal application that starts a
simulation, advances historical time, reports operator progress, commits and
restores checkpoints, benchmarks a requested period, and emits a content-bound
result for a future historical-interpretation pipeline.

All five mission success conditions were demonstrated:

1. The runtime application exists and installs from a local wheel.
2. The installed terminal command starts successfully.
3. A smoke run advanced from tick 0 to tick 1.
4. The terminal displayed date, tick, percentage, elapsed time, ETA, phase,
   event count, and warnings.
5. Checkpoints were created and an installed three-tick run resumed from a
   safe pause after tick 1 to completion at tick 3.

The runtime is explicitly **nonofficial**. Its bundled scenario is synthetic
diagnostic input, not calibrated historical data or historical truth.

## Created files

### Project and operator documentation

- `.gitignore`
- `pyproject.toml`
- `README.md`
- `SIMULATION_RUNTIME_DISCOVERY_REPORT.md`
- `SIMULATION_RUNTIME_STATUS_REPORT.md`

### Runtime package

- `src/elba_simulation_runtime/__init__.py`
- `src/elba_simulation_runtime/__main__.py`
- `src/elba_simulation_runtime/baseline.py`
- `src/elba_simulation_runtime/benchmark.py`
- `src/elba_simulation_runtime/calendar.py`
- `src/elba_simulation_runtime/checkpoint.py`
- `src/elba_simulation_runtime/cli.py`
- `src/elba_simulation_runtime/engine.py`
- `src/elba_simulation_runtime/progress.py`
- `src/elba_simulation_runtime/result.py`
- `src/elba_simulation_runtime/scenario.py`
- `src/elba_simulation_runtime/session.py`
- `src/elba_simulation_runtime/state.py`
- `src/elba_simulation_runtime/resources/scenarios/sr0-1891.json`

### Verification suite

- `tests/conftest.py`
- `tests/test_calendar_scenario_result.py`
- `tests/test_checkpoint_recovery.py`
- `tests/test_cli_benchmark.py`
- `tests/test_hardening_invariants.py`
- `tests/test_runtime_hardening.py`
- `tests/test_runtime_integration.py`

Mutable run data is created only under ignored `runtime/runs/<run-id>/`
directories. Build products and the local virtual environment are also ignored.

## Installation and commands

Python 3.13 or later is required. From this repository:

```powershell
python -m venv .venv
python -m pip wheel --no-build-isolation --no-deps --wheel-dir dist .
.\.venv\Scripts\python.exe -m pip install --no-deps .\dist\elba_simulation_runtime-0.1.0-py3-none-any.whl
```

Start a simulation:

```powershell
.\.venv\Scripts\elba.exe simulate --start-date 1891-01-01 --end-date 1891-12-31 --scenario sr0-1891 --resolution monthly --run-id 1891-smoke
```

Operate a run from another terminal:

```powershell
.\.venv\Scripts\elba.exe pause --run-id 1891-smoke
.\.venv\Scripts\elba.exe status --run-id 1891-smoke
.\.venv\Scripts\elba.exe resume --run-id 1891-smoke
```

Run the requested timing estimate:

```powershell
.\.venv\Scripts\elba.exe benchmark --start-date 1891-01-01 --end-date 1914-12-31 --resolution monthly
```

Supported resolutions are `daily`, `weekly`, `monthly`, and `annual`. Scenario
defaults are used when dates, resolution, or seed are omitted. Add `--json` to
`status` or `benchmark` for machine-readable output.

## Current capability

- A deterministic historical clock plans and executes finite date windows.
- The adapter composes the frozen V3 scheduler, transaction engine, actor
  decision model, causal event type, historical instant, and semantic RNG.
- Imported baseline modules are checked against the pinned revision and source
  hashes before execution; bytecode is not written into the frozen workspace.
- Progress and lifecycle state are persisted atomically for operator inspection.
- Per-run operating-system locks prevent concurrent mutation of one session.
- Safe-boundary pause and `Ctrl+C` handling commit a complete checkpoint before
  exit. Resume reconstructs the runtime rather than reusing process memory.
- Checkpoints preserve the current date and tick, deterministic random state and
  replay trace, actor state, world state, event frontier, and lineage. Content
  hashes, parent compare-and-swap, journal frontiers, and recovery rules are
  verified before continuation.
- Completed runs produce an immutable, self-hashed `SimulationResult` containing
  baseline, configuration, state, checkpoint, event, and RNG bindings.
- `HistoricalInterpretationHandoff` is the future one-way interface. It exposes
  only content-bound references and marks world-trace, source, and observation
  artifacts `NOT_MATERIALIZED`; raw simulated truth is not connected to EHS.

Not included in SR-0: a GUI, calibrated historical inputs, full-world narrative
generation, publication authority, or a live EHS/historiography-agent adapter.

## Verification evidence

| Check | Result |
|---|---|
| Source verification | `48 passed in 3.73s` |
| Installed entry point | `elba --version` returned `0.1.0`; help listed all five commands |
| Installed tick smoke | `final-installed-smoke-v2` completed tick `1/1`, event `1`, with checkpoint `cp-00000001-0001` |
| Installed pause/resume | `final-installed-resume-v2` paused safely at tick `1/3`, then resumed to `COMPLETED` at tick `3/3` |
| Built wheel | SHA-256 `65dad5ee090a66dedd2a83eccf862ae0301b2e29873e658f1e845b2b6aad045b` |
| Frozen baseline | HEAD remained `ebc08c17dcf4f94f445909148367f34edd586de2`; tracked status was clean |

Tests cover date planning, result contracts, determinism, local run identity,
baseline-source tamper detection, deep state immutability, process locking,
checkpoint payload and lineage validation, RNG replay, journal recovery,
pause/resume equivalence, stale-run recovery, and CLI/benchmark behavior.

Meaningful implementation milestones were committed separately:

- `57e4ac1` — `docs: record SR-0 runtime discovery`
- `aa4e02a` — `feat: add deterministic simulation runtime shell`

## Performance estimate

The installed wheel executed the complete requested monthly diagnostic window
from 1891-01-01 through 1914-12-31 on this machine:

| Metric | Measured value |
|---|---:|
| Ticks | 288 |
| Events | 288 |
| Elapsed / estimated completion | 4.1201 seconds |
| Throughput | 69.90 ticks/second |
| Event throughput | 69.90 events/second |
| Peak traced memory | 254,973 bytes (about 0.24 MiB) |
| Process working set | 26,349,568 bytes (about 25.13 MiB) |

This is an operational estimate for the compact synthetic SR-0 workload. The
benchmark deliberately warns that 1892-1914 extends beyond the scenario's
declared diagnostic window. A calibrated, denser model with more actors,
processes, causal proposals, and source artifacts will have different costs.

## Next recommended development step

Create the first calibrated scenario/world-state ingestion adapter while
preserving the SR-0 run, checkpoint, and result contracts. Add persistent
process and richer event adapters to that scenario, then materialize the
committed `WorldTrace -> Source -> Observation` export referenced by
`HistoricalInterpretationHandoff`. Only policy-checked observations should be
admitted to a future EHS or historiography pipeline; the raw result must remain
outside that boundary.
