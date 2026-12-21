# ELBA WORLD Independent Architecture Review

## Independent Review Summary

**Review date:** 2026-08-21 (Asia/Shanghai)  
**Review posture:** External, static, read-only architecture review  
**Primary question:** Whether the current v2.x architecture can credibly evolve toward a future v3.x Global historical causal model, evolving historical-agent model, and AI Agent historiography system  
**Remediation performed:** None

## 1. Review basis and evidence discipline

This review was performed as a fresh examination of the current workspace. Earlier chat history was not used as evidence. The principal documentary inputs were:

- `ARCH_REVIEW_2026_08/BASELINE_CONSOLIDATION/`;
- `ARCH_REVIEW_2026_08/REFERENCE_DOCUMENTS/ELBA_WORLD_PRE_SIMULATION_BASELINE_v1.0_MASTER_DOSSIER.docx`;
- `ARCH_REVIEW_2026_08/REFERENCE_DOCUMENTS/ELBA_WORLD_PROJECT_STATE_CHECKPOINT_1891_01_LOCAL_READY_v1.0_MASTER_DOSSIER.docx`;
- `ARCH_REVIEW_2026_08/REFERENCE_DOCUMENTS/ELBA_WORLD_PROJECT_STATE_CHECKPOINT_1891_01_LOCAL_READY_v1.0.zip`;
- the current HWS 3.5.0 source, Europe-1890 Capability, Day-0/current state, EHS 1.0 contracts, governance artifacts, hwsctl, tranchectl, and Control Center source to which those documents point.

The consolidated baseline was treated as review evidence and as a navigation aid. Material conclusions were cross-checked against current raw files where practical. Every conclusion below uses three distinct categories:

- **Current Evidence:** directly present in the reviewed workspace;
- **Inference:** an architecture conclusion derived from that evidence;
- **Unknown:** a fact that the reviewed workspace does not establish. Unknown is not treated as absence.

No simulation, official run, qualification, requalification, build, installation, or source modification was performed.

## 2. Overall conclusion

The current architecture is a strong regional, auditable simulation and governance foundation. It is not currently sufficient evidence for a claim that ELBA WORLD already supports a **Global historical causal model**, an **endogenously evolving historical-agent model**, or an **operational AI Agent historiography system**.

This is a capability-readiness conclusion, not a conclusion that the architecture cannot evolve.

| Review question | Independent conclusion | Basis |
|---|---|---|
| HWS support for a Global historical causal model | **Not demonstrated; current realization is materially below that scope** | Europe-1890 plus seven boundary actors; no global causal closure; no global qualification envelope |
| Actor model support for evolving historical agents | **Partial primitives, but no demonstrated endogenous evolution path** | person/office/institution lifecycle API exists; current production path and actual February-August state show no lifecycle, succession, goal, authority, or identity evolution |
| EHS evolution into an AI Agent historiography system | **Strong methodology foundation, not an Agent runtime or Agent assurance architecture** | O/E/A/N separation, Writer Firewall, Red-Team doctrine and schemas exist; only one reference validator was found and no resident end-to-end agent/workflow engine |
| Governance and qualification support for long-term evolution | **Strong archival doctrine, weak live-conformance and trust-root closure** | exact bytes and detached authority are well designed; active controller drift, cached qualification semantics, unsigned/self-declared local authority, and mutable config trust roots remain |
| Previously unregistered critical defects | **Yes** | implicit federate causal order and a Canon-delivery-to-control-plane trust-root path are not adequately represented in the Phase 2 register |

## 3. Current Evidence

### 3.1 Strengths that are already real

- The reference architecture consistently separates Canon, evidence/provenance, World Capability, HWS Core, realization, execution/trace, platform, control plane, Canon governance, and EHS.
- HWS 3.5.0 provides deterministic RNG addressing, hash-chained events, replay, checkpointing, exact institutional procedure semantics, and explicit fail-closed behavior.
- The Pre-Simulation dossier explicitly states that Core and Capability are different responsibilities and that simulation output does not self-promote to Canon.
- The checkpoint dossier preserves snapshot-versus-live-authority distinctions and prohibits state-only continuation.
- EHS explicitly separates world truth from historical knowledge and narrative inclusion, rejects synthetic-evidence loops, constrains retrospective knowledge, and treats LLM text as proposal rather than finding.
- Governance doctrine correctly separates immutable bytes from detached acceptance, preserves superseded artifacts, and requires explicit authority for state promotion.

These are substantial assets for future evolution. The findings below arise because the machine-enforced architecture does not yet cover the full semantic scope claimed by a future Global/Agent system.

### 3.2 Scope and causal coverage

- The Capability roadmap defines Tier A as Europe and Tier B as seven mandatory external boundary actors; it expressly says Tier B must not be described as a complete global Capability Pack.
- The executable state contains 64 structural country records within a 68-actor ontology. Qing/China, Japan, and Korea/Joseon are absent.
- The current model has 102 runtime trade edges and 101 diplomacy edges, but no rest-of-world node, world-price node, cross-border capital/currency network, migration edges, global environmental propagation node, or general executable territorial-owner map.
- The HWS state schema can remain structurally valid when migration, territorial ownership, and global economic closure are absent.

### 3.3 Causal execution semantics

- `FederationPlan` defines a dependency-based topological ordering, but no production use of that plan was found.
- HWS Core executes federates in the order supplied by the execution manifest.
- The current launch manifest contains 31 federates; 23 contracts are `unassessed` and eight are `qualified_contract`.
- Runtime contract enforcement checks writes only for `qualified_contract` federates; no equivalent runtime validation of declared reads was found.

### 3.4 Actor evolution

- HWS agency types include person, office, institution, faction, and organization. Polity/country and territory are not lifecycle entity kinds.
- `apply_lifecycle_event` supports several lifecycle mutations as an API, but reviewed production federates do not call it; calls were found in tests and audit tools.
- All ten qualified succession records in the Europe-1890 pack are `UNKNOWN_BEYOND_CURRENT_DAY0_HOLDER`, with null rule expressions and fail-closed instructions not to generate a successor.
- February and August actual states both contain 233 actors. Across the common actor set, no change was found in country, role, authority, risk tolerance, goals, biases, or information quality. Agency lifecycle and authorization-lifecycle histories remain empty; no office has a holder history longer than one.
- Generic action choice is derived from three fixed role menus. Roles other than `government` and `military` receive the same fallback option menu.

### 3.5 EHS implementation

- EHS 1.0 defines a 10A-10L logical workflow, seven JSON schemas, a Writer Firewall, Red-Team protocol, and a 16-stage research workflow.
- The local EHS 1.0 package contains 38 files, seven schema files, and one Python reference validator. No resident code implementing the complete 10A-10L or 16-stage workflow was found.
- The synthesis schema requires only a `red_team_decision` value, not a bound Red-Team artifact, reviewer identity, or review hash.
- The reference validator accepts a synthesis by checking a self-declared Writer Firewall string, a permitted Red-Team decision value, forbidden key names, and numeric-maturity prohibition. It does not resolve claim IDs, evidence IDs, reviewer independence, or model/tool execution provenance.
- EHS prose says only `MATURE_SYNTHESIS_READY` may trigger General History, while the synthesis schema uses `READY_FOR_WRITER`; the positive qualification fixture uses `GENERAL_HISTORY + READY_FOR_WRITER`. No explicit machine binding between the two vocabularies was found.

### 3.6 Governance and live qualification

- Phase 1B established that the runtime-loaded controller has 40 managed files while qualification binds 41: 36 unchanged, four modified, and one removed. Doctor does not bind current source to the qualified inventory or live policy hash.
- Existing `qualify_controller` and `qualify_official_mode` paths return `ALREADY_QUALIFIED` from existing classification/version fields without verifying the currently loaded source tree or policy module.
- Official authority validation checks local file hashes and fixed issuer/status strings; no cryptographic or otherwise independently verifiable issuer credential is part of the reviewed authority schema.
- Single-use authority consumption is a local `O_EXCL` latch under a config-selected directory; no project-wide freshness, revocation epoch, installation identity, or non-rollback ledger is part of that contract.
- The qualified child environment inherits the ambient process environment and overwrites six deterministic/thread variables. Doctor checks versions and thread counts but not import origins, environment-tree identity, or ambient Python path controls.

### 3.7 Newly identified critical trust-boundary issue

The current Control Center v1.2.0 `.elbacanon` importer validates a package's self-declared member hashes and corresponding local run identity. It does not require or authenticate a Canon decision or issuer. Its config-patch validator allow-lists four sections but does not allow-list keys within `paths` and `hashes`. Those sections include authority, qualification, latch, and official-run roots that hwsctl later treats as trust inputs.

The resulting static authority flow is:

`Canon delivery package` → `install package-declared governance artifacts` + `merge paths/hashes config patch` → `rebind authority/qualification/latch roots` → `hwsctl admission trusts the rebound config`

This is a code-path capability, not evidence that an unauthorized package has been imported. Whether it is an exploitable security boundary depends on the project's package-trust and host-account threat model, which is not defined in the reviewed workspace.

## 4. Inference

### 4.1 Global model readiness

The current system can support bounded Europe-1890 mechanistic exploration and auditable continuation. It cannot support a literal Global causal-closure claim because omitted regions cannot originate actions or participate in full feedback loops, and several global systems are absent rather than represented as bounded uncertainty.

The gap is not simply entity count. It is the absence of an explicit boundary contract for external supply, demand, prices, capital, migration, empire/territory, military action, diplomacy, and environment.

### 4.2 Evolving historical agents

The system distinguishes actors, persons, offices, institutions, authority, perceptions, and procedures, which is an important foundation. However, the demonstrated runtime actor is primarily a fixed-identity, fixed-preference decision unit with evolving observations, actions, and short memory. Succession, preference formation, coalition change, transnational identity, officeholder replacement, and polity lifecycle are not demonstrated as endogenous production semantics.

### 4.3 AI Agent historiography

EHS can serve as the constitutional and epistemic policy layer for an AI-assisted historiography system. It is not yet an Agent system because it does not establish executable agent identities, model/run provenance, tool and data permissions, retrieval lineage, claim-level referential integrity, independent reviewer separation, or an end-to-end state machine.

The present machine controls are appropriate as reference contracts for trusted batch artifacts, but they are insufficient assurance for autonomous or semi-autonomous agents operating across O/E/A/N trust domains.

### 4.4 Long-term governance

The project is stronger at preserving what was accepted than at proving that the currently executing subject is still the accepted subject. Exact-byte doctrine, archived evidence, and scope-separated authority are strong. Live conformance, issuer authentication, revocation/freshness, restore/clone semantics, compatibility policy, and trust-root immutability are not mechanically closed.

## 5. Unknown

The following unknowns prevent a v3.x readiness certification:

- what “v3.x” denotes: system architecture, workflow addendum, HWS generation, Capability generation, or a combined release;
- whether “Global” requires executable global causal closure, bounded external interfaces, or only global narrative coverage;
- authoritative acceptance criteria for historical validity, causal validity, resolution parity, scale, and temporal granularity;
- whether external authority, package signing, trusted transport, or a unique production-root ledger exists outside the workspace;
- whether Control Center installed binaries are source-attested to the reviewed v1.2.0 source;
- whether actor/polity lifecycle is deliberately reserved to governed external transactions;
- whether EHS is intended to remain a human-led methodology with AI assistance or become an autonomous/multi-agent operational system;
- whether current schema evolution is intended to be strict, extension-aware, or version-negotiated.

## 6. Independent disposition

The current architecture should be regarded as:

- **credible and well controlled for its declared Europe-1890 bounded scope;**
- **not yet evidenced as a Global historical causal architecture;**
- **partially prepared, but not operationally sufficient, for evolving historical agents;**
- **methodologically prepared, but not operationally or assurance-complete, for AI Agent historiography;**
- **not ready for a v3.x architecture-baseline declaration until the target version namespace, trust model, causal-closure standard, actor-evolution contract, and live qualification semantics receive explicit governance decisions.**

This review does not invalidate existing Canon, actual outputs, HWS qualification, or EHS methodology. It does not grant or revoke authority.

**NO REMEDIATION.**
