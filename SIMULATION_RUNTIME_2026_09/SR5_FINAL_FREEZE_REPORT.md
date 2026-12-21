# ELBA WORLD Simulation Runtime — SR-5 Final Freeze Report

**Freeze date:** 2026-09-06

**Workspace:** `D:\ELBA_WORLD\SIMULATION_RUNTIME_2026_09`

**Freeze result:** `SR5_RUNTIME_FROZEN`

## Engineering commit

- Commit: `523c1320c8654319463bc8239287e6a9e03c3c14`
- Subject: `feat(runtime): complete SR1-SR5 historical simulation pipeline`
- Tree: `7198508a814145e0d38f17b9b6c94e91bd5fe6cb`
- Independent closure disposition: `SR5_CLOSURE_AUDIT_PASS`

The required engineering commit contains the SR-1 through SR-5 runtime,
schemas, packaged scenario and InitialState resources, tests, operator
documentation, and the independent closure audit. This report is recorded in
a subsequent documentation-only commit because a Git commit cannot embed its
own final object hash in its tracked contents.

No version tag was created or modified.

## Freeze gates

| Gate | Result |
| --- | --- |
| Repository scope | PASS — changes are limited to runtime configuration, schema, package source/resources, tests, and documentation |
| Frozen baseline | PASS — tracked state unchanged at `ebc08c17dcf4f94f445909148367f34edd586de2` |
| Canon | PASS — no Canon artifact was modified or copied into an authority-bearing lane |
| Full test suite | PASS — 109/109 |
| Source version | PASS — `0.2.0` |
| Installed CLI version | PASS — `0.2.0` |
| Authority boundary | PASS — nonofficial development only; Actual, Canon, publication, qualification, official-run, and EHS authority remain ungranted |

## Test result

The final code state was tested immediately before the engineering commit:

```text
python -m pytest -q
........................................................................ [ 66%]
.....................................                                    [100%]
109 passed in 12.29s
```

Result: **109 passed, 0 failed**.

## Local installation freeze

The current source was rebuilt as:

```text
dist/elba_simulation_runtime-0.2.0-py3-none-any.whl
SHA-256: 7CB7972A512CFC302AEF579172F8ED6689338304BE762251A83E996B95D1419F
```

The wheel was force-reinstalled into `.venv`. Source version, installed
distribution metadata, imported package version, and CLI entry point all
report `0.2.0`. With `.venv\Scripts` on the current process PATH, the verified
operator check was:

```text
elba --version
0.2.0
```

The `.venv/`, `build/`, `dist/`, and `runtime/` directories remain ignored and
are not part of the engineering commit.

## Run instructions

### Build, install, and expose the CLI

Run from the workspace root:

```powershell
python -m venv .venv
python -m pip wheel --no-build-isolation --no-deps --wheel-dir dist .
.\.venv\Scripts\python -m pip install --force-reinstall --no-deps `
  .\dist\elba_simulation_runtime-0.2.0-py3-none-any.whl
.\.venv\Scripts\elba.exe --version
```

To use bare `elba` commands in the current PowerShell process when script
activation is blocked by local execution policy:

```powershell
$venvScripts = (Resolve-Path -LiteralPath '.\.venv\Scripts').Path
$env:Path = "$venvScripts;$env:Path"
elba --version
```

### Start an integrated nonofficial simulation

```powershell
elba simulate `
  --scenario sr1-1891 `
  --start-date 1891-01-01 `
  --end-date 1891-12-31 `
  --resolution monthly `
  --run-id 1891-integrated
```

The frozen V3 engineering baseline defaults to
`D:\ELBA_WORLD\ENGINEERING_TRANSITION_2026_08\ROUND_2_WORKSPACE`. Use
`--baseline-path` or `ELBA_ENGINEERING_BASELINE` only when an equivalent
read-only checkout is deliberately selected.

### Status, cooperative pause, and resume

From a second terminal, using the same run ID and runtime directory:

```powershell
elba pause --run-id 1891-integrated
elba status --run-id 1891-integrated
# Wait until status reports PAUSED and the original process exits.
elba resume --run-id 1891-integrated
```

Cooperative pause is the safe-boundary control path. `Ctrl+C` remains
best-effort.

### Read committed observation output

An integrated run materializes the committed diagnostic package automatically
after successful completion:

```powershell
Get-Content -Raw runtime\runs\1891-integrated\observation-package.json
```

There is no separate `observe` or `export-observation` command.

### Generate nonofficial writing drafts

```powershell
elba write --run-id 1891-integrated --kind daily-log --day 1891-01-31
elba write --run-id 1891-integrated --kind annual-chronicle --year 1891
elba write --run-id 1891-integrated --kind historical-analysis `
  --start-date 1891-01-01 `
  --end-date 1891-12-31 `
  --question "How did modeled tension evolve?"
```

The authenticated CLI revalidates checkpoint `CURRENT`, committed evolution,
WorldTrace, and the Observation Package before constructing the sanitized
writing batch. Outputs remain `DRAFT_NONOFFICIAL`, publication authority stays
`NOT_REQUESTED`, and EHS stays `NOT_CONNECTED`.

## Known limitations

1. `sr1-1891` should start at 1891-01-01. A later in-window start initializes
   from the 1890-12-31 projection without warming up the skipped interval.
2. InitialState provenance is content-addressed within the packaged projection;
   runtime loading does not re-dereference live Canon sources.
3. Commitment authentication is guaranteed by the public CLI workflow. Direct
   low-level Python writer callers are responsible for using the authenticated
   observation boundary before constructing a writing batch.
4. `world-trace.json` and `observation-package.json` are individually atomic,
   not one cross-file transaction. Authentication rejects a mismatched pair,
   and a successful deterministic rerun repairs it.
5. The observation commitment receipt is a reproducible content binding, not
   an independently persisted external ledger receipt.
6. Cooperative `elba pause` is safe-boundary controlled; `Ctrl+C` can arrive
   between journal writes and is best-effort.
7. `status` does not enumerate terminal trace/observation paths. There is no
   standalone writing-input export, and rerunning a writing kind replaces its
   fixed draft file.
8. The ignored `dist/` directory may retain older wheels. Operators must use
   the explicit `0.2.0` wheel filename shown above.
9. Some compatibility-sensitive internal bindings retain SR-0 terminology.
   This is nomenclature debt, not an authority or deterministic-runtime change.

See `SR5_CLOSURE_AUDIT_REPORT.md` for the detailed claim-to-code audit and
boundary analysis.

## Final determination

The repository contains the deterministic, checkpoint-compatible,
replay-compatible nonofficial pipeline:

`InitialState -> Scenario -> SimulationRunner -> Event/Causal Evolution -> committed WorldTrace -> Observation Package -> observation-only writing draft`

All final freeze gates passed. The runtime is frozen at the engineering commit
identified above.

**SR5_RUNTIME_FROZEN**
