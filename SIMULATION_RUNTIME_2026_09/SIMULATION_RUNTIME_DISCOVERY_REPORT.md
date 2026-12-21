# ELBA WORLD Simulation Runtime Discovery Report

**Mission:** SR-0 bootstrap  
**Discovery date:** 2026-09-05  
**Frozen baseline:** `D:\ELBA_WORLD\ENGINEERING_TRANSITION_2026_08\ROUND_2_WORKSPACE`  
**Inspected baseline revision:** `ebc08c17dcf4f94f445909148367f34edd586de2`  
**Baseline access:** read-only; no baseline files or Git state were changed

## Executive finding

The V3 baseline already contains deterministic execution, actor, causal, state,
process, semantic-randomness, trace, and atomic-checkpoint primitives. It does
not contain an operational simulation host. Its published `elba-world` CLI is
intentionally inspection-only, and the control plane's `SuccessorRuntime` is a
protocol without a concrete implementation.

SR-0 therefore needs a thin, explicitly nonofficial application layer. It
should compose the existing primitives, own the historical clock and run
lifecycle, serialize complete restart state, and expose operator commands. It
does not need a new simulation architecture.

## What can already run

### Existing entry points

The baseline `pyproject.toml` publishes:

- `elba-world = elba_world_runtime.cli:main`
- `elba-ehs = elba_ehs.cli:main`
- `elba-control = elba_control.server:main`

`elba-world` successfully reports V3 version `3.0.0` and validates the packaged
world resources: 27 entities and 11 domain coverage manifests. Its only
commands are `version`, `canonical-hash`, `validate-resources`, and
`diagnostic-info`. It deliberately has no start, tick, execute, or official-run
command.

`elba-control` is a length-framed stdio control server. Its operations gateway
defines `elba_control.commands.operations.SuccessorRuntime` with
`submit_execution(...)` and `cancel_at_safe_boundary(...)`, but default
composition supplies no implementation and fails closed with
`SUCCESSOR_RUNTIME_UNAVAILABLE`.

### Reusable world-runtime capabilities

| Capability | Existing implementation | Reuse in SR-0 |
|---|---|---|
| Historical time | `elba_world_runtime.identity.HistoricalInstant` | Parse each due tick into the V3 time type |
| Canonical identity | `canonical_json.canonical_bytes` / `canonical_sha256` | Bind state, events, configuration, and checkpoint payloads |
| World state | `state.WorldState`, `StateFact`, `ValidInterval` | Preserve world semantics; adapt numeric selector state explicitly |
| Actors | `agency.AgencyEpisode`, `BeliefState`, `DecisionEngine`, plus `memory.MemoryState` | Invoke decisions in an actor-response runtime component |
| Causality/events | `causality.CausalEffect`, `CausalEvent`, `CausalGraph` | Validate emitted event records; effects remain scheduler proposals |
| Persistent processes | `processes.CausalProcess`, `ScheduledTransition`, `ProcessQueue` | Future delayed-process roster; acknowledge due transitions only after commit |
| Deterministic scheduling | `scheduler.ComponentContract`, `RuntimeComponent`, `Scheduler` | Compose the first executable component roster |
| Atomic transaction | `transaction.WorldTransactionEngine` | Execute each tick failure-atomically |
| Deterministic randomness | `branches.RngAddress`, `SemanticRng` | Address random draws by branch, component, entity, time, purpose, and index |
| Atomic checkpoints | `checkpoint.CheckpointManifest`, `CheckpointRepository` | Commit canonical payloads with parent compare-and-swap |
| Trace/output boundary | `traces.WorldTrace`, `sources`, `observation.ObservationBoundary` | Future committed result-to-observation adapter for EHS |

The strongest existing composition reference is
`tools/nonofficial_e2e_scenario.py`. It demonstrates a real scheduler
component, transaction execution, canonical process serialization,
checkpoint/reload, reconstructed resume-equivalence, and the one-way output
path from committed world trace to source and observation. It is a development
scenario, not a package-level runtime host, so SR-0 should extract its pattern
rather than import the tool.

Fresh read-only focused verification of the frozen baseline passed 39 tests:
28 world/reproducibility tests and 11 schema/fixture/catalog tests. The baseline
CLI also passed its version, diagnostic, and resource-validation checks.

## What requires adapters

1. **Clock and run loop.** No component advances historical dates, counts
   ticks, measures progress, or estimates ETA.
2. **Scenario initialization.** The packaged global registry supplies
   identities and coverage metadata, not a numerically initialized 1891 world.
3. **Component composition.** Scheduler primitives exist, but there is no
   packaged runtime component roster or composition root.
4. **Actor-to-effect bridge.** `DecisionEngine` is not wired to the scheduler;
   selected actions must become declared `EffectProposal`s and events.
5. **Selector/world bridge.** The scheduler operates on a flat selector map;
   `WorldState` stores facts, relations, and processes. The conversion must be
   explicit and isolated.
6. **Event dispatch.** `CausalEvent` is a validated data type, not an event
   queue or evaluator. SR-0 needs a minimal event projection and counter.
7. **Checkpoint payload codec.** `CheckpointRepository` atomically stores
   supplied bytes but does not serialize or load actors, world state, RNG
   state, process queues, or run position. It also does not verify payload
   bytes against manifest component hashes on load.
8. **RNG persistence.** Semantic draws and replay verification exist in
   memory. SR-0 must persist the root, next semantic address/index, and trace
   head.
9. **Operator control.** Pause, resume, status, progress rendering, warnings,
   and safe-boundary handling are absent.
10. **Historical interpretation handoff.** The world-to-EHS direction is
    intentionally one-way and evidence-gated. A result contract can be created
    now, but a future adapter must materialize committed traces, sources,
    access records, and exact observations before EHS admission. Raw world
    truth must not be injected directly into EHS.

## What is missing for first execution

The smallest runnable milestone needs:

- an `elba simulate` command and argument validation;
- a built-in, clearly synthetic diagnostic scenario;
- daily, weekly, monthly, and annual tick planning;
- a deterministic V3-backed component roster;
- a session store for status, control requests, events, and results;
- canonical checkpoint serialization and verified rehydration;
- `pause`, `resume`, and `status` commands;
- an in-memory benchmark path; and
- a typed `SimulationResult` boundary for a future historical interpretation
  pipeline.

## Selected SR-0 design

```text
Scenario loader
  -> complete runtime snapshot
     {date, tick, selector state, actors, RNG state, event heads}
  -> V3 HistoricalInstant + semantic RNG
  -> actor and causal RuntimeComponents
  -> Scheduler.plan / WorldTransactionEngine.execute
  -> validated causal-event projection
  -> canonical checkpoint adapter
  -> progress/status/result projections
```

All mutable artifacts will remain under this repository's ignored `runtime/`
directory. The frozen baseline will only be imported from its `src/python`
directory with bytecode writing disabled. Runs will use a diagnostic,
nonofficial lane and confer no Actual, Canon, publication, or qualification
authority.

## Implementation cautions

- Preserve both the transaction engine's candidate/checkpoint identity and the
  repository manifest's content hash; they are different hashes.
- Verify checkpoint payload hashes during load, not only the manifest hash.
- Reconstruct scheduler and RNG objects on resume; do not reuse in-memory
  objects as proof of restartability.
- Keep elapsed time and other operator telemetry outside the deterministic
  simulation-state digest.
- Do not make EHS a dependency of world execution. The future connection is
  output-only through committed, policy-checked observation references.
- Treat the shipped SR-0 scenario as an operational smoke model, not calibrated
  historical truth.
