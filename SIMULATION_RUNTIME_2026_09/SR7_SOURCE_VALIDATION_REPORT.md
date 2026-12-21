# SR7 Source Validation Report

Status: **NONOFFICIAL AUDIT AND CONVERSION EVIDENCE**  
Audit date: 2026-09-09  
Runtime workspace: `D:\ELBA_WORLD\SIMULATION_RUNTIME_2026_09`  
Source root: `D:\ELBA_WORLD` (read-only for this phase)

## 1. Scope and authority boundary

This report validates the existing ELBA WORLD assets used to construct the SR7 full historical world initialization candidate. It does not redesign the historical model, amend Canon, or grant simulation authority.

The following boundaries are mandatory:

- Foundational Canon, HWS source assets, sealed releases, frozen tags, `FINAL_CLOSURE_2026_09`, and `ENGINEERING_TRANSITION_2026_08` are read-only.
- A source may be authoritative for its own stated purpose without being Canon. In particular, an HWS `Actual` realization is a frozen model realization, not a Canon fact grant.
- Detached acceptance/review/launch documents are authority evidence for the HWS release chain. Their authority does not transfer to an SR7-derived artifact.
- Every SR7 output remains `official=false`, `canon=false`, `publication=false`, with an empty authority-grant list. It must not be described as an official simulation.
- The boundary lift from `1890-12-31T23:59:59` to `1891-01-01` performs no implicit tick and changes no source state value.

No Canon, HWS, frozen baseline, or protected source file was modified during discovery or conversion.

## 2. Validation method

Validation was fail-closed and byte-oriented:

1. Resolve only fixed logical paths below `D:\ELBA_WORLD`.
2. Verify each direct artifact against its allowlisted SHA-256.
3. For ZIP sources, reject duplicate names, absolute paths, drive-qualified paths, `..` traversal, encrypted entries, unsupported entry types, and inventory differences.
4. Verify the archive digest, detached manifest digest, member count, member size, and every member digest before parsing selected members.
5. Parse UTF-8 JSON while rejecting duplicate keys and `NaN`/`Infinity`.
6. Cross-check the four 64-country rosters, referenced actor/person/office/institution IDs, composite-actor policy, and legacy-ID binding.
7. Emit only canonical JSON with sorted keys, no non-finite numbers, explicit provenance, and content digests.

Archive validation result:

| Package | Archive SHA-256 | Detached manifest SHA-256 | Inventory result |
|---|---|---|---|
| Capability candidate v1.3.1 | `f0ac5c258612ae2cdbb14ef8febcd6e33649f7eb557250836ffe7aa9bdd0880d` | `0e5770054558893585913baacc95b856d13420134197608095c1649df588ba77` | 328/328 member hashes and sizes verified; 0 duplicate, missing, extra, or unsafe entries |
| Day-1 launch package v1.0.2 | `46882cbd2ac5af02fde48b4d623765fbd3cf2b367a871eab208a5686b78bbc8c` | `4965f61fa9263eb60ccbcf8bae4d886d86dcdd7d04700b9f49a1b93caddd05c4` | 59/59 member hashes and sizes verified; 0 duplicate, missing, extra, or unsafe entries |

The direct Day-0 realization bytes match the corresponding sealed launch-package member.

## 3. Primary asset inventory

Paths in this report are relative to `D:\ELBA_WORLD` unless stated otherwise.

| Asset | Path/member | SHA-256 | Authority classification | SR7 disposition |
|---|---|---|---|---|
| Foundational Canon boundary | capability ZIP: `docs/authority/FOUNDATIONAL_CANON_1890_BOUNDARY_STATE_v1.0.json` | `f1f8c840843ca1e25ae7531ae6e59b4b0f188d749d258ebe74e8f2ba961144e1` | Fixed Foundational Canon | Reusable as immutable boundary assertions; never copied as a numerical country model |
| Day-0 Actual realization | `HWS/sources/day1_launch_v1.0.2/realization/EUROPE1890_DAY0_ACTUAL_REALIZATION.json` | `7516a2079050c2e5044c00bf2afc9209f162bea9cf28e07233d2632de5340ecd` | Frozen HWS model realization, not Canon | Convertible; sole numerical Day-0 source |
| Launch configuration | `HWS/sources/day1_launch_v1.0.2/launch/EUROPE1890_DAY1_LAUNCH_CONFIG.json` | `2065414c2b2b23393e8369b422e5503e23a178dd8f551c3162ffd982545a838f` | Bound launch configuration, not historical fact authority | Reusable for roster/boundary validation |
| HWS 3.5 release | `HWS/authoritative/sealed/HWS_3.5.0_RELEASE.zip` | `75a1eb96b2d0f3443e969dd1689abb960b4f925bcc16d34c99e41340c3f723af` | Frozen mechanism core; no historical-fact authority | Reusable as mechanism identity only |
| V3 legacy ID map | `ENGINEERING_TRANSITION_2026_08/ROUND_2_WORKSPACE/migrations/mappings/europe1890-legacy-id-map.json` | `bf1d9114b954c8c29b9e5decf21e4896a21c949c5c8a5f34d67e9264b81e5a1d` | Mechanical import binding | Reusable for exact-ID cross-check only |
| Identity registry | capability ZIP: `registries/entities/entity_identity_registry.json` | `e9e55c32a6c1bfde692a9951b5c62f0238cd9d9aec062deaefc86c6ba6195076` | Qualified engineering registry | Convertible as a separate identity layer |
| Ontology actors | capability ZIP: `registries/ontology/actors.json` | `ef01b2ef0c7e43dbaf83b5c95fd752106fe0a35e39be92faf586e10581a2dd96` | Qualified ontology, not historical fact | Convertible as a separate ontology layer |
| Ontology institutions | capability ZIP: `registries/ontology/institutions.json` | `ba820edc8f43e5f568a61e54fcfbb1aace3dd1d6394562c1cbe50eaf39449ed3` | Qualified ontology, not historical fact | Convertible as a separate ontology layer |
| Actor identity mapping | capability ZIP: `mappings/ACTOR_IDENTITY_MAPPING.json` | `235fd7ce852c3aac008b1e6db9fa4b8f74ecbe78c434c79e604b3464120c58df` | Qualified mechanical identity mapping | Reusable only under its `domain_value_implied=false` restriction |
| Composite-country policy | capability ZIP: `mappings/COMPOSITE_ACTOR_HWS35_COUNTRY_POLICY.json` | `04a5be294d88ec50d586b4fcd1dc44fce7dc447b38bd212812e5f15bb6265036` | Qualified no-double-count policy | Directly reusable as a validation invariant |
| Composite runtime binding | capability ZIP: `mappings/EUROPE1890_HWS35_COMPOSITE_RUNTIME_BINDING.json` | `540abed33f7204f371967acf8f770e756111dd998b8dd2309b9db49d2acd7f49` | Qualified technical runtime binding | Convertible; host relations never imply sovereignty or numerical ownership |
| Current technical actors | capability ZIP: `mappings/EUROPE1890_HWS35_TECHNICAL_ACTORS_RUNTIME_v1.1.0.json` | `0447535379f0cb657e6b6d2877c51802734aec2d94df47556f9fb4ecf0d96222` | Qualified technical actors, not historical persons | Reusable for the exact 38-actor composite roster |
| Initialization requirements | capability ZIP: `initialization/DAY0_CAMPAIGN_INITIALIZATION_REQUIREMENTS_MATRIX.json` | `9cb40b1227f281203a68a2d3fe7e78b92b6e36ec311485a849f018434723c080` | Qualified initialization requirements | Reusable as validation requirements, not model values |

The v1.3.0 chain that generated the realization and the v1.3.1 current execution overlay are retained as two explicit provenance links. File recency is not used as an authority-precedence rule.

### 3.1 Ontology auxiliary members

All are members of the verified v1.3.1 capability archive and are classified `QUALIFIED_ONTOLOGY_NOT_HISTORICAL_FACT`.

| Member | SHA-256 |
|---|---|
| `registries/ontology/appointments.json` | `5527e40154edd6fb6ee8937c2d35324a897f24bec83fbe209a66906944c1a99e` |
| `registries/ontology/authority_edges.json` | `78ac74a2f2fc194ed2b70c378147a730443337ec03e22bcf46e2e3aa7b183070` |
| `registries/ontology/factions.json` | `631d602aa584cf29e6a1683e34e01d348f5f6c2b20bca311103d969b9b1e63e3` |
| `registries/ontology/membership_edges.json` | `85f38f3c9d5d12cf610b46f0958fac026fc15d1d51a7e1798c63621667009646` |
| `registries/ontology/offices.json` | `05e69fb4a122c2449197b529fd22ab7d8fa264bcf1921ec9b13788df3c2b4de3` |
| `registries/ontology/organizations.json` | `102f9cfbee0dae5acee623d400bee398209b2c8ce28679acb31a7c805bb36fb1` |
| `registries/ontology/persons.json` | `332c13970b59a4108375e9234e6ed432cdbafd3b78c55f3413c0a0f6cc83279c` |
| `registries/ontology/procedures.json` | `129b01f7b9e308a284f52aa9006cbdaefff63830573129079688e6d4ab3e7ca5` |
| `registries/ontology/succession_rules.json` | `cb5c09e88a88f6f7f5ea62b75ec81a3be4918f43654e5f1f3ba3b276793e323a` |
| `registries/ontology/vote_weight_schedules.json` | `91499cee99443beede52e45a7225c0246dc0a154c3d979d18891cfa0d38acff1` |

### 3.2 Authority and classification sidecars

| Asset | SHA-256 | Interpretation |
|---|---|---|
| Pre-simulation baseline acceptance v1.0 | `c12e2708996803193ecd213281adabd1dfddb807958c3846ce913ca12eff40c6` | Detached baseline acceptance; not a Canon grant |
| Corrective addendum v1.0.1 | `81c4312664a1bd91831b0246b1d9be86a9b103b6aa2bc07d433e053b8cf25a27` | Detached append-only authority correction |
| Campaign qualification acceptance v1.3.1 | `7d640de0bd13fa1742080aacd22023c3aebce67a20b50ca978698eaaa4370b8b` | Campaign qualification only; not Canon |
| Launch governance review v1.0.2 | `2553a8e517dd4c2d99adfe286798d6589aecbcd549feed2f8ed54291f1da87b4` | Detached HWS launch review; no SR7 official status |
| Launch authority v1.0.2 | `203e0568b96319518c744c269af14cd705f419014ad0e913c57ebd4d2b02336a` | Detached HWS launch authority; no Canon or SR7 grant |
| Day-0 realization classification | `9822afe148d4a95b8aa44c3037f462081b269b05a1c268716aa37af904989c38` | Actual model-realization classification, not Canon |
| Day-0 realization policy precommit | `97c67293ffa8ceeca76ae60db24f8f31541dcf5cedbbe6ad040c84ce6fd97fe0` | Precommitted selection policy, not Canon |

The capability manifest itself is an integrity inventory, not historical authority. The embedded launch configuration remains candidate/`NOT_GRANTED`; later detached HWS authority evidence does not authorize the derived SR7 runtime package as official.

## 4. Source structure and counts

The Day-0 source identifies itself as `HWS-STATE-3.5`, model version `3.5.0`, at `1890-12-31T23:59:59`.

| Area | Verified count/detail |
|---|---:|
| Structural countries | 64 |
| Uniform country domains | 18 per country: agriculture, culture, demography, diplomacy, economy, education, finance, fiscal, health, industry, infrastructure, labor, military, peace, politics, social, technology, trade |
| Runtime actors | 233 |
| Diplomatic edges | 101 |
| Trade edges | 102 |
| Crises | 3 |
| Multilateral treaties | 5 |
| Conflicts / migration items / treaty obligations | 0 / 0 / 0 |
| Agency institutions | 193 |
| Agency persons / offices | 233 / 233 |
| Organizations / factions | 116 / 116 |
| Membership records | 108 |
| Procedures | 200 |
| Authority edges | 723 |
| Action contracts | 27 |
| Identity registry records | 248 |
| Ontology actors / institutions | 68 / 45 |

The 64-country roster is identical, including order, across the Actual realization, its canonical anchor, the launch scenario, and launch realization. All 233 runtime actor references to country, person, office, and institution close successfully.

## 5. Unknown and empty-value audit

Unknown handling is semantic, not truthiness-based. `null`, a missing field, an empty array/object, `OPEN_EVIDENCE`, `QUALIFIED_UNKNOWN`, `PENDING`, `false`, and numeric zero are distinct states.

The gated Day-0 top level has 0 unrecognized fields: its exact 11-key shape is
validated and schema drift is rejected. Nested source extensions are not
silently labeled unknown or discarded; they are either converted as
provenance-bearing leaf cells or named in the field-disposition ledger with a
source pointer and content hash. “Unknown fields” below therefore means fields
whose evidence/value status is unknown or pending, not parser-unrecognized
properties.

Source observations:

- The raw Day-0 tree contains 756 `null` values. Many are legitimate open-ended bounds such as `valid_to_month` or unset settlement fields; they cannot all be classified as historical unknowns.
- It contains about 59,542 explicit empty arrays, primarily the intentionally sparse actor-perception structures. An empty collection is not silently interpreted as zero or absence.
- The economy state has 858 `source_day0_value=null` entries: 770 `QUALIFIED_UNKNOWN`, 87 constrained values, and 1 provisional value.
- The military state has 1,056 `source_day0_value=null` entries: 1,025 `QUALIFIED_UNKNOWN`, 24 constrained values, 6 Canon-structure values, and 1 interval value.
- The initialization-requirements matrix has 6,402 entries: 6,080 derived, 192 discrete, 64 interval, and 66 not required; blocked/default counts are both zero.
- The source explicitly sets `unknown_to_exact_promotion_permitted=false`.
- Territorial-dispute technical zeros do not erase the associated `OPEN_EVIDENCE` semantics.

In the current SR7 world-state candidate, explicit `unknown_status` accounting is:

| Status | Count | Meaning |
|---|---:|---|
| `KNOWN_MODEL_VALUE` | 36,342 | Source model value with provenance; not a Canon fact |
| `DERIVED_MODEL_VALUE` | 1,225 | Deterministically transformed model value |
| `EXPLICIT_ZERO_MODEL_VALUE` | 2,420 | Source/derived numerical zero, never a substitute for unknown |
| `EXPLICIT_FALSE_MODEL_VALUE` | 668 | Explicit Boolean false |
| `EXPLICIT_EMPTY` | 2,127 | Explicitly empty retained collection/object/value |
| `EXPLICIT_NULL` | 762 | Explicit null retained without coercion |
| `DECLARED_UNKNOWN` | 64 | Source-declared unknown |
| `OPEN_EVIDENCE` | 148 | Evidence remains open |
| `PENDING_VALIDATION` | 89 | Qualified pending state |
| `INITIALIZATION_SENTINEL_NOT_OBSERVATION` | 128 | Compatibility sentinel; explicitly not an observation |
| `RETAINED_BY_HASH_NOT_EXECUTED` | 933 | Opaque/private source subtree retained by pointer and digest, not copied into the execution projection |

The table counts 44,440 provenance-bearing field cells plus 466 actor opaque
subtree bindings. Accordingly, `RETAINED_BY_HASH_NOT_EXECUTED` comprises 467
field cells and those 466 opaque bindings; the other rows count field cells.
The world package maps 43,087 source leaf cells and accounts for 520,437
deferred leaves by exact subtree digests. The deferred leaves are dominated by
private actor perceptions, `day0_epistemic_binding`, and the detached
realization-classification ledger; this is explicit data minimization, not a
silent drop.

## 6. Reuse and conversion classification

### Directly reusable

- Immutable Canon boundary assertions and the `1890-12-31`/`1891-01-01` temporal boundary.
- SHA-256 inventories, acceptance/classification evidence, exact ID maps, no-double-count policy, and initialization requirements.
- HWS structural domain names and the existing SR6 numeric projection formulas where the same source fields are present.

### Conversion required

- The 64-country, 18-domain HWS state: preserve every leaf with source pointer, transform, classification, and unknown status.
- Actor, identity, and institution records: preserve their source layer and namespace before creating any explicit link.
- Agency/ontology records and runtime actor calibration: retain full provenance while producing the smaller numeric engine projection.
- Private epistemic/perception matrices: retain source pointer and subtree hash, but do not expose them to the current tick engine.

### Obsolete or reference-only

- The older 33-actor `EUROPE1890_HWS35_TECHNICAL_ACTORS.json` is superseded for runtime use by the verified 38-actor v1.1.0 mapping. It remains reference-only and must not be deleted.
- Generic technical institution shells and superseded ontology nodes remain explicit reference-only records. They are not upgraded to historical or Canon entities.
- Evidence/template identity records outside the 68-actor ontology roster remain evidence-only; name similarity cannot promote them into runtime countries.

## 7. Conversion risks and controls

| Risk | Consequence | Required control |
|---|---|---|
| Authority leakage | Candidate model values presented as Canon/official | Hard-code nonofficial authority fields; validator rejects any true authority flag or grant |
| Composite double counting | GER/ITA or AUT/HUN population and economy inflated | Enforce composite-country policy; no numerical country for `GER_CONF`/`ITA_CONF`; preserve `HUN_KINGDOM` separately |
| Namespace collision | Identity, ontology, country, actor, person, or institution silently merged | Layer-qualified node IDs and explicit, evidence-backed links only |
| Unknown-to-zero coercion | False precision enters simulation | Typed `unknown_status`; explicit sentinel classification; validator rejects missing provenance and unsupported status |
| Private-state leakage | Actor epistemic data exposed to public execution state | Hash-bind opaque subtrees and exclude them from the numeric projection |
| Source drift | Re-run uses different bytes | Exact path/member SHA allowlist and full inventory verification |
| Archive ambiguity | Duplicate/traversal entry changes selected bytes | Reject unsafe or duplicate archive members before extraction/parsing |
| Hidden temporal mutation | Day-0 becomes Day-1 through an undeclared tick | Boundary-lift invariant; source and effective times stored separately |
| Floating-point nondeterminism | Same sources yield different runtime hash | Canonical JSON, finite-number checks, fixed transforms, and `math.fsum` arithmetic mean |
| Overstated coverage | Forced fuzzy links conceal missing mappings | Report exact-link and accountability coverage separately |

## 8. Current candidate artifact snapshot

These are workspace-owned derived artifacts, not source authority:

| Artifact | Content digest recorded inside artifact | Physical file SHA-256 |
|---|---|---|
| `ELBA-SR7-WORLD-STATE-1` | `63cb5488d99c5a1704d88a8692dcb96ef5e274b137a834eeadfa0cca87baabd2` | `7fedc338a5128b7f754bcd4d9d0b506c59f640dcd606b4cbf591103d5221e145` |
| `ELBA-SR7-ENTITY-RECONCILIATION-1` | `20bc50afb679a140373170c7ce51e8d8b44feafeaaf1f7d688a78b8bce607380` | `71e3f2f7fb631c2c8d7a627856ebe04dba3449ed1d281c81f450760dcc1b182d` |
| `ELBA-SR7-FULL-WORLD-PACKAGE/1` | `ca7da5a2ec5bb4a2ecd18b9ac35274aacdd4f8cc4ca59a4c7dc06b1223ae2403` | `4b6fb832f3fbe21509ed086a4f217fcb2f5cbfedb8657d199380d7b0ab2f4d9b` |
| Initialization root | `d4bf8f54621188b9f7b4460a6af39ea1f29470b61ce640b5818442b2994cda70` | Not a standalone file |
| Runtime projection | `9994dc7752ccd5260014701df96e72c24f09dcad44bc3ad22665d7396bdf472c` | Embedded component |

The content digest is calculated over the canonical preimage defined by the relevant schema; the physical file hash covers the complete serialized document, including its stored digest field. The two values therefore serve different checks and are not expected to match.

## 9. Conclusion

The allowlisted source chain is internally consistent and sufficient to produce a deterministic, provenance-closed SR7 candidate. Here, `provenance_closed` has a deliberately narrow engineering meaning: every emitted source pointer resolves against the exact audited input bytes, and every intentionally deferred subtree is bound by its pointer, leaf count, and canonical content hash. It does **not** claim that the HWS model has complete transitive historical citations or that every historical uncertainty is resolved.

The source-locked validators additionally pin the 34-entry source manifest, the seven source-node universes, all relation endpoints, actor opaque bindings, and the deterministic projection/component digests. The sources do not justify replacing unknowns with zero, collapsing entity layers, manufacturing composite-country values, or calling the result Canon or an official simulation. Those operations remain prohibited.
