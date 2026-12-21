# 04 — EHS Architecture Assessment

**Scope:** Elba Historiographical System 1.0, Source Ecology 1.0, EHRP pilot, governance integration, Control Center/tranche interfaces  
**Mode:** static consolidation; no historiographical or architecture decision

## 1. System position

### A — Design Intent

EHS is the tenth layer of the ELBA WORLD architecture. It is not a simulator, an HWS plugin, or an additional world-state engine. It consumes qualified upstream Canon and evidence and governs the transformation from historical reality to knowable evidence, analysis, synthesis, and publication.

Its stated internal structure is:

| Sub-layer | Intended responsibility |
|---|---|
| 10A Canonical Reality Interface | Read-only receipt of Canon; factual qualification is not historian knowledge |
| 10B Source Ecology | Observability, trace production, recording, preservation, destruction, access, distortion |
| 10C Evidence Horizon | Evidence available at a declared historiographical present |
| 10D Research Agenda | Dormant/watching/active questions and process/event lines |
| 10E Historian-Analyst | Claims, criticism, rival interpretations, mechanism and scale analysis |
| 10F Horizon Review | Actor horizon, retrospective horizon, sensitivity review |
| 10G Historiographical Red-Team | Adversarial review of interpretations |
| 10H Synthesis Adjudication | Chronicle, analysis, mature synthesis, or no synthesis |
| 10I Writer Firewall | Only an approved narrative packet may pass |
| 10J Literary Composition | Prose production from the approved packet |
| 10K Literary Editorial Review | Independent literary/anti-machine review |
| 10L Revision Registry | Edition, horizon, supersession, and preserved prior interpretations |

## 2. Data-domain contract

### A — Design Intent

```text
O-domain: Canonical Reality
  -> E-domain: Historically knowable evidence
  -> A-domain: Questions, claims, causality, rival interpretations
  -> N-domain: Narrative-approved synthesis material
```

The intended prohibitions are equally important:

- O-domain may not bypass evidence and analysis into prose.
- N-domain may not modify Canon.
- Model-only truth may not be cited as historian evidence.
- A trace expectation is not a document and is not evidence by itself.
- Synthetic self-confirming evidence is prohibited.
- The Writer may not receive raw HWS state/events, RNG/seed, latent preferences, controller ledgers, robustness branches, or an unfiltered dump of Canon facts.

EHS separates Simulation, Canon, Evidence, and Historiography clocks. A month or tranche may complete without producing a mature historical synthesis.

## 3. Governance baseline

### B — Governance Truth

| System | Current local governance status | Identity |
|---|---|---|
| EHS | `ACTIVE_CURRENT_HISTORIOGRAPHICAL_SYSTEM` | v1.0.0 / release `ca3fd3c1…ab740` |
| EHS methodology authority | active, Project Author granted | effective 2026-08-18 10:12:45 +08 |
| Source Ecology | active current qualified baseline | release `14d880e3…5b3c5` |
| EHRP | active qualified research pilot | release `84b77e87…e235` |
| Architecture v3.0 | active EHS epistemology | later v3.1 supersedes only cadence/UI |
| Production cadence v3.1 | routine EHS delta at tranche review | deep work remains question/process/event-driven |
| General History | `NONE_NO_MATURE_SYNTHESIS` | January/February drafts retained but superseded as current historiography |

EHS activation expressly does not modify HWS 3.5.0, Capability v1.3.1, official realization, seed, model forms, January/February Canon, hwsctl, or Windows profile. The Core change assessment concludes that no HWS or Capability change is required for EHS v1.

Project Author reserved scope includes Foundational Canon, material HWS/realization/model-form change, reroll/replacement, and competing macro-historiographical interpretations capable of structuring the whole General History.

Governance mirrors of the eight EHS method files and nine Source Ecology method files are byte-identical to their installed counterparts; no local method-package fork was found.

## 4. Runtime implementation scope

### C — Runtime Reality

EHS is implemented locally as versioned documents, JSON schemas, sealed identity/manifests, reference validators, activation evidence, test fixtures, research artifacts, and current pointers.

Only three Python reference validators were found in the EHS tree:

- `EHS/v1.0.0/reference/ehs_validate.py`;
- `EHS/baselines/source_ecology/Europe-1890/v1.0.0/reference/seb_validate.py`;
- `EHS/research/pilots/evidence_horizon/1891-01_02/v1.0.0/reference/ehrp_validate.py`.

No resident EHS service, scheduler, or end-to-end automated 10A–10L engine was found. The main validator exposes research, evidence, and synthesis semantic checks. Package qualification covers contracts and test examples; it is not evidence that every EHS sub-layer is continuously enforced at runtime.

This is consistent with an active methodology/control-contract package and does not by itself constitute a defect.

## 5. Source Ecology coverage

### A — Design Intent

Source Ecology models how events could leave traces, how traces can be independent or copied, how they may be preserved or withheld, and what precision ceiling a future historian may have. It deliberately models trace ecology before documents.

### C — Runtime Reality

| Coverage surface | Count/state |
|---|---:|
| Actor ecology profiles | 68 |
| Structural-country profiles | 64 |
| Procedure composite profiles | 2 |
| Auxiliary/adjacent profiles | 2 |
| Source families per actor | 13 |
| Institution trace mappings | 45 |
| Pre-1891 calibration records | 67 |
| Generic-only institutional specificity | 55 actors |
| Explicit-partial institutional specificity | 13 actors |

The 13 explicit-partial actors are:

`AUT, BIH_PROT, ELB, ESP, GER_CONF, HUN_KINGDOM, ITA_CONF, MUR_SOUTH, PAP, PRU, RHE_SYS, SAV_ITA, SWE`.

The 64 structural profiles contain exact HWS numerical inputs labeled as `MODEL_ONLY_ECOLOGY_PRIOR`. Those values may support anti-error/heuristic work but are not historian evidence. The composites and adjacent actors do not have the same exact HWS prior surface.

## 6. EHRP pilot and evidence frontier

### C — Runtime Reality

The pilot instantiates:

| Domain | Observed pilot content |
|---|---:|
| O-domain transitions | 44 |
| O-domain semantic events | 602 |
| Actor decisions | 176 |
| Registered proposals | 153 |
| Proposals at qualified explicit institutions | 8 |
| T-domain trace expectations | 8 |
| E-domain admitted abstract episodes | 8 |
| H0 public evidence | 0 |
| H1 institutional envelope | 8 |
| H2 | pending future Canon, not instantiated |

The eight E-domain episodes cover only `INS_ELB_CHAMBER` (4), `INS_ESP_CONGRESS` (2), and `INS_ESP_MIL_COMMAND` (2).

Research state:

- RQ1–RQ3 remain `WATCHING` without evidential advance.
- RQ4 is `WATCHING_WITH_PROVISIONAL_PROCESS_SIGNAL`.
- `EHRP-METHOD-001` records only partial instantiation of the public/performance trace bridge and is a nonblocking follow-up.
- No Writer packet, Analytical History, or mature General History exists locally.

The absence of a mature synthesis is an allowed result, not a workflow failure.

## 7. Current-state composition

### C — Runtime Reality

EHS state is distributed across lifecycle surfaces:

| Surface | Role |
|---|---|
| `13_EHS_CURRENT_STATE...json` | Initial EHS current-state snapshot; Source Ecology initially required |
| EHS post-pilot delta | Later research and Source Ecology state |
| `EHS/current.json` | Active EHS identity pointer |
| `source_ecology_current.json` | Active Source Ecology identity pointer |
| `ehrp_1891_01_02_current.json` | Active EHRP identity pointer |
| activation evidence/results | Proof of local activation workflow |
| supersession/prose disposition | Current product status and old-draft reclassification |

### D — Review Findings

These files do not form a single flat current object. The initial state, later deltas, active pointers, and immutable package states must be composed by time and lifecycle. The March `NOT_AUTHORIZED_NOT_EXECUTED` fields in current/pointer files are factually stale after March–August actual execution.

The generic pause language has no explicit local supersession edge to the later bounded tranche authority. The factual execution is established; the legal relationship remains `EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED`.

## 8. Control-plane integration

### A — Design Intent

Control Center displays EHS/Source Ecology state and invokes review at tranche boundaries. tranchectl uses EHS readiness as part of bounded production preflight. Neither is intended to run EHS as a simulator.

### C — Runtime Reality

- Control Center checks EHS and Source Ecology status strings.
- tranchectl checks EHS status and release SHA, and checks Source Ecology release SHA.
- Neither reviewed path recomputes the complete live package/manifest payload.
- When invoked through the GUI, the two checking layers are combined; direct tranchectl preflight has its own narrower field set.

### D — Review Finding

The two control surfaces do not expose one identical EHS/Source Ecology readiness contract. The review does not determine whether the difference is acceptable or requires a new binding; that is an open architecture/governance question.

## 9. Post-tranche state

### B — Governance Truth

The tranche SOP places routine Source Ecology, Evidence Horizon, Research Agenda, and deep-review trigger work at the tranche review boundary. General History remains maturity-gated.

### C — Runtime Reality

March–August is `TERMINAL_PASS` and stopped for Main Governance review. No local post-tranche Freeze/Canon/EHS delta is present.

### D — Review Finding

The missing delta is consistent with the current stop point and is not labeled an EHS defect. Its eventual scope, input frontier, and authority are pending governance.

## 10. Consolidated findings

| ID | Finding | Type |
|---|---|---|
| P2-EHS-001 | O/E/A/N, four clocks, Writer Firewall, and no-synthetic-evidence rules align across documents, schemas, tests, and pilot | Architecture consistency observation |
| P2-EHS-002 | Active EHS presently means an active methodology/artifact/validator system, not a discovered resident end-to-end engine | Implementation scope limitation |
| P2-EHS-003 | Initial state, deltas, pointers, and stale March fields require lifecycle composition | State authority reconciliation required |
| P2-EHS-004 | Control Center and tranchectl check different EHS/Source Ecology fields | Control semantics review required |
| P2-EHS-005 | Active EHRP pointer and PASS evidence exist; standalone activation authority not found locally | External authority reconciliation required |
| P2-EHS-006 | Post-tranche EHS delta is absent at the documented review stop | Expected lifecycle state |
| P2-EHS-007 | Upstream controller drift is relevant when March–August actual outputs are admitted to Canon/O-domain review | Upstream qualification risk |
| P2-EHS-008 | H0=0, H1=8 concentrated in Elba/Spain, H2 pending | Epistemic coverage limitation |

## 11. Decisions not made here

This assessment does not decide:

- whether EHS activation requires a resident workflow engine;
- which aggregate artifact should become a future single current-state surface;
- whether EHRP authority is complete outside the local corpus;
- whether Control Center and tranchectl checks must be identical;
- which post-tranche actual or Canon frontier EHS should consume;
- whether Source Ecology should ever become endogenous simulation state.

**PHASE 2 COMPLETE — NO REMEDIATION PERFORMED**
