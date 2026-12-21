# ELBA WORLD — World Model Entity and Resolution Audit

**Review:** ELBA WORLD ARCHITECTURE REVIEW 2026-08  
**Phase:** PHASE 1B — WORLD MODEL RESOLUTION AUDIT  
**Audit mode:** READ-ONLY STATIC FORENSICS  
**Workspace:** `D:\ELBA_WORLD`  
**Remediation:** NONE

## 1. Scope and method

This audit statically parsed HWS 3.5.0, the Europe-1890 Capability Pack v1.3.1, Day-0 static and actual realization states, actor/entity/institution registries, and economic, military, spatial, trade, diplomacy and runtime world-state structures. Counts are from parsed JSON arrays/objects. Hashes are over original file bytes or decompressed ZIP-entry bytes.

No simulation, official run, package installation, GUI launch, or project mutation was performed.

The term “entity count” is not collapsed into one number because the repository contains materially different sets: identity records, ontology actors, runtime country states, procedure-only composites and registry-only actors.

## 2. Entity populations

| Set | Count | Meaning |
|---|---:|---|
| Entity identity registry, all types | 248 | Actors, persons, institutions, territories, relations, treaties, commitments and evidence identities |
| Entity identity records with `entity_type=ACTOR` | 117 | Includes canonical-like actors, historical comparison actors and invalid templates; not a runtime country count |
| Capability ontology actors | 68 | Polity/state-like actor ontology used for scope and identity mapping |
| Tier A ontology actors | 59 | Roadmap “Full Europe Capability Scope”; includes two procedure-only composites |
| Tier B ontology actors | 7 | Mandatory External Boundary Actors |
| Canon-adjacent ontology actors | 2 | Identity/status only; no Day-0 numerical country state |
| Day-0 structural countries | 64 | Actual HWS country federate/state roster |
| Day-0 technical actor states | 233 | Government/military/opposition and procedure/crown actors; not 233 countries |
| Institution registry records | 45 | Institutions attached to only 13 actor IDs |

The exact relationship is:

```text
68 ontology actors
= 64 runtime structural countries
+ GER_CONF / ITA_CONF       procedure-only composite actors
+ ARG / BIH_PROT            registry-only Canon-adjacent actors
```

Day-0 actual actor-state count:

```text
64 government + 64 military + 64 opposition
+ ELB::crown + ESP::crown + ESP::senate
+ 33 GER_CONF technical actors
+ 5 ITA_CONF technical actors
= 233
```

## 3. Complete polity/state-like ontology list

The following list is the complete 68-record `registries/ontology/actors.json#/records` roster in source order.

| # | ID | Display name |
|---:|---|---|
| 00 | `ANH` | Duchy of Anhalt |
| 01 | `ARG` | Argentine Republic |
| 02 | `AUT` | Austrian Empire |
| 03 | `BAD` | Grand Duchy of Baden |
| 04 | `BAV` | Bavaria |
| 05 | `BEL` | Kingdom of Belgium |
| 06 | `BIH_PROT` | Bosnia protectorate structure |
| 07 | `BRA_TRANS` | Brazilian republican transitional government |
| 08 | `BRE` | Free Hanseatic City of Bremen |
| 09 | `BRU` | Duchy of Brunswick |
| 10 | `BUL` | Principality of Bulgaria |
| 11 | `CHE` | Swiss Confederation |
| 12 | `CSA` | Confederate States of America |
| 13 | `DNK` | Kingdom of Denmark |
| 14 | `EGY` | Egypt |
| 15 | `ELB` | Kingdom of Elba |
| 16 | `ESP` | Kingdom of Spain |
| 17 | `FRA_2E` | French Second Empire |
| 18 | `FRA_CITY` | Free City of Frankfurt |
| 19 | `GBR` | United Kingdom of Great Britain and Ireland / British Empire |
| 20 | `GBR_CAN` | British Canada / Dominion of Canada |
| 21 | `GER_CONF` | Reorganized German Confederation/System |
| 22 | `GRC` | Kingdom of Greece |
| 23 | `HAM` | Free and Hanseatic City of Hamburg |
| 24 | `HAN` | Hanover |
| 25 | `HES_DAR` | Grand Duchy of Hesse and by Rhine |
| 26 | `HES_KAS` | Electorate of Hesse |
| 27 | `HUN_KINGDOM` | Kingdom of Hungary within the Austrian Empire |
| 28 | `ITA_CONF` | Italian Confederation |
| 29 | `LIE` | Principality of Liechtenstein |
| 30 | `LIP` | Principality of Lippe |
| 31 | `LUB` | Free and Hanseatic City of Lubeck |
| 32 | `LUX` | Grand Duchy of Luxembourg |
| 33 | `MAH_SDN` | Mahdist Sultanate |
| 34 | `MEC_SCH` | Grand Duchy of Mecklenburg-Schwerin |
| 35 | `MEC_STR` | Grand Duchy of Mecklenburg-Strelitz |
| 36 | `MEX_EMP` | Second Mexican Empire |
| 37 | `MNE` | Principality of Montenegro |
| 38 | `MUR_SOUTH` | Murat Naples-Sicily state |
| 39 | `NAS` | Duchy of Nassau |
| 40 | `NLD` | Kingdom of the Netherlands |
| 41 | `NOR` | Kingdom of Norway |
| 42 | `OLD` | Grand Duchy of Oldenburg |
| 43 | `OTT` | Ottoman Empire |
| 44 | `PAP` | Papal States |
| 45 | `PRT` | Kingdom of Portugal |
| 46 | `PRU` | Kingdom of Prussia |
| 47 | `REU_ELD` | Principality of Reuss Elder Line |
| 48 | `REU_YNG` | Principality of Reuss Younger Line |
| 49 | `RHE_SYS` | Rheinisch-Westfalischer Bundesstaat |
| 50 | `ROU` | Kingdom of Romania |
| 51 | `RUS` | Russian Empire |
| 52 | `SAV_ITA` | Savoy north-central Italian state |
| 53 | `SAX` | Saxony |
| 54 | `SAX_ALT` | Duchy of Saxe-Altenburg |
| 55 | `SAX_COB_GOT` | Duchy of Saxe-Coburg and Gotha |
| 56 | `SAX_MEI` | Duchy of Saxe-Meiningen |
| 57 | `SAX_WEI` | Grand Duchy of Saxe-Weimar-Eisenach |
| 58 | `SCH_LIP` | Principality of Schaumburg-Lippe |
| 59 | `SCH_RUD` | Principality of Schwarzburg-Rudolstadt |
| 60 | `SCH_SON` | Principality of Schwarzburg-Sondershausen |
| 61 | `SHL_DUCHIES` | United Duchies of Schleswig-Holstein-Lauenburg |
| 62 | `SMR` | Republic of San Marino |
| 63 | `SRB` | Kingdom of Serbia |
| 64 | `SWE` | Kingdom of Sweden |
| 65 | `USA` | United States of America |
| 66 | `WAL_PYR` | Principality of Waldeck and Pyrmont |
| 67 | `WUR` | Wurttemberg |

### Scope tiers

```text
TIER_A_MANDATORY (59)
ANH,AUT,BAD,BAV,BEL,BRE,BRU,BUL,CHE,DNK,ELB,ESP,FRA_2E,FRA_CITY,
GBR,GER_CONF,GRC,HAM,HAN,HES_DAR,HES_KAS,HUN_KINGDOM,ITA_CONF,LIE,
LIP,LUB,LUX,MEC_SCH,MEC_STR,MNE,MUR_SOUTH,NAS,NLD,NOR,OLD,OTT,PAP,
PRT,PRU,REU_ELD,REU_YNG,RHE_SYS,ROU,RUS,SAV_ITA,SAX,SAX_ALT,
SAX_COB_GOT,SAX_MEI,SAX_WEI,SCH_LIP,SCH_RUD,SCH_SON,SHL_DUCHIES,
SMR,SRB,SWE,WAL_PYR,WUR

TIER_B_MANDATORY (7)
BRA_TRANS,CSA,EGY,GBR_CAN,MAH_SDN,MEX_EMP,USA

CANON_ADJACENT (2)
ARG,BIH_PROT
```

The 64 structural countries are the 68 ontology actors excluding `ARG`, `BIH_PROT`, `GER_CONF` and `ITA_CONF`.

## 4. Requested regional findings

| Query | Static finding |
|---|---|
| China / Qing | Absent from the 68 ontology, 64 runtime roster and readable Capability Pack text |
| Japan | Absent |
| Korea / Joseon | Absent |
| United States | `USA` is a Tier B runtime country; alternate-history `CSA` is also a Tier B runtime country |
| Latin America | Runtime: `MEX_EMP`, `BRA_TRANS`; registry-only: `ARG` |
| Other North America | `GBR_CAN` is a Tier B runtime country |
| Africa | Runtime: `EGY`, `MAH_SDN`; no other African polity or colony has an independent country node |
| Asia | No Asia-specific actor; `RUS` and `OTT` are transcontinental empire aggregates |

A case-insensitive search of 312 readable Capability ZIP text entries plus expanded Day-0/HWS source material produced zero hits for Qing/China, Japan, Korea/Joseon and corresponding `CHN/JPN/KOR` or Chinese/Japanese/Korean-script search terms.

## 5. Resolution layers

### 5.1 Computational state resolution

All 64 Day-0 structural countries have the same 18-domain top-level HWS state shape:

```text
agriculture, culture, demography, diplomacy, economy, education,
finance, fiscal, health, industry, infrastructure, labor, military,
peace, politics, social, technology, trade
```

The 1891-08 state preserves the same 64 country IDs and 233 actor states. HWS runtime resolution uses global domain labels such as `macro` or `meso`; it does not assign a separate numeric resolution class per country.

### 5.2 Scope and evidence resolution

The entities do not have equal semantic resolution:

- Tier A has 59 ontology actors, but `GER_CONF` and `ITA_CONF` are procedure-only composites. Therefore Tier A provides 57 structural country slots plus two composite procedure layers.
- Tier B has seven structural countries with the same HWS state schema, but the roadmap requires only minimum external-boundary coverage and expressly says this is not a complete global Capability Pack.
- `ARG` and `BIH_PROT` are identity/status registry actors only.
- The 45 institution records cover only 13 actor IDs: `AUT,BIH_PROT,ELB,ESP,GER_CONF,HUN_KINGDOM,ITA_CONF,MUR_SOUTH,PAP,PRU,RHE_SYS,SAV_ITA,SWE`.
- Military formations contain four Elba-only lineage records, with strength unknown.
- The only port record is Portoferraio; capacity/connectivity are unknown and its HWS mapping is `NOT_MAPPED`.

Accordingly, “same state schema” must not be interpreted as equal evidentiary, institutional, spatial or historical resolution.

## 6. Input coverage and derived-state character

The mandatory input roster contains 66 actors: the 64 structural countries plus both composites, excluding `ARG` and `BIH_PROT`.

| Input layer | Cells | Evidence-state distribution |
|---|---:|---|
| Economic | 66 × 13 = 858 | 770 `QUALIFIED_UNKNOWN`; 87 historical-constraint unknowns; 1 provisional candidate |
| Military | 66 × 16 = 1,056 | 1,025 `QUALIFIED_UNKNOWN`; 24 historical constraints; 6 Canon-structure constraints; 1 provisional interval |
| Spatial | 66 × 12 = 792 | 743 `QUALIFIED_UNKNOWN`; remainder mainly topology or macro-status constraints |

Additional observations:

- All 66 `trade_flows` inputs are `QUALIFIED_UNKNOWN`.
- Currency/monetary-regime and public-debt fields are unknown at the input layer.
- All 112 Tier B military fields and all 84 Tier B spatial fields are `QUALIFIED_UNKNOWN`.
- Actual Day-0 numbers are principally seed-bound derivation, archetype, latent/stress or bootstrap outputs; they are not uniformly direct historical measurements.

## 7. Composite, colonial and dependent-polity representation

- `GER_CONF` is excluded from numerical country state. AUT is an administrative host; 33 technical procedure actors route effects to member countries.
- `ITA_CONF` is likewise procedure-only. SAV_ITA is the administrative host without acquiring a federation seat; five technical actors route procedure effects.
- `HUN_KINGDOM` is a full runtime partition but is typed as an autonomous internal kingdom, not an internationally sovereign state. Territory semantics place sovereignty with AUT and administration with HUN_KINGDOM.
- `BIH_PROT` is registry-only. Its status reference records OTT sovereignty, AUT administration and protectorate status, but this relationship is not an executable country-state layer.
- `EGY` is a Tier B runtime country. Registry material records substantial GBR/FRA control or influence while leaving exact legal allocation unknown; runtime still uses a general country slot.
- `GBR_CAN` is a Tier B runtime country. Its authority relationship is a non-executable reality-inheritance candidate; territory sovereignty/administration are null and geometry is unknown.
- `GBR`, `FRA_2E`, `RUS` and `OTT` are empire-level aggregate country slots. Most colonial possessions have neither an actor node nor a territory subnode.
- The 26 territory zones concentrate on German and Italian macro-zones plus Bosnia/Hungary. There are no African or Asian colonial zones.
- Actual `/structural/world/territorial_owner` is empty. Colonial control therefore remains mainly in identity/status/semantic registries rather than a general runtime territorial-ownership causal layer.

## 8. Europe-boundary causal chains

### Trade

- The qualified transport network has 64 nodes and 105 edges: 102 open, three closed, one connected component.
- Actual Day-0 contains 102 trade edges, all with endpoints inside the 64-country roster.
- These are `QUALIFIED_DERIVED_MODEL_INTERFACE` edges derived mainly from transport topology, not verified historical bilateral trade flows.
- There is no rest-of-world demand/supply node, world-price node, overseas commodity node or colonial-trade feedback node.
- Energy imports use a trade-openness proxy rather than an external supplier actor.

### Finance

- Finance updates are country-local.
- No bilateral/world capital-flow, exchange-rate, gold/clearing or external financial-centre network was found.
- External financial shocks can only be represented through initialized country variables or proxies; an omitted actor cannot originate them.

### Migration

- Actual `migration_edges` is an empty array.
- The migration federate returns without effects when there are no edges.
- There is no bilateral migration causal chain within or beyond the roster.

### Diplomacy

- Actual Day-0 has 101 diplomatic contact edges; all endpoints are among the 64 countries and every structural country has at least one contact.
- Contacts are largely transport-derived and are not equivalent to comprehensive historical diplomatic relations.
- A registry relation from `BRA_TRANS` to `ARG` does not become a runtime edge because `ARG` is not a runtime country. `BIH_PROT` relations are similarly registry-only.
- Absent Qing, Japanese and Korean actors cannot originate or receive diplomatic actions.

### Military

- The military federate iterates modeled countries only.
- All Tier B military evidence fields are unknown.
- The only formation records are four Elba lineage records.
- Actual contingencies are empty, and contingency actors must exist in the country roster.
- External fleets, colonial forces and omitted Asian/African powers cannot act as independent military sources.

### Environment and latent factors

- Development/stress latent variables are numeric derivation factors, not rest-of-world geopolitical actors.
- Weather shocks are generated per modeled country.
- There is no explicit global climate, epidemic, commodity-environment or rest-of-world environment node.

Tier B runtime adjacency is limited to:

```text
BRA_TRANS: CSA,FRA_2E,GBR
CSA:       BRA_TRANS,FRA_2E,GBR,MEX_EMP,USA
EGY:       FRA_2E,GBR,GRC,MAH_SDN,OTT
GBR_CAN:   GBR,USA
MAH_SDN:   EGY
MEX_EMP:   CSA,USA
USA:       CSA,FRA_2E,GBR,GBR_CAN,MEX_EMP
```

## 9. Causal closure assessment

Within the declared 64-node runtime roster, transport/trade is connected, trade and diplomatic references are endpoint-closed, and HWS audits reject edges referencing an absent country. This is internal reference closure, not global causal closure.

Observable boundary gaps are:

- no rest-of-world aggregate;
- no East Asian, South Asian or most African/American polity actors;
- no external supply/demand, world-price or colonial commodity feedback;
- no cross-border capital/currency network;
- no migration edges;
- registry-only `ARG` and `BIH_PROT` relations do not affect runtime;
- colonial and dependent-territory control has no general runtime ownership causality;
- omitted fleets, militaries and diplomatic actors cannot generate actions or shocks;
- environmental processes have no global propagation node.

These are causal-closure gaps relative to a literal “WORLD/global” interpretation. Current evidence does not establish that they violate the declared Europe-1890 plus mandatory-boundary Capability scope, so they are recorded as modeling boundaries rather than implementation defects.

## 10. Evidence bindings

| Artifact | SHA-256 |
|---|---|
| `HWS/authoritative/sealed/HWS_3.5.0_RELEASE.zip` | `75a1eb96b2d0f3443e969dd1689abb960b4f925bcc16d34c99e41340c3f723af` |
| Capability Pack v1.3.1 ZIP | `f0ac5c258612ae2cdbb14ef8febcd6e33649f7eb557250836ffe7aa9bdd0880d` |
| Day1 Launch Package v1.0.2 ZIP | `46882cbd2ac5af02fde48b4d623765fbd3cf2b367a871eab208a5686b78bbc8c` |
| Actual Day-0 realization | `7516a2079050c2e5044c00bf2afc9209f162bea9cf28e07233d2632de5340ecd` |
| 1891-08 final actual state | `948fb1489743f743c62f3a834a2cf82fa16dfc1f3265ed0adabcb7c166f6cd19` |
| `registries/ontology/actors.json` | `ef01b2ef0c7e43dbaf83b5c95fd752106fe0a35e39be92faf586e10581a2dd96` |
| `registries/entities/entity_identity_registry.json` | `e9e55c32a6c1bfde692a9951b5c62f0238cd9d9aec062deaefc86c6ba6195076` |
| `registries/ontology/institutions.json` | `ba820edc8f43e5f568a61e54fcfbb1aace3dd1d6394562c1cbe50eaf39449ed3` |
| `initialization/DAY0_HWS35_STATIC_STATE.json` | `f0a6f4b24914cbc95866c0b3f444e7e32f15e19a1c8c0f57036b49b24698738b` |
| Economic coverage | `d1e4ff899430df9b81952fd600b655e7e2ec1f9db705f0771f4c3f5c75a42283` |
| Military profiles | `32a0cdf1ad005666a5fcc5a251ac4d16967a436e99f22b731c994e5cb7dee034` |
| Territory profiles | `57add5a4e8970965321a86808dff651092221ddf5580e59aad834563950451b8` |
| Territory zones | `273e491f7eee28fec4afb134139e7cfc0edfe751d7593ca72c534aaf837a5817` |
| Territorial relations | `c6d7532a9540eae36be35981aed23b6908ac7998ef9444479858d16212a256f4` |

Primary JSON pointers:

```text
/canonical_anchor/structural_country_ids
/canonical_anchor/procedure_only_composite_ids
/structural/countries
/actors
/structural/world/trade_edges
/structural/world/diplomatic_edges
/structural/world/migration_edges
/structural/world/territorial_owner
```

## Final status

**PHASE 1B COMPLETE — NO REMEDIATION PERFORMED**
