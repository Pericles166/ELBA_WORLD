# ELBA WORLD Simulation Runtime — SR-5 Closure Audit

**Audit date:** 2026-09-06

**Workspace:** `D:\ELBA_WORLD\SIMULATION_RUNTIME_2026_09`

**Disposition:** `SR5_CLOSURE_AUDIT_PASS`

## Scope and verdict

This was a closure review of the implementation already present in the
workspace. The review covered `README.md`, `pyproject.toml`, the complete
`src/elba_simulation_runtime/` package, and `tests/`. It also exercised the
source-tree CLI and a short, nonofficial SR-1 run through pause, checkpoint,
resume, committed observation, and all three writing adapters.

The declared SR-1 through SR-5 capabilities are present and internally
consistent on the authenticated CLI path. The full test suite passes. Small
documentation and CLI-help corrections were made during the audit; no
simulation algorithm, Canon artifact, frozen baseline, version tag, or Git
history was changed.

This pass does not grant Actual, Canon, publication, qualification, EHS, or
official-simulation authority.

## Current capability

| Capability | Result | Evidence and boundary |
| --- | --- | --- |
| InitialState | Verified | `initial_state.py` provides a strict 1890-12-31 model, content digest, exact source references, transformations, authority ceiling, and runtime projections. A matching Draft 2020-12 schema is supplied at `schemas/elba-sr1-initial-state.schema.json`; the packaged JSON passes the strict runtime decoder. |
| Scenario loading | Verified | `scenario.py` strictly loads both the backward-compatible SR-0 scenario and the integrated `sr1-1891` profile. The SR-1 scenario binds its date window, InitialState identity/digest, and actor-adapter manifest. |
| SimulationRunner | Verified | `engine.py` preserves the SR-0 execution path and adds the integrated deterministic actor-decision/effect/event/evolution path. InitialState and scheduler bindings are recorded in checkpoint operator state and terminal runtime bindings. |
| Checkpoint and recovery | Verified | Checkpoints bind state plus the exact event, RNG, and evolution journal frontiers. `CURRENT` is authoritative; committed-prefix tampering fails closed, while only complete valid suffixes are accepted for archival/truncation recovery before replaying from `CURRENT`. Integrated runs create initialization, pause/final, and configured periodic checkpoints. |
| Pause and resume | Verified | Cooperative pause is polled at tick boundaries, persists a checkpoint, and resumes from `CURRENT`. The deterministic CLI smoke paused after tick 1 and completed after resume. The external `pause` command and its same-run/same-runtime-dir workflow are exposed and documented. |
| WorldTrace | Verified | Completion derives a deterministic, hash-bound diagnostic trace bundle from committed evolution and the terminal checkpoint. It is explicitly nonofficial and not an EHS artifact. |
| Observation Package | Verified | The committed package contains trace references, `RUNTIME_DIAGNOSTIC` source placeholders, sanitized observation metadata, and commitment bindings. It contains no raw world/actor/RNG/checkpoint state and requests no EHS admission. |
| Writing interface | Verified for authenticated CLI path | `elba write` revalidates `CURRENT`, the evolution journal, WorldTrace, and observation package before constructing an in-memory `WritingObservationBatch`. Daily log, annual chronicle, and historical analysis produce only `DRAFT_NONOFFICIAL` output with publication authority `NOT_REQUESTED`. |

## Verified commands

### Test suite

```text
python -m pytest -q
........................................................................ [ 66%]
.....................................                                    [100%]
109 passed in 9.03s
```

Result: **109 collected, 109 passed, 0 failed**.

### CLI discovery

The source-tree CLI reported version `0.2.0`. The top-level help and help for
`simulate`, `status`, `pause`, `resume`, `benchmark`, `initial-state`, and
`write` all returned exit code 0. The `write` help now identifies the
kind-specific required arguments.

For a source checkout before wheel installation, the audited entry point was:

```powershell
$env:PYTHONPATH = 'src'
python -m elba_simulation_runtime --version
python -m elba_simulation_runtime --help
python -m elba_simulation_runtime write --help
```

After following the README installation steps, the equivalent user-facing
entry point is `elba`.

### Nonofficial closure smoke

The audit used ignored runtime root `runtime/closure-audit-20260906` with run ID
`sr5-closure-audit` for 1891-01-01 through 1891-01-02 at daily resolution. No
official simulation was requested or possible. The source-tree commands were:

```powershell
$env:PYTHONPATH = 'src'
$auditRuntime = 'runtime/closure-audit-20260906'
python -m elba_simulation_runtime simulate --scenario sr1-1891 `
  --start-date 1891-01-01 --end-date 1891-01-02 --resolution daily `
  --run-id sr5-closure-audit --runtime-dir $auditRuntime `
  --pause-after 1 --quiet
python -m elba_simulation_runtime status --run-id sr5-closure-audit `
  --runtime-dir $auditRuntime
python -m elba_simulation_runtime resume --run-id sr5-closure-audit `
  --runtime-dir $auditRuntime --quiet
```

1. `simulate --scenario sr1-1891 --pause-after 1` exited cleanly in `PAUSED`
   state at tick 1/2 with checkpoint `cp-00000001-0002`.
2. `status` reported the persisted paused frontier.
3. `resume` loaded `CURRENT` and completed tick 2/2 with checkpoint
   `cp-00000002-0003` and three deterministic events.
4. Completion materialized `world-trace.json` and
   `observation-package.json` automatically.
5. `write` succeeded for `daily-log`, `annual-chronicle`, and
   `historical-analysis`; each result was `DRAFT_NONOFFICIAL`, with EHS
   `NOT_CONNECTED` and publication authority `NOT_REQUESTED`.

The operator workflow is now explicit in `README.md`:

```powershell
elba simulate --scenario sr1-1891 --start-date 1891-01-01 `
  --end-date 1891-12-31 --resolution monthly --run-id 1891-integrated

# In a second terminal, using the same run-id and runtime-dir:
elba pause --run-id 1891-integrated
elba status --run-id 1891-integrated
elba resume --run-id 1891-integrated

# Observation output is automatic on successful completion:
Get-Content -Raw runtime\runs\1891-integrated\observation-package.json

elba write --run-id 1891-integrated --kind daily-log --day 1891-01-31
elba write --run-id 1891-integrated --kind annual-chronicle --year 1891
elba write --run-id 1891-integrated --kind historical-analysis `
  --start-date 1891-01-01 --end-date 1891-12-31 `
  --question "How did modeled tension evolve?"
```

There is intentionally no separate `observe` command. The committed
observation package is written automatically, and `elba write` constructs the
sanitized writing input internally rather than exporting a standalone batch.

## Audit corrections

Only closure-level usability and accuracy changes were made:

- Updated `README.md` from the SR-0-only description to the actual SR-0 through
  SR-5 command and artifact surface.
- Added installation activation/version verification and documented that the
  workspace's existing virtual environment may need reinstalling.
- Documented safe cooperative pause usage. `Ctrl+C` is now correctly described
  as best-effort rather than guaranteed safe-boundary persistence.
- Documented automatic observation materialization, all writing commands, the
  in-memory writing batch, overwrite behavior, and the direct-Python boundary.
- Clarified the integrated initialization checkpoint in
  `--checkpoint-every` help and added kind-specific help to `elba write`.

No core algorithm was changed by this audit.

## Known limitations

1. **Start-date calibration.** `sr1-1891` accepts a later date within 1891 but
   initializes from the 1890-12-31 Day-0 projection without warming up the
   skipped interval. The documented calibrated entry point is therefore
   1891-01-01.
2. **Provenance verification scope.** InitialState source references and
   transformations are content-addressed and fail-closed inside the packaged
   projection. Runtime loading does not re-dereference live Canon sources.
3. **Python writer trust boundary.** The public CLI authenticates committed
   inputs. Low-level Python writer classes enforce exact input types and shape,
   but a direct caller can fabricate an exact `WritingObservationBatch`; that
   caller is responsible for invoking the authenticated boundary first.
4. **Terminal artifact transaction.** `world-trace.json` and
   `observation-package.json` are each written atomically, but not as one
   cross-file transaction. A crash between writes can leave a mismatch; the
   CLI rejects inconsistent artifacts and a successful rerun repairs them.
5. **Receipt semantics.** The observation commitment receipt is a reproducible
   content binding, not an independently persisted external ledger receipt.
6. **Interrupt behavior.** Cooperative `elba pause` is the safe-boundary path.
   `Ctrl+C` can arrive between journal writes and remains best-effort.
7. **Observation/writing ergonomics.** `status` does not list terminal artifact
   paths, no standalone writing-input export exists, and rerunning one writing
   kind replaces that kind's fixed draft file.
8. **Local installation state.** At audit time, source reports `0.2.0`, while
   the pre-existing `.venv\Scripts\elba.exe` still reports `0.1.0`. Users must
   rebuild/reinstall or invoke the source-tree module before testing SR-1
   through SR-5 commands.
9. **Release state and nomenclature.** The reviewed implementation is present
   in the working tree and index but is not committed. Some internal comments
   and compatibility-sensitive diagnostic bindings retain SR-0 names.

## Recommended next steps

1. In a future authorized core phase, expose an authenticated observation
   loader/factory as the only public way to obtain a writing batch, or make the
   low-level writer constructors explicitly internal.
2. Add a terminal artifact manifest or generation transaction that commits the
   WorldTrace and Observation Package together.
3. Consider `status --artifacts` and an optional sanitized writing-input export
   for operator discoverability; neither should expose internal simulation
   state.
4. Decide whether later SR-1 start dates should be rejected or deterministically
   warmed up from 1891-01-01.
5. Harden signal handling so an interrupt is deferred to a complete
   multi-journal tick boundary.
6. Rebuild the workspace virtual environment, rerun the full suite against the
   installed wheel, and let the authorized owner decide when to commit the
   already-reviewed implementation. This audit intentionally created no commit
   and changed no version tag.

## Final determination

The authenticated, nonofficial CLI path forms the requested SR-5 closure:

`InitialState -> Scenario -> SimulationRunner -> checkpoint/recovery -> committed WorldTrace -> Observation Package -> observation-only writing draft`

Within the stated authority boundary and with the limitations above recorded:

**SR5_CLOSURE_AUDIT_PASS**
