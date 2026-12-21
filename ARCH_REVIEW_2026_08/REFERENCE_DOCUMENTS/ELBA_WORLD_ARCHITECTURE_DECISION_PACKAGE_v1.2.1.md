# ELBA WORLD Architecture Decision Package

**Document:** `ELBA_WORLD_ARCHITECTURE_DECISION_PACKAGE_v1.2.1.md`  
**Document version:** 1.2.1  
**Date:** 2026-08-25  
**Role:** ELBA WORLD Architecture Research Integration and Decision Consolidation Board  
**Document type:** Comprehensive Architecture Governance Decision Draft — Controlled Editorial Correction  
**Status:** **DRAFT — PROJECT AUTHOR / SCOPE-CORRECT AUTHORITY DECISION REQUIRED**  
**Authority effect:** **NONE UNTIL EXPLICITLY APPROVED BY SCOPE-CORRECT AUTHORITY**

> This package is not Canon, not an Architecture Final Specification, not an Implementation Plan, not a Migration Plan, not Code Design and not qualification. It changes neither Foundational Canon nor Actual, runs no simulation, grants no DEC approval, performs no qualification and authorizes no implementation.

> “V3” in prior filenames and decision IDs is retained only as historical artifact lineage. This package does not assert that ELBA WORLD has an approved V1→V2→V3 product-generation chain. Formal generation/version nomenclature remains the subject of `META-ARCH-001`.

> **v1.2.1 correction scope:** this patch separates strict dependencies from cross-cutting constraints, normalizes all remaining open items to `AJ-01…AJ-07`, batch disposition or specification-level deferral, removes questions already settled by `AUTHOR-DIR-001…007`, and adds an explicit batch disposition mechanism for `DEC-ARCH-001…017`. It adds no decision subject and changes no substantive proposed architecture requirement.

> `AUTHOR-DIR-007` fixed the next principal package name as v1.2, and that artifact was generated and preserved. v1.2.1 is a controlled patch to that principal package, not a replacement “next package,” formal product generation or reopening of DIR-007.

---

# 0. Evidence, Authority and Statement Discipline

## 0.1 Statement classes

| Label | Meaning | Cannot establish |
|---|---|---|
| **[Existing Project Evidence]** | Evidence directly recorded in the supplied baseline/project artifacts, with original date, scope and A/B/C/D status preserved | Approval, present live conformance, missing future capability or external academic truth |
| **[Existing Review Finding]** | A supplied Baseline, Independent Review, IRB or Deep Research review finding | Remediation, approval, qualification or Canon change |
| **[Academic / Methodological Foundation]** | Research foundation already reviewed in EFR or the Deep Research Review | ELBA existing capability or automatic architecture law |
| **[Project Author Direction]** | `AUTHOR-DIR-001…007`, supplied for this consolidation and not re-opened here | Approval of subordinate mechanisms or final specifications |
| **[ELBA Proposed Architecture Requirement]** | Approval-ready candidate architecture text proposed by this Board | Approved Decision or implementation authorization |
| **[Candidate Mechanism]** | High-level mechanism responsibility supported by research; no schema/module/API/code meaning is implied | A selected model form or implemented capability |
| **[Open — Author Judgment: AJ-xx]** | A genuine high-level value, authority, claim or risk-tolerance choice already routed to one or more of `AJ-01…AJ-07` | Permission to default silently or create an unregistered eighth judgment |
| **[Open — Specification]** | Detail deliberately deferred to Final Specification or qualification design | A question that must be returned to the Project Author |

The labels are non-transitive. In particular: evidence of determinism does not establish historical adequacy; qualification does not establish Canon or empirical truth; Project Author Direction does not establish implementation; and a proposed requirement does not establish existing capability.

## 0.2 Closed consolidation input set

This consolidation uses the following supplied artifacts and does not add a new open-ended research round.

| Key | Artifact / set | SHA-256 or identity | Role |
|---|---|---|---|
| `ADP-1.0` | `ELBA_WORLD_V3_ARCHITECTURE_DECISION_PACKAGE_v1.0.md` | `9b7e62b59e966f1549b264596b449d546f6202038c897603cb99159c1370b99a` | Original four-DEC governance draft |
| `IRB-1.1` | `ELBA_WORLD_V3_ARCHITECTURE_DECISION_PACKAGE_v1.1_REVIEW.md` | `6aca819f09f3bfa8d5cf2b2e4819141fe08da1252b819bff2d4d888adba300e2` | Independent decision-coverage review, IRB-V1-001…013 |
| `ADP-1.1` | `ELBA_WORLD_V3_ARCHITECTURE_DECISION_PACKAGE_v1.1.md` | `a59936bbf3d465d5bf77fea837fed88046076c0f466539b70c25382379124f0a` | Structurally revised governance draft, META + DEC-V3-001…009 |
| `EFR-1.0` | `ELBA_WORLD_V3_EPISTEMOLOGICAL_FOUNDATION_REVIEW_v1.0.md` | `06700d5fb93ec8425bb8403157863cb1b7002daf6bb4ea2d244afca204d20efa` | Epistemological and methodological review; `[P]` remains proposal |
| `DRR-1.0` | `ELBA_WORLD_CORE_HISTORICAL_SYSTEM_DEEP_RESEARCH_REVIEW_v1.0.md` | `618a39d38deb037cf821b4150e617523b26243fb52cd09272a59b968f8f83e39` | Comprehensive interdisciplinary research and NCP-01…10 |
| `BC` | `BASELINE_CONSOLIDATION_INDEX.json` + BC-00…08 | Index SHA `45ab1f…74f`; nine core files verified to index | Existing architecture, authority, HWS/EHS, world, findings and docket baseline |
| `IAR` | Independent Review Summary, Capability Gap Findings, Architecture Risks, Recommended Decisions | Four files: `25f3a5…`, `a2a004…`, `429e42…`, `4077c0…` | Read-only capability, trust, actor, causal-time, EHS and qualification findings |
| `DIR` | This round’s Project Author Directions | Source task SHA `3a99eb8b79e2230a2f077397af77b50890f01d438a93580d55e7cae8a65206b0` | Binding author-supplied direction for consolidation |
| `DIR-1.0` | `ELBA_WORLD_PROJECT_AUTHOR_ARCHITECTURE_DIRECTIONS_v1.0.md` | `85a19a0a511956107031e949c94100147542a2fb0717cd875954624f00aecaf6` | Settled-direction consolidation record; unchanged by this patch |
| `ADP-1.2` | `ELBA_WORLD_ARCHITECTURE_DECISION_PACKAGE_v1.2.md` | `930c3a0ec75f1681dc7333fd937b0181b1ae7f051620443a96e9676f5ba392dc` | Substantive source package for this controlled editorial correction |
| `DOCKET-1.0` | `ELBA_WORLD_ARCHITECTURE_DECISION_STATUS_AND_REMAINING_DOCKET_v1.0.md` | `a9eb3e787685a61d5e2c8d783172fe6c65cc9ee5987dd02a40be30d8d88b60f6` | Source AJ and disposition docket for normalization |

The full BC and IAR filenames and hashes remain in ADP-1.1 §0.2 and `BASELINE_CONSOLIDATION_INDEX.json`; this package incorporates them by identity rather than silently substituting current engineering files.

## 0.3 Temporal and capability rule

**[Existing Project Evidence]** The Baseline evidence cutoff is 2026-08-21. At that cutoff it recorded a ten-layer architecture; HWS 3.5.0 as accepted frozen Core; Europe-1890 Capability v1.3.1 as campaign-qualified; a 68-actor ontology with 64 structural runtime countries, 233 technical actor states and 45 institution records; Actual through August 1891, local Canon through February 1891, and an EHS frontier not ahead of February Canon. Those are time-scoped evidence statements, not a claim about live state on 2026-08-24.

**[Existing Review Finding]** The same evidence supports a strong regional, deterministic, auditable and replayable foundation. It does not demonstrate global causal closure, production-level endogenous entity ecology or a resident, independently assured AI historiography system. Controller live-conformance drift, mutable trust-root paths, implicit federate order and qualification category errors remain review findings, not assumed repairs.

## 0.4 Revision lineage

| Artifact | Contribution retained | Defect corrected in this package | Status preserved |
|---|---|---|---|
| ADP-1.0 | Historical world, global scope, actor and EHS problem domains | Premature Option B convergence; mixed decision axes; missing research/boundary/qualification/pipeline/governance | Historical draft, not overwritten |
| IRB-1.1 | IRB-V1-001…013 | All findings mapped in §2.3; no finding becomes approval | Independent review |
| ADP-1.1 | META, DEC-005…009, complete record fields, owner-bound candidate principles | Author-settled directions inserted; actor DEC split; new causal-time, uncertainty, semantic, long-horizon and harm owners | Immediate predecessor draft |
| EFR-1.0 | World/observation/explanation separation, causal sufficiency, resolution, actor and EHS methodology | EFR `[P]` remains proposal and is not self-promoted | Research review |
| DRR-1.0 | Full entity ecology, domain systems, NCP-01…10, stress cases, anti-game, long horizon | Findings converted into owner decisions and candidate mechanisms | Research review |
| ADP-1.2 | Eighteen proposed governance subjects, substantive architecture requirements, candidate mechanisms and risk/claim registers | Dependency/constraint cycles, incomplete AJ labels and missing batch disposition instrument corrected without changing substance | Immediate predecessor draft, not overwritten |

---

# 1. Executive Consolidation Outcome

## 1.1 Architecture position

**[Project Author Direction]** ELBA WORLD is directed toward a continuing artificial historical world that generates history, allows limited actors and record systems to know it, supports later explanation/historiography, and finally produces historical writing. Its research program is plural and prioritized; its world is globally causally present at dynamic resolution; its actor model is a **Dynamic Historical Entity and Agent Ecology**; its EHS may be highly automated but has no world sovereignty; its 1814–1890 foundation remains frozen while 1891+ Actual is generated and progresses independently of Canon/EHS approval.

**[ELBA Proposed Architecture Requirement]** The consolidated architecture therefore consists of eighteen governance subjects: one meta-decision and seventeen architecture decisions. They define mission, frontier, worldhood, coverage, resolution, agency, entity lifecycle, political continuity, collective identity, causal time, uncertainty/branches, epistemic pipeline, EHS/AI, historical semantics, long-horizon continuity, harm representation and non-transitive qualification.

No record below is approved. Author-settled direction removes a question from re-deliberation but does not approve this Board’s proposed mechanism wording, option choice or threshold.

## 1.2 Substantive inheritance from v1.2

All ten substantive changes below were introduced by v1.2 relative to v1.1 and are preserved unchanged. v1.2.1 changes only relation semantics, open-item routing and disposition governance.

1. “V3” becomes a historical working-label lineage, not a product-generation assertion.
2. `DEC-V3-006` no longer asks whether the project is plural; it governs charters, claims, horizons and evaluation beneath the settled priority.
3. `DEC-V3-007` binds asynchronous progression and removes any AI/EHS/Canon progression veto.
4. Global causal coverage and dynamic multi-resolution are both direction-settled; decision work moves to closure responsibility, interfaces, materiality and preservation.
5. Overloaded `DEC-V3-003` is split into four independent subjects.
6. Causal time/execution/composition and uncertainty/ensemble/counterfactual/branch identity become independent decisions.
7. Historical category evolution, 10–100+ year continuity and ethical/harm representation receive explicit owners.
8. Pipeline and EHS decisions are expanded to multi-clock provenance, observer institutions, AI permissions, structural reviewer independence and correction propagation.
9. Qualification retains five non-transitive profiles and adds composition, resolution-change, long-horizon, AI/tool, branch and live-conformance responsibilities.
10. The remaining Author docket is separated from specification-level details.

## 1.3 Consolidated decision disposition

| Proposed record | Subject | Legacy source | Editorial action | Direction state |
|---|---|---|---|---|
| `META-ARCH-001` | System subject/version/trust/authority | `META-V3-001` | **RETAIN + AMEND + NEUTRAL-ID MAP** | META judgment remains |
| `DEC-ARCH-001` | Research program/question/claims | `DEC-V3-006` | **RETAIN + AMEND** | DIR-002 settled |
| `DEC-ARCH-002` | Foundational Canon/simulation frontier | `DEC-V3-007` | **RETAIN + AMEND** | DIR-003 settled |
| `DEC-ARCH-003` | Historical world definition | `DEC-V3-001` | **RETAIN + AMEND** | DIR-001/003/005 bind |
| `DEC-ARCH-004` | Global causal coverage | `DEC-V3-002` | **RETAIN + AMEND** | DIR-004 settled |
| `DEC-ARCH-005` | Resolution governance | `DEC-V3-008` | **RETAIN + EXPAND** | DIR-004 settled |
| `DEC-ARCH-006` | Agency/representation/decision | part of `DEC-V3-003` | **SPLIT** | DIR-005 settled |
| `DEC-ARCH-007` | Entity ecology/lifecycle/lineage | part of `DEC-V3-003` | **SPLIT** | DIR-005 settled |
| `DEC-ARCH-008` | Polity/state/government/regime/sovereignty/territory | part of `DEC-V3-003` | **SPLIT** | DIR-005 settled |
| `DEC-ARCH-009` | Population/collective identity/ethnicity/nation/language | part of `DEC-V3-003` | **SPLIT AS INDEPENDENT DEC** | DIR-005 settled |
| `DEC-ARCH-010` | Causal time/execution/composition | DRR + IAR HWS-GCM-03/04 | **ADD** | Research-supported |
| `DEC-ARCH-011` | Uncertainty/ensemble/counterfactual/branch identity | DRR + EFR + prior pipeline | **ADD** | DIR-002/003 bind |
| `DEC-ARCH-012` | Simulation/observation/evidence/Canon/historiography pipeline | `DEC-V3-009` | **RETAIN + EXPAND** | DIR-001/003 bind |
| `DEC-ARCH-013` | EHS + AI historiography | `DEC-V3-004` | **RETAIN + AMEND** | DIR-006 settled |
| `DEC-ARCH-014` | Historical semantic/category evolution | DRR NCP-02 | **ADD** | Research-supported |
| `DEC-ARCH-015` | Long-horizon world continuity | DRR §§26, 30 | **ADD** | Research-supported |
| `DEC-ARCH-016` | Ethical/harm representation | DRR NCP-09 | **ADD AS INDEPENDENT GOVERNANCE DEC** | Owner proposal requires approval |
| `DEC-ARCH-017` | Qualification/claim framework | `DEC-V3-005` | **RETAIN + EXPAND** | Non-transitivity research-supported |

The neutral IDs are proposed editorial successors. A scope-correct authority may retain, rename or map them without changing the historical identity of earlier files.

**MERGE disposition:** no mandatory decision subject is merged. Shared constraints are owner-bound because mission, worldhood, coverage, resolution, agency, lifecycle, political continuity, population/identity, causal time, branch identity, pipeline, EHS, semantics, long-horizon, harm and qualification operate on different decision axes.  
**DEFER disposition:** no mandatory architecture subject is deferred. Only specification- and profile-design details are deferred under §12.2; they are not treated as missing Project Author answers.

---

# 2. Review Closure and Decision-State Semantics

## 2.1 Four decision states

| State | Use in v1.2.1 | Governance effect |
|---|---|---|
| **AUTHOR-DIRECTION SETTLED** | DIR-001…007 fix the high-level direction; it is not re-asked | Does not approve subordinate proposed text |
| **RESEARCH-SUPPORTED ARCHITECTURE DIRECTION** | Evidence and reviewed scholarship support approval-ready architecture requirements | Still requires scope-correct approval |
| **AUTHOR JUDGMENT STILL REQUIRED** | High-level value, authority, claim or risk-tolerance choice remains | Appears in the compact Artifact 3 docket |
| **SPECIFICATION-LEVEL OPEN** | Architecture responsibility is clear; exact mechanisms/thresholds/formats await Final Specification or qualification design | Must not be dumped back on Project Author by default |

Every `META-ARCH` / `DEC-ARCH` record remains `PROPOSED — APPROVAL REQUIRED`, regardless of which direction state supplies its premise.

## 2.2 Decision record schema and relation semantics

Each record below contains: Decision ID; Decision Level; Question; Subject Identity; Author Direction Binding; Research Foundation; Existing Project Evidence; Decision Axis; Depends On; Cross-cutting Constraints / Coordination; Blocks; Proposed Architecture Requirement; Candidate Mechanisms; Alternatives; Trade-offs; Failure Modes; Anti-game Test; Claim Impact; Qualification Impact; Long-horizon Impact; Reversibility/Supersession; Authority Separation; Evidence Needed to Close; Remaining Open Questions; Status.

Options compare one decision axis. Independently combinable choices are represented as a matrix rather than false A/B/C alternatives.

For v1.2.1, relation labels have the following controlled meaning:

- **True dependency / `Depends On`:** a predecessor subject, authority identity or semantic contract that must exist before the dependent record can take unconditional effect. These edges form an acyclic graph. A same-instrument disposition may be conditional on another row in the batch; that condition does not erase the dependency.
- **Cross-cutting constraint / coordination:** a mandatory consistency obligation owned by an independent DEC. It may be closed in the same batch and does not create a predecessor edge. Reclassification from `Depends On` to this field removes a false cycle; it does **not** weaken or delete the constraint.
- **Qualification-profile closure dependency:** `DEC-ARCH-017` common semantics may be dispositioned once META subject/authority identity exists, but no subject-specific qualification profile may close before its owner DEC and criteria are dispositioned. This is a profile-closure rule, not a reciprocal architecture dependency.
- **`Blocks`:** means that an unresolved record prevents the named downstream architecture/claim/profile from taking unconditional effect. It does not grant Simulation Progression veto. Under `AUTHOR-DIR-003`, only a scope-correctly classified execution-invalid technical/integrity/state-corruption condition may block execution.

## 2.3 IRB-V1-001…013 response register

| Finding | v1.2.1 response | Residual state |
|---|---|---|
| IRB-V1-001 Research objective missing | DIR-002 bound into DEC-ARCH-001; charters/claim semantics remain | **RESPONDED; no re-question of plural mission** |
| IRB-V1-002 Qualification missing | DEC-ARCH-017 expanded to five profiles + composition/resolution/long-horizon/AI/branch/live conformance | **RESPONDED; profiles unapproved** |
| IRB-V1-003 1814/1891 boundary missing | DEC-ARCH-002 binds DIR-003 and explicit inheritance/no-leakage/async progression | **RESPONDED; detailed contract unapproved** |
| IRB-V1-004 Mixed option axes | All records use same-axis alternatives/matrices | **EDITORIALLY CLOSED** |
| IRB-V1-005 Premature Option B | No legacy Option B is treated as selected; author directions and conditional proposals are separate | **EDITORIALLY CLOSED** |
| IRB-V1-006 Circular world/EHS/qualification | 003 world, 012 pipeline, 013 EHS and 017 profiles remain separated; v1.2.1 additionally separates strict dependency from cross-cutting/profile-closure relations | **EDITORIALLY CLOSED; substantive records unchanged** |
| IRB-V1-007 Pipeline owner missing | DEC-ARCH-012 expanded with seven objects and eight clocks | **RESPONDED** |
| IRB-V1-008 System subject/meta missing | META-ARCH-001 retained with neutral label semantics | **RESPONDED; authority judgment remains** |
| IRB-V1-009 Resolution buried | DEC-ARCH-005 independent and expanded | **RESPONDED** |
| IRB-V1-010 EFR `[P]` promoted too quickly | All research proposals remain `[Academic / Methodological Foundation]` or proposed requirements | **EDITORIALLY CLOSED** |
| IRB-V1-011 Record fields incomplete | Full required schema applied to every record | **EDITORIALLY CLOSED** |
| IRB-V1-012 Nominal reviewer independence | DEC-ARCH-013/017 require structural independence | **RESPONDED; minimum threshold judgment remains** |
| IRB-V1-013 Europe core bias | DIR-004 forbids permanent Europe core; 004/005 include anti-bias tests | **DIRECTION SETTLED; mechanisms unapproved** |

---

# 3. Decision Hierarchy and Complete Relation Map

## 3.1 Strict dependency hierarchy

Numeric IDs do not define logical order. Solid arrows below are strict predecessor relations only. The exact matrix in §3.3 is authoritative where the compact diagram groups records.

```mermaid
flowchart TD
    M["META-ARCH-001<br/>Subject / authority"]
    R["001 Research program"]
    F["002 Frontier"]
    W["003 Historical world"]
    C["004 Coverage"]
    G["005 Resolution"]
    E["006 → 007 → 008 → 009<br/>Entity ecology"]
    T["010 Causal time"]
    U["011 Uncertainty / branches"]
    P["012 Pipeline"]
    H["013 EHS / AI"]
    L["015 Long horizon"]

    M --> R
    M --> F
    R --> W
    F --> W
    W --> C
    C --> G
    W --> E
    C --> E
    G --> E
    E --> T
    T --> U
    U --> P
    P --> H
    H --> L
```

`DEC-ARCH-014` strictly depends on META/002/003; `DEC-ARCH-016` strictly depends on META/001/003. They then impose cross-cutting constraints on category- or harm-bearing records without becoming reciprocal predecessors. `DEC-ARCH-017` common semantics strictly depend only on META; its subject-specific profiles close later against their owner DECs.

## 3.2 Cross-cutting constraint overlay

Dashed arrows below mean mandatory consistency or profile-closure obligations, **not** `Depends On` edges. They therefore do not create circular approval order.

```mermaid
flowchart TD
    S["014 Semantic evolution"]
    X["016 Harm governance"]
    Q["017 Qualification semantics"]
    W["World / entity / causal records"]
    P["Pipeline / EHS / product records"]
    L["015 Long-horizon record"]

    S -.-> W
    S -.-> P
    X -.-> W
    X -.-> P
    W -.-> Q
    P -.-> Q
    W -.-> L
    P -.-> L
```

Because a cross-cutting owner may itself require the subject vocabulary established by an earlier record, same-batch disposition must record a consistency condition. Reclassifying that relation does not permit either record to ignore the other.

## 3.3 Direct relation matrix

| Record | True dependencies (`Depends On`) | Cross-cutting constraints / coordination | Unresolved closure effect |
|---|---|---|---|
| META-ARCH-001 | Existing scope-correct authority constitution | None | All records’ subject, authority and status claims remain conditional |
| 001 | META | Coordinate horizon/cut semantics with 002 | Intended use for 003–005, 011–013 and 017 cannot take unconditional effect |
| 002 | META | Coordinate research horizon/claim charter with 001 | Frontier-bound 003, 007–012, 015 and profiles remain conditional |
| 003 | META, 001, 002 | 014 semantic/category constraints; 016 harm/representation constraints | 004–013, 015 and Historical World profile remain conditional |
| 004 | META, 001, 003 | Reciprocal boundary/resolution consistency with 005 | 005, 007–011, 015 and world/causal profiles remain conditional |
| 005 | 001, 003, 004 | 014 semantic preservation; 017 common qualification semantics/profile closure | 006–011, 015 and resolution-change profile remain conditional |
| 006 | 003–005 | 014 semantic/category constraints; 016 harm/representation constraints | 007–013 and agency/causal profiles remain conditional |
| 007 | 002–006 | Coordinate with 010 causal-time and 011 branch semantics; comply with 014/016 | 008, 009, 012, 015 and lifecycle profile remain conditional |
| 008 | 002–007 | Coordinate with 010/011; comply with 014/016 | Political/war/territorial profiles, 009–012, 015 and 017 effects remain conditional |
| 009 | 003–008 | Coordinate with 010/011; comply with 014/016 | Identity/population/language profiles, 010–012, 015 and 017 effects remain conditional |
| 010 | 003–009 | Coordinate with 011 branch semantics and 015 long-horizon composition | 012 and Simulation/Causal/Composition profiles remain conditional |
| 011 | 001–010 | Coordinate long-horizon uncertainty retention with 015 | 012, 013 and forecast/causal/world profile closure remain conditional |
| 012 | 002, 003, 006–011 | 014 semantic/category constraints; 016 harm/representation constraints | 013 and EHS/Product profiles remain conditional |
| 013 | META, 001, 011, 012 | 014 semantic constraints; 016 harm constraints; 017 profile semantics | EHS/Product profiles and official historiographical claim permissions remain conditional |
| 014 | META, 002, 003 | Mandatory consistency for all category-bearing world/EHS records | Long-horizon semantic continuity and relevant profiles remain conditional |
| 015 | 002–014 | 016 harm-preservation constraints; 017 common semantics/profile closure | Long-horizon readiness and corresponding claims remain conditional |
| 016 | META, 001, 003 | Mandatory consistency for 006–015 and 017 harm-bearing profiles/claims | Harm-bearing world mechanisms and products remain unapprovable/unqualifiable |
| 017 | META for common semantics | Each subject-specific profile closes only after its relevant owner DECs/criteria; AJ allocations remain binding | No qualified/ready/credible claim may be asserted |

---

# 4. Candidate Cross-cutting Architecture Invariants and Owners

These are owner-bound proposals, not Canon or approved architecture principles.

| Candidate invariant | Owner record(s) | Failure it prevents |
|---|---|---|
| World state ≠ actor knowledge ≠ observation ≠ evidence ≠ explanation ≠ product | 003, 012, 013 | Omniscience and evidence laundering |
| Actual ≠ Canon; qualification ≠ Canon; qualification ≠ empirical truth | 002, 012, 017 | Status category error |
| Only execution-invalid technical/integrity conditions block progression | 002, 010, 017 | Epistemic/governance monthly veto |
| Global causal presence and resolution are orthogonal | 004, 005 | False global roster counting |
| Minimum causally sufficient resolution + evidence ceiling | 005, 017 | Under-modeling and false precision |
| Promotion cannot invent history; demotion cannot erase commitments | 005, 007, 015 | Resolution discontinuity |
| Entity identity, agency, representation and aggregation are distinct | 006, 007 | Country anthropomorphism |
| Government, regime, polity, state, sovereignty, territory and population are distinct | 008 | Political-transition identity collapse |
| Historical categories are time-bound and versioned | 014 | Anachronism and replay ambiguity |
| Causal order is declared semantics, never manifest/file order | 010 | Hidden causal theory |
| Actual/nonactual lane identity is immutable; narrative reroll is prohibited | 011 | Result shopping and branch contamination |
| World-internal observer institutions may act; post-run EHS may not rewrite Actual | 012 | Reflexive leakage |
| AI reviewer independence is structural, not prompt-based | 013, 017 | AI self-validation |
| Qualification is subject-, scope-, purpose- and claim-bound and non-transitive | 017 | Universal PASS claims |
| Long-run compression and semantic change disclose information loss | 014, 015, 017 | Irrecoverable silent history loss |
| Harmful processes retain actors, coercion, victims, responsibility uncertainty and source silences | 016 | Game-score trivialization |

---

# 5. Decision Records

## 5.1 META-ARCH-001 — System Subject / Version / Trust / Authority

| Field | Consolidated content |
|---|---|
| **Decision ID** | `META-ARCH-001` — provisional neutral successor to `META-V3-001` |
| **Decision Level** | Constitutional meta-decision |
| **Question** | What exact governed subject constitutes an ELBA architecture baseline; how are component versions, trust domains, approval, qualification, Canon and status lifecycle separated? |
| **Subject Identity** | Architecture baseline identity plus its included component/schema/model/trust/authority manifest; not a single HWS build, capability, workflow or filename |
| **Author Direction Binding** | `AUTHOR-DIR-007` — “V3” is only a historical review label; formal nomenclature remains META |
| **Decision Axis** | Subject composition; version namespace; trust boundary; authority allocation; status/supersession lifecycle |
| **Depends On** | Existing scope-correct authority constitution; no other proposed DEC |
| **Cross-cutting Constraints / Coordination** | All DEC identities and status claims must bind to the resulting subject/version/authority contract; this is a META effect, not a reciprocal DEC dependency |
| **Blocks** | Approval identity for every DEC; any architecture-wide approved/qualified/operational claim |
| **Status** | `PROPOSED — AUTHOR / SCOPE-CORRECT AUTHORITY APPROVAL REQUIRED` |

### Research Foundation and Existing Project Evidence

**[Existing Project Evidence]** The baseline contains independently versioned architecture, HWS 3.5.0, Capability 1.3.1, launch, controllers, EHS, Source Ecology and EHRP subjects. The qualified controller inventory and current runtime inventory differ (41 versus 40 files), showing that a label/status alone does not identify executing bytes. Trust-root rebinding and issuer/freshness questions remain review findings.

**[Academic / Methodological Foundation]** EFR/DRR provenance, distributed cognition, VVUQ and long-horizon analysis require exact subject, responsibility, derivation, version and supersession identities; nominal human sign-off is not a substitute for impartiality or live conformance.

### Proposed Architecture Requirement

**[ELBA Proposed Architecture Requirement]** An architecture baseline shall be an identified, append-only governed subject that:

1. enumerates included and excluded component/version/schema/model/configuration/environment/trust domains;
2. preserves independent component version lifecycles rather than forcing one global product number;
3. distinguishes architecture approval, criteria ownership, assessment, qualification decision, status recording/revocation, Canon admission, execution authorization and publication authority;
4. binds each status to exact subject, scope, authority, decision artifact, validity and supersession lineage;
5. declares trust direction among delivery, control plane, qualification evidence, archive, Canon and external authorities;
6. never interprets the old `V3` label as evidence of an approved generation;
7. preserves old artifacts and decisions without retroactive renaming.

### Candidate Mechanisms

**[Candidate Mechanism]** Integrated baseline identity manifest; component compatibility declarations; authority/action matrix; append-only decision and revocation ledger; explicit trust-domain map; live-subject conformance binding; branch/clone/restore identity; historical alias map from `META-V3/DEC-V3` to neutral successor IDs.

### Alternatives and Trade-offs

| Axis | Candidate alternative | Trade-off / disposition |
|---|---|---|
| Subject composition | Loose umbrella label / integrated manifest / monolithic release | Integrated manifest is proposed; loose label is ambiguous, monolith erases independent lifecycles |
| Versioning | One global number / coordinated architecture version + independent components | Coordinated/independent is proposed; compatibility work increases |
| Authority | One principal / separated roles / risk-based controlled role combination | Risk-based separation is proposed; small-project practicality must not be misrepresented as independence |
| Status | Mutable `CURRENT` / append-only decisions + explicit supersession | Append-only is proposed; storage/governance overhead is accepted |

### Consequences, Failure Modes and Anti-game Test

- **Failure Modes:** approval of wrong bytes; inherited `PASS`; trust-root inversion; clone/rollback ambiguity; mutable status rewriting history; same model/person self-certifying through renamed roles.
- **Anti-game / false-precision test:** fail if one global version number or a green status badge hides component identity, trust assumptions, validity or live drift. Fail if authority is represented as an unbounded “admin power.”
- **Claim Impact:** until approved, strongest wording is “Architecture Decision Package v1.2.1 draft.” No `ELBA WORLD V3 approved/qualified/operational` claim is permitted by this package.
- **Qualification Impact:** every profile binds the META subject and live dependencies; a name match never transfers qualification.
- **Long-horizon Impact:** component/schema/model/ontology evolution requires compatibility, revocation, preserved decision history and readable predecessor identities.
- **Reversibility / Supersession:** the meta-decision may be superseded prospectively; doing so triggers review of all dependent DEC/status/qualification claims and may not rename old Actual or Canon artifacts.

### Authority Separation, Evidence Needed to Close and Remaining Open Questions

- **Authority Separation:** Project Author/scope-correct architecture authority commits mission and subject; designated criteria owners define criteria; independent assessors evaluate; a designated qualification authority decides qualification; status registrar records rather than invents decisions; Canon authority remains separate; implementation owners prove conformance but do not self-approve architecture.
- **Evidence Needed to Close:** formal subject boundary; included/external dependency rule; actual authority constitution; trust assumptions; compatibility and status lifecycle; role-conflict controls.
- **[Open — Author Judgment: AJ-01]** Select formal architecture/product nomenclature and approve the authority/trust allocation, including which roles may be combined and what claims that combination forbids.
- **[Open — Specification]** Exact manifest format, identifier encoding, registry representation and compatibility-expression syntax.

---

## 5.2 DEC-ARCH-001 — Research Program / Historical Question / Claim Framework

| Field | Consolidated content |
|---|---|
| **Decision ID** | `DEC-ARCH-001` — successor to `DEC-V3-006` |
| **Decision Level** | Mission / research constitution |
| **Question** | Beneath the settled plural priority, how are question charters, modes, horizons, forecast semantics, claim classes and evaluation separated? |
| **Subject Identity** | Project-level plural research program and each identified research activity/claim charter |
| **Author Direction Binding** | `AUTHOR-DIR-002` is `AUTHOR-DIRECTION SETTLED` |
| **Decision Axis** | Charter strictness; mode identity; forecast language; evaluation contract; claim/publication scope |
| **Depends On** | `META-ARCH-001` |
| **Cross-cutting Constraints / Coordination** | Temporal horizon, information-cutoff and frontier semantics coordinate with `DEC-ARCH-002`; neither record is the strict predecessor of the other |
| **Blocks** | Intended use for 003–005, 011–013 and all profiles in 017 |
| **Status** | `PROPOSED — DIRECTION SETTLED, SUBORDINATE APPROVAL REQUIRED` |

### Research Foundation and Existing Project Evidence

**[Project Author Direction]** The prioritized program is: Actual continuation/conditional future exploration > possibility/counterfactual > mechanism explanation > historiographical product. The Board does not ask again whether ELBA is plural or whether it should become a single-paper model.

**[Existing Project Evidence]** Existing architecture already distinguishes Actual, ensembles/benchmarks, Canon, EHS and product lanes and rejects seed shopping/future peek. Existing evidence does not establish calibrated forecast probability or a universal historical-validity claim.

**[Academic / Methodological Foundation]** EFR/DRR distinguish prediction, explanation, generative sufficiency, counterfactual comparison and narrative responsibility. One realized artificial future cannot validate its own probability; question-relative intended use is required for validation.

### Proposed Architecture Requirement

**[ELBA Proposed Architecture Requirement]** Every research activity that can produce a governed claim shall bind:

- research object and question/contrast;
- mode/lane (`ACTUAL`, forecast/ensemble, counterfactual, benchmark/sensitivity, mechanism analysis, EHS/product);
- actor/spatial/system/network scope and time horizon;
- information cutoff and admissible sources;
- explanatory or predictive goal;
- uncertainty meaning and comparison set;
- evaluation/scoring/falsification or claim-reduction rule;
- permitted and prohibited claim language;
- relationship to—but no power to rewrite—the project-level priority.

Historical questions may emerge from Actual. Emergence of a question does not erase the need to identify its charter before qualification or publication.

### Candidate Mechanisms

**[Candidate Mechanism]** Question charter; lane-specific claim taxonomy; information-cutoff record; forecast precommitment when probability/performance is claimed; rival-mechanism comparison; claim downgrade/abstention rule; project-to-question priority mapping.

### Alternatives and Trade-offs

| Axis | Alternatives | Proposed direction / trade-off |
|---|---|---|
| Charter | No charter / universal one-size charter / mode-specific charter | Mode-specific; added discipline and overhead prevent claim drift |
| Forecast semantics | Conditional trajectory / scenario set / possibility envelope / frequency / calibrated probability | All may exist only under explicit profile; stronger language requires stronger evidence |
| Evaluation | Self-consistency / historical pattern & mechanism tests / prospective or held-out performance | Multi-evidence, purpose-specific; no universal score |
| Question origin | Author-only / governed human+AI proposal / autonomous public claim generation | AI may propose; official/public admission remains permission-bound |

### Consequences, Failure Modes and Anti-game Test

- **Failure Modes:** a plural program becomes “anything goes”; Actual is called most likely; ensemble frequency is called probability; self-generated future validates the generator; narrative appeal selects runs; one metric becomes a victory condition.
- **Anti-game / false-precision test:** fail if research becomes a win-state, score-maximization or story-selection loop; fail if unsupported decimal probability is produced from one Actual or an unqualified ensemble.
- **Claim Impact:** every research claim names mode, horizon, information set, subject and qualification status. Artificial-world forecasts do not imply real-world forecast skill.
- **Qualification Impact:** intended use and claim class enter every Simulation/World/Causal/EHS/Product profile.
- **Long-horizon Impact:** question charters preserve original knowledge horizon and cannot be silently reinterpreted after decades of Actual history.
- **Reversibility / Supersession:** priorities may be prospectively superseded only by Project Author authority; old Actual, results and claims retain their original charter.

### Authority Separation, Evidence Needed to Close and Remaining Open Questions

- **Authority Separation:** Project Author owns project priorities and maximum claim posture; research leads/AI may propose charters; assessors evaluate against the declared question, not rewrite it to pass; publication authority controls release; none can reroll Actual.
- **Evidence Needed to Close:** permitted forecast/claim language and evaluation posture; authority for official research-charter admission; publication risk tolerance.
- **[Open — Author Judgment: AJ-02]** Approve the maximum permitted future-exploration claim language and whether externally communicated probabilities require prospective calibration beyond internal artificial-world evaluation.
- **[Open — Author Judgment: AJ-02]** Decide who may admit AI-generated questions/claims into official or public research products.
- **[Open — Specification]** Exact charter representation, score functions by research family, horizon buckets and workflow fields.

---

## 5.3 DEC-ARCH-002 — Foundational Canon / Simulation Frontier Boundary

| Field | Consolidated content |
|---|---|
| **Decision ID** | `DEC-ARCH-002` — successor to `DEC-V3-007` |
| **Decision Level** | Constitutional temporal and authority boundary |
| **Question** | How is the settled frozen 1814–1890 foundation handed to generated 1891+ Actual while preserving inheritance, UNKNOWN, no future leakage, asynchronous Canon/EHS and correction identity? |
| **Subject Identity** | Foundational Canon interval, exact frontier handoff, Day-0 identity, post-frontier Actual/nonactual branches and their authority/evidence regimes |
| **Author Direction Binding** | `AUTHOR-DIR-003` is `AUTHOR-DIRECTION SETTLED` |
| **Decision Axis** | Exact cut/clock alignment; inheritance completeness; correction class; branch/supersession effect; execution-invalid boundary |
| **Depends On** | META |
| **Cross-cutting Constraints / Coordination** | Research horizons and claim charters from 001 must use the same cut/information semantics; this coordination is not a reciprocal predecessor relation |
| **Blocks** | 003, 007–012, 015 and boundary-bound profiles in 017 |
| **Status** | `PROPOSED — DIRECTION SETTLED, BOUNDARY CONTRACT APPROVAL REQUIRED` |

### Research Foundation and Existing Project Evidence

**[Existing Project Evidence]** Supplied architecture separates Foundational Canon, Day-0/Actual, execution, Freeze/Canon and EHS. Actual output does not self-promote to Canon. EFR/ADP-1.1 identify `1891-01-01` as the frontier and require True State, actor epistemics, UNKNOWN and ongoing processes to remain distinct.

**[Project Author Direction]** 1814–1890 is frozen; 1891+ Actual is generated. AI/EHS/historian/Canon review has no progression veto; only genuine technical/integrity/state-corruption/execution-invalid failure blocks execution. Canon is asynchronous and month is not constitutionally mandatory.

**[Academic / Methodological Foundation]** Historical inheritance, path dependence, valid/knowledge/transaction time and no-future-leakage require a boundary richer than a timestamp.

### Proposed Architecture Requirement

**[ELBA Proposed Architecture Requirement]** The frontier contract shall:

1. state the exact temporal cut and clock alignment;
2. inherit identity/lineage, material stocks/flows, territories/relations, institutions/authority, populations, commitments/liabilities, process state and unresolved conflicts;
3. inherit actor beliefs, memory, secrets, rumor and misperception separately from world truth;
4. preserve `UNKNOWN`, conflicting evidence, model priors and uncertainty without converting them into Canon facts;
5. carry all materially ongoing processes or explicitly record bounded omission/claim reduction;
6. prohibit later Actual, Canon, EHS or real-history information from entering Day-0 actors/world;
7. distinguish provenance addendum, interpretive revision, factual correction and causally material foundation correction;
8. require explicit branch/Day-0 supersession when correction changes reachable history;
9. keep Actual, Canon and EHS frontiers independent;
10. permit progression blocking only for the approved execution-invalid class.

### Candidate Mechanisms

**[Candidate Mechanism]** Constitutional boundary contract; inheritance-surface ledger; ongoing-process register; epistemic-state handoff; UNKNOWN/uncertainty ledger; multi-clock cut; no-leakage audit; correction classification; branch/supersession mapping; execution-validity versus claim/admission effect matrix.

### Alternatives and Trade-offs

| Axis | Alternatives | Proposed direction / trade-off |
|---|---|---|
| Boundary statement | Distributed implicit assumptions / explicit contract | Explicit contract; more governance work, less semantic drift |
| Correction | Silent mutable frontier / addendum-only / class-based addendum-or-new-branch | Class-based; preserves correction while preventing retroactive authoring |
| Execution blocking | Any review failure / technical-integrity invalidity only | Technical-integrity invalidity only, per DIR-003 |
| Cadence | Permanently monthly / architecture-neutral authorized cadence | Cadence-neutral; exact cadence deferred |

### Consequences, Failure Modes and Anti-game Test

- **Failure Modes:** future leakage; “unknown” becomes zero/default; unfinished wars/debts/processes disappear at New Year; correction silently rewrites Actual; Canon delay blocks world; calendar tick becomes governance law.
- **Anti-game / false-precision test:** fail if the frontier resembles a game save with fully known state, clean reset and no ongoing commitments; fail if later history is used to optimize Day-0 inputs.
- **Claim Impact:** Foundational Canon commitment, generated Actual and later Canon are named separately. A complete-inheritance claim needs qualification; this draft grants none.
- **Qualification Impact:** Simulation, World, Causal and EHS profiles bind exact frontier/inheritance/correction state. Boundary change is a requalification trigger.
- **Long-horizon Impact:** all later entity lineage, memory, semantic mappings and source histories trace to the identified handoff.
- **Reversibility / Supersession:** a material frontier correction is prospective through an explicit new identity; old Actual/Canon disposition is separately governed and never silently erased.

### Authority Separation, Evidence Needed to Close and Remaining Open Questions

- **Authority Separation:** Foundational Canon authority owns pre-frontier commitment/correction; architecture authority owns handoff rules; execution authority applies valid progression; qualifier assesses conformance; Canon authority admits post-frontier Canon; EHS controls research admissibility only.
- **Evidence Needed to Close:** exact cut semantics; inheritance inventory; existing correction/branch authority; execution-invalid taxonomy and effects.
- **[Open — Author Judgment: AJ-03]** Allocate classification authority, evidence and appeal for the already-settled boundary between execution-invalid conditions and non-blocking historical/claim/Canon/EHS review failure.
- **[Open — Author Judgment: AJ-03]** Allocate correction/supersession authority for deciding when a causally material Foundational correction invalidates the inherited Day-0 identity and therefore requires a new branch rather than an addendum.
- **[Open — Specification]** Exact cadence, checkpoint frequency, timestamp encoding and detailed inheritance serialization.

---

## 5.4 DEC-ARCH-003 — Historical World Definition and Minimum Sufficiency

| Field | Consolidated content |
|---|---|
| **Decision ID** | `DEC-ARCH-003` — successor to `DEC-V3-001` |
| **Decision Level** | Historical-world conceptual constitution |
| **Question** | What minimum conditions distinguish an experimental historical world from a state-transition simulator or event generator? |
| **Subject Identity** | A declared-scope artificial historical world and its inheritance, entity, causal, material, epistemic and observation-generating conditions |
| **Author Direction Binding** | DIR-001, DIR-003 and DIR-005 bind the process, frontier and entity-ecology direction |
| **Decision Axis** | Minimum worldhood breadth by intended use; placement of retrospective interpretation is already separated to 012/013 |
| **Depends On** | META, 001, 002 |
| **Cross-cutting Constraints / Coordination** | Mandatory semantic/category consistency from 014 and harm/representation consistency from 016; both remain binding without becoming reciprocal prerequisites |
| **Blocks** | 004–013, 015 and Historical World Qualification in 017 |
| **Status** | `PROPOSED — RESEARCH-SUPPORTED ARCHITECTURE DIRECTION` |

### Research Foundation and Existing Project Evidence

**[Existing Project Evidence]** The ten-layer baseline, HWS deterministic/replay strengths, actor/institution/relationship state and explicit `UNKNOWN` provide a strong foundation. Current equal-shaped country records, sparse domains and regional boundary do not by themselves establish historical-world sufficiency.

**[Academic / Methodological Foundation]** EFR and DRR converge on inherited state, situated actors, institutions, constraints, causal lineage, multiple temporalities, limited knowledge and trace production. More variables or exact numbers do not equal historical realism.

### Proposed Architecture Requirement

**[ELBA Proposed Architecture Requirement]** A historical world, relative to an intended use, shall minimally contain:

1. **World state:** identified entities, relations, territories, stocks, flows, environments and uncertainty;
2. **Temporal inheritance:** persistence, decay, commitments, irreversible/semireversible effects and ongoing processes;
3. **Dynamic entity ecology:** entities that can exist without agency, agents with situated capacity, representation and lifecycle;
4. **Institutions:** formal/informal rules, offices, authority, rights, obligations, sanctions, legitimacy and change;
5. **Constraints:** demographic, economic, fiscal, military, technological, infrastructural, ecological, disease, spatial and resource consequences;
6. **Causality:** declared mechanisms, actions, structures, stochastic/boundary inputs, timing and traceable effects;
7. **Observation conditions:** actor knowledge and world-generated traces/records, including loss, silence, classification and access;
8. **Interpretability boundary:** later explanation is required for the broader ELBA research architecture but does not constitute world events or self-qualify worldhood;
9. **Global responsibility:** material actors/systems/networks/flows outside focal resolution remain causally represented or explicitly residualized;
10. **Historical categories and harm:** categories are time-bound; coercion and affected populations cannot disappear into neutral scores.

### Candidate Mechanisms

**[Candidate Mechanism]** Worldhood responsibility matrix by research use; stocks/flows/relations/commitments/processes inventory; entity/agency distinction; mechanism-to-trace lineage; observation-producing world contract; domain causal interfaces; explicit unknown/residual ledger; claim-relative sufficiency assessment.

### Alternatives and Trade-offs

| Same axis: minimum worldhood breadth | Strength | Risk / disposition |
|---|---|---|
| Computational state/events only | Cheap and replayable | Rejected as insufficient directionally; can be a technical simulator, not the target historical world |
| Historical process without source/observation production | Stronger causality | May create omniscient downstream history; only acceptable for tightly limited analytical subjects |
| Historical process + observation-producing conditions | Supports Author process and historiography | Proposed default; higher evidence/model burden |

### Consequences, Failure Modes and Anti-game Test

- **Failure Modes:** country table mistaken for world; decorative institutions; consequences reset each tick; environmental/financial/demographic systems exogenous without residual; actors know world truth; EHS text fills missing mechanisms.
- **Anti-game / false-precision test:** fail if the world can be reduced to fixed countries, personality scores, event cards, tech levels and unsupported exact numbers while still claiming historical sufficiency.
- **Claim Impact:** approval would define criteria only. A concrete world must still be qualified for a declared use; no current global/historical-world claim follows.
- **Qualification Impact:** 017 assesses each minimum responsibility and justified abstraction at a claim-specific resolution/evidence ceiling.
- **Long-horizon Impact:** worldhood must survive entity birth/death, regime change, global recentering, semantic change, compression and model supersession.
- **Reversibility / Supersession:** broadening/reducing worldhood changes downstream criteria and claims but cannot retrospectively delete identified Actual events or Canon.

### Authority Separation, Evidence Needed to Close and Remaining Open Questions

- **Authority Separation:** architecture defines minimum responsibilities; domain historians/scientists supply criteria; implementation demonstrates representation; independent qualification assesses; EHS interprets; Canon authority remains separate.
- **Evidence Needed to Close:** scope-correct approval of the responsibility set and allowed use-specific reductions; domain profiles and stress evidence follow later.
- **[Batch disposition — not a new AJ]** Whether to accept, amend, defer or reject this proposed minimum is recorded in the §13 batch row for 003. This does not reopen observation, dynamic-actor or global-presence direction. Any maximum claim exception routes to AJ-02/AJ-04; numerical sufficiency criteria are specification/profile-level.
- **[Open — Specification]** Exact domain variables, model forms, data sources, numerical thresholds and runtime representation.

---

## 5.5 DEC-ARCH-004 — Global Causal Coverage and Boundary Responsibility

| Field | Consolidated content |
|---|---|
| **Decision ID** | `DEC-ARCH-004` — successor to `DEC-V3-002` |
| **Decision Level** | World scope / causal responsibility |
| **Question** | How must actors, systems, networks, relationships and boundary flows remain globally causally present for a declared research use? |
| **Subject Identity** | Whole-world causal universe and question/claim-relative coverage contract; not a country count |
| **Author Direction Binding** | `AUTHOR-DIR-004`: global causal coverage is settled; Europe is not a permanent ontology core |
| **Decision Axis** | Coverage duty; boundary treatment; topology; reciprocity; residual/closure claim—orthogonal, combinable axes |
| **Depends On** | META, 001, 003 |
| **Cross-cutting Constraints / Coordination** | Reciprocal boundary/resolution consistency with 005; 005 consumes the coverage contract, while 004 does not depend on 005 for its own subject definition |
| **Blocks** | 005, 007–011, 015 and world/causal profiles in 017 |
| **Status** | `PROPOSED — DIRECTION SETTLED, COVERAGE CONTRACT APPROVAL REQUIRED` |

### Research Foundation and Existing Project Evidence

**[Existing Project Evidence]** The reviewed runtime is Europe-1890 plus bounded external actors, with 64 structural countries in a 68-actor ontology. Qing/China, Japan and Korea/Joseon are absent; migration and general territorial-owner sets are empty; no rest-of-world, world-price, global capital/currency or global environmental propagation node is demonstrated. Internal roster reference closure is not global causal closure.

**[Existing Review Finding]** IAR HWS-GCM-01/02/05/06 and risks R-02/R-12 reject any inference from replay/edge counts/qualification labels to global historical or causal validity.

**[Academic / Methodological Foundation]** Global history, world-system approaches, network science and DRR support relational responsibility across polities, empires, markets, migrations, ecologies, information and transnational actors. No single world-system theory is adopted as historical law; closure is claim-, horizon- and mechanism-relative.

### Proposed Architecture Requirement

**[ELBA Proposed Architecture Requirement]** For every governed research claim, global coverage shall identify:

- materially relevant persons/collectives/polities/empires/dependencies and non-state actors;
- production, trade, commodity, price, credit, capital, currency, debt and labor systems;
- migration, diaspora, transport, shipping, communication, media and knowledge networks;
- alliances, coercion, war, colonial relations, recognition and territorial/sovereignty relations;
- environment, resources, agriculture, weather, disease and ecological propagation;
- reciprocal effects from low-resolution/non-focal entities back into focal entities;
- omitted/residual mechanisms, uncertainty, time horizon and allowed claims.

“Global” requires causal presence and accountable boundaries, not uniform detail or equal evidence. A focal core may move with historical materiality and question; no fixed Europe ontology is allowed.

### Candidate Mechanisms

**[Candidate Mechanism]** Global causal-presence register; typed actor/system/network/flow responsibility map; reciprocal boundary contracts; endogenous/interface/hybrid treatment declared per mechanism; rest-of-world or regional residuals with feedback and uncertainty; materiality horizon review; omitted-variable/residual ledger; closure challenge and claim downgrade.

### Alternatives and Trade-offs

| Axis | Candidate choices | Proposed handling |
|---|---|---|
| Mechanism placement | Fully endogenous / governed interface / hybrid | Select per materiality and evidence; interfaces must be reciprocal and bounded |
| Topology | Uniform monolith / federated systems / adaptive core-interface | Federated/adaptive permitted; topology does not determine ontology |
| Closure claim | Absolute global badge / claim-relative sufficiency | Claim-relative sufficiency proposed |
| Boundary uncertainty | Ignore / fixed shock / explicit stochastic/structural residual | Explicit residual with sensitivity/claim limits proposed |

### Consequences, Failure Modes and Anti-game Test

- **Trade-offs:** broader causal responsibility raises cost and uncertainty; interfaces control cost but can erase agency or feedback; monolithic detail increases false precision.
- **Failure Modes:** global-by-country-count; non-focal world only injects shocks and never acts; Europe-centred materiality feedback loop; missing migration/finance/environment; interface values interpreted as known history.
- **Anti-game / false-precision test:** fail if the world is a fixed country roster with diplomatic/trade edges and a generic “rest of world” event deck; fail if exact global flows exceed evidence.
- **Claim Impact:** `global` may be used only with declared mechanism/horizon/residual scope and qualification. Existing evidence supports no such current global claim.
- **Qualification Impact:** Historical World and Causal Model profiles test reciprocal coverage, boundary residual and sensitivity. Constituent regional passes do not compose automatically.
- **Long-horizon Impact:** coverage must allow historical centres, trade routes, empires, technologies and crises to recenter outside Europe without ontology replacement.
- **Reversibility / Supersession:** coverage contracts may expand/change prospectively; material changes can alter branch/model qualification and cannot rewrite prior Actual silently.

### Authority Separation, Evidence Needed to Close and Remaining Open Questions

- **Authority Separation:** architecture defines coverage responsibility; domain owners propose mechanism treatment; qualification evaluates claim-relative adequacy; research authority declares intended use; no implementation owner self-declares “global.”
- **Evidence Needed to Close:** approved materiality/closure responsibility, boundary reciprocity rule, global claim language and owner of residual acceptance.
- **[Open — Author Judgment: AJ-04]** Approve the maximum strength of a project-level “global” claim and the governance owner for accepting residual causal risk.
- **[Open — Specification]** Exact topology, geographic partitions, interfaces, data sources, thresholds and computational allocation by profile.

---

## 5.6 DEC-ARCH-005 — Dynamic Multi-resolution Governance

| Field | Consolidated content |
|---|---|
| **Decision ID** | `DEC-ARCH-005` — successor to `DEC-V3-008` |
| **Decision Level** | Cross-cutting world/resolution governance |
| **Question** | How can resolution rise and fall without inventing history, deleting commitments, exceeding evidence or locking Europe into permanent focus? |
| **Subject Identity** | Temporal, spatial, actor, institutional, material, information, causal and observation resolution profiles and their transitions |
| **Author Direction Binding** | `AUTHOR-DIR-004`: dynamic multi-resolution and preservation obligations are settled |
| **Decision Axis** | Resolution vector; promotion/demotion trigger; preservation/loss; hysteresis; evidence ceiling; requalification |
| **Depends On** | 001, 003, 004 |
| **Cross-cutting Constraints / Coordination** | 014 governs semantic/category preservation; 017 supplies common qualification semantics and profile-closure rules; neither is a reciprocal predecessor of this architecture requirement |
| **Blocks** | 006–011, 015 and resolution-change qualification |
| **Status** | `PROPOSED — DIRECTION SETTLED, GOVERNANCE CONTRACT APPROVAL REQUIRED` |

### Research Foundation and Existing Project Evidence

**[Existing Project Evidence]** Current actors share a top-level state shape but institution, actor, source, spatial and historical resolution is uneven. Equal schema is not equal resolution, and many values are `QUALIFIED_UNKNOWN` or derived interfaces.

**[Academic / Methodological Foundation]** EFR/DRR establish resolution as a vector constrained by minimum causal sufficiency and an evidence ceiling. Aggregation creates ecological, spatial and temporal error; adaptive resolution creates promotion history, consistency, hysteresis and information-debt problems.

### Proposed Architecture Requirement

**[ELBA Proposed Architecture Requirement]** Every resolution profile and transition shall:

1. specify all eight resolution dimensions independently;
2. justify a causal floor and evidence ceiling for the declared question/horizon;
3. preserve identity, aliases, lineage, valid-time state, relationships, membership, authority, ownership, commitments, debt/treaties/wars/projects, demographic/material heterogeneity, uncertainty, event/process history, actor memory and source history;
4. record information loss, residual error and future recoverability as a loss budget/information debt;
5. use hysteresis so promotion/demotion does not oscillate or game thresholds;
6. prevent low evidence visibility from being treated as low causal materiality;
7. require consistency/conservation checks across aggregation/disaggregation;
8. trigger scope-correct requalification when claim-supporting semantics materially change.

### Candidate Mechanisms

**[Candidate Mechanism]** Multi-axis resolution profile; causally sufficient floor/evidence ceiling review; promotion packet sourced from preserved latent distributions and history; demotion summary with open commitments; information-debt ledger; loss/recoverability statement; hysteresis window; materiality panel combining current/potential influence, network position, uncertainty, commitments, research exposure and visibility-bias controls.

### Alternatives and Trade-offs

| Axis | Candidate choices | Proposed handling |
|---|---|---|
| Transition trigger | Fixed schedule / automatic materiality / governed trigger / hybrid | Hybrid proposed; emergencies may automate within approved envelope |
| Internal preservation | Exact microstate / sufficient statistics + latent heterogeneity / irreversible collapse | Purpose-specific sufficient preservation; loss disclosed |
| Demotion | Immediate / hysteretic / never | Hysteretic and reversible where claims require; “never” is unaffordable |
| Evidence conflict | Fill detail / keep uncertainty / reduce claim | Keep uncertainty or reduce claim; never invent detail |

### Consequences, Failure Modes and Anti-game Test

- **Trade-offs:** preservation increases compute/archive cost; compression can create irrecoverable uncertainty; conservative hysteresis reduces agility.
- **Failure Modes:** promotion fabricates persons/relations/past; demotion erases debts/wars/minorities; all dimensions move together; Europe-based metrics make Europe permanent; resolution is treated as UI detail.
- **Anti-game / false-precision test:** fail if zooming in reveals an automatically populated “true” past, if zooming out deletes inconvenient obligations, or if actors level up/down like game units.
- **Claim Impact:** resolution labels are not quality claims. Every claim declares applicable profile, evidence ceiling and loss.
- **Qualification Impact:** transition qualification is independent of source profile; composition/conservation and claim impact must be reassessed.
- **Long-horizon Impact:** information debt and repeated churn accumulate; recoverability, bias and obsolete compression must be re-audited over 10–100+ years.
- **Reversibility / Supersession:** profile changes are prospective and lineage-bound; irreversible loss must remain disclosed even if later models improve.

### Authority Separation, Evidence Needed to Close and Remaining Open Questions

- **Authority Separation:** architecture owns preservation duties; research/domain owners propose materiality; automated transitions operate only inside approved envelopes; independent qualification evaluates transitions; Author does not choose numerical thresholds by default.
- **Evidence Needed to Close:** approval of preservation contract, materiality anti-bias factors, loss/recoverability responsibility and transition authority.
- **[Open — Author Judgment: AJ-04]** Approve who accepts irrecoverable information loss and the risk class at which promotion/demotion requires governance rather than automatic execution; numerical triggers remain specification-level.
- **[Open — Specification]** Numerical thresholds, data structures, exact summaries, compute budgets and scheduling algorithms.

---

## 5.7 DEC-ARCH-006 — Agency / Representation / Decision Architecture

| Field | Consolidated content |
|---|---|
| **Decision ID** | `DEC-ARCH-006` — split from `DEC-V3-003` |
| **Decision Level** | Historical agency and institutional action |
| **Question** | Which entities can act, who may represent whom, on what information/authority/capacity and through what decision process? |
| **Subject Identity** | Persons and collective entities that may gain/lose agency; offices/representatives; decision and action traces |
| **Author Direction Binding** | `AUTHOR-DIR-005`: dynamic entity-and-agent ecology, not a country super-agent |
| **Decision Axis** | Agency attribution; representation; authority/capacity; cognition/memory; decision mechanism; learning/repertoire |
| **Depends On** | 003–005 |
| **Cross-cutting Constraints / Coordination** | Mandatory semantic/category constraints from 014 and harm/representation constraints from 016 |
| **Blocks** | 007–013 and agency/causal profiles in 017 |
| **Status** | `PROPOSED — DIRECTION SETTLED, ARCHITECTURE REQUIREMENT APPROVAL REQUIRED` |

### Research Foundation and Existing Project Evidence

**[Existing Project Evidence]** HWS distinguishes persons, offices, institutions, factions and organizations and provides perception/procedure primitives. Reviewed production behavior nevertheless uses largely fixed roles/goals/repertoires; foreign information can remain stale; persons and transnational actors are not demonstrated as first-class decision agents.

**[Academic / Methodological Foundation]** DRR combines bounded rationality, logic of appropriateness, perception/misperception, organizational process, authority and collective representation. Entity, agent, represented collective and analytical aggregate are orthogonal concepts.

### Proposed Architecture Requirement

**[ELBA Proposed Architecture Requirement]** Agency shall be attributed only where an entity has a time-bounded decision capacity. An action trace must identify:

- acting entity/person/collective and represented entity;
- office, mandate, delegation, jurisdiction and contestation;
- legal/de facto authority versus material capacity/compliance;
- interests, commitments, legitimacy needs and institutional role;
- information access, belief, perception/misperception and uncertainty;
- personal, institutional, collective and strategic memory carriers;
- agenda setting, deliberation, veto, delegation and decision mechanism;
- relationships, coalitions and obligations;
- available repertoire and its historical formation;
- adaptation/learning and consequences for future decisions.

Material/structural state vectors remain valid world-state layers, but they are not themselves the complete historical actor. Not every entity is an agent; not every aggregate has a will; no country is presumed internally unitary.

### Candidate Mechanisms

**[Candidate Mechanism]** Agency eligibility/activation; representation mandate and contestation; person-office separation; authority-capacity-compliance chain; actor information horizon; decision rationale/alternatives trace; coalition and veto process; repertoire formation; memory carrier/persistence; learning with bounded adaptation and institutional constraint.

### Alternatives and Trade-offs

| Axis | Alternatives | Proposed handling |
|---|---|---|
| Collective action | Unified utility / institutional decision process / distributed coalition | Select by entity and resolution; no universal rational actor |
| Representation | Automatic office-to-state / explicit mandate / de facto control only | Explicit plural mandate with legal/de facto distinction |
| Cognition | Omniscient / common public state / situated information | Situated information required |
| Learning | Fixed preferences / unrestricted adaptation / bounded historically carried learning | Bounded learning proposed |

### Consequences, Failure Modes and Anti-game Test

- **Failure Modes:** state anthropomorphism; person=office; authority=capacity; group category=unified agent; actor knows true state; fixed universal action menus; “AI personality” invents motives.
- **Anti-game / false-precision test:** fail if agency is reducible to aggression/militarism/populism sliders plus a universal menu, or if a national AI optimizes a game-like objective with omniscient inputs.
- **Claim Impact:** decision claims require identified representative, information horizon, authority and trace; inferred motives remain interpretation, not world fact, unless represented as actor belief/commitment.
- **Qualification Impact:** agency qualification tests authorization, cognition, decision semantics and evolving repertoire separately from material state.
- **Long-horizon Impact:** persons leave offices; organizations learn/forget; representation and legitimacy change; memory carriers may die or be institutionalized.
- **Reversibility / Supersession:** agency-model change preserves old action/authority traces and triggers claim/profile review; it does not rewrite motives after the fact.

### Authority Separation, Evidence Needed to Close and Remaining Open Questions

- **Authority Separation:** architecture defines agency/representation responsibilities; domain models instantiate them; qualification tests; EHS may infer but not author world motives; Canon authority remains separate.
- **Evidence Needed to Close:** approved minimum trace/representation responsibilities and exceptions by low resolution.
- **[Open — Author Judgment: AJ-05]** Allocate authority for contested representation. Acceptance or amendment of the proposed minimum representation/agency constitution is handled by the §13 batch row for 006 and does not reopen the settled upgrade beyond a country state vector.
- **[Open — Specification]** Decision algorithms, utility/reasoning forms, memory encodings, learning rates and entity-specific repertoires.

---

## 5.8 DEC-ARCH-007 — Historical Entity Ecology / Lifecycle / Lineage

| Field | Consolidated content |
|---|---|
| **Decision ID** | `DEC-ARCH-007` — split from `DEC-V3-003` |
| **Decision Level** | World ontology and lifecycle constitution |
| **Question** | How do historical entities form, persist, transform, gain/lose agency, split, merge, collapse, dissolve, die and transmit lineage? |
| **Subject Identity** | Persons, offices, organizations, factions, movements, governments, regimes, polities, states, empires, dependencies, colonies, territories, populations, communities, diasporas, networks and future forms |
| **Author Direction Binding** | `AUTHOR-DIR-005` is direction-settled |
| **Decision Axis** | Identity persistence; lifecycle transition; lineage; emergence; capture/incapacity; conservation; future entity kinds |
| **Depends On** | 002–006 |
| **Cross-cutting Constraints / Coordination** | Coordinate lifecycle timing/branch identity with 010/011 and comply with 014/016; 010/011 are downstream semantic integrators, not predecessors of 007 |
| **Blocks** | 008, 009, 012, 015 and lifecycle qualification |
| **Status** | `PROPOSED — DIRECTION SETTLED, ECOLOGY CONTRACT APPROVAL REQUIRED` |

### Research Foundation and Existing Project Evidence

**[Existing Project Evidence]** Lifecycle mutation primitives exist, but polity/territory are not lifecycle kinds in reviewed production, production federates do not demonstrate endogenous use, succession records are unknown and February–August actor core attributes did not evolve.

**[Academic / Methodological Foundation]** Organizational ecology, contentious politics, network science and historical sociology treat formation, institutionalization, mortality, boundary activation, capture and lineage as processes. DRR NCP-10 requires stocks/commitments not vanish during entity change.

### Proposed Architecture Requirement

**[ELBA Proposed Architecture Requirement]** Every identity-bearing entity shall have:

- a type-specific but extensible identity and valid-time existence;
- aliases, membership, boundaries, relations and lineage;
- conditions for formation, institutionalization, activation/incapacity and dissolution;
- separate agency status and representation links;
- typed split/merge/transform/capture/succession effects;
- conservation or explicit residual accounting for persons/populations, territory, assets, liabilities, forces, records and commitments;
- preserved history, uncertainty and source traces after death/dissolution;
- admissible formation prerequisites so emergence is causal rather than arbitrary invention;
- a governed path for novel historical entity forms without silent ontology drift.

### Candidate Mechanisms

**[Candidate Mechanism]** Entity lifecycle/lineage contract; formation prerequisites (actors/resources/relations/opportunity); membership/boundary process; agency activation/deactivation; split/merge inheritance allocation; capture versus identity continuity; extinct-entity archival identity; unresolved-successor state; conservation/residual ledger; category-extension review.

### Alternatives and Trade-offs

| Axis | Alternatives | Proposed handling |
|---|---|---|
| Roster | Permanent / author-added only / endogenous governed lifecycle | Endogenous governed lifecycle proposed |
| Identity change | Rename in place / always new entity / typed continuity/lineage | Typed continuity/lineage proposed |
| Emergence | Pre-enumerated only / unrestricted AI invention / causal prerequisites + bounded generativity | Bounded generativity proposed |
| Death | Delete / archive-only / inactive identity with lineage and residual obligations | Inactive preserved identity proposed |

### Consequences, Failure Modes and Anti-game Test

- **Failure Modes:** permanent roster; label-only lifecycle; arbitrary AI-created movement; deleted dead entities break references; merge duplicates assets; split loses debt/people; organization and group category conflated.
- **Anti-game / false-precision test:** fail if entities spawn from event cards, disappear when off-map, or upgrade through predetermined trees; fail if “new movement” is merely generated prose without carriers/resources/relations.
- **Claim Impact:** entity-continuity and emergence claims require lineage and causal formation trace; absence of representation at low resolution is not absence from the world.
- **Qualification Impact:** lifecycle, conservation, reference integrity, resolution transitions and long-horizon growth require distinct evidence; API presence is not production qualification.
- **Long-horizon Impact:** entity explosion, dangling references, archive growth and novel categories require retention, compression and version governance.
- **Reversibility / Supersession:** identity corrections use explicit mapping/supersession; previously identified entities are not silently merged or deleted.

### Authority Separation, Evidence Needed to Close and Remaining Open Questions

- **Authority Separation:** architecture sets identity/lifecycle duties; world mechanisms generate transitions; qualifiers assess; EHS names/interprets but cannot create world entities; Canon commits separately.
- **Evidence Needed to Close:** minimum entity families, continuity/conservation duties, category-extension authority and claim-relative aggregation exceptions.
- **[Open — Author Judgment: AJ-05]** Approve the authority boundary for introducing a genuinely new entity category during long-running Actual history.
- **[Open — Specification]** Exact type registry, lifecycle transition rules, identifiers and performance/retention mechanisms.

---

## 5.9 DEC-ARCH-008 — Polity / State / Government / Regime / Sovereignty / Territory Continuity and Succession

| Field | Consolidated content |
|---|---|
| **Decision ID** | `DEC-ARCH-008` — split from `DEC-V3-003` |
| **Decision Level** | Political-order continuity and succession constitution |
| **Question** | How are political transformation, competing rule, territorial control, sovereignty, state continuity/death and successor inheritance distinguished? |
| **Subject Identity** | Government, regime, polity, state, empire, dependency/colony, sovereignty claims, territory/control and predecessor/successor relations |
| **Author Direction Binding** | DIR-005; DIR-003 for frontier and post-frontier authority |
| **Decision Axis** | Political layer identity; fast/medium/slow transition; sovereignty bundle; continuity/succession; inheritance allocation; recognition/contestation |
| **Depends On** | 002–007 |
| **Cross-cutting Constraints / Coordination** | Coordinate transition timing and branch identity with 010/011; comply with 014 semantic and 016 harm constraints |
| **Blocks** | Political/war/territorial causal profiles, 012, 015, 017 |
| **Status** | `PROPOSED — RESEARCH-SUPPORTED ARCHITECTURE DIRECTION` |

### Research Foundation and Existing Project Evidence

**[Existing Project Evidence]** Current country/polity and territory are not demonstrated lifecycle entities; office succession is not atomically bound to actor identity; succession records are `UNKNOWN_BEYOND_CURRENT_DAY0_HOLDER`. These are limits, not proof that such transitions cannot be added later.

**[Academic / Methodological Foundation]** DRR distinguishes government, regime, state continuity, recognition, effective control and succession. International-law practice does not supply one automatic inheritance formula. Coups, revolutions and civil wars change layers at different rates.

### Proposed Architecture Requirement

**[ELBA Proposed Architecture Requirement]** Political order shall represent separately:

1. government claims and officeholders;
2. regime rules for access, allocation, constraint and legitimacy;
3. polity/state identity and continuity claims;
4. empire/federation/confederation/dependency/colony constituent relations;
5. territory, jurisdiction, control, occupation and boundary history;
6. sovereignty as a bundle: legal claim, effective control, administration, external representation, fiscal extraction, coercive command and actor-specific recognition;
7. multiple/competing governments, governments-in-exile and de facto entities;
8. state formation/death, union, secession, partition, annexation, occupation, protectorate, decolonization and sovereignty transfer as processes;
9. predecessor/successor allocation for territory, population/citizenship/subjecthood, debt/assets, treaties/obligations, armed forces, institutions/offices, archives/records, recognition and memory;
10. unresolved/contested inheritance rather than forced certainty.

### Candidate Mechanisms

**[Candidate Mechanism]** Layered transition profile:

- **Immediate/fast:** office control, command access, custody, proclamations, emergency authority and information access;
- **Medium:** coalition, legal procedure, administrative compliance, recognition, fiscal control, force loyalty and institutional capture;
- **Long:** capacity, legitimacy, identity, language, land/property, demographic composition, strategic culture and collective memory.

Additional mechanisms: competing-control map; recognition relation by recognizer; sovereignty bundle; transition transaction with invariants; predecessor/successor inheritance matrix; disputed/residual allocation; civil-war multi-authority state.

### Alternatives and Trade-offs

| Axis | Alternatives | Proposed handling |
|---|---|---|
| Political transition | One event/score change / layered process | Layered process required |
| State continuity | Automatic continuity / automatic death / typed contested determination | Typed contested determination |
| Inheritance | All-or-nothing / category-by-category | Category-by-category with residuals |
| Recognition | Global Boolean / actor-specific relation | Actor-specific relation |

### Consequences, Failure Modes and Anti-game Test

- **Failure Modes:** coup kills state; new regime instantly changes population/identity/capacity; capital capture equals territorial control; one recognition flag; successor inherits everything/nothing; civil war represented as one national debuff.
- **Anti-game / false-precision test:** fail if revolution is `stability -10`, militarism `+0.3`, if borders flip like map tiles without people/authority/obligations, or if factions are temporary combat units without lineage.
- **Claim Impact:** “state died,” “regime changed,” “territory transferred” and “successor inherited” become distinct qualified claims.
- **Qualification Impact:** transition invariants, authority/identity atomicity, inheritance conservation, recognition semantics and source/observation consequences are evaluated separately.
- **Long-horizon Impact:** recurring transitions accumulate treaties, debt, archives, displaced populations, memory and contested claims; successor ambiguity may persist for decades.
- **Reversibility / Supersession:** later recognition or legal settlement can supersede interpretation/status but cannot retroactively erase identified control/events; material identity corrections require lineage action.

### Authority Separation, Evidence Needed to Close and Remaining Open Questions

- **Authority Separation:** architecture defines categories/invariants; world mechanisms determine Actual transitions within authorized scope; domain/legal/historical assessors evaluate; Canon authority admits; EHS interprets contested continuity without deciding world events.
- **Evidence Needed to Close:** approved political-layer distinctions, transition invariants, inheritance categories, owner of Actual-operational continuity classification and treatment of unresolved sovereignty.
- **[Open — Author Judgment: AJ-05]** Approve the authority that may make an operational continuity/succession classification for Actual while preserving later Canon/EHS contestation.
- **[Open — Specification]** Detailed transition rules, timing distributions, territorial geometry, recognition procedures and domain-specific inheritance calculations.

---

## 5.10 DEC-ARCH-009 — Population / Collective Identity / Ethnicity / Nation / Language Dynamics

| Field | Consolidated content |
|---|---|
| **Decision ID** | `DEC-ARCH-009` — independent split from `DEC-V3-003` |
| **Decision Level** | Demographic and collective-identity world architecture |
| **Question** | How do populations and time-bound collective identities/categories form, change, interact and become mobilized without primordialism or language/ethnicity equivalence? |
| **Subject Identity** | Persons/households/cohorts; migration/diaspora; ethnic, national, regional, religious, class/estate and imperial identities; language communities and classifications |
| **Author Direction Binding** | DIR-005; global/preservation requirements from DIR-004 |
| **Decision Axis** | Demographic representation; category/self-identification; groupness/organization; mobilization; institutional classification; language use; assimilation/shift; uncertainty |
| **Depends On** | 003–008 |
| **Cross-cutting Constraints / Coordination** | Coordinate population/identity timing and branch semantics with 010/011; comply with 014 semantic and 016 harm constraints |
| **Blocks** | Identity/population/language causal profiles, 012, 015, 017 |
| **Status** | `PROPOSED — INDEPENDENT DEC JUSTIFIED BY RESEARCH` |

### Research Foundation and Existing Project Evidence

**[Existing Project Evidence]** Current runtime has no migration edges and no demonstrated endogenous collective-identity or language lifecycle. Current country population values and actor records cannot establish the required ecology.

**[Academic / Methodological Foundation]** Nationalism/ethnicity research rejects fixed primordial groups and distinguishes categories, self-identification, organization and mobilized groupness. Language research distinguishes L1/L2, multilingualism, domain of use, literacy, administration, education, standardization, prestige and shift. Demography requires births, deaths, age/sex/households, urbanization, migration, displacement, intermarriage and disease mortality.

### Proposed Architecture Requirement

**[ELBA Proposed Architecture Requirement]** The world shall keep separate but interacting:

- demographic persons/households/cohorts and spatial distributions;
- birth, death, age/sex structure, disease mortality, urbanization and household change;
- internal/international migration, refugee/forced displacement, colonization/settlement and diaspora ties;
- externally assigned category, self-identification, boundary, salience, institutional recognition, organization and political mobilization;
- overlapping national, ethnic, regional, religious, class/estate and imperial identities;
- language competence and use by domain: L1/L2, bilingualism/multilingualism, diglossia, vernacular, literacy, administration, education, elite/media/religious use;
- language standardization, shift, death/revival and dialect continua;
- education, conscription, bureaucracy, census, transport, urbanization, media, religion, war, coercion and policy as mechanisms—not automatic nation-building progress;
- uncertainty, contested categories and actor-specific perception.

Ethnicity may conditionally be a population attribute, social category, network, organization/institutional classification or represented collective; it is never automatically one unified agent.

### Candidate Mechanisms

**[Candidate Mechanism]** Cohort/household/flow accounting; migration and diaspora network; overlapping identity memberships; category-authority provenance; boundary/salience/mobilization process; organization-mediated collective agency; census/school/military/church/media classification feedback; language competence/use-domain matrix; intergenerational transmission and shift; coercion/displacement effects; uncertainty-preserving aggregation/promotion.

### Alternatives and Trade-offs

| Axis | Alternatives | Proposed handling |
|---|---|---|
| Ethnicity ontology | Fixed trait / single actor / conditional combination | Conditional combination required |
| Population | One national total / cohorts & flows / full persons | Resolution-dependent cohorts/households/persons with preservation |
| Language | Ethnicity proxy / one official language / competence+domain ecology | Competence+domain ecology proposed |
| Nation-building | Automatic modernization / single elite project / contested multi-mechanism process | Contested process proposed |

### Consequences, Failure Modes and Anti-game Test

- **Trade-offs:** rich heterogeneity raises data/compute/ethical burden; coarse aggregation may erase minorities or promotion history.
- **Failure Modes:** static ethnic percentages; language=ethnicity; all members share goals; assimilation slider; modern census categories backcast; migration as exogenous national total; national identity changes instantly after regime change.
- **Anti-game / false-precision test:** fail if identities are permanent population modifiers, cultures have fixed bonuses, language is a map color, or forced migration is only `population -5`.
- **Claim Impact:** identity/population/language claims state category source, time, self/external classification, resolution and uncertainty; no simulated category is empirical truth by default.
- **Qualification Impact:** demographic conservation, category validity, mechanism adequacy, evidence ceiling, harm handling and promotion/demotion preservation require distinct tests.
- **Long-horizon Impact:** intergenerational change, migration, bilingualism, urbanization, institutional classification, violence and memory can alter both population and category meanings.
- **Reversibility / Supersession:** later analytical mappings may reinterpret categories but cannot rewrite historical actors’ vocabulary or old Actual classifications; corrections preserve mappings and lineage.

### Authority Separation, Evidence Needed to Close and Remaining Open Questions

- **Authority Separation:** architecture owns distinctions; domain historians/demographers/sociolinguists define profile criteria; world mechanisms generate changes; EHS analyzes sources/categories; ethical/harm and qualification authorities constrain claims.
- **Evidence Needed to Close:** approved minimum dimensions, low-resolution heterogeneity requirement, category-extension authority and harm/claim rules.
- **[Open — Author Judgment: AJ-05 / AJ-07]** Allocate authority and risk posture for contested or historically harmful classifications. Acceptance or amendment of the proposed minimum representation is handled by the §13 batch row for 009; dynamic and separate identity/language treatment is not reopened.
- **[Open — Specification]** Cohort granularity, demographic models, language/identity transition forms, parameterization and data mappings.

---

## 5.11 DEC-ARCH-010 — Causal Time / Execution / Cross-model Composition Semantics

| Field | Consolidated content |
|---|---|
| **Decision ID** | `DEC-ARCH-010` — new independent subject |
| **Decision Level** | World execution and causal composition constitution |
| **Question** | How are events, processes, structures, mechanisms, multiple temporalities, simultaneity, lag, feedback and cross-model ownership executed without file/manifest order becoming causal theory? |
| **Subject Identity** | Causal schedule, process state, effect ownership, cross-model contracts and composed world execution semantics |
| **Author Direction Binding** | DIR-003 forbids a mandatory monthly epistemic gate but leaves execution cadence open; DIR-001 requires causal world before interpretation |
| **Decision Axis** | Temporal representation; partial/total order; read/write/commit; process lifecycle; ownership; conservation; composition assurance |
| **Depends On** | 003–009 |
| **Cross-cutting Constraints / Coordination** | 011 consumes causal-time semantics for branch/uncertainty identity; 015 requires long-horizon composition compatibility |
| **Blocks** | 012 and Simulation/Causal/Composition profiles in 017 |
| **Status** | `PROPOSED — INDEPENDENT DEC REQUIRED BY IAR/DRR` |

### Research Foundation and Existing Project Evidence

**[Existing Project Evidence]** HWS 3.5.0 provides deterministic scheduling/execution, event sourcing, checkpoint and replay primitives, and the launch subject identifies an ordered federate set. Those capabilities establish an auditable technical base but do not by themselves define the historical meaning of same-time order, reads, writes, delays or composition.

**[Existing Review Finding]** HWS defines a dependency-capable `FederationPlan`, but no production use was found; current federates execute in supplied manifest order, most contracts are unassessed and declared reads lack equivalent runtime enforcement. Same-period file order can therefore encode an unapproved causal direction.

**[Academic / Methodological Foundation]** DRR distinguishes event, process, structure and mechanism; sequence, duration and turning points matter. Hybrid/federated models require explicit time, ownership, semantic and conservation contracts; separately plausible submodels do not automatically compose into a valid causal model.

### Proposed Architecture Requirement

**[ELBA Proposed Architecture Requirement]** Causal execution shall explicitly define:

- event occurrence, participants, prerequisites and effects;
- process start, state, duration, phase, interruption/cancellation, completion and delayed effects;
- structure validity interval and constraint/enabling role;
- mechanism chain and intermediate observable consequences;
- multiple cadences from fast communication/market/battle effects through seasonal/annual cycles to decadal/institutional/demographic processes;
- declared dependency partial order and the legitimate deterministic tie-break for truly concurrent operations;
- state read time, staged write, conflict detection, commit, rollback and exception semantics;
- same-time visibility and actor observation delay;
- submodel ownership of state/effects and typed interface semantics;
- stock/flow/identity/commitment conservation and explicit residuals;
- composition qualification independent of constituent model qualification.

No manifest, file, module or incidental list order may silently determine causal order.

### Candidate Mechanisms

**[Candidate Mechanism]** Event/process/structure/mechanism contract; logical time and dependency graph; staged read/write/commit transaction; partial-order trace; duration/lag/feedback state; owner-of-record and effect interface; cross-scale aggregation/disaggregation contract; invariant/residual ledger; invalid-execution classification; composed-model challenge suite.

### Alternatives and Trade-offs

| Axis | Alternatives | Proposed handling |
|---|---|---|
| Time | One universal fixed tick / multi-rate within one envelope / event-process hybrid | Multi-rate/event-process semantics proposed; no method mandated |
| Same-time order | Manifest total order / declared total order / partial order + tie policy | Partial order + declared tie policy proposed |
| Coupling | Shared mutable state / message/interface / staged transactional composition | Typed staged composition proposed at architecture level |
| Ownership | Multiple writers / single owner + declared effects / negotiated ownership | Explicit owner/effect responsibility required |

### Consequences, Failure Modes and Anti-game Test

- **Trade-offs:** explicit composition increases modeling and verification cost; asynchronous/multi-rate execution complicates reproducibility; rigid ordering can suppress legitimate feedback.
- **Failure Modes:** file reorder changes history; slow model reads future fast state; double counting; process becomes repeated event card; simultaneous actions observe each other inconsistently; invalidity mistaken for surprising history.
- **Anti-game / false-precision test:** fail if a monthly “turn order” is the causal theory, if all mechanisms resolve instantly, or if event cards apply arbitrary buffs without process/carrier/lag.
- **Claim Impact:** causal claims bind an execution/composition version; replay alone proves repeatability, not causal adequacy.
- **Qualification Impact:** Simulation checks execution correctness; Causal Model checks mechanism/timing; Composition checks combined semantics/conservation. Passes are non-transitive.
- **Long-horizon Impact:** timing bias, tiny tie-breaks and conservation errors compound; model changes require cross-version semantic comparison.
- **Reversibility / Supersession:** causal-order change creates a new model/composition identity and may require branch/requalification; old traces remain interpretable under old semantics.

### Authority Separation, Evidence Needed to Close and Remaining Open Questions

- **Authority Separation:** architecture sets semantic duties; domain/model owners declare mechanisms; execution system enforces; independent assessors test composition; Author does not choose scheduler internals by default.
- **Evidence Needed to Close:** approved causal-time concepts, ownership/conservation responsibilities and execution-invalid boundary; later composition evidence validates concrete subjects.
- **[Open — Author Judgment: AJ-03]** Only classification authority, evidence and appeal for execution-invalid blocking remain. DIR-003’s no-epistemic-veto rule is settled; scheduler algorithms are specification-level.
- **[Open — Specification]** Scheduler/model-coupling method, tie-break implementation, time units, rollback mechanics and performance design.

---

## 5.12 DEC-ARCH-011 — Uncertainty / Ensemble / Counterfactual / Branch Identity

| Field | Consolidated content |
|---|---|
| **Decision ID** | `DEC-ARCH-011` — new independent subject |
| **Decision Level** | Epistemic, stochastic and realization identity constitution |
| **Question** | How are distinct uncertainties and Actual/nonactual lanes represented, sampled, compared and claimed without reroll or probability laundering? |
| **Subject Identity** | Uncertainty objects, random/process identities, Actual realization and ensemble/counterfactual/benchmark/sensitivity/intervention branches |
| **Author Direction Binding** | DIR-002 plural modes; DIR-003 generated Actual/no progression veto; DIR-006 no AI reroll authority |
| **Decision Axis** | Uncertainty type; stochastic meaning; lane/branch identity; comparison/intervention; rerun validity; claim semantics |
| **Depends On** | 001–010, especially frontier and causal-time identity |
| **Cross-cutting Constraints / Coordination** | Long-horizon uncertainty retention coordinates with 015; subject-specific profile closure is governed by 017 without making 017 a predecessor |
| **Blocks** | 012/013 and forecast/causal/world profiles in 017 |
| **Status** | `PROPOSED — INDEPENDENT DEC REQUIRED BY RESEARCH` |

### Research Foundation and Existing Project Evidence

**[Existing Project Evidence]** HWS deterministic RNG addressing and replay are strong technical foundations, and existing doctrine rejects seed shopping. They do not establish the historical meaning of randomness, calibrated probability or branch comparability.

**[Academic / Methodological Foundation]** DRR distinguishes epistemic, aleatory, historical contingency, model-form, parameter, measurement/reconstruction, semantic/category, boundary/resolution and actor-subjective uncertainty. Deep uncertainty may justify possibility/robustness exploration rather than precise probability.

### Proposed Architecture Requirement

**[ELBA Proposed Architecture Requirement]** Every uncertainty shall declare its type, carrier, evidence basis, reducibility assumption, correlation/dependence, propagation and claim effect. The architecture shall maintain non-confusable identities for:

- one official `ACTUAL` lineage;
- stochastic or model-form `ENSEMBLE` members;
- explicit-premise `COUNTERFACTUAL` branches;
- `BENCHMARK` / calibration runs;
- `SENSITIVITY` runs, including verified common-random identities when claimed;
- explicit `INTERVENTION` branches;
- invalid technical attempts that never become valid realizations.

A valid but undesired Actual outcome cannot be replaced. Re-execution is permissible only under declared invalid-run, exact-replay or authorized new-branch semantics—not narrative preference.

Path dependence shall be represented through identifiable carriers—such as debt and treaty commitments, irreversible investment, legal precedent, organizational routine, learning, network effects, trauma/collective memory, technology and demography—with persistence/decay and disruption conditions. “History matters” is not by itself a sufficient mechanism.

### Candidate Mechanisms

**[Candidate Mechanism]** Uncertainty taxonomy/ledger; probability-versus-possibility label; model/parameter/boundary ensembles; branch ancestry and intervention premise; RNG-address identity; paired comparison contract; no-reroll rule; invalid-run evidence; precommitted selection/evaluation; path-dependence carrier/persistence/disruption trace; uncertainty propagation to claim language.

### Alternatives and Trade-offs

| Axis | Alternatives | Proposed handling |
|---|---|---|
| Randomness meaning | Generic realism noise / declared process assumption / epistemic placeholder | Only declared type permitted |
| Future output | Single trajectory / scenario set / ensemble frequency / calibrated probability | All lane-specific; probability requires strongest qualification |
| Rerun | Outcome-based selection / technical invalidity only / new explicit branch | Technical invalidity or new branch only |
| Counterfactual | Arbitrary rewrite / minimal intervention / broad scenario | Premise and comparability declared; no contamination of Actual |

### Consequences, Failure Modes and Anti-game Test

- **Trade-offs:** ensembles/model plurality cost compute; honest epistemic ranges may reduce narrative clarity; strict no-reroll preserves unattractive outcomes.
- **Failure Modes:** randomness=realism; same master seed but different addresses called common random numbers; ensemble majority overwrites Actual; model uncertainty hidden as aleatory; later evidence leaks into counterfactual premise.
- **Anti-game / false-precision test:** fail if users reroll until history is pleasing, optimize a seed, treat random events as entertainment, or publish unsupported probabilities to decimal precision.
- **Claim Impact:** trajectory, scenario, frequency, probability and causal difference claims are distinct and bind uncertainty/lane identity.
- **Qualification Impact:** branch identity, sampling, comparability, intervention and probability semantics require evidence; deterministic replay is only part of Simulation Qualification.
- **Long-horizon Impact:** small stochastic/tie/model biases compound; branch trees, comparability and model-version drift require archival identity and pruning without lineage loss.
- **Reversibility / Supersession:** uncertainty-model changes create new model/branch identities; old Actual remains identified and is never rerolled retroactively.

### Authority Separation, Evidence Needed to Close and Remaining Open Questions

- **Authority Separation:** Project Author owns maximum claim/risk posture; architecture owns lane identity/no-reroll; model owners declare uncertainty; assessors evaluate; execution authority may invalidate only on approved technical grounds; EHS may compare but not select Actual.
- **Evidence Needed to Close:** approved lane taxonomy, invalid-run versus valid-outcome boundary, maximum forecast language and intervention permissions.
- **[Open — Author Judgment: AJ-02 / AJ-03]** Resolve maximum forecast/probability posture under AJ-02 and execution-invalid versus historically-surprising classification authority under AJ-03.
- **[Open — Specification]** Sampling design, distributions, ensemble size, correlation structures, random addressing and statistical diagnostics.

---

## 5.13 DEC-ARCH-012 — Simulation / Observation / Evidence / Canon / Historiography Interface and Provenance

| Field | Consolidated content |
|---|---|
| **Decision ID** | `DEC-ARCH-012` — expanded successor to `DEC-V3-009` |
| **Decision Level** | Cross-layer epistemic and provenance constitution |
| **Question** | How do generated world history, situated knowledge, traces, observations, evidence, Canon, EHS analysis and products interact without epistemic leakage or retroactive rewrite? |
| **Subject Identity** | Actual/nonactual world states; actor epistemics; source/trace objects; observations/evidence; Canon commitments; EHS claims; products and provenance clocks |
| **Author Direction Binding** | DIR-001 core process; DIR-003 async frontiers/no veto; DIR-006 AI authority ceiling |
| **Decision Axis** | Object boundary; admissibility; provenance; clock; lane; feedback; correction/supersession |
| **Depends On** | 002, 003, 006–011 |
| **Cross-cutting Constraints / Coordination** | Mandatory semantic/category constraints from 014 and harm/representation constraints from 016 |
| **Blocks** | 013 and EHS/Product profiles in 017 |
| **Status** | `PROPOSED — DIRECTION SETTLED, INTERFACE CONTRACT APPROVAL REQUIRED` |

### Research Foundation and Existing Project Evidence

**[Existing Project Evidence]** Existing architecture already separates Actual from Canon and world truth from EHS evidence/narrative. EHS Source Ecology rejects synthetic-evidence loops. Current EHS claim/reviewer/tool bindings are incomplete; Source Ecology cannot create missing world actors or causal mechanisms.

**[Academic / Methodological Foundation]** EFR/DRR source criticism and provenance research distinguish occurrence, knowledge, record, archive, observation, evidence, interpretation and publication. Archives contain silences; censuses, maps, schools, churches, police and media both observe and causally classify the world.

### Proposed Architecture Requirement

**[ELBA Proposed Architecture Requirement]** The interface shall distinguish at least:

| Object | Minimum boundary and permitted role |
|---|---|
| **World state / Actual** | Effective states/events/processes of one identified realization; not empirical truth or automatic Canon |
| **Actor knowledge** | Time-bounded belief, perception, rumor, secrecy, ignorance and memory used for action |
| **World-generated trace/source** | Documents, statistics, testimony, artifacts, media, absence/silence with production, revision, survival and access history |
| **Observation** | A situated measurement/description derived from accessible traces; fallible and resolution-limited |
| **Research evidence** | Observation admitted for a declared question after source criticism; claim-specific |
| **Canon** | Scope-correct governance commitment; neither raw world truth nor generic evidence truth |
| **EHS analysis** | Claims, hypotheses, causal/counterfactual analyses and reviews; no power to modify Actual |
| **Historiographical product** | Audience/purpose-bound synthesis with claim/evidence lineage; not world state |

It shall also distinguish occurrence time, actor-knowledge time, record-creation/revision time, archive/access time, EHS-acquisition time, interpretation/review time, publication time and system-transaction/supersession time.

World-internal observation institutions may affect history only through ordinary world actions. Post-run EHS/AI has no feedback to Actual. Any deliberate use of analysis as an intervention creates a separately identified nonactual/intervention lane.

### Candidate Mechanisms

**[Candidate Mechanism]** Multi-clock provenance graph; object/claim/derivation identities; source production-survival-access lifecycle; observation/evidence admissibility; Actual/nonactual lanes; actor-information gate; Canon admission reference without transitivity; no-retroactive-rewrite rule; correction/supersession propagation; external intervention branch; Source Ecology split between world trace production and downstream admissibility.

### Alternatives and Trade-offs

| Axis | Alternatives | Proposed handling |
|---|---|---|
| Source Ecology placement | Entirely world / entirely EHS / interface with world-side source lifecycle + EHS admissibility | Interface split proposed |
| EHS access | Omniscient raw state / admitted traces only / dual diagnostic and historian lanes | Dual, strictly isolated and claim-labelled, proposed |
| Feedback | Free EHS feedback / none / explicit intervention branch | No Actual feedback; intervention branch only |
| Correction | Mutable past / append-only correction/supersession | Append-only proposed |

### Consequences, Failure Modes and Anti-game Test

- **Trade-offs:** rich provenance and multiple clocks increase storage/complexity; trace-limited historiography may be less certain than internal diagnostics; world-side source simulation adds causal burden.
- **Failure Modes:** actor sees true state; model output cited as source; later archive discovery changes old actor knowledge; Canon equated with empirical truth; EHS silently feeds policy into Actual; source absence treated as event absence.
- **Anti-game / false-precision test:** fail if an omniscient history screen exposes all hidden variables, if narratives unlock “truth,” or if evidence is generated to justify the preferred story.
- **Claim Impact:** diagnostic world-truth claims, historian-evidence claims and Canon claims are explicitly different; citations resolve to identified source/observation/claim versions.
- **Qualification Impact:** pipeline qualification tests admissibility, provenance, clock/branch isolation and correction propagation; EHS/Product passes cannot establish world truth.
- **Long-horizon Impact:** archives grow, sources disappear/are discovered, claims supersede, categories change and products become stale; provenance must remain traversable.
- **Reversibility / Supersession:** new evidence may supersede observations/claims/products and prompt Canon action by the proper authority; identified Actual events are never rewritten by EHS.

### Authority Separation, Evidence Needed to Close and Remaining Open Questions

- **Authority Separation:** world execution creates events/traces; evidence authority governs admissibility; EHS analyzes; publication authority releases; Canon authority commits; none inherits the others’ powers.
- **Evidence Needed to Close:** approved object/clock boundaries, diagnostic-lane policy, Source Ecology division, feedback/intervention rule and correction propagation.
- **[Open — Author Judgment: AJ-02]** Approve whether EHS may access full internal world truth for explicitly labelled diagnostics and who may admit or authorize an analysis-derived intervention branch/claim.
- **[Open — Specification]** Provenance serialization, retention/indexing, exact clock fields, citation resolution and access-control implementation.

---

## 5.14 DEC-ARCH-013 — EHS and Governed AI Historiography Architecture

| Field | Consolidated content |
|---|---|
| **Decision ID** | `DEC-ARCH-013` — successor to `DEC-V3-004` |
| **Decision Level** | Historical cognition, historiography and AI governance |
| **Question** | How may a highly automated EHS perform research and writing while preserving source discipline, reviewer independence, permission boundaries and non-sovereignty? |
| **Subject Identity** | Exact EHS workflow/agent/model/tool/policy/evidence/claim/product subject and each activity-specific permission context |
| **Author Direction Binding** | `AUTHOR-DIR-006` is `AUTHOR-DIRECTION SETTLED` |
| **Decision Axis** | Activity autonomy; permissions; provenance; assurance; reviewer independence; publication; incident/correction lifecycle |
| **Depends On** | META, 001, 011, 012 |
| **Cross-cutting Constraints / Coordination** | 014 semantic constraints, 016 harm constraints and 017 qualification/profile semantics remain mandatory but are not reciprocal predecessors |
| **Blocks** | EHS/Product qualification and official historiographical claims |
| **Status** | `PROPOSED — DIRECTION SETTLED, AUTONOMY/ASSURANCE APPROVAL REQUIRED` |

### Research Foundation and Existing Project Evidence

**[Existing Project Evidence]** EHS 1.0 has strong O/E/A/N separation, Source Ecology, Writer Firewall, Red-Team doctrine, schemas and workflow methodology. The reviewed package does not demonstrate a resident end-to-end agent system; reviewer/writer assertions, claim/evidence binding, model/tool provenance and workflow dependency enforcement are incomplete.

**[Academic / Methodological Foundation]** DRR supports AI-assisted retrieval, extraction, hypothesis generation, causal/counterfactual analysis and drafting, while documenting confabulation, citation laundering, automation bias and correlated self-review. Independence is organizational/technical/epistemic, not a persona label.

### Proposed Architecture Requirement

**[ELBA Proposed Architecture Requirement]** EHS shall support a governed cognition chain:

`research planning → source discovery/intake → provenance/identity → source criticism → extraction/observation → claim construction → question/rival hypotheses → causal/process analysis → counterfactual/ensemble comparison → Red-Team → synthesis → drafting/editing → publication/revision`.

For every activity, an authority matrix shall define allowed inputs, tools, output class, autonomy, escalation, reviewer requirement and prohibited actions. AI/EHS never acquires Canon authority, Actual replacement, reroll or progression veto.

Structural reviewer independence minimally requires: distinct immutable reviewer identity; inability to alter the reviewed submission; independently admitted evidence access; disclosed shared model/provider/data/context; bound instructions/tool runs; claim-level findings; preserved dissent; separate acceptance authority; and conflict limitations. A changed prompt, role name, temperature or self-reflection is insufficient.

### Candidate Mechanisms

**[Candidate Mechanism]** Activity/permission matrix; immutable submission/review objects; source and claim graph; model/tool/run provenance; retrieval/extraction span binding; rival-hypothesis register; Red-Team challenge/response; Writer Firewall as externally verifiable transition; agent separation/conflict disclosure; publication gate independent of world progression; model/tool drift trigger; incident, correction and dependent-product propagation.

### Alternatives and Trade-offs

| Axis | Alternatives | Proposed handling |
|---|---|---|
| Autonomy | Manual only / fixed workflow automation / activity-specific governed agents | Governed activity-specific agents per DIR-006 |
| Review | Same-agent self-check / separate prompt / structurally independent review | Structural independence required for material claims |
| Evidence | IDs only / content-bound provenance / free model knowledge | Content-bound provenance; model knowledge is not source by default |
| Publication | Automatic draft release / designated publication authority / Author-only | Designated authority with risk tiers; final allocation requires judgment |

### Consequences, Failure Modes and Anti-game Test

- **Trade-offs:** stronger independence costs time/models/people; disclosure may reveal correlated limitations; automation increases throughput and stale-dependency risk.
- **Failure Modes:** omniscient historian; fabricated citation; model-output-as-source; same agent self-approves; polished prose outruns evidence; AI chooses preferred Actual; revision leaves downstream product current.
- **Anti-game / false-precision test:** fail if AI behaves as a game master revealing hidden truth, scores narrative quality as historical validity, or rerolls/edits the world to fit a story.
- **Claim Impact:** AI outputs are proposals/analyses/products with exact provenance and status; none is Canon or world truth by identity.
- **Qualification Impact:** EHS profile evaluates workflow, permissions, provenance, independence and incidents; Product profile evaluates exact product/claim graph. Neither transfers to other subjects.
- **Long-horizon Impact:** model/provider/tool/version drift, corpus change, claim supersession, reviewer correlation and knowledge-graph growth require requalification and dependency propagation.
- **Reversibility / Supersession:** agent/model/workflow change creates a new EHS subject; prior products retain original lineage and may be suspended/superseded without rewriting sources or Actual.

### Authority Separation, Evidence Needed to Close and Remaining Open Questions

- **Authority Separation:** Project Author sets research/publication posture; EHS governance owns permissions; agents execute; independent reviewers challenge; publication authority decides release; Canon and world execution remain external.
- **Evidence Needed to Close:** autonomy/permission matrix, minimum independence standard, publication authority, model/tool drift and incident/correction effects.
- **[Open — Author Judgment: AJ-02 / AJ-06]** AJ-06 sets minimum structural independence and publication authority/risk tiers for material EHS claims; AJ-02 sets the maximum official/public claim posture.
- **[Open — Specification]** Agent count, model/provider selection, orchestration, retrieval tools, prompts, workflow implementation and detailed schemas.

---

## 5.15 DEC-ARCH-014 — Historical Semantic and Category Evolution

| Field | Consolidated content |
|---|---|
| **Decision ID** | `DEC-ARCH-014` — new owner for DRR NCP-02 |
| **Decision Level** | Cross-cutting historical semantics and ontology governance |
| **Question** | How may categories and vocabularies change historically while preserving actor meaning, identity, replay and later analysis? |
| **Subject Identity** | Time-bound world categories, actor vocabularies, source classifications, analytical mappings, ontology/model/schema versions and claim semantics |
| **Author Direction Binding** | DIR-005 requires evolving entities/identities; DIR-007 leaves formal version lineage to META |
| **Decision Axis** | Historical meaning; actor versus analyst vocabulary; category change authority; mapping/versioning; compatibility/supersession |
| **Depends On** | META, 002, 003 |
| **Cross-cutting Constraints / Coordination** | Its approved constraints apply to all category-bearing records; those records do not become reciprocal predecessors merely because 014 requires their subject vocabulary |
| **Blocks** | Long-horizon semantic continuity and relevant profiles in 017 |
| **Status** | `PROPOSED — RESEARCH-SUPPORTED CROSS-CUTTING DEC` |

### Research Foundation and Existing Project Evidence

**[Existing Project Evidence]** The baseline records independently versioned architecture, HWS, Capability, EHS, Source Ecology and product subjects, and it distinguishes actor identities, roles, institutions and controlled terminology. It does not establish an approved cross-century semantic-evolution or compatibility policy.

**[Existing Review Finding]** IAR GOV-05/R-10 identify ambiguous schema/version compatibility. Current fixed identifiers/schemas do not demonstrate 10–100+ year historical category evolution.

**[Academic / Methodological Foundation]** DRR shows that `state`, `nation`, `race`, `ethnicity`, `citizenship`, `class`, `empire`, `colony`, `GDP`, `ideology`, `border` and `language` are historically situated categories. Administrative classifications can alter the people they describe; later analytical comparability must not overwrite historical actors’ concepts.

### Proposed Architecture Requirement

**[ELBA Proposed Architecture Requirement]** The architecture shall:

1. bind category definitions and meanings to valid historical intervals, institutions and users;
2. preserve actors’ own vocabulary/classification separately from later EHS/analytical mappings;
3. distinguish world category, source category, administrative classification and research coding;
4. permit category formation, contestation, institutionalization, translation, split/merge and disuse;
5. preserve original values/terms and map forward rather than rewriting history into current categories;
6. version ontology/model/schema semantics and declare compatibility, conversion loss and claim effect;
7. treat semantic uncertainty and disputed translation as first-class;
8. require explicit authority and requalification for causally material category changes.

### Candidate Mechanisms

**[Candidate Mechanism]** Time-bound semantic registry; original-term and actor-vocabulary preservation; source/administrative/analytical category separation; mapping with responsible agent, evidence, uncertainty and loss; category lifecycle/lineage; compatibility declaration; semantic-drift audit; stale-claim detection.

### Alternatives and Trade-offs

| Axis | Alternatives | Proposed handling |
|---|---|---|
| Meaning | Eternal universal categories / time-bound meanings | Time-bound required |
| Historical comparability | Rewrite into modern categories / preserve originals + mapped analytical views | Preserve + map proposed |
| Evolution | Freeze ontology forever / unrestricted mutation / governed extension and supersession | Governed extension proposed |
| Compatibility | Assume / strict reject / declared mapping with loss | Declared mapping with loss proposed |

### Consequences, Failure Modes and Anti-game Test

- **Trade-offs:** semantic versioning complicates comparison and replay; preserving disputed/obsolete terms raises ethical and interpretive responsibilities.
- **Failure Modes:** modern nation-state/citizenship/GDP/race projected into 1891; category label change alters old actors; translation erases contested meaning; schema migration silently changes claims.
- **Anti-game / false-precision test:** fail if cultures/ideologies/classes are eternal tags with bonuses, or if one modern taxonomy cleanly partitions all people for all centuries.
- **Claim Impact:** claims cite category version, historical meaning, mapping and uncertainty; analytical categories are not automatically world facts.
- **Qualification Impact:** semantic compatibility/mapping is part of World, Causal, EHS and Product profiles; component schema passes do not prove conceptual comparability.
- **Long-horizon Impact:** later generations, technologies and political forms will create categories not foreseen in 1891; controlled extension must preserve old interpretation.
- **Reversibility / Supersession:** semantic mappings may be superseded append-only; original world/source category identities remain immutable.

### Authority Separation, Evidence Needed to Close and Remaining Open Questions

- **Authority Separation:** architecture owns semantic duties; domain/historical/linguistic expertise proposes definitions; world actors/institutions generate historical categories; EHS maps analytically; qualification assesses; no implementation migration silently decides meaning.
- **Evidence Needed to Close:** category-change authority, compatibility/loss policy and threshold for new architecture generation/branch versus same-lineage extension.
- **[Open — Author Judgment: AJ-05 / AJ-01]** AJ-05 allocates causally material category/ontology-extension authority; AJ-01 determines when the resulting compatibility break requires a new formal architecture/product identity rather than a compatible successor.
- **[Open — Specification]** Registry structure, mapping language, compatibility tooling, term identifiers and conversion procedures.

---

## 5.16 DEC-ARCH-015 — Long-horizon World Continuity and Evolution

| Field | Consolidated content |
|---|---|
| **Decision ID** | `DEC-ARCH-015` — new owner for DRR long-horizon findings/NCP-08 |
| **Decision Level** | Cross-cutting 10–100+ year continuity governance |
| **Question** | What must remain coherent, auditable and claimable as the artificial world, models, ontology, archive and EHS evolve for decades or centuries? |
| **Subject Identity** | Long-lived Actual/branch lineage, entities/relations, models, semantics, archives, memory, EHS knowledge and qualification status |
| **Author Direction Binding** | DIR-002 prioritizes continuation; DIR-003 permits continuous progression; DIR-004/005 require globally recentering dynamic ecology |
| **Decision Axis** | Continuity horizon; growth/compression; version change; qualification expiry; bias accumulation; recoverability |
| **Depends On** | 002–014 |
| **Cross-cutting Constraints / Coordination** | 016 governs harm-preserving retention; 017 supplies common semantics and long-horizon profile-closure obligations |
| **Blocks** | Long-horizon readiness and corresponding World/Causal/EHS/Product claims |
| **Status** | `PROPOSED — RESEARCH-SUPPORTED ARCHITECTURE DIRECTION` |

### Research Foundation and Existing Project Evidence

**[Existing Project Evidence]** Existing checkpoint/replay/hash-chain/archive doctrine is a strong foundation, but reviewed validation cases and production evidence do not establish decades of entity growth, ontology drift, dynamic resolution churn, global recentering or AI/EHS knowledge evolution.

**[Academic / Methodological Foundation]** DRR finds that the dominant long-run risk is semantic and identity accumulation: small bias compounding, entity explosion, dangling relations, stale schemas, archive/source loss, memory growth, qualification expiry, model-version change and information debt.

### Proposed Architecture Requirement

**[ELBA Proposed Architecture Requirement]** Long-horizon governance shall require:

- persistent identity/lineage across entity birth/death, split/merge and political succession;
- versioned model/ontology/category/provenance semantics with predecessor readability;
- archive, event/process, source, claim and EHS knowledge growth management;
- compression only with disclosed loss, recoverability and affected claims;
- memory carriers, decay, institutionalization and source preservation distinct from infinite perfect memory;
- network/entity growth controls that do not delete historical obligations or marginal actors;
- model/component change with branch/compatibility/requalification rules;
- qualification validity/expiry/revocation and stale product propagation;
- repeated tests for bias compounding, tie/order effects, resolution churn, rare transitions and global recentering;
- periodic architecture review that does not itself veto valid world progression.

### Candidate Mechanisms

**[Candidate Mechanism]** Horizon-specific risk envelope; lineage/checkpoint/readability policy; archive tiering with loss statement; semantic/version compatibility; qualification validity events; bias-compounding and rare-transition stress; global-centre migration test; entity/reference integrity audit; EHS dependency/supersession graph; historical information-debt register.

### Horizon matrix

| Horizon | Dominant failure pressure | Minimum review focus |
|---|---|---|
| 10 years | fixed goals/repertoires, missing migration/economy feedback, unresolved succession | actor/domain evolution and short compounding |
| 30 years | generation change, identity/language shifts, new organizations and networks | lineage, demography, semantic continuity |
| 50 years | state/empire transitions, infrastructure/ecology lock-in, archive/model drift | succession, global recentering, version compatibility |
| 100+ years | unforeseen entity/categories, obsolete models/tools, massive archive and bias dominance | governed ontology extension, preservation, qualification expiry and claim humility |

### Alternatives and Trade-offs

| Axis | Alternatives | Proposed handling |
|---|---|---|
| Continuity | Freeze one model/schema forever / silent rolling replacement / versioned prospective succession | Versioned prospective succession proposed |
| Archive growth | Retain everything at full detail / destructive deletion / tiered preservation with disclosed loss | Tiered preservation with claim-bound loss proposed |
| Qualification validity | Permanent PASS / fixed calendar expiry / dependency- and event-sensitive validity | Dependency/event-sensitive validity proposed |
| Ontology novelty | Prohibit new forms / unrestricted drift / governed extension with predecessor readability | Governed extension proposed |

### Consequences, Failure Modes and Anti-game Test

- **Trade-offs:** preserving auditability increases storage and compatibility cost; compression limits future questions; model improvement threatens branch comparability.
- **Failure Modes:** immortal leaders/states; permanent borders/roster; schema frozen until absurd; silent model swap; old qualification stays current forever; archive garbage collection removes disfavoured history; small bias dominates a century.
- **Anti-game / false-precision test:** fail if the world resembles an endless strategy campaign with fixed civilizations/tech tree, timeless national traits, frictionless upgrades and bounded event memory.
- **Claim Impact:** long-horizon claims declare model/semantic epochs, compression loss, uncertainty and qualification validity; “ran 100 years” is not historical credibility.
- **Qualification Impact:** long-horizon qualification is an extension/evidence dimension, not a sixth universal PASS; profile expiry and dependency change are mandatory.
- **Long-horizon Impact:** this record is the owner of cumulative continuity risk.
- **Reversibility / Supersession:** model/ontology generations may supersede prospectively; old branches remain identified and readable or explicitly documented as partially unrecoverable.

### Authority Separation, Evidence Needed to Close and Remaining Open Questions

- **Authority Separation:** architecture owns continuity/retention duties; archive/status authorities record; model owners propose change; qualification assesses; world progression is blocked only by approved technical/integrity invalidity, not routine review lag.
- **Evidence Needed to Close:** retention/recoverability policy, generation/branch threshold, review and qualification-validity authority, acceptable long-run information loss.
- **[Open — Author Judgment: AJ-04]** Approve the highest-level preservation/risk posture: what historical information may become irrecoverable, and who accepts that loss.
- **[Open — Specification]** Storage tiers, checkpoint cadence, compression algorithms, performance budgets, migration procedures and exact stress-test frequencies.

---

## 5.17 DEC-ARCH-016 — Ethical and Harm Representation Governance

| Field | Consolidated content |
|---|---|
| **Decision ID** | `DEC-ARCH-016` — new independent governance DEC proposed from DRR NCP-09 |
| **Decision Level** | Cross-cutting representation, claim and product governance |
| **Question** | What architecture obligations prevent violence, coercion and historically harmful classifications from being trivialized, erased or converted into game mechanics? |
| **Subject Identity** | World processes, affected persons/populations, classifications/sources, EHS claims and products involving mass violence, forced migration, colonial coercion, slavery, famine, religious persecution, ethnic violence and racial classification |
| **Author Direction Binding** | DIR-001 world-to-historiography separation; DIR-005 dynamic identities/populations; DIR-006 governed AI |
| **Decision Axis** | Independent owner versus scattered constraint; minimum representation; responsibility uncertainty; source silence; claim/publication safeguards |
| **Depends On** | META, 001, 003 |
| **Cross-cutting Constraints / Coordination** | Its approved safeguards constrain 006–015 and harm-bearing 017 profiles/claims; this is a mandatory overlay rather than a reciprocal dependency |
| **Blocks** | Approval/qualification of harm-bearing world mechanisms and products |
| **Status** | `PROPOSED AS INDEPENDENT DEC — AUTHOR APPROVAL REQUIRED` |

### Research Foundation and Existing Project Evidence

**[Existing Project Evidence]** Supplied architecture has evidence discipline and Source Ecology, but no provided evidence establishes a comprehensive ethical/harm representation architecture for the expanded global long-term system.

**[Academic / Methodological Foundation]** DRR concludes that coercion, victims, displacement, colonial extraction, classification and source silences are causally central and epistemically sensitive. Compressing them into stability/population scores distorts both historical causality and historiography.

### Proposed Architecture Requirement

**[ELBA Proposed Architecture Requirement]** Harm representation shall retain, at a causally sufficient and evidence-limited resolution:

- responsible/participating/commanding entities and contested responsibility;
- affected persons/populations, agency, displacement, mortality, material loss and long effects;
- coercive institutions, legal/administrative classifications and power asymmetry;
- event/process duration, spatial extent, uncertainty and evidence limits;
- source production, suppression, destruction, silence and survivor memory;
- feedback to demography, identity, language, institutions, economy, politics, territory and memory;
- claim and publication restrictions proportionate to uncertainty and harm;
- prohibition on entertainment-style optimization, rewards or neutral “efficiency” substitution.

This decision defines architecture obligations, not a complete ethical policy or moral Canon.

### Candidate Mechanisms

**[Candidate Mechanism]** Harm-bearing process flag/classification; coercion/affected-population/responsibility relation; source-silence and evidence-risk statement; long-tail effect/memory carriers; category provenance; claim sensitivity tier; independent challenge for material products; anti-gamification review; correction and affected-product propagation.

### Alternatives and Trade-offs

| Axis | Alternatives | Proposed handling |
|---|---|---|
| Ownership | Scatter across domain DECs / independent governance owner + domain bindings | Independent DEC proposed because failures cross world, EHS and product |
| Representation | Aggregate loss score / typed processes and affected entities / exhaustive microhistory | Typed causally sufficient representation proposed; evidence ceiling limits detail |
| Review | Ordinary only / risk-tiered independent review | Risk-tiered proposed; exact tiers later |

### Consequences, Failure Modes and Anti-game Test

- **Trade-offs:** stronger safeguards add review and data burden; coarse representation risks erasure, excessive detail risks false precision or exploitative spectacle.
- **Failure Modes:** victims disappear in national totals; colonial extraction becomes GDP modifier; famine is random disaster detached from institutions; racial categories are timeless facts; AI writes confident atrocity narratives from model output.
- **Anti-game / false-precision test:** fail if harm is `stability -10`, `population -5`, a strategic resource, a reward/punishment balance mechanic or an attractive narrative event card.
- **Claim Impact:** harm claims require uncertainty, responsibility, source and affected-population lineage; generated content is not empirical allegation or Canon by default.
- **Qualification Impact:** relevant World/Causal/EHS/Product profiles include harm representation and review; technical replay cannot qualify responsible historical claims.
- **Long-horizon Impact:** trauma, diaspora, demographic effects, institutional legacies, archives and contested memory persist across generations.
- **Reversibility / Supersession:** interpretations/responsibility claims may be corrected/superseded; identified Actual events and affected populations are not erased by product revision.

### Authority Separation, Evidence Needed to Close and Remaining Open Questions

- **Authority Separation:** architecture sets obligations; domain/ethical/historical expertise supplies criteria; world execution cannot optimize narrative harm; EHS reviewers challenge; publication authority controls release; Canon authority remains separate.
- **Evidence Needed to Close:** approval of independent ownership, minimum safeguards, review/publication authority and interaction with qualification claims.
- **[Open — Author Judgment: AJ-07]** Approve independent DEC ownership (rather than a non-owned cross-cutting note) and designate the scope-correct authority/risk posture for harm-bearing claims/products.
- **[Open — Specification]** Taxonomies, risk tiers, review workflow, audience warnings and domain-specific representation details.

---

## 5.18 DEC-ARCH-017 — Non-transitive Qualification and Claim Framework

| Field | Consolidated content |
|---|---|
| **Decision ID** | `DEC-ARCH-017` — expanded successor to `DEC-V3-005` |
| **Decision Level** | Cross-cutting qualification, assurance and claims governance |
| **Question** | How is each exact subject assessed for a declared purpose and claim without transitivity, self-validation, stale status or progression capture? |
| **Subject Identity** | Exact Simulation, Historical World, Causal Model/composition, EHS and Historiographical Product subjects plus their dependencies and live conformance |
| **Author Direction Binding** | DIR-003: most qualification/review failures cannot veto progression; DIR-006: AI cannot self-acquire authority |
| **Decision Axis** | Profile; subject/scope/purpose; evidence; assessor independence; validity; failure effect; claim permission; requalification/revocation |
| **Depends On** | Common semantics depend on META |
| **Cross-cutting Constraints / Coordination** | Each subject-specific profile closes only after its relevant owner DECs and criteria; this is a profile-closure obligation, not a reciprocal architecture dependency |
| **Blocks** | Any qualified/ready/credible/validated system, causal, EHS or product claim |
| **Status** | `PROPOSED — RESEARCH-SUPPORTED COMMON SEMANTICS; PROFILE APPROVAL REQUIRED` |

### Research Foundation and Existing Project Evidence

**[Existing Project Evidence]** The supplied baseline records exact-byte governance, deterministic RNG addressing, event hash chains, replay/checkpoints, campaign-bounded qualification artifacts and EHS methodological contracts. These are real but separately scoped qualifications/controls; they do not constitute one overall ELBA historical or causal PASS.

**[Existing Review Finding]** Current deterministic/replay/campaign qualification is a strong bounded technical foundation, but qualification labels may outlive live source conformance; deterministic PASS may be mistaken for historical/causal adequacy; current EHS review fields can be self-asserted.

**[Academic / Methodological Foundation]** VVUQ distinguishes verification, validation for intended use and uncertainty propagation. EFR/DRR require purpose-bound, non-transitive profiles and independent assessment. No validation can prove universal historical truth for an open artificial future.

### Proposed Architecture Requirement

**[ELBA Proposed Architecture Requirement]** Every qualification record shall bind:

`subject identity + dependency identity + scope + intended use + criteria + evidence + assessor identity/independence + decision authority + validity start/end/event + assumptions/uncertainty + permitted/forbidden claims + failure effects + requalification triggers + suspension/revocation/supersession`.

Qualification is non-transitive, is not Canon, is not empirical truth and does not automatically authorize execution or publication.

### Five profiles and required extensions

| Profile | Primary question | Required extensions | Does not establish |
|---|---|---|---|
| **Simulation Qualification** | Does the exact identified execution subject conform, preserve invariants, replay and fail correctly? | live bytes/environment/config/trust; causal-order implementation conformance | historical realism, global closure, Canon |
| **Historical World Qualification** | Is the declared world sufficient for a question/scope/horizon under evidence/resolution limits? | frontier, coverage, resolution change, entity ecology, long horizon, harm | every event is true/likely; forecast skill |
| **Causal Model Qualification** | Are mechanism, timing, alternatives, uncertainty and composition adequate for the claim? | cross-model composition, conservation, sensitivity, branch comparability | unique explanation or other-domain validity |
| **EHS Qualification** | Does the exact workflow/agent/tool/policy preserve provenance, permissions, source criticism and independence? | AI model/tool assurance, drift, incident/correction propagation | Canon, Actual replacement, product correctness |
| **Historiographical Product Qualification** | Is this exact product/edition/claim graph admissible for its audience/purpose? | evidence/claim binding, harm review, revision status | qualification of simulation/world/EHS or Canon |

### Candidate Mechanisms

**[Candidate Mechanism]** Exact-subject manifest; purpose/claim map; evidence portfolio (verification, invariants, conceptual/domain review, pattern/mechanism tests, sensitivity/UQ, boundary/resolution/long-horizon stress, independent replication); assessor conflict disclosure; live-conformance check; validity event; requalification dependency graph; suspend/revoke/supersede states; composition profile; AI/tool assurance; claim downgrade/abstain.

### Failure-effect matrix

| Finding class | Candidate effect | Must not automatically do |
|---|---|---|
| Execution-invalid technical/integrity/state corruption | Fail closed; invalidate/suspend identified execution | Become historical or Canon judgment |
| Historical-world/causal inadequacy | Restrict world/causal claims; require new evidence/model/profile | Stop otherwise valid Actual progression by default |
| EHS/AI assurance failure | Suspend affected analysis/workflow/product claims | Rewrite Actual or exercise progression veto |
| Product admissibility failure | Withhold/suspend/revise exact product | Revoke underlying Actual/Canon automatically |
| Canon review not complete / Canon denied | Affect Canon commitment only | Invalidate valid Actual progression automatically |

### Alternatives and Trade-offs

| Axis | Alternatives | Proposed handling |
|---|---|---|
| Structure | One overall ELBA PASS / five profiles + extensions | Profiles required; package-level summary cannot imply transitivity |
| Assessor | Builder self-certifies / nominal second role / substantively independent assessor | Substantive independence required for scope-critical claims |
| Validity | Permanent / time/event/dependency bound | Bound validity proposed |
| Failure effect | Universal stop / profile-specific effects | Profile-specific; only execution-invalid class blocks progression |

### Consequences, Failure Modes and Anti-game Test

- **Trade-offs:** precise profiles increase governance burden and may yield mixed statuses; true independence may be expensive; claim restraint may disappoint users.
- **Failure Modes:** technical PASS marketed as historical truth; constituent passes compose automatically; cached label survives drift; builder/AI self-approves; Canon called validation; expired status remains current.
- **Anti-game / false-precision test:** fail if qualification is a universal achievement badge, progress bar or numeric “historical realism score,” or if failed outcomes can be rerolled until PASS.
- **Claim Impact:** every claim maps to a profile, exact subject, scope, purpose, validity and permitted language. Mixed status must remain visible.
- **Qualification Impact:** this record defines the framework; it grants no profile result and no current status change.
- **Long-horizon Impact:** component/model/semantic/branch/resolution/AI-tool changes and expiry events propagate to dependent qualifications/products.
- **Reversibility / Supersession:** decisions may be suspended/revoked/superseded append-only; past claims retain original status/time and are not rewritten.

### Authority Separation, Evidence Needed to Close and Remaining Open Questions

- **Authority Separation:** criteria owner, evidence producer, assessor, qualification decision authority, status registrar, revocation authority, Canon authority, execution authority and publication authority are distinguished; controlled combinations disclose conflicts and reduce permitted claims.
- **Evidence Needed to Close:** profile criteria owners; assessor-independence minimum; claim taxonomy; failure effects; validity/requalification/revocation rules; live-conformance and composition evidence requirements.
- **[Open — Author Judgment: AJ-01 / AJ-02 / AJ-04 / AJ-05 / AJ-06 / AJ-07]** Allocate qualification/status authority and permitted role combinations under AJ-01, maximum claims under AJ-02, residual/loss acceptance under AJ-04, category-continuity authority under AJ-05, minimum assessor/reviewer independence under AJ-06 and harm-bearing profile authority under AJ-07. These remain owner-DEC judgments; 017 does not recreate them.
- **[Open — Author Judgment: AJ-03]** Allocate the classifier, evidence and appeal path for execution-invalid effects. The high-level rule that only execution-invalid technical/integrity/state-corruption conditions may block progression is `AUTHOR-DIR-003` settled and is **not** an open question.
- **[Open — Specification]** Detailed test suites, acceptance thresholds, evidence formats, status encoding and automation.

---

# 6. Core Historical-System Domain Responsibility Matrix

This section converts the Deep Research domain findings into high-level architecture responsibilities. It neither selects a model form nor requires every mechanism to be uniformly endogenous at maximum resolution. A governed interface is permissible only when it preserves reciprocal causal responsibility, uncertainty and claim limits.

| Domain | Minimum distinctions / candidate causal responsibilities | Endogenous minimum versus governed interface | Primary DEC / qualification owner | Characteristic failure |
|---|---|---|---|---|
| **Institutions / state capacity** | formal/informal rule, office, procedure, jurisdiction, compliance, taxation, courts/law/property, administrative reach, patronage/corruption, legitimacy, persistence/breakdown | Authority, compliance and institutional change affecting focal mechanisms must be endogenous; remote capacity may be bounded with feedback | 003, 006–008, 010, 017 | “institution score” or legal order automatically obeyed |
| **War / military / security** | initiation, alliance obligation, mobilization, logistics, command, organization, doctrine/learning, casualties, occupation, insurgency/civil war, exhaustion, veterans, civil–military relations | Decisions/forces/logistics/effects material to the claim endogenous; remote conflicts require reciprocal market/migration/security interfaces | 004, 006–010, 016, 017 | war event card, national power scalar, instant occupation |
| **Economy / finance / global markets** | production, labor/firms, commodity flows, prices, credit/banking/capital, currency/gold regime, public debt/tax, investment/industrialization, crises, colonial extraction | Globally material price/credit/capital transmission cannot be independent country GDPs; interface must close feedback/residual | 003–005, 007, 010/011, 016/017 | GDP growth buff; exogenous global shock without network |
| **Technology / infrastructure / diffusion** | invention, adaptation, adoption, use, maintenance, skills, capital, institution/policy, rail/shipping/telegraph/communications, military/organizational technology | Material adoption and diffusion are actor/network/process based; non-focal technology may use bounded diffusion interfaces | 003–007, 009/010, 014/015/017 | automatic tech level/tree and uniform benefits |
| **Environment / ecology / resources** | climate/weather, agriculture/harvest, land use, resources, disaster, ecological limits, vulnerability/adaptation | Boundary forcing may be stochastic/reconstructed; exposure, vulnerability, feedback and human response must be causal | 003–005, 009–011, 015–017 | random disaster card or exact climate beyond evidence |
| **Disease / public health** | transmission, mobility/contact, susceptibility, seasonality, multiwave process, mortality, institutions, information/censorship, behavior and demographic aftermath | Hazard may be boundary input; transmission and world feedback material to claim must be represented | 003–005, 009–012, 015/016/017 | one mortality debuff detached from war/migration/institutions |
| **Information / media / public sphere** | communication delay, telegraph/press/rumor/propaganda/censorship, public/elite/intelligence/diplomatic/scientific/market information, trust and distortion | Actor information paths and media institutions material to decisions endogenous; post-run EHS remains downstream | 006, 009–014, 017 | omniscient actors or one national “public opinion” score |
| **Religion / ideology / culture** | institutions, practice/identity, doctrine/ideology, norms, carriers, organizations, diffusion, contestation, secularization/politicization, cultural memory | Material organizations/networks and actor commitments endogenous; low-resolution categories preserve heterogeneity/uncertainty | 006/007/009/014/016/017 | permanent ideology/religion stat or civilization bonus |
| **Population / migration / diaspora** | births/deaths, age/sex/household, urbanization, internal/international migration, refugee/forced displacement, settlement, intermarriage, segregation/assimilation | Demographic conservation and material flows endogenous at sufficient resolution; global migration cannot be absent without claim limits | 004/005/007/009–011/015–017 | one country population number or teleporting migration |
| **Transnational actors / networks** | firms, banks, churches, diasporas, revolutionary/scientific/labor networks, IGOs, shipping/arms/press agencies; multi-jurisdiction membership/resources/strategy | First-class entity/agent when it has identity/resources/decision capacity; otherwise typed network/process with feedback | 004–007, 009–011, 015/017 | all causality attributed to governments |
| **Territory / space / historical geography** | place identity, geometry/uncertainty, jurisdiction/control/use/ownership, transport reach, boundary history and names | Causally material territorial/control relations endogenous; uncertain geometry remains bounded | 004/005/007/008/010/014/017 | modern fixed borders and instantaneous map-color change |
| **Observation/source institutions** | census, statistical office, map, school, military, church, police, newspaper, archive as both record producer and causal classifier | World-side institution/action endogenous; downstream source criticism and EHS analysis isolated | 003/006/009/012–014/016/017 | passive neutral source mirror or source density=importance |

**[ELBA Proposed Architecture Requirement]** Domain ownership cannot be a set of independent country modifiers. Every material cross-domain influence declares source/target, scale, time/lag, uncertainty, ownership, conservation/residual and observation consequence under DEC-ARCH-010.

---

# 7. Deep Research NCP-01…NCP-10 Integration Register

| Deep Research issue | Why architecture-level | Owner binding retained in v1.2.1 | Consolidation disposition |
|---|---|---|---|
| **NCP-01 Epistemic multi-temporality** | Occurrence/knowledge/record/access/interpretation/governance time changes causality and future-leakage risk | 002, 010, 012, 013 | Independent clock duties incorporated |
| **NCP-02 Historical semantic/category evolution** | Category meaning affects actor identity, replay and claims over generations | 014 + META | New independent owner |
| **NCP-03 Observer institutions are causal actors** | Census/media/maps can change identities, taxes, mobilization and visibility | 003, 006, 009, 012 | World-side causal / EHS-side epistemic split |
| **NCP-04 Claim-relative causal closure** | No universal global closure badge can cover every question/horizon/mechanism | 004, 017 | Coverage + profile claim contract |
| **NCP-05 Cross-model causal compatibility** | Valid submodels can double count, disagree on time/meaning or violate conservation | 010, 017 | New independent causal-time/composition DEC |
| **NCP-06 Resolution hysteresis/information debt** | Demotion destroys future recoverability and reinforces visibility bias | 005, 015, 017 | Preservation/loss/hysteresis/requalification |
| **NCP-07 Reflexivity/intervention** | Forecast or analysis used as input changes its target and can contaminate Actual | 011, 012 | Explicit intervention branch; no Actual feedback |
| **NCP-08 Semantic compression/information loss** | Archive/history compression changes future questions and causal recoverability | 005, 014, 015, 017 | Loss statement and affected-claim governance |
| **NCP-09 Moral/legal harm representation** | Coercion/victims/categories/silences cross world, source, EHS and product layers | 016 | Proposed independent governance DEC |
| **NCP-10 Conservation across entity change** | Split/merge/succession must account for people, territory, assets, debt, forces and records | 007, 008, 010, 017 | Lifecycle/composition invariant |

All ten issues have explicit owners. None is left as an unowned principle or silently deferred implementation concern.

---

# 8. Architecture Stress-test Matrix

Stress cases test representational and epistemic capability; they do not require the artificial world to replay real outcomes. Passing means the architecture can express actors, processes, timing, uncertainty, traces and claims without hard-coding the known result.

| Stress family / historical anchors from DRR | Architecture question | Required DEC capabilities | Pass condition | Disallowed shortcut |
|---|---|---|---|---|
| **Financial contagion — Baring Crisis / Great Depression** | Can banks, sovereign debt, currency/gold regimes, information and cross-border credit feed back outside a focal Europe core? | 004/005/007/010/011/015/017 | Typed institutions/networks, price/credit transmission, uncertainty, reciprocal effects | “global crisis” shock card or GDP debuff |
| **Interstate war + domestic change — Sino-Japanese / Russo-Japanese Wars** | Can logistics, reform, learning, treaty/territory and domestic legitimacy interact, including East Asia as a centre? | 004–010/014/015/017 | Non-European promotion with preserved history; layered war/political effects | Fixed European ontology or power score |
| **Epidemic/famine — Bombay plague/famine; 1918 influenza** | Can disease, mobility, food, war, institutions, censorship, mortality and source bias co-evolve? | 003–005/009–012/015–017 | Multiwave process, vulnerability/response, demographic conservation, observation delay | Random disaster + population penalty |
| **Colonial revolution/occupation — Philippines** | Can colony, empire, movement, foreign state, occupation and sovereignty transition remain separate? | 004/006–011/014/016/017 | Multi-actor authority/control/recognition and successor inheritance | Colony as empty territory |
| **Decentralized movement/intervention — Boxer movement** | Can movements without one command interact with religious identity, foreign coalition and indemnity? | 006/007/009–013/016/017 | Networked mobilization, contested representation, information/misperception | One rebel actor/personality |
| **Regime/state continuity — Xinhai / Russian revolutions** | Can dynasty/regime end while state continuity, provinces, armies, parties and governments remain disputed? | 006–011/014–017 | Fast/medium/slow transition and lineage/inheritance | Revolution score instantly remakes nation |
| **Long civil war/state-building — Mexico / China** | Can factions, armies, territorial control, governments and institutions split/merge for years? | 005–011/015–017 | Multiple authorities, process duration, population/economic feedback | Single country civil-war debuff |
| **World war — First World War** | Can alliances, empires, colonies, shipping, finance, industry, mass mobilization, propaganda and casualties compose globally? | 003–011/014–017 | Multi-scale cross-domain causal composition with conservation and sources | Alliance event tree or one military-power scalar |
| **Imperial dissolution/succession — Ottoman/Turkish transition** | Can debt, archives, territory, population exchange, recognition and continuity remain category-specific/contested? | 007–012/014–017 | Inheritance matrix and actor-specific recognition without forced certainty | Rename empire to successor state |
| **Partition/mass migration — India** | Can boundary, citizenship, institutions, assets, mass displacement, identity violence and memory be jointly represented? | 005/007–012/014–017 | Population/territory/authority conservation, harm/source uncertainty | Border flip + population transfer number |
| **Decolonial state formation — Indonesia / African portfolio** | Can local movements, colonial institutions, external intervention, language and capacity inheritance create new centres? | 004–011/014–017 | Global recentering, entity formation and successor institutions | Prewritten decolonization event chain |
| **Language/national shift — cross-case portfolio** | Can schooling, media, migration, administration, conscription, prestige and intergenerational use change language/identity differently? | 005–010/012/014–017 | Separate competence/use/category/mobilization with uncertainty | Culture/language map color or assimilation slider |
| **Technology/infrastructure diffusion — rail/telegraph/industrial systems** | Can adoption depend on capital, skills, institutions, firms, networks and policy, then alter information/markets/mobilization? | 003–007/009–011/014/015/017 | Adoption/use/impact separated; cross-domain feedback and uneven diffusion | Automatic tech tree unlock |

**Stress-test use rule:** a case cannot become a scripted expected trajectory, calibration target selected after seeing outcomes, or Canon. Failure may restrict architecture/qualification claims; it does not by itself authorize implementation changes or reroll Actual.

---

# 9. Qualification and Claim Map

## 9.1 Claim-to-profile mapping

| Candidate claim | Minimum profile/evidence dependencies | Explicitly forbidden inference |
|---|---|---|
| “This exact run is deterministic/replayable and execution-valid” | Simulation Qualification + exact subject/environment/live conformance | Historical plausibility, causal adequacy, globality, Canon |
| “This identified output is Actual” | Authorized lane/branch + execution-valid result + applicable progression authority | Canon, most likely future, empirical truth |
| “This is a sufficient historical world for question Q” | Historical World profile bound to 001–009/014–016, horizon/resolution/coverage | Universal world qualification or truth of each event |
| “Global causal coverage is adequate for claim C” | World + relevant Causal/composition profiles; residual/sensitivity; 004/005 | Complete world knowledge or uniform detail |
| “Actor X decided/actioned for reason R” | Agency/representation trace + Causal profile + information horizon | Country personality or EHS-invented motive |
| “Mechanism M explains difference Y” | Causal Model + composition/uncertainty + rival/negative evidence | Unique real-history law or automatic prediction |
| “Future outcome has probability p” | Forecast charter + sampling/probability calibration + causal/world profiles + held-out/prospective evidence as applicable | Ensemble frequency or one Actual equals probability |
| “Counterfactual A differs from Actual by D” | Branch/intervention identity + comparability + causal profile | Counterfactual rewrites Actual or proves unique cause |
| “EHS analysis supports claim H” | EHS profile + source/claim/provenance graph + independent review as required | Canon, raw world truth or product qualification |
| “Product P is admissible for audience/use U” | Product profile + exact edition/claim graph + EHS/source/harm status | Underlying world/engine/EHS globally qualified |
| “Event/claim is Canon” | Scope-correct Canon authority and artifact | Qualification, empirical truth or Simulation Progression veto |

## 9.2 Package-level status rule

No overall `ELBA QUALIFIED`, `V3 QUALIFIED`, `HISTORICALLY TRUE` or `GLOBAL PASS` status is created. A package summary may display multiple exact profiles only if it preserves each subject, scope, purpose, validity and dependency; it may not compute a single average or weakest/strongest badge that implies transitivity.

---

# 10. Consolidated Anti-game / False-precision Tests

Each record already contains a specific test. This register provides a package-wide gate for architecture review—not a simulation or qualification run.

| Record | Fail if the proposal can be reduced to… | Required architecture challenge |
|---|---|---|
| META-001 | one product version/status badge or omnipotent admin | Identify exact subject, roles, trust and supersession |
| 001 Research | victory score, one “best history,” or probability without evaluation | Separate modes/claims/horizons and abstention |
| 002 Frontier | clean game save/reset with full knowledge and monthly approval gate | Preserve ongoing processes/unknowns; no epistemic veto |
| 003 World | country table + events + precise numbers | Demonstrate inheritance, constraints, causality and traces |
| 004 Coverage | country count/rest-of-world shock deck | Show reciprocal actors/systems/networks/flows and residuals |
| 005 Resolution | zoom creates past; off-screen entities disappear | Show preservation, loss, hysteresis and recoverability |
| 006 Agency | country personality/aggression stats + universal menu | Identify representative, authority, information and process |
| 007 Ecology | permanent roster or event-spawned entities | Show formation prerequisites, lifecycle, lineage and conservation |
| 008 Political continuity | stability/militarism buffs or map-color flips | Distinguish government/regime/state/territory and inheritance |
| 009 Population/identity | static ethnicity/culture/language bonuses | Show demographic flows, category history and overlapping identities |
| 010 Causal time | turn order/monthly update/event cards | Declare dependencies, durations, commit, ownership and conservation |
| 011 Uncertainty | random events for drama or narrative reroll | Preserve lane identity, uncertainty type and invalid-run evidence |
| 012 Pipeline | omniscient history screen or model output as source | Trace world→source→observation→evidence→claim without feedback |
| 013 EHS/AI | AI game master, same-prompt reviewer or prose score | Demonstrate permissions, provenance and structural independence |
| 014 Semantics | timeless culture/race/nation/GDP categories | Preserve historical vocabulary, mappings and category lineage |
| 015 Long horizon | immortal states/leaders, fixed tech tree and finite memory | Stress entity/semantic/archive/model change for 10–100+ years |
| 016 Harm | violence/colonialism/famine as resource, reward or numeric penalty | Preserve coercion, affected persons, responsibility and silences |
| 017 Qualification | universal PASS badge or realism score | Bind exact profile/claim/validity and non-transitivity |

**Package fail rule:** if any design option passes only by hiding uncertainty, backfilling unsupported detail, granting omniscient knowledge, hard-coding known history or using narrative preference to select a realization, the architecture claim must be reduced or withheld.

---

# 11. Ranked Consolidated Architecture Risk Register

Severity ranks impact on authority, causal validity, world continuity, epistemic integrity and long-run recoverability. Likelihood is not a measured probability.

| Rank | Risk | Severity | Evidence / mechanism | Primary owners |
|---:|---|---|---|---|
| 1 | Wrong live subject/trust-root status supports official action | Critical | IAR R-01/R-07; 41/40 controller drift and delivery→trust-root path | META, 017 |
| 2 | Regional scope described as global causal world | Critical | HWS-GCM-01/02; missing world systems/actors | 004, 017 |
| 3 | Manifest/file order silently determines causal history | Critical | HWS-GCM-03/04 | 010, 017 |
| 4 | Government/regime/state/territory identity ruptures in transition/succession | Critical | ACT-01/03; DRR polity findings | 007, 008 |
| 5 | Future/EHS knowledge leaks into actor state or retroactively rewrites Actual | Critical | R-05; NCP-01/07 | 002, 011, 012 |
| 6 | Promotion invents history or demotion deletes commitments/minorities | Critical | NCP-06/08; adaptive-resolution research | 005, 007, 015 |
| 7 | Technical PASS is treated as historical truth/global closure/Canon | Critical | IAR R-12/GOV-01 | 017 |
| 8 | AI self-validates, launders citations or claims reviewer independence by persona | Critical | IAR EHS-02/04/05; DRR AI research | 012, 013, 017 |
| 9 | Long-run small bias/order/error compounds into dominant history | High | DRR long-horizon; current fixed menus/ties | 010, 011, 015, 017 |
| 10 | Country super-agent replaces dynamic ecology | High | ACT-04/06/07; DIR-005 prohibition | 006–009 |
| 11 | Historical categories become modern, timeless or silently remapped | High | NCP-02; GOV-05/R-10 | 014, 015 |
| 12 | Global interfaces are non-reciprocal and erase non-focal agency | High | HWS-GCM-02; DRR global analysis | 004, 005 |
| 13 | Uncertainty collapses into false probability or narrative randomness | High | DRR uncertainty; plural future goals | 001, 011, 017 |
| 14 | Source visibility bias becomes historical importance | High | Source Ecology limits; NCP-03 | 009, 012, 013 |
| 15 | Observer institutions are omitted as causal actors | High | NCP-03 | 003, 006, 009, 012 |
| 16 | Transnational actors/networks disappear into state edges | High | Current roster/edge limits; DRR | 004, 007, 010 |
| 17 | Global finance, migration, environment or disease remains causally open | High | Current missing nodes/edges | 004, 009, 010, 017 |
| 18 | Cross-model composition double-counts or violates conservation | High | NCP-05/10 | 010, 017 |
| 19 | Harm is trivialized, optimized or represented with unsupported certainty | High | NCP-09 | 016, 009, 013 |
| 20 | Ontology/entity/archive/claim growth becomes unreadable or stale | High | NCP-08; long-horizon analysis; EHS-06 | 014, 015, 017 |
| 21 | Qualification/review becomes a de facto progression veto | High | Direction conflict risk | 002, 017 |
| 22 | Ambient environment or dependency drift escapes subject identity | High | IAR GOV-04/R-09 | META, 017 |
| 23 | Research program becomes diffuse and non-falsifiable | Medium–High | Plural program without charters | 001, 017 |
| 24 | Single theoretical tradition becomes historical law | Medium–High | Major disputes across nationalism/state/economy/war | 001, 003, 017 |
| 25 | Compression/garbage collection silently removes future explanatory evidence | High | NCP-08; archive growth | 005, 012, 015 |

No risk entry declares an existing defect fixed. Risk acceptance, mitigation and qualification remain subject to later scope-correct decisions.

---

# 12. Genuine Author Judgments and Specification Deferral

## 12.1 Compressed Author judgment set

The detailed record questions consolidate into seven genuine high-level judgments; they are fully expanded in Artifact 3.

Every `[Open — Author Judgment: AJ-xx]` line in the individual records is a dependency/reference into one or more of `AJ-01…AJ-07`, not an additional standalone question. Record acceptance itself routes to the §13 batch disposition rather than becoming another AJ. Every `[Open — Specification]` line routes to §12.2 and the updated docket’s section D. The Project Author docket therefore contains seven judgments, not the sum of repeated record-level references.

| Judgment group | Records covered | Why research/direction cannot decide it |
|---|---|---|
| `AJ-01` Formal subject/nomenclature and authority/trust constitution | META, 014/015/017 | Institutional authority and acceptable role combination are project-governance choices |
| `AJ-02` Maximum forecast/claim/publication posture | 001, 011, 012/013/017 | Value/risk tolerance and external claim ambition are not academic deductions |
| `AJ-03` Execution-invalid/fail-closed authority boundary | 002, 010, 011, 017 | DIR-003 fixes the principle, but classification/decision authority must be allocated |
| `AJ-04` Global residual and irreversible information-loss acceptance | 004/005/015/017 | Materiality and loss tolerance are project risk choices |
| `AJ-05` Political/category continuity authority | 006–009/014/017 | Operational Actual classification versus later contestation requires governance authority |
| `AJ-06` AI reviewer independence and official publication authority | 012/013/017 | Independence minimum and publication risk posture require accountable judgment |
| `AJ-07` Ethical/harm representation owner and risk posture | 009/012–017 | Harm governance cannot be derived from model convenience or left unowned |

## 12.2 Specification-level deferred set

The following are deliberately **not** returned as Project Author questions unless a later design exposes a high-level value conflict:

- data structures, database schemas, class/module/API design and identifiers;
- exact model forms, equations, parameters, learning rules and action-generation algorithms;
- detailed entity taxonomy extensions and lifecycle transition implementations;
- scheduler, time-step, partial-order, commit/rollback and cross-model interface implementation;
- numerical materiality, resolution, loss, conservation and sensitivity thresholds;
- data-source selection, licensing, historical reconstruction and calibration mappings;
- ensemble size, probability distributions, random addressing and statistical diagnostics;
- AI model/provider/tool selection, prompt/orchestration and agent count;
- provenance storage/indexing, archive tiers, compression algorithms and retention tooling;
- exact qualification test suites, evidence formats and automated status displays;
- future execution cadence and checkpoint frequency unless they change the authority/fail-closed constitution.

---

# 13. Controlled Batch Disposition Mechanism

## 13.1 Purpose and scope

The batch mechanism permits a scope-correct authority to disposition `DEC-ARCH-001…017` in one identified governance instrument while preserving **row-level decision effects**. It is an administrative consolidation, not package-wide all-or-none approval.

- The batch contains exactly the seventeen existing `DEC-ARCH` records. It adds no DEC and excludes `META-ARCH-001`, which must be dispositioned separately or in a clearly separated META section of the same instrument.
- If META subject/authority identity is unresolved, an otherwise accepted DEC row remains explicitly conditional; silence cannot supply the missing identity.
- Each DEC row requires its own substantive disposition, any amendments, AJ/evidence conditions, strict-dependency effect, cross-cutting consistency statement, scope-correct authority identity and date.
- A disposition may be recorded in the same instrument as its predecessors, but it takes unconditional effect only when all strict predecessors are effective. Cross-cutting constraints may be resolved in the same batch through an explicit consistency statement and do not create circular ordering.
- Rejection or amendment of an upstream record does not silently approve, reject or rewrite a downstream record. Every affected row must state `DEFER`, an enumerated conditional amendment, or another explicit disposition with dependency effect.
- Batch disposition approves only the exact proposed architecture requirement or its enumerated amendment. It does not approve Canon, change Actual, perform qualification, establish empirical truth, select implementation, or authorize execution/migration.

## 13.2 Permitted row values

The **substantive disposition** field must contain exactly one of:

- `ACCEPT PROPOSED ARCHITECTURE REQUIREMENT`;
- `ACCEPT WITH ENUMERATED AMENDMENTS`;
- `DEFER FOR NAMED EVIDENCE OR AUTHOR JUDGMENT`;
- `REJECT WITH REASON AND DEPENDENCY EFFECT`.

Identifier treatment is a separate field: `KEEP PROVISIONAL ID` or `REMAP ID WITHOUT CHANGING SUBSTANCE`. An ID remap alone has no approval effect. Blank cells, silence, filename, implementation activity, status-registry presence or passage of time never count as disposition.

## 13.3 Batch identity header

| Required batch field | Value to record by disposition authority |
|---|---|
| Batch instrument ID | `PENDING — NOT ASSIGNED` |
| Source package | `ELBA_WORLD_ARCHITECTURE_DECISION_PACKAGE_v1.2.1.md` |
| Source package SHA-256 | `PENDING — MUST BE RECORDED EXTERNALLY AT DISPOSITION` |
| META disposition reference | `PENDING — META-ARCH-001 NOT APPROVED BY THIS PACKAGE` |
| Scope-correct authority / role | `PENDING` |
| Decision date / effective date | `PENDING` |
| Supersedes / preserves | `PENDING`; must preserve immutable prior artifacts and state effects |
| Global dependency/constraint consistency statement | `PENDING` |

## 13.4 DEC-ARCH-001…017 batch register

All rows below are deliberately pending. The AJ column is a reference to the existing seven-item docket, not a new question.

| Row | Proposed record | Substantive disposition | Amendment / evidence / existing-AJ routing | True-dependency effect | Cross-cutting consistency | ID action | Authority / date |
|---:|---|---|---|---|---|---|---|
| 01 | `DEC-ARCH-001` | `PENDING — NO DISPOSITION RECORDED` | AJ-02 | `PENDING — META` | `PENDING` | `PENDING` | `PENDING` |
| 02 | `DEC-ARCH-002` | `PENDING — NO DISPOSITION RECORDED` | AJ-03 | `PENDING — META` | `PENDING` | `PENDING` | `PENDING` |
| 03 | `DEC-ARCH-003` | `PENDING — NO DISPOSITION RECORDED` | Batch disposition; AJ-02/AJ-04 only if claim/residual posture is changed; details to specification/profile | `PENDING — META, 001, 002` | `PENDING` | `PENDING` | `PENDING` |
| 04 | `DEC-ARCH-004` | `PENDING — NO DISPOSITION RECORDED` | AJ-04 | `PENDING — META, 001, 003` | `PENDING` | `PENDING` | `PENDING` |
| 05 | `DEC-ARCH-005` | `PENDING — NO DISPOSITION RECORDED` | AJ-04; numerical triggers to specification/profile | `PENDING — 001, 003, 004` | `PENDING` | `PENDING` | `PENDING` |
| 06 | `DEC-ARCH-006` | `PENDING — NO DISPOSITION RECORDED` | AJ-05; record acceptance via this batch | `PENDING — 003–005` | `PENDING` | `PENDING` | `PENDING` |
| 07 | `DEC-ARCH-007` | `PENDING — NO DISPOSITION RECORDED` | AJ-05 | `PENDING — 002–006` | `PENDING` | `PENDING` | `PENDING` |
| 08 | `DEC-ARCH-008` | `PENDING — NO DISPOSITION RECORDED` | AJ-05 | `PENDING — 002–007` | `PENDING` | `PENDING` | `PENDING` |
| 09 | `DEC-ARCH-009` | `PENDING — NO DISPOSITION RECORDED` | AJ-05/AJ-07; record acceptance via this batch | `PENDING — 003–008` | `PENDING` | `PENDING` | `PENDING` |
| 10 | `DEC-ARCH-010` | `PENDING — NO DISPOSITION RECORDED` | AJ-03; scheduler detail to specification | `PENDING — 003–009` | `PENDING` | `PENDING` | `PENDING` |
| 11 | `DEC-ARCH-011` | `PENDING — NO DISPOSITION RECORDED` | AJ-02/AJ-03 | `PENDING — 001–010` | `PENDING` | `PENDING` | `PENDING` |
| 12 | `DEC-ARCH-012` | `PENDING — NO DISPOSITION RECORDED` | AJ-02; AJ-06/AJ-07 where reviewer/harm authority applies | `PENDING — 002, 003, 006–011` | `PENDING` | `PENDING` | `PENDING` |
| 13 | `DEC-ARCH-013` | `PENDING — NO DISPOSITION RECORDED` | AJ-02/AJ-06; AJ-07 for harm-bearing products | `PENDING — META, 001, 011, 012` | `PENDING` | `PENDING` | `PENDING` |
| 14 | `DEC-ARCH-014` | `PENDING — NO DISPOSITION RECORDED` | AJ-01/AJ-05 | `PENDING — META, 002, 003` | `PENDING` | `PENDING` | `PENDING` |
| 15 | `DEC-ARCH-015` | `PENDING — NO DISPOSITION RECORDED` | AJ-04; AJ-01 only for formal compatibility/generation break | `PENDING — 002–014` | `PENDING` | `PENDING` | `PENDING` |
| 16 | `DEC-ARCH-016` | `PENDING — NO DISPOSITION RECORDED` | AJ-07 | `PENDING — META, 001, 003` | `PENDING` | `PENDING` | `PENDING` |
| 17 | `DEC-ARCH-017` | `PENDING — NO DISPOSITION RECORDED` | AJ-01…AJ-07 as profile-specific existing judgments; DIR-003 rule itself is settled | `PENDING — META for common semantics; owner DECs for profile closure` | `PENDING` | `PENDING` | `PENDING` |

## 13.5 Batch completion rule

A batch is **complete** only when all seventeen rows contain a substantive disposition, required amendment/evidence/AJ references, dependency effect, cross-cutting consistency statement, ID action and authority/date record. It is **fully effective** only to the extent that accepted rows have effective strict predecessors and explicit cross-cutting consistency. Deferred or rejected rows remain visible; they are not omitted from the batch. A scope-correct authority may issue a partial batch, but it must label the instrument `PARTIAL` and may not describe undispositioned rows or dependents as approved.

---

# 14. Package Status and Stop Condition

## 14.1 Editorial quality gate (not qualification)

| Required check | Result | Evidence in this package |
|---|---|---|
| Author-settled direction is not re-asked | PASS | §§1, 2.1; Artifact 1; Artifact 3 A |
| Entity ecology is not reduced to country personality | PASS | DEC-006…009; anti-game register |
| AI/EHS/Canon has no progression veto | PASS | DEC-002/013/017 |
| Global coverage is not uniform maximum resolution | PASS | DEC-004/005 |
| Promotion cannot invent history | PASS | DEC-005 preservation contract |
| Manifest/file/module order cannot define causal order | PASS | DEC-010 |
| Qualification is non-transitive | PASS | DEC-017 and claim map |
| Reviewer independence is not prompt/persona switching | PASS | DEC-013/017 |
| “V3” is not treated as an approved product generation | PASS | §0, META-001, DIR-007 |
| Technical details are not returned wholesale to Project Author | PASS | §12.2; Artifact 3 D |
| Strict dependency graph is acyclic and distinct from cross-cutting constraints | PASS | §§2.2, 3.1–3.3; all 18 record tables |
| Every remaining Author judgment maps to AJ-01…AJ-07 | PASS | Record-level AJ labels; §12.1; updated docket C |
| No settled AUTHOR-DIR is reopened as an open question | PASS | Record open-item normalization; DEC-017 DIR-003 statement |
| DEC-ARCH-001…017 have an explicit row-level batch mechanism | PASS | §§13.1–13.5 |

These `PASS` labels report document-structure compliance only. They are not Simulation, World, Causal, EHS or Product qualification results.

## 14.2 Stop condition

This package:

- integrates all supplied baseline, review, EFR, ADP and Deep Research domains;
- assigns owners to NCP-01…10;
- splits the former dynamic-actor DEC into four architecture subjects;
- adds independent causal-time and uncertainty/branch decisions;
- defines explicit semantic, long-horizon and harm owners;
- provides candidate mechanisms without implementation design;
- preserves the asynchronous Actual/Canon/EHS constitution and the prohibition on narrative reroll;
- leaves every DEC-ARCH-001…017 batch row pending and grants no disposition by compilation;
- grants no approval, qualification, Canon, Actual change or implementation authority.

**PACKAGE STATUS: DRAFT — PROJECT AUTHOR / SCOPE-CORRECT AUTHORITY DECISION REQUIRED**  
**AUTHORITY EFFECT: NONE UNTIL EXPLICITLY APPROVED**  
**NO FINAL SPECIFICATION — NO IMPLEMENTATION PLAN — NO MIGRATION PLAN — NO CODE — NO CANON OR ACTUAL CHANGE — NO QUALIFICATION RUN**

**END OF ARCHITECTURE DECISION PACKAGE v1.2.1 — CONTROLLED EDITORIAL CORRECTION**
