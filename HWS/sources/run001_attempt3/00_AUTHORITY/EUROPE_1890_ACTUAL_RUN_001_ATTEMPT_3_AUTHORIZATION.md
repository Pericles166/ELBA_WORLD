# EUROPE-1890 ACTUAL RUN 001 — ATTEMPT 3 EXECUTION AUTHORIZATION

Project: 厄尔巴岛世界

Run ID: `EUROPE1890-ACTUAL-RUN-001`  
Attempt: `3`  
Status: `AUTHORIZED FOR ONE SEALED LAUNCHER INVOCATION`

This is the third execution attempt of the same official Run 001. Attempts 1 and 2 produced zero valid historical ticks and remain permanent technical-failure evidence. They must not be overwritten or reclassified as historical output.

## Current authoritative executable chain

Capability Pack v1.3.1:
`ELBA_WORLD_EUROPE_1890_CAPABILITY_PACK_DYNAMIC_CAMPAIGN_HARDENED_CANDIDATE_v1.3.1.zip`  
SHA-256: `f0ac5c258612ae2cdbb14ef8febcd6e33649f7eb557250836ffe7aa9bdd0880d`  
Status: `CAMPAIGN_QUALIFIED`

Campaign Qualification Acceptance:
`EUROPE_1890_CAMPAIGN_QUALIFICATION_ACCEPTANCE_v1.3.1.json`  
SHA-256: `7d640de0bd13fa1742080aacd22023c3aebce67a20b50ca978698eaaa4370b8b`

Frozen Baseline Corrective Addendum:
`ELBA_WORLD_PRE_SIMULATION_BASELINE_CORRECTIVE_ADDENDUM_v1.0.1.json`  
SHA-256: `81c4312664a1bd91831b0246b1d9be86a9b103b6aa2bc07d433e053b8cf25a27`

Day-1 Launch Package v1.0.2:
`ELBA_WORLD_EUROPE_1890_DAY1_LAUNCH_PACKAGE_v1.0.2.zip`  
SHA-256: `46882cbd2ac5af02fde48b4d623765fbd3cf2b367a871eab208a5686b78bbc8c`

Package-specific Day-1 Launch Authority:
`EUROPE_1890_DAY1_LAUNCH_AUTHORITY_v1.0.2.json`  
SHA-256: `203e0568b96319518c744c269af14cd705f419014ad0e913c57ebd4d2b02336a`

HWS Execution ID:
`57826a420e493b84b3512728fa3792f8029fbb15a65f580394f69147059e73ec`

Execution Identity SHA-256:
`c4b2aba4d58b0d89ab06724ede3d5bd2387194c10522cac144dd73eef09d9bcf`

Launch Config SHA-256:
`2065414c2b2b23393e8369b422e5503e23a178dd8f551c3162ffd982545a838f`

Frozen prelaunch checkpoint SHA-256:
`f60269a7a3ab045e9b28fb5cd0ea3ae1cdb4ab95ddc829b7effb53deb38204c0`

Authoritative realization seed SHA-256:
`209f9ad86f254624378d1f416394f26fe702f6e4a3bd86ac03c685b80f490620`

Authorized historical batch: **exactly one month**.

## Mandatory preflight before any official launcher invocation

The operator MUST use a fresh clean extraction of the exact v1.0.2 Launch Package and verify:

1. Launch Package SHA-256 equals `46882cbd2ac5af02fde48b4d623765fbd3cf2b367a871eab208a5686b78bbc8c`.
2. Capability Pack v1.3.1 nested in the Launch Package equals `f0ac5c258612ae2cdbb14ef8febcd6e33649f7eb557250836ffe7aa9bdd0880d`.
3. Campaign Qualification Acceptance and Corrective Addendum hashes match exactly.
4. External Launch Authority SHA-256 equals `203e0568b96319518c744c269af14cd705f419014ad0e913c57ebd4d2b02336a`.
5. Launch Config SHA-256 equals `2065414c2b2b23393e8369b422e5503e23a178dd8f551c3162ffd982545a838f` and Execution ID equals `57826a420e493b84b3512728fa3792f8029fbb15a65f580394f69147059e73ec`.
6. Frozen prelaunch checkpoint SHA-256 equals `f60269a7a3ab045e9b28fb5cd0ea3ae1cdb4ab95ddc829b7effb53deb38204c0`.
7. Frozen realization invariance remains PASS; the seven protected realization/checkpoint artifacts remain byte-identical.
8. `tests/validate_prelaunch.py` passes 21/21 and all 6/6 negative controls reject.
9. `tests/validate_prelaunch_independent.py` passes 12/12.
10. `tests/validate_runtime_representation_repair.py` passes, including 31/31 module hashes, 31/31 runtime hashes and 14/14 negative controls.
11. Re-run the v1.3.1 non-project authority-admission targeted regression against the sealed predecessor fixture; require 11/11 PASS including deterministic full-31-federate shadow tick. This test must not load the official checkpoint or use the official seed.
12. Immediately before launch, verify official project boundary remains `1890-12-31T23:59:59`, with valid tick/event counts `0/0`.

Any preflight failure is a hard STOP. Do not bypass, patch, normalize beyond the sealed rules, alter interpreter/runtime to force a pass after observing official outcomes, or invoke the official launcher.

## Authorized execution

If and only if every preflight gate passes:

- invoke only the sealed `tools/prelaunch/launch_actual_realization.py`;
- pass the exact external authority artifact above and its exact SHA-256;
- use a fresh non-existing output directory;
- invoke the sealed launcher **exactly once**;
- allow the sealed launcher to execute its configured one-month batch.

Do not call HWS Core, scheduler methods, individual federates, or alternative runners manually to generate official history.

## Failure handling

If the official launcher raises any exception or fails to produce a valid completed batch:

- do not retry in the same Work turn;
- do not call the launcher a second time;
- preserve all stdout/stderr and empty/partial outputs exactly;
- verify whether the transaction committed or rolled back;
- create `Technical Failure 003` sealed evidence;
- STOP for Main Governance.

No workaround or engineering repair is authorized in the same execution turn.

## Successful completion

If the one-month batch completes normally, preserve raw machine outputs before any narrative interpretation.

Seal a Run 001 result package containing at minimum:

- exact v1.3.1 and v1.0.2 identities;
- exact Campaign Qualification Acceptance, Corrective Addendum and Launch Authority copies;
- Attempt number and invocation record;
- all preflight outputs;
- `EUROPE1890_DAY1_POST_BATCH_STATE.json`;
- `EUROPE1890_DAY1_POST_BATCH_EVENTS.json`;
- `EUROPE1890_DAY1_POST_BATCH_CHECKPOINT.json`;
- complete HWS contribution/Detailed Trace material available for the batch;
- execution audit;
- input/output hash trees;
- deterministic package Manifest and SHA-256 inventory;
- explicit post-batch time and committed tick/event counts.

Do not execute February 1891 or any second batch.

Do not create historical prose before the raw output package is sealed.

Do not grant Canon, Canonical Timeline status, or enable Canonical Freeze.

Normal successful stop:

`EUROPE-1890 ACTUAL RUN 001 ATTEMPT 3 COMPLETE — STOP FOR MAIN GOVERNANCE REVIEW`

## Hard prohibitions

- no second launcher invocation;
- no retry after a launcher exception;
- no second month;
- no reroll or seed shopping;
- no parameter/model/actor/perception tuning;
- no Day-0 state mutation;
- no HWS Core mutation;
- no manual event insertion;
- no outcome-based rejection or rerun;
- no Canon promotion;
- no Canonical Freeze.
