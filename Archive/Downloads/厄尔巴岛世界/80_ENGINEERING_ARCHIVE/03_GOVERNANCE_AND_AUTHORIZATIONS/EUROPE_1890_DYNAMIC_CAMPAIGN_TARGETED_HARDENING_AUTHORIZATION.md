# EUROPE-1890 DYNAMIC CAMPAIGN QUALIFICATION — TARGETED HARDENING AUTHORIZATION
## Exact v1.2.0 continuation / no restart / anti-loop / maximum-quality

This is a narrowly scoped continuation of the existing Europe-1890 engineering mainline.

Authoritative predecessor candidate:

`ELBA_WORLD_EUROPE_1890_CAPABILITY_PACK_DYNAMIC_CAMPAIGN_CANDIDATE_v1.2.0.zip`

SHA-256:
`740aebcfcf5d84dd30734323d92eeb405c97121a38d8cd8bcadbb6fbf90455be`

Detached Manifest SHA-256:
`efe6f66ee98213d28964408a2fcb03c633168e9833586b60d4201d397c6c5f9d`

Packaging Audit SHA-256:
`f464162ef4b98bae530bb3ad82dab080de8daf941e322f396515e6d1c2cfe692`

Main-governance review:

`EUROPE_1890_DYNAMIC_CAMPAIGN_CANDIDATE_v1.2.0_GOVERNANCE_REVIEW.json`

The predecessor is package-conformant and contains substantial valid work. It is NOT rejected wholesale.

Campaign Qualification remains:
`NOT GRANTED`

Day-1:
`NOT AUTHORIZED`

1891+ actual project simulation:
`NOT AUTHORIZED`

Canonical Freeze:
`DISABLED`

HWS 3.5.0:
`FROZEN AUTHORITATIVE CORE`

Do not rebuild EP-1 through EP-10 and do not redo the v1.1 static closure.

Only close the three reproduced dynamic hardening defects below, plus directly dependent tests/artifacts.

---

# 1. Mandatory independent reproduction

Before editing, independently reproduce or falsify all three governance findings.

## GH-1 Affirmative countersignature defect

Reproduce:

### ELB
Proposal through `ELB::procedure::parliament`.

Approve:
- `ELB::crown`
- `ELB::opposition`

Reject:
- `ELB::government`

v1.2.0 observed:
`AUTHORIZED`

Required authorial semantics:
`REJECT`

### ESP
Proposal through `ESP::procedure::parliament`.

Approve:
- `ESP::crown`
- `ESP::opposition`
- `ESP::senate`

Reject:
- `ESP::government`

v1.2.0 observed:
`AUTHORIZED`

Required:
`REJECT`

The distinction is essential:

**participation/quorum ≠ affirmative ministerial countersignature.**

If reproduction differs, document exact counter-evidence before changing scope.

---

## GH-2 First-update information-asymmetry defect

Verify against the exact v1.2.0 overlay:

- 233 runtime actors;
- 64 structural countries;
- 14,679 possible foreign actor-target pairs;
- only 457 foreign pairs initialized at Day 0;
- after one frozen HWS `PerceptionFederate` update, all 14,679 pairs exist;
- 14,222 previously absent pairs are created from target true state + observation noise;
- the existing 1,828 persistence checks correspond only to:
  `457 initialized pairs × 4 foreign observables`.

The existing test must not be interpreted as proof that uninitialized information asymmetry survives.

---

## GH-3 Index-driven actor heterogeneity defect

Inspect:

`tools/dynamic/build_dynamic_qualification.py`

Reproduce the use of country-list/index phases such as:

`phase = ((index * 13 + len(role)) % 19 - 9) / 500.0`

and the index phase in `redistribute_goals`.

Confirm whether these offsets materially contribute to the reported:

- 64/64 unique government modal profiles;
- 64/64 unique military modal profiles;
- 64/64 unique opposition modal profiles.

A profile may be deterministic without being historically qualified.

Roster/index/identifier-derived modal differences are not historical evidence.

---

# 2. Fix GH-1 — affirmative ministerial countersignature

Implement the smallest lawful pack-side correction.

For ELB and ESP, where the author-locked constitutional semantics require ministerial countersignature, a minister/PM rejection must block the action.

Do not equate:
- eligible-office presence;
- quorum participation;
- weighted approval;

with affirmative countersignature.

Use one of the existing HWS 3.5.0 legal mechanisms:
- required affirmative consent;
- compound procedure clause;
- correctly scoped veto-equivalent semantics;
or another semantically exact existing mechanism.

Do not modify HWS Core unless no existing procedure semantics can express this.

Mandatory tests:

1. ELB Crown+Chamber approve, minister rejects → REJECT.
2. ELB minister abstains/does not participate where countersignature is mandatory → REJECT.
3. ELB required constitutional approvals all affirmative → AUTHORIZE.
4. ESP King+Congress+Senate approve, PM rejects → REJECT.
5. ESP PM absent where countersignature mandatory → REJECT.
6. ESP all required constitutional approvals affirmative → AUTHORIZE.
7. Existing lawful emergency paths retain their separate semantics.
8. No post-Day0 1892 Elban responsible-cabinet leakage.

Do not weaken the Crown, Chamber or Cortes requirements merely to make these tests pass.

---

# 3. Fix GH-2 — full epistemic coverage without omniscient first update

The campaign must carry an explicit Day-0 epistemic classification for every campaign-material actor-target pair.

At minimum each pair must be classified as one of:

- `OBSERVED`
- `ESTIMATED`
- `BROAD_PRIOR`
- `INACCESSIBLE`

or an equivalent machine-readable vocabulary.

Requirements:

1. No missing actor-target pair may silently mean “read true state on first update”.
2. EP-3 perceived-state / visibility / information-path evidence must override generic priors when available.
3. UNKNOWN must not become zero.
4. UNKNOWN must not become exact truth.
5. Inaccessible state must not be promoted to observation without a qualified access/visibility transition.
6. Broad priors may be updated only under an explicit information-access rule.
7. Actor-local belief uncertainty must remain explicit.
8. The authoritative structural true state must remain separate from actor belief state.

Preferred solution order:

A. full Day-0 actor-target prior initialization plus persistence semantics;
B. qualified campaign perception adapter/wrapper using visibility/access classes;
C. HWS Core escalation only if A/B cannot faithfully preserve required semantics.

If a campaign perception adapter is introduced:
- keep HWS 3.5.0 frozen;
- declare exact read/write contract;
- bind source hash into execution identity;
- preserve deterministic RNG addressing;
- provide replay/checkpoint tests;
- fail closed on unresolved visibility class.

Mandatory tests:

- Day-0 pair coverage is complete for all campaign-material actor-target pairs.
- First perception update creates **zero unclassified new foreign pairs**.
- `INACCESSIBLE` remains inaccessible absent an access event/rule.
- `BROAD_PRIOR` does not jump directly to true state.
- Evidence-backed perceived states persist correctly.
- No actor receives omniscient truth across all 63 foreign countries.
- Pairwise access differences survive checkpoint/restore and replay.
- Red-team deletion of pair classifications is detected.
- Red-team replacement with true-state values is detected.

Do not simply initialize 14,679 pairs with the same center or with target truth multiplied by an arbitrary hash factor.

---

# 4. Fix GH-3 — remove artificial roster/index heterogeneity

Do not preserve “64 unique profiles” as a quality objective.

Replace the current country-index/roster-driven modal jitter with a hierarchical evidence-aware agency model.

Recommended structure:

`role base prior`
→ `regime / actor-kind family prior`
→ `country-specific evidence shift if supported`
→ `explicit residual idiosyncratic uncertainty at realization level`

Rules:

1. The modal profile for a country must not depend on its position in a sorted roster.
2. Adding/removing an unrelated actor must not alter another country's qualified modal profile.
3. Actor ID strings must not be used to create pseudo-historical differences.
4. If two countries genuinely lack evidence that distinguishes a coefficient, they may share the same family-level prior.
5. Country-specific differences must cite a project-authority constraint, historical evidence, structural variable, or explicitly modeled realization-level random effect.
6. A realization-level residual must be zero-mean/exchangeable or otherwise documented; it must not be frozen as an alphabetical artifact.
7. Do not exactify behavior coefficients.
8. Keep technical office agents technical; do not invent historical persons.

Reclassify records accurately:
- do not label an index-generated quantity `EVIDENCE_CONSTRAINED_PRIOR`;
- distinguish `PROJECT_AUTHORITY_BOUND`,
  `EVIDENCE_CONSTRAINED_PRIOR`,
  `REGIME_FAMILY_PRIOR`,
  `GENERIC_MECHANISM_PRIOR_WITH_SENSITIVITY_JUSTIFICATION`,
  and `REALIZATION_LEVEL_RANDOM_EFFECT`
  as appropriate.

Mandatory invariance tests:

- reorder the source country list → same country prior/modal profile;
- insert an unrelated dummy/non-campaign actor → existing country priors unchanged;
- rename an internal iteration index → profiles unchanged;
- remove all country-specific evidence shifts → family priors remain valid but validator does not demand 64 unique profiles;
- inject deterministic actor-ID/index jitter → DETECT.

Dynamic actor-choice differentiation should be attributed to actual structural/regime/evidence differences, not validator-targeted uniqueness.

---

# 5. Preserve successful v1.2.0 work

Do not reopen without concrete cause:

- 77 parameter uncertainty qualification;
- 10 model-form adjudication;
- finance per-country selector;
- AUT/HUN authority guard;
- EGY/GBR_CAN limited-scope controls;
- v1.1 static Day-0 initialization;
- transport/supply;
- diplomacy operational abstractions;
- EP-1→EP-10 upstream releases;
- HWS 3.5.0 Core.

Any change to these requires an explicit dependency reason and regression test.

---

# 6. Required revalidation

After hardening:

- rerun all prior static v1.1/v1.2 gates;
- rerun all existing dynamic 54 primary checks;
- rerun existing 17 dynamic attacks;
- rerun independent 47-check second pass;
- add new countersignature attacks;
- add full epistemic-pair coverage attacks;
- add index/roster invariance attacks;
- rerun mechanism/ensemble qualification;
- rerun parameter sensitivities only where changed dependencies require it;
- rerun authority/adapters/perception replay/checkpoint tests;
- clean staging;
- deterministic dual build;
- detached Manifest;
- member path/bytes/SHA verification;
- clean-copy validation.

The new validator must contain tests that FAIL on exact v1.2.0.

---

# 7. Anti-loop rule

Do not return to governance for ordinary implementation choices.

Research, repair and retest autonomously.

Do not produce a new broad “complete project re-audit”.

This is a targeted hardening continuation.

Stop only for:

1. `EUROPE-1890 DYNAMIC CAMPAIGN QUALIFICATION CANDIDATE — HARDENED`
2. `HWS CORE CHANGE REQUIRED`
3. `AUTHORIAL DYNAMIC CAMPAIGN DECISION REQUIRED`
4. `INPUT_NONCONFORMANT`
5. technical/quota interruption with machine-resumable checkpoint.

If a new problem is discovered, first determine whether it is causally coupled to these three hardening defects. Ordinary unrelated “nice to improve” observations do not expand scope.

---

# 8. Candidate/version and authority boundary

Bind the new candidate explicitly to v1.2.0 SHA:

`740aebcfcf5d84dd30734323d92eeb405c97121a38d8cd8bcadbb6fbf90455be`

Use the next semantically appropriate candidate version:
- patch-level if only qualification/configuration corrections are made;
- minor-level if a new campaign runtime perception adapter or materially new qualification layer is introduced.

The new candidate may recommend:
`CAMPAIGN_QUALIFIED`

but may not self-grant it.

It may not:
- run the actual Europe-1890 Day-0 state into 1891;
- create the Canonical actual realization;
- authorize Day-1;
- open Canonical Freeze;
- modify Foundational Canon;
- modify HWS 3.5.0 Core without a formal Core escalation.

Maintain interruption-safe machine-resumable state throughout.

Begin from exact v1.2.0 bytes and close only the reproduced hardening defects.
