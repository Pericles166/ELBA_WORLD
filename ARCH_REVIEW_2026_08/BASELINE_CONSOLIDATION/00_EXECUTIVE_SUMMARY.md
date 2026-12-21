# ELBA WORLD Architecture Review 2026-08 — Phase 2 Executive Summary

**Phase:** Architecture Baseline Consolidation  
**Role:** Architecture Documentation Engineer  
**Basis date:** 2026-08-21, Asia/Shanghai  
**Mode:** read-only consolidation; no design decision or remediation

## 1. Purpose

This package consolidates the three priority reference documents, the available Phase 1 review record, and current workspace evidence into one architecture baseline. It documents what the project intends, what governance has formally established, what the workspace currently does, and what the review found. It does not select a future architecture.

Every statement is assigned to one of four non-interchangeable classes:

| Class | Meaning | What it cannot establish |
|---|---|---|
| **A — Design Intent** | Architecture goal, invariant, or intended boundary | Current approval or current implementation |
| **B — Governance Truth** | Scope- and time-bound decision, acceptance, authority, or Canon state | Runtime conformance by itself |
| **C — Runtime Reality** | Current local files, bindings, versions, outputs, and static code behavior | Governance legitimacy by itself |
| **D — Review Findings** | Evidence-based discrepancy, risk, limitation, or unresolved provenance | A remediation decision |

## 2. Input position

The priority reference set consists of two standalone master dossiers and the exact January checkpoint ZIP. Those documents are authoritative for design intent and for the historical state they record. Their `CURRENT`, `PENDING`, `NOT_GRANTED`, and `NOT_AUTHORIZED` declarations are not treated as present-day state without later authority reconciliation.

The workspace contains the Phase 1B reconciliation/drift audit and world-model audit. No standalone file named as a Phase 1A Asset Inventory was found anywhere in the workspace. Asset facts in this package therefore come from a fresh read-only directory inventory, the Phase 1B evidence record, and the earlier Phase 1A audit scope; the missing standalone Phase 1A deliverable is recorded as a non-blocking provenance gap rather than silently reconstructed as an existing document.

## 3. Consolidated architecture

### A — Design Intent

The intended system is a ten-layer architecture:

1. Foundational Canon;
2. Evidence / Provenance;
3. World Capability;
4. HWS Core;
5. Actual Realization;
6. Formal Execution / Trace;
7. Execution Platform;
8. Local Control Plane;
9. Canon Governance;
10. Elba Historiographical System / Historical Product Layer.

Archive, version, identity, and provenance governance cross all layers. The key boundaries are explicit:

- HWS is a generic simulation engine; the Europe-1890 Capability Pack owns world-specific structures and evidence.
- Actual output is not Canon; Canon requires audit, Freeze, and explicit authority.
- hwsctl, tranchectl, and Control Center orchestrate execution; they are not a second HWS.
- EHS consumes qualified Canon/evidence downstream; it is not a simulator and does not alter HWS.
- Simulation, Canon, evidence, historiography, and author-interaction cadence are separate clocks.
- Immutable package bytes are not rewritten to update status; later state is expressed through detached authority, registry, latch, and current pointers.

### B — Governance Truth

The locally supported governance baseline is:

- HWS 3.5.0 is the accepted frozen Core, SHA-256 `75a1eb96b2d0f3443e969dd1689abb960b4f925bcc16d34c99e41340c3f723af`.
- Europe-1890 Capability Pack v1.3.1 is campaign-qualified, SHA-256 `f0ac5c258612ae2cdbb14ef8febcd6e33649f7eb557250836ffe7aa9bdd0880d`.
- The pre-simulation baseline is an immutable pre-run anchor; the January checkpoint is a historical checkpoint subsequently bound by later local governance.
- The local Canon frontier is `1891-02-28T24:00:00`.
- March through August actual outputs have not been locally promoted to Canon.
- EHS 1.0.0, Source Ecology 1.0.0, and the EHRP pilot are active/qualified in their documented scopes.
- The March–August tranche is terminally complete and stopped for Main Governance tranche review.
- Two local Canon-delivery import attempts contain only pre-import evidence. Their external authority status is not inferred from local absence.

### C — Runtime Reality

The current local runtime baseline is:

| Surface | Current local reality |
|---|---|
| Production root | `D:\ELBA_WORLD` |
| HWS Core | 3.5.0 sealed/extracted/installed bytes reconcile |
| HWS execution lane | qualified Windows profile, CPython 3.12.10 |
| Capability | Europe-1890 v1.3.1 |
| hwsctl | version 1.1.0; active source is a 40-file inventory |
| Qualified hwsctl baseline | 41-file inventory preserved in qualification evidence/legacy origin |
| tranchectl | local v1.0.0 tool orchestrating bounded monthly children |
| Control Center | installed product 1.2.0, SHA-256 `5b6ce69d…bfad4ed` |
| Actual execution frontier | `1891-08-31T24:00:00`, non-Canon |
| Local Canon frontier | `1891-02-28T24:00:00` |
| EHS research frontier | Canon through February; no mature General History |
| Tranche state | `TERMINAL_PASS`; waiting Main Governance review |

Control Center was not executed during review. Its displayed state is a static inference from v1.2.0 source and current data files.

### D — Review Findings

The principal review findings are:

- The project has multiple legitimate clocks; stale snapshots become misleading only when read as a single global “current month.”
- The active 40-file hwsctl source differs from the qualified 41-file baseline: one file removed, four modified, 36 unchanged.
- `official_policy.py` no longer checks one activation-authority prerequisite, potentially changing official admission; doctor cannot detect controller source drift.
- No local exact successor qualification/rebinding for those current controller bytes was found.
- Current runtime and virtual-environment artifacts retain material `D:\HWS` legacy path coupling.
- EHS identity is active, but its March/pause fields are temporally stale after the completed tranche; the legal supersession relation is not explicit locally.
- The world model has 68 ontology actors and 64 runtime countries with a uniform state shape, but not uniform evidence or institutional resolution.
- Runtime causal closure is internal to the declared 64-country roster, not global: no rest-of-world node, no migration edges, no general territorial-owner layer, and limited extra-European agency.
- The priority reference checkpoint is a valid historical snapshot, not a current-state replacement for Phase 1B.
- Standalone and embedded dossier copies have different package bytes; the checkpoint text is identical, while the pre-simulation dossier has two small visible differences.

## 4. Governance decisions still open

This consolidation does not answer the following questions:

- What formal disposition applies to the current hwsctl 40-file source relative to the qualified 41-file baseline?
- How should the EHS pause language and later bounded-tranche authorization be reconciled as authority law?
- What is the formal post-tranche disposition of March–August actual outputs and the incomplete local Canon-delivery traces?
- What EHS/Source Ecology delta is required at the tranche boundary?
- Which local artifacts are designated as the present-state query surfaces, and which remain historical snapshots?
- Is the declared Europe-1890 plus mandatory-boundary world coverage the accepted causal boundary for the current project stage?
- What archival status applies to referenced but locally unavailable Phase 1A and detached acceptance/provenance bytes?

These are review dockets only. No preferred outcome is asserted.

## 5. Package map

- `01_CURRENT_ARCHITECTURE_BASELINE.md` — consolidated layers, components, and current bindings.
- `02_AUTHORITY_AND_STATE_MODEL.md` — clocks, state roles, authority chain, and stale-snapshot rules.
- `03_HWS_ARCHITECTURE_ASSESSMENT.md` — Core, platform, controller, tranche, and GUI assessment.
- `04_EHS_ARCHITECTURE_ASSESSMENT.md` — historiographical subsystem and runtime boundary.
- `05_WORLD_MODEL_AND_RESOLUTION_ASSESSMENT.md` — entity scope, resolution, and causal boundary.
- `06_FINDINGS_REGISTER.md` — evidence-based findings without fixes.
- `07_OPEN_ARCHITECTURE_DECISIONS.md` — questions reserved for later governance.
- `08_RECOMMENDED_REVIEW_AGENDA.md` — neutral review sequence and required evidence.
- `BASELINE_CONSOLIDATION_INDEX.json` — machine-readable package/source index.

**PHASE 2 COMPLETE — NO REMEDIATION PERFORMED**
