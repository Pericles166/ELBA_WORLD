# ELBA WORLD Independent Architecture Review

## Capability Gap Findings

**Review date:** 2026-08-21 (Asia/Shanghai)  
**Review posture:** External, static, read-only review  
**Target under review:** Evolution from the current v2.x baseline toward a future v3.x architecture  
**Remediation performed:** None

## 1. Interpretation rules

This register separates three evidence classes throughout:

- **Current Evidence:** directly observable in the current workspace or in the supplied reference dossiers and checkpoint package.
- **Inference:** an architecture conclusion derived from Current Evidence. It is not presented as an approved project fact.
- **Unknown:** information not established by the current workspace. Unknown does not mean absent.

The term **capability gap** means that a future capability is not presently demonstrated or assured. It does not mean that the current Europe-1890 baseline is defective for its approved scope.

## 2. Consolidated findings

| ID | Domain | Finding | Gap class |
|---|---|---|---|
| HWS-GCM-01 | HWS scope | Current executable coverage is regional with selected boundary actors, not Global | Confirmed capability gap |
| HWS-GCM-02 | HWS causality | World-system causal closure is not represented | Confirmed capability gap |
| HWS-GCM-03 | HWS scheduling | Manifest order, rather than an enforced dependency graph, determines same-month federate order | Material semantic gap |
| HWS-GCM-04 | HWS contracts | Most current federate contracts are unassessed and declared reads are not runtime-enforced | Assurance gap |
| HWS-GCM-05 | HWS validation | Replay and limited-scope validation do not qualify Global historical or causal validity | Qualification-scope gap |
| HWS-GCM-06 | HWS scale | Current perception and input-resolution patterns have no demonstrated Global-scale envelope | Capability and assurance gap |
| ACT-01 | Actor ontology | Country/polity and territory are not lifecycle entities | Confirmed capability gap |
| ACT-02 | Actor runtime | Lifecycle primitives are not demonstrated in the production federate path | Confirmed integration gap |
| ACT-03 | Actor succession | Office transfer is not atomically bound to decision-actor identity | Confirmed latent consistency gap |
| ACT-04 | Actor evolution | Preferences, goals, roles, and action repertoires are effectively static in the observed run | Confirmed capability gap |
| ACT-05 | Actor epistemics | Foreign Broad Prior content can remain frozen while its observation month advances | Material semantic gap |
| ACT-06 | Actor representation | Historical persons and transnational actors are not first-class demonstrated decision agents | Confirmed capability gap |
| ACT-07 | Actor semantics | Technical composite roles fall through generic actor decision semantics | Modeling-assurance gap |
| EHS-01 | EHS runtime | EHS is a methodology and contract set, not a resident end-to-end Agent system | Confirmed capability gap |
| EHS-02 | EHS trust | Red-Team and Writer Firewall acceptance are self-assertable in current machine contracts | Critical assurance gap |
| EHS-03 | EHS maturity | Prose and schema use incompatible maturity vocabularies | Confirmed contract gap |
| EHS-04 | EHS evidence | Claim/evidence references are not content-bound or referentially resolved | Confirmed provenance gap |
| EHS-05 | EHS agents | Agent identity, model/run provenance, permissions, and tool lineage are not contracted | Confirmed capability gap |
| EHS-06 | EHS lifecycle | Revision and workflow state do not form a dependency-aware executable state machine | Confirmed capability gap |
| GOV-01 | Qualification | Qualified labels can survive source drift without live subject verification | Confirmed assurance defect |
| GOV-02 | Trust boundary | Canon delivery can rebind control-plane trust paths through package-supplied config | Critical architecture risk |
| GOV-03 | Authority | Issuer authenticity, freshness, and rollback resistance are not locally established | Assurance gap |
| GOV-04 | Runtime | Qualified execution inherits a materially ambient environment | Reproducibility gap |
| GOV-05 | Evolution | Schema compatibility and version-domain rules are not explicit | Long-term evolution gap |
| GOV-06 | Tranche control | Mature-tranche eligibility is not fully machine-bound to prior governance qualification | Governance-control gap |

## 3. HWS and Global historical causal-model findings

### HWS-GCM-01 - Regional realization is not Global coverage

**Current Evidence**

- The Europe-1890 Capability roadmap defines Tier A as Europe and Tier B as seven external boundary actors: USA, CSA, MEX_EMP, BRA_TRANS, EGY, MAH_SDN, and GBR_CAN.
- The same roadmap expressly prohibits describing Tier B as a complete Global Capability Pack.
- The reviewed ontology has 68 actor-like entries, of which 64 are structural runtime countries, two are procedure composites, and two are registry-only entries.
- Qing/China, Japan, and Korea/Joseon are absent. Large parts of Asia, Africa, Latin America, and the Pacific cannot originate actions as runtime country actors.

**Inference**

The current realization supports a bounded Europe-1890 world with selected exogenous or boundary participation. It does not support a literal claim of Global actor coverage.

**Unknown**

- Whether future “Global” means every material polity is executable, or a smaller actor set with governed external interfaces.
- The required historical date range and minimum spatial resolution for v3.x.

### HWS-GCM-02 - Global causal closure is absent

**Current Evidence**

- The runtime contains 102 trade edges and 101 diplomacy edges, but no rest-of-world or world-price node.
- No cross-border capital/currency network, executable migration network, global environmental propagation layer, or general populated territorial-owner map was found.
- Trade, finance, migration, diplomacy, military, and environment components can be schema-valid while these world-boundary relations are absent.
- Omitted regions cannot generate policy, diplomatic, military, demographic, financial, or environmental feedback through a first-class actor path.

**Inference**

Absence currently behaves closer to zero influence than to an explicit uncertain boundary condition. A regional result may therefore be reproducible without being causally closed against material world-system effects.

**Unknown**

- Which external causal chains governance considers material for each historical question.
- Whether any non-local service supplies global prices, capital, migration, or environmental shocks during an authorized run.

### HWS-GCM-03 - Federate causal order is implicit

**Current Evidence**

- `HWS/sources/hws350/HWS_3.5.0_RELEASE/hws32/federation.py` defines a `FederationPlan` capable of dependency-based topological ordering.
- No production invocation of that plan was found.
- HWS Core executes federates in execution-manifest order.
- The current manifest has 31 federates. Same-month outputs from earlier entries are consequently available to later entries according to list position.

**Inference**

Manifest position is part of the effective causal semantics. Reordering can alter same-month direction or lag while all components remain individually deterministic. A fixed order proves reproducibility of that order, not that the order is historically or causally justified.

**Unknown**

- Whether the current ordering was separately reviewed and accepted as a causal contract.
- Whether all apparent same-month dependencies are intentionally contemporaneous rather than lagged.

### HWS-GCM-04 - Federate contracts are not closed over reads and writes

**Current Evidence**

- Of 31 manifest federates, 23 are marked `unassessed` and eight `qualified_contract`.
- Runtime contract enforcement was found for writes by `qualified_contract` federates.
- Equivalent enforcement of declared reads was not found.

**Inference**

The system cannot currently demonstrate that every federate consumed only reviewed state inputs, or that the complete dependency graph is recoverable from enforced contracts. This weakens semantic diffing and safe component evolution.

**Unknown**

- Whether external review artifacts qualify the 23 unassessed contracts.
- Whether undeclared-read detection exists outside the reviewed runtime.

### HWS-GCM-05 - The qualification envelope does not establish Global or causal validity

**Current Evidence**

- HWS 3.5.0 release validation includes a 360-month detailed case with two countries/six actors and a 24-month identified case with four countries/twelve actors.
- ROM trajectory accuracy is explicitly `NOT_QUALIFIED`; four of 32 checks fail and the reported maximum relative error is approximately 0.326.
- Replay, checkpoint continuity, and deterministic trace integrity are strongly exercised.
- The HWS Model Card limits the core claim and does not qualify country histories or historical content.

**Inference**

The current evidence supports deterministic execution and local contract behavior. It does not establish Global-scale performance, historical validity, causal identification, resolution parity, or sub-month event adequacy.

**Unknown**

- The governed acceptance criteria for historical fit, counterfactual validity, causal validity, scale, and temporal granularity.
- Whether separate validation evidence exists outside the workspace.

### HWS-GCM-06 - Global-scale complexity and input fidelity are unqualified

**Current Evidence**

- The dynamic perception adapter requires pair classifications across actors and countries before filtering observations, giving a pairwise actor-country dependency pattern.
- The reviewed input ledgers contain high unresolved counts, including 770 of 858 economic qualifications, 1,025 of 1,056 military qualifications, and 743 of 792 spatial qualifications marked unknown.
- No Global-scale load, storage, latency, or qualification artifact was found.

**Inference**

Moving from a regional pack to a substantially larger actor set may change both computational behavior and uncertainty density. Entity expansion alone would not demonstrate equivalent causal resolution.

**Unknown**

- The intended v3.x actor count, country count, observation sparsity policy, and performance envelope.
- Whether unknown input qualifications are intended permanent epistemic states or temporary preparation states.

## 4. Evolving historical-agent findings

### ACT-01 - Polity and territory lack lifecycle identity

**Current Evidence**

- Agency lifecycle kinds are person, office, institution, faction, and organization.
- Country/polity and territory are not agency lifecycle kinds.
- The general territorial-owner map is empty in the reviewed state.
- Political transition changes country political fields, while conflict does not create general sovereignty or territorial-transfer events.

**Inference**

Formation, dissolution, annexation, secession, union, occupation, and sovereignty transfer cannot presently be demonstrated as one coherent identity-preserving lifecycle across state, actor, institution, and territory layers.

**Unknown**

- Whether these transitions are intentionally reserved to governed external transactions.
- The canonical identity policy for successor and predecessor polities.

### ACT-02 - Lifecycle primitives are disconnected from production dynamics

**Current Evidence**

- `apply_lifecycle_event` implements lifecycle mutations.
- Calls were found in tests and audit tooling, but not in reviewed production federates.
- February-to-August state comparison shows empty agency lifecycle and authorization-lifecycle histories.

**Inference**

The architecture contains useful mutation primitives but no demonstrated endogenous production path that decides, validates, and applies historical lifecycle change.

**Unknown**

- Whether a governed operator workflow applies lifecycle events between tranches.
- Whether the absence of events through August is a scenario result or a deliberate disabled capability.

### ACT-03 - Office succession is not atomically bound to actor identity

**Current Evidence**

- Office transfer updates the office holder.
- Actor records retain fixed `person_id` and `office_id` fields.
- Proposal and ballot paths require the actor's person to equal the office's current holder.
- Actor validation checks referenced existence but does not enforce that actor person and current office holder remain equal.
- All ten current succession rules are unknown beyond the Day-0 holder and fail closed.

**Inference**

If office transfer occurs without a separate actor rebinding transaction, the old actor may continue producing decisions while losing eligibility for institutional voting, and the new holder may lack a decision actor. This is a dormant consistency defect, not evidence that it has occurred in an official run.

**Unknown**

- Whether an external atomic rebinding mechanism exists.
- The governed identity rule for person, office, role, and decision actor across succession.

### ACT-04 - Demonstrated agents do not evolve goals, preferences, or repertoires

**Current Evidence**

- Generic action selection uses fixed role menus and fixed utility terms.
- Decision memory decays and counts recent action types and retains a short history, but the reviewed choice function does not consume that memory.
- February and August contain the same 233 actors; no reviewed actor changed country, role, authority, risk tolerance, goals, biases, or information quality.

**Inference**

The demonstrated agent evolves its observations and action history, but not its identity, values, goals, strategic repertoire, or learned policy. That is insufficient evidence for an “evolving historical agent” claim.

**Unknown**

- Which kinds of learning or preference change are historically permissible rather than anachronistic.
- Whether future evolution is intended to be endogenous, governed between tranches, or both.

### ACT-05 - Observation time can advance without new foreign information

**Current Evidence**

- The campaign wrapper admits generated foreign observations only for a narrow exact-perception path or an information-access event; Broad Prior is otherwise preserved and Inaccessible remains omitted.
- No producer for `information_access_events` was found in the reviewed production path.
- From January to August, 14,664 Broad Prior actor-country pairs remained content-identical while `as_of_month` advanced; 15 pairs remained inaccessible.

**Inference**

The timestamp can be read as fresh observation even when it means a carried-forward prior. Downstream decision or historiography consumers may overstate knowledge recency unless that distinction is explicit.

**Unknown**

- Whether frozen priors are the intended campaign epistemic rule.
- Whether an external input process creates information-access events.

### ACT-06 - Historical persons and transnational agency are not demonstrated

**Current Evidence**

- Campaign actor records are country-bound and require one country.
- Office transfer across countries is prohibited.
- The agency parameterization reports zero historical-person claims and uses technical office-agent profiles.
- The person schema does not establish a general life-course, relationship, experience, or value-evolution model.

**Inference**

The current agent is principally an office/role abstraction. Historically specific persons, diasporas, firms, movements, religious networks, and other transnational agents cannot be assumed to have first-class evolving semantics.

**Unknown**

- The approved abstraction level for persons and transnational actors in v3.x.
- Whether identity resolution to external prosopographic evidence is planned or governed elsewhere.

### ACT-07 - Technical composites share generic actor behavior

**Current Evidence**

- Roles other than government and military receive a shared fallback action menu.
- Technical composite actors can therefore emit generic actor-decision traces and rejected procedure proposals.
- EHS pilot material treats at least one such composite trace as a technical warning rather than admitted historical evidence.

**Inference**

Entity typing is not strong enough to guarantee that infrastructure/composite records and historical decision agents have distinct behavioral semantics. This can contaminate interpretation even when institutional validation rejects the action.

**Unknown**

- Which registry entries are intended to be causal agents, aggregation nodes, or technical routing devices.

## 5. EHS-to-AI-Agent historiography findings

### EHS-01 - EHS is not an end-to-end operational Agent system

**Current Evidence**

- EHS 1.0 defines a 10A-10L architecture, a 16-stage workflow, O/E/A/N separation, seven schemas, and one reference validator.
- No resident implementation of the complete workflow, scheduler, agent runtime, queue/state reducer, or publication pipeline was found.

**Inference**

EHS is a strong constitutional and methodological specification for AI-assisted work, but not a demonstrated AI Agent historiography system.

**Unknown**

- Whether the intended future operating model is human-led AI assistance, supervised agents, or autonomous/multi-agent execution.
- Whether operational EHS components exist outside the workspace.

### EHS-02 - Red-Team and Writer Firewall independence are self-assertable

**Current Evidence**

- The Red-Team schema does not bind reviewer identity, independence, reviewed input hash, or signature.
- The synthesis schema records a Red-Team decision value but not a specific Red-Team artifact hash.
- The reference validator accepts a self-declared Writer Firewall string and permitted decision value.

**Inference**

One process or agent can author, review, and claim firewall compliance in the same artifact without machine-detectable separation. This is insufficient assurance for autonomous agents crossing evidence, analysis, and narrative trust domains.

**Unknown**

- Whether external human workflow, access control, or detached signing enforces independence.
- The intended threat model for erroneous, compromised, or strategically self-approving agents.

### EHS-03 - Maturity state is not machine-coherent

**Current Evidence**

- EHS prose states that only `MATURE_SYNTHESIS_READY` may trigger General History.
- The synthesis schema enumerates `PROVISIONAL`, `READY_FOR_WRITER`, `PUBLISHED`, and `SUPERSEDED`.
- A positive qualification fixture uses `GENERAL_HISTORY` with `READY_FOR_WRITER`.
- No mapping from the prose maturity state to the schema state was found.

**Inference**

The machine contract cannot express the exact prose gate, while a fixture demonstrates acceptance without it. Publication readiness is therefore semantically ambiguous.

**Unknown**

- Which vocabulary is authoritative and whether another artifact supplies the mapping.

### EHS-04 - Evidence lineage is identifier-based, not content-bound

**Current Evidence**

- Claim and evidence references are plain strings without a required resolver or content hash.
- `evidence_refs` is required but has no non-empty cardinality constraint.
- The reference validator does not perform claim-to-evidence referential integrity or source-content verification.

**Inference**

Schema-valid packets can contain dangling, mutable, or empty evidence references. A future distributed Agent workflow could not reproduce or independently verify a finding from these contracts alone.

**Unknown**

- Whether a separate evidence store guarantees immutability and referential integrity.
- The authoritative source-identity and citation-resolution policy.

### EHS-05 - AI Agent provenance and permissions are absent

**Current Evidence**

- No required fields were found for agent identity, model and version, prompt or policy version, tool calls, retrieval results, input/output hashes, delegated authority, reviewer identity, or permission scope.
- Existing provenance focuses on historical sources and EHS artifact identifiers.

**Inference**

The current contracts cannot establish who or what performed a research step, under which capabilities, with which inputs, or whether two results came from equivalent executions.

**Unknown**

- Which AI execution details governance considers necessary, permissible, and durable.
- Whether privacy or licensing constraints limit retention of prompts and retrieved material.

### EHS-06 - Workflow and revision state are not dependency-aware

**Current Evidence**

- Current agenda and pilot-state values do not consistently conform to the reviewed research-question status vocabulary.
- The revision schema records edition and reason but not content hashes, claim dependency links, or supersession propagation.
- No executable end-to-end state transition engine was found.

**Inference**

When evidence or a claim changes, the current contracts do not demonstrate deterministic invalidation and re-review of dependent interpretations, syntheses, or narratives.

**Unknown**

- Whether dependency management is performed manually or in an external system.
- Which artifacts must be regenerated or merely reviewed after upstream change.

## 6. Governance and qualification findings

### GOV-01 - Qualification does not prove current subject conformance

**Current Evidence**

- The qualified hwsctl inventory contains 41 files; the current controller contains 40, with 36 unchanged, four modified, and one removed.
- The runtime loads current source rather than the qualified archive.
- Doctor does not compare the live source tree with the qualified inventory or current policy-module hash.
- Qualification commands can return `ALREADY_QUALIFIED` from stored classification and version fields without recomputing live conformance.

**Inference**

Qualification currently behaves partly as a cached status label. It does not always answer the long-term evolution question: “Are these executing bytes the qualified subject?”

**Unknown**

- Whether a qualified successor or external rebinding decision exists outside the workspace.
- Whether local drift was an authorized installer or migration effect.

### GOV-02 - Canon delivery crosses the control-plane trust boundary

**Current Evidence**

- The Control Center v1.2.0 `.elbacanon` importer validates package schema, package member hashes, and local run identity.
- It does not require or authenticate a Canon decision or package issuer in the reviewed import path.
- The importer accepts config-patch sections `governance`, `paths`, `hashes`, and `official_semantics`, without a reviewed key allow-list inside `paths` and `hashes`.
- The current config stores authority, qualification, Canon-decision, latch, and official-run roots in those sections; hwsctl trusts the resolved config paths and hashes.

**Inference**

An internally hash-consistent but unauthenticated delivery package can statically rebind upstream trust inputs used for official admission. This reverses the intended direction from governance authority to delivery. It is a code-path capability, not evidence of an unauthorized import.

**Unknown**

- Whether packages are signed or transported through a trusted external channel.
- Whether only one trusted host identity can create/import packages.
- Whether installed binaries are attested to the reviewed source.

### GOV-03 - Authority authenticity, time binding, and single-use semantics are locally incomplete

**Current Evidence**

- Official-authority validation checks file hashes and fixed issuer/status strings but no cryptographic issuer credential.
- The target is a `YYYY-MM` value; reviewed validation does not bind it to checkpoint-produced time, the configured current Canon decision, or explicit parent-tranche lineage.
- Consumption uses a local exclusive-create latch under a config-selected path.
- No not-before time, expiry, revocation epoch, installation identity, or non-rollback ledger is part of the reviewed contract.

**Inference**

Local integrity is strong, but authenticity, branch identity, clone/restore behavior, and global single-use are dependent on an unstated external trust model.

**Unknown**

- Whether external PKI, append-only governance logs, host ACLs, or unique production-root controls close these gaps.

### GOV-04 - Qualified runtime identity is not hermetic

**Current Evidence**

- Child execution inherits the ambient process environment and overrides six deterministic/thread settings.
- The child interpreter is not invoked with isolated-site controls.
- Doctor checks key versions and thread variables but not module import origins, full environment content, dynamic-library identity, or ambient Python path behavior.

**Inference**

Two hosts can satisfy the current checks while resolving different imported code or native libraries. Exact HWS and Capability bytes do not alone identify the complete executing environment.

**Unknown**

- Whether production host lockdown or image attestation exists outside the workspace.
- Whether the current environment is actually contaminated.

### GOV-05 - Version and schema evolution policy is ambiguous

**Current Evidence**

- The supplied system architecture is v2.0, while an active EHS workflow addendum is v3.0 and a later tranche-governance addendum is v3.1.
- Several admission schemas permit undeclared properties or rely on hand-written subset validation.
- No common compatibility negotiation or migration contract was found across HWS, Capability, controller, governance, Control Center, and EHS.

**Inference**

“Future v3.x” is not one unambiguous version target. Long-term evolution risks both silent extension and false incompatibility unless each version domain and compatibility rule is governed.

**Unknown**

- Which artifact family owns the requested v3.x label.
- Whether extensions are intended to be strict, forward-compatible, or negotiated.

### GOV-06 - Mature tranche eligibility is not completely machine-bound

**Current Evidence**

- Reference governance requires the first production tranche to be technically and governance qualified before mature 12-month operation.
- The current tranche is `TERMINAL_PASS` but halted for Main Governance review; Canon is false.
- The reviewed tranche controller permits two-to-twelve-month requests generally and applies a six-month cap based on a supplied rollout-class label.
- No reviewed admission check binds a mature request to prior governance-qualification evidence.

**Inference**

The human governance rule is stronger than the machine gate. Long-term rollout safety depends on correct labeling and operator discipline.

**Unknown**

- Whether a producer-side external gate enforces prior qualification.
- What artifact is authoritative proof of the transition to mature operation.

## 7. Capability-level conclusion

The evidence supports a controlled regional historical-world system with strong deterministic and archival properties. The dominant v3.x gaps are semantic and assurance boundaries, not an absence of components:

1. Global scope lacks an explicit causal-closure contract.
2. Causal ordering is effective behavior but is not an enforced dependency model.
3. Historical agents possess identity and institutional primitives without a demonstrated endogenous evolution path.
4. EHS possesses rigorous epistemic doctrine without an executable Agent trust and provenance architecture.
5. Governance preserves accepted artifacts better than it verifies live subject identity and immutable trust roots.

These findings identify matters for future governance decisions. They do not select a design or authorize remediation.

**NO REMEDIATION.**
