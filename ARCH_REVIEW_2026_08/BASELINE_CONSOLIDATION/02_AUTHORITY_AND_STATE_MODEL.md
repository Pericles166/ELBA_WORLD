# 02 — Authority and State Model

**Purpose:** document the existing authority/state model without choosing a new one  
**Temporal rule:** scope-correct later authority controls present-state queries; immutable historical snapshots retain their original truth

## 1. Four statement classes

### A — Design Intent

The reference dossiers define authority as both **scope-bound** and **time-bound**. Sealed bytes, snapshots, detached authority, governance overlays, current pointers, execution latches, Freeze decisions, and Canon releases are distinct artifact roles. A status word has no unlimited global meaning outside the artifact's time and scope.

### B — Governance Truth

A Governance Truth statement requires an authority basis appropriate to the decision: Project Author, delegated Main Governance, an accepted standing delegation, a hash-bound acceptance/qualification, or a later lifecycle artifact expressly consuming or superseding an earlier one.

### C — Runtime Reality

Runtime Reality is established through current config, active pointers, actual files, code paths, result manifests, and terminal latches. It may demonstrate that an event occurred, but it does not itself promote the event to Canon.

### D — Review Findings

Where local artifacts do not provide a complete supersession or authority edge, this review records the gap. It does not infer that a missing external authority does not exist.

## 2. Artifact roles

| Artifact role | Meaning | Present-state use |
|---|---|---|
| Immutable baseline/checkpoint snapshot | Exact state at creation time | Historical truth only unless a later authority designates it current |
| Sealed archive | Exact bytes and identity | Does not self-approve its status |
| Detached acceptance/authorization | Promotes or permits exact bound bytes in a stated scope | Controlling within that scope until consumed/superseded |
| Corrective addendum | Append-only change to an execution or governance graph | Does not rewrite predecessor bytes |
| Governance overlay | Interprets immutable raw output without mutating it | Later scoped interpretation |
| Current config/pointer | Operational binding used by local software | Current Runtime Reality; authority depends on its governance basis |
| Single-use authority | Permission for one bounded invocation | Issued state only; must be paired with consumption/terminal latch |
| Consumption/execution latch | Proof that a single-use authority or invocation was consumed | Prevents reuse; lifecycle truth |
| Result manifest | Technical execution outcome and disposition | Valid actual output may remain non-Canon |
| Freeze/Canon decision | Explicit promotion of a bounded actual-history scope | Establishes local Canon frontier |
| Terminal tranche state | Completion/stop state for a bounded sequence | Establishes execution frontier, not Canon |
| Evidence/installer snapshot | Time-scoped diagnostic record | Not a global current-state authority |

## 3. Historical baseline and checkpoint chain

### A — Design Intent

The archive families are deliberately separate:

- `PRE_SIMULATION_BASELINE` freezes facts known before the first valid 1891 execution.
- `PROJECT_STATE_CHECKPOINT` describes a later project/governance boundary.
- `ACTUAL_RUN / FREEZE_GATE` preserves execution and Canon qualification.

Higher version numbers across different families do not imply simple replacement.

### B — Governance Truth

1. The pre-simulation baseline package SHA `d65c1a4e…a838d` was later accepted/frozen by a detached acceptance included in the January checkpoint ZIP.
2. The January checkpoint ZIP SHA `ff776ad6…1f89a4` was created with status `COMPLETE_PENDING_PROJECT_AUTHOR_CHECKPOINT_ACCEPTANCE`.
3. A later local January Freeze decision binds that exact checkpoint ZIP and references checkpoint acceptance SHA `876adebd…e5687a`; the decision then grants scoped January Canon.
4. The detached checkpoint-acceptance bytes named by that SHA were not found in the three-file reference set or current workspace. Later formal decisions attest to and bind the acceptance; archival byte completeness remains a provenance question.

### C — Runtime Reality

The reference checkpoint records the January actual boundary, one tick, 22 events, 21 contributions, January Canon pending, February unauthorized, Windows qualified, and hwsctl v1.0 qualified. Those values are correct for its generation scope, not the current workspace boundary.

### D — Review Findings

- The standalone checkpoint DOCX and ZIP-embedded checkpoint DOCX have different package bytes but identical normalized visible text.
- The standalone pre-simulation DOCX is a later human-readable derivative of the frozen embedded copy: two visible lines differ (`美国USA与CSA` clarification and spacing in a heading).
- The three-file reference set does not contain the checkpoint-level detached manifest/SHA inventory/packaging audit named by its README. Classification is limited to `NOT_PRESENT_IN_THREE_FILE_REFERENCE_SET`.

## 4. Authority chronology

| Local time | Event | Governance effect |
|---|---|---|
| 2026-08-13 | HWS 3.5.0 accepted against exact sealed SHA | Frozen authoritative Core; does not authorize a campaign or Canon |
| 2026-08-14 | Pre-simulation baseline accepted/frozen | Immutable authority for pre-first-run facts |
| 2026-08-14 | Capability 1.3.1 / Launch 1.0.2 corrective chain | Updates executable graph without rerolling Day-0 realization |
| 2026-08-14 | Run 001 Attempt 3 | One valid January actual output; launch/attempt authorities consumed |
| 2026-08-17 13:57 | January checkpoint generated | Pending checkpoint acceptance; January Freeze candidate ready, not Canon |
| 2026-08-17 16:51 | January Freeze decision | January scoped Canon granted; checkpoint bound; continuation still separate |
| 2026-08-17 17:50 | Main Governance standing delegation | Establishes delegated operating scope |
| 2026-08-17 23:07 | February official result | Valid actual February output |
| 2026-08-18 00:01 | February Freeze decision/live-state | Canon frontier advances through February |
| 2026-08-18 10:12–11:47 | EHS, Source Ecology, EHRP activation sequence | Historiographical/research systems active in stated scopes |
| 2026-08-18 12:53 | Project Author tranche workflow decision/addendum | Bounded multi-month author-interaction model authorized |
| 2026-08-18 13:50–14:24 | Parent tranche and six child executions | March–August actual execution reaches terminal pass, pending review/Canon |
| 2026-08-18 and 2026-08-20 | Canon-delivery import attempts | Local traces end before post/import-result evidence; no local Canon advance |

## 5. Independent state clocks

The architecture does not have one authoritative `current month`.

| Clock | Reconciled local state | What it means |
|---|---|---|
| Actual execution frontier | `1891-08-31T24:00:00` | Latest completed actual output; non-Canon |
| Local Canon frontier | `1891-02-28T24:00:00` | Latest locally frozen Canon boundary |
| Governance artifacts present locally | Governance 41 files; HWS/governance 27 files at Phase 1B | Availability, not automatic priority |
| EHS epistemic/research frontier | Canon through February; H0=0, H1=8, H2 pending | Evidence/research maturity, not execution |
| Tranche review | `TERMINAL_PASS`, `STOP_FOR_MAIN_GOVERNANCE_TRANCHE_REVIEW` | Execution complete; review and Canon pending |
| Control Center display | Canon February plus March–August completed/waiting review | Static interpretation of v1.2.0 source; GUI not run |
| Historical snapshot clocks | pre-run, January, February, activation, installer/qualification times | Immutable evidence for their own time |

## 6. Current authority chain

### January to February Canon

```text
Pre-simulation baseline + detached acceptance
  -> corrected Capability/Launch execution graph
  -> January single-use authority
  -> consumed latch + valid result
  -> January scoped Freeze/Canon decision
  -> February single-use authority
  -> consumed latch + valid result
  -> February scoped Freeze/Canon decision
  -> HWS current config / canonical_1891_02
```

### March–August actual execution

```text
Standing delegation
  -> Project Author tranche workflow decision
  -> standing-delegation addendum v1.1 + tranche SOP + architecture v3.1
  -> parent bounded authority
  -> six deterministically derived child authorities/jobs
  -> six authority-consumption and execution latches
  -> six valid actual results
  -> TRANCHE_STATE TERMINAL_PASS
  -> STOP_FOR_MAIN_GOVERNANCE_TRANCHE_REVIEW
```

No item in the second chain locally promotes March–August to Canon.

### EHS and Source Ecology

```text
Project Author EHS activation authority
  -> EHS/current
  -> Source Ecology activation authority/evidence/pointer
  -> EHRP pilot package/evidence/pointer
  -> research evidence advance only
```

EHS does not change the Canon frontier or simulation semantics.

## 7. Lifecycle interpretation of status declarations

| Family | Current disposition |
|---|---|
| Pre-simulation `0 tick / NOT_STARTED / NOT_GRANTED` | Correct immutable pre-run snapshot |
| January checkpoint `January NOT_GRANTED / February NOT_AUTHORIZED` | Correct checkpoint-generation snapshot; stale as a global present-state claim |
| January global production live-state | Stale present-state declaration |
| February live-state mirrors | Canon section current; execution count, General History, GUI 1.0.3, and March fields stale |
| EHS/current and EHS research pointers | EHS identity and February epistemic boundary current; March execution fields stale |
| Source Ecology/EHRP internal pending-activation files | Immutable release/preactivation snapshots, operationally followed by active pointers |
| Parent/child `ACTIVE_SINGLE_USE` authority files | Historical issued state; consumption and terminal latches prevent current reuse |
| Official-run inputs/results/install evidence | Time-scoped evidence, not global current-state authority |
| Controller bundled January defaults | Dormant fallback snapshots; present only as fallback risk |

The Phase 1B strict, case-insensitive declaration scan identified 318 unique text files. Its exact path set is retained in the Phase 1B JSON and is not duplicated here.

## 8. External authority reconciliation boundaries

### D — Review Findings

The local workspace is insufficient to close three authority questions:

1. **March–August Canon delivery:** two attempts reference the same `.elbacanon` SHA but contain only `PRE_*` and `CONFIG_BEFORE` evidence; the package is not currently local. Status: `EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED`.
2. **EHS pause versus tranche authorization:** March execution is factual, but no explicit local supersession edge resolves the generic EHS pause wording against the later bounded tranche decision. Status: `EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED` for legal semantics only.
3. **EHRP activation authority:** active pointer and PASS evidence exist, while a standalone activation-authority artifact was not found locally. Status: `EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED`.

No conclusion is made that any external authority is absent, invalid, or ineffective.

## 9. State-query contract observed in software

### C — Runtime Reality

- hwsctl config binds Canon February and exact paths/hashes.
- tranche state provides actual March–August completion and review stop.
- EHS pointers provide active package identities and research status.
- Control Center v1.2.0 reads these surfaces separately and suppresses the superseded January/February General History drafts.
- Control Center does not use stale EHS March flags to determine tranche completion.

### D — Review Finding

The workspace has no single aggregate artifact proven to supersede every current-state field across Governance, HWS, EHS, tranche, and Control Center. Correct state requires composition by artifact role, time, scope, and lifecycle.

## 10. Decisions not made here

This document does not decide:

- whether a later external Canon authority is valid;
- whether the EHS pause was legally lifted;
- which future aggregate state contract should be used;
- whether missing detached acceptance/provenance bytes require archival action;
- whether current controller bytes are qualified.

**PHASE 2 COMPLETE — NO REMEDIATION PERFORMED**
