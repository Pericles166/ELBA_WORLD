# EUROPE-1890 TARGETED AUTHORITY-ADMISSION HARDENING AUTHORIZATION
## Capability Pack v1.3.1 corrective candidate + Day-1 Launch Package v1.0.2 candidate
## REPAIR / REQUALIFICATION ONLY — NO OFFICIAL 1891 EXECUTION

Project: 厄尔巴岛世界

This authorization is issued after Technical Failure 002:

`ELBA_WORLD_EUROPE_1890_ACTUAL_RUN_001_ATTEMPT_2_TECHNICAL_FAILURE_002_v1.0.0.zip`  
SHA-256: `24ef8fd3922928fe0ff45560956021ed745ffce86f094405cbfa5e974082873d`

Main Governance review:

`EUROPE_1890_ACTUAL_RUN_001_ATTEMPT_2_TECHNICAL_FAILURE_002_MAIN_GOVERNANCE_REVIEW.json`  
SHA-256: `a8de7f1434920e8cf3fae45629ce2a2d3eba7b7d6d06c95532e423a2c02ebeab`

Current predecessor artifacts:

- Europe-1890 Capability Pack v1.3.0 SHA-256: `114b8f2037a1194f2886c769df7efde7c890e14c2770341283a2a1b2b793055d`
- Day-1 Launch Package v1.0.1 SHA-256: `00b4fbde6a93d04f12a5da6b350541249956a45f64ba7b5b635ab43e2c904e37`

Run 001 remains incomplete. Attempt 1 and Attempt 2 are permanent 0-tick technical-failure records.

## 1. Governance classification

This is **not** another launcher representation patch.

Technical Failure 002 exposed a campaign-runtime authority-admission qualification regression:

- `HUN_KINGDOM` is an internal high-autonomy kingdom under the single international sovereignty of `AUT`.
- HUN may possess local/home-defense competence.
- Vienna/AUT reserves foreign policy, war/peace and imperial military competence.
- The current campaign runtime permits a HUN force-scope proposal with an external target to reach authorization/execution.
- The downstream `EUROPE1890_AUTHORITY_GUARD` correctly rejects it, causing fail-closed transaction rollback.

The corrective objective is to reject such ultra-vires actions **before proposal registration/execution**, while retaining the downstream guard as defense in depth.

## 2. Preferred repair architecture

Do not modify HWS 3.5.0 Core.

Implement the repair in the Europe-1890 campaign-specific runtime authority layer.

Preferred design:

1. Define one shared campaign action-admissibility predicate in the Europe-1890 adapter.
2. Use it in a campaign-specific proposal-admission federate placed where the generic `INSTITUTION_PROPOSAL` currently operates.
3. Preserve `ACTOR_DECISIONS` as actor preference/attempt generation. An actor may select an ultra-vires preference; the institutional system must reject it before registration/execution.
4. Retain `EUROPE1890_AUTHORITY_GUARD` downstream and make it use the same normative predicate or an exactly equivalent invariant so admission and defense-in-depth cannot drift.
5. The campaign-specific proposal federate should preserve the generic HWS proposal semantics for all admissible actions and preserve fail-closed warning/event behavior for inadmissible actions.
6. Replace the generic proposal federate in `actual_federates()` only for the qualified Europe-1890 execution path; do not change generic HWS Core.

For `HUN_KINGDOM`, at minimum:

- reject independent external diplomatic scope;
- for force-scope actions, reject if target is not `HUN_KINGDOM`;
- reject inherently external force actions such as `intervene`, `open_hostilities`, `armistice`, even if malformed/self-targeted;
- preserve lawful domestic/home-defense force actions with self target;
- preserve lawful `AUT` force actions targeting `HUN_KINGDOM` and the existing AUT→HUN unified operational-chain propagation.

Do not silently retarget HUN external actions to self. Rejection is required. Retargeting would change actor choice semantics.

Also preserve existing restrictions for `EGY`, `GBR_CAN`, and `ELB`; use the targeted hardening opportunity to prove their admission and downstream-guard semantics are consistent.

If the preferred campaign-layer architecture cannot implement the rule without modifying HWS Core or the frozen Day-0 checkpoint, STOP at `HWS_CORE_OR_DAY0_STATE_CHANGE_REQUIRED` and return evidence. Do not improvise.

## 3. Artifact/version discipline

Build a targeted corrective Capability Pack candidate:

`ELBA_WORLD_EUROPE_1890_CAPABILITY_PACK_DYNAMIC_CAMPAIGN_HARDENED_CANDIDATE_v1.3.1.zip`

It must be explicitly bound to predecessor v1.3.0.

Do not overwrite or rewrite v1.3.0.

The v1.3.0 authorial `CAMPAIGN_QUALIFIED` record remains historical evidence, but v1.3.0 execution eligibility is suspended by Main Governance until this regression is corrected.

Then build a corrected launch-package candidate:

`ELBA_WORLD_EUROPE_1890_DAY1_LAUNCH_PACKAGE_v1.0.2.zip`

bound to the v1.3.1 candidate.

Because a federate implementation/manifest is expected to change:

- generate a new execution manifest;
- generate a new Execution ID / Execution Identity as required by the existing identity rules;
- generate matching launch metadata;
- DO NOT pretend the old Execution ID still identifies the changed executable graph.

## 4. Frozen-realization preservation

This is a technical corrective derivative of the already-selected official Day-0 realization, not a new realization.

The following MUST NOT change:

- authoritative top-level realization seed;
- parameter realization values;
- model-form selections;
- actor residual draws;
- actor/perception Day-0 values;
- realization draw trace;
- Foundational Canon;
- structural Day-0 historical values;
- HWS 3.5.0 Core bytes;
- one-month first-run scope.

Strong preference: preserve the existing Day-0 prelaunch checkpoint byte-for-byte because the repair should operate in runtime admission code, not state.

If the checkpoint changes for any reason, STOP and return `DAY0_CHECKPOINT_CHANGE_REQUIRED`; do not continue to package a launch candidate.

## 5. Mandatory targeted regression

Add a permanent regression suite reproducing the discovered class without invoking the official actual-project tick.

Use synthetic/copy fixtures only.

At minimum test:

1. `HUN_KINGDOM::military` external-target `arm` is rejected before proposal registration.
2. HUN external-target `deescalate` is rejected before proposal registration.
3. HUN external-target `mobilize` is rejected before proposal registration.
4. HUN `intervene`, `open_hostilities`, and `armistice` are rejected.
5. HUN self-target lawful home-defense `arm` is admissible through the intended force procedure.
6. HUN self-target lawful home-defense `mobilize` is admissible if existing semantics currently permit it.
7. `AUT::military` lawful mobilization targeting `HUN_KINGDOM` remains authorized and still updates HUN through the unified AUT operational chain.
8. HUN external foreign-policy actions remain rejected.
9. EGY and GBR_CAN sovereign-external action restrictions remain fail-closed.
10. ELB external-force emergency semantics still require the existing lawful defensive trigger/evidence.
11. No inadmissible action can enter `force_action_ledger` or `diplomatic_action_ledger`.
12. Downstream authority guard still rejects an artificially injected forbidden ledger entry.
13. Admission guard and downstream guard share the same normative classification for all protected special cases.
14. All tests generate 0 official project ticks/events and do not inspect official future outcomes.

Crucially, add a pipeline regression:

`Actor current_action fixture → campaign proposal admission → institutional procedure → authorized execution → authority guard`

For the exact HUN external-arm case, the pipeline must complete without exception because the proposal is rejected before execution; no forbidden ledger entry may exist.

Also retain a negative-control run against exact predecessor v1.3.0 proving the synthetic HUN external-arm pipeline reproduces the old failure class.

In addition, add a **full-federate structural shadow-tick integration test**:

- use the exact intended federate ordering/composition for the corrected campaign runtime;
- use a non-project synthetic/sanitized state and a test-only seed, never the official actual-project state/seed;
- exercise one complete HWS transactional tick through all campaign federates;
- require normal commit, valid write contracts, no authority-guard exception, and deterministic replay;
- include protected-case fixtures for HUN, EGY, GBR_CAN, ELB and AUT→HUN;
- this test is engineering evidence only and must never be treated as historical output.

The purpose is to test the same compositional path that the official launcher will use without peeking at the official 1891 realization.

## 6. Full regression / invariance

After targeted tests pass, rerun all relevant v1.3.0 qualification tests and all v1.0.1 prelaunch validations.

Require:

- previous static qualification surfaces remain PASS;
- previous dynamic qualification surfaces remain PASS;
- authority/institutional probes remain PASS;
- perception/agency invariance remains PASS;
- existing runtime representation repair remains PASS;
- 31/31 implementation module/runtime hashes match in the packaging environment;
- no seed/draw/state drift.

Produce a machine-readable old→new diff proving exactly which files/fields changed.

Any unexpected change outside the targeted authority-admission / validation / release-metadata surface is a blocker.

## 7. No official history execution

During this Work turn:

- DO NOT invoke the official launcher with launch authority.
- DO NOT run Run 001 Attempt 3.
- DO NOT advance the official scheduler.
- DO NOT create any 1891+ project result.
- DO NOT use the official seed/state to preview the first month.
- DO NOT reroll.
- DO NOT tune to obtain a preferred historical outcome.
- DO NOT issue a new Campaign Qualification acceptance.
- DO NOT issue a new Day-1 Launch Authority.
- DO NOT grant Canon or open Canonical Freeze.

## 8. Required outputs

On successful engineering completion, return:

1. v1.3.1 Capability Pack candidate ZIP
2. its Manifest / Audit / SHA inventory / continuation checkpoint / targeted regression
3. v1.0.2 Day-1 Launch Package candidate ZIP
4. its Manifest / Packaging Audit / SHA inventory / readiness report / continuation checkpoint
5. exact predecessor→candidate diff report
6. authority-admission targeted regression report
7. frozen-realization invariance report
8. concise qualification-correction report

Normal stop:

`EUROPE-1890 TARGETED AUTHORITY-ADMISSION HARDENING CANDIDATE READY — STOP FOR MAIN GOVERNANCE REVIEW`

Do not self-grant `CAMPAIGN_QUALIFIED` to v1.3.1 and do not execute Attempt 3.
