# ELBA WORLD Architecture Review 2026-08

## Phase 2 — Findings Register

**Review mode:** Documentation consolidation only  
**Evidence cut-off:** 2026-08-21, Asia/Shanghai  
**Remediation performed:** No

## 1. Register semantics

This register does not make an architecture or governance decision. It preserves four distinct kinds of statement:

- **A — Design Intent:** what the reference architecture says the system is intended to do;
- **B — Governance Truth:** what a scope-correct authority, acceptance, qualification, supersession, or terminal lifecycle artifact formally states;
- **C — Runtime Reality:** what the current local bytes, pointers, configuration, source, outputs, and static call paths show;
- **D — Review Finding:** a documented comparison or gap between A, B, and C.

The `classification` column is evidentiary, not a severity score. `OPEN_GOVERNANCE_DECISION` means the local evidence does not authorize this review to choose the outcome. `EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED` does not assert that an external artifact does not exist.

## 2. A — Design Intent controls

| Control | Recorded intent | Source family |
|---|---|---|
| A-01 | HWS Core, Europe-1890 Capability, actual realization, execution/control, and Canon governance are separate layers. | Pre-Simulation Dossier; checkpoint architecture; ADR-005/008/014/022 |
| A-02 | Valid actual output does not self-promote to Canon; Freeze Gate and explicit authority are separate steps. | checkpoint constitution/architecture; ADR-014/019 |
| A-03 | Sealed bytes and detached governance promotion are distinct; Archive is not Authority. | dossiers; archival policy; ADR-008/015/017 |
| A-04 | Continuation consumes a full checkpoint and trace chain; state-only resume is prohibited. | checkpoint dossier and architecture |
| A-05 | EHS is a downstream historiographical contract with O→E→A→N flow and a Writer Firewall; it does not rewrite Canon. | EHS Constitution and Architecture/Data Boundaries |
| A-06 | Europe-1890 is a bounded regional capability with mandatory external-boundary actors, not a declared complete global capability. | Capability roadmap and ontology |

## 3. B — Governance Truth controls

| Control | Current local governance fact | Qualification |
|---|---|---|
| B-01 | HWS 3.5.0 sealed SHA-256 `75a1eb96b2d0f3443e969dd1689abb960b4f925bcc16d34c99e41340c3f723af` is accepted as frozen authoritative Core by detached governance. | Current HWS binding |
| B-02 | Local Canon frontier is `1891-02-28T24:00:00`; March–August actual outputs are not locally Canon. | Current config, February Freeze authority, canonical package |
| B-03 | The March–August tranche lifecycle is `TERMINAL_PASS`, `canon_granted=false`, stopped for Main Governance tranche review. | Terminal tranche state |
| B-04 | EHS 1.0, Source Ecology 1.0, and the EHRP pointer are locally active/qualified identities; mature General History is `NONE_NO_MATURE_SYNTHESIS`. | EHS authority, supersession, pointers |
| B-05 | hwsctl 1.1 qualification binds a 41-file controller inventory. | Controller qualification evidence |
| B-06 | The reference checkpoint's pending/non-grant state was correct at package generation and is historical after later local decisions and runs. | Time-scoped reference package versus later local authority |

## 4. C — Runtime Reality controls

| Control | Current local engineering fact | Scope |
|---|---|---|
| C-01 | Actual execution frontier is `1891-08-31T24:00:00`; seven official result records pass, and six tranche months remain pending Freeze/Canon. | Local official output/evidence only |
| C-02 | Runtime-loaded hwsctl source has 40 managed files: 36 unchanged, 4 modified, 1 removed, 0 added relative to the qualified 41-file baseline. | Static inventory/hash comparison |
| C-03 | Current doctor has no check that binds active controller source to the qualified inventory or live policy SHA. | Static source analysis |
| C-04 | HWS sealed ZIP, extracted source, wheel, and installed Core source are byte-aligned within the audited sets. | Static hashes; no simulation |
| C-05 | EHS is locally realized as sealed method/data packages, schemas, reference validators, activation/test evidence, and pointers; no resident end-to-end 10A–10L engine was found. | Static file/source inventory |
| C-06 | The executable world has 64 structural country states within a 68-actor ontology; it has roster-internal reference closure but no complete global causal closure. | Phase 1B world-model audit |

## 5. D — Review Findings

### 5.1 Source and reference provenance

| ID | Basis | Classification | Confirmed finding | Current implication | Decision state |
|---|---|---|---|---|---|
| P2-SRC-001 | C→D | `PROVENANCE_UNRESOLVED` | No standalone Phase 1A Asset Inventory deliverable was found in the workspace or review directory. | Phase 1A facts in this package are identified as chat-derived/read-only re-inventory facts, not as a local Phase 1A artifact. | Source gap recorded; non-blocking for consolidation. |
| P2-REF-001 | C→D | `NONMATERIAL_CHANGE` | The standalone checkpoint DOCX and the DOCX embedded in the checkpoint ZIP have different package bytes, but identical normalized visible text. | They are presentation/package variants, not two different visible checkpoint narratives. | No architecture decision made. |
| P2-REF-002 | B+C→D | `PROVENANCE_UNRESOLVED` | The standalone Pre-Simulation DOCX is not byte-identical to the DOCX embedded in the frozen predecessor archive; two visible text differences were confirmed, one semantic clarification and one typography change. | The standalone file is a later readable derivative and must not be substituted for the frozen member in a byte-identity claim. | Derivative lineage remains a documentation provenance question. |
| P2-REF-003 | C→D | `PROVENANCE_UNRESOLVED` | A detached checkpoint manifest/SHA inventory/packaging audit referenced by the checkpoint README is not present in the three-file reference set. | Absence is limited to the supplied reference set; this review does not infer global nonexistence. | External/local archive reconciliation may be requested by governance. |
| P2-REF-004 | B+C→D | `NONMATERIAL_CHANGE` | Reference package declarations such as checkpoint pending, January Canon not granted, February not authorized, and hwsctl v1.0 current are immutable snapshot facts but stale as global-present assertions. | They remain valid evidence of the 2026-08-17 checkpoint state and do not control the 2026-08-21 baseline. | Temporal disposition recorded. |

### 5.2 Authority and state reconciliation

| ID | Basis | Classification | Confirmed finding | Current implication | Decision state |
|---|---|---|---|---|---|
| P2-AUTH-001 | A+B+C→D | `EXPECTED_GATED_STATE` | Actual execution is at August while local Canon and EHS epistemic frontiers remain at February. | The clocks differ by design and must not be collapsed into one `current month`. | No defect inferred. |
| P2-AUTH-002 | B+C→D | `STALE_HISTORICAL_SNAPSHOT` | `Governance/ELBA_WORLD_CURRENT_PRODUCTION_LIVE_STATE_v1.0.json` still presents January as current and February as not executed. | It is not a reliable present-state surface after the later February authority and seven official results. | Current-surface designation remains a governance matter. |
| P2-AUTH-003 | B+C→D | `PARTIALLY_STALE_CURRENT_DECLARATION` | February live-state mirrors retain a valid February Canon section but stale execution count, General History, GUI 1.0.3, and March non-execution declarations. | The artifact must be read field-by-field and time-scoped, not accepted or rejected wholesale. | Supersession facts recorded. |
| P2-AUTH-004 | B+C→D | `EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED` | EHS/current and related pointers retain March `NOT_AUTHORIZED/NOT_EXECUTED` and pause language after bounded March–August actual execution. The execution fact is later; no explicit local supersession edge resolves every generic pause clause. | March non-execution is stale as fact; legal pause-lift semantics are unresolved locally. | Future authority interpretation required. |
| P2-AUTH-005 | C→D | `EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED` | Two Canon-delivery import evidence directories stop before POST/RESULT, refer to the same package SHA, and the package is not present locally. | Local evidence proves attempted preflight, not successful rebinding or the absence/invalidity of external authority. | External reconciliation required. |
| P2-AUTH-006 | B+C→D | `PROVENANCE_UNRESOLVED` | Later local governance binds the exact checkpoint ZIP and cites a checkpoint-acceptance SHA, but the detached acceptance bytes are not present in the audited local reference set. | The decision chain can be reported; independent byte review of that cited acceptance is unavailable locally. | Local/external evidence reconciliation remains open. |
| P2-AUTH-007 | B+C→D | `EXPECTED_LIFECYCLE_STATE` | Parent/monthly/child authority artifacts retain `ACTIVE_SINGLE_USE`, while later latches and terminal/result records prove consumption. | Issued authority snapshots are historical and not currently reusable. | No stale-authority defect inferred when lifecycle chain is read. |
| P2-AUTH-008 | B+C→D | `STALE_HISTORIOGRAPHICAL_DECLARATION` | February live-state identifies a General History draft as current; later EHS supersession explicitly reclassifies January/February prose and states that no mature formal General History exists. | EHS disposition is later and is already reflected in Control Center filtering logic. | Naming/current-surface cleanup is not performed here. |
| P2-AUTH-009 | B→D | `OUTDATED_REFERENCE` | The active standing delegation/default lineage still refers to Historical Prose Style Standard v1 although v2 supersedes v1. | The active authority contains a stale documentary reference even though later EHS disposition controls prose identity. | Future governance interpretation/document maintenance decision required. |
| P2-AUTH-010 | B+C→D | `EXPECTED_REVIEW_STOP` | March–August Governance/Archive review output is not locally populated while the tranche terminal state explicitly stops for Main Governance review. | Lack of post-tranche Freeze/Canon/EHS delta is consistent with the current lifecycle stop. | No completion is inferred. |

### 5.3 HWS, controller, platform, and Control Center

| ID | Basis | Classification | Confirmed finding | Current implication | Decision state |
|---|---|---|---|---|---|
| P2-HWS-001 | B+C→D | `VERIFIED_ALIGNMENT` | Sealed HWS 3.5.0, extracted release, wheel, installed Core, and official embedded Core bindings show no audited byte fork. | No HWS Core version/byte defect was found. | Closed as an alignment finding. |
| P2-CTRL-001 | B+C→D | `CONFIRMED_DEFECT` | Active runtime-loaded controller bytes differ from the qualified 41-file payload while version and qualification-facing identity remain 1.1.0/qualified. | Runtime qualification identity does not uniquely identify the currently loaded source bytes. | Remediation/requalification not performed. |
| P2-CTRL-002 | B+C→D | `POTENTIAL_MATERIAL_CHANGE` | Current `official_policy.py` removes the activation-authority prerequisite from official admission paths. | Static admissible-state behavior is broader than the qualified policy. | Materiality and authority consequence require governance/qualification review. |
| P2-CTRL-003 | B+C→D | `CONFIRMED_DEFECT` | Current doctor does not validate the controller inventory, active source hashes, or live policy hash, and therefore cannot detect the confirmed source drift. | A successful doctor result is not evidence that the active controller matches the qualified payload. | Remediation not performed. |
| P2-CTRL-004 | B+C→D | `NONMATERIAL_CHANGE` | Changes to bootstrap/defaults and removal of the bundled authority resource affect initialization, diagnostics, or fallback surfaces; the 36 execution/replay/job/schema files are unchanged. | No direct HWS Core tick-semantic change was identified in these files, but fallback behavior differs. | Classification applies only to the audited paths and call roles. |
| P2-CTRL-005 | B+C→D | `PROVENANCE_UNRESOLVED` | Change timing aligns with production-root migration evidence, but no exact 41→40 transformation record, qualified-successor clause, or requalification/rebinding evidence was found. | Installer/migration association is known; authorization of the resulting source set is not locally demonstrated. | Qualification decision remains open. |
| P2-HWS-002 | C→D | `PROVENANCE_UNRESOLVED` | Qualified environments and controller defaults retain `D:\HWS` and staging-origin paths; standard shims/Control Center pass the current root explicitly, while direct/default use may target legacy state. | The local execution environment is not wholly self-describing or path-independent. | Portability/support classification remains open. |
| P2-HWS-003 | B+C→D | `PROVENANCE_UNRESOLVED` | Release provenance refers to detached `HWS_3.5.0_RELEASE.sha256` and acceptance-candidate files not found in the workspace. | Current HWS archive integrity remains multiply hash-bound, but detached release provenance is incomplete locally. | Archive completeness decision remains open. |
| P2-HWS-004 | B+C→D | `PROVENANCE_UNRESOLVED` | HWS acceptance requires preserving 3.4.1 as predecessor; no 3.4.1 bytes were found in the workspace. | The current 3.5.0 binding is unaffected, but predecessor byte review is not locally self-contained. | Archive provenance question remains open. |
| P2-HWS-005 | B+C→D | `DOCUMENTED_PLATFORM_LIMITATION` | Linux-to-Windows recomputation has a documented first 1-ULP difference, while Windows native repetitions and exact frozen-history replay pass. | This is not evidence of a current HWS version conflict; platform qualification explicitly scopes the limitation. | Existing qualification controls; no new decision made. |
| P2-HWS-006 | A+B→D | `EXPECTED_DETACHED_PROMOTION` | The sealed release retains a candidate/PENDING internal label while detached governance accepts the exact archive SHA without rebuilding it. | The two labels describe different lifecycle layers, not two Core versions. | Closed as an intended governance pattern. |
| P2-CC-001 | B+C→D | `STALE_DISPLAY_REFERENCE` | Current Control Center EXE is ProductVersion 1.2.0, while older live-state documents still declare GUI 1.0.3. | Static Control Center code reads separate Canon/tranche/EHS surfaces and mitigates several stale snapshot fields. | No GUI execution was performed. |

### 5.4 EHS architecture and operation

| ID | Basis | Classification | Confirmed finding | Current implication | Decision state |
|---|---|---|---|---|---|
| P2-EHS-001 | A+B+C→D | `ARCHITECTURE_CONSISTENCY_OBSERVATION` | O/E/A/N separation, Writer Firewall, four clocks, and prohibition on synthetic evidence are consistent across documents, schemas, validator tests, and the pilot. | No EHS method-package fork was found. | Alignment finding only. |
| P2-EHS-002 | A+C→D | `IMPLEMENTATION_SCOPE_LIMITATION` | Local EHS is an active sealed methodology/control-contract package with reference validators and batch artifacts, not a discovered resident end-to-end workflow engine. | `ACTIVE` currently describes package/authority state and does not by itself prove continuous enforcement of all 10A–10L stages. | Operational meaning requires future architecture/governance definition. |
| P2-EHS-003 | B+C→D | `STATE_AUTHORITY_RECONCILIATION_REQUIRED` | Initial state, later delta, active pointers, package preactivation status, and stale March annotations are lifecycle layers rather than one flat current record. | Aggregate EHS state requires time/supersession-aware composition. | Current-surface authority remains open. |
| P2-EHS-004 | A+B+C→D | `CONTROL_SEMANTICS_REVIEW_REQUIRED` | Control Center and tranchectl inspect different combinations of EHS/Source Ecology status and release hashes; neither path recomputes full live package content. | Their readiness results are not proven to express an identical conformance contract. | Contract meaning requires future review. |
| P2-EHS-005 | B+C→D | `EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED` | EHRP has an active pointer and PASS activation evidence, but no independent local EHRP activation-authority artifact was found. | This review does not infer that activation was unauthorized. | External/local authority reconciliation required. |
| P2-EHS-006 | B+C→D | `EXPECTED_LIFECYCLE_STATE` | No post-tranche EHS delta exists locally while tranche review is stopped before Canon. | The absence is consistent with the declared tranche cadence and stop. | Pending future review, not a confirmed defect. |
| P2-EHS-007 | B+C→D | `UPSTREAM_QUALIFICATION_RISK` | EHS bytes are unchanged, but its future consumption of March–August actual outputs depends on an upstream controller whose qualification binding is unresolved. | O-domain/Canon-review admissibility cannot be inferred solely from EHS package integrity. | Governance and qualification decision required upstream. |
| P2-EHS-008 | A+C→D | `EPISTEMIC_COVERAGE_LIMITATION` | EHRP has H0=0, H1=8 episodes limited to ELB/ESP, H2 pending, and no mature synthesis. | The research frontier is narrow and correctly remains distinct from the actual execution frontier. | No missing narrative is treated as a defect. |
| P2-EHS-009 | C→D | `METHODOLOGICAL_FOLLOWUP_PRESENT` | `EHRP-METHOD-001` already records partial instantiation of the public/performance trace bridge. | The limitation is an explicit pilot finding, not an inference newly introduced by Phase 2. | Follow-up ownership/outcome not decided here. |

### 5.5 World model and resolution

| ID | Basis | Classification | Confirmed finding | Current implication | Decision state |
|---|---|---|---|---|---|
| P2-WM-001 | A+B+C→D | `DECLARED_SCOPE_BOUNDARY` | The executable model is Europe-1890 plus bounded external actors, not a complete global polity model. | China/Qing, Japan, Korea/Joseon, and most non-European entities are absent by current scope. | Scope sufficiency remains a future governance question. |
| P2-WM-002 | A+C→D | `RESOLUTION_ASYMMETRY` | Sixty-four countries share the HWS top-level state shape, but actor, institutional, spatial, and evidentiary resolution is not uniform. | Schema equality must not be reported as equal historical resolution. | Definition of `full-resolution actor` remains open. |
| P2-WM-003 | C→D | `CAUSAL_CLOSURE_GAP` | The roster is internally reference-closed, but global trade, finance, migration, diplomacy, military, colonial, and environment chains are incomplete or absent. | Europe-boundary effects are represented through selected aggregates/interfaces rather than a globally closed causal graph. | Sufficiency for intended scope requires governance review. |
| P2-WM-004 | A+C→D | `REPRESENTATION_HETEROGENEITY` | Procedure composites, internal non-sovereign partitions, protectorates, dependencies, empire aggregates, and generic country slots use different registry/runtime forms. | Entity totals depend on the stated ontology and cannot be collapsed into one country count. | Counting/resolution terminology remains open. |
| P2-WM-005 | A+C→D | `INHERITED_EHS_SCOPE_BOUNDARY` | Source Ecology mirrors the 68-actor ontology and does not create world nodes for actors absent from Capability/HWS. | EHS can limit claims based on model-only facts but cannot close missing runtime causal paths. | No model expansion is proposed. |
| P2-WM-006 | C→D | `EDGE_SEMANTICS_LIMITATION` | The 102 trade and 101 diplomacy edges are derived interface/contact structures, not demonstrated complete historical bilateral flow/relationship datasets; migration and territorial-owner sets are empty. | Edge counts are not measures of global historical coverage. | Interpretation boundary recorded. |

## 6. Register closure

All findings above are evidence consolidation. None authorizes a source change, qualification change, Canon promotion, EHS change, world-model change, or official execution.

**PHASE 2 COMPLETE — NO REMEDIATION PERFORMED**
