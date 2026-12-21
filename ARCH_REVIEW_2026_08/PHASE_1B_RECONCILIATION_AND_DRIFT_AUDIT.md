# ELBA WORLD — Phase 1B Reconciliation and Controller Drift Audit

**Review:** ELBA WORLD ARCHITECTURE REVIEW 2026-08  
**Phase:** PHASE 1B — AUTHORITY RECONCILIATION AND CONTROLLER DRIFT FORENSICS  
**Audit mode:** READ-ONLY STATIC FORENSICS  
**Workspace:** `D:\ELBA_WORLD`  
**External supporting source:** read-only legacy validated origin `D:\HWS` where explicitly identified  
**Remediation:** NONE

## 1. Audit boundary

The audit used file enumeration, static text/JSON parsing, SHA-256, ZIP streaming, source diff and filesystem timestamps. Embedded issued/effective/generated timestamps take precedence over filesystem modification time; mtime is corroborating evidence only.

No HWS, EHS, Governance or Canon artifact was modified. No simulation, official run, GUI, project executable, requalification or dependency installation was performed.

## 2. Task A — Independent state clocks

No single `current_month` field is used. The following clocks are independent.

| Clock/state surface | Reconciled local state | Evidence and boundary |
|---|---|---|
| Actual execution frontier | `1891-08-31T24:00:00`; not Canon | Tranche `TERMINAL_PASS`; six March–August outputs plus February output are `VALID_ACTUAL_OUTPUT_PENDING_FREEZE_GATE`; `canon_granted=false` |
| Local Canon frontier | `1891-02-28T24:00:00` | Live hwsctl config points to `canonical_1891_02`; February Main Governance decision grants scoped freeze; no local 1891-08 Canon state exists |
| Governance artifacts present locally | Governance 41 files plus HWS/governance 27 files | `Governance/Tranches/1891_03_08` and `Archive/CanonicalReleases/1891_03_08` contain zero files |
| EHS epistemic/research frontier | Canon through 1891-02; EHS 1.0.0, Source Ecology 1.0.0 and EHRP pilot 1.0.0 active/qualified | H0 public evidence 0; H1 institutional episodes 8; H2 waits for future Canon; mature General History is `NONE` |
| Tranche review state | `TERMINAL_PASS` and `STOP_FOR_MAIN_GOVERNANCE_TRANCHE_REVIEW` | Six of six months completed; AI Review ZIP exists; Freeze/Canon and post-tranche EHS delta are not locally present |
| Control Center displayed/current state | Static code path would display Canon February separately from March–August completed/pending review | Installed EXE is 1.2.0; GUI was not launched. Current code reads hwsctl Canon, tranche state and EHS identities separately |
| Stale historical snapshots | January global live-state; stale subfields in February live-state and EHS pointers; consumed single-use authorities; dormant fallback defaults | These remain as immutable evidence/history but must not be treated as one current-state source |

### 2.1 Actual execution frontier

`HWS/official_tranches/tranchectl/ELBA1890_TRANCHE_1891_03_08_001/TRANCHE_STATE.json` records:

- tranche period `1891-03` through `1891-08`;
- `status=TERMINAL_PASS`;
- six completed children;
- `current_month=1891-08`;
- `current_stage=STOP_FOR_MAIN_GOVERNANCE_TRANCHE_REVIEW`;
- final event count 194;
- `canon_granted=false`;
- Canon boundary unchanged at February.

All seven local official `RESULT.json` files pass. Their local times are February `23:07:34`, March `13:54:33`, April `13:58:26`, May `14:03:04`, June `14:08:53`, July `14:16:01`, and August `14:24:03` on 2026-08-17/18. These establish actual execution, not Canon.

### 2.2 Local Canon frontier

`HWS/config/hwsctl/europe1890.json` binds the Canon boundary to February and names the four-file `HWS/sources/canonical_1891_02` set. Its current SHA-256 is:

```text
e0c395bc146e2922b321cc0eda426293c708a699db7042c3591f8360750daf52
```

The same bytes appear in the February publication sync, both later Canon-import `CONFIG_BEFORE` snapshots, and the tranche start identity. The file's 2026-08-20 mtime therefore does not establish a newer Canon.

The February Freeze decision is `FINAL`, grants Canon and has SHA-256:

```text
17d353c44ff1591d494d9ec4cdd91d91d64dcad14669fb551418a48296bd52e1
```

Its statement that the decision does not itself authorize March is a scoped authority limitation, not a stale factual assertion.

### 2.3 Local governance inventory

```text
Governance/                         41
  root                               7
  Methodology/EHS_v1.0.0             8
  Methodology/EHS_Source_Ecology     9
  Methodology/Tranche                4
  Monthly/1891_02                   11
  RunPackages/Imported               2

HWS/governance/                     27
  root qualifications/authorities   12
  monthly authority                  1
  hwsctl execution latches           7
  authority-consumption latches      7
```

The local workspace has no post-tranche review, Freeze decision, Canon release or EHS delta for `1891_03_08`.

### 2.4 EHS epistemic frontier

EHS remains epistemically attached to February Canon even though actual execution is at August. Active EHS identity is not stale; only its operational March annotations are stale.

Current research state:

- EHS 1.0.0 active;
- Source Ecology 1.0.0 active;
- EHRP 1891-01/02 pilot active and qualified;
- H0 public evidence: 0;
- H1 institutional episodes: 8;
- H2: future-Canon dependent;
- RQ1–RQ3: watching/no advance;
- RQ4: watching with provisional H1 signal;
- mature General History: `NONE_NO_MATURE_SYNTHESIS`.

The pilot advances evidence/research state only. It does not advance Canon or actual execution.

### 2.5 Tranche review state

The review package under `Exports/AI_Review` exists and the parent/child authority and latch chain is complete. Local state stops before Main Governance review. Empty March–August Governance/Archive directories agree with that stop.

This audit does not infer that an external review or authority is absent. It records only that no completed local post-tranche binding is present.

### 2.6 Control Center display state

Static code inspection, without launching the GUI, shows that Control Center 1.2.0 separately reads:

- hwsctl Canon status;
- tranche terminal/review status;
- EHS and Source Ecology identity pointers;
- superseded General History disposition.

With current files it would display February Canon and a separate review badge for March–August completed output awaiting Canon. It does not read the stale `March NOT_EXECUTED` annotation inside the EHS pointer for display gating. It hides the January/February General History drafts superseded by EHS.

Current EXE:

```text
HWS/apps/HWSControlCenter/current/HWSControlCenter.exe
ProductVersion 1.2.0
SHA256 5b6ce69daaa1f7e228651e3bab0b21f207360e340c0202d7367d408ecbfad4ed
```

## 3. Authority and supersession reconciliation

### 3.1 Local authority chain

```text
January Project Author Freeze
  -> Main Governance Standing Delegation
  -> February single-use authority
  -> consumed authority latch + execution latch
  -> February RESULT
  -> February Main Governance Freeze decision
  -> February live-state + hwsctl config + canonical_1891_02

EHS activation authority
  -> EHS/current
  -> EHS supersession/disposition
  -> Source Ecology activation authority + pointer
  -> EHRP pilot package + pointer

Standing Delegation base
  -> Project Author tranche workflow decision
  -> Main Governance addendum v1.1
  -> Tranche SOP + Architecture addendum v3.1
  -> parent tranche authority
  -> six child authorities
  -> authority-consumption and execution latches
  -> six RESULT records
  -> TRANCHE_STATE TERMINAL_PASS / review stop
```

The base Standing Delegation remains active except for clauses explicitly amended by v1.1. Architecture v3.1 supersedes v3.0 only for cadence/UI and retains EHS epistemology. EHS disposition expressly supersedes Monthly Loop v1, the old prose standard and both January/February General History drafts.

### 3.2 Authority timeline

| Local/effective time | Event |
|---|---|
| 2026-08-17 16:51 | January Freeze decision |
| 2026-08-17 17:50 | Standing Delegation |
| 2026-08-17 18:42 | January production-root live snapshot/migration |
| 2026-08-17 22:21 | February authority issued |
| 2026-08-17 23:07 | February result |
| 2026-08-17 23:35 / 2026-08-18 00:02 | February live state generated and published |
| 2026-08-18 10:12 / 10:37 | EHS authority effective and pointer activated |
| 2026-08-18 11:10 | Source Ecology pointer activated |
| 2026-08-18 11:47 | EHRP pointer activated |
| 2026-08-18 12:53 | Project Author tranche decision and addendum effective |
| 2026-08-18 13:40 | Tranche methodology and Control Center 1.2 installed |
| 2026-08-18 13:50 | Parent tranche armed |
| 2026-08-18 14:24 | Tranche completed and stopped for review |
| 2026-08-18 16:50 | First incomplete Canon-delivery import evidence |
| 2026-08-20 19:04 | Second incomplete Canon-delivery import evidence |

## 4. State-declaration inventory

### 4.1 Search corpus

The plain-text corpus includes workspace `*.json`, `*.md`, `*.txt`, `*.yaml`, `*.yml` and `*.toml`, excluding:

- `HWS/envs/**`;
- Control Center `bin/**` and `obj/**`;
- `ARCH_REVIEW_2026_08/**` to prevent self-matching.

Executables, DLLs and DOCX files were not treated as searchable declaration text.

Broad lexical expression:

```text
CURRENT|ACTIVE|CANON|NOT_EXECUTED|NOT_AUTHORIZED|NOT_GRANTED|PENDING|
PAUSE|TERMINAL|AUTHORIZED|EXECUTED|SUPERSED|CONSUMED|FINAL|QUALIFIED
```

Broad candidates: 805 files.

Strict declaration expression:

```text
CURRENT_LIVE_STATE|ACTIVE_CURRENT|ACTIVE_SINGLE_USE|CANON_FROZEN|
NOT_EXECUTED|NOT_AUTHORIZED|NOT_GRANTED|PAUSED_NOT_AUTHORIZED|
TERMINAL_(PASS|STOP)|VALID_ACTUAL_OUTPUT_PENDING|
IMMUTABLE_OFFICIAL_ACTUAL_OUTPUT_PENDING|SUPERSEDED_(METHOD|PROSE|HISTORIOGRAPHICAL)|
CONSUMED_FOR_SINGLE_INVOCATION|QUALIFIED_PENDING_LOCAL_ACTIVATION|
CURRENT_(EHS_)?STATE|CURRENT_METHODOLOGY|FINAL_(MAIN_GOVERNANCE|PROJECT_AUTHOR)
```

Both expressions were applied case-insensitively. Strict declaration files: **318 unique paths**. The JSON companion contains the exact normalized path inventory. Distribution:

| Family | Count | Role |
|---|---:|---|
| Seven official-run `input_extracted` trees | 126 | Immutable input snapshots |
| HWS source/canonical snapshots | 32 | Source and Canon snapshots |
| EHS activation evidence | 18 | Time-scoped evidence |
| Control Center install evidence | 16 | Time-scoped diagnostics/status |
| Official-run authority/result files | 14 | Issued authority and result evidence |
| Official-run output state/checkpoint | 14 | Raw actual output pending Freeze |
| Canon publication sync | 11 | February sync evidence |
| HWS governance root | 9 | Authorities and qualifications |
| EHS release root | 7 | Release/methodology state |
| Governance methodology | 7 | Active/superseded methodology |
| Execution latches | 7 | Consumed/terminal lifecycle |
| Authority-consumption latches | 7 | Single-use authority consumed |
| Controller defaults/docs | 6 | Dormant fallback/control definitions |
| Canon-delivery import evidence | 6 | Two incomplete pre-import traces |
| Tranche child authorities | 6 | Immutable issued-state |
| Production-root migration evidence | 6 | Historical migration state |
| Governance root | 5 | Live/Freeze/methodology state |
| EHRP pilot | 5 | Research/pilot state |
| Governance February Monthly | 4 | Canon/replay/live evidence |
| Source Ecology release | 3 | Preactivation and authority state |
| EHS pointers | 2 | Active identity pointers |
| Tranche root | 2 | Parent authority and terminal state |
| History timeline | 2 | January/February Canon history |
| HWS live config | 1 | Active local Canon binding |
| Monthly authority | 1 | February issued authority |
| EHS current root | 1 | Active EHS identity pointer |
| **Total** | **318** | — |

Archive/container supplement, outside the 318 plain-path count: seven `.elba/.elbacanon` files with three unique contents. Three copies of the tranche `.elba` share SHA `5d8d…`; the February imported `.elba` contains its active single-use authority; three `FEBRUARY_CANON_DRY_TEST.elbacanon` files are test snapshots. Archive members are counted at package level rather than duplicated into the plain-path total.

## 5. Stale declaration dispositions

| Artifact/surface | Still-current portion | Stale or lifecycle-limited portion | Disposition |
|---|---|---|---|
| `Governance/ELBA_WORLD_CURRENT_PRODUCTION_LIVE_STATE_v1.0.json` | Historical January migration snapshot only | Global `CURRENT`, February `NOT_EXECUTED` | `STALE_HISTORICAL_SNAPSHOT` as present-state source |
| February live-state, root and Monthly mirrors | February Canon boundary remains valid | actual count 2; March not executed/authorized; GUI 1.0.3; February General History current | `PARTIALLY_STALE_CURRENT_DECLARATION` |
| `EHS/current.json` | EHS identity/version active | March `NOT_AUTHORIZED/NOT_EXECUTED`; generic pause annotation needs legal reconciliation | Factually stale March subfields; pause semantics external reconciliation |
| Source Ecology pointer | Active identity valid | March not executed annotation | Partially stale |
| EHRP pointer | Active/qualified research identity valid | March not executed annotation | Partially stale |
| Source Ecology/EHRP internal manifests/status | Immutable package state | `QUALIFIED_PENDING_LOCAL_ACTIVATION` superseded operationally by active pointers | Preactivation snapshots, not defects |
| February parent/child authority files | Authentic issued authority | `ACTIVE_SINGLE_USE` is no longer currently admissible after consumption | Historical issued-state; latches control lifecycle |
| Official-run, qualification, migration and installer evidence | Authentic evidence at generation time | Incidental CURRENT/ACTIVE/NOT_AUTHORIZED text is not global current state | Time-scoped snapshot |
| Controller fallback defaults | Historical bootstrap baseline | January Canon if silently used after live config loss | Dormant fallback risk |
| Old methodology documents | Provenance/history | Superseded clauses where explicit | Apply EHS/v3.1 supersession edges, not filenames alone |

Key control-surface bindings:

| Path | Local mtime | SHA-256 | Reconciliation |
|---|---|---|---|
| `Governance/ELBA_WORLD_CURRENT_PRODUCTION_LIVE_STATE_v1.0.json` | 2026-08-17 18:42:30 | `6ccca4a97fe0c32a63f6d5f2b96d02a685d5285133e28a38fac38692ccc87590` | January historical snapshot |
| `Governance/ELBA_WORLD_LIVE_STATE_1891_02_CANON_v1.0.json` | 2026-08-18 00:01:58 | `d696a4c5fbb686feba7308b8bc9b4477cd4c2e93324334cb04107d72209c6b05` | February Canon valid; later fields partially stale |
| `EHS/current.json` | 2026-08-18 10:37:27 | `e46c89c3da1d1cfa9fe8853feffdf1fe837491b6b60699a0b16d8032de8374e6` | Identity active; March annotation stale |
| `EHS/state/source_ecology_current.json` | 2026-08-18 11:10:18 | `1705fa30efbd509204cdba033473df7211aaf5aef453e8a327a830ec8a3dd14b` | Identity active; March annotation stale |
| `EHS/state/ehrp_1891_01_02_current.json` | 2026-08-18 11:47:29 | `423266ca32d58fce5caa1f5272e36b2ce1460e2a49308f48c461420b7891fa4b` | Research identity active; March annotation stale |
| Project Author tranche decision | 2026-08-18 13:40:29 | `5b936557be36b6a3d7511ec7a74a80ba815fc732a7ee9a477824ea5a3a4f80ac` | Later bounded execution authority |
| Parent tranche authority | 2026-08-18 13:50:50 | `0a454f3cc5d9239737b57af63d92debaab196cd6eebe9a1925e91234bc3c890f` | Issued and consumed lifecycle |
| Terminal tranche state | 2026-08-18 14:24:42 | `1542f96a8fbdbab5e2d381fcb645883bb834f0ef4a13bd76ffc83cc98db7d27e` | Actual through August; pending review/Canon |

## 6. External authority reconciliation required

Two evidence directories refer to the same delivery filename and SHA:

```text
ELBA_WORLD_1891_03_08_CANON_DELIVERY_v1.0.elbacanon
SHA256 550c9806...f1010f2

HWS/evidence/canon_delivery_import/import_20260818_165057
HWS/evidence/canon_delivery_import/import_20260820_190418
```

Each directory contains only `PACKAGE_SHA`, `PRE_STATUS`, `PRE_DOCTOR`, `PRE_REPLAY` and `CONFIG_BEFORE` evidence. Neither contains `POST_*`, `IMPORT_RESULT` or a completed evidence ZIP. The delivery package itself is not in the workspace; both target directories are empty; current config remains byte-identical to February.

Disposition:

```text
EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED
```

This does not assert that an external authority or completed external process does not exist.

Other authority-boundary cases with the same disposition:

- An independent EHRP activation authority artifact is not locally visible even though the active pointer and PASS evidence are present.
- The later tranche chain proves bounded execution occurred, but no explicit local edge states that it legally revokes every generic EHS Project Author pause clause. March `NOT_EXECUTED` is factually stale; the pause-lift legal semantics require external reconciliation.

## 7. Task B — Controller drift baseline

### 7.1 Cryptographic baseline

| Attribute | Qualified | Current |
|---|---:|---:|
| Managed payload files | 41 | 40 |
| Inventory SHA-256 | `b7687b15acbba58c0934db918530048357323dc243bf71b6c25d3742f2e909a3` | `a2a1a08440607eaa119efbbf79e84687c22dbd63a6de4b0d9c7c0695a93e8f7d` |
| Actual-vs-inventory hash mismatches | 0 | 0 |
| Added | — | 0 |
| Removed | — | 1 |
| Modified | — | 4 |
| Unchanged | — | 36 |

Qualification evidence ZIP:

```text
HWS/evidence/qualification/HWSCTL_V1_1_OFFICIAL_MODE_ACTIVATION_EVIDENCE.zip
SHA256 69432ca2740ac31b724390938117013f5f98e90c50554d5f52ea2c3ec348f014
```

The ZIP inventory is byte-identical to `D:\HWS\controller\hwsctl\PROJECT_INVENTORY.json`. All 41 source files in that read-only legacy validated origin match the qualification inventory. Those hash-authenticated bytes were therefore used for textual before/current comparison. The legacy source is external to the `D:\ELBA_WORLD` workspace and is identified as supporting evidence, not as a current runtime root.

The active `.pth` points to:

```text
D:\ELBA_WORLD\HWS\controller\hwsctl\src
```

Thus runtime imports the current 40-file payload.

## 8. Modified and removed controller files

| File | Bytes before → current | Text diff | Static semantic effect | Evidence classification |
|---|---:|---|---|---|
| `src/hwsctl/official_policy.py` | 23,037 → 22,268 | 0 added / 13 removed | Removes activation-authority load, exact hash/status/issuer validation and prerequisite evidence; also removes `activation_authority_sha256` from newly emitted qualification data | `POTENTIAL_MATERIAL_CHANGE` |
| `src/hwsctl/doctor.py` | 4,086 → 3,982 | 0 / 1 | Removes activation-authority existence/hash/status check from governance diagnostics | `CONFIRMED_DEFECT` |
| `src/hwsctl/bootstrap.py` | 3,284 → 3,050 | 0 / 4 | `hwsctl init` no longer installs bundled activation authority | `NONMATERIAL_CHANGE` for an already provisioned production root |
| `src/hwsctl/defaults/europe1890.json` | 5,310 → 5,069 | 2 / 4 | Removes activation-authority path/hash from fallback config; live config still contains them | `NONMATERIAL_CHANGE` for the present live config |
| `src/hwsctl/defaults/official_mode_activation_authority_v1.0.json` | 2,002 → absent | Removed | Removes bundled authority copy; a matching Governance copy remains | `NONMATERIAL_CHANGE` for the present root; also inventory drift |

Admission call path:

```text
jobs.execute_job
  -> validate_official_job
    -> validate_official_authority_document
      -> verify_governance_prerequisites
```

The qualified version rejects admission when activation authority is missing, hash-mismatched, incorrectly issued or in an invalid state. Current `official_policy.py` no longer evaluates that prerequisite. This statically enlarges the set of states that can pass official admission. It changes the governance admission surface, not HWS Core numerical tick code.

Unchanged execution-related files include `execution.py`, `jobs.py`, `runtime.py`, `child/one_month_runner.py`, replay/compare, qualification, schemas and tests. No source drift was found in HWS tick calculation, child runner, one-shot latch or replay algorithms within this 41→40 change.

## 9. Doctor drift detection

Doctor cannot detect controller source drift: `CONFIRMED_DEFECT`.

- Qualified and current doctor do not read `PROJECT_INVENTORY.json`.
- They do not hash the controller source tree.
- They do not compare the qualification artifact's `policy_module_sha256` with live `official_policy.py`.
- Current doctor also removes activation-authority checking.
- Official-mode qualification checking is limited to artifact presence, classification, controller version and enabled flag.
- The live config has no `hashes.official_mode_qualification` binding.

Consequently doctor can report PASS while the live policy hash is `b936785e…` and the qualification binds `2e767956…`. Production migration evidence records exactly that diagnostic blind spot: source preflight included activation-authority checks, target doctor omitted them, and target doctor still passed.

## 10. Qualified successor and rebinding evidence

No automatic successor clause was found.

- Qualification binds controller version 1.1.0 and policy hash `2e767956…`.
- Its latch binds that exact qualification artifact.
- Activation authority authorizes a specified v1.0→v1.1 capability, not arbitrary later bytes retaining version 1.1.0.
- Standing Delegation lists material controller/execution-profile change as a requalification trigger.
- Authority amendment language requires explicit hash-bound governance and prohibits silent expansion/reduction.
- Reuse of frozen v1.0 execution semantics is not a successor-byte authorization.

Disposition: `PROVENANCE_UNRESOLVED`.

Search scope:

- `D:\ELBA_WORLD`: 54 readable archives, 6,105 members;
- legacy `D:\HWS`: 38 readable archives, 6,289 members;
- current inventory/policy/doctor/bootstrap/default hashes in successor qualification or rebinding evidence: zero matches.

Later clean-production, localization, February and tranche authorities bind versions or earlier qualification/environment hashes, but do not bind the current source inventory or policy bytes. This establishes only that no matching evidence was found in the searched corpus; it does not declare that external authority is nonexistent.

## 11. Migration and installer provenance

| UTC time | Evidence |
|---|---|
| 2026-08-17 10:15:36–10:15:58 | Qualified 41-file v1.1 staged/activated in legacy origin; zero-tick qualification completed |
| 2026-08-17 10:15:56 | Qualification artifact bound policy SHA `2e767956…` |
| 2026-08-17 10:42:02.115–10:42:02.137 | Current 40 payload files created/written; all four modified files fall in this window |
| 2026-08-17 10:42:02.839 | Production-root migration authority written |
| 2026-08-17 10:42:03 | `.pth` bound to target source |
| 2026-08-17 10:42:30 | Target doctor/replay and clean-environment qualification recorded PASS |

Migration evidence describes a source `D:\HWS`, target `D:\ELBA_WORLD`, source-not-modified, zero-tick relocation/integrity process. It does not contain a 41→40 change manifest, rationale for removing the activation guard, current inventory hash, current policy hash or exact qualified-successor declaration. Later Control Center installers do not explain the controller source change.

## 12. Evidence classifications

| ID | Classification | Finding |
|---|---|---|
| B-CTRL-001 | `CONFIRMED_DEFECT` | Active controller bytes differ from the qualified 41-file payload while version and QUALIFIED flags remain unchanged and runtime loads the drifted source |
| B-CTRL-002 | `POTENTIAL_MATERIAL_CHANGE` | Removing the activation-authority prerequisite statically broadens official admission states |
| B-CTRL-003 | `CONFIRMED_DEFECT` | Doctor does not validate source inventory or live policy hash and cannot detect the drift |
| B-CTRL-004 | `NONMATERIAL_CHANGE` | Bootstrap/default/resource deletion does not alter the already provisioned root's HWS execution engine, though it changes init/fallback behavior |
| B-CTRL-005 | `PROVENANCE_UNRESOLVED` | Timing aligns with production-root migration, but no exact transformation record or successor rebinding was found |
| B-CTRL-006 | `NONMATERIAL_CHANGE` | Thirty-six files, including execution, jobs, runtime, runner, replay and schemas, are byte-identical |

## 13. Complete 41-file forensic table

`same` is not used below: unchanged current SHA values are repeated explicitly.

| Path | Status | Qualified SHA-256 | Current SHA-256 | Qualified mtime UTC | Current mtime UTC |
|---|---|---|---|---|---|
| `.gitignore` | UNCHANGED | `40caf1bb2cb166b7c487f7ab70149247a8d52fcb7952edc0dcdb41c830843790` | `40caf1bb2cb166b7c487f7ab70149247a8d52fcb7952edc0dcdb41c830843790` | 10:15:37.006 | 10:42:02.115 |
| `ARCHITECTURE.md` | UNCHANGED | `0eff189d135e414e18db7d6ffa2793ffe6b80bb692b531dba5faa27eaa4fa377` | `0eff189d135e414e18db7d6ffa2793ffe6b80bb692b531dba5faa27eaa4fa377` | 10:15:37.006 | 10:42:02.115 |
| `examples/noncanonical_run_example.json` | UNCHANGED | `dd942a68a0a1b3d4f1cd4b429ccc35ebc2e9b02b8ed24ed3cf28728d10df5bb1` | `dd942a68a0a1b3d4f1cd4b429ccc35ebc2e9b02b8ed24ed3cf28728d10df5bb1` | 10:15:37.007 | 10:42:02.118 |
| `examples/replay_current.json` | UNCHANGED | `f4b31a9c7af0800f778c8b6e1a790d70d52463a7772ab187c305e02bc2c3c053` | `f4b31a9c7af0800f778c8b6e1a790d70d52463a7772ab187c305e02bc2c3c053` | 10:15:37.008 | 10:42:02.119 |
| `pyproject.toml` | UNCHANGED | `65526538e6a6ae47827415c7e0eed960fcca6001d029213d2246c27c9fc9596f` | `65526538e6a6ae47827415c7e0eed960fcca6001d029213d2246c27c9fc9596f` | 10:15:37.008 | 10:42:02.119 |
| `README.md` | UNCHANGED | `a169ee32665e47b3c785bfb2fa97b6f8acc484b467f5c05aaa414f37232ed801` | `a169ee32665e47b3c785bfb2fa97b6f8acc484b467f5c05aaa414f37232ed801` | 10:15:37.006 | 10:42:02.117 |
| `scripts/README.md` | UNCHANGED | `4640ea9ee974f7fab83432b7c58eabcf92428afa35f1f50b513a489fcc91d0fd` | `4640ea9ee974f7fab83432b7c58eabcf92428afa35f1f50b513a489fcc91d0fd` | 10:15:37.008 | 10:42:02.119 |
| `src/hwsctl/__init__.py` | UNCHANGED | `2c6550c83b1689f7400a8eeacedc1bf115961ddb3513bb90f99a83f12023cb0e` | `2c6550c83b1689f7400a8eeacedc1bf115961ddb3513bb90f99a83f12023cb0e` | 10:15:37.009 | 10:42:02.122 |
| `src/hwsctl/__main__.py` | UNCHANGED | `935a1c1166b0c1ea35a82256345000bf2c73ded718d77773bc27a71ecce28f7d` | `935a1c1166b0c1ea35a82256345000bf2c73ded718d77773bc27a71ecce28f7d` | 10:15:37.009 | 10:42:02.122 |
| `src/hwsctl/bootstrap.py` | MODIFIED | `bfe0da7b02c6034b07dfaf21b71710e03dfba596040b5d22506dec1cbf888dbd` | `9f820788b1b5f0e0705695530403d2177674457f9c81df3c9db250c6ff29a728` | 10:15:37.009 | 10:42:02.123 |
| `src/hwsctl/child/__init__.py` | UNCHANGED | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` | 10:15:37.010 | 10:42:02.123 |
| `src/hwsctl/child/one_month_runner.py` | UNCHANGED | `779954fc997b1b3fe21056522964a0e8b0d9097c0110a723657873e979e41d1c` | `779954fc997b1b3fe21056522964a0e8b0d9097c0110a723657873e979e41d1c` | 10:15:37.010 | 10:42:02.124 |
| `src/hwsctl/cli.py` | UNCHANGED | `facf81bd41b7c0c7ab8c7882613778e283bed86f23503e08dc730af82e065f87` | `facf81bd41b7c0c7ab8c7882613778e283bed86f23503e08dc730af82e065f87` | 10:15:37.010 | 10:42:02.125 |
| `src/hwsctl/compare.py` | UNCHANGED | `80135c4283caf29039948cea77891d99589259b43427e5ae570885896007b38b` | `80135c4283caf29039948cea77891d99589259b43427e5ae570885896007b38b` | 10:15:37.010 | 10:42:02.125 |
| `src/hwsctl/config.py` | UNCHANGED | `71ab2c455e59c3b810a3141cdb4b61ab12996c9840860eda98647ea9bc2dcf7b` | `71ab2c455e59c3b810a3141cdb4b61ab12996c9840860eda98647ea9bc2dcf7b` | 10:15:37.011 | 10:42:02.126 |
| `src/hwsctl/defaults/__init__.py` | UNCHANGED | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` | 10:15:37.011 | 10:42:02.126 |
| `src/hwsctl/defaults/continuation_qualification_v1.0.json` | UNCHANGED | `0f11006795a5a0a19ee4970ef8b26c9f1ee74ff634cbd540aca3e25b2964e48f` | `0f11006795a5a0a19ee4970ef8b26c9f1ee74ff634cbd540aca3e25b2964e48f` | 10:15:37.012 | 10:42:02.127 |
| `src/hwsctl/defaults/controller_qualification_authority_v1.0.0.json` | UNCHANGED | `c628e4a55c78ace3912170b63f2738cb748373c1e31e3845a9f58ba6842108fe` | `c628e4a55c78ace3912170b63f2738cb748373c1e31e3845a9f58ba6842108fe` | 10:15:37.012 | 10:42:02.127 |
| `src/hwsctl/defaults/europe1890.json` | MODIFIED | `8b3628bab857d559384c839f7bf9b97c8432842d54cc36bbb6452d6fa055a5bb` | `08b06b361bb2082bf269c9c204e1fd64c498412761e10df9f0bc9b566e3477d1` | 10:15:37.012 | 10:42:02.127 |
| `src/hwsctl/defaults/january_canon_decision_v1.0.json` | UNCHANGED | `9ad9974ca468be4a262cf7a9dc8ce0cffbdb42935e5563429cd914a735dbb859` | `9ad9974ca468be4a262cf7a9dc8ce0cffbdb42935e5563429cd914a735dbb859` | 10:15:37.013 | 10:42:02.129 |
| `src/hwsctl/defaults/official_mode_activation_authority_v1.0.json` | REMOVED | `ca9f6bef6e658a761928c606e7a12046d2c174f9d332e0f9b49e2633a8ce5cd8` | — | 10:15:37.013 | — |
| `src/hwsctl/defaults/standing_delegation_v1.0.json` | UNCHANGED | `46909f362e7f8ca4236495984942da626d0d0e187f49303f76e5296323b18af6` | `46909f362e7f8ca4236495984942da626d0d0e187f49303f76e5296323b18af6` | 10:15:37.013 | 10:42:02.130 |
| `src/hwsctl/defaults/windows_platform_qualification_v1.0.0.json` | UNCHANGED | `bd6c6d2d8622767f62a9842ecdca3c17ff517017d5bee3571b8df41bb0aace32` | `bd6c6d2d8622767f62a9842ecdca3c17ff517017d5bee3571b8df41bb0aace32` | 10:15:37.015 | 10:42:02.130 |
| `src/hwsctl/doctor.py` | MODIFIED | `eb9104a7f90aa36877e863a357eb0a2700b8b30e401086ebf8443e2d818b6e81` | `876205bd3787454c8560047e007d063d929fe7eac1da71e862e8cfd1a7be2a97` | 10:15:37.015 | 10:42:02.130 |
| `src/hwsctl/errors.py` | UNCHANGED | `01cf9c6d9c2696751a189b1a47c40bd7382bfd38bd84bc37a48348c5932b3c9e` | `01cf9c6d9c2696751a189b1a47c40bd7382bfd38bd84bc37a48348c5932b3c9e` | 10:15:37.015 | 10:42:02.131 |
| `src/hwsctl/evidence.py` | UNCHANGED | `64c77baf482747a6651f27e7b41471b333bd9b23c8527968bdd7ed4c9abbc6ec` | `64c77baf482747a6651f27e7b41471b333bd9b23c8527968bdd7ed4c9abbc6ec` | 10:15:37.016 | 10:42:02.131 |
| `src/hwsctl/execution.py` | UNCHANGED | `ef16444b6d2d3dffd1b42d6ad55789cb645fbdb4e5ced47e2d269833394ff324` | `ef16444b6d2d3dffd1b42d6ad55789cb645fbdb4e5ced47e2d269833394ff324` | 10:15:37.016 | 10:42:02.131 |
| `src/hwsctl/jobs.py` | UNCHANGED | `d95b4595fdcdec9d1b00e7e5a685800d4d562f67c277a3e72665cec6d5ce3f49` | `d95b4595fdcdec9d1b00e7e5a685800d4d562f67c277a3e72665cec6d5ce3f49` | 10:15:37.016 | 10:42:02.132 |
| `src/hwsctl/official_policy.py` | MODIFIED | `2e7679566b1deedd7aeb53cd1433bf5057b35aa9ae543f0f8f641ef4903509db` | `b936785ec5c4b9fd0fa11a89a30ce452318b6cd15d830b3ce34bfe5b532824c3` | 10:15:37.016 | 10:42:02.132 |
| `src/hwsctl/qualification.py` | UNCHANGED | `78649cc29cea266119b7d2f154e8c167267518209fb33ecac3510ddb116c1766` | `78649cc29cea266119b7d2f154e8c167267518209fb33ecac3510ddb116c1766` | 10:15:37.017 | 10:42:02.133 |
| `src/hwsctl/replay.py` | UNCHANGED | `2cdf188cda32b833e60fbae86dc5e110cf485c80fac27caa7717d9d14be58e6f` | `2cdf188cda32b833e60fbae86dc5e110cf485c80fac27caa7717d9d14be58e6f` | 10:15:37.017 | 10:42:02.133 |
| `src/hwsctl/runtime.py` | UNCHANGED | `6d5594f150970257ff8e5db77ec7b5bf582dcd23aff402dddedd9f24494cb9e5` | `6d5594f150970257ff8e5db77ec7b5bf582dcd23aff402dddedd9f24494cb9e5` | 10:15:37.017 | 10:42:02.133 |
| `src/hwsctl/schemas/__init__.py` | UNCHANGED | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` | 10:15:37.018 | 10:42:02.134 |
| `src/hwsctl/schemas/job.schema.json` | UNCHANGED | `012a33bb0345a361eed07538796d670a72451b2b586c7e7226e6eb15e6a45682` | `012a33bb0345a361eed07538796d670a72451b2b586c7e7226e6eb15e6a45682` | 10:15:37.018 | 10:42:02.134 |
| `src/hwsctl/schemas/official_month_authority.schema.json` | UNCHANGED | `b4e8cd790a8ff3ac34e3db9cd7d2cfd61e6854c981446bbb55595dcf72065eda` | `b4e8cd790a8ff3ac34e3db9cd7d2cfd61e6854c981446bbb55595dcf72065eda` | 10:15:37.018 | 10:42:02.134 |
| `src/hwsctl/schemas/result.schema.json` | UNCHANGED | `1a10eab8409cf153aff4dadfd74ea8adde28854535787241a203069bff9edc41` | `1a10eab8409cf153aff4dadfd74ea8adde28854535787241a203069bff9edc41` | 10:15:37.019 | 10:42:02.134 |
| `src/hwsctl/status.py` | UNCHANGED | `cb4c4eb0fdbe01b8d983a306c1fcd72de3a37c78aabe85246af0e706168767a5` | `cb4c4eb0fdbe01b8d983a306c1fcd72de3a37c78aabe85246af0e706168767a5` | 10:15:37.019 | 10:42:02.135 |
| `src/hwsctl/util.py` | UNCHANGED | `c393bad41a6493a67c6e2badab6b97be0059c65f490cdee3cd74c323f80e674e` | `c393bad41a6493a67c6e2badab6b97be0059c65f490cdee3cd74c323f80e674e` | 10:15:37.019 | 10:42:02.135 |
| `tests/test_bootstrap.py` | UNCHANGED | `a50208c3fc5741d5588fec48655da3c3119daf41480e3ce7c830cfa4d7046af7` | `a50208c3fc5741d5588fec48655da3c3119daf41480e3ce7c830cfa4d7046af7` | 10:15:37.020 | 10:42:02.136 |
| `tests/test_evidence.py` | UNCHANGED | `d3f509ad8eb5088353ae890e054f63e6d039a36a306abd4373e892e8045d5804` | `d3f509ad8eb5088353ae890e054f63e6d039a36a306abd4373e892e8045d5804` | 10:15:37.020 | 10:42:02.136 |
| `tests/test_jobs.py` | UNCHANGED | `2f5f2de3b97ce8b07d9fdfb32597538d2e044e0c66b8f52d3e6739da41cffb07` | `2f5f2de3b97ce8b07d9fdfb32597538d2e044e0c66b8f52d3e6739da41cffb07` | 10:15:37.021 | 10:42:02.137 |

All mtimes in this table are on 2026-08-17 UTC.

## Final status

**PHASE 1B COMPLETE — NO REMEDIATION PERFORMED**
