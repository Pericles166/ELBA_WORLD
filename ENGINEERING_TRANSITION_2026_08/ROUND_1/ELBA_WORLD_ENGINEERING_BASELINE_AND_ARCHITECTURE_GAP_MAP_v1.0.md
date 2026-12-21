# ELBA WORLD Engineering Baseline and Architecture Gap Map

**Document:** `ELBA_WORLD_ENGINEERING_BASELINE_AND_ARCHITECTURE_GAP_MAP_v1.0.md`  
**Version:** 1.0  
**Date:** 2026-08-25 (Asia/Shanghai)  
**Round:** Codex Round 1 of 2  
**Artifact role:** Engineering baseline reconciliation and architecture-to-system map  
**Implementation performed:** No substantive V3 implementation  
**Simulation / official run / qualification performed:** None

## 0. Control and interpretation

This document converts the approved architecture into an engineering baseline. It does not reopen approved architecture questions, grant qualification, change Canon or Actual, or treat a prior review finding as a design decision.

The controlling architecture artifacts were verified byte-for-byte:

| Controlling artifact | SHA-256 | Effective use |
|---|---|---|
| `ARCH_REVIEW_2026_08/RESOLUTION/ELBA_WORLD_ARCHITECTURE_DECISION_RESOLUTION_v1.0.md` | `c5a312122e40cd3fbddd20dd39b77b810bb2df91aca5a6b9c08bd81df311e718` | Current conceptual and governance architecture resolution |
| `ARCH_REVIEW_2026_08/RESOLUTION/ELBA_WORLD_ARCHITECTURE_BASELINE_STATUS_v1.0.md` | `75481038b272e7c8ecc5a432c68b70446770b85c095ba47f16e65b84059cac93` | Architecture-baseline status at resolution time |

The resolution makes `META-ARCH-001` **APPROVED** and `DEC-ARCH-001…017` **APPROVED WITH CONDITION**, without substantive amendment. The second file records that specification had not begun at that time. The Project Author's later Round-1 authorization is the scope-correct authority for the specification and safe-workspace preparation performed here; it does not retroactively rewrite either resolution artifact.

Classification terms used below are factual roles, and one component may carry several:

`ACTIVE`, `AUTHORITATIVE`, `RUNTIME`, `SOURCE`, `CONTROL_PLANE`, `REVIEW_ONLY`, `SUPERSEDED`, `ARCHIVAL_EVIDENCE`, `GENERATED`, `REGENERABLE`, `PLACEHOLDER`, `UNKNOWN`.

Support classifications are exactly:

`SUPPORTED`, `PARTIALLY_SUPPORTED`, `ABSENT`, `CONTRADICTED`, `SPECIFICATION_REQUIRED`, `NOT_APPLICABLE_AT_CURRENT_LAYER`, `UNKNOWN`.

## 1. Reconciled engineering state

### 1.1 State lanes and clocks

There is no valid single `current_month` for ELBA WORLD.

| Lane / clock | Current local state | Authoritative evidence |
|---|---|---|
| Architecture decision time | Resolution effective 2026-08-25 | Controlling RESOLUTION files above |
| Foundational Canon | 1814–1890 frozen | Approved architecture and existing launch/governance lineage |
| Actual execution frontier | `1891-08-31T24:00:00`; non-Canon | March–August tranche state and final checkpoint |
| Local Canon frontier | `1891-02-28T24:00:00` | February Freeze Gate decision and exact config bindings |
| EHS epistemic/research frontier | February context; EHRP H1 pilot, no mature General History | EHS active pointers and EHRP status |
| Tranche lifecycle | `TERMINAL_PASS`; 6/6 children; `canon_granted=false`; stopped for Main Governance review | `HWS/official_tranches/tranchectl/ELBA1890_TRANCHE_1891_03_08_001/TRANCHE_STATE.json` |
| Control Center runtime | v1.2.0 | Current executable and installation evidence |
| Controller qualification display | hwsctl 1.1.0 `QUALIFIED`, but live subject differs from qualified bytes | Active config, runtime `.pth`, qualified inventory and current inventory |
| System transaction / supersession time | Artifact-specific install, activation, authority and decision timestamps | Manifests, pointers, activation evidence, latches and decisions |

The approved eight-clock contract is also audited independently of those operational lanes:

| Normative clock | Current evidence | Current limitation |
|---|---|---|
| Occurrence / world-valid time | HWS state, event and checkpoint effective times through 1891-08-31 24:00 | Primarily month-bound; not a general multi-cadence process clock |
| Actor-knowledge time | perception records and information cutoffs | Record refresh can advance while foreign broad priors remain unchanged |
| Record creation / revision time | artifact timestamps, manifests and EHS revision fields | Not consistently separated from asserted historical validity |
| Archive / access time | source/evidence locators and partial access doctrine | No complete source-production, survival and access-event chain |
| EHS acquisition time | active EHS/Source Ecology/EHRP pointers and pilot records | Acquisition is not a consistently content-bound first-class event |
| Interpretation / review time | EHS analysis, red-team and synthesis artifacts | Reviewer identity and immutable review-input binding are incomplete |
| Publication time | Canon/prose/product artifacts | Product completion, publication and Canon are not uniformly typed as separate decisions |
| System transaction / supersession time | installs, activation records, latches, decisions and pointers | Present-state reduction is fragmented and stale declarations remain locally visible |

`Governance/ELBA_WORLD_CURRENT_PRODUCTION_LIVE_STATE_v1.0.json` is a January-era snapshot, not a reliable current aggregate. February live-state mirrors contain a valid February Canon section but stale execution, GUI and March non-execution fields. EHS pointer language about March non-execution is also stale as an execution fact, while its February epistemic boundary remains valid. A V3 present-state reducer must resolve statements by scope, valid time, transaction time, authority and supersession rather than selecting one newest-looking file.

### 1.2 Current component and authority map

| Component | Exact current path / identity | Actual role | Current classification | Engineering interpretation |
|---|---|---|---|---|
| Approved architecture | `ARCH_REVIEW_2026_08/RESOLUTION/` | Governing architecture requirements | `AUTHORITATIVE` | Controls Round-1 specification; does not itself qualify or deploy code |
| Earlier reviews and consolidation | `ARCH_REVIEW_2026_08/BASELINE_CONSOLIDATION/`, `INDEPENDENT_ARCHITECTURE_REVIEW/`, Phase 1B files | Evidence and finding lineage | `REVIEW_ONLY`, `ARCHIVAL_EVIDENCE` | Inputs to reconciliation; superseded proposal language cannot override RESOLUTION |
| HWS 3.5.0 sealed release | `HWS/authoritative/sealed/HWS_3.5.0_RELEASE.zip`, SHA `75a1eb96b2d0f3443e969dd1689abb960b4f925bcc16d34c99e41340c3f723af` | Frozen Core artifact | `AUTHORITATIVE`, `ARCHIVAL_EVIDENCE` | Detached governance accepts these exact bytes |
| HWS 3.5.0 extracted tree | `HWS/sources/hws350/HWS_3.5.0_RELEASE/` | Readable source mirror | `SOURCE` | 211 listed release members match `SHA256SUMS.txt`; not a mutable V3 target |
| HWS wheel | `.../dist/hws32-3.5.0-py3-none-any.whl`, SHA `466fe279754241be69dabe3b816c9e69d70a3c2a6ed20623d691a5683e8144f2` | Installable runtime source | `SOURCE`, `AUTHORITATIVE` by hash binding | Installed package metadata binds this wheel hash |
| Installed HWS runtime | `HWS/envs/europe1890-win31210/` | Python 3.12.10 execution environment | `ACTIVE`, `RUNTIME` | Installed `hws32` 3.5.0 source matches extracted package; legacy direct URL points to `D:/HWS` but hash is current |
| Windows platform qualification | `HWS/governance/EUROPE1890_WINDOWS_EXECUTION_PLATFORM_QUALIFICATION_v1.0.0.json`, SHA `bd6c6d2d8622767f62a9842ecdca3c17ff517017d5bee3571b8df41bb0aace32` | Narrow platform qualification | `AUTHORITATIVE`, `ARCHIVAL_EVIDENCE` | Does not qualify Global/historical/causal scope |
| Day-1 launch package | `HWS/authoritative/sealed/ELBA_WORLD_EUROPE_1890_DAY1_LAUNCH_PACKAGE_v1.0.2.zip`, SHA `46882cbd2ac5af02fde48b4d623765fbd3cf2b367a871eab208a5686b78bbc8c` | Exact launch input | `AUTHORITATIVE`, `ARCHIVAL_EVIDENCE` | Preserve immutable |
| Europe-1890 Capability | `HWS/sources/day1_launch_v1.0.2/baseline/ELBA_WORLD_EUROPE_1890_CAPABILITY_PACK_DYNAMIC_CAMPAIGN_HARDENED_CANDIDATE_v1.3.1.zip`, SHA `f0ac5c258612ae2cdbb14ef8febcd6e33649f7eb557250836ffe7aa9bdd0880d` | Active campaign world/capability input | `ACTIVE`, `AUTHORITATIVE`, `SOURCE` | Regional capability, not a complete global world |
| Day-0 realization | `HWS/sources/day1_launch_v1.0.2/realization/EUROPE1890_DAY0_ACTUAL_REALIZATION.json`, SHA `7516a2079050c2e5044c00bf2afc9209f162bea9cf28e07233d2632de5340ecd` | Actual lineage anchor | `AUTHORITATIVE`, `ARCHIVAL_EVIDENCE` | Must never be silently reinterpreted |
| February Canon checkpoint | `HWS/sources/canonical_1891_02/EUROPE1890_DAY1_POST_BATCH_CHECKPOINT.json`, SHA `64037d67e79287017f658a2970d8eaec3e888d4b07f9f75df64cd1de77c86e70` | Current local Canon continuation head | `ACTIVE`, `AUTHORITATIVE` | Canon through February only |
| March–August Actual | `HWS/official_runs/hwsctl/ELBA1890_TRANCHE_1891_03_08_001_*` | Completed bounded Actual outputs pending Freeze/Canon | `ACTIVE`, `AUTHORITATIVE` within the Actual lane, `ARCHIVAL_EVIDENCE`, `GENERATED` | Seven official result directories exist including February; not self-promoted to Canon |
| Latest Actual checkpoint | `...1891_08_M06/output/EUROPE1890_DAY1_POST_BATCH_CHECKPOINT.json`, SHA `2af580449ccb623ef29aece11a67abedf30e76bde73fa1e7e1d6bc1e1c5d4fde` | Latest execution checkpoint | `ACTIVE`, `ARCHIVAL_EVIDENCE` | Candidate parent for a separately authorized successor migration; never edited in place |
| hwsctl base qualification | `HWS/governance/EUROPE1890_HWSCTL_CONTROLLER_QUALIFICATION_v1.0.0.json`, SHA `1293f369282e1e7e70227ea1ad92101da35bef70840c57ab07000ca56e6f71d2` | v1.0 base-controller qualification | `AUTHORITATIVE`, `ARCHIVAL_EVIDENCE` | One predecessor in the controller qualification chain; not by itself the later 41-file inventory |
| hwsctl v1.1 policy/activation evidence | `HWS/governance/EUROPE1890_HWSCTL_OFFICIAL_MODE_POLICY_QUALIFICATION_v1.1.0.json`, SHA `babbc604da1e898ddc086013485b7e50c622704d0e9beece25bd1a45f2053d75`; `HWS/evidence/qualification/HWSCTL_V1_1_OFFICIAL_MODE_ACTIVATION_EVIDENCE.zip`, SHA `69432ca2740ac31b724390938117013f5f98e90c50554d5f52ea2c3ec348f014` | Policy qualification and exact 41-file inventory activation evidence | `AUTHORITATIVE`, `ARCHIVAL_EVIDENCE` | ZIP entry `HWSCTL_V1_1_PROJECT_INVENTORY.json` binds the 41-path hash/size inventory but does not contain the 41 source payloads. Read it with base qualification, activation authority and qualification latch; none grants a same-version qualified successor. |
| hwsctl current source | `HWS/controller/hwsctl/`; runtime `.pth` points to its `src` | Live execution controller | `ACTIVE`, `RUNTIME`, `CONTROL_PLANE`, `SOURCE` | 40 managed files; qualification binding unresolved; cannot be called a qualified successor |
| hwsctl active config | `HWS/config/hwsctl/europe1890.json`, SHA `e0c395bc146e2922b321cc0eda426293c708a699db7042c3591f8360750daf52` | Runtime routing and trust-path configuration | `ACTIVE`, `CONTROL_PLANE` | Critical trust-routing surface; not authority merely because it is current |
| tranchectl | `HWS/tools/tranchectl/tranchectl.py`, SHA `3b446f98512ae828b973193ea70ba814f49a98c0b87d7bd1cf7f7fce11aa5253` | Bounded tranche orchestration | `ACTIVE`, `CONTROL_PLANE`, `SOURCE` | No independently named tranchectl qualification artifact found |
| Control Center current executable | `HWS/apps/HWSControlCenter/current/HWSControlCenter.exe`, v1.2.0, SHA `5b6ce69daaa1f7e228651e3bab0b21f207360e340c0202d7367d408ecbfad4ed` | Installed operator GUI | `ACTIVE`, `RUNTIME`, `CONTROL_PLANE` | Local install evidence binds the executable; Authenticode is not signed |
| Control Center v1.2 source | `HWS/apps/HWSControlCenter/src/v1.2.0/` | Current GUI source | `SOURCE` | 19/19 source-inventory entries match; no independent reproducible-build attestation |
| Earlier Control Centers | `src/v1.0.3`, `v1.1.0`, `v1.1.1`; three `previous_*` executables | Rollback/install lineage | `SUPERSEDED`, `ARCHIVAL_EVIDENCE` | Do not delete; their bin/obj products are regenerable only after baseline protection |
| EHS 1.0.0 | `EHS/v1.0.0/`; pointer `EHS/current.json` | Active methodology/contracts | `ACTIVE`, `AUTHORITATIVE`, `SOURCE` | 35/35 manifest members match; not a resident Agent runtime |
| Source Ecology 1.0.0 | `EHS/baselines/source_ecology/Europe-1890/v1.0.0/` | Active source-ecology methodology/data baseline | `ACTIVE`, `AUTHORITATIVE` | 37/37 manifest members match; generic trace routes do not create missing world causality |
| EHRP pilot | `EHS/research/pilots/evidence_horizon/1891-01_02/v1.0.0/` | Active qualified research pilot | `ACTIVE`, `REVIEW_ONLY`, `ARCHIVAL_EVIDENCE` | 33/33 members match; eight H1 episodes; not a product runtime |
| Governance roots | `HWS/governance/`, `Governance/` | Mixed active authority, decisions and historical snapshots | `AUTHORITATIVE`, `ARCHIVAL_EVIDENCE`, some stale display declarations | Authority must be resolved per artifact, scope and supersession |
| Canon history | `History/CanonicalTimeline/`, `Archive/CanonicalReleases/1891_02/` | Current local Canon products and immutable release | `AUTHORITATIVE`, `ARCHIVAL_EVIDENCE` | January and February only |
| General History files | `History/GeneralHistory/` | Earlier prose products | `SUPERSEDED`, `ARCHIVAL_EVIDENCE` under later EHS disposition | Must not be displayed as mature current history without exact product authority |
| AI Review exports | `Exports/AI_Review/` | Review packages | `REVIEW_ONLY`, `ARCHIVAL_EVIDENCE`, `GENERATED` | Preserve; not authority |
| Staged/imported tranche packages | `Packages/Ready/`, `Governance/RunPackages/Imported/`, parent tranche copies | Intake/execution provenance of same bounded tranche | `ARCHIVAL_EVIDENCE` | Apparent duplicates have different provenance roles and are not disposable |
| Architecture transition outputs | `ENGINEERING_TRANSITION_2026_08/ROUND_1/` | Round-1 engineering specification | `SOURCE`, `REVIEW_ONLY` until separately approved/used | Does not modify active product |
| Isolated Round-2 workspace | `ENGINEERING_TRANSITION_2026_08/ROUND_2_WORKSPACE/` | Safe development root | `SOURCE`, development only | Independent Git baseline; no V3 functionality in Round 1 |

### 1.2.1 Exact governance and qualification lifecycle anchors

The broad Governance-root row above is not a status shortcut. The locally evidenced chain includes these distinct artifacts and lifecycle meanings:

| Subject | Exact artifact / SHA-256 | Present reconciliation |
|---|---|---|
| Standing delegation | `HWS/governance/ELBA_WORLD_MAIN_GOVERNANCE_STANDING_DELEGATION_v1.0.json`, `46909f362e7f8ca4236495984942da626d0d0e187f49303f76e5296323b18af6` | Base delegation remains effective except where expressly amended |
| Tranche delegation overlay | `Governance/Methodology/Tranche/ELBA_WORLD_MAIN_GOVERNANCE_STANDING_DELEGATION_ADDENDUM_v1.1.json`, `90d98016f479ba74e28b04ba8690b52adc253c056305618388c73e3985c4c844` | Scope-specific addendum; does not erase base lineage |
| Local continuation qualification | `HWS/governance/ELBA_WORLD_OFFICIAL_LOCAL_CONTINUATION_AUTHORITY_QUALIFICATION_v1.0.json`, `0f11006795a5a0a19ee4970ef8b26c9f1ee74ff634cbd540aca3e25b2964e48f` | Exact legacy continuation authority qualification; not a V3 migration/activation grant |
| hwsctl official-mode activation authority | `HWS/governance/ELBA_WORLD_HWSCTL_V1_1_OFFICIAL_MODE_POLICY_ACTIVATION_AUTHORITY_v1.0.json`, `ca9f6bef6e658a761928c606e7a12046d2c174f9d332e0f9b49e2633a8ce5cd8` | Authorizes its named v1.0-to-v1.1 capability, not arbitrary later bytes |
| hwsctl v1.0 base qualification | `HWS/governance/EUROPE1890_HWSCTL_CONTROLLER_QUALIFICATION_v1.0.0.json`, `1293f369282e1e7e70227ea1ad92101da35bef70840c57ab07000ca56e6f71d2` | Narrow base subject in the qualification lineage |
| hwsctl v1.1 policy qualification/latch/evidence | policy qualification `babbc604da1e898ddc086013485b7e50c622704d0e9beece25bd1a45f2053d75`; latch `7a13a65e19a6bbccd7ff3e4c11e66ee407104b519f424112c4f08b5d71c60bf9`; activation evidence ZIP `69432ca2740ac31b724390938117013f5f98e90c50554d5f52ea2c3ec348f014` | Exact 41-file predecessor chain; current 40-file source is a different subject |
| Europe-1890 capability review | `HWS/sources/run001_attempt3/00_AUTHORITY/EUROPE_1890_DYNAMIC_CAMPAIGN_HARDENED_CANDIDATE_v1.3.1_MAIN_GOVERNANCE_REVIEW.json`, `23946006b075675e9f2df5832feaec5c64c8a7ce3fea0b9ebe6d056b0e3b56e0` | Accepts the named regional capability scope; not global qualification |
| February Freeze/Canon decision | `Governance/Monthly/1891_02/ELBA_WORLD_FEBRUARY_1891_FREEZE_GATE_MAIN_GOVERNANCE_DECISION_v1.0.json`, `17d353c44ff1591d494d9ec4cdd91d91d64dcad14669fb551418a48296bd52e1` | Governs February only and binds the local Canon frontier |
| Parent tranche authority | `HWS/official_tranches/tranchectl/ELBA1890_TRANCHE_1891_03_08_001/TRANCHE_AUTHORITY.json`, `0a454f3cc5d9239737b57af63d92debaab196cd6eebe9a1925e91234bc3c890f` | Issued historical authority whose six child authorities were consumed; not reusable merely because issued files say `ACTIVE_SINGLE_USE` |
| Tranche terminal state | `.../TRANCHE_STATE.json`, `1542f96a8fbdbab5e2d381fcb645883bb834f0ef4a13bd76ffc83cc98db7d27e` | `TERMINAL_PASS`, six of six complete, `canon_granted=false`; child authority-consumption and execution latches are terminal evidence |
| EHS package qualification/activation | `EHS/v1.0.0/19_EHS_PACKAGE_QUALIFICATION_v1.0.json`, `48fa3cc521d9f69f502854d780069d9347e7f1c8c4b6cc44e3dd2b568b539aad`; activation `15_EHS_AUTHORITY_AND_ACTIVATION_v1.0.json`, `1ca241e7d8017a477b02bb3311bfbc7878cb58fc9e19ac9d5c94072307b7f94e` | Active, scope-bound EHS v1 methodology/package; not an AI-agent runtime or simulation veto |
| Source Ecology qualification/activation | qualification `84b0fe5e444541e8d689b57ec01c883cd64994566105ce0aaae62071e4820fd0`; activation `f36269226f5930ed8d17d8de76e245bbe0366fe496296093672c49b7ed677d70` | Active baseline identity; generic coverage limits remain |
| EHRP pilot qualification | `EHS/research/pilots/evidence_horizon/1891-01_02/v1.0.0/17_PILOT_QUALIFICATION_v1.0.json`, `3c112e991e7ff036a5144b78e35c00c46fa7be1f9a6129d635492847a961ef73` | PASS/active-pointer evidence exists; a standalone local activation-authority artifact was not found, so external reconciliation remains required for that authority assertion |

Resolution section 7 conditions remain explicit production gates: diagnostic/intervention admission; Foundational-Canon correction/supersession authority; maximum global wording plus accepted residual/loss posture; authority for contested representation, continuity and category semantics; EHS release/suspend/correct authority; and a named harm owner/risk posture. Where a local scope-correct authority is not evidenced, the state is `EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED`, not “authority does not exist.” These assignments do not block implementation and MUST fail closed at official activation.

### 1.3 Current world and runtime scale

The current Capability has 248 identity-registry records, including 117 actors, 62 territories, 24 institutions, 14 relations and 13 persons. The actor ontology has 68 entries; runtime has 64 country-shaped structural records and three separate collections of 233 actors, 233 persons and 233 offices. It has 102 trade edges, 101 diplomatic edges, zero migration edges and zero territorial-owner edges.

Qing/China, Japan and Korea/Joseon are absent. No East Asian or South Asian causal node exists. `RUS`, `OTT`, `GBR` and `FRA_2E` act as empire aggregates and most dependencies lack independent causal identity. The same 18-domain country JSON shape is not equal historical or causal resolution. Mandatory-input uncertainty is high: 770/858 economic qualifications, 1,025/1,056 military qualifications, 743/792 spatial qualifications, all trade-flow inputs, and every Tier-B military/spatial input are unknown.

### 1.4 Repository and development reality

The production root is a Git worktree on unborn branch `main`: no `HEAD` commit exists. At the start of Round 1 it had 9,697 staged-added entries and five untracked architecture/reference entries. Therefore:

- there is no production baseline commit or rollback point;
- a Git worktree cannot be safely created from the root;
- committing the mixed production/runtime/evidence tree merely to obtain a branch would be an expansive governance and provenance mutation;
- Round 2 must not develop directly in the production root.

An independent repository has consequently been prepared at `D:\ELBA_WORLD\ENGINEERING_TRANSITION_2026_08\ROUND_2_WORKSPACE`, branch `engineering/v3-complete-implementation`. The immutable preimplementation rollback point is the initial policy-only commit `5d7f214aa81713e034127ea7a1b3341b447ce4fe`; the verified current policy HEAD is the second policy-only hardening commit `00db3ccf62fa5f2504d1c91cfb1d2621174aeee8`. Neither commit contains V3 functionality.

## 2. Prior high-risk finding reconciliation

The HWS, EHS, Governance and product files used by the prior review have no modification timestamps after 2026-08-21; the 2026-08-25 changes are controlling architecture documents. Findings were nevertheless checked against current source rather than copied by label.

| # | Prior finding | Current state | Current evidence / disposition |
|---:|---|---|---|
| 1 | Production order versus `FederationPlan` | `CONFIRMED_CURRENT` | `hws32/federation.py` defines topology; production `core.py` executes supplied order; current federates do not declare `requires`. Round 2 must replace incidental ordering with the DEC-010 scheduler contract. |
| 2 | Write-only qualified contract enforcement | `CONFIRMED_CURRENT` | `core.py` enforces changed write paths only; full state is supplied and actual reads are not constrained. Eight of 31 contracts are qualified, 23 unassessed. |
| 3 | Technical qualification versus historical/global/causal validity | `REQUIRES_IMPLEMENTATION` | Existing HWS release evidence is correctly narrow. DEC-017 fixes five non-transitive profiles and this Round-1 package supplies their contracts; Round 2 must implement them without inheriting status across profiles. |
| 4 | hwsctl qualified/live drift | `CONFIRMED_CURRENT` | Qualified inventory 41, current 40: 36 unchanged, four modified, one removed. Runtime loads current tree. No local exact successor/rebind/requalification evidence. |
| 5 | `official_policy` activation-authority removal | `CONFIRMED_CURRENT` | Current policy SHA `b936785ec5c4b9fd0fa11a89a30ce452318b6cd15d830b3ce34bfe5b532824c3` omits predecessor activation-authority checks; qualified SHA `2e7679566b1deedd7aeb53cd1433bf5057b35aa9ae543f0f8f641ef4903509db`. External approval remains unproven locally. |
| 6 | Doctor/live integrity blind spots | `CONFIRMED_CURRENT` | Doctor does not verify controller tree, live policy hash, import origins or full ambient environment; qualification can return `ALREADY_QUALIFIED` from stored status. |
| 7 | Canon importer trust boundary | `CONFIRMED_CURRENT` | v1.2 importer can install package governance members and patch config `paths`/`hashes`, including upstream trust roots, without authenticated issuer/Canon grant. Code capability confirmed; incident not established. |
| 8 | Lifecycle API not used by production | `CONFIRMED_CURRENT` | Lifecycle calls occur in tests/audit tools, not production federates. |
| 9 | Office succession divergence | `CONFIRMED_CURRENT` | Transfer changes holder but does not atomically rebind fixed actor person/office identity. Current succession rules fail closed and no incident occurred. |
| 10 | No observed core actor evolution | `CONFIRMED_CURRENT` | February/August both have 233 actors; no country/role/authority/risk/goals/bias/information-quality change. |
| 11 | Empty lifecycle/lineage history | `CONFIRMED_CURRENT` | Lifecycle and authorization histories remain empty; no office holder history exceeds one. |
| 12 | World coverage gaps | `REQUIRES_IMPLEMENTATION` | Architecture now approves Global causal presence; the regional boundary is no longer an open architecture choice. |
| 13 | Qing/Japan/Korea and other omissions | `REQUIRES_IMPLEMENTATION` | Approved multi-resolution does not require equal federates. This Round-1 package supplies identity, low-resolution presence and promotion contracts without prescribing “add every country at maximum detail”; Round 2 must implement those contracts. |
| 14 | Trade/finance/migration/environment closure | `REQUIRES_IMPLEMENTATION` | Roster trade/diplomacy exist; global price/capital/migration/territory/environment and other reciprocal chains do not. |
| 15 | Generic-only Source Ecology actor coverage | `CONFIRMED_CURRENT` | Source Ecology mirrors the 68-actor ontology; most profiles are generic and cannot create absent world nodes. |
| 16 | Reviewer identity/independence | `REQUIRES_IMPLEMENTATION` | Current Red-Team schema lacks bound reviewer identity, immutable submission and independent evidence. DEC-013 settles structural independence. |
| 17 | Claim/evidence content binding | `REQUIRES_IMPLEMENTATION` | Current references are plain strings; non-empty/content-bound resolution is not enforced. |
| 18 | AI identity/model/tool provenance | `REQUIRES_IMPLEMENTATION` | Current schemas lack it; this Round-1 package supplies the required Agent identity/run envelope and Round 2 must implement it. |
| 19 | EHS permissions/authority provenance | `REQUIRES_IMPLEMENTATION` | Method doctrine exists but no executable per-activity permission matrix. This Round-1 package supplies a default-deny, non-transitive contract for Round-2 implementation. |
| 20 | Revision dependency awareness | `REQUIRES_IMPLEMENTATION` | Current revision schema lacks content hashes, dependency graph and transitive stale/suspend propagation. |
| 21 | Simulation/Actual/Canon/EHS frontier separation | `REQUIRES_IMPLEMENTATION` | The architecture principle is resolved and artifact frontiers differ, but enforcement is not complete: GUI and `tranchectl` couple progression to EHS/Source Ecology, Canon display is date-derived, and no common exact lane contract exists. |
| 22 | Multiple clocks and state lanes | `REQUIRES_IMPLEMENTATION` | Current artifacts contain partial clocks but no unified typed multi-clock/supersession contract. This Round-1 package supplies the contract and Round 2 must implement it. |

Two additional current Control Center contradictions were confirmed during reconciliation:

1. `MainViewModel.cs` makes active EHS and Source Ecology a prerequisite for the GUI's official-run `CanRun()`. `HWS/tools/tranchectl/tranchectl.py:287-291` independently rejects progression unless exact active EHS and Source Ecology hashes match, while the historical parent-tranche authority also binds those releases. This contradicts the approved future rule that simulation progression is independent of EHS/historian/AI/Canon approval. Round 2 must migrate both GUI and backend admission contracts while preserving the already executed authority chain as evidence.
2. `PackageAndProductServices.cs` derives Canon status from month/file naming and `run month <= Canon month`, rather than an exact Canon decision reference to run/checkpoint/branch hashes. No current mislabeling incident was found, but the code contract is defective.

## 3. META and DEC architecture-to-system matrix

The “HWS disposition” column refers to sealed HWS 3.5.0. `KEEP` means preserve and reuse; `ADAPTER` means add a versioned boundary; `SUCCESSOR` means the new top-level runtime replaces that responsibility without editing sealed bytes. `REPLACE` applies only to an inadequate conceptual implementation, never to archived HWS/Actual evidence.

| Record | Approved requirement, compressed | Current component / exact paths | Support | Exact engineering gap | Owner / dependencies | Specification, migration, qualification and GUI implication | HWS disposition |
|---|---|---|---|---|---|---|---|
| `META-ARCH-001` | Identified integrated subject; independent component versions; authority/status/trust/supersession | HWS manifests/config; EHS pointers; RESOLUTION; fragmented governance | `PARTIALLY_SUPPORTED` | No integrated live-subject manifest; mutable config routes trust; root Git lacks baseline | Cross-layer + Governance; precedes all DEC work | Build baseline/authority registry; migrate by hash without renaming; qualify exact live tree; GUI shows source/runtime/status lineage | `KEEP` + `ADAPTER` |
| `DEC-ARCH-001` | Governed research charter with lane, scope, horizon, cutoff, uncertainty and claim language | EHS research-question schema; HWS scenario/realization identities | `PARTIALLY_SUPPORTED` | No common charter binds execution, analysis and claims | EHS + Governance; depends META, coordinates 002/017 | New ResearchCharter and ClaimPolicy contracts; legacy objects import as limited; EHS/Product profile; GUI research board | `KEEP` + `ADAPTER` |
| `DEC-ARCH-002` | Exact frontier inheritance; no future leakage; distinct Actual/Canon/EHS; narrow invalid-execution block | Day-0/checkpoint/replay; config; tranche state; EHS pointers; current GUI/backend gate | `PARTIALLY_SUPPORTED` | Inheritance omits full global/process/entity ecology; GUI and tranchectl improperly use EHS as progression gates | World Runtime + Governance + GUI; strictly depends META; coordinates with 001 without making it a predecessor | FrontierContract and loss ledger; legacy checkpoints remain immutable; Simulation profile; lane ribbon and independent run gate | `KEEP` + `ADAPTER`; controller/GUI refactor |
| `DEC-ARCH-003` | Minimum historical world with entities, institutions, constraints, causality, observation, global responsibility and harm | `structural.countries`, agency, federates, Capability registries | `PARTIALLY_SUPPORTED` | Country-shaped top level is not the required world/entity/process graph | World Model; depends META/001/002 | New WorldState/registry/process schemas; lossless Europe mapping; Historical World profile; World Explorer | `ADAPTER` + `SUCCESSOR` |
| `DEC-ARCH-004` | Whole-world causal presence and accountable residual boundaries | Europe pack; 68 ontology actors; limited trade/diplomacy | `PARTIALLY_SUPPORTED` | Limited regional actors/flows exist, but there is no global closure or explicit residual interface across required domains | Capability + World Model; depends META/001/003 | CoverageManifest and global domain adapters; preserve current pack by hash; world/causal qualification; map/network UI | `KEEP` legacy pack + `SUCCESSOR` coverage |
| `DEC-ARCH-005` | Eight-dimensional dynamic resolution with promotion/demotion, evidence ceiling, hysteresis and loss debt | `hws32/resolution.py`, `scheduler.py` | `PARTIALLY_SUPPORTED` | Current macro/meso/micro selector changes effort only and has none of the preservation semantics | World Runtime; depends 001/003/004 | ResolutionProfile/Transition/LossLedger; no invented legacy history; world/causal qualification; resolution UI | `REPLACE` current resolution role in successor |
| `DEC-ARCH-006` | Time-bounded agency, representation, authority, beliefs, memory, repertoire and adaptation | `actors.py`, `agency.py`, decision/perception federates | `PARTIALLY_SUPPORTED` | Country-bound fixed actor slots; memory not used for learning; mandate and actor identity can diverge | World Model + Capability; depends 003–005 | AgencyEpisode/DecisionTrace/Mandate; map existing actor IDs; lifecycle/causal qualification; actor view separates truth/belief | `ADAPTER` + `SUCCESSOR` agency |
| `DEC-ARCH-007` | Extensible entity lifecycle/lineage with conservation and causal emergence | Lifecycle API/history slots in `agency.py` | `PARTIALLY_SUPPORTED` | Too few kinds; no production lifecycle; no cross-domain allocation | World Model; depends 002–006 | Entity/Lifecycle/Lineage/Allocation contracts; legacy IDs preserved; migration and rare-transition tests; lineage UI | `KEEP` primitives + `SUCCESSOR` lifecycle |
| `DEC-ARCH-008` | Separate polity/state/government/regime/sovereignty/territory and contested succession | Country politics, offices, territory registries | `PARTIALLY_SUPPORTED` | Limited political/office/territory primitives exist, but facets are collapsed, territorial ownership is empty and succession is not atomic | World Model + Governance; depends 002–007 | Political-order facets, sovereignty bundle, transition allocation; legacy country mapping; world/causal qualification; polity view | `SUCCESSOR` model, legacy adapter |
| `DEC-ARCH-009` | Population, migration, overlapping identities and language dynamics | Demography/culture/migration federates; aggregate country fields | `PARTIALLY_SUPPORTED` | No identity-bearing populations/communities, language domains, contested category lifecycle or migration network | Capability + World Model; depends 003–008 | Population/Identity/Language assertions and flows; preserve aggregate inputs; world/harm qualification; demographic/entity UI | `ADAPTER` + new domain components |
| `DEC-ARCH-010` | Declared causal partial order, multi-cadence time, staged writes, rollback, effects and independent composition qualification | `core.py`, unused `FederationPlan`, manual manifest, monthly tick | `CONTRADICTED` | Incidental list order determines same-month causality; reads unbounded; no general process/feedback transaction | World Runtime; depends 003–009 | CausalContract, scheduler graph, snapshot/projected reads, staged commit, feedback groups; preserve old replay; Simulation/Causal profiles; causal timeline UI | `KEEP` legacy tick; `SUCCESSOR` coordinator |
| `DEC-ARCH-011` | Typed uncertainty, path dependence, and non-confusable Actual/ensemble/counterfactual/benchmark/sensitivity/intervention identities | RNG, realization, ensemble/ROM, checkpoints | `PARTIALLY_SUPPORTED` | No branch manifest/lane/parent/intervention contract; uncertainty lacks complete carrier/evidence/reducibility/dependence/propagation/claim-effect fields; path-dependent carriers lack governed persistence/decay/disruption | World Runtime + Governance; depends 001–010 | Uncertainty, PathDependenceCarrier and Branch manifests; legacy Actual fixed; causal profile; branch/uncertainty UI | `KEEP` RNG/replay + `ADAPTER`/`SUCCESSOR` |
| `DEC-ARCH-012` | World truth → trace/source → observation → evidence → claim/product, with eight independent clocks | HWS truth/perception/events/evidence primitives; EHS O/E/A/N doctrine | `PARTIALLY_SUPPORTED` | No complete source production/survival/access pipeline; occurrence, actor-knowledge, record creation/revision, archive/access, EHS acquisition, interpretation/review, publication and transaction/supersession clocks are not all distinct; diagnostic truth access is not capability-separated | World Runtime + EHS; depends 002/003/006–011 | MultiClock, Source, Observation, EvidenceAdmission and typed refs; import legacy evidence; EHS qualification; source/provenance UI | `KEEP` primitives + `ADAPTER` |
| `DEC-ARCH-013` | Full governed EHS Agent chain and structural reviewer independence; no sovereignty | EHS v1 package/validator; no engine; GUI makes EHS a simulation gate | `PARTIALLY_SUPPORTED` | No Agent runtime/provenance/permissions/immutable review; GUI veto contradicts boundary | EHS + Governance + GUI; depends META/001/011/012 | Complete EHS V3 store/orchestrator/review/product pipeline; legacy import; EHS/Product profiles; full historiography UI | HWS `KEEP`; strict downstream API |
| `DEC-ARCH-014` | Historically valid, contested, versioned categories and compatibility history | Fixed keys/registries; limited aliases | `ABSENT` | Categories cannot form/split/merge/disuse with actor/source/research semantics separated | Shared Contracts + World + EHS; depends META/002/003 | SemanticVocabulary/Assertion/Mapping registries; forward-only migration; material change requalification; category history UI | `ADAPTER` + new semantic registry |
| `DEC-ARCH-015` | Century-scale identity, archive/readability, information loss, memory and stale-product propagation | Checkpoints/replay; archives; limited 360-month test | `PARTIALLY_SUPPORTED` | No generation/semantic migration regime, long entity ecology, dependency propagation or information-debt control | Cross-layer; depends 002–014 | Compatibility/readability policy, archive/loss/dependency ledgers; preserve all old artifacts; all relevant profiles; long-horizon status UI | `KEEP` archives + successor longevity controls |
| `DEC-ARCH-016` | Accountable, evidence-limited harm representation without gamification | Generic event/demographic/security values; no owner/schema | `ABSENT` | Responsibility, affected populations, coercion, silence and long effects are not one governed contract | World + EHS + Governance; depends META/001/003, overlays 006–015 | HarmProcess/HarmRepresentation and steward/profile gates; no retroactive moral Canon; world/EHS/product qualification; non-gamified UI | New cross-layer component |
| `DEC-ARCH-017` | Exact, non-transitive qualification records and five independent profiles | HWS/platform/campaign/controller/EHS narrow qualification artifacts | `PARTIALLY_SUPPORTED` | Cached labels, live drift and category errors; integrated profiles/validity/revocation not implemented | Governance + all criteria owners; common semantics depend strictly on META; each subject profile closes only against its owner DEC/criteria, a profile-closure obligation rather than reciprocal dependency | QualificationEnvelope/Profile/Registry, live attestation and requalification graph; old quals import with exact scope; GUI never displays PASS as truth/Canon | `KEEP` old evidence + new qualification system |

## 4. Protected components and preservation policy

The following are immutable inputs for Round 2 unless a later authority explicitly creates a derived copy; none is an in-place implementation target:

- sealed HWS 3.5.0, extracted release, wheel and release provenance;
- installed production runtime and its package metadata;
- Europe-1890 Capability 1.3.1, Day-1 package and Day-0 realization;
- all official runs, checkpoints, traces, tranches, latches and execution evidence;
- all Canon, History, Archive and Governance artifacts;
- EHS 1.0.0, Source Ecology, EHRP, activation evidence and pointers;
- current and previous Control Center executables, sources and installer evidence;
- controlling architecture resolution and all architecture-review lineage;
- source packages needed for replay, rollback or provenance.

Round 2 builds additive successor code in the isolated repository. HWS 3.5.0 remains a named dependency and legacy compatibility kernel. Its event hashing, checkpoint/replay, RNG addressing, identity concepts, exact deadline arithmetic and specialist federates are reused through versioned projections. The successor replaces only the top-level responsibilities that conflict with the approved architecture: country-centric world ontology, incidental federate ordering, fixed actor slots, effort-only resolution and incomplete observation boundary.

## 5. Exact V3-relevant technical debt

| Debt ID | Current debt | Required Round-2 closure |
|---|---|---|
| `TD-IDENTITY-01` | Fragmented component/status identity and no live integrated subject | Content-bound integrated baseline and status/supersession resolver |
| `TD-CTRL-01` | Live hwsctl differs from qualified subject | Exact successor provenance, live conformance, independent qualification/rebind when authorized |
| `TD-TRUST-01` | Delivery/config can rebind upstream authority and qualification roots | Immutable trust-root policy, authenticated authority and strict package key allow-list |
| `TD-DOCTOR-01` | Doctor cannot detect source/import/environment drift | Full controller tree, module-origin, interpreter/native library, config and authority attestation |
| `TD-WORLD-01` | Regional country table stands in for world ontology | Typed global entity/relation/process/network state with explicit residual boundaries |
| `TD-TIME-01` | Manifest list order is hidden causal theory | Enforced causal partial order, projected reads, staged writes, rollback and feedback semantics |
| `TD-ENTITY-01` | Lifecycle APIs are dormant and polity/territory/population identity is incomplete | Production lifecycle/lineage engine and conservation allocator |
| `TD-AGENCY-01` | Actor identity/preferences are fixed and succession is non-atomic | Interval-bound agency episodes, evolving cognition and atomic mandate/holder rebinding |
| `TD-RES-01` | Resolution changes effort only | Eight-dimensional resolution, evidence ceilings, hysteresis, latent backing and loss debt |
| `TD-GLOBAL-01` | External trade/finance/migration/environment/security/etc. can disappear | Domain coverage manifests and reciprocal low-resolution causal interfaces |
| `TD-BRANCH-01` | Runs/realizations do not encode all governed branch lanes | Non-confusable branch manifests and semantic RNG identity |
| `TD-OBS-01` | Perception refresh, source production, observation and evidence are incomplete/conflated | Multi-clock trace/source/observation/evidence pipeline with capability isolation |
| `TD-EHS-01` | EHS is a method package, not an Agent system | Content-addressed Agent workflow, permissions, provenance, review, synthesis and revision engine |
| `TD-REVIEW-01` | Red-Team/Writer Firewall are self-assertable | Immutable submissions, structural reviewer separation, bound adjudication and externally evaluated firewall |
| `TD-CLAIM-01` | Claims/citations/revisions are not content-bound | Typed hashed references, reverse dependency graph and automatic stale/suspend propagation |
| `TD-HARM-01` | Harm has neither owner nor adequate representation | Typed harm process/representation plus accountable fail-closed governance profile |
| `TD-GUI-01` | Four-page HWS shell conflates lanes and lacks world/EHS/governance views | Full system Control Center with typed services, status provenance and command capabilities |
| `TD-GUI-02` | GUI EHS veto and date-derived Canon status contradict architecture | Remove EHS from execution eligibility; bind Canon display to exact decision/run/checkpoint/branch refs |
| `TD-MIG-01` | No V3 migration/readability contract | Append-only source-to-target hash lineage, information-debt ledger, old-reader preservation and rollback |

## 6. Engineering conclusion

The current platform is a valuable, deterministic, regional historical-world foundation with strong legacy evidence. It is not the approved architecture-complete system. The approved architecture can be realized without rewriting sealed HWS 3.5.0 or corrupting existing Actual/Canon/EHS identity by using an additive successor runtime, typed contracts, strict adapters and an isolated implementation workspace.

There is no genuine architecture-authority blocker to complete Round-2 implementation. Unassigned operational offices, claim/publication policy, execution-invalid appeal, residual/loss acceptance, contested-category authority, EHS public-release authority and harm-owner appointments are production activation gates. The implementation must support them and fail closed while they are unassigned; they do not justify an MVP, placeholder or incomplete architecture.

**Baseline disposition:** `READY_FOR_ROUND2_COMPLETE_IMPLEMENTATION`
