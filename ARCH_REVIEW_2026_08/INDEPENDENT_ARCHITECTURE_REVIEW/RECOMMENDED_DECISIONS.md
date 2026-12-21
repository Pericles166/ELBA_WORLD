# ELBA WORLD Independent Architecture Review

## Recommended Decisions

**Review date:** 2026-08-21 (Asia/Shanghai)  
**Review posture:** External, static, read-only review  
**Remediation performed:** None

## 1. Purpose

This document recommends **which architecture and governance decisions must be made**, not what their outcomes should be. It does not propose a new design, select technologies, specify implementation details, or authorize remediation.

For each item:

- **Current Evidence** states why a decision is needed.
- **Inference** states the consequence of leaving it unresolved.
- **Unknown** lists facts the decision body must resolve.
- **Required decision record** describes the minimum policy boundary that should be made explicit, without prescribing a solution.

Priority means sequencing importance for a credible future v3.x baseline:

- **P0:** must be decided before the target architecture can be named or trusted.
- **P1:** must be decided before the associated capability can be claimed or qualified.
- **P2:** must be decided for sustainable multi-release evolution.

## 2. P0 - Baseline identity and trust decisions

### DEC-01 - Define the v3.x subject and version namespace

**Decision question**

What exact governed subject does “ELBA WORLD v3.x” identify, and how does that identity relate to System Architecture, HWS Core, Capability, controller, governance, Control Center, and EHS versions?

**Current Evidence**

The workspace contains System Architecture v2.0, an EHS workflow addendum v3.0, a tranche-governance addendum v3.1, HWS 3.5.0, Capability 1.x, and independently versioned tools.

**Inference**

Without a version-domain decision, an approval or readiness statement can identify different subjects for different reviewers.

**Unknown**

- Whether v3.x is a document generation, integrated system baseline, release train, or capability milestone.
- Which authority owns cross-domain supersession.

**Required decision record**

Declare the named subject, included component/version domains, supersession relation, compatibility expectations, and the authority able to promote that subject.

### DEC-02 - Define the Canon-delivery trust boundary

**Decision question**

Is a `.elbacanon` package a trusted governance-authority input, a downstream delivery object, or an artifact requiring independent authenticated authorization before it may affect control-plane configuration?

**Current Evidence**

The current importer can install governance artifacts and merge authority/qualification-related `paths` and `hashes`; hwsctl subsequently trusts those config values. The reviewed import path does not require an authenticated Canon decision or issuer.

**Inference**

The current code path permits a downstream delivery object to redefine upstream trust inputs unless an external single-principal or signing boundary is authoritative.

**Unknown**

- Package producer/importer identity and separation.
- External signatures, trusted transport, host ACLs, and installed-binary attestation.

**Required decision record**

Declare the trusted principals, the authoritative root inputs that delivery may and may not change, the evidence required to authenticate a delivery, and the intended layer direction.

### DEC-03 - Define authority authenticity and lifecycle

**Decision question**

What makes an official authority authentic, current, branch-specific, revocable, and single-use across copy, restore, and multiple hosts?

**Current Evidence**

Local validation uses content hashes and fixed issuer/status strings. Authority targets a month and uses a local config-selected latch, without locally established signer proof, expiry, revocation epoch, installation identity, or parent-tranche binding.

**Inference**

Content integrity alone cannot establish who authorized an action or whether the authority applies to the restored/current branch.

**Unknown**

- External issuer authentication and ledger controls.
- Backup, clone, rollback, revocation, and disaster-recovery semantics.

**Required decision record**

Declare the trust root, issuer-verification rule, state/branch binding, validity interval, revocation semantics, consumption scope, and restore/clone behavior.

### DEC-04 - Define qualification as subject identity plus live conformance

**Decision question**

What exact bytes and environment are the subject of controller and official-mode qualification, and what evidence proves that the live subject remains identical or is an authorized successor?

**Current Evidence**

The qualified controller has 41 files and the current controller 40, with four modified and one removed. Doctor is blind to this source drift, and existing qualification can return `ALREADY_QUALIFIED` based on stored labels.

**Inference**

Long-term evolution cannot rely on a qualification label that is detached from the executing subject.

**Unknown**

- External successor qualification or rebinding authority.
- Installer/migration provenance for current drift.

**Required decision record**

Declare subject granularity, live-conformance evidence, allowed successor relation, invalidation triggers, rebind/requalification authority, and diagnostic responsibilities.

## 3. P1 - Capability semantics decisions

### DEC-05 - Define “Global historical causal model” and its closure boundary

**Decision question**

What must be endogenous, explicitly external, aggregate, latent, or excluded before ELBA WORLD may claim Global causal scope?

**Current Evidence**

The current pack is explicitly Europe-focused with seven boundary actors and lacks complete world price, capital, migration, environment, territory, military, and diplomacy feedback outside that boundary.

**Inference**

Entity count alone cannot establish Global causality; the decisive issue is how material cross-boundary feedback is represented and disclosed.

**Unknown**

- Required geographic, temporal, actor, and mechanism coverage.
- Materiality thresholds and acceptable external interfaces.

**Required decision record**

Declare scope vocabulary, minimum endogenous mechanisms, permitted external/aggregate representations, causal-closure tests, uncertainty disclosure, and claims that remain prohibited.

### DEC-06 - Define federate timing and dependency semantics

**Decision question**

Which dependencies are same-month, lagged, iterative, or prohibited, and what makes execution order a reviewed model property rather than incidental manifest position?

**Current Evidence**

Core uses manifest order; the dependency planner is not used in the production path; most contracts are unassessed; declared reads are not runtime-enforced.

**Inference**

Changing list order can change causal behavior without an explicit model-contract change.

**Unknown**

- The intended dependency graph and whether current order has detached qualification.
- Accepted treatment of contemporaneous feedback.

**Required decision record**

Declare timing semantics, dependency ownership, read/write contract authority, ordering-change classification, cycle policy, and qualification evidence.

### DEC-07 - Define polity, territory, and sovereignty lifecycle ownership

**Decision question**

Which layer owns formation, dissolution, union, secession, annexation, occupation, sovereignty transfer, country-ID continuity, and territorial ownership?

**Current Evidence**

Agency lifecycle excludes polity and territory; the territorial-owner map is empty; political transitions and conflicts do not establish a common cross-layer lifecycle transaction.

**Inference**

Future Global history cannot maintain identity and causality through border/state change until lifecycle ownership is explicit.

**Unknown**

- Whether mutations are endogenous HWS results or governed between-tranche interventions.
- The predecessor/successor identity policy.

**Required decision record**

Declare authoritative entity kinds, lifecycle event ownership, cross-layer invariants, predecessor/successor semantics, and the evidence boundary between simulated and governed change.

### DEC-08 - Define the minimum semantics of an evolving historical agent

**Decision question**

Which aspects of identity, office, goals, beliefs, values, relationships, memory, learning, coalition, and action repertoire may evolve, and under what historical-evidence constraints?

**Current Evidence**

Current actors use fixed role menus and utility terms; decision memory is not consumed by choice; February-to-August actor identity/preferences are static; historical-person claims are zero.

**Inference**

“Evolving agent” currently has no testable minimum meaning, so capability claims cannot be qualified consistently.

**Unknown**

- Approved abstraction level for persons versus offices.
- Permissible endogenous learning and safeguards against anachronism.

**Required decision record**

Declare the capability vocabulary, mandatory mutable/immutable dimensions, evidence requirements, allowed learning/transition classes, and claims that a technical office agent may support.

### DEC-09 - Define atomic succession and political-transition invariants

**Decision question**

When a holder, regime, institution, or polity changes, which actor, authorization, procedure, perception, and history records must transition atomically?

**Current Evidence**

Office transfer can change holder without rebinding fixed actor person identity; ballot checks can then fail. Political transition changes country politics without updating the agency graph. No production lifecycle federate was found.

**Inference**

The current layers can describe mutually inconsistent historical authority after the first active succession or revolution.

**Unknown**

- External rebinding transactions and human governance workflows.
- Intended behavior for vacant, disputed, collective, or interim offices.

**Required decision record**

Declare the cross-layer invariant, transaction boundary, failure semantics, history preservation rule, and qualification cases for succession and transition.

### DEC-10 - Define the EHS operating model and Agent trust domains

**Decision question**

Is EHS a human-led method with AI assistance, a supervised-agent workflow, or an autonomous/multi-agent system, and which roles must be independent?

**Current Evidence**

EHS has strong O/E/A/N doctrine but no resident end-to-end Agent engine. Current schemas do not bind agent identity, model/tool provenance, reviewer independence, or permission scope.

**Inference**

An assurance model cannot be assessed until the autonomy and adversary assumptions are explicit.

**Unknown**

- Intended autonomy, human approval points, threat actors, and privacy/licensing limits.
- Whether operational services exist outside the workspace.

**Required decision record**

Declare roles and principals, autonomy level, human gates, trust-domain separation, permissions, provenance obligations, and which outputs remain proposals versus findings.

### DEC-11 - Reconcile EHS maturity, Red-Team, and Writer Firewall semantics

**Decision question**

What exact machine state authorizes transfer to General History, and what independently verifiable evidence proves Red-Team and Writer Firewall passage?

**Current Evidence**

Prose requires `MATURE_SYNTHESIS_READY`; schemas use `READY_FOR_WRITER`; a qualified fixture uses the latter. Red-Team and firewall fields are self-assertable and are not content-bound to independent review artifacts.

**Inference**

The current machine gate cannot prove the stronger methodology claim.

**Unknown**

- Authoritative maturity vocabulary.
- Required reviewer separation and acceptance authority.

**Required decision record**

Declare one state vocabulary, transition authority, bound review evidence, independence rule, failure/rework states, and publication eligibility semantics.

### DEC-12 - Define historical and causal validation claims

**Decision question**

Which evidence qualifies determinism, mechanism correctness, historical fit, causal validity, counterfactual use, temporal resolution, and Global scale, and how are those claims kept distinct?

**Current Evidence**

Existing HWS evidence strongly covers replay and integrity on limited cases; the Model Card excludes historical-content qualification; ROM accuracy is not qualified.

**Inference**

PASS language can be overextended from technical reproducibility to historical truth unless claim scopes are governed.

**Unknown**

- Acceptance metrics, reference datasets, uncertainty policy, and responsible review bodies.

**Required decision record**

Declare validation categories, permitted claims, evidence owners, scale envelopes, failure vocabulary, and the relationship between simulation evidence and Canon/EHS acceptance.

## 4. P1 - Long-run governance decisions

### DEC-13 - Define tranche maturity admission

**Decision question**

What exact governance evidence activates mature-duration tranches, and how is that evidence bound to the request and current branch?

**Current Evidence**

Governance prose requires first-production qualification before mature mode. The reviewed controller applies duration policy based on supplied rollout class rather than bound prior-qualification evidence.

**Inference**

Operator classification can become a substitute for governance proof.

**Unknown**

- External producer gates.
- The authoritative artifact marking transition to mature operation.

**Required decision record**

Declare the maturity authority, prerequisite evidence, subject/branch binding, allowed durations, rollback conditions, and diagnostic responsibility.

### DEC-14 - Define complete runtime environment identity

**Decision question**

Which interpreter, packages, native libraries, import paths, environment variables, locale/time services, and host properties are part of qualified execution identity?

**Current Evidence**

Current child execution inherits the ambient environment and doctor does not attest full import/native origins.

**Inference**

Project-file hashes alone do not guarantee equivalent executing semantics across hosts or over time.

**Unknown**

- External host/image attestation and production lockdown.
- The tolerated environment-variation envelope.

**Required decision record**

Declare the qualified environment boundary, tolerated variability, evidence of identity, contamination policy, and restoration/reproduction obligations.

## 5. P2 - Sustainable evolution decisions

### DEC-15 - Define cross-component schema compatibility and migration

**Decision question**

How do producers and consumers negotiate schema versions, extensions, deprecations, migrations, and mixed-version checkpoints?

**Current Evidence**

Strict and permissive schema styles coexist; some runtime validation is a hand-written subset; no common compatibility contract was found.

**Inference**

Long-term evolution can silently ignore new governance fields or reject legitimate extensions, depending on the consumer.

**Unknown**

- Intended strictness and supported compatibility windows.
- Which component owns migration evidence.

**Required decision record**

Declare compatibility modes, extension handling, migration authority, mixed-version policy, deprecation lifecycle, and validation-conformance obligations.

### DEC-16 - Define EHS referential integrity and revision propagation

**Decision question**

How are source, evidence, claim, interpretation, synthesis, review, and narrative artifacts content-bound, resolved, superseded, and invalidated after upstream change?

**Current Evidence**

References are plain identifiers; empty evidence-reference arrays can validate; revision records lack dependency hashes and propagation semantics.

**Inference**

A distributed Agent system cannot reliably identify stale dependent conclusions from current contracts alone.

**Unknown**

- External evidence-store guarantees.
- Retention, licensing, correction, and retraction requirements.

**Required decision record**

Declare artifact identity, resolver authority, content binding, dependency graph, invalidation/review propagation, supersession, and publication correction semantics.

### DEC-17 - Reconcile external authority before declaring readiness

**Decision question**

Which missing signer, successor qualification, package-trust, host-control, and workflow-control facts must be supplied by external authorities before any finding is closed?

**Current Evidence**

Several material controls may exist outside the local workspace, but no local evidence establishes them.

**Inference**

Treating missing local evidence as proof of absence would overstate the review. Treating it as proof of existence would understate risk.

**Unknown**

- All external authority artifacts and operational controls identified in DEC-02 through DEC-04, DEC-10, DEC-13, and DEC-14.

**Required decision record**

For each external claim, identify the responsible authority, authoritative artifact, subject, validity period, verification method, and supersession status. Until then, retain `EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED` rather than pass or fail.

## 6. Recommended decision sequence

The review recommends the following governance sequence, without selecting outcomes:

1. Establish the v3.x subject and trust roots: DEC-01 through DEC-04.
2. Establish capability meanings and semantic invariants: DEC-05 through DEC-12.
3. Establish long-run admission and environment identity: DEC-13 and DEC-14.
4. Establish sustainable compatibility and evidence lifecycle: DEC-15 through DEC-17.

No future capability claim should be inferred solely from the existence of a decision record; implementation and independent qualification would remain separate later activities.

**NO REMEDIATION.**
