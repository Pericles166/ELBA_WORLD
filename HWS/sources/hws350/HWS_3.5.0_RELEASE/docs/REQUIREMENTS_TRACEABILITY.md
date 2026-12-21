# HWS 3.5.0 requirements traceability

| Requirement | Implementation | Primary evidence |
|---|---|---|
| Explicit backward-compatible semantics | `hws32/agency.py` semantic-mode dispatcher | compound and migration tests; independent audit |
| Independent weight and member-count axes | exact threshold clauses with `ALL` conjunction | no-compensation tests; mutation review |
| Exact comparisons | canonical rational parser and `Fraction` arithmetic | boundary and malformed-ratio tests |
| Stable member identity | office/member registry and de-duplicated ballot resolution | duplicate-office and conflict tests |
| Dynamic affected-member consent | protected-target registry and consent ledger | positive, negative, missing, multiple-member tests |
| Generic admission controls | initiation and evidence-precondition clauses | precondition and wrong-initiator tests |
| Exact temporary lifecycle | authorization and deadline registries | creation, expiry, ratification, late/equal tests |
| Replay/checkpoint persistence | Core deadline events and checkpoint state | before/after-expiry restore and replay tests |
| 3.4.1 compatibility | state-only migration to explicit legacy mode | migration tests and report |
| Fail-closed consumer contract | unchanged EP-7 static probe | probe hash and audit result |
| Schema coverage | HWS 3.5 Draft 2020-12 schemas | schema tests and validation report |
| Genericity | no consumer member/institution/date labels in procedure logic | independent source scan |
| Regression stability | complete unit/integration suite | `TEST_RESULTS_3.5.0.json` |
| Long-run stability | 360-month Detailed and 100-year ROM runs | long-run and stress reports |
| Mutation resistance | seven targeted semantic mutations | `MUTATION_REVIEW_3.5.0.json` |
| Reproducible packaging | deterministic wheel/ZIP and clean install/unpack | package and reproducibility reports |
| Governance boundary | freeze certificate disabled and exact status labels | audit, manifest, acceptance candidate |
