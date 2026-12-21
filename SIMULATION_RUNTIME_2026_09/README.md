# ELBA WORLD Simulation Runtime

This repository is the nonofficial SR-0 through SR-7 development runtime over
the frozen ELBA WORLD V3 engineering baseline. It preserves the SR-0 command
surface while adding a provenance-bound 1890-12-31 InitialState, calibrated
dynamic actors, hash-linked causal evolution, committed diagnostic WorldTrace
observation packages, an observation-only writing prototype, and a strict
historical-world-package ingestion boundary. SR-7 adds a deterministic,
content-addressed conversion of the verified HWS Day-0 realization and its
registries into a complete nonofficial 1891-01-01 candidate world package.

It grants no Actual, Canon, publication, qualification, or official-run
authority. Its built-in scenarios are diagnostic model inputs, not historical
truth. No command starts an official simulation or connects to EHS.

## Requirements

- Python 3.13
- Read-only access to the frozen V3 baseline at
  `D:\ELBA_WORLD\ENGINEERING_TRANSITION_2026_08\ROUND_2_WORKSPACE`, or set
  `ELBA_ENGINEERING_BASELINE` / pass `--baseline-path`

The runtime has no third-party runtime dependencies. Baseline-bound execution
and artifact-authentication commands verify the frozen revision and published
source-file hashes before importing V3 execution modules.

## Install

```powershell
python -m venv .venv
python -m pip wheel --no-build-isolation --no-deps --wheel-dir dist .
.\.venv\Scripts\python -m pip install --force-reinstall --no-deps .\dist\elba_simulation_runtime-0.2.0-py3-none-any.whl
.\.venv\Scripts\elba.exe --version
```

The final command should print `0.2.0`. To use the shorter `elba` commands below,
activate the environment with `.\.venv\Scripts\Activate.ps1`. If local
PowerShell execution policy blocks activation, add its scripts directory to
the current process only:

```powershell
$venvScripts = (Resolve-Path -LiteralPath '.\.venv\Scripts').Path
$env:Path = "$venvScripts;$env:Path"
elba --version
```

Alternatively, invoke `.\.venv\Scripts\elba.exe` directly.

## Simulate

Run the integrated profile:

```powershell
elba simulate `
  --start-date 1891-01-01 `
  --end-date 1891-12-31 `
  --scenario sr1-1891 `
  --resolution monthly `
  --run-id 1891-integrated
```

Use `--scenario sr0-1891` for the backward-compatible synthetic SR-0 path.
Supported resolutions are `daily`, `weekly`, `monthly`, and `annual`. Omitted
date, resolution, and seed values come from the scenario. `elba initial-state`
prints the SR-1 boundary identity, digest, source count, and authority ceiling.
The integrated `sr1-1891` scenario should start at `1891-01-01`; selecting a
later start date does not warm up or replay the skipped period.

Inspect the additive SR-6 package and run its candidate scenario with:

```powershell
elba world-package
elba simulate `
  --start-date 1891-01-01 `
  --end-date 1891-12-31 `
  --scenario sr1-1891-canon-candidate `
  --resolution monthly `
  --run-id 1891-canon-candidate
```

The candidate currently wraps the existing, validated five-government SR-1
projection. It is an ingestion and compatibility fixture, not a complete
64-country/233-actor historical world import, and grants no authority.

Inspect the additive SR-7 full-world package and run its candidate scenario
with:

```powershell
elba full-world
elba simulate `
  --start-date 1891-01-01 `
  --end-date 1891-12-31 `
  --scenario sr7-1891-full-candidate `
  --resolution monthly `
  --run-id 1891-full-world-candidate
```

`elba full-world --json` emits the validated package manifest. The package
accounts for all 64 Day-0 structural countries, all 233 runtime actors, all 68
ontology actors, all 248 identities, and the three deliberately separate
institution layers. The compatibility projection admits only the 64 exact
`COUNTRY::government` actors to the existing tick engine; the other 169 actors
and all institutions remain represented but non-executable. This is a model
initialization candidate, not Canon, historical truth, or an official
simulation.

For SR-7, “provenance closed” means that every converted pointer resolves to
the exact audited input bytes and every deliberately deferred subtree is
content-bound by hash. It does not claim complete transitive historical
citations, resolve open evidence, or promote an HWS model value to Canon.

Progress includes simulation date, tick, percentage, elapsed time, ETA, stage,
event count, and warnings.

## Pause, resume, and status

```powershell
# Run these from a second terminal while the simulation is active.
elba pause --run-id 1891-integrated
# Poll until lifecycle is PAUSED and the active process has exited.
elba status --run-id 1891-integrated
elba resume --run-id 1891-integrated
```

`elba pause` requests are polled at safe tick boundaries. The active process
then creates an atomic checkpoint and exits `PAUSED`; `resume` reconstructs
the runtime from the checkpoint repository's authoritative `CURRENT` pointer.
Do not invoke `resume` until `status` reports `PAUSED` and the original process
has exited; otherwise the per-run writer lock correctly rejects the attempt.
Use this cooperative command for a guaranteed safe-boundary stop. `Ctrl+C` is
best-effort and can arrive during multi-journal persistence, so it is not a
substitute for the cooperative pause path. A per-run operating-system lock
prevents concurrent writers. Use the same `--run-id` and, when overridden, the
same `--runtime-dir` in both terminals. For scripted tests,
`simulate --pause-after 1` pauses after tick 1.

## Observe and draft

An integrated run automatically materializes its committed diagnostic
observation package at
`runtime/runs/<run-id>/observation-package.json` when it completes. There is
no separate `observe` or `export-observation` command. It can be inspected
without changing it:

```powershell
Get-Content -Raw runtime\runs\1891-integrated\observation-package.json
```

The package can then be consumed by three writing adapters:

```powershell
elba write --run-id 1891-integrated --kind daily-log --day 1891-01-31
elba write --run-id 1891-integrated --kind annual-chronicle --year 1891
elba write --run-id 1891-integrated --kind historical-analysis `
  --start-date 1891-01-01 --end-date 1891-12-31 `
  --question "How did modeled tension evolve?"
```

The `elba write` path authenticates the package against checkpoint `CURRENT`,
the committed evolution journal, and the WorldTrace bundle, then constructs an
observation-only `WritingObservationBatch` in memory. It does not export that
batch as a standalone writing-input file. The CLI writer receives no world
state, actor state, RNG state, checkpoint payload, or raw trace. Every artifact
is `DRAFT_NONOFFICIAL`, with publication authority `NOT_REQUESTED`.

The low-level Python writer classes are exact-type/shape gated but do not by
themselves authenticate commitment; direct API callers must perform the same
boundary validation as `elba write`. Re-running one writing kind replaces that
kind's fixed file under `writing/`.

## Benchmark

```powershell
elba benchmark `
  --start-date 1891-01-01 `
  --end-date 1914-12-31 `
  --resolution monthly `
  --scenario sr1-1891
```

The benchmark runs in memory and reports tick/event throughput, traced peak
memory, working set when available, and estimated duration. The integrated
profile also reports decisions, effect proposals, and evolution frames. A
target beyond 1891 is only a duration projection: measurement stays inside the
declared 1891 scenario window and does not evolve calibrated state past it.

## Runtime artifacts

Mutable data stays under `runtime/runs/<run-id>/` and is ignored by Git:

- `status.json` — current operator view
- `control.json` — safe-boundary pause request
- `events.jsonl` — backward-compatible deterministic event projection
- `rng-trace.jsonl` — hash-linked semantic-random trace
- `evolution.jsonl` — SR-3 state/decision/effect/event frames
- `checkpoints/<run-id>/...` — V3 manifests and complete runtime state
- `recovery/` — preserved complete journal suffixes found beyond `CURRENT`
- `world-trace.json` — committed diagnostic trace bundle
- `observation-package.json` — sanitized SR-4 metadata boundary
- `writing/*.json` — nonofficial SR-5 drafts
- `simulation-result.json` — completed result and reference-only handoff

Checkpoints bind the date, tick, random state, actor/world state, scheduler,
transaction, and exact journal frontiers. Integrated checkpoints also bind the
InitialState and evolution frame hash chain, and include an initialization
checkpoint even when periodic checkpoint cadence is disabled. Loads reject
truncation or prefix tampering and recover only complete uncommitted suffixes.

The result separates a run-independent scientific state hash from the
timestamped local checkpoint receipt. Equivalent scenario/seed/window/profile
runs therefore reproduce the same trajectory under different run IDs.

Historical interpretation remains `NOT_CONNECTED`. SR-4 materializes only
omniscient diagnostic trace references, `RUNTIME_DIAGNOSTIC` source
placeholders, and sanitized metadata. It creates no V3 historical source or
observation and requests no EHS admission.

## Verify

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
python -m pytest -p no:cacheprovider
```

See `SIMULATION_RUNTIME_DISCOVERY_REPORT.md` for baseline analysis,
`SIMULATION_RUNTIME_STATUS_REPORT.md` for SR-0 status, and
`SR5_CLOSURE_AUDIT_REPORT.md` for the independent closure review. The final
engineering commit, verification evidence, runbook, and limitations are in
`SR5_FINAL_FREEZE_REPORT.md`. SR-6 source discovery and the conversion design
are recorded in `SR6_ASSET_DISCOVERY_REPORT.md` and
`SR6_CANON_INGESTION_PLAN.md`. SR-7 source authentication and the explicit
cross-layer entity ledger are recorded in `SR7_SOURCE_VALIDATION_REPORT.md`
and `SR7_ENTITY_RECONCILIATION_REPORT.md`.
