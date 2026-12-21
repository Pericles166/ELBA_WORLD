# SR6 Canon Ingestion Plan

Status: minimum integration implemented; full historical conversion deferred  
Date: 2026-09-08  
Authority ceiling: nonofficial development only

## 1. Goal and non-goals

The goal is to let the runtime load a deterministic 1891-01-01 historical
world package while preserving the existing runtime, Canon immutability, and
the distinctions between Canon, Actual/model realization, mechanical identity,
and EHS evidence.

This phase does not redesign the historical model, import the complete HWS
world, connect EHS, change Canon, or declare an official simulation.

## 2. Target pipeline

    Old Asset
      - frozen Canon and boundary constraints
      - detached authority and integrity sidecars
      - HWS Day-0 Actual realization
      - identity/ontology/institution registries
      - EHS evidence-boundary schemas
             |
             v
    Conversion Layer
      1. content allowlist and archive preflight
      2. authority-chain resolver
      3. strict source-schema validation
      4. temporal and identity reconciliation
      5. deterministic field mapping
      6. unknown/provenance/conversion ledger
      7. compatibility projection
             |
             v
    Runtime Scenario Package
      - immutable manifest
      - validated InitialState payload
      - conversion contract
      - closed source references
      - explicit zero-authority boundary
      - scenario digest binding
      - deterministic WorldTrace

The implemented minimum starts at a prevalidated SR1 InitialState rather than
opening the large source archives. This is deliberate: archive ingestion and
full 64-country/233-actor conversion require a separate reviewable converter.

## 3. Input contracts

| Input | Accepted format | Required identity | Role |
|---|---|---|---|
| Foundational Canon | UTF-8 Markdown plus boundary JSON inside hash-bound accepted archive | Container SHA-256 and member SHA-256 | Normative constraints and frozen boundary assertions |
| Authority layer | JSON/Markdown detached sidecars | Exact target package/version/hash and supersession chain | Determine source status without promoting it |
| Day-0 realization | HWS-STATE-3.5 JSON | SHA-256 7516a2079050c2e5044c00bf2afc9209f162bea9cf28e07233d2632de5340ecd and bound realization/seed/registry identities | Candidate numeric/model state |
| HWS launch/capability package | ZIP plus detached manifest | Package SHA-256, per-member hash, CRC, count and size | Schemas, registries, configuration, optional payload |
| V3 mapping | ELBA-V3-EUROPE1890-LEGACY-ID-MAP-1 JSON | Protected baseline revision and file SHA-256 | Mechanical identity translation |
| EHS | Versioned JSON schemas, pointers, policy documents | Active pointer plus manifest/hash evidence | Evidence and writing-boundary annotations only |
| Runtime package | ELBA-SR6-HISTORICAL-WORLD-PACKAGE/1 JSON | Canonical content SHA-256 | Loader-facing immutable envelope |

Paths outside the package are provenance hints, not loader read instructions.
The current loader either selects the single allowlisted built-in InitialState
or a regular package-relative file contained beneath the package root.
An external candidate scenario may select only a canonical path contained in
its own scenario bundle; absolute and parent-relative package references are
rejected. Operators can inspect an arbitrary package path explicitly with the
world-package command without making an untrusted scenario a filesystem probe.

## 4. Output contract

The implemented output schema is
schemas/elba-sr6-historical-world-package.schema.json. Its exact top-level
fields are:

| Field | Rule |
|---|---|
| schema / schema_version | Fixed to ELBA-SR6-HISTORICAL-WORLD-PACKAGE/1 and 1.0.0 |
| package_id / title | Non-empty stable identity and descriptive title |
| effective_date | Exactly 1891-01-01 |
| source_cutoff | Exactly 1890-12-31T23:59:59 |
| classification | CANON_INTEGRATION_CANDIDATE_NONOFFICIAL |
| official | Must be false |
| authority | actual=false, canon=false, publication=false, grants=[] |
| initial_state | Allowlisted runtime resource or safe package-relative payload, with schema/ID/SHA-256 |
| conversion | Exact adapter/input/output/profile/unknown/authority-effect contract |
| source_assets | Sorted unique source references exactly closing over payload provenance |
| warnings | Non-empty limitations and authority warnings |
| digest | Lowercase SHA-256 of canonical JSON excluding digest |

Unknown fields, duplicate keys, non-finite numbers, unsafe paths, mismatched
digests, mismatched dates, payload/provenance drift, and any authority grant
fail closed.

## 5. Schema mapping

| Old asset field/domain | Conversion rule | Runtime destination | Authority/unknown rule |
|---|---|---|---|
| Canon snapshot/id, status labels, invariants, explicit absences, open evidence | Validate and record as constraints; never synthesize missing numerics | Package source binding, warnings, future constraint ledger | Preserve original status exactly; Canon constrains but does not make output official |
| Canon snapshot time / next simulation date | Normalize under a declared time rule | source_cutoff / effective_date | Must equal Day 0 / Day 1 boundary |
| HWS structural/countries | Full phase: deterministic country-field map with source JSON pointers | Versioned InitialState country projections | Values remain Actual/model-derived, never Canon |
| HWS actors and agency | Reconcile runtime actor identity and lifecycle; validate 233-object closure | Versioned actor state payload | No default actor creation; unknown/absent/lifecycle distinctions survive |
| HWS economy/military/diplomacy | Map only declared qualified fields with units and transforms | Typed numeric projections plus conversion ledger | QUALIFIED_UNKNOWN cannot become zero |
| Population/political order/causal mechanisms | Bind model version and transform; do not infer historical facts from generic code | Later extension payload, not current checkpoint fields | Explicit model-risk and attribution limitations |
| Entity identity/ontology/institution registries | Exact ID lookup; declare composite/registry-only handling | Stable actor/country/institution IDs | 64, 68, 233, 248, and 45 universes remain distinct |
| V3 legacy ID map | Mechanical lookup only | Runtime-compatible IDs | No historical authority effect |
| Existing SR1 InitialState | Verify schema, ID, digest, dates, source closure | Current candidate package payload | Retains DERIVED_NONOFFICIAL classification |
| Existing SR1 projection | Execute ELBA-SR6-SR1-COMPATIBILITY/1 and compare byte-for-value with established projection | Scenario world/actor numeric maps | Five-actor limitation declared; no second historical model |
| EHS source ecology / EHRP | Future admission adapter after simulation output exists | Observation metadata only | Must not alter world state; trace expectation is not evidence |
| Runtime trace/checkpoint | Existing deterministic execution and commitment logic | WorldTrace and Observation Package | Diagnostic only; raw/private state stays behind writing firewall |

## 6. Validation gates

### Gate A: immutable source identity

- Resolve a source only by an approved package/member identity.
- Verify whole-artifact SHA-256 before reading members.
- Verify detached manifests and every selected member SHA-256.
- Reject ambiguous duplicate versions or mirrors; never select by mtime.

### Gate B: safe parsing and archives

- UTF-8 JSON object only; reject duplicate keys, NaN, Infinity, unknown fields,
  invalid types, booleans-as-numbers, and noncanonical dates.
- For archives, reject absolute/parent paths, drive prefixes, symlink/reparse
  escapes, duplicate member names, encrypted entries, size/count/ratio limit
  breaches, CRC/hash mismatch, and unmanifested selected content.
- Treat large seed integers as exact integers or canonical strings.

### Gate C: authority

- Resolve author direction, adjudication, acceptance, corrective addendum, and
  selected artifact identity as a chain.
- Keep source authority and generated-artifact authority separate.
- Runtime package authority is always actual=false, canon=false,
  publication=false, grants=[], authority_effect=NONE.
- A filename, internal “official” label, terminal test result, or accepted
  Actual realization cannot grant Canon.

### Gate D: time

- Canon source period ends at 1890-12-31.
- Payload source time is 1890-12-31T23:59:59.
- Runtime effective date is 1891-01-01.
- Reject future-derived initialization and normalize legacy T24:00 only through
  an explicit reviewed rule.

### Gate E: identity and coverage

- Validate each expected universe independently: 64 structural countries,
  68 ontology actors, 233 realized runtime actors, 248 identities, and
  45 institutions.
- Reconcile GER_CONF/ITA_CONF composites and ARG/BIH_PROT registry-only cases
  explicitly.
- Produce a coverage report; do not silently drop, merge, or invent entities.

### Gate F: mapping and uncertainty

- Every generated field has source artifact, source pointer, transform ID,
  value classification, and output pointer.
- Preserve OPEN_EVIDENCE, QUALIFIED_UNKNOWN, explicit absence, not-applicable,
  and initialization sentinel as different states.
- Units, scale, bounds, enumeration, lifecycle, and cross-field constraints are
  validated before compatibility projection.

### Gate G: deterministic packaging

- Canonical UTF-8 JSON uses sorted keys, compact separators, no NaN/Infinity,
  and a documented number policy.
- Source references are unique and sorted.
- Package digest excludes only its digest field.
- The scenario binds package ID and digest; checkpoints continue to bind the
  scenario digest without changing the established SR1 checkpoint schema.

### Gate H: runtime regression

- Original sr0-1891 and sr1-1891 content digests stay unchanged.
- Same package bytes produce the same package digest independent of JSON key
  order or manifest path.
- Continuous and pause/resume candidate executions produce identical
  scientific state and committed journals.
- Completion produces authenticated WorldTrace and Observation Package.

### Gate I: protected-source invariance

- Re-hash selected Canon/HWS/V3 sources after tests.
- No write is allowed outside SIMULATION_RUNTIME_2026_09.
- No source extraction is performed into a protected tree.

## 7. Authority boundary

| Layer | May assert | Must not assert |
|---|---|---|
| Frozen Foundational Canon | Frozen historical/boundary statements within its scope | Runtime correctness, complete numeric world state, official run |
| Accepted Day-0 Actual realization | Identity of the accepted model realization | Canon truth or publication authority |
| HWS mechanism/capability | Qualified model behavior and package integrity | Historical truth for every value |
| V3 engineering mapping | Mechanical compatibility | Historical meaning or Canon |
| EHS | Evidence admission, horizon, source ecology, writing firewall | World-state mutation or simulation authority |
| SR6 converter/package | Deterministic transformation and provenance closure | Actual, Canon, publication, or official simulation |
| WorldTrace/Observation/Writing | Nonofficial diagnostic observation/draft | Historical evidence or official history |

Canon is always read-only. Conversion creates a new nonofficial artifact; it
does not alter, supersede, annotate in place, or extend Canon.

## 8. Implemented minimum integration

| Component | Implementation |
|---|---|
| Package loader/model | src/elba_simulation_runtime/canon_package.py |
| Compatibility layer | src/elba_simulation_runtime/compatibility.py |
| JSON schema | schemas/elba-sr6-historical-world-package.schema.json |
| Built-in candidate package | resources/world_packages/europe-1891-01-01-canon-candidate.json |
| Test fixture | tests/fixtures/sr6/world-package/manifest.json |
| Additive scenario | resources/scenarios/sr1-1891-canon-candidate.json |
| CLI inspection | elba world-package [source] [--json] |
| Integration/regression tests | tests/test_sr6_canon_integration.py |

Current identities:

- InitialState SHA-256:
  a12da31ea83c3ecb782d2b62a8893079bb4b997b88653a085b9c8a8c50dd6ffd
- candidate package SHA-256:
  596cab8d0edb8c750e402d215d606eee813c88cff1b076f110a593b6b0a507ac
- candidate scenario SHA-256:
  9b66ee5c0314dc8abb7e525375045eb93130b180f51e70a2067077ec3fee348e

The loader accepts the built-in package, an explicit manifest, or a directory
containing manifest.json. Runtime-resource bindings are allowlisted; local
payloads must remain inside the resolved package root. The package is immutable
in memory, source-provenance-closed, exact-field validated, and transitively
bound into the scenario digest.

Scenario.to_dict() is the established materialized identity/output form; it is
not the source-manifest serializer consumed by load_scenario(). That inherited
API distinction is unchanged in SR6 and should be split into explicit APIs in a
future compatibility revision rather than changing current digest bytes.

## 9. Validation evidence

Final verification on 2026-09-08 produced:

| Check | Result |
|---|---|
| Pre-change full suite | 109 passed |
| Final full suite | 134 passed in 10.62 seconds |
| SR6-focused suite | 25 passed |
| Legacy scenario identity | sr0-1891 = 3ccb6ede1e17b6a09df111598ee2d0b56eed4e2426548419c30ed98105532e4d; sr1-1891 = cb32ddc262b2b80098abb54192eb10559b61be9b782d8aa1ace3b2fa7c297c8b |
| New identities | package = 596cab8d0edb8c750e402d215d606eee813c88cff1b076f110a593b6b0a507ac; scenario = 9b66ee5c0314dc8abb7e525375045eb93130b180f51e70a2067077ec3fee348e |
| Determinism | Key-order-independent package identity and continuous versus pause/resume scientific state/journals passed |
| Trace boundary | Candidate completion generated authenticated WorldTrace and Observation Package |
| Installed CLI smoke | Two daily ticks completed through .venv\Scripts\elba.exe using sr1-1891-canon-candidate |
| Built wheel | dist/elba_simulation_runtime-0.2.0-py3-none-any.whl; SHA-256 14d9f69c3f443f99b36b59566557651484c64a82b4c5038c7acb3db7bfcd95c2 |
| Protected inputs | Capability, Day-0 realization, sealed HWS release, and V3 map hashes matched discovery values after implementation |

The installed smoke artifacts are under
runtime/sr6-installed-validation/runs/installed-candidate. They remain
nonofficial mutable runtime output and are not source assets or Canon.

## 10. Deferred work and exit criteria

### Deferred

- independent authority-chain resolver for nested archives and corrective
  sidecars;
- safe streaming archive reader with resource limits;
- full HWS-STATE-3.5 source validator;
- explicit 64-country/233-actor/248-identity/45-institution mapping registry;
- complete conversion and unknown/provenance ledger;
- reviewed numeric/unit/time normalization;
- HWS agency/lifecycle conformance vectors rather than direct code coupling;
- EHS admission interface for observation products;
- historical calibration/coverage review and licensing decision.

### Required before a full candidate package

1. Freeze the exact source allowlist and authority-sidecar chain.
2. Approve a written entity reconciliation for every universe and special case.
3. Obtain zero silent drops and zero unknown-to-zero conversions.
4. Reproduce identical output digests in two clean conversions.
5. Pass source hash, schema, temporal, archive-safety, mapping, runtime,
   pause/resume, WorldTrace, Observation, and writing-firewall tests.
6. Complete independent historical/model-risk review.
7. Keep the result nonofficial unless a separate authorized governance action
   explicitly changes that status outside this runtime task.

## 11. Recommended next increment

Build a read-only conversion probe that opens only the hash-allowlisted Day-0
realization and detached registries, emits no runtime package, and produces:

- source/authority verification report;
- entity-universe reconciliation report;
- field coverage and unknown-preservation ledger;
- proposed typed InitialState v2 mapping;
- deterministic conversion test vectors.

Only after that probe is reviewed should a full 1891 candidate payload be
materialized. The existing five-actor candidate remains the stable integration
fixture throughout that work.
