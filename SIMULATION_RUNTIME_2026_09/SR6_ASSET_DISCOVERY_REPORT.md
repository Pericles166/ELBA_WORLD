# SR6 Asset Discovery Report

Status: completed targeted read-only discovery  
Date: 2026-09-08  
Runtime workspace: D:\ELBA_WORLD\SIMULATION_RUNTIME_2026_09  
Discovery scope: D:\ELBA_WORLD  
Write boundary: only the runtime workspace above

## 1. Executive finding

There is no single authoritative “1891 initial world JSON” that can safely be
copied into this runtime. The usable source is a layered authority chain:

1. author governance and extraction adjudication;
2. the frozen 1814-1890 Foundational Canon;
3. the 1890-12-31 boundary state and authorial world-structure resolution;
4. the campaign-qualified HWS capability package;
5. the accepted Day-0 Actual realization and prelaunch package;
6. mechanical identity mappings; and
7. EHS evidence and writing-boundary protocols.

Those layers do not carry the same authority. Canon assertions may constrain
conversion, but HWS numerical state is an Actual/model realization rather than
Canon, V3 mappings are mechanical engineering bindings rather than historical
assertions, and EHS grants evidence-handling authority rather than simulation
authority.

The minimum SR6 implementation therefore wraps the already validated SR1
InitialState in an immutable, content-bound, explicitly nonofficial world
package. It does not bulk-import the 24 MB realization, the 104 MB launch
archive, or any later historical output.

## 2. Method and classification

Discovery used filename/content search, archive-member inventory, JSON shape
inspection, authority-sidecar comparison, manifest/hash checks, and review of
the existing runtime contracts. All source trees outside the runtime workspace
were treated as read-only.

Classification meanings:

| Classification | Meaning |
|---|---|
| Reusable | Can be referenced read-only now as an authority constraint, schema, identity, or already validated runtime input. It is not automatically a runtime numerical state. |
| Convertible | Potential runtime input, but only through a declared, deterministic conversion with provenance, unknown preservation, and validation. |
| Obsolete/reference-only | Must not drive the 1891 initial state. It may remain useful for archaeology, comparison, or later-period history. |

“Reusable” never means “safe to copy without validation,” and none of these
classifications grants official-run, Canon, Actual, or publication authority
to this runtime.

## 3. Foundational Canon and authority assets

| Asset path | Asset type | Authority status | Class | Migration risk / permitted use |
|---|---|---|---|---|
| D:\ELBA_WORLD\ARCH_REVIEW_2026_08\REFERENCE_DOCUMENTS\ELBA_WORLD_PROJECT_STATE_CHECKPOINT_1891_01_LOCAL_READY_v1.0.zip!/11_PREDECESSOR_BASELINES/ELBA_WORLD_PRE_SIMULATION_BASELINE_v1.0.zip | Accepted pre-simulation baseline archive; SHA-256 d65c1a4ede3b1f52cd1e84616dd2d36455a3fc692c0dc49ddeca4df2abca838d | ACCEPT_AND_FREEZE; authoritative frozen baseline; retroactive edits prohibited | Reusable | Primary container for the accepted authority chain. Nested-archive path safety and independent member hashes are mandatory. |
| The accepted baseline above, member 07_SOURCE_AUTHORITY/FOUNDATIONAL_CANON_1814_1890_v1.0.md; byte-identical mirror in capability package docs/authority/ | Foundational Canon prose; SHA-256 be8da5b16524a3fc4da8a4d1fbb7c69218a97903049bc0e4e4afa33db55303e6 | ACTIVE/FROZEN BASELINE; covers 1814-1890 | Reusable | Constraint and interpretation source only. The superseded 1891-1918 line cannot leak into initialization. |
| Accepted baseline member 07_SOURCE_AUTHORITY/FOUNDATIONAL_CANON_1890_BOUNDARY_STATE_v1.0.json; mirror in capability package docs/authority/ | Boundary constraint JSON; SHA-256 f1f8c840843ca1e25ae7531ae6e59b4b0f188d749d258ebe74e8f2ba961144e1 | ACTIVE_FROZEN_TECHNICAL_BASELINE; snapshot 1890-12-31, next date 1891-01-01 | Reusable | It is a divergent-actor skeleton and constraint ledger, not a complete numeric HWS state. Contains 22 actor skeletons, 7 persons, 9 treaties, 13 invariants, 11 reality-inheritance items, 15 open-evidence items, 7 explicit Day-0 absences, and 9 status labels. |
| Accepted baseline member 07_SOURCE_AUTHORITY/FOUNDATIONAL_CANON_1890_BOUNDARY_STATE_v1.0.md | Normative boundary rules; SHA-256 f0ad1a9f9b9a1b46b65bf51ff5a030d7aa6183afabf75ec466f4a26df235427c | Frozen technical boundary | Reusable | Fourteen normative rules must be implemented as validation constraints; prose is not a machine-state schema. |
| Accepted baseline member 07_SOURCE_AUTHORITY/FOUNDATIONAL_CANON_EXTRACTION_ADJUDICATION_v1.0.md | Authority/status adjudication; SHA-256 2ae766b2549ed5e311a85dd124d0f473dd0a974c3ba029bf4abf4c0155d82257 | Frozen authority interpretation | Reusable | Required to preserve AUTHOR_LOCKED, FROZEN_CANON, PROVISIONAL_QUANTITATIVE, OPEN_EVIDENCE, and EXCLUDED_POST_1890_LEGACY distinctions. |
| Accepted baseline member 07_SOURCE_AUTHORITY/ELBA_WORLD_AUTHORIAL_WORLD_STRUCTURE_RESOLUTION_v1.0.md | Author-locked world-structure supplement; SHA-256 8abc8698be3a341a2c6ca3f5674fa27f34fff4c243b4849b73de270aed1377b6 | Author-locked supplement | Reusable | Overlay precedence must be explicit; duplicate mirrors must not be selected by timestamp. |
| D:\ELBA_WORLD\HWS\sources\run001_attempt3\00_AUTHORITY\ELBA_WORLD_PRE_SIMULATION_BASELINE_CORRECTIVE_ADDENDUM_v1.0.1.json | Append-only authority correction; SHA-256 81c4312664a1bd91831b0246b1d9be86a9b103b6aa2bc07d433e053b8cf25a27 | Supersedes affected status fields while binding capability 1.3.1 and launch 1.0.2 | Reusable | Detached current authority can differ from status text embedded in an older snapshot. Resolver must evaluate sidecars, not trust one internal label. |
| D:\ELBA_WORLD\HWS\sources\run001_attempt3\00_AUTHORITY\EUROPE_1890_CAMPAIGN_QUALIFICATION_ACCEPTANCE_v1.3.1.json | Detached capability acceptance | CAMPAIGN_QUALIFIED | Reusable | Grants capability qualification, not Canon or runtime-official authority. |
| D:\ELBA_WORLD\HWS\sources\run001_attempt3\00_AUTHORITY\EUROPE_1890_DAY1_LAUNCH_AUTHORITY_v1.0.2.json | Detached launch authority | Accepted launch authority | Reusable | Applies only to the bound package identity. Authority must never be inferred from a similar filename/version. |
| D:\ELBA_WORLD\History\CanonicalTimeline\ELBA_WORLD_CANONICAL_TIMELINE_1891_01_v1.0.json | January post-boundary Canon timeline | Frozen later-period Canon | Obsolete/reference-only for initial state | Valid for later historical comparison, but using it at Day 0 would introduce future leakage. |
| D:\ELBA_WORLD\Archive\CanonicalReleases\1891_02\ELBA_WORLD_1891_02_CANON_PUBLICATION_PACKAGE_v1.0.zip | February Canon publication; SHA-256 7ac39753d860614824b667da287a6d3ab87e0f25fc92abe732380010391e74e4 | Final published Canon for February | Obsolete/reference-only for initial state | Later publication is not an initialization source. |
| D:\ELBA_WORLD\Packages\Ready\ELBA_WORLD_1891_03_08_OFFICIAL_HISTORICAL_TRANCHE_v1.0.elba | March-August tranche package | Terminal checks pass, but canon_granted=false and actual freeze remains pending | Obsolete/reference-only | Must not be promoted by filename (“OFFICIAL”) or terminal validation alone. |

## 4. World State, actor, country, institution, and EHS/HWS assets

| Asset path | Asset type | Authority status | Class | Migration risk / permitted use |
|---|---|---|---|---|
| D:\ELBA_WORLD\HWS\sources\day1_launch_v1.0.2\baseline\ELBA_WORLD_EUROPE_1890_CAPABILITY_PACK_DYNAMIC_CAMPAIGN_HARDENED_CANDIDATE_v1.3.1.zip | Capability archive; 328 manifest entries; SHA-256 f0ac5c258612ae2cdbb14ef8febcd6e33649f7eb557250836ffe7aa9bdd0880d | Campaign-qualified by detached acceptance; not Canon | Convertible | 67,760,546 uncompressed bytes. Must enforce archive limits, CRC/hash inventory, safe paths, and sidecar authority overlay. |
| D:\ELBA_WORLD\HWS\sources\day1_launch_v1.0.2\baseline\EUROPE_1890_DYNAMIC_CAMPAIGN_HARDENED_CANDIDATE_MANIFEST_1.3.1.json | Detached capability manifest; SHA-256 0e5770054558893585913baacc95b856d13420134197608095c1649df588ba77 | Identity/integrity record | Reusable | Suitable for content allowlisting; not a source of historical facts. |
| Capability archive members init/DAY0_HWS35_STATIC_STATE.json, requirements/derivation registries, priors, and anchor | Pre-realization static initialization set | Qualified model input, not Canon | Obsolete/reference-only for realized Day 0 | Static set has 230 actors, while accepted realization has 233. Mixing them silently would create a split world. |
| D:\ELBA_WORLD\HWS\sources\day1_launch_v1.0.2\realization\EUROPE1890_DAY0_ACTUAL_REALIZATION.json | HWS-STATE-3.5 realized Day-0 state; 24,574,382 bytes; SHA-256 7516a2079050c2e5044c00bf2afc9209f162bea9cf28e07233d2632de5340ecd | Accepted Actual run input; explicitly not Canon | Convertible | Best numeric candidate, but large and heterogeneous. It has 64 structural countries and 233 runtime actors; conversion must retain source selectors, numeric classification, unknowns, and realization identity. |
| D:\ELBA_WORLD\HWS\authoritative\sealed\ELBA_WORLD_EUROPE_1890_DAY1_LAUNCH_PACKAGE_v1.0.2.zip | Sealed launch archive; 59 members; 104,607,506 uncompressed bytes; SHA-256 46882cbd2ac5af02fde48b4d623765fbd3cf2b367a871eab208a5686b78bbc8c | Launch-authorized package; not Canon | Convertible | Validate all 59/59 members and bind detached authority before reading payloads. Do not extract wholesale into the runtime repository. |
| Launch archive member checkpoint/EUROPE1890_PRELAUNCH_CHECKPOINT.json | HWS32 checkpoint, zero events; 33,932,262 bytes; member SHA-256 f60269a7a3ab045e9b28fb5cd0ea3ae1cdb4ab95ddc829b7effb53deb38204c0 | Accepted technical launch state | Convertible | Native checkpoint is not an ELBA runtime checkpoint. Requires an explicit field-by-field adapter; never deserialize as trusted runtime code. |
| D:\ELBA_WORLD\HWS\sources\run001_attempt3\01_IDENTITIES\EUROPE1890_DAY1_LAUNCH_CONFIG.json | Launch configuration; 64 country IDs and registry hashes; SHA-256 2065414c2b2b23393e8369b422e5503e23a178dd8f551c3162ffd982545a838f | Bound launch configuration | Reusable | Country universe and registry bindings are useful validation inputs. Seed integers require exact parsing; JavaScript-style number coercion can lose precision. |
| Capability ontology/actors, ontology/institutions, entity_identity_registry and mapping members | Identity and ontology registries | Qualified engineering identity layer; not historical fact authority | Reusable | Observed universes differ: 68 ontology actors, 45 institutions, 248 identities, 64 structural countries, 233 runtime actor states. These counts must not be equated. GER_CONF/ITA_CONF are procedural composites; ARG/BIH_PROT are registry-only cases. |
| Capability datasets/economic, military, spatial, diplomacy | Domain datasets | Many fields remain QUALIFIED_UNKNOWN | Convertible | Missing trade, migration, global closure, and other coverage cannot be filled with zero or generic defaults. Unknowns must survive conversion. |
| D:\ELBA_WORLD\HWS\authoritative\sealed\HWS_3.5.0_RELEASE.zip | Sealed HWS 3.5 software/model release; SHA-256 75a1eb96b2d0f3443e969dd1689abb960b4f925bcc16d34c99e41340c3f723af | Accepted/frozen HWS mechanism baseline | Reusable | Reuse schemas and semantic contracts by reference. Do not treat mechanism code or synthetic examples as historical facts. |
| D:\ELBA_WORLD\HWS\sources\hws350\HWS_3.5.0_RELEASE\docs\HISTORICAL_AGENCY_3.4.md, INSTITUTION_PROCEDURE_CONTRACT_3.4.md, PROCEDURE_SEMANTICS_3.5.md | Agency, lifecycle, institution, and procedure contracts | Qualified model semantics | Reusable | Suitable for later adapter design. They define mechanisms, not the particular historical state of an actor. |
| D:\ELBA_WORLD\HWS\sources\hws350\HWS_3.5.0_RELEASE\hws32\agency.py and actors.py | Historical agency/actor implementation | Model implementation | Convertible | Importing code directly would couple runtimes. Prefer a versioned data adapter and conformance vectors. |
| HWS federates demography.py, political_transition.py, international_order.py, attribution.py | Population, political-order, international-order, and causal-attribution model components | Generic/coarse/approximate mechanisms | Convertible | Not Canon and not causal identification. Any reuse requires model-risk labeling and independent validation. |
| D:\ELBA_WORLD\ENGINEERING_TRANSITION_2026_08\ROUND_2_WORKSPACE\migrations\mappings\europe1890-legacy-id-map.json | V3 legacy identity map; SHA-256 bf1d9114b954c8c29b9e5decf21e4896a21c949c5c8a5f34d67e9264b81e5a1d | Nonofficial mechanical import binding | Reusable | Read-only identity mapping only. It carries no historical assertion and remains inside a protected baseline. |
| ROUND_2_WORKSPACE migration contracts and conformance artifacts | V3 engineering contracts | PASS_NONOFFICIAL_ARCHITECTURE_CONFORMANCE; release candidate false | Reusable | Useful for interface/schema compatibility, never for historical/Canon authority. Existing migration tooling targets the later August actual state, not 1891 Day 0. |
| D:\ELBA_WORLD\HWS\sources\run001_attempt3\03_RAW_OUTPUT and 04_TRACE | Day-1 run output and trace | Actual-run result, post-boundary | Obsolete/reference-only for initial state | Output is temporally downstream. It may later support replay tests, never initial-state backfill. |

## 5. EHS, observation, and writing assets

| Asset path | Asset type | Authority status | Class | Migration risk / permitted use |
|---|---|---|---|---|
| D:\ELBA_WORLD\EHS\current.json and D:\ELBA_WORLD\EHS\v1.0.0 | Active EHS pointer, schemas, policy, validator, writing firewall | Active/qualified evidence methodology; zero-tick; not a simulator | Reusable | The firewall is directly reusable as a design constraint: raw world/actor state, latent state, RNG, private perception, and raw trace must not flow to Writer. |
| D:\ELBA_WORLD\EHS\state\source_ecology_current.json and D:\ELBA_WORLD\EHS\baselines\source_ecology\Europe-1890\v1.0.0 | Source ecology baseline and active pointer | Active/qualified epistemic framework; HWS/Canon effect NONE | Reusable | Supports evidence-family, horizon, silence, and trace-expectation validation. Silence is not absence; trace expectation is not a document. |
| D:\ELBA_WORLD\EHS\state\ehrp_1891_01_02_current.json and D:\ELBA_WORLD\EHS\research\pilots\evidence_horizon\1891-01_02\v1.0.0 | Evidence-horizon research pilot | Qualified research layer; no Canon/Actual grant | Convertible | May later annotate observation admission. It cannot alter initial world values or certify a simulation. |
| D:\ELBA_WORLD\SIMULATION_RUNTIME_2026_09\src\elba_simulation_runtime\world_trace.py | Current deterministic diagnostic WorldTrace | Nonofficial runtime diagnostic | Reusable | Correct downstream target for simulated trace. It is not historical evidence. |
| Current runtime observation.py and writing.py plus schemas | Sanitized Observation Package and observation-only writer boundary | DRAFT_NONOFFICIAL / NOT_CONNECTED | Reusable | Preserve exact-type/shape gating and authenticate committed artifacts. Do not connect EHS without a separate admission decision. |
| D:\ELBA_WORLD\History\GeneralHistory January/February prose and prose-audit artifacts | Later historical writing products | Superseded draft/example or later publication-stage material | Obsolete/reference-only for initial state | Never use prose to synthesize Day-0 numerical values. |

## 6. Entity reconciliation findings

The following cardinalities describe different layers and are not errors by
themselves:

| Layer | Count | Meaning |
|---|---:|---|
| Canon boundary divergent actor skeletons | 22 | Canon-relevant boundary assertions, not full runtime coverage |
| Structural countries in Day-0 Actual realization | 64 | Country-level structural state |
| Ontology actors | 68 | Ontological actor registry |
| Runtime actor states in Day-0 Actual realization | 233 | HWS evolving actor state objects |
| Entity identities | 248 | Identity registry entries |
| Institutions | 45 | Institutional registry |
| Static pre-realization actors | 230 | Earlier input stage; must not be mixed with the 233-actor realization |
| Current SR1/SR6 compatibility actors | 5 | AUT, GBR, OTT, PRU, RUS government projection only |

The SR6 candidate intentionally remains at the last row. It proves the package
boundary and compatibility contract; it does not claim that five government
actors constitute the historical world.

## 7. Reuse decision

Directly reused in the minimum implementation:

- the existing provenance-bound SR1 InitialState, including its exact Canon
  boundary, Day-0 realization, and V3 legacy-map source references;
- the existing deterministic five-actor SR1 projection;
- content hashes, dates, classifications, warnings, and zero-authority
  declarations;
- current WorldTrace, Observation Package, checkpoint, pause/resume, and
  writing-firewall behavior.

Requires conversion before broader use:

- the 64-country/233-actor Day-0 realization;
- HWS actor, institution, agency, lifecycle, military, economic, diplomatic,
  population, and political-order structures;
- composite and registry-only identity cases;
- EHS source-ecology/evidence-horizon annotations;
- HWS native checkpoint and archive packages.

Excluded from initialization:

- later January/February Canon, March-August candidate tranche, and Day-1 run
  output;
- superseded capability/launch versions and the 230-actor static state when a
  233-actor accepted realization is selected;
- synthetic examples, historical prose, generic model defaults, and any
  post-1890 legacy worldline.

## 8. Migration risks

1. Authority drift: embedded status can be stale relative to detached
   acceptance/corrective sidecars.
2. Identity collapse: 22/64/68/233/248/45 represent different universes.
3. Unknown destruction: QUALIFIED_UNKNOWN, OPEN_EVIDENCE, and absent-by-design
   fields must not become numeric zero.
4. Temporal leakage: no 1891 event, narrative, trace, or publication may
   populate 1890-12-31.
5. Archive attacks: nested ZIPs need path containment, duplicate-member,
   compression-size, count, CRC, and hash checks before extraction.
6. Numeric nondeterminism: large seed integers, floating-point canonicalization,
   duplicate JSON keys, NaN, and Infinity require strict handling.
7. Time syntax: legacy forms such as T24:00 need an explicit normalized
   semantics rather than permissive parser behavior.
8. Authority escalation: converter output must never inherit Canon, Actual,
   official-run, or publication grants.
9. EHS leakage: runtime internals cannot be presented as evidence or passed to
   Writer.
10. Licensing: discovered engineering assets do not establish a new
    redistribution license for copied bulk payloads.

## 9. Boundary compliance

No source asset was deleted, cleaned, rewritten, normalized in place, or copied
wholesale. No change was made to FINAL_CLOSURE_2026_09,
ENGINEERING_TRANSITION_2026_08, ROUND_2_WORKSPACE, any frozen tag, or Canon.
All implementation and documentation changes are confined to
D:\ELBA_WORLD\SIMULATION_RUNTIME_2026_09.

Post-implementation read-only rehashes matched the discovery identities:

| Protected source | Verified SHA-256 |
|---|---|
| Capability pack 1.3.1 | f0ac5c258612ae2cdbb14ef8febcd6e33649f7eb557250836ffe7aa9bdd0880d |
| Day-0 Actual realization | 7516a2079050c2e5044c00bf2afc9209f162bea9cf28e07233d2632de5340ecd |
| Sealed HWS 3.5 release | 75a1eb96b2d0f3443e969dd1689abb960b4f925bcc16d34c99e41340c3f723af |
| Protected V3 legacy ID map | bf1d9114b954c8c29b9e5decf21e4896a21c949c5c8a5f34d67e9264b81e5a1d |
