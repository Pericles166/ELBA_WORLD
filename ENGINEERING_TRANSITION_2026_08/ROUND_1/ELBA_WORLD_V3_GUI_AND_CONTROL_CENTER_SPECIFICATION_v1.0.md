# ELBA WORLD V3 GUI and Control Center Specification

**Document:** ELBA_WORLD_V3_GUI_AND_CONTROL_CENTER_SPECIFICATION_v1.0.md  
**Version:** 1.0  
**Date:** 2026-08-25 (Asia/Shanghai)  
**Round:** Codex Round 1 of 2  
**Artifact type:** Implementation-grade successor GUI and control-plane specification  
**Implementation status:** Specification only; no application code, runtime mutation, simulation, official run, Canon action, migration, qualification or requalification performed  
**Readiness target:** READY_FOR_ROUND2_COMPLETE_IMPLEMENTATION

## 0. Control basis, scope and normative language

### 0.1 Controlling architecture

This specification is subordinate to:

| Artifact | Verified SHA-256 | Use |
|---|---|---|
| ARCH_REVIEW_2026_08/RESOLUTION/ELBA_WORLD_ARCHITECTURE_DECISION_RESOLUTION_v1.0.md | c5a312122e40cd3fbddd20dd39b77b810bb2df91aca5a6b9c08bd81df311e718 | Controlling conceptual and governance architecture |
| ARCH_REVIEW_2026_08/RESOLUTION/ELBA_WORLD_ARCHITECTURE_BASELINE_STATUS_v1.0.md | 75481038b272e7c8ecc5a432c68b70446770b85c095ba47f16e65b84059cac93 | Resolution-time baseline status |
| ENGINEERING_TRANSITION_2026_08/ROUND_1/ELBA_WORLD_ENGINEERING_BASELINE_AND_ARCHITECTURE_GAP_MAP_v1.0.md | Round-1 sibling artifact | Reconciled current engineering evidence and gap identifiers |

The approved architecture establishes an integrated but independently versioned system, distinct Actual, Canon and EHS lanes, global causal presence, dynamic multi-resolution, dynamic historical entity ecology, governed AI/EHS, structural reviewer independence, accountable harm representation and non-transitive qualification.

This document supplies downstream engineering requirements. It does not:

- amend META-ARCH-001 or DEC-ARCH-001 through DEC-ARCH-017;
- assign an operational office that the Resolution leaves unassigned;
- grant execution, Canon, qualification, research-admission or publication authority;
- declare the current world globally sufficient or historically qualified;
- modify or replace any existing Actual, Canon, HWS, EHS, Governance or Control Center artifact; or
- authorize deployment of the specified successor.

### 0.2 Normative terms

MUST, MUST NOT, SHALL, SHALL NOT, SHOULD and MAY are normative. “Display” never means “authorize.” “Validate” never means “commit.” “Qualified” applies only to the exact subject, profile, scope, evidence and validity interval identified by a qualification record.

### 0.3 Implementation boundary

The only Round-2 implementation targets for this specification are inside the isolated repository:

| Concern | Required root |
|---|---|
| Windows GUI | src/dotnet/ElbaWorld.ControlCenter/ |
| GUI-facing query and command control plane | src/python/elba_control/ |
| Shared versioned schemas and fixtures | contracts/v3/ |
| EHS implementation consumed by the GUI | src/python/elba_ehs/ |

The live source tree HWS/apps/HWSControlCenter/src/v1.2.0/ is a protected read-only compatibility input. Round 2 MUST NOT implement this specification in that tree. Production HWS, EHS, Canon, Governance, official runs and current/previous executables remain protected.

The successor GUI SHALL be a .NET 10 Windows WPF application using MVVM, consistent with the current Windows operator environment but with a new assembly identity ElbaWorld.ControlCenter. The control plane SHALL be a separately testable Python package. Shared contracts SHALL be the language-neutral source of truth; generated C# models are outputs, not manually divergent definitions.

## 1. Current evidence and mandatory defect closures

### 1.1 Reconciled present state

The successor MUST be capable of presenting the following simultaneously without reducing them to one “current month”:

| Lane | Current local evidence the initial compatibility adapter must represent |
|---|---|
| Foundational Canon | 1814–1890 frozen |
| Actual execution frontier | 1891-08-31T24:00:00; non-Canon |
| Local Canon frontier | 1891-02-28T24:00:00 |
| EHS epistemic/research frontier | February context; EHRP H1 pilot |
| Tranche state | TERMINAL_PASS; 6/6 children; canon_granted=false; stopped for Main Governance review |
| Current Control Center runtime | v1.2.0 executable |
| Controller qualification lane | Stored hwsctl 1.1.0 qualification exists, while current loaded controller bytes differ from the exact qualified subject |

These are compatibility fixtures, not constants in application code.

### 1.2 Confirmed defect CC-DEFECT-001: EHS gating simulation

Current Control Center v1.2.0 makes active EHS and Source Ecology status a prerequisite for its official-run command. The backend `HWS/tools/tranchectl/tranchectl.py:287-291` also rejects admission unless the exact active EHS and Source Ecology hashes match, consistent with the historical parent-tranche authority but inconsistent with the approved successor separation. Simulation progression is independent of EHS, AI and Canon approval; Round 2 must replace both client and backend coupling while preserving the completed legacy authority chain as evidence.

Mandatory closure:

1. HWS execution admission SHALL be evaluated only by the authorized HWS execution gateway against execution-specific authority, exact runtime identity, input checkpoint, branch/lane, qualification policy and technical/integrity preconditions.
2. EHS health, EHS activation, Source Ecology status, EHRP status, research backlog and publication state MUST NOT appear in the HWS admission predicate.
3. EHS failure MAY create an informational or historiography-degraded state. It MUST NOT disable an otherwise valid HWS validation or run command.
4. No EHS service or EHS Agent capability SHALL be able to invoke hwsctl, tranchectl, mutate Actual, reroll, create an execution branch, stop progression or grant Canon.
5. The GUI SHALL display the backend admission decision and its exact reasons; it SHALL NOT reproduce a second, broader client-side gate.

### 1.3 Confirmed defect CC-DEFECT-002: month-only Canon inference

Current Control Center v1.2.0 derives Canon labels from filenames/months and treats a run as canonical when its target month is less than or equal to the configured Canon month. A date boundary is not proof that a specific run, checkpoint or branch was admitted.

Mandatory closure:

1. A run, checkpoint or product SHALL be shown as Canon only when an authenticated CanonAdmissionRecord binds the exact Canon decision, branch, realization, run, input checkpoint, output checkpoint and content hashes.
2. Month comparison, filename pattern, directory location, prose label, configured boundary or “earlier than Canon” SHALL NOT create Canon status.
3. If a Canon frontier is known but an item has no exact binding, the item SHALL be shown as UNBOUND_TO_CANON, not inferred Canon.
4. Two runs for the same month SHALL remain distinguishable. Admission of one SHALL NOT mark the other Canon.
5. Any mismatch SHALL yield CANON_BINDING_INVALID and disable Canon-dependent commit actions while preserving read access and evidence.

### 1.4 Confirmed trust defect CC-DEFECT-003: CanonDelivery trust-root mutation

Current Canon delivery code can install governance members and patch configuration paths/hashes that route authority, qualification, latch or run trust roots, without an authenticated issuer/Canon grant. Code capability is confirmed; no incident is asserted.

Mandatory closure:

1. Canon delivery SHALL use a signed, manifest-bound envelope and an immutable bootstrap trust store outside package-controlled paths.
2. A Canon package SHALL NOT change or redirect any trust root, signer registry, authority registry, qualification root, controller identity, runtime identity, latch root, run root, execution policy or command executable.
3. Canon payload keys SHALL be governed by a strict positive allow-list. Unknown keys SHALL fail closed.
4. Validation SHALL occur in a staging area; commit SHALL be atomic; failure SHALL leave all protected roots unchanged.
5. Trust-root rotation SHALL require its own separately typed and authorized trust-root update process. It SHALL never be accepted as a Canon package side effect.
6. The GUI SHALL show signer, authority chain, manifest root, exact proposed writes and prohibited-write findings before commit.

## 2. System responsibility and trust zones

### 2.1 Control Center responsibility

The Control Center is an operator, research and governance console. It:

- reads typed, versioned projections of HWS, world, EHS, Canon and governance state;
- displays identity, provenance, authority, qualification and staleness beside every material status;
- collects user intent and submits signed/authorized command envelopes to the appropriate gateway;
- verifies and displays command receipts;
- exposes world, entity, causal, branch, observation, claim, review and product navigation;
- keeps presentation state and local preferences; and
- never becomes an authority source by rendering a badge or enabling a button.

The Control Center MUST NOT directly edit domain JSON, checkpoints, runs, Canon, EHS stores, governance registries or qualification records.

### 2.2 Trust-zone model

~~~
[WPF presentation process]
  read/write: GUI local settings, cache and logs only
  explicit write: user-selected export destination only
          |
          | authenticated local framed protocol
          v
[elba_control child process]
  query adapters: read protected project roots
  command gateways: narrow typed capabilities
          |
          +--> V3 execution gateway --> successor world runtime
          +--> Canon delivery gateway --> Canon staging/commit boundary
          +--> EHS gateway --> append-only EHS store
          +--> Governance package gateway --> whitelisted governance records
          +--> Proposal gateway --> three append-only proposal partitions only
~~~

The WPF process SHALL start one pinned elba_control child process and communicate through a length-prefixed UTF-8 JSON protocol over standard input/output. It SHALL open no listening network port. Standard error is diagnostics only and SHALL never carry a successful domain result.

`contracts/v3/protocol/route-catalog.json` SHALL enumerate every query operation in Section 12.1 and every command type in Section 13.3. Query operations map deterministically to `GET /api/v3/query/{service-id}/{operation-id}` and commands to `POST /api/v3/commands/{command-type}`; the Final Engineering Specification's stable convenience aliases resolve to the same handlers. Route selection and `command_type` are routing data only and never replace requested-action authorization, exact-subject admission, idempotency, receipts, or write-boundary enforcement.

The child process launch SHALL:

- use an explicitly configured and hash-attested Python interpreter;
- use an explicit module root within the isolated installed product;
- clear ambient PYTHONPATH and apply an environment allow-list;
- set a non-production working directory;
- verify module-origin and release-manifest hashes before enabling commands; and
- expose its own runtime, source-tree and contract-set identities in the handshake.

### 2.3 Non-negotiable invariants

| ID | Invariant |
|---|---|
| CC-INV-001 | No single current_month or equivalent aggregate field exists. |
| CC-INV-002 | Actual, Canon, EHS/research, tranche, component and transaction clocks are separately typed and displayed. |
| CC-INV-003 | GUI state never grants authority. |
| CC-INV-004 | HWS execution admission has no EHS dependency. |
| CC-INV-005 | EHS has no HWS, Actual, Canon or progression-write capability. |
| CC-INV-006 | Canon status requires exact authenticated object binding, never a date or filename inference. |
| CC-INV-007 | All mutable domain commands use default-deny authorization and expected-revision preconditions. |
| CC-INV-008 | Validation and dry-run paths produce zero domain writes. |
| CC-INV-009 | Trust roots cannot be modified by content-delivery packages. |
| CC-INV-010 | Component source, runtime, manifest, authority and qualification identities remain separate. |
| CC-INV-011 | Qualification is non-transitive and profile-specific. |
| CC-INV-012 | Unknown, stale, partial, restricted and failed are not rendered as PASS. |
| CC-INV-013 | Every displayed claim resolves to a content-bound revision or is visibly unresolved. |
| CC-INV-014 | Material review uses an immutable submission and structurally independent reviewer assignment. |
| CC-INV-015 | An EHS Agent does not gain publication, Canon or execution authority through capability. |
| CC-INV-016 | Harm-bearing objects retain accountable-owner and review state without gamified scoring. |
| CC-INV-017 | Protected production artifacts are read-only to the presentation process. |
| CC-INV-018 | Every committed command emits an append-only, content-bound audit receipt. |
| CC-INV-019 | Deep links include immutable IDs and optional revisions; labels and paths are not identity. |
| CC-INV-020 | An unassigned governance profile fails the affected governed action closed without preventing implementation or unrelated read access. |

## 3. Shared identity, state and protocol contracts

All contracts SHALL be JSON Schema 2020-12 documents under contracts/v3/. Each schema SHALL have a stable $id, semantic version, additionalProperties false unless explicitly extensible, canonical serialization rules and positive/negative fixtures. JSON integers SHALL not encode timestamps. System/recording instants SHALL be RFC 3339 with explicit offset; historical world-valid boundaries SHALL use the project `HistoricalInstant` contract rather than host `DateTime` or RFC-3339-only inference.

### 3.1 TypedRef and resolved-reference presentation

`TypedRef` from the Final Engineering Specification is the only valid cross-object wire reference:

| Field | Type | Requirement |
|---|---|---|
| ref_type | object, artifact, blob, state-path or time-span | Required discriminator |
| object_id | string/null | Required for object references; conditional for other types |
| revision_id | string/null | Required for versioned objects/artifacts; conditional for immutable blobs/spans |
| sha256 | lowercase 64-hex string | Required content identity |
| schema_sha256 | lowercase 64-hex string/null | Required for schema-governed objects; null only where the referenced type has no schema |
| artifact_path_hint | string/null | Non-authoritative display/provenance hint only |
| valid_time | HistoricalInterval/null | Optional referenced historical interval |
| selector | JSON Pointer or governed span selector/null | Optional exact sub-object/span selector |

Conditional rules in `contracts/v3/identity/typed-ref.schema.json` enforce the required fields for each `ref_type`. `ResolvedReferenceView` is a query-only presentation object that may add media type, issuing component ref, branch/realization projection and rendered span locator; those values are resolved from the referenced immutable envelope and do not change reference identity. A reference is `RESOLVED` only when its conditional identity, revision, digest, schema and enclosing branch/realization constraints all match. A path alone is never a `TypedRef`.

### 3.2 ComponentIdentity

ComponentIdentity SHALL contain:

- subject_id and component_kind;
- declared_version;
- source_tree_hash;
- runtime_hash;
- manifest_ref;
- build_provenance_ref;
- authority_refs[];
- qualification_refs[];
- supersedes_refs[] and superseded_by_refs[];
- loaded_module_origins[];
- protocol_versions[];
- current_state: VERIFIED, DRIFTED, UNQUALIFIED, STALE, UNKNOWN or UNAVAILABLE;
- observed_at and evidence_refs[].

The UI SHALL never collapse a qualified predecessor and a byte-different live successor into one “qualified” component line.

### 3.3 MultiClockSet

MultiClockSet SHALL first contain the approved, non-conflatable provenance clocks:

| Normative field | Meaning |
|---|---|
| occurrence_time | World/event/process valid time |
| actor_knowledge_time | Time by which the named actor knew or believed the information |
| record_creation_revision_time | Production and immutable revision time of the record/source |
| archive_access_time | Archive admission/discovery/access time |
| ehs_acquisition_time | Time the named EHS activity acquired the input |
| interpretation_review_time | Analysis, interpretation, submission and review time |
| publication_time | Publication/release time of the exact product |
| system_transaction_supersession_time | Store transaction and authority/status supersession time |

It SHALL additionally contain distinct optional lane/frontier clocks for operator status:

| Field | Meaning |
|---|---|
| architecture_decision_time | Effective time of the controlling architecture decision |
| foundational_canon_boundary | Frozen historical boundary |
| actual_frontier | Latest realized Actual state boundary |
| canon_frontier | Latest locally admitted Canon boundary |
| ehs_knowledge_cutoff | Latest world/evidence cutoff available to the named EHS research object |
| ehs_research_transaction_time | When EHS material was produced/admitted/revised |
| tranche_state_time | Transaction time of the current tranche state |
| component_observed_time | When component state was inspected |
| assertion_valid_time | Time interval for a status assertion |
| assertion_transaction_time | Time an assertion entered the governed store |

Every clock has value, precision, calendar, source_ref, authority_ref where applicable and confidence/status. Source production, observation, Canon decision, qualification and UI refresh timestamps map to explicit fields and never replace a normative clock. Missing clocks remain null with a reason code. No reducer may fill one clock from another.

### 3.4 ProjectStatusSnapshot

ProjectStatusSnapshot SHALL contain:

- snapshot_id and snapshot_sha256;
- schema_version and reducer_version;
- component_identities[];
- clocks: MultiClockSet;
- architecture_status with exact resolution/baseline refs and effective transaction time;
- active_branch_ref and active_realization_ref;
- foundational_status;
- actual_status;
- canon_status;
- ehs_status;
- tranche_status;
- qualification_statuses_by_profile, each bound to its exact subject/profile/evidence/validity rather than one aggregate PASS;
- publication_statuses, each bound to an exact Product revision, audience, decision and authority;
- displayed_control_state containing GUI identity, control-plane identity, rendered snapshot ID/as-of, connectivity and degradation state;
- authorities[];
- authority_resolution_results[], including exact subject/action/scope, resolver status, locally inspected evidence refs and any external-reconciliation requirement;
- qualifications[];
- stale_declarations[];
- integrity_findings[];
- partial_sections[];
- restricted_sections[];
- source_refs[];
- as_of and expires_at;
- snapshot_token for consistent follow-on queries.

The status reducer SHALL rank declarations by subject, scope, valid time, transaction time, authority, supersession and exact content binding. “Newest file” is not a rule. Incomparable declarations SHALL both be returned with CONFLICT_UNRESOLVED.

### 3.5 Local control protocol

Protocol handshake:

~~~
ClientHello {
  protocol: "elba-control/3.0",
  gui_identity: ComponentIdentity,
  supported_contracts: [{schema_id, versions}],
  locale,
  accessibility_preferences
}

ServerHello {
  protocol: "elba-control/3.0",
  control_identity: ComponentIdentity,
  selected_contracts: [{schema_id, version}],
  project_root_identity,
  capabilities: [string],
  write_boundaries: [WriteBoundary],
  handshake_receipt_ref
}
~~~

Frames SHALL be: four-byte unsigned big-endian payload length followed by one UTF-8 JSON object. The maximum frame size is 16 MiB. Larger artifacts SHALL be referenced by `TypedRef` and streamed through an explicit export operation. A malformed, oversized or version-incompatible frame terminates the session without a domain write.

Every request has request_id, correlation_id, method, contract_version, snapshot_token, principal_context_ref, deadline and payload. Every response echoes IDs and contains either result or one ErrorDescriptor. Queries support cancellation, cursor pagination and stable ordering. Commands are never retried automatically.

## 4. Authority, roles and permissions

### 4.1 Principal and capability grants

PrincipalIdentity SHALL bind principal_id, identity_provider, credential_key_id, authentication_time, assurance_level and active session_id. Role names are descriptive; permission derives only from signed CapabilityGrant records.

CapabilityGrant SHALL include:

- grant_id and revision;
- issuer and signed authority chain;
- principal or service subject;
- capability name;
- component, lane, object-type, branch, horizon and path scope;
- allowed input/output schema IDs;
- allowed actions;
- not_before, not_after and revocation_ref;
- delegation_allowed and maximum_delegation_depth;
- separation/conflict constraints;
- qualification prerequisites, if scope-correct;
- nonce and signature.

Capabilities are non-transitive. Possessing evidence.admit does not grant claim.publish. Possessing review.submit does not grant adjudication. EHS Agent capability does not grant any HWS or Canon action.

### 4.2 Required role profiles

| Role profile | Permitted capability families | Explicit exclusions |
|---|---|---|
| Viewer / Observer | Read non-restricted status, world projections and products; export permitted public/read scope | No domain write |
| Operator | Validate authorized run/tranche packages; request HWS execution; export review bundle | No Canon, qualification, evidence admission, reroll or branch creation by implication |
| Researcher | Create/revise research charters, hypotheses, draft claims and synthesis submissions | No evidence admission, independent review, publication or Actual write by implication |
| Evidence Admitter | Validate and admit evidence under exact charter/scope | No claim publication or self-approval |
| EHS Agent | Execute named EHS research/reasoning/drafting activity with declared inputs/tools/model | No HWS execution, Actual/Canon mutation, reviewer-independence claim or publication authority |
| Independent Reviewer | Receive sealed immutable submission; submit bounded findings and dissent | No modification of submission; no self-review; no decision authority by implication |
| Adjudicator | Resolve review findings within assigned claim/profile scope | No silent submission rewrite; no publication authority by implication |
| Publication Authority | Approve/release an exact product revision for an exact audience/use | No Canon or Actual authority |
| Qualification Assessor | Produce assessment evidence for an exact subject/profile | No qualification decision by implication |
| Qualification Authority | Issue/suspend/revoke exact qualification records | No subject implementation control by implication |
| Canon Authority | Issue exact Canon admission decision under assigned scope | No run execution or trust-root mutation by implication |
| Governance Administrator | Ingest separately authorized, whitelisted governance records | No authority self-creation or trust-root rotation unless separately granted |
| Harm Accountable Owner | Own assigned harm-representation policy/review decisions | No general publication/Canon authority by implication |

Where the Resolution leaves an office or profile unassigned, the registry SHALL expose UNASSIGNED_PROFILE. Affected commit commands SHALL fail with the corresponding stable error. Read/query functions and unrelated capabilities remain available.

### 4.3 Structural reviewer independence

ReviewAssignment SHALL be accepted only if an IndependenceEvaluation produces PASS against the applicable named assurance profile. At minimum it SHALL evaluate:

- submitter, authoring Agent and reviewer principal separation;
- organizational/provider/model separation required by the profile;
- credential and process separation;
- evidence/context overlap declared as exact refs;
- tool and retrieval-index overlap;
- prior participation or adjudication conflict;
- financial/role/conflict disclosures;
- reviewer permission validity; and
- immutable submission sealing before reviewer access;
- absence of shared mutable conversation, hidden scratch state or mutable working memory between submitter and reviewer; and
- reviewer access restricted to the frozen submission packet plus separately content-bound supplemental evidence whose access and addition are logged.

A different prompt, persona, role label, temperature, chain-of-thought instruction or self-reflection step SHALL NOT satisfy independence. Shared provider/model/context MAY be reported but can satisfy a profile only when that profile explicitly permits it. No UI override may turn FAIL or UNASSIGNED_PROFILE into PASS.

### 4.4 Permission-decision presentation

AuthorizationDecision SHALL include decision_id, action, principal, target, ALLOW/DENY/INDETERMINATE, evaluated grants, missing grants, conflicts, expiry, revocation, prerequisite findings and receipt_ref.

Every mutating button SHALL derive its enabled state from the current backend AuthorizationDecision plus snapshot freshness. Tooltip and accessible description SHALL state the first denial reason and link to the full decision. The UI SHALL re-evaluate immediately before command submission; client enablement is not admission.

AuthorityResolutionResult SHALL preserve the resolver status exactly as EFFECTIVE, INACTIVE, SUPERSEDED, REVOKED, CONFLICT, INCOMPLETE or EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED. The last status means the local workspace is insufficient to reconcile the possible external authority; it is not evidence that such authority does not exist. A privileged action remains fail-closed until reconciliation, while read-only presentation says “external authority reconciliation required” and identifies the locally inspected evidence boundary.

The GUI SHALL keep these three statements distinct:

| State/reason | Exact meaning | Prohibited inference |
|---|---|---|
| EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED | Local evidence cannot establish the complete external authority state | “External authority does not exist” |
| NO_EFFECTIVE_LOCAL_AUTHORITY | No effective authority was resolved inside the named local evidence set and as-of boundary | “No authority exists anywhere” |
| NOT_AUTHORIZED_IN_CURRENT_ROUND | The present instruction/session does not authorize this action | “The project has never authorized this action” or “external authority is absent” |

Neither a disabled button nor AUTHORITY_MISSING text may replace these statuses. The detail view SHALL show resolver version, subject/action/scope, as-of time, inspected source refs, unresolved external boundary and safe next authority/reconciliation step.

## 5. Signed authority and package ingestion

### 5.1 SignedEnvelope

All authority-bearing packages SHALL use SignedEnvelope:

- envelope_id, envelope_type and schema_version;
- project_subject_id and audience;
- issuer_principal_id and issuer_key_id;
- signature_algorithm;
- issued_at, not_before and not_after;
- nonce;
- subject_refs[];
- scope: lanes, branches, horizons, actions and output constraints;
- authority_chain_refs[];
- manifest_ref and manifest_root_sha256;
- expected_current_refs[];
- payload_refs[];
- supersedes_refs[];
- signature.

The required initial signature profile is exactly `ED25519/JCS-SHA256/v1` from the Final Engineering Specification. The unsigned envelope is canonicalized with RFC 8785; the signed message is the ASCII context `ELBA-WORLD-AUTHORITY-v1`, one NUL byte, and the raw 32-byte SHA-256 digest of those canonical bytes. Direct signing of the JSON bytes, a hexadecimal digest string or a context-free digest is incompatible and MUST fail. `contracts/v3/authority/signature-test-vectors.json` supplies cross-language positive and negative vectors. Algorithm/profile selection remains explicit for governed future agility; unknown or deprecated profiles fail closed.

### 5.2 Trust store

The bootstrap trust store SHALL:

- be installed with the signed product outside any Canon, run, EHS or imported-package root;
- be read-only to the GUI and ordinary package gateways;
- contain root key IDs, allowed envelope types, algorithm policy and rotation authority;
- expose its digest and source in ComponentIdentity;
- support revocation and rotation only through a separately typed TrustRootUpdateEnvelope;
- never resolve a trust path from an imported package’s config patch; and
- fail commands closed if integrity or signer status is indeterminate.

### 5.3 Ingestion state machine

Every package gateway SHALL use:

1. RECEIVED: copy bytes to a bounded staging root; no extraction into protected paths.
2. STRUCTURE_VALIDATED: reject traversal, links, alternate streams, duplicate normalized names, reserved names, oversized members and undeclared members.
3. HASH_VALIDATED: verify package hash, member hashes and manifest root.
4. SIGNATURE_VALIDATED: verify canonical envelope signature and signer trust.
5. AUTHORITY_VALIDATED: verify chain, scope, time, revocation, delegation and exact target.
6. STATE_BOUND: verify expected current branch, frontier, checkpoint, revision and component identities.
7. WRITE_PLAN_READY: enumerate exact destination, operation, previous ref and proposed ref.
8. DRY_RUN_RECEIPTED: emit a no-write validation receipt.
9. CONFIRMED: obtain fresh operator confirmation for the exact write-plan hash.
10. COMMITTED: apply atomically through the owning gateway and emit a commit receipt.

Any failure transitions to REJECTED with zero domain writes. Automatic retry is forbidden. A changed file, state snapshot or authority record invalidates prior confirmation.

### 5.4 Canon package positive allow-list

A Canon delivery package MAY propose only:

- an authenticated CanonAdmissionRecord;
- exact Canon historical content members named by its manifest;
- exact approved product members named by its manifest;
- a Canon content index/pointer whose before and after hashes are declared; and
- a boundary advancement exactly derived from admitted records.

It SHALL NOT include or patch:

- bootstrap trust store or signer registry;
- authority or delegation roots;
- qualification registry or qualification status;
- HWS controller, executable, Python environment, module path or config;
- hwsctl/tranchectl policy;
- run, latch, checkpoint or Actual directories;
- EHS activation or evidence stores;
- GUI executable/updater; or
- arbitrary paths/hashes maps.

Presence of a prohibited member or key produces TRUST_ROOT_MUTATION_PROHIBITED or PACKAGE_MEMBER_NOT_ALLOWED and rejects the whole transaction.

## 6. Exact Canon decision, run, checkpoint and branch binding

### 6.1 CanonAdmissionRecord

CanonAdmissionRecord SHALL contain:

| Field | Requirement |
|---|---|
| admission_id, revision_id, sha256 | Immutable record identity |
| decision_ref | Exact signed Canon decision |
| authority_envelope_ref | Exact verified authority |
| branch_ref | Exact branch identity and hash |
| realization_ref | Exact realization identity and hash |
| run_ref | Exact run/job identity and manifest hash |
| input_checkpoint_ref | Exact checkpoint consumed |
| output_checkpoint_ref | Exact checkpoint admitted |
| state_hash_before, state_hash_after | Exact realized state hashes |
| event_ledger_ref | Exact event content |
| contribution_ledger_ref | Exact contribution content where applicable |
| period_start, period_end | Historical extent, not identity |
| canon_boundary_before, canon_boundary_after | Boundary transition |
| product_refs[] | Exact admitted products, if any |
| exclusions[] | Explicitly non-admitted siblings/alternates |
| branch_status | ACTUAL_ONLY, ADMITTED_CANON or SUPERSEDED |
| issued_at, effective_at | Transaction/effective time |
| supersedes_refs[] | Explicit lineage |
| signature_verification_ref | Verification result |

### 6.2 Canon display predicate

An item X is CANON_VERIFIED only if:

1. a valid, non-revoked CanonAdmissionRecord exists;
2. its decision and authority signatures verify;
3. X’s `TypedRef` exactly equals the corresponding record ref;
4. branch_id and realization_id match;
5. run manifest, input/output checkpoint and state hashes match;
6. the record is effective and not superseded for that exact scope; and
7. no dependency is broken or dirty.

All predicates are conjunctive. period_end <= canon_frontier is never sufficient.

### 6.3 Required UI states

| State | Meaning | Display treatment |
|---|---|---|
| CANON_VERIFIED | Exact binding verified | Green status plus decision, signer and record links |
| NON_CANON_ACTUAL | Valid Actual output, no Canon admission | Neutral Actual lane, explicit “not Canon” |
| UNBOUND_TO_CANON | Canon frontier exists but exact item binding is absent | Amber unknown binding; never inferred |
| CANON_SCOPE_PARTIAL | Some product/components admitted, current item outside scope | Scope detail required |
| CANON_BINDING_INVALID | Record exists but exact identity/hash/branch check fails | Red integrity state; affected commits disabled |
| CANON_SUPERSEDED | Exact prior admission superseded | Historical badge and successor link |
| CANON_UNKNOWN | Required authority/evidence unavailable | Gray unknown; never PASS |

## 7. HWS and EHS independence

### 7.1 HWS admission contract

HwsExecutionAdmissionRequest SHALL contain only:

- exact runtime/controller/component identities;
- exact execution authority envelope;
- branch/realization/run/tranche identity;
- input checkpoint and expected frontier;
- requested bounded horizon;
- execution-profile qualification refs required by policy;
- package and manifest refs;
- integrity and environment attestation;
- principal and nonce.

It MUST NOT contain EHS activation, Source Ecology activation, EHRP status, research completion, claim status, Canon approval or publication state as a prerequisite.

HwsExecutionAdmissionDecision SHALL identify every rule, input and result. The WPF layer MAY show EHS status beside HWS status but SHALL not combine them into one Ready flag.

### 7.2 EHS capability boundary

IEhsCommandGateway SHALL expose only EHS object creation/revision, evidence admission, Agent job submission, review, adjudication and product workflow commands for which authority exists. Its process identity SHALL have no filesystem or process capability for:

- HWS official execution roots;
- hwsctl or tranchectl launch;
- Actual checkpoints or runs;
- Canon stores or Canon delivery;
- branch execution admission; or
- governance trust roots.

EHS analysis-derived intervention is represented only by a separately governed `ProposalEnvelope` with `proposal_kind=BRANCH_INTERVENTION`. It is not an execution branch and cannot execute until a separate execution authority admits an independently constructed branch command.

### 7.3 Independent degradation

| Condition | HWS Operations | Historiography | UI |
|---|---|---|---|
| EHS unavailable | Remains governed by HWS admission; not disabled by EHS | UNAVAILABLE | Lane ribbon shows independent red/gray EHS state |
| HWS unavailable | No run command | EHS read/research over already admitted inputs may continue within authority | HWS lane degraded; EHS remains independently evaluated |
| Canon service unavailable | Actual execution unaffected | Canon-dependent publication/labeling unavailable | No inferred Canon |
| Governance registry unavailable | Writes requiring authority fail closed | Read cache may display STALE with as-of | No cached ALLOW reused past validity |

## 8. EHS-facing domain contracts

The GUI SHALL consume, display and submit the following objects. Full domain logic belongs to src/python/elba_ehs/; the GUI owns no EHS reasoning logic.

### 8.1 Core objects

| Object | Required identity and content |
|---|---|
| ResearchCharter | charter_id/revision/hash; question refs; lane; subject/scope; horizon; world/evidence cutoffs; uncertainty semantics; intended use; permitted language; authority; dependencies |
| ResearchQuestion | question_id/revision/hash; exact wording; charter/parent/decomposition refs; scope/horizon; vocabulary refs; evidence requirements; evaluation criteria; status; dependencies; provenance |
| ActivityPlan | immutable activity DAG; node inputs/outputs/tools/permissions/budget/retry/review policy; responsible principal; exact plan hash |
| AgentIdentity | agent_id/revision; provider; model; model-version/digest; system configuration hash; tool policy; retrieval index refs; owner; permissions; validity |
| AgentRun | run_id; AgentIdentity ref; exact input refs; prompt/instruction hashes; tool calls and outputs; randomness/config; start/end; resource policy; result refs; receipt |
| SourceFamily | production, survival, access, selection and silence model; covered actors/institutions/regions/periods |
| SourceInstance | immutable source identity; provenance/custody; content hash; production/survival/access clocks; restrictions; authenticity state |
| AccessEvent | exact observer/research identity and SourceInstance/SourceArtifact ref; access time/mechanism/authorization; completeness/redaction; custody and result hash |
| Observation | observer/Agent; source ref and span; extraction method; observed content hash; confidence/ambiguity; observation time; correction lineage |
| EvidenceAdmission | exact Observation refs; charter/scope; admit/reject/limited; reasons; evidence ceiling; admitting authority; signature |
| EvidenceItem | admitted observation/source ref with exact selector/span, transformation, relevance, reliability/limitations, applicable scope/time, uncertainty and custody |
| Citation | product span bound to exact EvidenceItem/source content hash, selector/locator, quote/paraphrase mode, transformation trail and rendering style |
| Hypothesis | exact revision; charter; proposition; alternatives; predictions; supporting/opposing refs; uncertainty; status |
| Claim | exact revision; claim type/level; subject; period; branch; knowledge cutoff; evidence refs; supporting/opposing/rival claims; uncertainty meaning; language ceiling; intended use; status |
| ClaimEvidenceLink | exact Claim and EvidenceItem/span refs; SUPPORTS/OPPOSES/CONTEXTUALIZES/LIMITS/MISSING_EXPECTED_EVIDENCE relation; inference method; strength basis; scope; author and uncertainty |
| ClaimDependency | from/to refs; relation type; materiality; stale policy; reverse index |
| CausalExplanation | cause/mechanism/context/mediators; temporal order; counter-evidence and rivals; trace/model refs; sensitivity, limitations and claim ceiling |
| CounterfactualComparison | factual/branch anchors; minimal intervention; comparability checks; model identities; contrasts; sensitivity; scope and claim restrictions |
| ProposalEnvelope | immutable ID/revision/predecessor; exact proposal kind; creator; base snapshot/revision/hash; target/input refs; valid time; rationale/uncertainty; one closed payload; payload hash; proposal-only permission and provenance |
| ResolutionChangeProposal | current profile/target refs; requested vector change; triggers; causal sufficiency, evidence ceiling, archive backing, conservation and loss assessment; no runtime-transition identity |
| EntityChangeProposal | exact entity/revision/vocabulary refs; proposed assertion/relation/lifecycle operations; valid time; lineage/allocation/conservation implications; no committed lifecycle identity |
| BranchInterventionProposal | exact parent branch/checkpoint; proposed fork time/non-Actual lane; changed facts/rules/interventions; scope, uncertainty, comparability and random-address refs; no branch/realization identity |
| ReviewSubmission | immutable sealed set of claim/product refs; submission hash; author/Agent refs; disclosure; requested profile |
| ReviewAssignment | sealed submission; reviewer identity; independence profile/evaluation; scope; deadline; authority |
| IndependenceAssessment | exact submitter/reviewer/agent/context/tool/conflict inputs; named profile; PASS/FAIL/UNRESOLVED; machine reasons; immutable assessment hash |
| ReviewReport | exact submission hash; claim-level findings; severity; rationale/evidence refs; dissent; reviewer signature; no rewritten submission |
| Adjudication | exact reports/submission; decisions by finding/claim; authority; required revisions; dissent preservation |
| Synthesis | exact accepted/contested claim and evidence revisions; method; unresolved disagreements; limitations; producing Agent/person; review status |
| Revision | immutable predecessor, changed fields/reason, author/Agent run, dependency impact and supersession refs |
| Product | exact content revision; claim refs; citations; audience; intended use; language tier; review/adjudication/publication status |
| RevisionImpact | changed ref; transitive dependencies; STALE/SUSPENDED/UNAFFECTED decisions; recomputation receipt |
| HarmProcess | affected persons/populations; coercive actors/institutions; action/process; contested responsibility; temporal effects; uncertainty and source silence |
| HarmRepresentation | exact HarmProcess refs; evidence limits; accountable owner; risk tier; review profile; audience safeguards; prohibited framing; status |

Plain path/string citations SHALL be imported only as UNRESOLVED_LEGACY_REF until resolved to `TypedRef`.

### 8.2 Revision and dependency semantics

All revisions are immutable. Editing creates a new revision with previous_revision_ref and change_reason. The dependency service SHALL maintain forward and reverse content-bound edges. When an input changes, disappears, is revoked or becomes restricted:

1. material dependents transition to STALE_PENDING_EVALUATION;
2. governed public/official products transition to SUSPENDED when their profile requires it;
3. unaffected dependents retain status only with a recorded materiality decision;
4. all transitions receive audit receipts; and
5. the GUI shows the transitive impact path before a replacement revision is committed.

### 8.3 Claims and uncertainty

Claim presentation SHALL always show:

- Actual, ensemble, counterfactual, benchmark, sensitivity, intervention or historiography lane;
- exact branch/realization where applicable;
- subject and historical horizon;
- world/evidence cutoff and transaction time;
- evidence ceiling and unresolved opposition;
- qualitative/interval/frequency/probability uncertainty type;
- permitted language and intended audience; and
- qualification, review and publication statuses as separate badges.

One Actual SHALL never be labeled “most probable” by default. Ensemble frequency SHALL not be labeled calibrated probability without an exact qualification/profile that permits that claim.

### 8.4 Harm presentation

Harm SHALL NOT be represented by leaderboards, rewards, points, entertainment achievements, optimization scores or context-free severity rankings. The UI SHALL foreground affected people, coercion, responsibility contestation, source silence, uncertainty and long effects. If accountable-owner or risk-profile assignment is missing, harm-bearing official/public actions fail with HARM_POLICY_UNASSIGNED; read access retains a visible governance gap.

## 9. Information architecture and navigation

### 9.1 Persistent shell

ShellWindow SHALL contain:

1. Title bar: product identity, environment label, project subject ID and signed-in principal.
2. LaneRibbon: Foundational Canon, Actual, Canon, EHS/Research and Tranche tiles, each with its own clock/status/source.
3. GovernanceStatusRail: Architecture status, qualification-by-profile, publication/product state and displayed Control Center/control-plane state; these are separately typed status projections and are never converted into historical lane clocks.
4. Left navigation grouped as HOME, WORLD, HISTORIOGRAPHY and CONTROL.
5. Breadcrumb and immutable-object address line.
6. Main content frame.
7. Global issue tray: integrity, stale, restricted, denied and background-job notices.
8. Footer: GUI/control-plane versions and hashes, snapshot as-of, branch/realization and connectivity.

No color alone communicates lane or status. Every badge includes text and accessible name.

### 9.2 Navigation tree

~~~
HOME
  System Overview

WORLD
  World Explorer
  Entities & Actors
  Timeline & Causality
  Branches & Uncertainty

HISTORIOGRAPHY
  Sources & Observations
  Research & Claims
  Review, Synthesis & Products

CONTROL
  Operations
  Governance & Qualification
  Provenance & Integrity
  Diagnostics & Settings
~~~

### 9.3 Routes and deep links

| Route | Screen |
|---|---|
| elba://overview | System Overview |
| elba://operations | Operations |
| elba://world/{world_id}?revision={revision_id}&branch={branch_id} | World Explorer |
| elba://entity/{entity_id}?revision={revision_id}&at={historical_instant} | Entity detail |
| elba://event/{event_id}?revision={revision_id} | Timeline event |
| elba://branch/{branch_id}?revision={revision_id} | Branch detail |
| elba://proposal/{proposal_id}?revision={revision_id} | Non-executable resolution/entity/branch proposal detail |
| elba://source/{source_id}?revision={revision_id} | Source detail |
| elba://access-event/{access_event_id}?revision={revision_id} | Source access and custody detail |
| elba://observation/{observation_id}?revision={revision_id} | Observation detail |
| elba://question/{question_id}?revision={revision_id} | Research Question detail and decomposition |
| elba://activity-plan/{activity_plan_id}?revision={revision_id} | Activity Plan detail |
| elba://agent-run/{agent_run_id}?revision={revision_id} | Agent Run provenance detail |
| elba://evidence-item/{evidence_item_id}?revision={revision_id} | Evidence Item detail |
| elba://citation/{citation_id}?revision={revision_id} | Citation binding detail |
| elba://claim/{claim_id}?revision={revision_id} | Claim detail |
| elba://claim-evidence-link/{link_id}?revision={revision_id} | Claim/evidence relation detail |
| elba://explanation/{explanation_id}?revision={revision_id} | Causal Explanation detail |
| elba://comparison/{comparison_id}?revision={revision_id} | Counterfactual Comparison detail |
| elba://submission/{submission_id}?revision={revision_id} | Review submission |
| elba://independence/{assessment_id}?revision={revision_id} | Independence Assessment detail |
| elba://synthesis/{synthesis_id}?revision={revision_id} | Synthesis detail |
| elba://revision/{revision_id}?object={object_id} | Revision and dependency-impact detail |
| elba://product/{product_id}?revision={revision_id} | Product detail |
| elba://qualification/{qualification_id}?revision={revision_id} | Qualification detail |
| elba://artifact/{object_id}?revision={revision_id}&sha256={sha256} | Generic provenance detail |

An omitted revision resolves to the current governed revision but the resulting screen SHALL immediately display and copy the resolved immutable revision. If current is ambiguous, navigation opens a revision chooser and performs no inference.

## 10. Screen specifications

Every screen uses LoadState = IDLE, LOADING, READY, EMPTY, PARTIAL, STALE, RESTRICTED or ERROR. READY requires a schema-valid snapshot. A screen may be PARTIAL and RESTRICTED simultaneously through section flags. Every screen provides source/provenance links and a “copy immutable link” action.

### 10.1 System Overview

**Route:** elba://overview  
**ViewModel:** OverviewViewModel

Required regions:

- lane clock panel with separate current values, precision, source and authority;
- Architecture status card with controlling resolution/baseline refs, effective time and conditional/deferred docket;
- qualification matrix separated by exact subject and profile, with validity/drift/suspension evidence;
- publication/product status panel separated from Canon and EHS completion;
- displayed Control Center state card with GUI/control-plane identities, hashes, rendered snapshot and connectivity/degradation;
- component identity table: subject, declared version, source hash, runtime hash, manifest, qualification and drift;
- active branch/realization;
- authority and qualification summary, with unassigned/expired/revoked states;
- authority reconciliation panel that displays EFFECTIVE/local-negative/incomplete/external-reconciliation-required results without inferring external nonexistence;
- stale declaration and supersession conflicts;
- current operation/tranche summary;
- open integrity incidents and restricted/partial counts.

Commands: RefreshSnapshot, OpenComponent, OpenLaneEvidence, ExportStatusEvidence. No domain mutation.

Empty: “No project status snapshot” plus diagnostic link. Partial: retain available lanes and mark each missing source. Stale: show last as-of and disable mutating navigation shortcuts, not read navigation.

### 10.2 Operations

**Route:** elba://operations  
**ViewModel:** OperationsViewModel

Required tabs:

1. Package Intake: .elba monthly/tranche authority package and separately typed packages.
2. Validation Plan: signature, authority, manifest, state-binding, write-boundary and admission results.
3. Execution: exact runtime/controller identity, branch, checkpoint, horizon and live receipts.
4. Review Export: exact tranche/run inputs and generated AI Review artifact.
5. Canon Delivery: .elbacanon validation/commit with signer, exact bindings and proposed writes.
6. History: prior command receipts; never month-derived Canon.

Required commands:

- SelectPackage;
- PreflightWorldExecution (`world_execution.preflight`);
- StartWorldExecution (`world_execution.start`);
- CancelWorldExecutionAtSafeBoundary (`world_execution.cancel_safe_boundary`), only if the successor gateway advertises and authority permits;
- ValidateLegacyRunPackage (`legacy_run_package.validate`);
- ValidateLegacyTranchePackage (`legacy_tranche_package.validate`);
- RequestLegacyHwsRun (`legacy_hws_run.request`);
- RequestLegacyTranche (`legacy_tranche.request`);
- RequestLegacyHwsStopAtSafeBoundary (`legacy_hws_stop_safe_boundary.request`), only if the legacy gateway advertises and authority permits;
- ExportReviewBundle;
- ValidateCanonDelivery;
- CommitCanonDelivery;
- OpenReceipt.

Successor and legacy controls are separate actions and separate handlers. No button, alias or fallback may select between them from a shared generic “official run,” “tranche run,” validation or stop action. Validation/preflight commands SHALL set dry_run=true and create no domain writes. Commit/start commands require a fresh validation receipt, identical package hash, identical write-plan hash, identical expected snapshot, fresh authorization and explicit confirmation. There is no automatic retry, reroll, “try another outcome,” or run-beyond-boundary command.

If EHS is unavailable, the HWS buttons continue to reflect HwsExecutionAdmissionDecision only. An EHS notice may appear in its own panel and MUST NOT enter CanExecute for HWS commands.

### 10.3 World Explorer

**Route:** elba://world/{world_id}  
**ViewModel:** WorldExplorerViewModel

Required modes: map, registry table, causal network, resolution matrix and residual-boundary ledger.

Filters: historical instant, branch, entity kind, geographic scope, resolution dimension, causal domain, representation state, uncertainty and coverage status.

Every world region shows temporal, spatial, actor, institutional, material, information, causal and observation resolutions separately. Low-resolution/external/aggregate/latent/environment representations are explicit. “Global” is never inferred from country count.

Commands: NavigateEntity, NavigateCausalEdge, CompareResolution, OpenCoverageEvidence, CreateResolutionProposal and ReviseResolutionProposal. Proposal commands write only immutable `RESOLUTION_CHANGE` revisions to the resolution-proposal partition and never change runtime resolution.

The proposal panel queries the exact current/prior `ProposalEnvelope` revisions and displays kind, target, base snapshot, payload hash, permission/provenance and explicitly non-executable status.

Empty: distinguish EMPTY_BY_QUERY, NOT_MODELED, EXTERNAL_AGGREGATE and DATA_RESTRICTED. Degraded: render available topology with missing domains hatched and textual.

### 10.4 Entities & Actors

**Route:** elba://entity/{entity_id}  
**ViewModel:** EntityExplorerViewModel

Required tabs:

- Identity: stable ID, kind, category-version assertions and aliases;
- Lifecycle: formation, transformation, split, merge, succession, dissolution;
- Lineage and allocation: predecessor/successor and conserved assets/liabilities/relationships;
- Political order: polity, state, government, regime, sovereignty and territory as separate facets;
- Agency: time-bounded agency episodes, goals, constraints, repertoire, authority and representation;
- Cognition: beliefs, perceptions, memory and information quality, subject to permissions;
- Relationships: membership, containment, office, representation, diplomacy, trade and other networks;
- Sources and claims: observation/evidence/claim links;
- Resolution history: promotion/demotion and loss ledger.

The screen SHALL never render a country-shaped record as an anthropomorphic unitary agent without an explicit AgencyEpisode. Office holder and represented actor identities are shown separately.

Commands: CompareRevision, OpenLineage, OpenMandate, OpenClaim, CreateEntityChangeProposal and ReviseEntityChangeProposal. Proposal commands write only immutable `ENTITY_CHANGE` revisions to the entity-proposal partition; there is no direct entity/world mutation.

The proposal panel never renders a proposed lifecycle/assertion/relation operation as committed state and links every revision to its exact base entity revision and snapshot.

Restricted cognition data produces DATA_REDACTED with field-level reason; it does not remove the entity or imply absence.

### 10.5 Timeline & Causality

**Route:** elba://event/{event_id} or screen root  
**ViewModel:** TimelineCausalityViewModel

Required views:

- multi-scale timeline for events, processes and structural conditions;
- causal graph with typed direction, sign, lag, scope and confidence;
- scheduler/production partial order versus analytical causal claims;
- feedback-group and path-dependence display;
- world truth, trace/source, observation, evidence and claim clock overlay;
- contributor and state-delta inspection;
- source/provenance drill-through.

The UI SHALL distinguish executed process order from claimed historical causality. Missing reciprocal causal closure appears as an explicit residual/gap, not a zero-effect edge.

Commands: ChangeTimeWindow, TraceCause, TraceEffect, CompareBranches, OpenArtifact. Read-only.

### 10.6 Branches & Uncertainty

**Route:** elba://branch/{branch_id}  
**ViewModel:** BranchUncertaintyViewModel

Required lanes: Actual, ensemble, forecast, counterfactual, benchmark, sensitivity and intervention proposal. Each branch displays parent, divergence point, intervention, seed/random-addressing identity, shared baseline, horizon, authority, status and claim ceiling.

Commands: CompareBranches, InspectRandomAddress, ExportComparison, CreateBranchProposal and ReviseBranchProposal. Proposal commands write only immutable `BRANCH_INTERVENTION` revisions to the branch-proposal partition; there is no direct branch execution. The Actual lane is visually persistent and cannot be relabeled “most probable.”

The proposal panel distinguishes proposal ID from branch/realization identity and shows exact parent/checkpoint, proposed fork/intervention, payload hash, predecessor and non-executable status.

Unknown branch parent or shared baseline yields REFERENCE_BROKEN and disables comparative claims.

### 10.7 Sources & Observations

**Route:** screen root plus source/observation detail routes  
**ViewModel:** SourcesObservationsViewModel

Required panels:

- Source Family coverage: production, survival, access, selection and silence;
- Source Instances: immutable content/custody/restriction;
- Access Events: observer/research identity, access mechanism/authority, access clock, completeness/redaction and custody result;
- Observation queue: extraction provenance and ambiguity;
- Evidence admission queue: charter/scope/evidence ceiling and authority;
- global actor/institution/region/period coverage gaps.

Commands: CreateObservation, ReviseObservation, ValidateEvidenceAdmission, CommitEvidenceAdmission, OpenSource, TraceToClaims. Evidence admission requires Evidence Admitter capability and a fresh signed decision. Researcher or EHS Agent role alone is insufficient.

Empty source results distinguish “none survived,” “not accessible,” “not modeled,” “outside cutoff” and “query empty.”

### 10.8 Research & Claims

**Route:** screen root plus claim detail route  
**ViewModel:** ResearchClaimsViewModel

Required views:

- Charter and Question Workbench: Research Charters by lane/horizon/status; ResearchQuestion tree with exact wording, parent/decomposition refs, vocabulary, evidence requirements, evaluation criteria and DRAFT / APPROVED_FOR_RESEARCH / ACTIVE / SUSPENDED / ANSWERED / CLOSED transition receipts.
- Activity Plan and Agent Execution Workbench: immutable ActivityPlan DAG, node inputs/outputs, Agent identity, tools, permissions, budget, retry policy, review requirement, validation findings, attempt lineage and AgentRun provenance.
- Evidence and Citation Inspector: EvidenceItem admission/source/observation refs, exact selector/span, transformations, relevance, reliability/limitations, custody and uncertainty; Citation product-span binding, content hash, locator, quote/paraphrase mode, transformation trail and integrity state.
- Hypothesis, Claim and Explanation Workbench: hypotheses and rivals; claim table with level, branch, cutoff, uncertainty, language ceiling and intended use; support/opposition/evidence graph; CausalExplanation mechanism/mediator/time-order/counter-evidence/model-trace/sensitivity fields.
- Counterfactual Comparison Workbench: factual and intervention branch anchors, minimal intervention, comparability checks, model/version identities, contrasts, sensitivity ensemble, scope and claim restrictions.
- Independence Readiness panel: immutable ReviewSubmission candidate, requested profile and IndependenceAssessment inputs/result/reasons; this panel may request an assessment but cannot self-assert PASS or assign a reviewer.
- Synthesis, Revision and Dependency panel: accepted/contested claims and evidence, unresolved disagreements, Synthesis lineage, immutable Revision diff, forward/reverse dependencies and stale/suspend impact preview.

Commands:

- CreateCharterDraft and ReviseCharter;
- CreateQuestionDraft, ReviseQuestion, DecomposeQuestion and TransitionQuestionStatus;
- CreateActivityPlanDraft, ReviseActivityPlan, ValidateActivityPlan and SubmitAgentActivity;
- OpenEvidenceItem, CreateCitationDraft, ReviseCitation and ValidateCitationBinding;
- CreateHypothesisDraft and ReviseHypothesis;
- CreateClaimDraft and ReviseClaim;
- CreateClaimEvidenceLink and ReviseClaimEvidenceLink;
- CreateCausalExplanationDraft and ReviseCausalExplanation;
- CreateCounterfactualComparisonDraft and ReviseCounterfactualComparison;
- RequestIndependenceAssessment;
- CreateSynthesisDraft and ReviseSynthesis;
- CreateRevisionDraft, ValidateRevision and PreviewDependencyImpact;
- SealForReview and OpenDependencyImpact.

Each mutation is a distinct IEhsCommandGateway capability and creates an immutable revision/receipt. Question status transition does not imply evidence admission. ActivityPlan validation does not imply execution permission. An AgentRun does not approve its output. Citation validation does not admit evidence or publish a product. Drafting, synthesis and revision never create publication or Canon status.

If provider/model/tool provenance is incomplete, Agent-derived objects are AGENT_PROVENANCE_INCOMPLETE and cannot enter material official/public review.

### 10.9 Review, Synthesis & Products

**Route:** submission/product routes  
**ViewModel:** ReviewProductsViewModel

Required workflow columns:

1. Draft ready for seal.
2. Sealed immutable submission.
3. Reviewer assignment and independence evaluation.
4. Review findings and dissent.
5. Adjudication.
6. Revision required/accepted.
7. Publication decision.
8. Released/suspended/superseded product.

Required workbenches:

- Submission Workbench freezes the exact claims, explanations, comparisons, synthesis candidate, citations, Agent runs, dependencies and disclosure bundle into one immutable ReviewSubmission.
- Independence Workbench displays the requested profile, frozen packet, submitter/reviewer identities, provider/model/tool/context overlaps, hidden/mutable-state checks, supplemental-evidence log and exact IndependenceAssessment.
- Findings and Adjudication Workbench preserves claim-level findings, counter-evidence, dissent, dispositions and required revision instructions without rewriting the sealed submission.
- Synthesis Workbench composes only exact accepted/contested claim and EvidenceItem revisions, retains unresolved disagreement and limitations, and records the producing person/Agent provenance.
- Revision Workbench creates a successor Revision, shows field/content diff, reason, predecessor, author/AgentRun, citation changes and re-seal requirement; it never edits the reviewed object in place.
- Dependency Workbench previews and records forward/reverse RevisionImpact, including STALE_PENDING_EVALUATION, SUSPENDED and UNAFFECTED_WITH_MATERIALITY_DECISION results before a replacement submission or product is committed.
- Product and Citation Workbench validates every Citation binding, audience/language ceiling, harm review, publication decision and released/suspended/superseded status separately from Canon.

Commands: SealSubmission, EvaluateReviewerAssignment, AssignReviewer, SubmitReviewReport, RecordAdjudication, CreateSynthesisDraft, ReviseSynthesis, CreateRevisionDraft, ValidateRevision, PreviewDependencyImpact, RecordRevisionImpact, ReSealSubmission, CreateProductRevision, ValidateCitationBinding, RequestPublication, PublishProduct, SuspendProduct and OpenCitationGraph.

Each command has its own capability. The same principal cannot seal, independently review and adjudicate the same submission where the profile forbids combinations. Writer Firewall status is an externally evaluated record, not a self-asserted checkbox.

### 10.10 Governance & Qualification

**Route:** screen root plus qualification detail  
**ViewModel:** GovernanceQualificationViewModel

Required tabs:

- Authorities: grantor, delegate, scope, delegation depth, validity, revocation;
- Authority resolution: exact subject/action/scope, inspected local evidence boundary, EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED cases and reconciliation owner/next step;
- Role assignments and conflicts;
- Architecture decision lineage;
- Qualification profiles and exact subjects;
- Assessments, decisions, validity, drift, suspension and revocation;
- Unassigned governance docket;
- package ingestion history.

The five qualification families—Simulation/Execution, Historical World, Causal/Explanatory, EHS/Historiography and Product/Publication—are separate. A platform or controller qualification SHALL NOT visually imply any other.

Commands: ValidateGovernancePackage, CommitGovernancePackage, ExportAuthorityEvidence, OpenSubjectIdentity. The gateway accepts only separately signed, positively whitelisted governance record types. There is no editable “QUALIFIED” toggle.

### 10.11 Provenance & Integrity

**Route:** screen root plus generic artifact detail  
**ViewModel:** ProvenanceIntegrityViewModel

Required views:

- content-addressed graph from world/run/source through observation/evidence/claim/review/product;
- component source/runtime/build/manifest/authority/qualification graph;
- hash/signature verification;
- stale, dirty, suspended, superseded and broken-reference queues;
- Canon binding verifier;
- write-boundary and command receipt explorer;
- incidents and unresolved conflicts.

Actions: VerifyArtifact, VerifyDependencyClosure and VerifyCanonBinding are exact read-only `IProvenanceGraphService` query operations. They perform zero writes and return a content-bound `DiagnosticVerificationResult` containing the evaluated refs, snapshot, algorithms, findings, source refs and response hash; they do not persist a receipt. ExportProvenanceGraph and ExportAuditBundle are explicit `IArtifactExportService` commands writing only to a user-selected destination. OpenReceipt is navigation.

### 10.12 Diagnostics & Settings

**Route:** screen root  
**ViewModel:** DiagnosticsSettingsViewModel

Required panels:

- GUI and control-plane identities/hashes;
- protocol and schema compatibility;
- pinned interpreter and loaded module origins;
- service health;
- project roots and effective write boundaries;
- structured logs and correlation IDs;
- local cache status;
- display, locale, accessibility and diagnostic verbosity;
- update channel and installed package provenance.

Only GUI-owned preferences, cache and logs may be written here. A “Clear cache” action SHALL name and validate the exact GUI-local target; it SHALL never target the project root. No setting may redirect trust, authority, qualification, HWS, EHS or Canon roots.

## 11. ViewModels and presentation contracts

### 11.1 Common base

Every page ViewModel SHALL expose:

- LoadState;
- SnapshotId, SnapshotAsOf and SnapshotToken;
- IsStale and StalenessReasons;
- SourceRefs and IntegritySummary;
- PermissionDecisions keyed by command;
- Errors as ErrorDescriptor[];
- PartialSections and RestrictedSections;
- IsBusy and CancellableOperations;
- RefreshCommand, CopyDeepLinkCommand and OpenEvidenceCommand.

ViewModels SHALL be presentation coordinators only. They SHALL NOT parse domain files, infer Canon, evaluate signatures, resolve authority, construct filesystem destinations or invoke executables directly.

### 11.2 Exact ViewModel map

| ViewModel | Required query dependencies | Required commands |
|---|---|---|
| ShellViewModel | IProjectStatusAggregator, IComponentIdentityService, INavigationService | RefreshShell, OpenIssueTray |
| OverviewViewModel | IProjectStatusAggregator, IGovernanceReadService, IQualificationReadService | ExportStatusEvidence |
| OperationsViewModel | IHwsReadService, IProjectStatusAggregator, IAuthorizationEvaluator | PreflightWorldExecution, StartWorldExecution, CancelWorldExecutionAtSafeBoundary; ValidateLegacyRunPackage, ValidateLegacyTranchePackage, RequestLegacyHwsRun, RequestLegacyTranche, RequestLegacyHwsStopAtSafeBoundary; ExportReviewBundle; ValidateCanonDelivery, CommitCanonDelivery |
| WorldExplorerViewModel | IWorldReadService, IProvenanceGraphService, IProposalQueryService | CreateResolutionProposal, ReviseResolutionProposal |
| EntityExplorerViewModel | IEntityReadService, ITimelineCausalReadService, IProposalQueryService | CreateEntityChangeProposal, ReviseEntityChangeProposal |
| TimelineCausalityViewModel | ITimelineCausalReadService, IProvenanceGraphService | Query/compare only |
| BranchUncertaintyViewModel | IBranchReadService, IQualificationReadService, IProposalQueryService | CreateBranchProposal, ReviseBranchProposal, ExportComparison |
| SourcesObservationsViewModel | IEhsQueryService, IAuthorizationEvaluator | Create/ReviseObservation, Validate/CommitEvidenceAdmission |
| ResearchClaimsViewModel | IEhsQueryService, IStalenessEvaluator, IIndependenceEvaluator | Charter/question lifecycle; ActivityPlan validate/submit; EvidenceItem/Citation inspect/validate; Claim/Explanation/Comparison drafts; independence request; Synthesis/Revision/impact preview; SealForReview |
| ReviewProductsViewModel | IEhsQueryService, IIndependenceEvaluator, IStalenessEvaluator | Seal/assign/review/adjudicate; Synthesis and immutable Revision workbenches; dependency-impact preview/record; Citation validation; Publish/SuspendProduct |
| GovernanceQualificationViewModel | IGovernanceReadService, IQualificationReadService | Validate/CommitGovernancePackage |
| ProvenanceIntegrityViewModel | IProvenanceGraphService, IIntegrityVerifier, IStalenessEvaluator | VerifyArtifact, VerifyDependencyClosure, VerifyCanonBinding (read-only queries); ExportProvenanceGraph, ExportAuditBundle |
| DiagnosticsSettingsViewModel | IComponentIdentityService, IWriteBoundaryPolicy | SaveLocalPreferences, ClearGuiCache, ExportDiagnostics |

Required dialog/detail ViewModels:

- CommandConfirmationViewModel;
- PackageValidationViewModel;
- ArtifactVerificationViewModel;
- EvidenceAdmissionViewModel;
- ResearchQuestionViewModel;
- ActivityPlanViewModel;
- AgentRunProvenanceViewModel;
- EvidenceItemViewModel;
- CitationBindingViewModel;
- CausalExplanationViewModel;
- CounterfactualComparisonViewModel;
- ProposalDetailViewModel;
- ReviewAssignmentViewModel;
- IndependenceAssessmentViewModel;
- ReviewReportViewModel;
- AdjudicationViewModel;
- SynthesisWorkbenchViewModel;
- RevisionWorkbenchViewModel;
- RevisionImpactViewModel;
- PermissionDecisionViewModel;
- ErrorDetailViewModel.

### 11.3 State refresh

Queries SHALL use one snapshot token per rendered page. If a follow-on query returns SNAPSHOT_STALE, the page SHALL retain its prior readable data, mark it stale, cancel pending mutation confirmation and offer refresh. ViewModels SHALL not merge rows from different snapshot tokens into one READY state.

## 12. Services and exact responsibilities

### 12.1 Query interfaces

| Interface | Required operations |
|---|---|
| IProjectStatusAggregator | GetSnapshot, RefreshSnapshot, GetLaneEvidence |
| IComponentIdentityService | ListComponents, GetComponent, VerifyRuntimeIdentity, GetProtocolCompatibility |
| IHwsReadService | GetExecutionAdmission, ListRunPackages, ListRuns, GetRun, GetTranche, GetCheckpointLineage |
| IWorldReadService | GetWorld, QueryRegions, QueryCoverage, GetResolutionHistory, GetResidualBoundary |
| IEntityReadService | QueryEntities, GetEntity, GetLifecycle, GetLineage, GetAgencyEpisodes, GetPoliticalFacets, GetRelationships |
| ITimelineCausalReadService | QueryTimeline, GetEvent, GetProcess, QueryCausalEdges, TraceCause, TraceEffect, GetExecutionOrder |
| IBranchReadService | ListBranches, GetBranch, CompareBranches, GetUncertainty |
| IProposalQueryService | QueryProposals, GetProposal, GetProposalHistory |
| IEhsQueryService | QueryCharters, QueryQuestions, QueryActivityPlans, QuerySources, QueryAccessEvents, QueryObservations, QueryEvidenceItems, QueryCitations, QueryHypotheses, QueryClaims, QueryClaimEvidenceLinks, QueryExplanations, QueryCounterfactualComparisons, QueryAgentRuns, QueryReviewSubmissions, QueryIndependenceAssessments, QueryReviewAssignments, QueryReviewReports, QueryAdjudications, QuerySyntheses, QueryRevisions, QueryProducts, QueryRevisionImpacts, QueryHarmRepresentations |
| IGovernanceReadService | QueryAuthorities, GetCapabilityDecision, QueryAssignments, QueryDecisionLineage, GetUnassignedDocket |
| IQualificationReadService | QueryQualifications, GetQualification, GetProfile, GetSubjectDrift |
| IProvenanceGraphService | GetArtifact, ResolveRef, GetForwardGraph, GetReverseGraph, TraceSourceToProduct, GetGraphExportPayload, VerifyArtifact, VerifyDependencyClosure, VerifyCanonBinding |

All list/query operations require PageRequest {cursor, limit <= 500, sort, filter}, CancellationToken and snapshot token. Responses include schema version, snapshot identity, as-of, source refs, next cursor, partial/restricted flags and stable ordering key.

`GetGraphExportPayload` and the three verification operations are zero-write queries. `GetGraphExportPayload` returns a canonical serialized payload plus content hash but never chooses or writes a destination. Only `provenance_graph.export` may write that payload, after exact payload-hash binding, path validation and confirmation through `IArtifactExportService`.

### 12.2 Command gateways

| Interface | Exclusive responsibility |
|---|---|
| IOperationsCommandGateway | HWS package validation and bounded execution request; no EHS/Canon decisions |
| ICanonDeliveryGateway | Validate and atomically commit signed Canon delivery within positive allow-list |
| IEhsCommandGateway | Append-only EHS object workflow; no HWS/Actual/Canon capability |
| IGovernancePackageGateway | Validate/commit separately signed, whitelisted governance records |
| IProposalCommandGateway | Validate and append exact resolution, entity-change or branch-intervention proposal revisions to kind-isolated stores; no world/entity/resolution/branch execution capability |
| IArtifactExportService | Export exact referenced evidence to explicit user destination |

### 12.3 Safety services

| Interface | Requirement |
|---|---|
| IAuthorizationEvaluator | Default-deny signed capability evaluation; never trusts UI role label |
| IIndependenceEvaluator | Structural review-profile evaluation |
| IWriteBoundaryPolicy | Resolve canonical paths; check exact permitted root/object/action before every write |
| IIntegrityVerifier | Hash, manifest, signature, ref and dependency checks |
| IStalenessEvaluator | Valid-time/transaction-time/supersession and dependency propagation |
| IAuditReceiptService | Append and retrieve signed/content-bound receipts |
| INavigationService | Route/deep-link parsing with immutable identity resolution |
| IDialogService | Accessible confirmation/error/dialog coordination only |

### 12.4 Control-plane adapters

Required adapters under src/python/elba_control/adapters/:

- WorldRuntimeAdapter: the primary V3 execution-command adapter; calls only the successor runtime through IOperationsCommandGateway and exact V3 authority/admission contracts;
- HwsctlAdapter: legacy compatibility adapter; reads/status-checks the exact legacy subject and may launch it only for a separately authorized legacy operation, never for a V3 execution;
- TranchectlAdapter: legacy compatibility adapter; preserves prior tranche evidence and may launch the exact attested legacy subject only under a separately verified legacy tranche authority, never as the V3 scheduler/admission path;
- EhsCtlAdapter: communicates with src/python/elba_ehs and exposes no HWS process handle;
- ActualRunReadAdapter: read-only projection of legacy official runs/checkpoints;
- CanonStoreReadAdapter: read-only Canon projection plus exact admission resolver;
- GovernanceReadAdapter: artifact-scoped authority/decision projection;
- QualificationReadAdapter: exact-subject/profile status;
- JsonProjectionAdapter: legacy typed projection with source-hash preservation.

Adapters SHALL return UNKNOWN or UNSUPPORTED_SCHEMA rather than silently default missing fields.

## 13. Command and result contracts

### 13.1 CommandEnvelope

Every command SHALL contain:

- command_id and command_type;
- idempotency_key, unique within the command subject and bound to parameters_sha256;
- requested_action, the exact authorization capability evaluated; command_type is routing and does not replace it;
- target_subject_ref and target_lane;
- branch_ref/realization_ref where applicable;
- expected_snapshot_id and expected_revision;
- principal_ref, session_ref and permission_context_ref;
- authority_refs[] with revision and hash;
- qualification_refs[] when required;
- input_refs[];
- parameters and parameters_sha256 over their canonical bytes;
- requested_at, not_after and nonce;
- dry_run;
- write_plan_hash for commit phase;
- confirmation_token when required, bound to principal/session, validation receipt, expected snapshot, parameters hash, write-plan hash and expiry;
- correlation_id;
- detached signature.

Reusing an idempotency_key with different parameters, target, principal/session or expected state SHALL return CONFLICT and perform zero writes. A confirmation token is neither authority nor reusable approval; it is valid only for the exact already-authorized write plan and expires on any bound-state change.

### 13.2 CommandResult

CommandResult SHALL contain:

- command_id and correlation_id;
- status: ACCEPTED, REJECTED, CONFLICT or COMPLETED;
- outcome when status is COMPLETED: COMMITTED, STOPPED_SAFE_BOUNDARY, NO_OP or FAILED_ROLLED_BACK;
- stable error code where not committed;
- validation_receipt_ref;
- authorization_decision_ref;
- execution/job ref, if accepted;
- committed_revision_refs[];
- audit_receipt_ref;
- pre-state and post-state refs;
- exact changed destinations as logical boundary IDs, not ambient paths;
- started_at, completed_at and executor identity.

Automatic command retry is forbidden. The user may issue a new command only with a new command_id, nonce and fresh state/authority evaluation.

### 13.3 Required command types

| Command type | Gateway | Write scope |
|---|---|---|
| status_evidence.export | IArtifactExportService | Explicit user-selected export |
| world_execution.preflight | IOperationsCommandGateway | None |
| world_execution.start | IOperationsCommandGateway | Successor-runtime-owned execution store under the exact admitted lane/branch |
| world_execution.cancel_safe_boundary | IOperationsCommandGateway | Successor runtime through its supported command API only |
| legacy_run_package.validate | IOperationsCommandGateway | None; read-only legacy adapter |
| legacy_tranche_package.validate | IOperationsCommandGateway | None; read-only legacy adapter |
| legacy_hws_run.request | IOperationsCommandGateway | Exact legacy gateway-owned run root only when separately authorized; never a V3 execution |
| legacy_tranche.request | IOperationsCommandGateway | Exact legacy tranche/run roots only when separately authorized; never the V3 scheduler/admission path |
| legacy_hws_stop_safe_boundary.request | IOperationsCommandGateway | Exact legacy controller API only when separately authorized |
| review_bundle.export | IArtifactExportService | Explicit user-selected export |
| branch_comparison.export | IArtifactExportService | Explicit user-selected export |
| canon_delivery.validate | ICanonDeliveryGateway | Staging only; zero domain writes |
| canon_delivery.commit | ICanonDeliveryGateway | Canon allow-list only |
| resolution_proposal.create | IProposalCommandGateway | `PROPOSAL_RESOLUTION_STORE`; `RESOLUTION_CHANGE` revision 1 only; no runtime resolution change |
| resolution_proposal.revise | IProposalCommandGateway | `PROPOSAL_RESOLUTION_STORE`; immutable `RESOLUTION_CHANGE` successor only |
| entity_change_proposal.create | IProposalCommandGateway | `PROPOSAL_ENTITY_STORE`; `ENTITY_CHANGE` revision 1 only; no entity/world mutation |
| entity_change_proposal.revise | IProposalCommandGateway | `PROPOSAL_ENTITY_STORE`; immutable `ENTITY_CHANGE` successor only |
| observation.create | IEhsCommandGateway | EHS append-only store |
| observation.revise | IEhsCommandGateway | EHS append-only store |
| evidence_admission.validate | IEhsCommandGateway | Validation receipt only; zero evidence-admission writes |
| evidence_admission.commit | IEhsCommandGateway | EHS append-only evidence-admission store |
| research_charter.create_draft | IEhsCommandGateway | EHS append-only charter store |
| research_charter.revise | IEhsCommandGateway | EHS append-only charter revisions |
| research_question.create_draft | IEhsCommandGateway | EHS append-only question store |
| research_question.revise | IEhsCommandGateway | EHS append-only question revisions |
| research_question.decompose | IEhsCommandGateway | EHS append-only parent/child question revisions |
| research_question.transition | IEhsCommandGateway | Permissioned question-state receipt; no evidence/claim admission |
| activity_plan.create_draft | IEhsCommandGateway | EHS append-only plan store |
| activity_plan.revise | IEhsCommandGateway | EHS append-only plan revisions |
| activity_plan.validate | IEhsCommandGateway | Validation receipt only; no activity output |
| agent_activity.submit | IEhsCommandGateway | EHS job/audit store; exact validated ActivityPlan required |
| citation.create_draft | IEhsCommandGateway | EHS append-only citation store |
| citation.revise | IEhsCommandGateway | EHS append-only citation revisions |
| citation.validate_binding | IEhsCommandGateway | Validation receipt only; no publication effect |
| hypothesis.create_draft | IEhsCommandGateway | EHS append-only hypothesis store |
| hypothesis.revise | IEhsCommandGateway | EHS append-only hypothesis revisions |
| claim.create_draft | IEhsCommandGateway | EHS append-only claim store |
| claim.revise | IEhsCommandGateway | EHS append-only claim revisions |
| claim_evidence_link.create | IEhsCommandGateway | EHS append-only claim/evidence relationship store |
| claim_evidence_link.revise | IEhsCommandGateway | EHS append-only claim/evidence relationship revisions |
| causal_explanation.create_draft | IEhsCommandGateway | EHS append-only explanation store |
| causal_explanation.revise | IEhsCommandGateway | EHS append-only explanation revisions |
| counterfactual_comparison.create_draft | IEhsCommandGateway | EHS append-only comparison store |
| counterfactual_comparison.revise | IEhsCommandGateway | EHS append-only comparison revisions |
| review_submission.seal | IEhsCommandGateway | EHS immutable submission store |
| review_submission.reseal_after_revision | IEhsCommandGateway | New immutable submission revision; sealed predecessor unchanged |
| independence_assessment.request | IEhsCommandGateway | EHS immutable assessment store; no reviewer assignment |
| review_assignment.evaluate | IEhsCommandGateway | EHS immutable assignment-specific independence assessment; no assignment commit |
| review_assignment.commit | IEhsCommandGateway | EHS review store |
| review_report.submit | IEhsCommandGateway | EHS review store |
| adjudication.record | IEhsCommandGateway | EHS adjudication store |
| synthesis.create_draft | IEhsCommandGateway | EHS append-only synthesis store |
| synthesis.revise | IEhsCommandGateway | EHS append-only synthesis revisions |
| revision.create_draft | IEhsCommandGateway | EHS append-only revision store |
| revision.validate | IEhsCommandGateway | Validation receipt only; no successor-object or product write |
| dependency_impact.preview | IEhsCommandGateway | Dry-run only; zero domain writes |
| dependency_impact.record | IEhsCommandGateway | EHS append-only impact decision store |
| product.create_revision | IEhsCommandGateway | EHS append-only product revision store |
| product.request_publication | IEhsCommandGateway | EHS append-only publication-request receipt; no publication status grant |
| product.publish | IEhsCommandGateway | EHS/product store within exact publication authority |
| product.suspend | IEhsCommandGateway | EHS/product store within exact suspension authority |
| branch_proposal.create | IProposalCommandGateway | `PROPOSAL_BRANCH_STORE`; `BRANCH_INTERVENTION` revision 1 only; no executable branch |
| branch_proposal.revise | IProposalCommandGateway | `PROPOSAL_BRANCH_STORE`; immutable `BRANCH_INTERVENTION` successor only |
| governance_package.validate | IGovernancePackageGateway | Validation receipt only; zero governance writes |
| governance_package.commit | IGovernancePackageGateway | Signed positive allow-list only |
| authority_evidence.export | IArtifactExportService | Explicit user-selected export |
| provenance_graph.export | IArtifactExportService | Explicit user-selected export of the exact hash-bound graph payload |
| audit_bundle.export | IArtifactExportService | Explicit user-selected export |
| diagnostics_bundle.export | IArtifactExportService | Explicit user-selected redacted export |

Proposal routing is closed and generated from this map:

| Command types | Required `proposal_kind` / payload | Python handler | Logical boundary |
|---|---|---|---|
| resolution_proposal.create, resolution_proposal.revise | `RESOLUTION_CHANGE` / `resolution-change-proposal.schema.json` | `proposal_gateway.py:create_resolution`, `revise_resolution` | `PROPOSAL_RESOLUTION_STORE` |
| entity_change_proposal.create, entity_change_proposal.revise | `ENTITY_CHANGE` / `entity-change-proposal.schema.json` | `proposal_gateway.py:create_entity_change`, `revise_entity_change` | `PROPOSAL_ENTITY_STORE` |
| branch_proposal.create, branch_proposal.revise | `BRANCH_INTERVENTION` / `branch-intervention-proposal.schema.json` | `proposal_gateway.py:create_branch_intervention`, `revise_branch_intervention` | `PROPOSAL_BRANCH_STORE` |

The gateway validates `proposal-envelope.schema.json`, the selected closed payload, exact predecessor/base-snapshot bindings, permission and boundary before append. Any command/kind/schema/store mismatch returns `EW-SCHEMA-422-PROPOSAL_KIND_MISMATCH` with zero writes. Proposal creation/revision cannot call a runtime adapter or create a committed world, entity, resolution transition, branch or realization.

Each row above is one literal `CommandEnvelope.command_type`; slash-combined aliases are forbidden. User-facing mutation/export verbs in Sections 10 and 11 resolve to exactly one row. Open, navigate, compare, inspect, trace, refresh, package-selection, verification-query and local preference/cache gestures are query or GUI-local operations and do not create a backend command type. Successor and legacy execution actions are the distinct actions listed in Section 10.2 and cannot dispatch by fallback. Each Create/Revise proposal verb resolves only to its same-named kind and command type and never to an execution command.

## 14. Write boundaries

### 14.1 Boundary matrix

| Boundary | Owner | GUI access | elba_control access | Forbidden |
|---|---|---|---|---|
| Existing HWS source/runtime/config | Existing governed system | Read only | Read/attest; no direct edit | Any GUI or generic package write |
| Official Actual run/checkpoint roots | HWS execution gateway | Read only | Gateway-mediated create only | Edit/delete/replace existing artifacts |
| Canon content/admission roots | Canon delivery gateway | Read only | Atomic allow-listed commit | Trust/config/controller/run mutation |
| EHS V3 object store | EHS gateway | Read via query | Append immutable revisions | HWS/Canon writes; in-place rewrite |
| Governance registry | Governance package gateway | Read only | Signed allow-listed append/supersession | Editable status flags |
| Qualification registry | Qualification authority process | Read only | No generic package mutation | Cached “qualified” overwrite |
| `PROPOSAL_RESOLUTION_STORE` | Proposal gateway | Read/query | Append schema-valid `RESOLUTION_CHANGE` revisions | Runtime resolution transition or cross-kind write |
| `PROPOSAL_ENTITY_STORE` | Proposal gateway | Read/query | Append schema-valid `ENTITY_CHANGE` revisions | Entity/world mutation or cross-kind write |
| `PROPOSAL_BRANCH_STORE` | Proposal gateway | Read/query | Append schema-valid `BRANCH_INTERVENTION` revisions | Executable branch/realization creation or cross-kind write |
| GUI local state | WPF application | Read/write | No domain meaning | Authority, qualification or frontier state |
| User export destination | Export service | User-selected write | Exact export only | Implicit project-root export |

### 14.2 GUI-owned local paths

The installed application MAY write only:

- %LOCALAPPDATA%\ELBAWorld\ControlCenter\settings\;
- %LOCALAPPDATA%\ELBAWorld\ControlCenter\cache\;
- %LOCALAPPDATA%\ELBAWorld\ControlCenter\logs\; and
- an explicit user-selected export destination after canonical path display and confirmation.

Settings SHALL contain display/locale/accessibility preferences and recent deep links only. They SHALL NOT contain trust roots, authority decisions, qualification status, Canon status, execution admission or domain truth. Cached status is visibly cached and never supplies command authorization.

### 14.3 Path safety

Before any write, IWriteBoundaryPolicy SHALL:

1. resolve the absolute canonical target;
2. reject unresolved environment variables, traversal, symlink/reparse escape and alternate streams;
3. bind the target to one named boundary and command type;
4. verify existing parent identity and ACL policy;
5. ensure the path is in the signed write plan;
6. perform staging and atomic replace/create as defined by the gateway; and
7. record before/after refs.

A failed boundary check rejects the whole command.

## 15. Error, empty and degraded-state contract

### 15.1 ErrorDescriptor

ErrorDescriptor SHALL include the canonical EW wire code, localization-neutral reason_key, severity, summary, component, source_ref, target_ref, snapshot/as-of, evidence/receipt refs, retry_policy, allowed_next_actions and owning_authority/profile. Stack traces and secrets are diagnostics-only and SHALL not be shown in standard user text.

### 15.2 Stable wire codes and presentation reason keys

`ErrorDescriptor.code` SHALL use the Final Engineering Specification format `EW-<DOMAIN>-<HTTP-LIKE>-<NAME>`. The following bare values are localization-neutral `reason_key` values, not competing wire codes. `contracts/v3/protocol/error-code-catalog.json` binds every reason key to one wire code, severity and retry policy; generated C# and Python enums come from that one catalog. Required examples include `HASH_MISMATCH -> EW-HASH-422-CONTENT_MISMATCH`, `SNAPSHOT_STALE -> EW-STATE-409-SNAPSHOT_STALE`, `INDEPENDENCE_FAILED -> EW-REVIEW-422-INDEPENDENCE_FAILED`, and `UNASSIGNED_PROFILE -> EW-AUTH-403-UNASSIGNED_PROFILE`.

| Family | Required presentation reason keys |
|---|---|
| Identity/integrity | HASH_MISMATCH, MANIFEST_MISMATCH, RUNTIME_IDENTITY_DRIFT, MODULE_ORIGIN_DRIFT, SIGNATURE_INVALID, SIGNER_UNTRUSTED, REFERENCE_BROKEN |
| Protocol/schema | PROTOCOL_INCOMPATIBLE, SCHEMA_UNSUPPORTED, FRAME_INVALID, RESPONSE_INVALID, PROPOSAL_KIND_MISMATCH |
| Snapshot/revision | SNAPSHOT_STALE, REVISION_CONFLICT, PARTIAL_DATA, DEPENDENCY_DIRTY, SUBMISSION_CHANGED |
| Access/authority | ACCESS_DENIED, DATA_REDACTED, AUTHORITY_MISSING, AUTHORITY_EXPIRED, AUTHORITY_REVOKED, DELEGATION_INVALID, EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED, NO_EFFECTIVE_LOCAL_AUTHORITY, NOT_AUTHORIZED_IN_CURRENT_ROUND |
| Qualification | QUALIFICATION_MISSING, QUALIFICATION_EXPIRED, QUALIFICATION_DRIFTED, QUALIFICATION_PROFILE_MISMATCH |
| Lane/frontier | LANE_CONFLICT, FRONTIER_INCONSISTENT, BRANCH_BINDING_MISMATCH, CANON_BINDING_MISMATCH, CANON_BINDING_MISSING |
| Independence/EHS | REVIEWER_CONFLICT, INDEPENDENCE_PROFILE_UNASSIGNED, INDEPENDENCE_FAILED, AGENT_PROVENANCE_INCOMPLETE, CITATION_BROKEN, EVIDENCE_UNAVAILABLE |
| Harm | HARM_POLICY_UNASSIGNED, HARM_REVIEW_REQUIRED |
| Package/write | PACKAGE_MEMBER_NOT_ALLOWED, TRUST_ROOT_MUTATION_PROHIBITED, WRITE_BOUNDARY_VIOLATION, WRITE_PLAN_CHANGED, ATOMIC_COMMIT_FAILED |
| Execution | COMMAND_REJECTED, EXECUTION_STOPPED_NO_RETRY, HWS_UNAVAILABLE, EHS_DEPENDENCY_FOR_EXECUTION_PROHIBITED |
| Availability | SERVICE_UNAVAILABLE, PROJECT_ROOT_UNAVAILABLE, UNKNOWN_STATE |

### 15.3 Presentation rules

- ERROR: no successful interpretation; show code/evidence and safe next action.
- EMPTY: valid query with zero results; state why and preserve filters.
- PARTIAL: show available sections and exact missing/restricted sections.
- STALE: show data, as-of and cause; mutation confirmation is invalidated.
- RESTRICTED: show object existence only to the allowed level; never imply absence.
- DEGRADED: independent lanes remain usable according to their own services.
- UNKNOWN: never green, never PASS, never CANON and never QUALIFIED.

No error screen offers “continue anyway” for a failed authority, integrity, boundary, Canon binding or independence requirement.

## 16. Audit trail and observability

### 16.1 AuditReceipt

Every validation and command produces AuditReceipt:

- receipt_id/revision/hash;
- command/query type and correlation_id;
- principal/service identities;
- GUI/control-plane/runtime identities;
- snapshot and precondition refs;
- input refs and hashes;
- permission and authority decision refs;
- qualification refs;
- validation rules and outcomes;
- write-plan hash;
- outcome, no-op or failure code;
- committed refs and before/after state;
- timestamp and monotonic sequence;
- process/module origins;
- redaction manifest; and
- signer/signature when required by profile.

Receipts are append-only. They SHALL not include secret key material, raw credentials or hidden Agent reasoning. Restricted read access, artifact export, reviewer assignment, publication and trust/qualification queries SHALL be logged under their governing policy.

### 16.2 Correlation

One correlation_id SHALL connect UI gesture, authorization, validation, gateway command, child process, external controller job and final receipt. The Diagnostics screen can copy this ID and export a redacted evidence bundle.

### 16.3 Logging

Logs SHALL be structured JSON Lines in the GUI-local log root, with UTC timestamp, local offset, level, event_id, component, correlation_id and redaction class. Log rotation affects only GUI-local logs. Domain receipts are not log files and cannot be cleared by the GUI.

## 17. Accessibility, localization and usability

The WPF implementation SHALL meet WCAG 2.2 AA intent and Windows UI Automation requirements for all primary workflows:

- full keyboard operation with visible focus;
- logical tab order and skip-to-content;
- AutomationProperties.Name, HelpText and control type for interactive/status elements;
- no color-only status; icons plus text and patterns;
- contrast ratio at least 4.5:1 for normal text and 3:1 for large text/UI components;
- 200% text scaling without clipped commands or hidden evidence;
- 400% effective zoom/reflow for core read/validate workflows where the desktop window permits;
- high-contrast theme support;
- reduced-motion mode; no required animation;
- screen-reader announcements for load-state, command result and issue changes;
- table alternatives for maps, graphs and timelines;
- accessible textual descriptions for causal edges and resolution heatmaps;
- locale-aware display while canonical IDs, hashes and signed bytes remain locale-invariant;
- Chinese and English resource catalogs from the first complete implementation; and
- copyable raw values for IDs, hashes, times and error codes.

Confirmation dialogs SHALL put the action, target, authority, write-plan hash and irreversibility/rollback semantics in text. Focus SHALL move to the first error on validation failure and return predictably on close.

## 18. Packaging, installation and update

### 18.1 Release contents

Each Control Center release SHALL include:

- self-contained win-x64 WPF application;
- pinned elba_control and required elba_ehs client/runtime modules;
- contracts/v3 schema bundle and compatibility manifest;
- source manifest;
- dependency lock files and SBOM;
- build provenance with compiler/SDK/runtime identities;
- executable and member SHA-256 manifest;
- release signature and signer chain;
- license/notices;
- protocol/schema compatibility matrix;
- smoke-test and rollback metadata.

The executable MUST be signed for release. A source inventory or local install receipt alone is not reproducible-build attestation.

### 18.2 Side-by-side installation

Round 2 SHALL produce an installable successor candidate and rehearse side-by-side install, uninstall and rollback only under an isolated staging root inside the Round-2 workspace. The rehearsal SHALL use a non-production product/version directory and a staging-only selection pointer. It SHALL NOT install into any production product root, overwrite `HWS/apps/HWSControlCenter/current` or any previous executable, change a production application/runtime pointer, or activate the candidate during development or qualification.

Production installation, production pointer switching and activation require the separately resolved `A0_ACTIVATION_AUTHORIZED` gate for the exact baseline, migration, runtime, UI and production destinations. If that gate is absent, unresolved, or not authorized in the current round, all three operations remain fail-closed and unperformed. Only after `A0_ACTIVATION_AUTHORIZED` is effective does the production procedure use:

1. verify signed installer and manifest;
2. install into a new immutable version directory;
3. run offline identity/protocol/schema/write-boundary smoke tests;
4. start against read-only production projections;
5. record install evidence;
6. atomically switch a separately governed application pointer; and
7. retain the prior version for rollback.

The isolated Round-2 rehearsal rolls back only its staging selection pointer and removes only the staged candidate installation. After a separately authorized production activation, rollback switches only the governed production application pointer and local compatible settings. Neither form of rollback rewrites HWS, Actual, Canon, EHS or Governance data.

### 18.3 Update boundaries

The updater MAY update Control Center binaries, its bundled control-plane modules and contracts when the signed release manifest authorizes them. It MUST NOT:

- patch production HWS/EHS/Canon/Governance content;
- change trust roots through an ordinary application update;
- migrate domain objects silently;
- discard incompatible local settings without export; or
- activate a release lacking separate deployment authority.

Settings migrations are versioned, GUI-local, reversible and receipt-bearing. Domain schema migration belongs to separately governed migration tooling.

## 19. Exact Round-2 module layout

### 19.1 Shared contracts

The tree below is the GUI-consumed subset of the normative shared catalog in the Round-2 Blueprint; filenames and semantics are identical to that catalog. `Observation` and `HarmProcess` use the canonical `world/` schemas, while `EvidenceAdmission` is EHS-owned. No GUI-facing component defines a duplicate domain schema.

~~~
contracts/v3/
  README.md
  schema_catalog.json
  object-envelope.schema.json
  integrated_baseline_manifest.schema.json
  protocol/
    route-catalog.json
    client-hello.schema.json
    server-hello.schema.json
    request.schema.json
    response.schema.json
    event-notification.schema.json
    error-descriptor.schema.json
    error-code-catalog.json
  identity/
    typed-ref.schema.json
    component-identity.schema.json
    principal-identity.schema.json
    branch-identity.schema.json
  status/
    historical-instant.schema.json
    multi-clock-set.schema.json
    lane-frontier.schema.json
    project-status-snapshot.schema.json
    stale-declaration.schema.json
    staleness-assessment.schema.json
  authority/
    authority-envelope.schema.json
    permission-decision.schema.json
    signed-envelope.schema.json
    capability-grant.schema.json
    authorization-decision.schema.json
    authority-resolution-result.schema.json
    write-boundary.schema.json
    signature-envelope.schema.json
    trust-policy.schema.json
    trust-root-update-envelope.schema.json
    supersession-edge.schema.json
    trust-binding.schema.json
    signature-test-vectors.json
  qualification/
    qualification-profile.schema.json
    qualification-envelope.schema.json
    qualification-candidate.schema.json
  operation/
    command-envelope.schema.json
    command-result.schema.json
    audit-receipt.schema.json
    write-plan.schema.json
  proposal/
    proposal-envelope.schema.json
    resolution-change-proposal.schema.json
    entity-change-proposal.schema.json
    branch-intervention-proposal.schema.json
  canon/
    canon-decision.schema.json
    canon-admission-record.schema.json
  world/
    world-summary.schema.json
    region-resolution.schema.json
    entity-summary.schema.json
    entity-detail.schema.json
    state-fact.schema.json
    lifecycle-lineage.schema.json
    agency-episode.schema.json
    belief-state.schema.json
    memory-state.schema.json
    relationship-view.schema.json
    decision-policy.schema.json
    decision-trace.schema.json
    political-facets.schema.json
    timeline-event.schema.json
    causal-edge.schema.json
    path-dependence-carrier.schema.json
    branch-summary.schema.json
    uncertainty.schema.json
    access-event.schema.json
    observation.schema.json
    harm-process.schema.json
  ehs/
    research-charter.schema.json
    research-question.schema.json
    activity-plan.schema.json
    agent-identity.schema.json
    agent-run.schema.json
    source-family.schema.json
    source-instance.schema.json
    evidence-admission.schema.json
    evidence-item.schema.json
    citation.schema.json
    hypothesis.schema.json
    claim.schema.json
    claim-evidence-link.schema.json
    claim-dependency.schema.json
    causal-explanation.schema.json
    counterfactual-comparison.schema.json
    review-submission.schema.json
    review-assignment.schema.json
    independence-assessment.schema.json
    review-report.schema.json
    adjudication.schema.json
    synthesis.schema.json
    revision.schema.json
    product.schema.json
    revision-impact.schema.json
    harm-representation.schema.json
  fixtures/
    valid/
    invalid/
    compatibility/
~~~

### 19.2 Python control plane

~~~
src/python/elba_control/
  __init__.py
  server.py
  authority/
    __init__.py
    resolver.py
    models.py
  protocol/
    framing.py
    messages.py
    handshake.py
    routes.py
    errors.py
    error_catalog.py
  queries/
    project_status.py
    component_identity.py
    hws.py
    world.py
    entity.py
    timeline.py
    branch.py
    proposal.py
    ehs.py
    governance.py
    qualification.py
    provenance.py
  commands/
    operations.py
    canon_delivery.py
    ehs_gateway.py
    governance_package.py
    proposal_gateway.py
    export.py
  security/
    authorization.py
    independence.py
    signatures.py
    trust_store.py
    write_boundary.py
  status/
    reducer.py
    clocks.py
    staleness.py
  integrity/
    manifests.py
    references.py
    canon_binding.py
    component_attestation.py
  adapters/
    world_runtime.py
    hwsctl.py
    tranchectl.py
    ehs.py
    actual_store.py
    canon_store.py
    governance_store.py
    qualification_store.py
    json_projection.py
  audit/
    receipts.py
    append_log.py
  exports/
    evidence_bundle.py
~~~

### 19.3 .NET WPF application

~~~
src/dotnet/ElbaWorld.ControlCenter/
  ElbaWorld.ControlCenter.sln
  src/ElbaWorld.ControlCenter/
    App.xaml
    App.xaml.cs
    Shell/
      ShellWindow.xaml
      ShellWindow.xaml.cs
      ShellViewModel.cs
      NavigationRegistry.cs
    Views/
      OverviewView.xaml
      OperationsView.xaml
      WorldExplorerView.xaml
      EntityExplorerView.xaml
      TimelineCausalityView.xaml
      BranchUncertaintyView.xaml
      SourcesObservationsView.xaml
      ResearchClaimsView.xaml
      ReviewProductsView.xaml
      GovernanceQualificationView.xaml
      ProvenanceIntegrityView.xaml
      DiagnosticsSettingsView.xaml
    ViewModels/
      ViewModelBase.cs
      OverviewViewModel.cs
      OperationsViewModel.cs
      WorldExplorerViewModel.cs
      EntityExplorerViewModel.cs
      TimelineCausalityViewModel.cs
      BranchUncertaintyViewModel.cs
      SourcesObservationsViewModel.cs
      ResearchClaimsViewModel.cs
      ReviewProductsViewModel.cs
      GovernanceQualificationViewModel.cs
      ProvenanceIntegrityViewModel.cs
      DiagnosticsSettingsViewModel.cs
      Dialogs/
        CommandConfirmationViewModel.cs
        PackageValidationViewModel.cs
        ArtifactVerificationViewModel.cs
        EvidenceAdmissionViewModel.cs
        ResearchQuestionViewModel.cs
        ActivityPlanViewModel.cs
        AgentRunProvenanceViewModel.cs
        EvidenceItemViewModel.cs
        CitationBindingViewModel.cs
        CausalExplanationViewModel.cs
        CounterfactualComparisonViewModel.cs
        ProposalDetailViewModel.cs
        ReviewAssignmentViewModel.cs
        IndependenceAssessmentViewModel.cs
        ReviewReportViewModel.cs
        AdjudicationViewModel.cs
        SynthesisWorkbenchViewModel.cs
        RevisionWorkbenchViewModel.cs
        RevisionImpactViewModel.cs
        PermissionDecisionViewModel.cs
        ErrorDetailViewModel.cs
    Services/
      Contracts/
      Transport/
        ControlPlaneClient.cs
        ProtocolHandshake.cs
        FrameCodec.cs
      Navigation/
      Presentation/
    Models/
      Generated/
      Presentation/
    Controls/
      LaneRibbon.xaml
      ArtifactRefLink.xaml
      IntegrityBadge.xaml
      PermissionBadge.xaml
      LoadStatePanel.xaml
      CausalGraph.xaml
      ResolutionMatrix.xaml
    Accessibility/
    Localization/
      Strings.en-US.resx
      Strings.zh-CN.resx
    Themes/
  tests/
    ElbaWorld.ControlCenter.UnitTests/
    ElbaWorld.ControlCenter.ContractTests/
    ElbaWorld.ControlCenter.AccessibilityTests/
    ElbaWorld.ControlCenter.IntegrationTests/
~~~

### 19.4 Dependency direction

The tracked installer and isolated rehearsal paths are:

~~~
packaging/windows/
  ElbaWorld.ControlCenter.Installer.wixproj
  Package.wxs
  build_installer.ps1
  verify_installer.ps1
runtime/scratch/install-rehearsal/   # ignored disposable staging only
~~~

Every .NET project carries a tracked `packages.lock.json`; root `global.json` and `Directory.Packages.props` pin the SDK and centralized package versions. Installer build and rehearsal use the same locked dependency closure as the application and never select a production product without exact A0 authority.

Allowed dependency direction:

~~~
WPF Views -> ViewModels -> C# service contracts -> ControlPlaneClient
ControlPlaneClient -> contracts/v3 generated models
elba_control protocol -> application query/command handlers
handlers -> safety services -> ports/adapters
elba_control EHS adapter -> elba_ehs public application API
~~~

Forbidden dependencies:

- View/ViewModel -> filesystem/process/JSON parser;
- EHS -> HwsctlAdapter or TranchectlAdapter;
- query handler -> command handler;
- Canon delivery -> trust-store mutation;
- legacy adapter -> in-place legacy artifact mutation;
- generated model -> presentation framework; and
- GUI local settings -> domain authority or status resolution.

## 20. Tests and acceptance criteria

All tests SHALL run against synthetic fixtures or isolated temporary roots. No test in the Round-2 repository may point a writable adapter at production D:\ELBA_WORLD roots. Simulation, official run, Canon commit and qualification are not Round-1 acceptance activities.

### 20.1 Navigation, clocks and identity

| Test ID | Acceptance criterion |
|---|---|
| GUI-NAV-001 | Every navigation node opens the specified ViewModel and route without direct filesystem access. |
| GUI-NAV-002 | Every entity/event/claim/submission/product/qualification detail can copy an immutable deep link containing ID and resolved revision. |
| GUI-NAV-003 | Ambiguous current revision opens a chooser and never silently selects by filename/time. |
| GUI-CLK-001 | Fixture simultaneously displays Actual 1891-08, Canon 1891-02, EHS February and TERMINAL_PASS/canon_granted=false in separate tiles. |
| GUI-CLK-002 | No serialized ProjectStatusSnapshot or ViewModel exposes current_month. |
| GUI-CLK-003 | A stale March-NOT_EXECUTED assertion remains visible as historical/stale and does not override August Actual. |
| GUI-CLK-004 | Missing EHS cutoff does not fill from Canon or Actual. |
| GUI-CLK-005 | Architecture, qualification-by-profile, publication/product and displayed Control Center states render as separate typed status projections and never replace or merge any historical lane clock. |
| GUI-ID-001 | Source/runtime hash mismatch displays DRIFTED and disables only actions whose policy requires exact identity. |
| GUI-ID-002 | A qualified predecessor plus byte-different live subject is not displayed as a qualified successor. |
| GUI-ID-003 | Path-equal but hash-different artifacts remain separate revisions. |

### 20.2 HWS/EHS separation

| Test ID | Acceptance criterion |
|---|---|
| GUI-HWS-EHS-001 | Given EHS unavailable and valid HWS admission inputs, the HWS run request remains enabled/allowed according to the backend HWS decision. |
| GUI-HWS-EHS-002 | Given EHS active but HWS authority missing, the run request is denied; EHS status does not override it. |
| GUI-HWS-EHS-003 | Static dependency test proves src/python/elba_ehs imports neither HwsctlAdapter nor TranchectlAdapter. |
| GUI-HWS-EHS-004 | Capability test proves an EHS Agent token cannot dispatch, stop, reroll or branch an HWS execution. |
| GUI-HWS-EHS-005 | EHS failure changes only EHS/historiography load states and never the HWS admission object. |
| GUI-HWS-EHS-006 | Any rule named EHS_DEPENDENCY_FOR_EXECUTION_PROHIBITED causes test failure before release. |

### 20.3 Canon and package trust

| Test ID | Acceptance criterion |
|---|---|
| GUI-CANON-001 | Two same-month alternate runs exist; admission of run A never marks run B Canon. |
| GUI-CANON-002 | Exact signed decision, branch, realization, run and checkpoint hashes produce CANON_VERIFIED. |
| GUI-CANON-003 | target_month <= canon_frontier with no admission produces UNBOUND_TO_CANON. |
| GUI-CANON-004 | Correct month and run ID but wrong output checkpoint hash produces CANON_BINDING_INVALID. |
| GUI-CANON-005 | Correct hashes on a different branch produce CANON_BINDING_INVALID. |
| GUI-CANON-006 | Superseded admission is historical and links the successor; it is not current Canon. |
| GUI-AUTH-001 | Invalid signature rejects a package with zero domain writes and a receipt. |
| GUI-AUTH-002 | Untrusted/expired/revoked signer rejects with its exact code and zero writes. |
| GUI-AUTH-003 | Canon package attempting trust-root, authority, qualification, controller, latch or run-root mutation is wholly rejected. |
| GUI-AUTH-004 | Unknown Canon config key is rejected rather than ignored. |
| GUI-AUTH-005 | Package path traversal, link, duplicate normalized name or undeclared member is rejected in staging. |
| GUI-AUTH-006 | Package bytes changed after validation invalidate confirmation and commit. |
| GUI-AUTH-007 | Expected checkpoint/frontier changed after validation yields SNAPSHOT_STALE and zero writes. |
| GUI-AUTH-008 | Commit writes only the signed write plan and emits before/after refs. |

### 20.4 Permissions, review and EHS

| Test ID | Acceptance criterion |
|---|---|
| GUI-PERM-001 | No role label without a valid CapabilityGrant enables a command. |
| GUI-PERM-002 | Expiry, revocation, branch/scope mismatch and excess delegation each deny independently. |
| GUI-PERM-003 | Unassigned authority profile yields UNASSIGNED_PROFILE and no generic override. |
| GUI-PERM-004 | When local evidence cannot reconcile possible external authority, the projection and UI return EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED, fail the privileged action closed and never render “authority does not exist.” |
| GUI-PERM-005 | Fixtures for EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED, NO_EFFECTIVE_LOCAL_AUTHORITY and NOT_AUTHORIZED_IN_CURRENT_ROUND remain three distinct wire/presentation states with their exact evidence boundary and no cross-state inference. |
| GUI-EHS-001 | Submitter/author cannot be assigned as independent reviewer under a separating profile. |
| GUI-EHS-002 | Prompt/persona/model-temperature change alone fails structural independence. |
| GUI-EHS-003 | Review report binds the sealed submission hash; changed submission yields SUBMISSION_CHANGED. |
| GUI-EHS-004 | Reviewer cannot rewrite claim or product content through review submission. |
| GUI-EHS-005 | Agent-derived material claim without provider/model/tool/input provenance cannot enter official/public review. |
| GUI-EHS-006 | Researcher role alone cannot admit evidence or publish a product. |
| GUI-EHS-007 | Publication Authority cannot grant Canon or execution authority. |
| GUI-EHS-008 | Changed evidence marks material dependent claims stale and policy-governed products suspended. |
| GUI-EHS-009 | Broken citation prevents official/public release and exposes the reverse dependency path. |
| GUI-EHS-010 | Any shared mutable conversation, hidden scratch state or mutable working memory between submitter and reviewer makes IndependenceAssessment FAIL, even when prompts or role labels differ. |
| GUI-EHS-011 | Reviewer use of supplemental evidence not content-bound to the frozen packet and access log is rejected; the sealed submission and prior assessment remain unchanged. |
| GUI-EHS-012 | ResearchQuestion create, decompose, revise and status-transition operations create immutable refs/receipts, preserve parent/child lineage and never imply evidence or claim admission. |
| GUI-EHS-013 | ActivityPlan with an unbound input, unpermitted tool, absent capability, invalid budget or missing review requirement is rejected before Agent activity submission. |
| GUI-EHS-014 | A valid ActivityPlan produces a distinct AgentRun with exact plan/input/tool/output hashes; a retry creates a new attempt and never overwrites the prior run. |
| GUI-EHS-015 | CausalExplanation and CounterfactualComparison retain rivals, counter-evidence, branch/model identities, sensitivity and claim ceilings through seal/review. |
| GUI-EHS-016 | Synthesis and Revision workbenches preserve contested claims/dissent, create immutable successors and display the full transitive RevisionImpact before re-seal or publication. |
| GUI-HARM-001 | Harm-bearing official/public action with no accountable-owner profile fails closed. |
| GUI-HARM-002 | Harm screen has no score, leaderboard, reward or game-style optimization control. |

### 20.5 Write boundaries, errors and audit

| Test ID | Acceptance criterion |
|---|---|
| GUI-WB-001 | Filesystem monitor proves GUI process writes only GUI-local roots and explicit exports. |
| GUI-WB-002 | Canon/EHS/Governance gateways cannot resolve a target outside their named roots. |
| GUI-WB-003 | Symlink/reparse/path traversal escape is rejected before write. |
| GUI-WB-004 | Dry-run validation produces zero domain writes. |
| GUI-WB-005 | A failed atomic commit leaves protected pre-state hashes unchanged. |
| GUI-PROP-001 | Every proposal command resolves to exactly one closed payload schema, handler and logical kind partition. |
| GUI-PROP-002 | Command/payload-kind/store mismatch returns `reason_key=PROPOSAL_KIND_MISMATCH` and `code=EW-SCHEMA-422-PROPOSAL_KIND_MISMATCH`, and produces zero writes in every proposal and runtime/domain store. |
| GUI-PROP-003 | Proposal revision binds the exact predecessor and base snapshot; successful create/revise changes only its append-only proposal partition and creates no entity, resolution transition, branch or realization. |
| GUI-ERR-001 | UNKNOWN, PARTIAL, STALE, RESTRICTED and ERROR are never rendered as READY/PASS/CANON/QUALIFIED. |
| GUI-ERR-002 | Service failure preserves readable independent lanes and marks missing sections. |
| GUI-ERR-003 | Error detail includes canonical EW wire code, mapped reason_key, source/ref, as-of, receipt and allowed next action. |
| GUI-ERR-004 | Every emitted EW wire code and every GUI reason_key resolves bidirectionally through error-code-catalog.json; generated C# and Python enums are identical and an unmapped value fails contract validation. |
| GUI-AUDIT-001 | One correlation ID links UI request, authorization, validation, gateway, controller job and receipt. |
| GUI-AUDIT-002 | Receipt contains exact component/runtime/authority/input/write-plan identities and no credentials. |
| GUI-AUDIT-003 | Clearing GUI logs/cache cannot delete domain receipts. |

### 20.6 Accessibility, protocol and packaging

| Test ID | Acceptance criterion |
|---|---|
| GUI-A11Y-001 | Keyboard-only user completes package validation, evidence review and status inspection. |
| GUI-A11Y-002 | Screen reader announces lane names, distinct clocks, status, load changes and command outcomes. |
| GUI-A11Y-003 | Status remains distinguishable in grayscale/high contrast and without icons. |
| GUI-A11Y-004 | 200% text scaling has no clipped primary command or evidence link. |
| GUI-A11Y-005 | Map/causal/resolution visualizations provide equivalent table/text views. |
| GUI-PROTO-001 | Unsupported contract/protocol version fails handshake before commands are enabled. |
| GUI-PROTO-002 | Oversized/malformed frame terminates the session with zero domain writes. |
| GUI-PROTO-003 | Module-origin drift is visible and disables affected commands. |
| GUI-PROTO-004 | CommandEnvelope round-trips requested_action, idempotency_key, principal/session, parameters_sha256 and confirmation_token; changed parameters/state/session under the same key/token returns CONFLICT with zero writes. |
| GUI-PROTO-005 | The route catalog contains exactly one deterministic mapping for every Section 12.1 query operation and Section 13.3 command type; every convenience alias reaches the same handler and authorization path. |
| GUI-UPD-001 | Release package manifest, executable signature, SBOM and build provenance verify. |
| GUI-UPD-002 | In an isolated Round-2 staging root, the successor candidate installs and uninstalls side-by-side without writing a production product root, changing a production pointer, or overwriting current v1.2.0 or previous versions. |
| GUI-UPD-003 | Staging rollback changes only the staging selection pointer/settings and removes only the staged candidate; a synthetic `A0`-authorized production-procedure fixture, executed entirely within isolated staging, proves the governed pointer-only rollback contract while all domain hashes remain unchanged. |
| GUI-UPD-004 | Ordinary update package cannot mutate trust roots or production domain artifacts. |
| GUI-UPD-005 | Without an effective `A0_ACTIVATION_AUTHORIZED` decision, production installation, production pointer switching and activation are each rejected with zero production writes. |

### 20.7 End-to-end acceptance

| Test ID | Acceptance criterion |
|---|---|
| GUI-E2E-001 | Start with the reconciled multi-clock fixture, inspect component drift, validate a synthetic run package with EHS offline and receive an HWS admission decision without executing it. |
| GUI-E2E-002 | Validate a synthetic signed Canon delivery, inspect exact decision/run/checkpoint/branch binding and write plan, then dry-run with zero writes. |
| GUI-E2E-003 | Reject a malicious Canon package that attempts CanonDelivery trust-root rebinding and prove every protected hash unchanged. |
| GUI-E2E-004 | Create a synthetic Charter and decomposed ResearchQuestion, validate an ActivityPlan, capture AgentRun/Observation/EvidenceItem/Citation, create Claim/CausalExplanation/CounterfactualComparison, seal the exact bundle, reject mutable-context and unlogged-evidence reviewers, accept a structurally independent reviewer, adjudicate, synthesize, create an immutable Revision, preview/record dependency impact and trace the Product to sources. |
| GUI-E2E-005 | Revoke one evidence revision and observe transitive stale/suspend state through claim, review and product graphs. |
| GUI-E2E-006 | Run the application with Canon service unavailable and verify Actual/HWS and read-only world navigation remain independently usable. |

### 20.8 Release acceptance gate

READY_FOR_ROUND2_COMPLETE_IMPLEMENTATION means all modules and tests in this specification are authorized development scope in the isolated repository. A successor build is not deployable until:

- every mandatory test above passes;
- contract schemas and compatibility fixtures pass in Python and .NET;
- signed build/release provenance is complete;
- independent security/write-boundary review passes;
- the applicable exact component qualification profiles are created and satisfied by scope-correct authority;
- operational role/profile assignments needed for activation are supplied or affected actions remain fail-closed;
- `A0_ACTIVATION_AUTHORIZED` is separately resolved before any production installation, production pointer switch or activation; and
- no production artifact was mutated during development/acceptance.

## 21. Compatibility and migration constraints

1. Existing HWS 3.5.0, hwsctl/tranchectl, official runs, checkpoints and current Control Center are read-only legacy subjects.
2. Legacy adapters SHALL preserve source path, byte hash, schema inference and interpretation status in every projection.
3. A missing legacy field becomes null/UNKNOWN with a reason; adapters SHALL not invent world, authority, Canon, EHS or lineage facts.
4. Existing EHS 1.0.0, Source Ecology and EHRP are imported as methodology/research evidence with exact hashes. They are not misrepresented as a resident EHS Agent runtime.
5. Legacy string references remain UNRESOLVED_LEGACY_REF until content-bound.
6. Legacy month/file Canon labels are compatibility evidence only. They do not populate CanonAdmissionRecord.
7. Existing qualification artifacts retain their exact original subject/profile/scope. No successor qualification is inherited.
8. Actual-to-successor world migration, if later authorized, is append-only and creates source-to-target hash lineage; it never edits the original checkpoint.
9. No automated cleanup, archive, removal or quarantine action is part of this specification.

## 22. Completion and readiness classification

This specification resolves the GUI and GUI-facing control-plane behavior needed for complete Round-2 implementation without reopening architecture decisions. It explicitly closes the required engineering contract for:

- independent multi-lane state-clock presentation;
- exact component and immutable object identities;
- HWS/EHS execution independence;
- exact signed Canon decision/run/checkpoint/branch binding;
- hardened CanonDelivery trust separation;
- default-deny non-transitive permissions;
- structurally independent EHS review;
- claims, revision dependencies and harm governance;
- exact screens, navigation, ViewModels, services, commands and write boundaries;
- error/empty/degraded behavior;
- audit, accessibility, packaging/update and acceptance tests; and
- isolated successor implementation paths.

Unassigned operational offices, claim/publication profiles, harm ownership appointments and qualification results remain activation gates. They do not require an incomplete implementation: the complete implementation SHALL represent them explicitly and fail affected governed actions closed.

**Readiness classification:** READY_FOR_ROUND2_COMPLETE_IMPLEMENTATION  
**Remediation status:** NO REMEDIATION PERFORMED
