# ELBA WORLD Independent Architecture Review

## Architecture Risks

**Review date:** 2026-08-21 (Asia/Shanghai)  
**Review posture:** External, static, read-only review  
**Remediation performed:** None

## 1. Risk interpretation

This register describes architecture exposure associated with evolution toward a future v3.x system. A risk is not an assertion that an incident, invalid official run, unauthorized Canon change, or false historical conclusion has occurred.

- **Current Evidence:** directly observable in the current workspace.
- **Inference:** the credible failure mode derived from that evidence.
- **Unknown:** a fact needed to determine actual likelihood or residual exposure.
- **Severity:** potential consequence if the failure mode is realized; it is not a measured probability.

Severity meanings:

- **Critical:** can compromise an authority boundary, official-admission trust, or the truth status of system outputs.
- **High:** can materially change causal results, actor interpretation, reproducibility, or historiographic admissibility.
- **Medium:** can create ambiguity, operational drift, or localized interpretation error without independently crossing the highest trust boundary.

## 2. Risk register

| ID | Severity | Risk | Current evidence strength | Primary affected boundary |
|---|---|---|---|---|
| R-01 | Critical | Canon delivery can rebind authority and qualification trust inputs | Direct code-path evidence | Canon delivery / control plane / official admission |
| R-02 | Critical | Regional omission may be interpreted as Global causal closure | Direct scope evidence plus inference | World model / historical claims |
| R-03 | High | Manifest reordering can silently change same-month causality | Direct runtime evidence | HWS federation semantics |
| R-04 | High | Succession or political transition can split person, office, actor, and institution identity | Direct invariant evidence plus inference | Actor / institution / polity lifecycle |
| R-05 | High | Carried-forward priors may be interpreted as current knowledge | Direct state comparison | Actor epistemics / EHS interpretation |
| R-06 | Critical | An Agent can self-authorize Red-Team and Writer Firewall passage | Direct contract evidence | EHS evidence-to-narrative trust boundary |
| R-07 | Critical | Qualified status can remain while executing controller source has drifted | Direct inventory and code evidence | Qualification / official admission |
| R-08 | High | Local authority integrity can be mistaken for authenticated, fresh, globally single-use authority | Direct schema/code evidence plus external unknowns | Governance authority |
| R-09 | High | Ambient environment variation can escape qualification identity | Direct runtime evidence | Reproducibility / execution identity |
| R-10 | High | Multiple v3.x namespaces and weak compatibility rules can produce false promotion or incompatibility | Direct document/schema evidence | Long-term evolution / governance |
| R-11 | High | EHS revisions can leave dependent claims and narratives apparently current | Direct schema/workflow evidence | Historiography lifecycle |
| R-12 | High | Deterministic PASS can be mistaken for historical or causal qualification | Direct qualification-scope evidence | Validation / stakeholder interpretation |
| R-13 | Medium | Technical composites can emit traces resembling historical actor decisions | Direct actor behavior evidence | Actor semantics / EHS admission |
| R-14 | High | Tranche duration can exceed the intended maturity gate through classification rather than bound evidence | Direct controller/governance comparison | Rollout governance |

## 3. Critical risk pathways

### R-01 - Canon delivery trust-root inversion

**Current Evidence**

The reviewed Control Center importer can install package-declared governance artifacts and merge package-supplied `paths` and `hashes` config entries. Those config sections include authority, qualification, current Canon decision, latch, and official-run roots later trusted by hwsctl. Package validation checks internal member hashes and local run identity but does not require an authenticated Canon decision or issuer in the reviewed path.

**Inference**

The static trust path can become:

`delivery package -> governance artifacts/config roots -> authority and qualification lookup -> official admission`

This reverses the documented expectation that governance authority controls delivery. A self-consistent package could redefine the evidence against which it is trusted.

**Unknown**

- External package signing, trusted transport, host ACLs, and operator separation.
- Installed-binary/source attestation.
- Whether any unauthorized or malformed package has ever been imported.

**Exposure statement**

Critical until the governing trust model determines whether the local importer is inside one trusted principal or is a boundary exposed to distinct producers.

### R-02 - False Global causal interpretation

**Current Evidence**

The current pack is explicitly Europe-focused with seven boundary actors; Qing/China, Japan, and Korea/Joseon are absent. Global price, capital, migration, environmental, territory, and complete military/diplomatic feedback mechanisms are not represented.

**Inference**

If bounded output is labeled “Global,” omitted influence can be mistaken for modeled neutrality or historical insignificance. The output may be internally deterministic and still be externally causally incomplete.

**Unknown**

- The governed meaning of Global.
- The materiality threshold for omitted actors and cross-boundary feedback.

**Exposure statement**

Critical for any Global causal claim; not a defect in a claim expressly limited to the current regional boundary.

### R-06 - EHS self-approval across trust domains

**Current Evidence**

Red-Team packets do not bind reviewer identity or independence, and synthesis packets do not bind the accepted Red-Team artifact. Writer Firewall passage is represented by accepted strings and forbidden-key checks. No complete Agent execution/provenance contract was found.

**Inference**

One autonomous process could generate evidence interpretation, analysis, Red-Team decision, firewall assertion, and narrative proposal while producing individually schema-valid artifacts. The intended O/E/A/N separation would then be documentary rather than an enforced trust separation.

**Unknown**

- External human review and permission controls.
- Whether autonomous EHS operation is actually intended.

**Exposure statement**

Critical if EHS becomes autonomous or multi-agent without a governed independence model; lower for a strictly human-controlled reference workflow.

### R-07 - Qualification status detached from executing bytes

**Current Evidence**

The qualified controller inventory has 41 files while current runtime source has 40, including four modified files and one removal. Doctor does not compare live source to the qualified inventory, and qualification code can return `ALREADY_QUALIFIED` from stored labels without recomputing the live tree.

**Inference**

An official-admission decision can rely on the word “qualified” while executing a different subject. This makes future patching, installer migration, and controller evolution unsafe unless subject identity is separately rebound.

**Unknown**

- External successor qualification or rebinding authority.
- Provenance and intent of each local change.

**Exposure statement**

Critical to official-admission assurance. This review does not determine that an invalid official run occurred.

## 4. High-risk semantic interactions

### R-03 - Hidden causal direction through manifest order

**Current Evidence**

Core executes manifest order; a dependency planner exists but is not used in the production path; most federate contracts are unassessed and read sets are not enforced.

**Inference**

`manifest position -> same-month visible state -> downstream decision -> deterministic trace`

The trace can replay exactly while encoding an unreviewed contemporaneous direction or lag. Refactoring a list can therefore become a model change without being classified as one.

**Unknown**

Whether the existing order has an external causal rationale and qualification artifact.

### R-04 - Identity split after institutional or political change

**Current Evidence**

Office transfer mutates holder identity, while decision actors retain fixed person/office fields. Political transition updates country politics but does not update the agency graph. No production lifecycle federate was found.

**Inference**

`succession or revolution -> office/political mutation -> stale actor binding -> invalid ballot or old-agent decision`

A model can remain structurally loadable while representing the wrong institutional agent.

**Unknown**

Whether an external governed transaction updates all layers atomically.

### R-05 - Epistemic freshness ambiguity

**Current Evidence**

Broad Prior content remained unchanged across 14,664 actor-country pairs from January to August while the recorded observation month advanced.

**Inference**

`frozen prior + advancing timestamp -> apparent fresh knowledge -> decision trace -> narrative claim about actor awareness`

The downstream reader may attribute contemporaneous information or intent that the actor state does not contain.

**Unknown**

Whether consumers distinguish observation generation time from content acquisition time.

### R-08 - Authority clone, rollback, and branch ambiguity

**Current Evidence**

Authority uses local hashes and fixed issuer text; targets a month; and is consumed through a config-selected exclusive-create latch. It lacks locally reviewed signer proof, expiry, revocation epoch, installation identity, and parent-tranche binding.

**Inference**

A copied or restored workspace may recreate an apparently unused authority context, or apply a valid-looking month authority to the wrong state branch, unless an external unique-root trust system exists.

**Unknown**

External signing, production-root identity, append-only ledgers, backup/restore policy, and revocation process.

### R-09 - Non-hermetic qualified execution

**Current Evidence**

The child process inherits ambient environment variables and is not launched with isolated-site controls. Doctor does not attest import origins or the full native/runtime environment.

**Inference**

The same qualified project artifacts can resolve different Python or native components on different hosts, producing an execution identity not fully represented by evidence hashes.

**Unknown**

Actual host hardening and whether any differing module is presently imported.

### R-10 - Version-domain and compatibility ambiguity

**Current Evidence**

System Architecture v2.0 coexists with an EHS v3.0 workflow addendum and a v3.1 tranche-governance addendum. No common cross-component compatibility negotiation was found.

**Inference**

“Promote to v3.x” can be interpreted as a document revision, workflow generation, HWS generation, Capability generation, or combined system baseline. Teams could approve different subjects under the same label.

**Unknown**

The authoritative version namespace and supersession graph for the proposed evolution.

### R-11 - Stale EHS downstream artifacts

**Current Evidence**

Revision records lack content hashes, claim dependency graphs, and mandatory propagation semantics. No executable state reducer was found.

**Inference**

Upstream source or claim revision may not invalidate downstream interpretation, synthesis, and narrative artifacts, leaving a coherent-looking but stale history chain.

**Unknown**

Manual review practices or an external dependency system.

### R-12 - Validation category error

**Current Evidence**

HWS strongly validates deterministic replay and integrity on small cases; it explicitly does not qualify historical country content, and ROM trajectory accuracy is not qualified.

**Inference**

Stakeholders may use technical PASS language as evidence of historical truth, causal correctness, Global completeness, or counterfactual validity. The architecture's conceptual separation is stronger than its displayed qualification vocabulary.

**Unknown**

How reports are presented outside the workspace and which review bodies control public claims.

### R-14 - Tranche maturity bypass by supplied classification

**Current Evidence**

Governance prose requires qualification of the first production tranche before mature operation. The tranche controller's duration limit is selected using a supplied rollout class, without a reviewed binding to prior governance evidence.

**Inference**

An incorrectly classified request can satisfy machine admission while bypassing the stronger governance maturity condition.

**Unknown**

External producer gates and the authoritative mature-mode activation artifact.

## 5. Medium risk

### R-13 - Technical composite traces may be over-interpreted

**Current Evidence**

Non-government and non-military roles share a generic fallback decision menu. Technical composites can create actor-decision traces, even where institutional procedures later reject the action.

**Inference**

Trace consumers may treat infrastructure or aggregate behavior as the intention of a historical actor. EHS warnings reduce, but do not remove, the upstream typing ambiguity.

**Unknown**

Whether all downstream consumers apply the EHS exclusion consistently.

## 6. Risk concentration

The principal concentration is at boundaries between otherwise strong components:

- deterministic execution versus justified causal order;
- agency identity versus institutional/polity transition;
- EHS methodology versus autonomous Agent trust;
- immutable evidence versus live executing-subject identity;
- Canon delivery versus upstream governance roots;
- regional model validity versus Global claims.

No risk in this register constitutes authorization to change code, schemas, governance, HWS, EHS, Canon, or qualification state.

**NO REMEDIATION.**
