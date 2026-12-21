# ELBA WORLD V3 Final Engineering Specification v1.0

**Document role:** normative Round-1 engineering specification for Round-2 implementation  
**Status:** implementation-ready specification; not an execution, Canon, qualification, or deployment authority  
**Date:** 2026-08-25  
**Readiness:** `READY_FOR_ROUND2_COMPLETE_IMPLEMENTATION`  
**Controlling architecture:**

- `ELBA_WORLD_ARCHITECTURE_DECISION_RESOLUTION_v1.0.md`, SHA-256 `c5a312122e40cd3fbddd20dd39b77b810bb2df91aca5a6b9c08bd81df311e718`
- `ELBA_WORLD_ARCHITECTURE_BASELINE_STATUS_v1.0.md`, SHA-256 `75481038b272e7c8ecc5a432c68b70446770b85c095ba47f16e65b84059cac93`

This specification implements the approved direction of META-ARCH-001 and DEC-ARCH-001 through DEC-ARCH-017. It does not reopen those decisions. `MUST`, `MUST NOT`, `SHOULD`, and `MAY` are normative. All paths are relative to the isolated Round-2 repository unless an absolute protected path is shown.

## 1. Scope, system purpose, and non-claims

ELBA WORLD V3 is one governed system with four separately authoritative activities:

1. generate historical Actual through a historical-world runtime;
2. generate and preserve world traces and source artifacts;
3. observe and research those sources through EHS;
4. govern claims, Canon, qualification, publication, and operator actions without collapsing them into runtime state.

The required flow is:

```text
governed baseline + Foundational Canon
    -> historical-world execution
    -> immutable world trace and generated source artifacts
    -> observation/access events
    -> evidence admission
    -> research questions, claims, explanations and review
    -> historiographical products and, only by separate authority, publication/Canon
```

Foundational Canon 1814-1890 remains frozen. Generated Actual begins 1891-01-01. Simulation progression MUST NOT depend on EHS activity, historian approval, Canon approval, or publication. Actual, Canon, EHS/research, qualification, tranche-review, publication, and displayed-control-state frontiers MUST remain separately typed.

V3 does not reinterpret an existing HWS run as globally or historically qualified. HWS 3.5.0 remains a protected, hash-bound legacy transition kernel. The successor runtime may wrap reusable functions only through exact hash-bound adapters and their recorded legacy evidence; it inherits no qualification. It supersedes HWS 3.5.0 only as the top-level ontology and coordinator for V3 executions and requires its own scope-correct qualification before any governed use that demands qualification.

## 2. Repository and package baseline

Round 2 MUST implement only in:

```text
D:\ELBA_WORLD\ENGINEERING_TRANSITION_2026_08\ROUND_2_WORKSPACE
```

using branch `engineering/v3-complete-implementation`. Its immutable preimplementation rollback commit is `5d7f214aa81713e034127ea7a1b3341b447ce4fe`; its verified current policy-only HEAD is `00db3ccf62fa5f2504d1c91cfb1d2621174aeee8`. Neither commit contains V3 functionality.

The target source layout is fixed:

```text
contracts/v3/                         versioned JSON Schemas and interface definitions
pyproject.toml + uv.lock               Python project definition and sole reviewed dependency lock
global.json + Directory.Packages.props pinned .NET SDK and centrally managed dependency versions
src/python/elba_world_runtime/        world, entity, scheduler and legacy adapters
src/python/elba_ehs/                  EHS orchestration, evidence, review and products
src/python/elba_control/              read/query API and governed command gateway
src/dotnet/ElbaWorld.ControlCenter/   desktop Control Center
packaging/windows/                    tracked Windows installer project and build/verification tools
migrations/                           explicit import mappings and state migrations
tests/                                unit, contract, integration, migration, E2E and long-horizon tests
tools/                                developer-only validators/build tools
evidence/                             generated, non-authoritative test/conformance evidence
docs/                                 implementation and operating documentation
runtime/scratch/                      ignored, disposable nonofficial import/install/run staging only
```

Every .NET project MUST carry a tracked `packages.lock.json`. Round 2 generates lock changes only through an explicit reviewed action and verifies Python with `uv lock --check`/`uv sync --frozen` and .NET with locked-mode restore. The Windows installer and all install/uninstall/rollback rehearsal output target only `runtime/scratch/install-rehearsal/` until exact `A0_ACTIVATION_AUTHORIZED` permits a separately governed production action.

Production artifacts MUST be consumed through immutable import manifests containing source path, size, SHA-256, declared authority, license, provenance/source-chain references, copy time, and importer version. If license or provenance is not established by the inspected source, the manifest MUST record `UNKNOWN` plus a non-empty reason and MUST NOT infer a grant or source chain. Round 2 MUST NOT edit any protected production path in place.

Round 2 may produce an installable successor candidate and rehearse side-by-side install, uninstall, and rollback only inside an isolated staging root in the Round-2 workspace. Production installation, any production application/runtime pointer switch, and activation require the separately resolved `A0_ACTIVATION_AUTHORIZED` gate for the exact baseline, migration, runtime, UI, and production destinations; absent that gate, those operations MUST remain fail-closed and unperformed.

## 3. Runtime and authority boundaries

### 3.1 Components

| Component | Owns | May consume | Must never own |
|---|---|---|---|
| Baseline and authority resolver | immutable artifact identity, status/supersession graph, trust roots, effective-authority result | signed governance records and exact artifacts | simulation truth, Canon decisions, research conclusions |
| World runtime | branch world state, entity/process lifecycle, causal effects, scheduler, checkpoints, deterministic traces | approved baseline, capability packages, authorized execution manifest | Canon, EHS claims, publication authority |
| HWS 3.5 adapter | projection to/from the exact legacy contracts and invocation of hash-bound reusable kernel/federates | successor read projection and imported HWS artifact | successor world state, authority, direct production-path writes |
| Capability layer | versioned world content, model forms, parameters, coverage and resolution policies | source/evidence references and world contracts | runtime authority or Canon |
| Observation boundary | trace-to-source and source-to-observation transitions, access policy | committed world traces and source ecology | research claim approval |
| EHS | evidence catalog, research objects, agent work, review, synthesis, products | admitted observations/evidence and permitted archival sources | world truth mutation, simulation veto, Canon/publication by default |
| Governance | permissions, authority attestations, qualification and Canon/publication decisions | immutable evidence packages | runtime state mutation |
| Control service | read projections, preflight, command admission, audit receipt | all permitted status/query APIs | direct model writes or implicit authority |
| Control Center | human-readable status, investigation, safe commands | Control service only | filesystem inference, direct database mutation, filename-based Canon inference |

### 3.2 Failure containment

- A world transaction is atomic. Any validation, authorization, contract, conservation, dependency, solver, or persistence failure MUST leave the prior checkpoint authoritative and MUST emit a failed-attempt receipt outside the world-state hash chain.
- EHS failure MUST stop only the affected EHS activity. It MUST NOT make a simulation command unavailable unless that command independently lacks execution authority.
- GUI/query failure MUST NOT alter authoritative state. Commands MUST be idempotent or require a unique command ID and return an immutable receipt.
- Authority resolution failure, unknown status, missing trust root, invalid signature, ambiguous supersession, or hash mismatch MUST fail closed for privileged actions and remain visible for read-only inspection.
- Qualification failure limits claims and admission. It MUST NOT rewrite artifacts, Canon, Actual, or prior evidence.

## 4. Common identity, data, and trust contracts

### 4.1 Canonical object envelope

Every authoritative or provenance-bearing V3 object MUST have the following envelope. Payloads are JSON compatible and validate against a pinned schema hash.

```yaml
schema_uri: string
schema_version: semver
schema_sha256: 64-lowercase-hex
object_id: stable URI-like identifier
object_type: controlled string
revision_id: immutable identifier
subject_id: immutable identifier of the governed subject
status: controlled enum
lane: ACTUAL | CANON | EHS | ENSEMBLE | COUNTERFACTUAL | BENCHMARK | SENSITIVITY | INTERVENTION | DIAGNOSTIC | GOVERNANCE
valid_time: {start: instant, end: instant|null}
transaction_time: instant
recorded_at: RFC3339 instant
created_by: actor-or-service identity
baseline_id: string|null
branch_id: string|null
authority_refs: [TypedRef]
permission_ref: TypedRef|null
supersedes: [TypedRef]
content_sha256: 64-lowercase-hex
payload: object
retention_class: AUTHORITATIVE | EVIDENCE | REPRODUCIBILITY | REGENERABLE
sensitivity: PUBLIC | INTERNAL | RESTRICTED
signature: SignatureEnvelope|null
```

`content_sha256` is SHA-256 of the RFC 8785 JSON Canonicalization Scheme representation of `payload`. The entire envelope excluding `signature` is canonicalized for signing. No object is mutable: changes create a new revision with explicit `supersedes`.

### 4.2 Typed references

Bare filenames, path strings, and unversioned IDs are not sufficient references.

```yaml
ref_type: object | artifact | blob | state-path | time-span
object_id: string|null
revision_id: string|null
sha256: string
schema_sha256: string|null
artifact_path_hint: string|null
valid_time: {start: instant, end: instant|null}|null
selector: JSON-Pointer|null
```

A reference that participates in authority, evidence, causality, migration, qualification, Canon, or publication MUST include a content hash. Human-readable path hints are non-authoritative.

### 4.3 Signatures and trust

Privileged authority records MUST use a registered signature profile. The initial interoperable profile is `ED25519/JCS-SHA256/v1`. The signed message is the ASCII context `ELBA-WORLD-AUTHORITY-v1`, a NUL byte, and the 32-byte SHA-256 digest of the canonical unsigned envelope. `SignatureEnvelope` contains profile, key ID, signer subject, signature bytes in base64url, signed time, and trust-policy reference.

Trusted public keys, roles, revocation intervals, delegation limits, and permitted subject types live in an immutable `TrustPolicy`. A mutable configuration file, local install path, filename, UI selection, or possession of a package MUST NOT confer authority. Trust-policy replacement itself requires an authority valid under the predecessor policy or an explicitly documented root-recovery procedure.

### 4.4 Integrated baseline manifest

`contracts/v3/integrated_baseline_manifest.schema.json` MUST require:

```yaml
baseline_id: string
baseline_version: semver
status: CANDIDATE | APPROVED | SUSPENDED | SUPERSEDED | REVOKED
purpose: string
created_at: instant
valid_from: instant
valid_until: instant|null
supersedes: [TypedRef]
authority_refs: [TypedRef]
trust_policy_ref: TypedRef
architecture_resolution_refs: [TypedRef]
hws_kernel_artifact_ref: TypedRef
world_runtime_artifact_ref: TypedRef
capability_pack_refs: [TypedRef]
schema_set_ref: TypedRef
model_set_ref: TypedRef
configuration_set_ref: TypedRef
environment_ref: TypedRef
migration_ref: TypedRef|null
qualification_refs: [TypedRef]
permitted_uses: [string]
prohibited_claims: [string]
content_sha256: string
```

Changing any bound artifact creates a new `baseline_id`. Component qualification, baseline approval, execution authorization, Actual identity, Canon status, EHS status, and publication status remain independent.

### 4.5 Authority resolution

`src/python/elba_control/authority/resolver.py` MUST resolve an authority graph, not select the newest timestamp or a `CURRENT` filename. Resolution performs, in order:

1. schema and content-hash validation;
2. signature/trust validation at signing time;
3. subject and permitted-action match;
4. valid-time and revocation evaluation;
5. explicit supersession traversal;
6. conflict and ambiguity detection;
7. terminal effective-status reduction.

The result is `EFFECTIVE`, `INACTIVE`, `SUPERSEDED`, `REVOKED`, `CONFLICT`, `INCOMPLETE`, or `EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED`, with the exact evidence path. Local absence MUST NOT be interpreted as proof that external authority does not exist.

### 4.6 Separate clocks and present-state projection

The system preserves the approved eight clocks as separately named fields or typed timestamps:

1. occurrence / world-valid time;
2. actor-knowledge time;
3. record-creation/revision time;
4. archive/access time;
5. EHS-acquisition time;
6. interpretation/review time;
7. publication time;
8. system-transaction/supersession time.

Source-production/revision, observation, Canon-decision/effective, architecture-approval, qualification, execution-frontier, tranche-review, and GUI-refresh times are additional typed timestamps or lane frontiers and MUST map to—not replace or conflate—the approved clocks. A `PresentStateProjection` returns each lane/frontier with source references, confidence, and staleness independently. No `current_month` field may merge them.

World time uses `HistoricalInstant`, containing `calendar_id`, `original_label`, `normalized_ordinal`, `subday_fraction`, `precision`, `boundary_convention`, and uncertainty where applicable. System/recording time uses an offset-bearing RFC 3339 `SystemInstant`. The legacy boundary label `1891-08-31T24:00:00` is preserved verbatim and orders equivalently to normalized `1891-09-01T00:00:00`; import records both forms and the conversion rule. Host `DateTime`, locale, filename parsing, or implicit timezone MUST NOT define historical ordering. In later contracts, `instant` means `HistoricalInstant` for world-valid/fork/occurrence fields and `SystemInstant` for recording/transaction/signing fields.

## 5. Persistence and transaction architecture

### 5.1 Authoritative stores

V3 uses an append-only content-addressed store (CAS) and an append-only event/authority ledger. Default development layout:

```text
data/objects/sha256/<first-two-hex>/<sha256>.json
data/blobs/sha256/<first-two-hex>/<sha256>
data/ledgers/<ledger-id>/segments/<sequence>-<segment-sha256>.jsonl
data/checkpoints/<branch-id>/<checkpoint-id>/manifest.json
data/projections/<projection-name>.sqlite
```

CAS and ledgers are authoritative. SQLite query projections are disposable and MUST be reproducible from the immutable stores. A projection row MUST include source object revision/hash and projection build ID. No GUI or EHS command writes a projection directly.

Ledger entries contain monotonically increasing sequence, prior-entry hash, entry hash, envelope ref, recorded time, and writer identity. Segment manifests bind the first/last sequence and Merkle root. Crash recovery ignores uncommitted staging directories and resumes from the last committed manifest.

### 5.2 World transaction protocol

For transaction `T`:

1. bind baseline, branch, parent checkpoint and scheduler manifest;
2. stage an immutable read snapshot and component-specific projections;
3. execute due nodes into `EffectProposal` objects without shared mutation;
4. validate schemas, declared reads/writes, authority, lifecycle, conservation, uncertainty, and resolution limits;
5. deterministically order and reconcile compatible effects;
6. solve only declared feedback groups;
7. construct new state, causal records, traces and indexes;
8. hash all objects and checkpoint manifest;
9. atomically publish the commit marker;
10. emit observation-eligible source artifacts after world commit.

The deterministic commit key is `(effective_time, scheduler_phase, dependency_layer, component_id, effect_id)`. If two proposals conflict and no declared resolver applies, the transaction fails with `EW-SCHED-409-WRITE_CONFLICT`. No winner is selected from list order or thread timing.

### 5.3 Checkpoint contract

```yaml
checkpoint_id: string
world_id: string
branch_id: string
lane: string
baseline_ref: TypedRef
parent_checkpoint_ref: TypedRef|null
world_valid_time: instant
transaction_time: instant
state_root_ref: TypedRef
entity_registry_ref: TypedRef
process_queue_ref: TypedRef
resolution_state_ref: TypedRef
coverage_manifest_ref: TypedRef
uncertainty_context_ref: TypedRef
event_chain_head: string
rng_trace_head: string
scheduler_manifest_ref: TypedRef
migration_lineage: [TypedRef]
content_sha256: string
```

Replay success means exact committed checkpoint, event, and RNG-trace hashes match. Semantic equivalence alone is insufficient for deterministic profiles.

## 6. World state and global registry

### 6.1 Top-level state

`contracts/v3/world/world-state.schema.json` MUST define:

```yaml
world_id: string
schema_version: semver
baseline_id: string
branch_id: string
lane: string
parent_checkpoint_ref: TypedRef|null
valid_time: instant
transaction_time: instant
foundational_canon_anchor_ref: TypedRef
entity_registry_ref: TypedRef
entity_state_refs: [TypedRef]
relation_refs: [TypedRef]
process_refs: [TypedRef]
network_refs: [TypedRef]
spatial_topology_ref: TypedRef
scheduler_profile_ref: TypedRef
resolution_state_ref: TypedRef
uncertainty_context_ref: TypedRef
coverage_manifest_ref: TypedRef
observation_policy_ref: TypedRef
provenance_root_ref: TypedRef
```

The world is not a `countries` dictionary. Existing country records are derived compatibility projections.

### 6.2 State fact

Every mutable historical value is represented by `contracts/v3/world/state-fact.schema.json` directly or by an indexed columnar equivalent with the same semantics:

```yaml
fact_id: string
subject_ref: TypedRef
predicate_ref: TypedRef
value: scalar | quantity | category-ref | TypedRef | distribution
valid_interval: {start: instant, end: instant|null}
transaction_interval: {start: instant, end: instant|null}
status: ASSERTED | DERIVED | INHERITED | LATENT | CONTESTED | UNKNOWN
perspective_ref: TypedRef|null
uncertainty_refs: [TypedRef]
evidence_refs: [TypedRef]
derivation_ref: TypedRef|null
resolution_profile_ref: TypedRef
provenance_refs: [TypedRef]
```

`ABSENT`, numeric zero, `UNKNOWN`, `NOT_APPLICABLE`, `NOT_OBSERVED`, and `OMITTED_UNRESOLVED` are distinct. Missing JSON is invalid for required predicates. Units use a versioned unit registry. Money includes currency/price-base. Spatial values reference a versioned geometry/topology. Facts with overlapping valid intervals and incompatible values require a declared contested-set or fail validation.

### 6.3 Required domain contracts

The world contract MUST support, without requiring uniform detail:

- temporal: intervals, instants, calendars, cadence and lag;
- spatial: territory, geometry, jurisdiction, topology, movement and uncertain boundaries;
- institutional: offices, rules, competencies, mandates, memberships and procedures;
- economic/material: stocks, flows, production, consumption, prices, currencies, credit, ownership and residual accounts;
- military/security: forces, command, capability, logistics, mobilization, conflict processes and security relations;
- population: cohorts/communities, residence, identity assertions, migration, mortality and household/labor attributes at permitted resolution;
- information/perception: sources, access, beliefs, uncertainty, censorship, media and actor-specific knowledge;
- cultural/semantic: time-valid vocabularies, languages, identities, practices and contested classifications;
- environment/health: climate, land, resources, disease processes, exposure and cross-border effects;
- lineage/provenance: immutable identities, predecessor/successor relations, migrations, evidence and transformations.

Every domain package declares owned predicates, read predicates, conserved accounts, temporal cadence, uncertainty behavior, evidence ceiling, coverage boundaries, and qualification scope.

## 7. Dynamic historical entity ecology

### 7.1 Entity record

`contracts/v3/world/entity.schema.json` MUST be open to versioned types and MUST initially support person, office, institution, organization, faction, movement, government, regime, polity, state, empire, dependency, colony, territory, spatial unit, population/community, ethnic/national/language/religious community, class/estate, diaspora, treaty, commitment, network, process, infrastructure/material system, and aggregate external system.

```yaml
entity_id: immutable string
entity_kind: vocabulary term
schema_epoch: string
name_assertions: [SemanticAssertion]
category_assertions: [SemanticAssertion]
valid_interval: {start: instant, end: instant|null}
lifecycle_status: LATENT | FORMING | ACTIVE | TRANSFORMING | DISSOLVED | ABSORBED | UNKNOWN
predecessor_relations: [TypedRef]
successor_relations: [TypedRef]
representation_refs: [TypedRef]
membership_refs: [TypedRef]
containment_refs: [TypedRef]
spatial_extent_refs: [TypedRef]
agency_episode_refs: [TypedRef]
memory_ref: TypedRef|null
resolution_profile_ref: TypedRef
uncertainty_refs: [TypedRef]
evidence_refs: [TypedRef]
provenance_refs: [TypedRef]
```

Entity existence, legal category, recognition, territorial control, membership, representation, and agency are separate assertions. A country-like UI summary MUST NOT collapse polity, state, government, regime, sovereignty, territory, population, and diplomatic recognition into one object.

### 7.2 Historical semantics

`SemanticAssertion` contains term/vocabulary revision, asserting perspective, actor self-description flag, mapping to other vocabularies, valid time, transaction time, confidence/uncertainty, contested-by references, evidence, and provenance. Vocabulary revisions are immutable and carry replacement/compatibility mappings. Modern analytic categories MUST be labeled as analyst/model assertions and MUST NOT silently become historical actors' own categories.

### 7.3 Relations and political facets

Relations are time-valid, directed or symmetric as declared, typed, evidence-bearing, uncertainty-bearing entities. Required political relations include:

- government-administers-polity;
- regime-structures-government;
- state-claims-sovereignty;
- polity-controls-territory;
- state-recognizes-state/government;
- empire/dependency/colony relations;
- office-represents/institution-has-competency;
- population-resides-in/identifies-as/is-classified-as;
- successor-inherits obligation/asset/recognition/process.

Territorial control, legal sovereignty, claimed territory, effective administration, and external recognition MUST be separately representable and may conflict.

### 7.4 Lifecycle transaction

Required transition types are `FORM`, `ACTIVATE`, `TRANSFORM`, `SPLIT`, `MERGE`, `ANNEX`, `DISSOLVE`, `SECEDE`, `SUCCEED`, `TRANSFER_TERRITORY`, `GAIN_AGENCY`, `LOSE_AGENCY`, `CHANGE_REPRESENTATION`, and extensible governed types.

```yaml
lifecycle_event_id: string
event_type: string
effective_time: instant
recorded_time: instant
source_entity_refs: [TypedRef]
target_entity_refs: [TypedRef]
causal_process_refs: [TypedRef]
preconditions: [PredicateAssertion]
state_changes: [EffectProposal]
continuity_allocation_ref: TypedRef
inheritance_plan_ref: TypedRef
recognition_changes: [EffectProposal]
uncertainty_refs: [TypedRef]
evidence_refs: [TypedRef]
provenance_refs: [TypedRef]
```

One lifecycle transition commits atomically. It allocates territory, populations, obligations, assets, liabilities, memberships, authorities, active processes, causal commitments, memories, and lineage. Each item is `INHERITED`, `DIVIDED`, `SHARED`, `TERMINATED`, `HELD_IN_ESCROW`, or `UNRESOLVED`. Unallocated continuity state fails with `EW-LIFE-422-INCOMPLETE_ALLOCATION`; uncertainty is not permission to drop it.

Identity invariants:

- immutable entity IDs are never recycled;
- transformation may preserve identity only when its declared continuity rules pass;
- split/merge creates explicit lineage and allocation records;
- dissolution closes agency but preserves evidence, memory, responsibility, and downstream references;
- a name or category change does not imply a new entity;
- a new entity cannot receive fabricated pre-formation history;
- every live reference resolves at its valid time.

## 8. Agency, decision, perception, and memory

Agency is a time-bounded capability exercised through a representation or mandate, not an automatic property of every entity.

```yaml
agency_episode_id: string
entity_ref: TypedRef
representation_ref: TypedRef
office_or_mandate_ref: TypedRef|null
valid_interval: {start: instant, end: instant|null}
authority_scope: [string]
decision_capacity: object
goal_and_interest_assertions: [TypedRef]
institutional_constraints: [TypedRef]
belief_state_ref: TypedRef
memory_state_ref: TypedRef
relationship_view_ref: TypedRef
strategic_culture_assertions: [TypedRef]
ideological_assertions: [TypedRef]
action_repertoire_ref: TypedRef
decision_policy_ref: TypedRef
uncertainty_refs: [TypedRef]
provenance_refs: [TypedRef]
```

The separately referenced agency payloads use canonical schemas `contracts/v3/world/belief-state.schema.json`, `memory-state.schema.json`, `relationship-view.schema.json`, and `decision-policy.schema.json`. They preserve time, perspective, uncertainty, provenance and revision identity independently; a federate or GUI projection MUST NOT replace them with unversioned dictionaries.

Strategic culture, ideology, goals, and tendencies are historically situated assertions with evidence and time bounds, not universal game-like sliders. Unknown traits remain unknown. Composite actors act only through governed aggregation/representation procedures.

`DecisionTrace` MUST bind:

```yaml
decision_id: string
agency_episode_ref: TypedRef
decision_time: instant
knowledge_cutoff: instant
observation_refs: [TypedRef]
belief_revision_refs: [TypedRef]
memory_input_refs: [TypedRef]
perceived_option_refs: [TypedRef]
constraint_refs: [TypedRef]
relationship_state_refs: [TypedRef]
decision_mechanism_ref: TypedRef
selected_action_ref: TypedRef
expected_effect_refs: [TypedRef]
authorization_ref: TypedRef
uncertainty_refs: [TypedRef]
```

An actor may read only its belief/observation projection, not world truth. The runtime MUST deny unauthorized truth reads. Knowledge freshness is the last valid observation/source cutoff; updating a record in a later transaction MUST NOT advance knowledge time.

Memory includes episodic references, summarized patterns, inherited/institutional memory, forgetting/suppression, confidence, valid recall interval, and derivation. A decision mechanism that declares memory inputs MUST demonstrably consume them; otherwise it declares memory non-operative. Adaptation is a recorded revision to beliefs, goals, repertoire, relationship model, constraints, or policy, with causal trigger and uncertainty.

Office succession is one transaction that closes the predecessor's office-bound agency episode, changes the office holder, starts or binds the successor episode, updates authorization, and invalidates stale decision actors. A holder/decision-actor mismatch is a hard invariant failure.

## 9. Events, processes, structures, and causality

### 9.1 Separation of concepts

- **State** is a valid-time set of facts.
- **Event** is a bounded occurrence that proposes/records changes.
- **Process** persists across time and schedules transitions.
- **Structure** is a set of enduring constraints, capacities, topology, and distributions.
- **Causal effect** records a mechanism-mediated influence and its lag, uncertainty, scale, and residual.
- **Observation consequence** is information available through a source/access path, not automatic truth exposure.

```yaml
causal_effect_id: string
source_event_or_process_ref: TypedRef
target_ref: TypedRef
mechanism_ref: TypedRef
domain: vocabulary term
effective_interval: {start: instant, end: instant|null}
lag_model_ref: TypedRef|null
scale: object
direction: string
magnitude_or_distribution: object
precondition_refs: [TypedRef]
mediator_refs: [TypedRef]
conservation_account_ref: TypedRef|null
unmodeled_residual: object|null
uncertainty_refs: [TypedRef]
observation_consequence_refs: [TypedRef]
provenance_refs: [TypedRef]
```

```yaml
process_id: string
process_type: vocabulary term
owner_refs: [TypedRef]
participant_refs: [TypedRef]
target_refs: [TypedRef]
start_time: instant
state_ref: TypedRef
scheduled_transition_refs: [TypedRef]
termination_conditions: [PredicateAssertion]
feedback_links: [TypedRef]
resource_account_refs: [TypedRef]
responsibility_refs: [TypedRef]
uncertainty_refs: [TypedRef]
```

Delayed effects and processes survive checkpoints. Path dependence is represented by retained state, memory, lineage, active commitments, and causal history, not by an unexplained hidden accumulator. Cross-model interaction occurs through typed effects; components MUST NOT mutate one another's state. Emergent effects are allowed only through a registered detector/derivation that records inputs, algorithm, threshold, model form, and uncertainty.

### 9.2 Conservation and residuals

Each declared conserved or balanced quantity names units, accounts, source/sink rules, tolerance, aggregation behavior, and residual treatment. An external boundary flow is an explicit source/sink. Material residual above tolerance fails the transaction; a permitted unmodeled residual is recorded as uncertainty and contributes to causal-closure debt.

## 10. Scheduler and multi-temporal composition

### 10.1 Component contract

```yaml
component_id: string
component_version: semver
artifact_ref: TypedRef
model_form_ref: TypedRef
reads: [StateSelector]
writes: [StateSelector]
consumes_events: [string]
emits_events: [string]
owns_process_types: [string]
time_semantics: {cadence, trigger, lag, calendar}
causal_dependencies: [string]
feedback_group: string|null
conservation_contract_refs: [TypedRef]
input_schema_refs: [TypedRef]
output_schema_refs: [TypedRef]
uncertainty_contract_ref: TypedRef
qualification_ref: TypedRef|null
```

Runtime phases are:

1. admit due events and process transitions;
2. freeze the read snapshot;
3. construct the dependency graph from declared causal, read, and write relations;
4. execute independent nodes against least-privilege projections;
5. validate results and conservation;
6. commit conflict-free effects in the deterministic order;
7. solve declared feedback groups;
8. apply lifecycle and resolution transitions atomically;
9. produce traces and source candidates;
10. checkpoint and publish hashes.

Monthly cadence remains supported, but is not universal. Components may be event-driven, daily, weekly, monthly, annual, or continuous-process approximations. Exchanges use timestamped events/effects. There is no mandatory monthly EHS, epistemic, Canon, or historian approval gate.

### 10.2 Dependency and feedback rules

- Production order is derived from declared causal dependencies and access conflicts, never a manually meaningful list.
- All valid topological permutations MUST yield the same checkpoint hash. If not, the missing causal dependency is a defect.
- Read selectors are enforced by projection; undeclared reads fail.
- Write selectors are enforced for every component, not only a qualified subset.
- A cycle is invalid unless assigned to a registered feedback group with solver, convergence metric, tolerance, iteration cap, initial-state rule, and rollback behavior.
- Solver configuration is part of the execution identity.
- Non-convergence fails without a partial commit.

### 10.3 Reproducibility and invalid execution

An execution manifest binds all artifacts, schemas, environment, scheduler graph, solvers, coverage, resolution, branch, initial checkpoint, random root, and authorization. Before state mutation, the runtime MUST reject only execution-invalid conditions such as unbound dependencies, unresolved execution authority, hash mismatches, incompatible schemas, unsupported migration, technical-integrity failure or state-corruption risk. A claim profile constrains the claims or publication permitted from an execution; a forbidden claim profile MUST NOT block otherwise valid simulation progression. A rejected or failed execution attempt gets an immutable diagnostic receipt but never becomes Actual.

## 11. Dynamic multi-resolution

Resolution is a target-specific vector, not a global macro/meso/micro effort flag:

```yaml
temporal: controlled rank
spatial: controlled rank
actor: controlled rank
institutional: controlled rank
material: controlled rank
informational: controlled rank
causal: controlled rank
observational: controlled rank
```

`ResolutionProfile` contains target, current vector, evidence ceiling, causal floor, latent backing references, promotion and demotion rules, minimum dwell time, hysteresis thresholds, retained invariants, conservation rules, information-loss budget, reversibility declaration, and qualification scope.

Promotion:

- MAY reveal already retained latent state;
- MAY sample a microstate from an aggregate distribution only as an explicit epistemic realization with seed/address and uncertainty;
- MUST preserve identity, lineage, totals, active processes, obligations, relations, and prior causal commitments;
- MUST NOT invent facts or imply evidence beyond the evidence ceiling;
- MUST record new model-form/uncertainty and qualification implications.

Demotion:

- MUST emit an `InformationLossLedger` naming every discarded/aggregated field, preserved statistic, uncertainty change, affected claims, archive reference, and reversibility limit;
- MUST retain active processes, commitments, lineage, harm/accountability facts, boundary state, and conservation accounts;
- MUST archive detail when the profile promises reversal;
- MUST fail when projected loss exceeds the governed budget.

Hysteresis requires distinct promotion/demotion thresholds and minimum dwell. A transition is a world event. Rapid oscillation, evidence-ceiling violation, silent heterogeneity loss, or failed round-trip invariant is a qualification defect.

## 12. Global causal coverage

The system requires global causal presence, not uniform maximum detail. Each domain publishes a `CoverageManifest`:

```yaml
domain: string
valid_interval: {start, end}
covered_nodes: [{ref, representation_class, resolution_profile_ref}]
covered_edges: [{ref, representation_class, reciprocity_rule_ref}]
boundary_interfaces: [TypedRef]
imports: [FlowContract]
exports: [FlowContract]
residual_accounts: [TypedRef]
known_omissions: [{description, causal_effect, treatment, uncertainty_ref}]
evidence_ceilings: [TypedRef]
closure_metrics: object
qualification_ref: TypedRef|null
```

Representation classes are `INTERNAL`, `ADAPTER`, `AGGREGATE`, `LATENT`, and `EXOGENOUS`. Every materially relevant pathway must terminate in a modeled entity/system or explicit boundary adapter. Missing nodes or edges MUST NOT silently mean zero.

Coverage is required for diplomacy, conflict/security, trade, finance/currency/credit, migration, resources/commodities, environment/climate, disease, infrastructure/technology, information/media, and transnational institutions/networks. Interfaces define direction, units, cadence, reciprocity, uncertainty, conservation/residual behavior, and promotion trigger.

Qing/China, Japan, Korea/Joseon, the Americas, Africa, and Asia outside the current Europe-centered roster require explicit identity and causal-boundary representation before a global qualification claim. This does not require every polity to be a full-resolution actor. Empire aggregates and dependencies MUST declare which causal capabilities are internalized, delegated, latent, or separately represented.

`CausalClosureDebt` is measured per domain and boundary: unresolved material flow, unrepresented actor initiation, unclosed feedback, unknown reciprocity, residual magnitude, and evidence limitation. Claim profiles set maximum allowed debt; no metric may hide known omissions.

## 13. Uncertainty, realizations, branches, and interventions

### 13.1 Uncertainty contract

```yaml
uncertainty_id: string
uncertainty_type: ALEATORY | EPISTEMIC | MODEL_FORM | MEASUREMENT | STRUCTURAL | SEMANTIC
carrier_ref: TypedRef
representation: distribution | interval | set | categorical | narrative-limit
parameters: object
dependence_refs: [TypedRef]
evidence_refs: [TypedRef]
reducibility: REDUCIBLE | PARTLY_REDUCIBLE | IRREDUCIBLE | UNKNOWN
propagation_rule_ref: TypedRef
sensitivity_ref: TypedRef|null
claim_effect: object
provenance_refs: [TypedRef]
```

Unknown is not a probability distribution unless an explicit modeling choice creates one. Dependence/correlation objects are first-class and versioned; independent sampling MUST NOT be assumed merely because dependence data is absent. Derived outputs retain the uncertainty types and source references that materially affect them. Model-form and structural uncertainty MUST be visible alongside stochastic intervals.

### 13.2 Branch manifest

```yaml
branch_id: immutable string
lane: ACTUAL | ENSEMBLE | COUNTERFACTUAL | BENCHMARK | SENSITIVITY | INTERVENTION
parent_branch_id: string|null
parent_checkpoint_ref: TypedRef
fork_time: instant
intervention_ref: TypedRef|null
realization_id: string
random_root: 256-bit value
random_address_policy_ref: TypedRef
world_version: string
model_version: string
schema_version: string
purpose: string
permitted_claims: [string]
prohibited_claims: [string]
authority_ref: TypedRef
```

Rules:

- Actual identity is immutable. A rerun creates a new attempt/realization and cannot silently replace prior Actual.
- `ENSEMBLE`, `COUNTERFACTUAL`, `BENCHMARK`, and `INTERVENTION` outputs cannot be promoted to Actual by renaming or copying.
- Branch merge is prohibited until a separately governed reconciliation semantics exists; comparison does not merge state.
- Every intervention names its changed facts/rules, effective time, scope, rationale, and uncertainty.
- RNG addresses are a keyed tuple `(baseline_id, branch_id, realization_id, component_id, semantic_entity_id, process_id, variable_id, valid_time, draw_purpose, draw_index)`, never collection position or execution order.
- Adding an unrelated entity/component MUST NOT perturb existing semantic addresses.
- Replay uses stored algorithm/profile identity and validates every consumed address/value.

Invalid technical attempts receive immutable `AttemptReceipt` identities and failure evidence but never receive a valid realization or Actual identity. Sensitivity branches record varied parameters/model forms, comparison design, and common-random identity; sharing a master seed without identical semantic RNG addresses is not a valid common-random claim.

### 13.3 Non-executable change proposals

World, entity and branch exploration in the Control Center use one sealed proposal family. `contracts/v3/proposal/proposal-envelope.schema.json` defines the common immutable envelope and discriminates exactly one of `resolution-change-proposal.schema.json`, `entity-change-proposal.schema.json` or `branch-intervention-proposal.schema.json`. All four schemas are registered in `schema_catalog.json`; private or untyped proposal payloads are forbidden.

```yaml
proposal_id: immutable string
revision: positive integer
previous_revision_ref: TypedRef|null
proposal_kind: RESOLUTION_CHANGE | ENTITY_CHANGE | BRANCH_INTERVENTION
status: DRAFT | SUBMITTED | WITHDRAWN | SUPERSEDED
creator_ref: TypedRef
created_at: transaction instant
base_snapshot_ref: TypedRef with revision and sha256
target_subject_refs: [TypedRef]
proposed_valid_time: HistoricalInstant|null
input_refs: [TypedRef]
rationale: string
uncertainty_refs: [TypedRef]
payload: exact oneOf payload selected by proposal_kind
payload_sha256: sha256 of canonical payload bytes
proposal_permission_ref: TypedRef
provenance_refs: [TypedRef]
```

The three closed payloads are:

- `ResolutionChangeProposal`: exact region/entity and current `ResolutionProfile` refs; requested resolution-vector changes; trigger evidence; causal-sufficiency, evidence-ceiling, archive-backing, conservation and information-loss assessments; no direct `ResolutionTransition` identity;
- `EntityChangeProposal`: exact entity/revision and vocabulary refs; proposed assertion, relation or lifecycle operations; proposed valid time; lineage/allocation/conservation implications; no committed lifecycle-event identity; and
- `BranchInterventionProposal`: exact parent branch and checkpoint refs; proposed fork time and non-Actual lane; changed fact/rule/intervention declarations; scope, rationale, uncertainty, comparability and random-address-policy refs; no branch or realization identity.

`proposal_kind`, proposal ID and storage partition are immutable across revisions. Create requires revision 1 and a null predecessor; revise requires the exact current predecessor ref, expected snapshot/revision and unchanged kind. The command type, `proposal_kind`, payload schema and logical store must match or the whole command fails with `EW-SCHEMA-422-PROPOSAL_KIND_MISMATCH` and zero writes. Proposal permission is authority only to append the proposal record; it is never execution, world-state, entity-state, resolution-transition, Actual, Canon or publication authority. A separately authorized workflow must validate and translate an accepted proposal into the ordinary governed command/input contracts. No proposal handler may call the runtime, create a branch/realization, mutate an entity or resolution, or write outside its append-only proposal partition.

### 13.4 Path-dependence carriers

Path dependence is implemented through `contracts/v3/world/path-dependence-carrier.schema.json`, not a generic “history matters” flag:

```yaml
path_dependence_carrier_id: string
carrier_type: COMMITMENT | INVESTMENT | LEGAL_PRECEDENT | ORGANIZATIONAL_ROUTINE | LEARNING | NETWORK_EFFECT | TRAUMA_MEMORY | TECHNOLOGY | DEMOGRAPHY | EXTENSIBLE
subject_refs: [TypedRef]
origin_event_or_process_refs: [TypedRef]
state_ref: TypedRef
persistence_rule_ref: TypedRef
decay_rule_ref: TypedRef|null
reinforcement_rule_ref: TypedRef|null
disruption_conditions: [PredicateAssertion]
cross_resolution_preservation_rule_ref: TypedRef
uncertainty_refs: [TypedRef]
evidence_refs: [TypedRef]
claim_effect: object
```

Debt and treaty commitments, irreversible investment, legal precedent, organizational routine, learning, network effects, trauma/collective memory, technology, and demography MUST be representable without hard-coding the list as exhaustive. Lifecycle, migration, and resolution transitions allocate or preserve active carriers explicitly.

Ensemble frequency is reported as frequency under the named model, baseline, parameter distribution, and sample design. It MUST NOT be labeled calibrated real-world probability without an independent calibration object and qualification covering that claim.

## 14. Trace, source, observation, and evidence boundary

### 14.1 Object chain

The required provenance chain is:

```text
WorldFact / Event / Process
  -> WorldTrace
  -> SourceArtifact
  -> AccessEvent
  -> Observation
  -> EvidenceAdmission
  -> EvidenceItem
  -> ClaimEvidenceLink
  -> Claim / Explanation / Product
```

Each arrow is a separate immutable object. A later object refers by revision and content hash; it does not copy authority from its predecessor. The cross-layer canonical schemas are `contracts/v3/world/observation.schema.json` for the observation emitted at the world/access boundary and `contracts/v3/ehs/evidence-admission.schema.json` for the governed EHS admission decision; EHS references the canonical Observation and MUST NOT define a private duplicate.

`WorldTrace` records generating checkpoint/event/process, visibility class, emitted content hash, trace time, and permitted downstream conversion. It may contain omniscient diagnostic material but that material is not ordinary historical evidence.

`contracts/v3/world/generated-source.schema.json` defines the world-generated `SourceArtifact`. It requires producer entity/representation, perspective, production time, medium, content/blob hash, access policy, intended audience where known, preservation state, fabrication/error uncertainty, suppression/destruction events, and provenance. Sources generated within the world are artifacts inside the historical world; runtime diagnostics are a separate source class.

`contracts/v3/world/access-event.schema.json` defines `AccessEvent`, requiring observer/research identity, source, access time, access mechanism, authorization, completeness/redaction, chain of custody, and result hash.

`Observation` requires observer, observation time, world-valid-time scope, information cutoff, source/access references, method, extraction output hash, uncertainty, and provenance. The same source may produce different observations without changing the source.

`EvidenceAdmission` records the proposed observation/source, research scope, admissibility rule, decision, deciding identity, conflicts, limitations, effective time, and signed receipt. Admission allows research use only; it grants neither truth, Canon, publication, nor simulation authority.

### 14.2 Access enforcement

- World components receive world-state projections appropriate to their contract.
- Historical actors receive only their belief, memory, relationship, and observation projection.
- EHS production activities receive only admitted evidence and permitted source/observation objects.
- A separately labeled diagnostic or benchmark activity MAY access world truth for validation, but its outputs are marked `OMNISCIENT_DIAGNOSTIC` and cannot support ordinary official/public historical claims.
- Every export from the observation boundary is policy checked and auditable.
- No database credential, filesystem path, developer mode, or GUI command may bypass this policy in an official activity.

## 15. EHS V3 architecture

EHS means Elba Historiographical System. EHS V3 is a governed research and historiography system with automated agents; it is not a simulation controller, Canon authority, reroll mechanism, or publication authority.

### 15.1 Module boundaries

```text
src/python/elba_ehs/
  identity/            principals, agents, model/tool provenance
  permissions/         default-deny activity capability enforcement
  catalog/             immutable sources, observations and evidence
  research/            charters, questions, hypotheses and research graph
  claims/              claims, support/opposition, explanations and comparisons
  orchestration/       activity plans, queues, agent execution and budgets
  review/              assignment, independence, red-team and disposition
  synthesis/           synthesis, revision and dependency invalidation
  products/            citation-bound historiographical products
  policy/              claim-language, harm, publication and retention rules
  api/                 EHS query/command handlers
```

EHS authoritative objects use the common CAS/ledger. Search/vector/full-text indexes are rebuildable projections and MUST retain exact source spans and object hashes. Generated model text is never authoritative until captured as an immutable activity output.

### 15.2 Research charter and question

`ResearchCharter` binds subject, lane, temporal/spatial/entity scope, canonical anchor, allowed evidence classes, excluded/privileged sources, question types, claim ceiling, harm/sensitivity policy, resource budget, review profile, publication prohibition/permission, authority, and expiration.

`ResearchQuestion` includes stable ID, charter reference, exact wording, decomposition/parent questions, scope, horizon, concepts/vocabulary versions, required evidence, evaluation criteria, status, dependencies, creator identity, revisions, and provenance. Question status is `DRAFT -> APPROVED_FOR_RESEARCH -> ACTIVE -> SUSPENDED | ANSWERED | CLOSED`; transition receipts require permission.

### 15.3 Evidence and citation

`EvidenceItem` binds admitted observation/source revision and hash, exact cited span or structured selector, extraction/normalization transformation, relevance assertion, reliability/limitation assessment, applicable time/scope, uncertainty, and custody. An empty selector, missing content hash, unresolved evidence reference, or hash mismatch fails validation.

`Citation` binds product span, exact evidence/source content hash, source locator, quoted/paraphrased mode, transformation trail, and rendering style. Rendering never replaces the machine binding. Revision of a source/evidence object does not silently retarget an existing citation.

### 15.4 Hypotheses, claims, and explanations

```yaml
claim_id: string
claim_revision_id: string
question_ref: TypedRef
claim_text: string
claim_type: DESCRIPTIVE | CAUSAL | COMPARATIVE | INTERPRETIVE | COUNTERFACTUAL | METHODOLOGICAL
claim_level: EXPLORATORY | OFFICIAL_NONPUBLIC | OFFICIAL_PUBLIC
scope: object
asserted_by: PrincipalRef
support_links: [TypedRef]
opposition_links: [TypedRef]
uncertainty_statement: string
confidence_basis: object
qualification_refs: [TypedRef]
dependency_refs: [TypedRef]
limitations: [string]
status: string
submission_ref: TypedRef|null
review_disposition_refs: [TypedRef]
```

`contracts/v3/ehs/claim-evidence-link.schema.json` defines `ClaimEvidenceLink`, which names the evidence span, relation (`SUPPORTS`, `OPPOSES`, `CONTEXTUALIZES`, `LIMITS`, `MISSING_EXPECTED_EVIDENCE`), inference method, strength basis, scope, author, and uncertainty. Support count alone is not strength.

`Hypothesis` records alternatives, discriminating observations, falsifiers, priors only when justified, update history, unresolved evidence, and status. `CausalExplanation` records cause/mechanism/context/mediators, temporal ordering, counter-evidence, rival explanations, causal-model and trace references, sensitivity, limitations, and claim ceiling. A causal chain displayed from simulation is model evidence, not automatic historical truth.

`CounterfactualComparison` binds factual branch/anchor, intervention branch, minimal intervention, comparability checks, model/version identities, outcome contrast, sensitivity ensemble, scope, and claim restrictions. It cannot overwrite either branch.

### 15.5 Agent execution and provenance

Every automated activity begins with an immutable `ActivityPlan` and produces an `AgentRun`:

```yaml
activity_id: string
activity_type: INGEST | EXTRACT | SEARCH | QUESTION | CLAIM | EXPLAIN | COMPARE | REVIEW | SYNTHESIZE | WRITE | EDIT
principal_id: string
agent_instance_id: string
agent_role: string
model_provider: string
model_id: string
model_revision_or_digest: string
inference_configuration: object
system_prompt_sha256: string
instruction_bundle_refs: [TypedRef]
tool_registry_ref: TypedRef
tool_call_records: [TypedRef]
permission_snapshot_ref: TypedRef
input_refs: [TypedRef]
input_bundle_sha256: string
output_refs: [TypedRef]
output_bundle_sha256: string
environment_ref: TypedRef
started_at: instant
ended_at: instant
nondeterminism_disclosure: object
human_intervention_refs: [TypedRef]
failure_or_limitations: [string]
```

Unknown model revision, missing prompt hash, unrecorded tool output, or unresolved input content limits the output to exploratory status. Secrets are referenced by secret ID, never logged. Tool permission is capability-based and default-deny. EHS agents have no `WORLD_TRUTH_READ`, `ACTUAL_WRITE`, `CANON_WRITE`, `SIMULATION_CONTROL`, `REROLL`, `QUALIFICATION_SIGN`, or `PUBLICATION_SIGN` capability by default.

### 15.6 Orchestration and human control

The orchestrator executes a versioned activity DAG. Nodes declare inputs, outputs, tools, permissions, budget, retry policy, and review requirement. Retries create new attempt IDs; they do not overwrite output. A failed node leaves downstream nodes blocked with a reason. Human edits create attributed revisions and preserve both pre- and post-edit content.

Automation MAY propose questions, admissions, claims, hypotheses, explanations, reviews, synthesis, and prose. Only the authority/permission policy determines which transitions an agent or person may approve. An EHS queue backlog or failure never gates world progression.

### 15.7 Structural reviewer independence

Prompt or persona switching is insufficient. A material official/public claim requires:

1. an immutable submitted claim revision and input bundle hash;
2. a signed `ReviewAssignment` made before the review output;
3. reviewer principal and agent instance distinct from submitter principal/agent;
4. no shared mutable conversation or hidden scratch state with the submitter;
5. an independent permission snapshot and execution record;
6. declared model/provider/personnel and organizational conflict attributes;
7. policy evaluation of prohibited overlap (same agent instance always prohibited; additional model/provider/human separation set by review profile);
8. access only to the frozen submission/review packet plus explicitly logged supplemental evidence;
9. a review bound to exact input and output hashes;
10. a disposition by an authorized identity distinct from mere review generation.

`IndependenceAssessment` returns `PASS`, `FAIL`, or `UNRESOLVED`, with machine-readable reasons. `FAIL`/`UNRESOLVED` cannot satisfy an official/public review gate. Red-team findings are immutable and categorized as evidence error, unsupported inference, scope leakage, causal overclaim, uncertainty failure, provenance failure, harm/representation risk, or other documented class.

### 15.8 Revision and dependency invalidation

Every synthesis, claim, explanation, review, and product declares exact dependency revisions/hashes. When a dependency is superseded, revoked, corrupted, reclassified, or materially changed, a dependency scanner emits an `ImpactAssessment` and marks dependent projections `STALE_PENDING_REVIEW`. It never mutates old objects. Stale official/public products remain accessible with a warning and cannot be republished until the policy-defined reassessment completes.

### 15.9 Historiographical product

`HistoriographicalProduct` binds charter, questions, claim revisions, synthesis revision, citations, author/editor/agent runs, historiographical approach, intended audience, uncertainty and limitations, review packet, harm review where applicable, rendering artifact hashes, product status, publication decision, and Canon relation. Product completion, publication approval, and Canon incorporation are three separate events.

## 16. Claim governance

### 16.1 Claim levels

| Level | Permitted use | Minimum admission conditions | Required language/control |
|---|---|---|---|
| `EXPLORATORY` | internal hypothesis/search/model investigation | bound inputs and agent/human provenance; explicit limitations | tentative language; no official/public presentation |
| `OFFICIAL_NONPUBLIC` | governed internal research conclusion | approved charter, admitted evidence, support/opposition assessment, uncertainty, qualification compatibility, independent review where material | scoped conclusion; model/source limitations; authorized disposition |
| `OFFICIAL_PUBLIC` | publication candidate | all nonpublic controls plus publication profile, structural independent review, citation integrity, harm review when triggered, authorized publication decision | approved public language, abstention/downgrade rules, immutable published artifact |

### 16.2 Mandatory semantics

- A simulation output is evidence about the named model execution, not automatically a fact about real history.
- One Actual is not “most probable” unless a separately supported calibration claim establishes that meaning.
- Raw ensemble frequency is not calibrated probability.
- Qualification is evidence that a named subject met a named profile under named conditions. It is not truth, Canon, authority for a different subject, or publication approval.
- Canon status applies only to exact decision/run/checkpoint/branch/object bindings.
- Evidence conflicts and absence are preserved; synthesis does not erase opposition.
- A claim exceeding evidence, observation, coverage, resolution, uncertainty, or qualification ceilings MUST be downgraded, narrowed, or marked `ABSTAINED`.

The claim policy engine returns `ALLOW`, `DOWNGRADE`, `NARROW`, `ABSTAIN`, or `DENY`, with rule IDs and evidence. Override requires a separately permitted, signed decision and cannot falsify provenance.

## 17. Accountable harm representation

Harm is represented as historically situated processes, events, effects, experiences, responsibility assertions, and source conditions—not as entertainment scoring or a single optimization reward. `contracts/v3/world/harm-process.schema.json` is the canonical cross-layer process schema; EHS harm review and representation schemas reference it rather than redefining the process.

`HarmRecord` MUST support:

```yaml
harm_id: string
harm_type: governed vocabulary term
event_or_process_refs: [TypedRef]
affected_person_or_population_refs: [TypedRef]
responsible_entity_assertions: [ResponsibilityAssertion]
command_participation_facilitation_refs: [TypedRef]
coercive_institution_refs: [TypedRef]
spatial_extent_refs: [TypedRef]
valid_interval: {start, end}
dimensions: {mortality, injury, displacement, deprivation, coercion, material_loss, cultural_loss, long_tail_effects}
uncertainty_refs: [TypedRef]
contested_attribution_refs: [TypedRef]
source_refs: [TypedRef]
source_silence_or_suppression_refs: [TypedRef]
memory_and_aftereffect_refs: [TypedRef]
claim_restrictions: [string]
accountable_owner_ref: TypedRef
review_profile_ref: TypedRef
```

Responsibility is a typed assertion (direct, ordered, enabled, participated, benefited, failed duty, contested, unknown) with evidence, perspective, time, confidence, and opposition; architecture does not infer moral or political judgment from a numeric score. Affected populations remain identifiable at the safest warranted resolution. Aggregation MUST preserve high-severity and contested facts and MUST NOT make affected groups disappear.

Safeguards:

- no reward, leaderboard, celebratory animation, or optimization objective based on harm magnitude;
- no unlabeled conversion of uncertainty/absence/source silence into zero;
- source destruction, suppression, non-survival, unequal archival presence, and survivor memory are modeled explicitly;
- sensitive details use least-privilege access and auditable redaction while retaining protected authoritative content;
- official/public claims involving material harm require a named accountable owner and configured independent harm review;
- GUI summaries show people affected, attribution status, uncertainty, source conditions, and long-tail effects without sensationalization;
- model developers cannot self-authorize publication merely by satisfying a technical test.

## 18. Qualification architecture

### 18.1 Qualification envelope and record

```yaml
qualification_id: string
profile_id: string
profile_revision: string
subject_ref: TypedRef
subject_dependency_refs: [TypedRef]
environment_ref: TypedRef
scope: object
intended_use: object
acceptance_criteria:
  - criterion_id: string
    criterion_revision: string
    criterion_ref: TypedRef
    acceptance_rule: object
    required_evidence_refs: [TypedRef]
assessor:
  identity_ref: TypedRef
  independence_class: string
  independence_assessment_ref: TypedRef
  conflict_disclosure_refs: [TypedRef]
assumptions: [object]
uncertainty_quantification:
  method_refs: [TypedRef]
  result_refs: [TypedRef]
  limitations: [object]
claims_permitted: [string]
claims_excluded: [string]
test_evidence_refs: [TypedRef]
known_limitations: [string]
failure_effects:
  - finding_class: string
    affected_scope: object
    effect: string
    progression_blocking: boolean
    authority_ref: TypedRef
requalification_triggers:
  - trigger_id: string
    trigger_condition: object
    affected_scope: object
    detection_evidence_refs: [TypedRef]
suspension_conditions:
  - condition: object
    authority_ref: TypedRef
    evidence_refs: [TypedRef]
revocation_conditions:
  - condition: object
    authority_ref: TypedRef
    evidence_refs: [TypedRef]
supersession_conditions:
  - condition: object
    successor_ref: TypedRef
    authority_ref: TypedRef
    evidence_refs: [TypedRef]
issued_at: instant
valid_from: instant
valid_until: instant|null
validity_event_refs: [TypedRef]
status: CANDIDATE | QUALIFIED | SUSPENDED | EXPIRED | REVOKED | SUPERSEDED
issuer_ref: TypedRef
authority_ref: TypedRef
status_transition_refs: [TypedRef]
```

The serialized `QualificationEnvelope` contains this `QualificationRecord` payload inside the common authoritative-object envelope from Section 4.1. The common envelope's `signature` signs the record and is not duplicated inside the payload. Every field above is mandatory; an inapplicable or unresolved value is represented explicitly with a typed status/reason and never by omission. `authority_ref` identifies the exact qualification-decision authority; it is distinct from the assessor and issuer identities. Criteria, evidence, assessor-independence, uncertainty, validity-event, failure-effect, trigger, and status-transition references bind exact revisions and hashes.

Qualification is exact-subject, exact-version, exact-profile, exact-environment, exact-scope, and exact intended use. It is non-transitive. A successor, adapter, controller, installer, source tree, package, environment, capability, GUI, or claim does not inherit another subject's qualification without explicit profile evidence. Failure effects are profile- and finding-class-specific: only an execution-invalid technical, integrity, or state-corruption finding may block simulation progression. Historical-world, causal, EHS/AI-assurance, product-admissibility, claim-profile, Canon-review, or publication-profile failure MUST NOT block an otherwise valid simulation progression; it restricts or suspends only the affected claim, workflow, product, qualification scope, or governed action.

### 18.2 Five primary profiles and required scoped extensions

| Primary profile | Must demonstrate | Mandatory named scopes/extensions |
|---|---|---|
| Simulation Qualification | deterministic transaction/replay, RNG addressing, checkpoint recovery, access/write contracts, environment and artifact binding, failure atomicity | runtime/kernel; scheduler/composition implementation conformance; live controller, Control Plane and GUI command-integrity/conformance |
| Historical World Qualification | world sufficiency for the named question/scope/horizon, entity/population/political semantics, temporal/spatial validity, evidence limits, migration integrity and long-horizon evolution | global causal coverage; dynamic resolution; entity lifecycle/lineage; semantic continuity; harm-preserving retention |
| Causal Model Qualification | declared mechanisms/interfaces, ordering, lag/feedback, conservation/residuals, alternatives, uncertainty/sensitivity, composition and stated failure envelope | cross-model composition; global boundary/closure claims; resolution-dependent causal validity; branch comparability |
| EHS Qualification | source criticism, source-observation-admission integrity, content/citation binding, permissions, AI/tool provenance, dependency invalidation and truth-store isolation | evidence integrity; structural independent review; Agent/model/tool assurance; incident/suspend/correct propagation |
| Historiographical Product Qualification | exact product/edition/claim graph admissibility for its audience and purpose | claim-level evidence/uncertainty language; citation rendering; independent/harm review; revision status; publication/Canon separation |

Named scopes/subprofiles remain exact, separate and non-transitive, but do not create an overall ELBA PASS or replace the five approved primary families. A generic runtime pass cannot imply global coverage, lifecycle, dynamic resolution, causal validity, EHS integrity, reviewer independence, product admissibility, Canon, or truth. Long-horizon evidence MUST cover 10-, 50-, and 100+-year synthetic conformance fixtures including formation, split/merge/dissolution, succession, delayed processes, migration, resolution transitions, schema migration, stale products, and rollback.

Qualification tooling produces candidate evidence in Round 2. Official qualification/requalification occurs only under separately verified authority. A doctor command MUST hash all bound controller/runtime/source/config/environment artifacts and compare them with the exact qualification subject; it MUST report source drift and import origin, not merely operational health.

## 19. Migration and compatibility

### 19.1 Protected legacy inputs

The following remain immutable external dependencies/evidence:

- sealed HWS 3.5.0 release ZIP, SHA-256 `75a1eb96b2d0f3443e969dd1689abb960b4f925bcc16d34c99e41340c3f723af`;
- HWS wheel, SHA-256 `466fe279754241be69dabe3b816c9e69d70a3c2a6ed20623d691a5683e8144f2`;
- Europe-1890 capability v1.3.1 ZIP, SHA-256 `f0ac5c258612ae2cdbb14ef8febcd6e33649f7eb557250836ffe7aa9bdd0880d`;
- Day-1 launch package, SHA-256 `46882cbd2ac5af02fde48b4d623765fbd3cf2b367a871eab208a5686b78bbc8c`;
- latest completed local Actual state file, SHA-256 `948fb1489743f743c62f3a834a2cf82fa16dfc1f3265ed0adabcb7c166f6cd19`, canonical state hash `57630f0e8781274d8b34e1d5c0796ebcd8236dc727ee7e60aee28f552ed4b32b`;
- existing official runs, tranche records, Canon evidence, EHS v1.0.0, Source Ecology baseline, EHRP, governance, and architecture evidence.

An import tool first copies required protected bytes into `runtime/scratch/protected-imports/`, an ignored development-staging area inside the isolated repository, and produces a tracked content-addressed import manifest under `migrations/import-manifests/`. Each imported member and aggregate manifest MUST retain original source path, size, SHA-256, declared authority/status, license, provenance/source-chain references, copy time, and importer version. When license or provenance cannot be established from the inspected evidence, the exact field value is `UNKNOWN` with a non-empty reason and source/evidence boundary; missing knowledge MUST NOT be converted into a license grant, public-domain assertion, or invented provenance. Only manifests, mappings and migration plans are tracked under `migrations/`; protected copied bytes and disposable staging are never tracked. The importer refuses a mismatch. Source path is provenance only and does not confer authority.

### 19.2 HWS compatibility adapter

`src/python/elba_world_runtime/adapters/hws35/` MUST provide:

- legacy country/state read projection;
- actor/office/institution projection;
- federate invocation under enforced read/write selectors;
- deterministic conversion of legacy patch/event output to typed `EffectProposal`/trace;
- RNG address bridge with an explicit compatibility profile;
- checkpoint importer/exporter for development fixtures only;
- mapping diagnostics and a loss/unknown ledger.

The adapter MUST NOT pass a successor checkpoint directly into unmodified legacy HWS as if it were a legacy state. It MUST NOT append successor events to an old official event chain. A legacy projection is derived and non-authoritative.

### 19.3 Actual-frontier migration

Round 2 implements and tests, but does not activate without authority, a deterministic migration from the exact August frontier into a **derived continuation candidate**:

1. validate exact source checkpoint/state/baseline hashes;
2. create immutable legacy-to-V3 entity/predicate/relation mappings;
3. map every source path to `PRESERVED`, `TRANSFORMED`, `DERIVED`, `UNKNOWN`, `OMITTED_UNRESOLVED`, or `NOT_APPLICABLE`;
4. preserve legacy IDs as aliases while assigning stable V3 IDs;
5. separate polity/state/government/regime/territory/population facets without fabricating unsupported values;
6. create agency episodes from current actors/offices and flag holder/actor uncertainty;
7. import active processes, obligations, events, RNG and lineage where supported;
8. record missing global history as latent/unknown, never invented backstory;
9. produce the V3 checkpoint, migration manifest, reconciliation report, round-trip projection, and hashes;
10. prove the source is byte-identical and legacy replay evidence is unchanged.

Whether the derived candidate continues the same Actual lane or begins a governed successor branch is an activation authority decision. Implementation MUST fail closed until the required authority record is present.

### 19.4 EHS v1 and research assets

EHS v1.0.0, Source Ecology, and EHRP are immutable legacy imports. Migration converts their objects to V3 candidates with exact source/object hashes, schema mapping, unresolved fields, inferred-field flags, and original status. Generic actor/source profiles remain generic; migration MUST NOT imply world-specific coverage. Self-asserted reviewer identity does not satisfy V3 independence. Existing claims/products remain historical evidence and are not automatically upgraded.

### 19.5 Controller and GUI transition

The current Control Center remains preserved evidence. V3 is additive in the isolated repository. The new Control service reads immutable V3 APIs and explicit legacy adapters; it MUST NOT infer authority from directory names or file months.

The observed current controller qualification drift (qualified 41-file controller versus current 40-file controller: 36 unchanged, four modified, one removed) remains unresolved evidence. Round 2 MUST NOT label live `hwsctl` qualified, repair/rebind it in place, or inherit its cached qualification. A successor controller has its own subject hash and qualification profile.

Both existing progression gates require migration: `MainViewModel.cs` gates GUI run availability on active EHS/Source Ecology, and `HWS/tools/tranchectl/tranchectl.py:287-291` enforces the same coupling in backend tranche admission. Historical parent/child authorities and completed runs that bound those exact EHS releases remain immutable evidence. The V3 command gateway MUST derive simulation admission solely from the new execution policy and authority contract; it reports EHS health independently and never requires EHS for progression.

The Canon importer is replaced at the V3 boundary by signed, hash-bound `CanonDecision` ingestion. Exact `run_id`, `checkpoint_id`, `branch_id`, object/content hashes, valid scope, authority and trust path are mandatory. Month-only or filename-only inference is invalid.

### 19.6 Rollback

Rollback selects a prior immutable baseline/checkpoint; it does not mutate or delete history. Each migration is forward-only at the object level and has a tested projection/rollback plan. Failed development imports may be removed only from isolated regenerable staging; provenance manifests and protected source artifacts remain. Activation packages include old-baseline replay evidence and a procedure to select the prior compatible runtime without rewriting new objects.

## 20. Service and interface contracts

### 20.1 Python protocols

Core modules MUST expose typed protocols equivalent to:

```python
AuthorityResolver.resolve(subject_ref, action, at_time) -> AuthorityDecision
ArtifactStore.put(envelope, expected_hash) -> TypedRef
WorldRepository.load_checkpoint(ref) -> ImmutableWorldSnapshot
Scheduler.plan(snapshot, due_items, execution_manifest) -> SchedulePlan
Scheduler.execute(plan) -> TransactionCandidate
TransactionValidator.validate(candidate) -> ValidationReport
WorldRepository.commit(candidate, expected_parent) -> CheckpointRef
ResolutionEngine.evaluate(snapshot, triggers) -> list[ResolutionTransition]
ObservationBoundary.materialize(committed_trace, policy) -> list[SourceArtifactRef]
EvidenceGateway.admit(proposal, activity_context) -> EvidenceAdmissionRef
EhsOrchestrator.execute(activity_plan_ref) -> AgentRunRef
ClaimPolicy.evaluate(claim_revision_ref, target_level) -> ClaimPolicyDecision
QualificationResolver.evaluate(subject_ref, profile_ref, use) -> QualificationDecision
```

Implementations MUST use immutable input types, explicit cancellation/deadline, structured results, and stable error codes. Exceptions do not carry partial authoritative objects.

### 20.2 Local control API

The following API routes are logical, transport-neutral operations. The desktop profile MUST use one pinned `elba_control` child process and length-prefixed UTF-8 JSON request/response frames over standard input/output, with no listening network port. A separately deployed service profile MAY map the same contracts to authenticated HTTPS or another OS-protected loopback transport, but cannot change authority or command semantics. The complete query-operation and command-type surface is the one specified by Sections 12.1 and 13.3 of `ELBA_WORLD_V3_GUI_AND_CONTROL_CENTER_SPECIFICATION_v1.0.md`. `contracts/v3/protocol/route-catalog.json` is normative and MUST contain one entry for every named query operation and command type. Query operations map deterministically to `GET /api/v3/query/{service-id}/{operation-id}` and commands to `POST /api/v3/commands/{command-type}`. The resource paths below are mandatory convenience aliases to those same handlers, not a reduced operation set or an authority shortcut. Grouped aliases dispatch only the exact `CommandEnvelope.command_type` and preserve the same authorization, idempotency, receipt, and write-boundary semantics. A GUI operation MUST NOT fall back to direct filesystem access because it lacks an individually listed alias. The stable aliases include:

```text
GET  /api/v3/status
GET  /api/v3/baselines/{id}
GET  /api/v3/authority/{subject-id}
GET  /api/v3/worlds/{world-id}/branches
GET  /api/v3/proposals
GET  /api/v3/checkpoints/{id}
GET  /api/v3/entities/{id}
GET  /api/v3/entities/{id}/lineage
GET  /api/v3/entities/{id}/agency
GET  /api/v3/events
GET  /api/v3/processes
GET  /api/v3/causal-chains/{id}
GET  /api/v3/resolution
GET  /api/v3/coverage
GET  /api/v3/observations
GET  /api/v3/ehs/questions|evidence|claims|reviews|products
GET  /api/v3/qualifications
GET  /api/v3/audit/receipts
POST /api/v3/commands/execution/preflight
POST /api/v3/commands/execution/start
POST /api/v3/commands/execution/cancel-safe-boundary
POST /api/v3/commands/canon-delivery/validate
POST /api/v3/commands/canon-delivery/commit
POST /api/v3/commands/ehs/activities
POST /api/v3/commands/ehs/submissions
POST /api/v3/commands/ehs/reviews
POST /api/v3/commands/governance/import
POST /api/v3/commands/proposals
POST /api/v3/commands/branches/proposals
POST /api/v3/commands/artifacts/export
```

`GET /api/v3/proposals` is the collection convenience alias only for `IProposalQueryService.QueryProposals`. `GetProposal` and `GetProposalHistory` use their individually generated normative query routes; the collection alias never dispatches to either by parameter inference.

`POST /api/v3/commands/proposals` is the generic convenience alias for the six exact proposal command types in GUI Specification Section 13.3. `POST /api/v3/commands/branches/proposals` accepts only `branch_proposal.create` and `branch_proposal.revise`; it is never an execution alias. Both reach the same proposal gateway and preserve schema-kind, snapshot, authorization, receipt and write-boundary checks.

Queries return data plus `source_refs`, `projection_build_id`, `as_of_transaction_time`, and `staleness`. Pagination order is stable. Every command accepts the exact `CommandEnvelope` shared with GUI Specification Section 13.1: unique command ID and `command_type`; idempotency key; principal/session/permission context; requested action; exact subject, lane, baseline, branch/realization and checkpoint refs where applicable; expected snapshot and revision; authority, qualification and input refs; canonical parameters and hash; request/not-after times and nonce; dry-run flag and commit-phase write-plan hash; bound confirmation token when required; correlation ID; and detached signature. It returns `ACCEPTED`, `REJECTED`, `CONFLICT`, or `COMPLETED` with immutable receipt ref; a `COMPLETED` result also carries the exact `COMMITTED`, `STOPPED_SAFE_BOUNDARY`, `NO_OP`, or `FAILED_ROLLED_BACK` outcome defined by the GUI/control-plane contract. HTTP success MUST NOT be used as authority status.

### 20.3 Error taxonomy

Stable codes use `EW-<DOMAIN>-<HTTP-LIKE>-<NAME>`:

- `EW-AUTH-403-NO_EFFECTIVE_AUTHORITY`
- `EW-AUTH-403-UNASSIGNED_PROFILE`
- `EW-AUTH-409-EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED`
- `EW-AUTH-409-AMBIGUOUS_SUPERSESSION`
- `EW-TRUST-422-SIGNATURE_INVALID`
- `EW-HASH-422-CONTENT_MISMATCH`
- `EW-SCHEMA-422-INCOMPATIBLE_REVISION`
- `EW-SCHEMA-422-PROPOSAL_KIND_MISMATCH`
- `EW-STATE-409-PARENT_CHANGED`
- `EW-STATE-409-SNAPSHOT_STALE`
- `EW-SCHED-403-UNDECLARED_READ`
- `EW-SCHED-403-UNDECLARED_WRITE`
- `EW-SCHED-409-WRITE_CONFLICT`
- `EW-SCHED-422-FEEDBACK_NONCONVERGENCE`
- `EW-LIFE-422-INCOMPLETE_ALLOCATION`
- `EW-RES-422-EVIDENCE_CEILING`
- `EW-RES-422-LOSS_BUDGET_EXCEEDED`
- `EW-COVER-422-SILENT_BOUNDARY`
- `EW-OBS-403-TRUTH_ACCESS_DENIED`
- `EW-EHS-409-DEPENDENCY_STALE`
- `EW-REVIEW-422-INDEPENDENCE_FAILED`
- `EW-CLAIM-422-EVIDENCE_CEILING`
- `EW-QUAL-409-SUBJECT_DRIFT`

Errors contain correlation ID, domain, severity, retryability, human summary, machine details, evidence refs, and remediation authority class. `contracts/v3/protocol/error-code-catalog.json` is the single source for each wire code and its localization-neutral `reason_key`; generated Python and C# enums MUST match it exactly. Secrets and restricted content are never placed in messages.

## 21. Security, operations, and observability

- Least privilege applies to filesystem, API, tool, activity, and authority operations.
- Development/test stores are visibly distinct from Actual/Canon stores; production paths are read-only to Round-2 processes.
- All privileged commands require authenticated principal, current permission snapshot, effective authority, exact target identity, and immutable receipt.
- Logs are structured and redact secrets; audit ledgers preserve action, target, input hash, result, identity, authority path, and time.
- Health (`UP/DOWN/DEGRADED`), integrity (`MATCH/DRIFT/UNKNOWN`), qualification, authorization, and semantic state are separate fields.
- Dependency health never substitutes for authority. EHS health never gates simulation progression.
- Backups are content-verified; restore is tested against CAS/ledger hashes and rebuildable projections.
- Build artifacts carry source commit, dependency lock hash, schema set, build environment, SBOM, and signature where the profile requires it.
- No telemetry leaves the controlled environment unless an explicit policy and operator consent permit it.

## 22. Required implementation tests

At minimum Round 2 MUST implement the following named tests (language-appropriate suffixes are allowed):

```text
test_authority_supersession_resolution
test_external_authority_unknown_fail_closed
test_baseline_hash_binding
test_protected_legacy_bytes
test_canonical_json_and_signature_vectors
test_cas_ledger_crash_recovery
test_world_state_referential_closure
test_unknown_zero_absent_not_observed_semantics
test_temporal_and_transaction_interval_conflicts
test_entity_lifecycle_atomicity
test_lineage_and_inheritance_balance
test_office_succession_actor_rebinding
test_political_transition_cross_facet_consistency
test_actor_memory_affects_decision
test_actor_truth_access_denied
test_federate_read_projection
test_federate_write_ownership
test_scheduler_topological_invariance
test_feedback_nonconvergence_rollback
test_process_survives_checkpoint
test_conservation_and_residual_accounts
test_resolution_evidence_ceiling
test_resolution_hysteresis
test_resolution_roundtrip_and_loss_ledger
test_global_boundary_no_silent_zero
test_global_domain_coverage_manifest
test_branch_identity_and_lane_isolation
test_rng_address_stability_under_roster_change
test_actual_rerun_nonreplacement
test_proposal_gateway_kind_isolation
test_source_observation_evidence_chain
test_multiclock_nonconflation
test_perception_information_cutoff
test_ehs_agent_provenance_complete
test_ehs_permissions_default_deny
test_ehs_cannot_gate_simulation
test_claim_evidence_content_binding
test_structural_reviewer_independence
test_revision_dependency_invalidation
test_claim_downgrade_and_abstention
test_harm_responsibility_uncertainty
test_harm_aggregation_preserves_affected_population
test_canon_exact_binding_no_month_inference
test_controller_source_drift_detected
test_europe1890_migration_path_preservation
test_legacy_projection_equivalence
test_legacy_replay_regression
test_long_horizon_entity_ecology_10y_50y_100y
test_schema_migration_forward_and_rollback
test_control_api_idempotency_and_stale_revision
test_gui_lane_and_authority_safety
```

Negative fixtures are mandatory. Tests MUST demonstrate rejection of invalid signatures, missing evidence spans, stale revisions, truth leakage, silent external zeros, fabricated promotion history, unallocated succession state, order-dependent federates, reviewer self-review, unqualified successor claims, and month-only Canon inference.

## 23. Round-2 completion and acceptance

Round 2 is complete only when all of the following are true in the isolated repository:

1. all schemas above exist, validate positive/negative fixtures, and are hash/version bound;
2. immutable identity, authority, trust, persistence, status, and separate-clock reducers are implemented;
3. V3 world state, entity ecology, political facets, lifecycle, lineage, agency, memory, causal processes, and observation boundary are functional—not stubs;
4. dependency scheduler, read/write isolation, transactions, feedback, checkpoints, replay, RNG, branches, and failure atomicity pass tests;
5. global coverage mechanisms exist for every named domain, with explicit low-resolution/boundary representations and no silent zero;
6. dynamic multi-resolution performs governed promotion/demotion with evidence ceilings, hysteresis, latent backing, conservation, and loss accounting;
7. the HWS 3.5 adapter and exact Europe-1890 migration candidate preserve every legacy input path or explicitly account for it, while protected bytes and archived replay remain unchanged;
8. EHS V3 completes research question, evidence, claim, hypothesis, explanation, counterfactual, agent provenance, independent review, synthesis, revision, citation, and product workflows;
9. claim-level, uncertainty, qualification, publication, Canon, permissions, and harm policies are enforced by executable rules;
10. the Control service and full Control Center implement the separate GUI specification, including lane-safe commands and degraded/error states;
11. unit, contract, integration, migration, deterministic/replay, security, architecture-conformance, long-horizon, GUI, and end-to-end suites pass from a clean build;
12. an end-to-end development execution demonstrates baseline resolution -> world execution -> source/observation -> EHS research/review/product without giving EHS a simulation veto or truth-store bypass;
13. build/SBOM/provenance, test reports, migration reconciliation, limitations, failure envelope, and candidate qualification evidence are immutable and hash-indexed;
14. no authoritative HWS/EHS/Canon/Governance/official-run/evidence input has changed;
15. no result is represented as officially qualified, Actual, Canon, or published without the corresponding separately authorized record.

“Demo,” “prototype,” “MVP,” placeholder GUI, architecture stub, or partially wired service does not meet this definition. Unassigned production governance roles and activation authority are fail-closed operational gates; they do not justify omitting implementation.

## 24. Conformance matrix

| Architecture record | Primary executable conformance surface |
|---|---|
| META-ARCH-001 | integrated baseline, trust/authority graph, immutable version/status/supersession |
| DEC-ARCH-001 | research charter/question and scope/claim contracts |
| DEC-ARCH-002 | Foundational Canon anchor, frontier migration, lane isolation and no leakage |
| DEC-ARCH-003 | typed world state, entities, processes, institutions, observation and uncertainty |
| DEC-ARCH-004 | domain coverage manifests, adapters, reciprocity/residual and closure debt |
| DEC-ARCH-005 | resolution vector, evidence ceiling/floor, hysteresis, latent state and loss ledger |
| DEC-ARCH-006 | agency episodes, representations, beliefs, memory, repertoire and adaptation |
| DEC-ARCH-007 | lifecycle state machine, lineage, allocation, continuity and referential closure |
| DEC-ARCH-008 | separated polity/state/government/regime/sovereignty/territory/recognition facets |
| DEC-ARCH-009 | population/community, identity/language, residence, migration and contested category contracts |
| DEC-ARCH-010 | events/processes/structures, multirate scheduler, partial order, projections, commits and feedback |
| DEC-ARCH-011 | typed uncertainty, realization and governed branch/intervention identity |
| DEC-ARCH-012 | truth/knowledge/trace/source/observation/evidence/Canon/EHS/product separation and clocks |
| DEC-ARCH-013 | full governed EHS chain, agent provenance, permissions and structural independent review |
| DEC-ARCH-014 | time-valid versioned vocabularies, perspectives and contested semantic mappings |
| DEC-ARCH-015 | immutable persistence, migration, long-horizon tests, loss/staleness and rollback |
| DEC-ARCH-016 | accountable harm records, affected populations, attribution uncertainty, source silence and safeguards |
| DEC-ARCH-017 | exact, non-transitive qualification profiles and claim limitations |

## 25. Final disposition

No genuine architecture authority choice prevents implementation of this specification. Production/official activation remains fail-closed until named authorities, permissions, migration admission, and applicable qualification decisions exist.

`READY_FOR_ROUND2_COMPLETE_IMPLEMENTATION`

**NO SUBSTANTIVE IMPLEMENTATION, STATE MIGRATION, SIMULATION, CANON CHANGE, OR QUALIFICATION WAS PERFORMED IN ROUND 1.**
