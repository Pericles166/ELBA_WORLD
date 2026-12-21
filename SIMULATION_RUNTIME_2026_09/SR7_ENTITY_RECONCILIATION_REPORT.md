# SR7 Entity Reconciliation Report

Status: **NONOFFICIAL CONVERSION REPORT**  
Registry schema: `ELBA-SR7-ENTITY-RECONCILIATION-1`  
Registry ID: `urn:elba:sr7:entity-reconciliation:europe-1890-candidate`  
Source cutoff: `1890-12-31T23:59:59`

## 1. Reconciliation principle

ELBA entity IDs are meaningful only inside a source layer and namespace. Reconciliation therefore records source nodes first and relationships second. It does not create a single flattened list of “same” entities.

The five required concepts remain distinct:

- **Canon actor**: a frozen boundary assertion. It may be a historical, procedural, composite, or registry-only actor and does not necessarily own numerical country state.
- **Ontology actor**: an engineering ontology record, not by itself a historical-fact grant.
- **Runtime actor**: a Day-0 decision/procedure actor. A runtime actor is not automatically an ontology actor, historical person, or sovereign country.
- **Identity**: a registry record carrying positive and negative identity constraints. Identity does not imply domain values.
- **Institution**: a record whose identity is qualified by its layer. Ontology, identity-registry, and Day-0 agency institutions are separate universes unless an explicit link proves otherwise.

The reconciliation artifact is `official=false`, `canon=false`, and grants no publication or simulation authority. It records relationships among immutable inputs; it does not modify those inputs.

## 2. Layered registry and source-node counts

The stable source-node identity is:

```text
(namespace, layer, source_identifier)
```

The source artifact and exact record location are separately bound by each node's `source_pointer`. Institutions remain in distinct namespaces/layers:

```text
(ONTOLOGY_INSTITUTION, ONTOLOGY_REGISTRY, institution_id)
(RUNTIME_INSTITUTION, DAY0_AGENCY, institution_id)
(IDENTITY, IDENTITY_REGISTRY, institution_identity_id)
```

| Namespace/layer | Count | Meaning |
|---|---:|---|
| `CANON_ACTOR` / boundary | 22 | Frozen Foundational Canon actor assertions |
| `ONTOLOGY_ACTOR` / ontology registry | 68 | Qualified actor ontology |
| `RUNTIME_COUNTRY` / Day-0 structural state | 64 | Numerical HWS country partitions |
| `RUNTIME_ACTOR` / Day-0 agency | 233 | Technical decision/procedure actors |
| `IDENTITY` / identity registry | 248 | All entity types, not only ACTOR |
| `ONTOLOGY_INSTITUTION` / ontology registry | 45 | Qualified ontology institutions |
| `RUNTIME_INSTITUTION` / Day-0 agency | 193 | Runtime institutions, predominantly technical shells |
| **Total source nodes** | **873** | No global bare-ID deduplication |

The current registry contains 873 nodes, 854 explicit links, 873 dispositions, and 0 unresolved blocking records. “0 unresolved blocking” means the conversion graph closes under the declared policy; it does **not** mean that historical evidence has no unknown, open, or pending values.

Every node has exactly one accepted disposition. The realized registry contains 64 `MATERIALIZED`, 64 `MATERIALIZED_RUNTIME_EXECUTABLE`, 407 `PRESERVED_NONEXECUTABLE`, 336 `PRESERVED_EVIDENCE_ONLY`, and 2 `EXCLUDED_BY_EXPLICIT_POLICY` dispositions. `UNRESOLVED_BLOCKING` is not an accepted candidate disposition: if present, validation fails and no package is produced. Exclusion never removes the source node or its provenance.

## 3. Exact actor-set reconciliation

### 3.1 Canon, ontology, and structural countries

The exact ontology relation is:

```text
68 ontology actors
= 64 Day-0 structural countries
+ {ARG, BIH_PROT, GER_CONF, ITA_CONF}
```

All 22 Canon boundary actors have an exact-ID ontology actor and ACTOR identity. The Canon actor set is:

```text
AUT, BAV, BIH_PROT, BRA_TRANS, CSA, EGY, ELB, ESP, FRA_2E,
GER_CONF, HAN, ITA_CONF, MAH_SDN, MEX_EMP, MUR_SOUTH, PAP,
PRU, RHE_SYS, SAV_ITA, SAX, USA, WUR
```

Nineteen of the 22 also have structural numerical country state. The exact Canon actors without numerical country state are:

```text
BIH_PROT, GER_CONF, ITA_CONF
```

Their dispositions are deliberate:

- `GER_CONF` and `ITA_CONF` are Canon/ontology procedural composites. They must not receive fabricated aggregate population, economy, military, or other country domains.
- `BIH_PROT` is a registry-only protectorate actor without a Day-0 numerical country record.
- `ARG` is the fourth ontology-only actor. It is Canon-adjacent but not one of the 22 boundary actors.
- `HUN_KINGDOM` is a distinct operational partition from `AUT`; merging it into `AUT`, or summing both into an invented composite, is prohibited.

`ACTOR_IDENTITY_MAPPING` contains 68 one-to-one, exact-string mappings. All are `QUALIFIED_IDENTITY_ONLY` and set `domain_value_implied=false`; the mapping cannot be used to prove country-state existence.

### 3.2 Runtime actor decomposition

The 233 Day-0 runtime actors decompose exactly as:

```text
64 country::government
+ 64 country::military
+ 64 country::opposition
+ ELB::crown
+ ESP::crown
+ ESP::senate
+ 33 GER_CONF technical actors
+ 5 ITA_CONF technical actors
= 233
```

The 38 composite technical actors exactly match `EUROPE1890_HWS35_TECHNICAL_ACTORS_RUNTIME_v1.1.0.json`:

- GER: 1 chair plus 32 member delegates.
- ITA: 3 full-member plus 2 associate delegates.
- GER's host binding to `AUT` and ITA's administrative host binding to `SAV_ITA` are host-only relationships. They convey no composite sovereignty, seat, population, or numerical-state ownership.

All 233 actor-to-country, actor-to-person, actor-to-office, and office-to-institution references close. The intersection between the 233 runtime actor IDs and the 248 identity-record IDs is empty, as expected for separate namespaces.

The runtime execution projection deliberately materializes the exact 64 IDs matching `{country}::government`. The remaining 169 actors stay in the full state as explicitly preserved, non-executable records. The three additional runtime actors (`ELB::crown`, `ESP::crown`, `ESP::senate`) retain their source roles (`government`, `government`, and `opposition`, respectively) but are not silently admitted to the existing SR2-calibrated execution profile.

## 4. Identity reconciliation

The identity registry contains 248 records:

| Entity type | Count |
|---|---:|
| ACTOR | 117 |
| TERRITORY | 62 |
| INSTITUTION | 24 |
| RELATION | 14 |
| PERSON | 13 |
| TREATY | 9 |
| COMMITMENT | 4 |
| RAIL_EDGE | 3 |
| ORGANIZATION | 1 |
| ECONOMIC_SERIES | 1 |

Of 117 ACTOR identities, 68 belong to the ontology world-actor roster. The remaining 49 are exactly 47 `NON_CANON_EVIDENCE_ENTITY` records plus 2 `INVALID_TEMPLATE` records. `REAL_MPD_*`, `REAL_NMC_*`, historical aggregate, statistical, and template identities remain evidence/reference-only. Suffixes and display names cannot map them to runtime countries.

No identity record has a non-empty `same_as_entity_ids`. Seventy-seven records carry `not_same_as_entity_ids`; those negative constraints are active no-merge rules. The sole supersession relation concerns an old Spanish placeholder person and its new author-locked person: both records remain, connected by `SUPERSEDES`, rather than one overwriting the other.

Thirty-four ontology actors explicitly prohibit German Empire or Austro-Hungarian Empire templates. A prohibited template pair may never resolve to the same output entity.

There is also a deliberate person-layer collision in the retained world-state payload:

- Only `P_ELB_NAP2` and `P_ESP_EMANUELE_FILIBERTO` occur under the same ID in both the Day-0 agency persons and identity PERSON records.
- Day-0 records state technical/non-historical-person semantics.
- SR7 preserves the Day-0 agency-person records and identity PERSON records in their distinct payload layers. The 873-node registry intentionally has no person namespace and therefore asserts no person-level merge or equivalence link. Object-level merging is prohibited even when IDs match.

## 5. Institution reconciliation

Three institution layers are preserved in the SR7 full world state: 45 ontology records, 24 identity-registry records, and 193 Day-0 agency records, for 262 layer-qualified institution records.

### Ontology institutions

- 45 unique IDs attached to 13 ontology actors.
- 28 carry `AUTHOR_LOCKED_DAY0_STRUCTURE`.
- Every record sets `may_act_without_authority_edge=false`.
- Four generic nodes are superseded by v1 decomposition but remain explicit reference-only records.
- Two are `OPEN_EVIDENCE`; they are neither “nonexistent” nor numerical zero.

### Identity-registry institutions

- 24 INSTITUTION identities.
- 22/24 have an exact-ID ontology institution.
- Identity-only evidence institutions are `GER_CONF_REAL_1815` and `SWE_NOR_UNION`.
- Conversely, 23/45 ontology institutions have no identity record and remain `REGISTRY_NATIVE_NO_IDENTITY_RECORD`; they are not dropped.

### Day-0 agency institutions

- 193 records; every record is referenced by at least one office.
- Only 9/193 have an exact ontology-institution ID; the other 184 remain separate rather than being matched by label, role, or country.
- 174 are `technical_shell=true` and provide no historical-institution evidence.
- The 19 custom/non-shell records consist of 17 project-authority-bound institutions plus the composite-host anchors `INS_GER_DIET` and `INS_ITA_COUNCIL`.
- `INS_GER_DIET` is shared by 33 technical offices; `INS_ITA_COUNCIL` is shared by 5.
- `SWE_NOR_UNION`, `INS-SWE-NOR-UNION`, `SWE`, and `NOR` must not be fuzzy-merged.

The low cross-layer exact-ID rate is an observed property of the source model, not a defect to “repair” with guessed mappings.

## 6. Link semantics

Links are explicit and provenance-bearing. The complete relation ledger is:

| Relation | Count |
|---|---:|
| `ADMINISTRATIVE_HOST_ONLY` | 2 |
| `BYTE_EXACT_INSTITUTION_ID_CORRESPONDENCE` | 22 |
| `BYTE_EXACT_RUNTIME_ONTOLOGY_INSTITUTION_CORRESPONDENCE` | 9 |
| `COMPOSITE_PROCEDURE_AGENT_FOR` | 38 |
| `EXPLICIT_BOUNDARY_TO_ONTOLOGY_ID_CORRESPONDENCE` | 22 |
| `EXPLICIT_IDENTITY_MAPPING` | 68 |
| `MATERIALIZES_AS_STRUCTURAL_COUNTRY` | 64 |
| `NOT_SAME_AS` | 128 |
| `PROHIBITED_TEMPLATE_FOR` | 34 |
| `RUNTIME_ACTOR_USES_INSTITUTION` | 233 |
| `RUNTIME_AGENT_OF_COUNTRY` | 233 |
| `SUPERSEDES_REFERENCE` | 1 |
| **Total** | **854** |

Every link carries one or more source pointers, a registered relation-specific transform, explicit cardinality, classification, and unknown status. The validator pins the exact source-node universe and the complete `(relation, from_node, to_node)` endpoint set, so count-preserving endpoint substitution is rejected. Mapping bases are restricted to explicit registries, explicit source references, qualified policy, or negative identity evidence. ID comparison is byte-exact. Trimming, case folding, hyphen/underscore normalization, suffix matching, display-name matching, and semantic similarity are not permitted reconciliation methods.

`RHE_SYS` demonstrates why source layers and authority precedence matter:

- Canon boundary: `FROZEN_CANON`, with an older name/partial structure still open evidence.
- Authorial resolution: a single sovereign federal actor.
- Ontology actor: `AUTHOR_LOCKED`.
- Identity record: `FROZEN_CANON`.

The effective interpretation follows the explicit authority resolution while all source classifications remain inspectable. It is not selected by latest-file wins.

## 7. Coverage

Coverage distinguishes executable materialization, exact linkage, and source accountability.

| Metric | Result |
|---|---:|
| Canon -> ontology exact linkage | 22/22 = 100% |
| Canon -> structural country materialization | 19/22 = 86.36% |
| Canon source accountability, including three explicit non-country dispositions | 22/22 = 100% |
| Ontology actor -> ACTOR identity exact linkage | 68/68 = 100% |
| Ontology actor -> structural country materialization | 64/68 = 94.12% |
| Ontology actor accountability, including four special actors | 68/68 = 100% |
| Runtime actor country/person/office/institution reference closure | 233/233 = 100% |
| Runtime actors represented in full state | 233/233 = 100% |
| Runtime actors in execution projection | 64/233 = 27.47% |
| Runtime actors explicitly preserved non-executable | 169/233 = 72.53% |
| ACTOR identity -> ontology actor exact linkage | 68/117 = 58.12% |
| ACTOR identity accountability, including evidence/templates | 117/117 = 100% |
| Ontology institution -> identity exact ID | 22/45 = 48.89% |
| Identity institution -> ontology exact ID | 22/24 = 91.67% |
| Day-0 institution -> ontology exact ID | 9/193 = 4.66% |
| Day-0 institution source accountability | 193/193 = 100% |
| Structural country coverage | 64/64 = 100% |
| Country-domain coverage | 18/18 = 100% |
| Registry node dispositions | 873/873 = 100% |

The generated full world state also accounts for 248/248 identity records and all 262 layer-qualified institution records. Exact-link coverage is intentionally lower where the source contains no explicit mapping; accountability remains complete because unmatched records are preserved rather than forced together or discarded.

## 8. Unknown preservation and no-silent-loss rules

The following distinctions are mandatory:

```text
missing != null != empty != OPEN_EVIDENCE != QUALIFIED_UNKNOWN != zero
```

No converter or loader may:

1. Convert an unknown, open, pending, missing, null, or empty value to numerical zero.
2. Treat a compatibility sentinel as an observation.
3. Drop an unmatched or excluded node; its disposition and source pointer must remain in the registry.
4. Merge records by unqualified ID or name resemblance.
5. Turn a technical actor/person/institution into a historical entity.
6. Infer a country numerical state from an identity mapping.
7. Aggregate `GER_CONF` or `ITA_CONF`, or double-count the AUT/HUN operational partition.

The 169 non-executing runtime actors and private perception/epistemic subtrees are explicitly represented by records, reason codes, pointers, and hashes. This is not silent omission.

## 9. Fail-closed invariants

Conversion and loading must stop if any of these checks fails:

1. An artifact/member SHA-256 is not the allowlisted value, or the archive inventory is ambiguous.
2. The four 64-country rosters differ in content or order.
3. Structural countries are not exactly ontology actors minus `{ARG, BIH_PROT, GER_CONF, ITA_CONF}`.
4. `GER_CONF` or `ITA_CONF` obtains a numerical country state, or their technical actor counts differ from 33 and 5.
5. `HUN_KINGDOM` is merged into `AUT`.
6. The 233 runtime actors no longer satisfy the exact decomposition or any reference dangles.
7. A `not_same_as`/prohibited-template pair resolves to one output node.
8. An institution without explicit mapping is auto-merged across layers.
9. A generic technical shell is upgraded to historical, Canon, or author-locked status.
10. A source node has zero or multiple dispositions, or a link points to a missing node.
11. Unknown status, transform ID, classification, or source pointer is missing from a converted value.
12. The `1891-01-01` boundary lift changes source values or performs a tick.
13. Repeated conversion from the same verified bytes changes the canonical output digest, source-node universe, or exact relation endpoints.
14. Any output asserts official, Canon, Actual, or publication authority.

## 10. Result

The reconciliation registry is complete for the allowlisted SR7 source set: all 873 source nodes are accountable, all declared runtime references close, and no blocking graph inconsistency remains. Historical uncertainty and cross-layer non-equivalence remain explicit. The result is suitable as a deterministic SR7 candidate input, but it is not Canon and must not be called an official simulation.
