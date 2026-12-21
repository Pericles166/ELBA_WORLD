# EUROPE-1890 ACTUAL REALIZATION RUN 001 AUTHORIZATION
## First official historical batch: one month only

Project: 厄尔巴岛世界

Status: `AUTHORIZED FOR EXECUTION`
Run ID: `EUROPE1890-ACTUAL-RUN-001`
Historical start boundary: `1891-01-01T00:00:00`
Authorized batch length: **exactly 1 month**

## Authoritative inputs

Launch Package:
`ELBA_WORLD_EUROPE_1890_DAY1_LAUNCH_PACKAGE_v1.0.0.zip`

Launch Package SHA-256:
`344ef5235b3479c7a695cf6de988725434b91bf4778455f6703b469788912f0b`

Day-1 Launch Authority:
`EUROPE_1890_DAY1_LAUNCH_AUTHORITY_v1.0.json`

Launch Authority SHA-256:
`d3ba3cc8c2e89a59eaf402da3b0f920e2d64ac0adf647024ad03b15eaa4da0e4`

HWS execution ID:
`7eae94bce94d91636763640e9487691ea0c44707f1e1f0295daa323db9b492d7`

Execution Identity SHA-256:
`2188fdb0d87e4a55d713416586762e03009e57583f07846cf056254070a67356`

Launch Config SHA-256:
`e4e5ff329789c18abc6f026b704d7363c8e2d8141e882f642ac4e83a42788b9e`

Final Pre-Launch GO/NO-GO Review SHA-256:
`f68a56154a640960cc0800245d476b6793b1b1d8d11bf14e89853b6131d4a26d`

## Execution rule

This is the first official actual-realization run.

The operator must:

1. Verify the exact Launch Package SHA-256 and external Launch Authority SHA-256 before execution.
2. Extract the sealed Launch Package into a clean working directory.
3. Run the package's pre-launch validators without changing any authoritative inputs.
4. Invoke only the sealed launcher:
   `tools/prelaunch/launch_actual_realization.py`
   with the external authority artifact and its exact SHA-256.
5. Execute the sealed first batch exactly once.
6. Do not run a second batch.
7. Do not change seed, realization, model form, actor state, perceptions, HWS Core, Capability Pack, Launch Config, or checkpoint.
8. Do not reroll or retry based on whether the historical outcome is desirable, plausible-looking, dramatic, quiet, or otherwise preferred.
9. A retry is permitted only for a genuine technical execution failure that produced no valid completed batch; preserve and report all failed-attempt evidence.
10. Do not declare resulting events Canonical Timeline. The result remains an actual realization output pending Detailed Trace, replay, audit, robustness review, and Freeze Gate.

## Required stop condition

Stop immediately after the sealed one-month launcher completes and post-run integrity packaging is finished.

Return a sealed result package containing, at minimum:

- `EUROPE1890_DAY1_POST_BATCH_STATE.json`
- `EUROPE1890_DAY1_POST_BATCH_EVENTS.json`
- `EUROPE1890_DAY1_POST_BATCH_CHECKPOINT.json`
- exact input identity record
- exact Launch Authority copy
- Run 001 manifest with paths / bytes / SHA-256
- execution audit
- validator results
- concise Run 001 readiness/completion report
- any available HWS Detailed Trace / contribution data required for replay and later audit

Recommended sealed result name:

`ELBA_WORLD_EUROPE_1890_ACTUAL_RUN_001_1891-01_v1.0.0.zip`

Final operator status:

`EUROPE-1890 ACTUAL RUN 001 COMPLETE — STOP FOR MAIN GOVERNANCE REVIEW`

## Hard prohibitions

- No second month.
- No silent continuation.
- No seed shopping.
- No outcome-based parameter tuning.
- No replacement of the official actual realization.
- No Canonical Freeze.
- No Canonical Timeline promotion.
- No manual historical prewriting.
- No modification of the Frozen Pre-Simulation Baseline.

After Run 001, Main Governance reviews the actual result before any Run 002 authorization.
