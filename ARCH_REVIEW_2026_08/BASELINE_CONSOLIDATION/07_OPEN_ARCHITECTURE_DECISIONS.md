# ELBA WORLD Architecture Review 2026-08

## Phase 2 — Open Architecture Decisions

**Document purpose:** Decision docket only  
**Decisions made by this document:** None  
**Remediation performed:** No

## 1. Boundary of this docket

The questions below are derived from confirmed baseline facts and review findings. They do not prescribe an architecture, select an option, assign permission not already present in authority artifacts, or imply that every question requires a code change.

For each docket item, the four evidence categories remain distinct:

- **A — Design Intent** supplies the controlling objective or invariant;
- **B — Governance Truth** identifies the presently documented authority state;
- **C — Runtime Reality** records the observed local implementation/state;
- **D — Review Finding** explains why a future decision or reconciliation record may be needed.

## 2. Authority, qualification, and state model docket

| ID | Decision question | A — Design Intent | B — Governance Truth | C — Runtime Reality | Evidence needed before decision | Decision authority |
|---|---|---|---|---|---|---|
| AD-001 | Does the current 40-file hwsctl source constitute a qualified successor, an unauthorized drift, or another formally recognized state? | Official admission is performed by a qualified, hash-bound mechanical control plane. | Qualification binds a 41-file inventory; no exact successor/rebind artifact was found. | Runtime loads the 40-file source; four files changed and one was removed. | Exact successor authority, transformation provenance, qualification scope, and policy-behavior assessment. | Qualification/governance authority; not Phase 2. |
| AD-002 | What is the governing legal relationship between the EHS generic pause language and the later bounded tranche authority? | Simulation, Canon, evidence, and historiography clocks remain separate. | EHS pause text and later Project Author tranche authority both exist; no explicit full supersession edge was found. | March–August execution occurred and is terminal pending review. | Scope-correct authority interpretation or explicit reconciliation artifact. | Project Author/Main Governance as defined by existing delegations. |
| AD-003 | What is the authoritative disposition of the March–August actual tranche? | Actual output requires Freeze/Canon authority before Canon promotion. | Terminal state has `canon_granted=false` and stops for review. | Six months of passed actual outputs are locally present through August. | Tranche review record, audit/freeze disposition, and any Canon/EHS delta bindings. | Main Governance/Project Author per reserved scope. |
| AD-004 | What is the status of the external Canon-delivery package referenced by the two incomplete import attempts? | Canon delivery must be explicit and transactionally bound. | No local POST/RESULT or completed rebind is present. | Both attempts stop after PRE evidence; package bytes are absent locally. | External package/authority and complete import/result evidence, if any. | External/local authority reconciliation; not Phase 2. |
| AD-005 | Which artifact or composition rule is the designated present-state surface for Canon, actual execution, EHS, and display state? | Snapshot, detached live governance, execution output, and Canon are separate. | Later authorities supersede only defined scopes; several old artifacts retain `CURRENT`. | Consumers read different files and fields. | Explicit precedence/composition statement with scope and time semantics. | Governance architecture decision. |
| AD-006 | Is the cited but locally absent detached checkpoint-acceptance artifact required in the local baseline package? | Accepted packages and their authority chains are hash-bound and auditable. | Later local decisions attest the checkpoint ZIP and a cited acceptance SHA. | The acceptance bytes are not in the audited reference set. | Archive policy interpretation and, if required, the exact cited artifact. | Governance/archive authority. |
| AD-007 | How should the active standing delegation's reference to superseded prose standard v1 be interpreted? | Authority references should preserve explicit lineage and scope. | EHS supersession promotes prose v2 while the standing delegation/default lineage still names v1. | Runtime prose display already follows later EHS disposition. | Scope analysis of the delegation and prose supersession documents. | Governance document authority. |

## 3. HWS platform and control-plane docket

| ID | Decision question | A — Design Intent | B — Governance Truth | C — Runtime Reality | Evidence needed before decision | Decision authority |
|---|---|---|---|---|---|---|
| AD-008 | Is removal of the activation-authority prerequisite a material official-admission change? | hwsctl admission is fail-closed and authority-gated. | Qualified policy includes the prerequisite. | Current `official_policy.py` removes it from official paths. | Semantics comparison against authority contract and qualification scope. | Qualification/governance authority. |
| AD-009 | What evidence is required for doctor output to represent controller qualification conformance? | Diagnostics support safe control-plane operation. | Current qualification binds exact controller bytes. | Doctor does not verify controller inventory or live policy hash. | Defined diagnostic/conformance contract and its authority basis. | Architecture/qualification governance. |
| AD-010 | What is the governed portability/support status of the retained `D:\HWS` and staging paths? | Local control should use an explicitly qualified production root. | Historical qualification records preserve legacy origin paths. | Standard shims pass the current root, but venv/default paths retain legacy coupling. | Supported invocation matrix and path-provenance interpretation. | Platform/control-plane governance. |
| AD-011 | Must the local archive contain the referenced detached HWS candidate/hash artifacts and 3.4.1 predecessor bytes? | Archive, authority, provenance, and active runtime are distinct. | HWS 3.5.0 is accepted and 3.4.1 is named as preserved predecessor. | Current 3.5.0 integrity is verifiable; the referenced detached files and predecessor bytes were not found locally. | Controlling archive-retention policy and external archive inventory. | Archive/governance authority. |
| AD-012 | Does the current tranchectl evidence satisfy the governance phrase `separately qualified controller`? | Tranche orchestration must not weaken one-month admission or self-grant authority. | Tranche documents describe separate qualification expectations. | Installer/self-test evidence exists; no independently named tranchectl qualification artifact was found. | Exact qualification requirement and binding evidence inventory. | Qualification/governance authority. |

## 4. EHS architecture docket

| ID | Decision question | A — Design Intent | B — Governance Truth | C — Runtime Reality | Evidence needed before decision | Decision authority |
|---|---|---|---|---|---|---|
| AD-013 | In architecture terms, does `ACTIVE EHS` mean an activated methodology/control package, end-to-end runtime enforcement, or explicitly separated states? | EHS defines a 10A–10L pipeline and Writer Firewall. | EHS 1.0 is active and qualified within stated package scope. | Local implementation consists of packages, schemas, reference validators, pointers, and batch artifacts; no resident full pipeline was found. | Controlling operational/conformance definition. | EHS architecture/governance authority. |
| AD-014 | What is the authoritative composition rule for EHS initial state, deltas, active pointers, and package activation snapshots? | EHS has separate Canon, Evidence, Research, and Historiography clocks. | Later pointers and supersession artifacts advance defined scopes. | No single file independently contains every later lifecycle change. | State-surface authority and lifecycle precedence specification. | EHS governance authority. |
| AD-015 | Does the EHRP active pointer plus PASS evidence satisfy the required activation authority chain? | Research pilots remain scope-bound and do not self-grant Canon or narrative status. | Active pointer exists; an independent local activation authority was not found. | Pilot outputs and activation evidence are present. | Exact activation authority, or a scope-correct reconciliation record. | External/local EHS authority reconciliation. |
| AD-016 | What is the authoritative EHS/Source Ecology readiness contract across Control Center and tranchectl? | Consumers should use qualified upstream information without conflating status, identity, and content integrity. | Authorities bind release identities and active states. | The two consumers inspect different status/hash combinations and do not recompute full package contents on these paths. | Consumer conformance requirements and release-integrity contract. | Architecture/qualification governance. |
| AD-017 | What is the lawful input frontier for the post-tranche EHS delta? | Actual, Canon, evidence, and historiography advance on different clocks. | Tranche cadence calls for review-time EHS delta; no post-tranche Canon is granted. | Actual reaches August; Canon/EHS epistemic frontier remains February. | Scope-correct tranche/EHS review authority specifying admissible inputs. | Main Governance/EHS authority. |
| AD-018 | What claim strength is supported by 55 generic-only Source Ecology profiles and the current H0/H1/H2 distribution? | Source ecology constrains evidence ceilings and forbids invented evidence. | Current methodology treats model-only priors as non-evidence. | H0=0, H1=8 limited to ELB/ESP, H2 pending. | EHS adjudication criteria for comparative and synthesis claims. | EHS governance/adjudication authority. |

## 5. World model and resolution docket

| ID | Decision question | A — Design Intent | B — Governance Truth | C — Runtime Reality | Evidence needed before decision | Decision authority |
|---|---|---|---|---|---|---|
| AD-019 | Does `WORLD` denote project identity, narrative horizon, executable global causal closure, or an explicitly bounded combination? | Capability documentation declares a Europe-1890 scope with mandatory external-boundary actors. | No local authority declares a complete global model. | Executable scope is 64 structural countries within a 68-actor ontology. | Controlling scope statement and intended use cases. | Project architecture/governance authority. |
| AD-020 | What is the authoritative definition of `full-resolution actor`? | Multiple actor tiers and representation modes are intentional. | No single reviewed artifact equates schema shape with uniform resolution. | State shape, institution, evidence, spatial, and ontology resolution differ. | Defined resolution dimensions and reporting contract. | World-model governance authority. |
| AD-021 | Which counting ontology governs polity/country/state/entity reporting? | Structural states, composites, adjacent actors, partitions, dependencies, and empires coexist. | Current registries use distinct roles and tiers. | Counts differ: 117 ACTOR identities, 68 ontology actors, 64 structural countries, 233 technical actor states. | Use-specific counting rule and entity-class definitions. | World-model/governance authority. |
| AD-022 | Are current outside-Europe causal interfaces sufficient for the declared Europe-1890 boundary contract? | Boundary actors are intended to represent mandatory external effects without claiming global completeness. | Current Capability remains v1.3.1; no expansion authority is present. | Global trade, finance, migration, colonial, military, and environment chains are incomplete/aggregate. | Boundary contract, causal sufficiency criteria, and intended decision uses. | Project/world-model governance authority. |
| AD-023 | How should empire aggregates, dependencies, protectorates, colonies, and internal partitions be interpreted across runtime, Canon, EHS, and reporting? | Representation can vary by causal role. | Existing registries distinguish several roles but do not provide one universal counting identity. | Examples use heterogeneous runtime/registry forms; `territorial_owner` is empty. | Cross-layer semantic mapping approved for reporting and review. | World-model/Canon governance authority. |

## 6. Docket status

Every item remains open unless a separate, scope-correct authority artifact resolves it. This document does not rank alternatives, recommend implementation, or authorize remediation.

**PHASE 2 COMPLETE — NO REMEDIATION PERFORMED**
