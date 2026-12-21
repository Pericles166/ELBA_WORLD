# 01 — Current Architecture Baseline

**Baseline date:** 2026-08-21  
**Mode:** documentation consolidation only  
**State model:** Design Intent, Governance Truth, Runtime Reality, and Review Findings remain separate

## 1. Baseline rule

This document does not define a new architecture. It records the architecture stated by the reference dossiers and later governance addenda, then maps it to the current workspace observed by Phase 1B and Phase 2 static inspection.

Source use follows two axes:

1. **Input priority:** the three `REFERENCE_DOCUMENTS` are read first and control interpretation of design intent and their historical checkpoint scope.
2. **Temporal/authority priority:** later scope-correct authority, terminal latches, current config, and current pointers control present-state claims. A historical dossier does not override later local governance merely because it is the highest-priority design source.

## 2. Input manifest and availability

| Input | Identity | Role in this baseline |
|---|---|---|
| Pre-simulation master dossier DOCX | `bc388f9b…08808` | Primary pre-run design and governance synthesis; later human-readable derivative of the frozen package copy |
| January local-ready checkpoint ZIP | `ff776ad6…1f89a4`, 79 members | Exact historical checkpoint package, registry, authorities, ADRs, sealed dependencies, and evidence |
| January checkpoint master dossier DOCX | `86523715…e8d5f5` | Human-readable checkpoint presentation; normalized visible text equals the ZIP-embedded DOCX |
| Phase 1A Asset Inventory | no standalone artifact found locally | Non-blocking provenance gap; current inventory facts are re-enumerated read-only and not attributed to a nonexistent file |
| Phase 1B reconciliation/drift MD/JSON | `e8d1f8dc…722c1` / `08350c62…30087` | Current authority/state and controller-drift evidence |
| Phase 1B world-model MD/JSON | `03e60cde…763f` / `07c1167f…30a85` | Current entity, resolution, and causal-boundary evidence |

## 3. Architecture evolution recorded by the sources

### A — Design Intent

The pre-simulation dossier describes seven layers. The January checkpoint adds Execution Platform and Local Control Plane, producing nine layers. EHS v1.0 adds the Historiographical System / Historical Product Layer as layer ten. Architecture Addendum v3.1 changes production cadence and GUI workflow while explicitly preserving EHS epistemology.

This is documentation evolution, not a claim that older immutable packages should be rewritten.

### B — Governance Truth

The currently active methodology addendum is v3.1 for production-control cadence and GUI workflow. EHS architecture v3.0 remains controlling for epistemology except where v3.1 expressly amends cadence/UI. The base standing delegation remains active except for clauses explicitly amended by v1.1.

### C — Runtime Reality

The workspace contains implementations or persisted artifacts for all ten logical layers, but not all layers are implemented as long-running software. Canon, Governance, EHS, Source Ecology, and much of provenance are document/registry/state systems. HWS, hwsctl, tranchectl, and Control Center are executable/control software surfaces.

### D — Review Finding

Layer existence must not be inferred from a directory name alone. EHS is an active methodology and artifact system, not a resident simulation engine; Governance Truth and Runtime Reality must therefore be documented independently for each layer.

## 4. Ten-layer baseline

| Layer | A — Design Intent | B — Governance Truth | C — Runtime Reality | D — Review boundary |
|---|---|---|---|---|
| 1. Foundational Canon | Freeze 1814–1890 and authorial world structure | Historical foundation remains frozen | `Governance`, `History`, archived Canon assets | Current live-state files do not replace the immutable foundational boundary |
| 2. Evidence / Provenance | Source → claim → strength/conflict/uncertainty → model variable | Evidence and authorial decision are distinct | Capability registries, SHA manifests, EHS Source Ecology | Some detached/prodecessor provenance bytes are not locally complete |
| 3. World Capability | World-specific institutions, actors, economy, military, space, perception, adapters | v1.3.1 campaign-qualified | Sealed capability inside Day-1 package; 68-actor ontology, 64 runtime countries | Declared scope is Europe-1890 plus mandatory external boundary, not global closure |
| 4. HWS Core | Generic scheduling, causal mechanisms, RNG, procedures, event sourcing, replay | HWS 3.5.0 frozen authoritative Core | Sealed ZIP, 212-file extracted source, wheel, installed package | Core bytes reconcile; legacy path and detached provenance gaps remain |
| 5. Actual Realization | One precommitted Day-0 instance; no seed/outcome shopping | Seed and Day-0 realization preserved across execution-graph corrections | Day-0 actual realization and launch package v1.0.2 | No evidence of reroll in the reviewed chain |
| 6. Formal Execution / Trace | Atomic month execution; immutable state/events/checkpoint/contributions | Valid output remains pending Freeze/Canon | Seven official results; actual boundary through 1891-08 | Actual execution clock is ahead of Canon clock |
| 7. Execution Platform | Frozen qualified native lane; exact native reproduction | Windows profile qualified; cross-platform bitwise identity not required | `HWS/envs/europe1890-win31210`, profile config and evidence | Environment retains legacy-root coupling; 1-ULP cross-platform limit is documented |
| 8. Local Control Plane | Mechanical authority, isolation, latch, run, replay, evidence; no simulation semantics | hwsctl 1.1 and bounded tranche workflow authorized in scoped form | hwsctl source/runtime, tranchectl v1.0.0, Control Center v1.2.0 | Current hwsctl bytes drift from their qualified baseline; doctor is blind to it |
| 9. Canon Governance | Audit, robustness, Freeze Gate, explicit Canon decision | Canon frozen through February; tranche review pending | Governance decisions, current config, latches, import evidence | Two incomplete Canon-import traces require external reconciliation, not inference |
| 10. EHS / Historical Product | O→E→A→N research pipeline and Writer Firewall | EHS 1.0, Source Ecology 1.0, EHRP active/qualified | Document/schema/validator packages, pointers, pilot evidence | No resident EHS engine or mature General History; stale March fields remain |

Archive/version/provenance governance spans all rows.

## 5. Consolidated data and authority flow

```text
Foundational Canon / Authorial Resolution
  -> Evidence and Reality-Inheritance constraints
  -> Europe-1890 Capability Pack
  -> HWS 3.5.0 Core
  -> Day-0 Actual Realization / seed / execution identity
  -> Qualified native Execution Platform
  -> hwsctl monthly execution under scoped authority
  -> tranchectl bounded sequencing under a parent authority
  -> immutable state / events / checkpoint / contributions / latches
  -> replay / semantic / quantitative / robustness review
  -> explicit Freeze / Canon governance
  -> Canonical Timeline / Author Canon Brief
  -> EHS Source Ecology and Evidence Horizon
  -> research / rival interpretation / Red-Team / adjudication
  -> Writer Firewall, only if a product is mature
  -> Historical publication and revision registry
```

Control Center is a cockpit over control-plane and delivery functions. It does not collapse the layers or create authority.

## 6. Current component and version baseline

| Component | Current identity | Primary local path | State class |
|---|---|---|---|
| Production root | `D:\ELBA_WORLD` | `README.txt` | C |
| HWS sealed Core | 3.5.0 / `75a1eb96…23af` | `HWS/authoritative/sealed/HWS_3.5.0_RELEASE.zip` | B+C |
| HWS extracted source | 3.5.0 / 212 files | `HWS/sources/hws350/HWS_3.5.0_RELEASE` | C |
| HWS installed package | `hws32-3.5.0` / 78 source files | `HWS/envs/europe1890-win31210/Lib/site-packages` | C |
| Capability Pack | v1.3.1 / `f0ac5c25…0880d` | Day-1 baseline/sealed package | B+C |
| Day-1 Launch Package | v1.0.2 / `46882cbd…bbc8c` | `HWS/authoritative/sealed` | B+C |
| Canon checkpoint | through 1891-02 | `HWS/sources/canonical_1891_02` | B+C |
| hwsctl | v1.1.0; current inventory 40 files | `HWS/controller/hwsctl` | C; qualification relation is D |
| hwsctl qualified baseline | v1.1.0; 41 files | qualification evidence and read-only legacy origin | B+evidence |
| tranchectl | v1.0.0 | `HWS/tools/tranchectl/tranchectl.py` | C |
| Control Center | Product 1.2.0 / `5b6ce69d…ad4ed` | `HWS/apps/HWSControlCenter/current` | C |
| EHS | v1.0.0 active | `EHS/v1.0.0`, `EHS/current.json` | B+C |
| Source Ecology | v1.0.0 active/qualified | `EHS/baselines/source_ecology/Europe-1890/v1.0.0` | B+C |
| EHRP | v1.0.0 active/qualified | `EHS/research/pilots/evidence_horizon/1891-01_02/v1.0.0` | B+C |

## 7. Current workspace topology

| Root | Architectural role | Read-only inventory observation |
|---|---|---:|
| `HWS` | Core, capability, execution lane, controllers, apps, runs, evidence, governance | 9,494 files at Phase 2 enumeration |
| `EHS` | Historiographical methods, Source Ecology, pilot, pointers, evidence | 168 files |
| `Governance` | Live decisions, methodology, monthly and tranche governance | 41 files |
| `History` | Canonical timelines and historical products | 6 files |
| `Archive` | Canonical release/archive containers | 3 files |
| `Packages` | bounded workflow packages | 1 file |
| `Exports` | AI review exports | 3 files |
| `ARCH_REVIEW_2026_08` | review inputs and outputs | seven inputs before this Phase 2 output directory |

Counts describe files, not authority weight.

## 8. Independent current-state clocks

| Clock | Current local value | Source role |
|---|---|---|
| Actual execution | through 1891-08 | terminal tranche and seven official results |
| Local Canon | through 1891-02 | config, February decision, canonical source |
| Local governance availability | 41 Governance + 27 HWS/governance files at Phase 1B | artifact presence only |
| EHS evidence/research | Canon through February; H0=0, H1=8, H2 pending | EHS/pilot state |
| Tranche review | terminal pass, stopped for review | tranche state |
| Control Center display | Canon February plus March–August pending review | static source inference |
| Historical snapshot clocks | pre-run, January checkpoint, February live-state, activation snapshots | time-scoped only |

No single `current_month` value represents this architecture.

## 9. Baseline invariants retained from the reference documents

### A — Design Intent

- Downstream execution must not rewrite upstream Canon.
- HWS Core and world capability remain separate.
- Evidence, authorial decision, actor belief, true state, and narrative are distinct data types.
- `UNKNOWN` is not silently converted to zero or exact fact.
- Seed shopping, reroll, automatic retry, future peek, and outcome selection are prohibited.
- Full checkpoint continuation is required; state-only resume is prohibited.
- Technical PASS does not self-grant Canon.
- Archive does not equal Authority, and supersession does not imply deletion.

### B — Governance Truth

These invariants are repeated in accepted authorities, standing delegation, EHS activation, and tranche workflow records. Their application to a particular artifact still depends on exact scope, time, hash binding, and lifecycle state.

### C — Runtime Reality

The reviewed runs use single-use child authorities and terminal latches; output states, events, checkpoints, and contributions are preserved. The active configuration binds exact Core, launch, Canon, platform, and governance identities.

### D — Review Findings

Controller-source qualification drift, stale state surfaces, and unresolved external authority edges prevent a claim that every control-plane surface currently expresses these invariants with one coherent machine-verifiable binding.

## 10. Baseline exclusions

This baseline does not:

- grant or deny Canon for March–August;
- decide whether current hwsctl bytes are qualified;
- decide whether the EHS pause was legally superseded;
- determine the validity or existence of external Canon-delivery authority;
- assert that Europe-1890 is a complete global model;
- prescribe a future architecture, implementation, migration, or repair.

**PHASE 2 COMPLETE — NO REMEDIATION PERFORMED**
