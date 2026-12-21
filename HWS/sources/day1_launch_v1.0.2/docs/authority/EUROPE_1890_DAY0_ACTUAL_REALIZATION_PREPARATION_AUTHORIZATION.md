# EUROPE-1890 DAY-0 ACTUAL REALIZATION PREPARATION / PRE-LAUNCH ENGINEERING AUTHORIZATION
## Campaign-qualified baseline → sealed Day-1 Launch Package / NO 1891+ ADVANCE

Project: 厄尔巴岛世界

This is the final engineering stage before the project-author may authorize the first actual 1891+ historical run.

## A. Authoritative inputs

Use the exact campaign-qualified capability artifact:

`ELBA_WORLD_EUROPE_1890_CAPABILITY_PACK_DYNAMIC_CAMPAIGN_HARDENED_CANDIDATE_v1.3.0.zip`

SHA-256:
`114b8f2037a1194f2886c769df7efde7c890e14c2770341283a2a1b2b793055d`

Detached Manifest SHA-256:
`b91b6071889a7c1fecb9cc2e485f831cd9827a56c37944cbe243031ac57dc7ee`

Packaging Audit SHA-256:
`a7460a518fe95a628f83a1fdc87cc473d51722cc58660659b494551e250017a5`

Campaign Qualification Acceptance:
`EUROPE_1890_CAMPAIGN_QUALIFICATION_ACCEPTANCE_v1.3.0.json`

Acceptance SHA-256:
`ecc430c3c19d86261f85e1f6210f3e38e45778e7075c8e91bd4230797da6c458`

Main-governance final review SHA-256:
`79517af5be99881a25afc16a209c29feb4f5d7a1f6fba1ea7f48edbedd03ce5e`

HWS 3.5.0 remains:
`FROZEN AUTHORITATIVE CORE`

HWS 3.5.0 release SHA-256:
`75a1eb96b2d0f3443e969dd1689abb960b4f925bcc16d34c99e41340c3f723af`

The v1.3.0 Capability Pack is now:
`CAMPAIGN_QUALIFIED`

This authorization permits Day-0 Actual Realization Preparation and pre-launch engineering only.

It does NOT authorize Day-1 launch or actual 1891+ simulation.

---

# B. Hard boundary — do not start history

The actual project worldline MUST NOT advance beyond the frozen Day-0 boundary.

Prohibited:

- no scheduler/tick advancement into 1891;
- no actual project event with effective historical time >= `1891-01-01T00:00:00`;
- no exploratory run of the official actual realization into the future;
- no seed shopping;
- no parameter/model-form shopping based on post-Day0 outcomes;
- no “try several official starts and choose the plausible one”;
- no Canonical Freeze;
- no Canonical Timeline generation;
- no modification of Foundational Canon;
- no modification of the frozen Day-0 hard state;
- no modification of HWS 3.5.0 Core;
- no requalification of v1.3.0 absent a concrete integrity defect.

Pre-launch validation may load, assemble, serialize, hash, checkpoint, restore, and inspect the Day-0 state, but may not advance the actual project clock into Day 1.

If a validator requires dynamic behavior, use only synthetic/non-project fixtures already allowed by the qualified package. Never use the official actual realization to peek at 1891+.

---

# C. Exact actual-realization seed rule — no discretion / no cherry-picking

The top-level actual-realization seed is precommitted by governance and MUST be derived exactly as follows.

UTF-8 seed material:

`ELBA_WORLD|EUROPE1890|DAY0_ACTUAL_REALIZATION|v1|114b8f2037a1194f2886c769df7efde7c890e14c2770341283a2a1b2b793055d|75a1eb96b2d0f3443e969dd1689abb960b4f925bcc16d34c99e41340c3f723af|ecc430c3c19d86261f85e1f6210f3e38e45778e7075c8e91bd4230797da6c458`

SHA-256 of that exact string:

`209f9ad86f254624378d1f416394f26fe702f6e4a3bd86ac03c685b80f490620`

This digest is the authoritative top-level realization seed identity.

If an integer seed is required, use the full 256-bit big-endian integer represented by the digest, or a documented deterministic sub-seed derivation from the digest. Do not truncate unless the consuming interface requires it; if truncation is required, document the exact rule and test it.

All subordinate draws must use deterministic semantic RNG addressing derived from:
- the authoritative top-level seed;
- stable domain/object/field identifiers;
- realization semantics version.

Roster order, file traversal order, actor insertion order, and machine/process scheduling must not alter results.

---

# D. Audit existing “seed” and “draw” artifacts before realization

The v1.3.0 package already contains artifacts such as:

- `initialization/DAY0_REALIZATION_SEED.json`
- `initialization/DAY0_INITIALIZATION_DRAW_TRACE.json`

Do NOT silently reinterpret old qualification/construction seeds as the official actual-project realization seed.

Classify every pre-existing seed/draw artifact explicitly as one of:
- qualification/construction;
- static initialization evidence;
- synthetic benchmark;
- actual-project realization.

Only the seed defined in Section C is the top-level actual-project realization seed unless an immutable project-authority artifact explicitly proves otherwise.

The frozen qualified Day-0 hard state must remain byte-identical. Do not redraw values already frozen into that hard state.

---

# E. Realization classification — not every uncertainty is “draw now”

Create a machine-readable:

`DAY0_ACTUAL_REALIZATION_CLASSIFICATION.json`

Every campaign-material uncertain or stochastic item must be classified into one of at least:

- `FIXED_FOUNDATIONAL_CANON`
- `FIXED_QUALIFIED_DAY0_HARD_STATE`
- `FIXED_PROJECT_AUTHORITY`
- `DRAW_ONCE_GLOBAL_LATENT`
- `DRAW_ONCE_ACTOR_RESIDUAL`
- `DRAW_ONCE_MODEL_FORM_SELECTION`
- `RETAIN_AS_ACTOR_EPISTEMIC_STATE`
- `RUNTIME_STOCHASTIC_PROCESS_NOT_PREDRAWN`
- `NON_CAMPAIGN_MATERIAL`
- `BLOCKED`

Rules:

1. Do not redraw Canon or qualified Day-0 hard-state fields.
2. Do not collapse actor-local epistemic uncertainty into omniscient truth.
3. Do not pre-draw the entire future sequence of wars, crises, shocks, discoveries, deaths, etc.
4. Runtime stochastic processes remain future-addressed RNG processes; only their seed identity/addressing rules are frozen now.
5. If model-form uncertainty remains genuinely qualified across several forms, select according to the existing qualified realization rule. Do not choose based on desired future behavior.
6. If the qualified pack already deterministically adjudicates a form, bind it; do not draw again.
7. If a campaign-material field requires a realization but v1.3.0 contains no qualified prior/rule, fail closed and report a qualification regression rather than inventing a new prior.

---

# F. Precommit realization policy before materializing draws

Create:

`DAY0_ACTUAL_REALIZATION_POLICY_PRECOMMIT.json`

It must specify, before materialization:

- realization semantics version;
- exact input artifact hashes;
- classification rules;
- deterministic RNG derivation/addressing;
- distribution sampling semantics;
- correlation handling;
- model-form selection semantics;
- actor residual semantics;
- epistemic-state preservation semantics;
- forbidden future-peek operations;
- serialization/canonicalization rules;
- failure semantics.

Hash and freeze this precommit artifact before producing realization outputs.

Do not modify the precommit policy in response to any simulated post-Day0 outcome, because no such outcome may be generated.

If an implementation bug requires a policy correction before launch, version the policy and preserve the superseded precommit with a machine-readable reason. Never overwrite it silently.

---

# G. Materialize the official Day-0 actual realization

Using only the campaign-qualified v1.3.0 uncertainty/parameter/model/agency/perception machinery and the precommitted seed/policy, produce an official loadable Day-0 realization.

At minimum produce:

1. `EUROPE1890_DAY0_ACTUAL_REALIZATION.json`
2. `EUROPE1890_DAY0_ACTUAL_REALIZATION_OVERLAY.json` if base+overlay architecture is used
3. `EUROPE1890_ACTUAL_REALIZATION_SEED.json`
4. `EUROPE1890_ACTUAL_REALIZATION_DRAW_TRACE.json`
5. `EUROPE1890_REALIZATION_INPUT_HASH_TREE.json`
6. `EUROPE1890_EXECUTION_IDENTITY.json`
7. `EUROPE1890_DAY1_LAUNCH_CONFIG.json`
8. `EUROPE1890_PRELAUNCH_CHECKPOINT` in the native supported checkpoint format
9. `EUROPE1890_PRELAUNCH_VALIDATION.json`
10. `EUROPE1890_NO_FUTURE_PEEK_ATTESTATION.json`
11. `EUROPE1890_PRE_SIMULATION_ARTIFACT_REGISTRY.json`

The artifact registry is a technical source for later project documentation; do not create the final narrative project dossier in this Work turn.

The materialized state must be at the frozen pre-Day1 point. It is the official experimental initial instance, not a simulation result and not a new Foundational Canon rewrite.

---

# H. Execution identity

Use HWS 3.5.0's existing execution identity semantics wherever applicable rather than inventing a conflicting identity system.

The final execution identity must bind at minimum:

- HWS 3.5.0 release SHA;
- Europe-1890 Capability Pack v1.3.0 SHA;
- Campaign Qualification Acceptance SHA;
- Foundational Canon / Day-0 authority hashes as resolved through the qualified pack;
- realization-policy-precommit hash;
- authoritative realization seed digest;
- realized parameter/model/actor overlay hash;
- Day-0 actor perception state hash;
- launch configuration hash;
- all campaign adapters/configuration hashes;
- RNG semantic version/addressing contract.

No mutable local path, wall-clock timestamp, account identity, machine hostname, or traversal order may determine historical outcomes.

Timestamps may exist as metadata but must not alter execution identity unless explicitly part of the defined protocol.

---

# I. Pre-launch validation

Run an adversarial pre-launch validation program.

Mandatory checks include:

1. exact v1.3.0 input SHA verification;
2. exact HWS 3.5.0 input SHA verification;
3. Campaign Qualification Acceptance SHA verification;
4. frozen Day-0 hard-state byte identity preserved;
5. Foundational Canon unchanged;
6. HWS Core unchanged;
7. top-level seed derivation exactly matches Section C;
8. repeated realization build from identical inputs produces byte-identical realized outputs;
9. roster/file traversal reorder does not alter realized actor residuals;
10. correlated priors preserve declared correlation semantics;
11. actor epistemic state remains actor-local;
12. no `INACCESSIBLE` belief is replaced with hidden true state;
13. model-form realization follows the qualified rule;
14. no campaign-material realization item remains accidentally unclassified;
15. checkpoint/restore yields the identical Day-0 state and execution identity;
16. serialization round-trip yields identical semantic state;
17. no actual project historical event at or after `1891-01-01T00:00:00`;
18. no actual project scheduler advancement into Day 1;
19. no code path has used future outcomes to select seed/parameters/forms;
20. Canonical Freeze remains `DISABLED`;
21. launch authorization remains `NOT_GRANTED`.

Include negative controls that intentionally:
- change the seed;
- alter a qualified input SHA;
- reorder RNG addresses incorrectly;
- substitute actor belief with true state;
- change one realized field after ExecutionID construction;
- advance one actual project tick into 1891.

All must be detected/fail closed.

---

# J. No seed shopping / no outcome selection

This is a hard project-governance rule.

The official realization is selected by the precommitted hash-derived seed and qualified realization semantics.

Do NOT:

- generate N official candidate seeds;
- inspect their 1891+ outcomes;
- choose a preferred trajectory;
- discard an “uninteresting” realization;
- tune parameters because a preview looks implausible;
- regenerate until a desired war/diplomatic/economic path appears.

If the official realization fails a PRE-LAUNCH structural/integrity test, fix the engineering defect without consulting future outcomes, rebuild deterministically under the same seed where semantics permit, and record the repair.

If a failure proves the qualified model itself is invalid, stop under the appropriate escalation condition. Do not solve a model defect by changing the official seed.

---

# K. Required sealed output

If all pre-launch checks pass, produce one immutable sealed package:

`ELBA_WORLD_EUROPE_1890_DAY1_LAUNCH_PACKAGE_v1.0.0.zip`

or the next semantically justified version.

Alongside it produce:

- detached deterministic Manifest;
- Packaging / Pre-Launch Audit;
- SHA-256 inventory;
- Continuation Checkpoint;
- concise Launch Readiness Report.

The package must be clean-staged and deterministically reproducible.

The archive must contain the authoritative Day-0 actual realization and all files required to start the first actual Detailed HWS run without further discretionary parameter selection.

Status:

`EUROPE-1890 DAY-1 LAUNCH PACKAGE READY`

The package may recommend:
`DAY-1 LAUNCH AUTHORIZED`

but MUST NOT self-grant it.

---

# L. Stop conditions

Stop only at:

1. `EUROPE-1890 DAY-1 LAUNCH PACKAGE READY`
2. `AUTHORIAL REALIZATION DECISION REQUIRED`
3. `QUALIFICATION REGRESSION FOUND`
4. `HWS CORE CHANGE REQUIRED`
5. `INPUT_NONCONFORMANT`
6. technical/quota interruption with a machine-resumable checkpoint

Ordinary implementation, schema, packaging, reproducibility, checkpoint, RNG-addressing, or validator defects are internal engineering work. Repair, retest, and continue.

If an irreducible author decision is genuinely required, aggregate all such items into ONE docket.

---

# M. Final governance boundary

Even after the sealed launch package is complete:

- do not start 1891;
- do not open Canonical Freeze;
- do not create the Canonical Timeline;
- do not generate final project narrative documentation.

Return the sealed Day-1 Launch Package and evidence to Main Governance.

Main Governance will independently review it.

Then the project will create the formal pre-simulation baseline/archive documentation.

Only after that archival freeze may the project author separately grant:

`DAY-1 LAUNCH AUTHORIZED`

Begin with input/hash preflight. Do not advance the actual project worldline.
