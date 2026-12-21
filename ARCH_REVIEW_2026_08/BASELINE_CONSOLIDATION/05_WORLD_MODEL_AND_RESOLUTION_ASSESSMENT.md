# 05 — World Model and Resolution Assessment

**Scope:** HWS 3.5.0, Europe-1890 Capability Pack v1.3.1, Day-0/actual state, actor/institution/territory registries, and economic/military/spatial interfaces  
**Counting rule:** ontology actors, runtime countries, technical actor states, institutions, and evidence profiles are separate sets

## 1. Declared model scope

### A — Design Intent

The executable capability is designed as **Europe-1890 plus mandatory external-boundary actors**. Its roadmap distinguishes:

- Tier A: 59 Full Europe Capability Scope actors;
- Tier B: 7 Mandatory External Boundary Actors;
- Canon-adjacent: 2 registry-only actors.

The Capability documentation does not authorize the label “complete global Capability Pack.” The project name `ELBA WORLD` therefore cannot be used by this review as proof of global technical coverage.

The design supports multiple representation types: structural countries, procedure-only composites, non-sovereign internal partitions, protectorate/status records, dependency actors, and empire aggregates.

### B — Governance Truth

The currently bound world capability remains v1.3.1, SHA-256 `f0ac5c258612ae2cdbb14ef8febcd6e33649f7eb557250836ffe7aa9bdd0880d`. Current EHS, Source Ecology, and tranche authorities all state that they do not change HWS, Capability, or the official realization. No local authority declares that the scope has been expanded to a global actor/causal model.

## 2. Entity counting model

### C — Runtime Reality

| Set | Count | Meaning |
|---|---:|---|
| Entity identity registry, all record types | 248 | Persons, actors, institutions, territories, relations, and other identities |
| Identity registry `entity_type=ACTOR` | 117 | Includes evidence/comparison actors and invalid templates; not a country count |
| Capability actor ontology | 68 | Polity/state-like scope roster |
| Tier A ontology | 59 | Includes two procedure-only composites |
| Tier B ontology | 7 | Runtime external-boundary countries |
| Canon-adjacent ontology | 2 | Registry-only |
| Day-0 structural countries | 64 | HWS country federate/state roster |
| Technical actor states | 233 | Government/military/opposition, crowns, senate, and composite procedure actors |
| Institutions | 45 | Institution registry records covering 13 actor IDs |

The exact relationship is:

```text
68 ontology actors
= 64 runtime structural countries
 + GER_CONF / ITA_CONF procedure-only composites
 + ARG / BIH_PROT registry-only adjacent actors
```

The 233 technical actor states are not 233 polities.

## 3. Complete ontology roster

### Tier A — 59

`ANH, AUT, BAD, BAV, BEL, BRE, BRU, BUL, CHE, DNK, ELB, ESP, FRA_2E, FRA_CITY, GBR, GER_CONF, GRC, HAM, HAN, HES_DAR, HES_KAS, HUN_KINGDOM, ITA_CONF, LIE, LIP, LUB, LUX, MEC_SCH, MEC_STR, MNE, MUR_SOUTH, NAS, NLD, NOR, OLD, OTT, PAP, PRT, PRU, REU_ELD, REU_YNG, RHE_SYS, ROU, RUS, SAV_ITA, SAX, SAX_ALT, SAX_COB_GOT, SAX_MEI, SAX_WEI, SCH_LIP, SCH_RUD, SCH_SON, SHL_DUCHIES, SMR, SRB, SWE, WAL_PYR, WUR`

### Tier B — 7

`BRA_TRANS, CSA, EGY, GBR_CAN, MAH_SDN, MEX_EMP, USA`

### Canon-adjacent — 2

`ARG, BIH_PROT`

The 64 structural-country roster is the 68-actor set excluding `ARG`, `BIH_PROT`, `GER_CONF`, and `ITA_CONF`.

## 4. Requested regional presence

### C — Runtime Reality

| Region/entity | Local representation |
|---|---|
| China / Qing | absent from ontology, runtime roster, and searched Capability text |
| Japan | absent |
| Korea / Joseon | absent |
| United States | `USA`; alternate-history `CSA` is a separate Tier B runtime country |
| Latin America | runtime `MEX_EMP`, `BRA_TRANS`; registry-only `ARG` |
| North America, other | `GBR_CAN` |
| Africa | runtime `EGY`, `MAH_SDN`; no other independent African actor nodes |
| Asia-specific actor | none |
| Transcontinental empire aggregates | `RUS`, `OTT` |
| Global empire names without Asian subnodes | `GBR`, `FRA_2E` |

A case-insensitive search of 312 readable Capability ZIP text entries and the expanded Day-0/HWS material returned no Qing/China, Japan, or Korea/Joseon identifiers in the tested multilingual term set.

## 5. Resolution model

### A — Design Intent

The architecture separates computational state shape from evidence, institutional, spatial, and historiographical resolution.

### C — Runtime Reality

All 64 structural countries have the same 18-domain top-level HWS state shape:

`agriculture, culture, demography, diplomacy, economy, education, finance, fiscal, health, industry, infrastructure, labor, military, peace, politics, social, technology, trade`.

Later canonical state adds common domains such as environment/policy/energy. Runtime labels such as `macro` and `meso` are global domain labels, not per-country resolution grades.

Other resolution dimensions are asymmetric:

- Tier A has 57 structural countries plus two procedure composites.
- Tier B has the same HWS country shape but only minimum external-boundary scope.
- `ARG` and `BIH_PROT` are registry-only.
- Institution records cover 13 actor IDs; 55 Source Ecology actor profiles remain generic-only.
- Formations comprise four Elba lineage records with unknown strength.
- Port data contains one Portoferraio record with unknown capacity/connectivity and `NOT_MAPPED` HWS status.

### D — Review Finding

“Uniform country state schema” is true. “Uniform actor resolution” is not.

## 6. Composite, dependency, and empire representation

### C — Runtime Reality

| Type | Representation |
|---|---|
| `GER_CONF` | Procedure-only composite; no numerical country state; effects resolve to members, with AUT as administrative host |
| `ITA_CONF` | Procedure-only composite; no numerical country state; SAV_ITA is administrative host without implying federation-seat sovereignty |
| `HUN_KINGDOM` | Runtime country partition, ontology marks it as an autonomous internal kingdom and internationally non-sovereign |
| `BIH_PROT` | Registry-only protectorate/status structure; OTT sovereignty and AUT administration remain semantic/registry relations |
| `EGY` | Tier B runtime generic country slot; external control/influence details remain uncertain |
| `GBR_CAN` | Tier B runtime country; dependency/reality-inheritance semantics are non-executable or incomplete in territory mapping |
| `GBR, FRA_2E, RUS, OTT` | Empire-level aggregate country slots; most overseas possessions have no child actor/territory node |

There are 26 territory zones concentrated in German/Italian macro-zones plus Bosnia/Hungary. The current actual state's general `territorial_owner` object is empty.

### D — Review Finding

Colony, protectorate, internal partition, composite, dependency, and empire aggregate do not share one representation mechanism. Entity totals and “full-resolution” claims must therefore name the counting ontology and use case.

## 7. Input depth

### C — Runtime Reality

Mandatory input coverage contains 66 actors: 64 structural countries plus two composites, excluding the two adjacent actors.

| Input family | Field instances | Predominant qualification state |
|---|---:|---|
| Economic | 858 | 770 `QUALIFIED_UNKNOWN`; 87 historical constraints; 1 provisional candidate |
| Military | 1,056 | 1,025 `QUALIFIED_UNKNOWN`; 24 constraints; 6 Canon structures; 1 provisional interval |
| Spatial | 792 | 743 `QUALIFIED_UNKNOWN`; remaining values mostly topology/macro constraints |

All 66 actor `trade_flows` inputs are `QUALIFIED_UNKNOWN`. Currency/monetary regime and public-debt depth are also largely unknown. Tier B military and spatial fields are entirely qualified unknown.

Day-0 numerical state is therefore largely seed-bound derivation, archetype, latent/stress modeling, or bootstrap output, not a uniform collection of historical observations.

## 8. Causal-domain boundary

### Trade

The qualified transport graph has 64 nodes and 105 edges: 102 open, three closed, one connected component. Actual trade contains 102 edges, all within the 64-country roster. These are transport-derived model interfaces, not verified historical bilateral trade flows. There is no explicit rest-of-world demand/supply, world-price, overseas-commodity, or colonial-trade feedback node.

### Finance

Finance updates are country-local. No bilateral/world capital-flow, exchange-rate, gold/clearing, or external financial-center network was found.

### Migration

`migration_edges=[]`. The migration federate returns without an edge set. Neither roster-internal nor boundary-crossing migration is represented causally.

### Diplomacy

There are 101 contact edges, all within the 64-country roster, with each country having at least one contact. Many contacts are transport-derived and are not a complete historical diplomatic relation set. Registry-only ARG/BIH relations do not become Day-0 runtime edges.

### Military

Military logic iterates modeled countries. Tier B evidence fields are unknown; contingencies are empty; independent external fleets, colonial forces, and absent Asian/African polities cannot originate actions as modeled actors.

### Environment and latent factors

Latent development/stress values are numerical derivation factors, not rest-of-world actors. Environment applies modeled-country weather shocks without a global climate, disease, commodity-environment, or propagation node.

## 9. Causal closure assessment

### C — Runtime Reality

The 64-country runtime graph has internal reference closure for transport/trade/diplomatic endpoints, and HWS audits require relevant endpoints to belong to the country roster.

### D — Review Findings

Internal roster closure is not global causal closure. The visible gaps are:

- no rest-of-world aggregate;
- East Asia, South Asia, most African polities, and many American polities absent;
- no explicit external supply/demand or world-price feedback;
- no cross-border capital/currency network;
- no migration edges;
- no general runtime colonial/territorial ownership causality;
- absent external military/diplomatic actors cannot originate actions;
- no global environmental propagation node.

These are documented boundaries relative to a literal global claim. Current evidence does not establish that they violate the declared Europe-1890 plus mandatory-boundary scope.

## 10. EHS relationship

### A — Design Intent

EHS Source Ecology inherits the world ontology to constrain what can become historian evidence. It does not create missing world actors or causal links.

### C — Runtime Reality

Source Ecology covers all 68 ontology actors with the same 13 source-family taxonomy, but 55 profiles remain generic-only. EHRP H1 evidence is concentrated in Elba and Spain.

### D — Review Finding

Methodological coverage can prevent misuse of model-only truth, but it cannot supply Qing, Japan, Korea, absent colonies, or missing external economic/military/environment nodes to HWS.

## 11. Decisions not made here

This assessment does not decide:

- whether `WORLD` means project name, narrative horizon, or global causal requirement;
- what qualifies as a full-resolution actor;
- whether the current regional boundary is sufficient for future Canon;
- how composites, dependencies, internal partitions, protectorates, colonies, and empire aggregates should be counted in future governance;
- whether any missing causal domain must be implemented.

**PHASE 2 COMPLETE — NO REMEDIATION PERFORMED**
