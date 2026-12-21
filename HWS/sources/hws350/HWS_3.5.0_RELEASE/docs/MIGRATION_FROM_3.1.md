# Migration from HWS 3.1

`python -m hws32 migrate31` carries a 3.1 structural state into the 3.4 schema,
fills required domains, creates default actors plus a referentially closed
`SYNTHETIC_SMOKE_ONLY` agency graph, installs the current registries, calibrates
production scale once, and records every structural repair.

Migration preserves the immutable anchor object and its hash. It does not import 3.1 event logs as executable history, because those logs cannot reconstruct the state. It marks the result:

- `bootstrap_status = NONCANONICAL_MIGRATED_REQUIRES_NEW_CAMPAIGN`;
- `canonical_promotion_allowed = false`;
- `hws31_result_leakage = true`.

This is deliberate. A migrated state is useful for regression, comparison, or exploratory continuation. It cannot seed a clean pre-3.1 campaign and cannot pass Freeze Gate without a new Evidence Registry, ensemble, realization plan, Detailed replay, validation suite, and approvals.
