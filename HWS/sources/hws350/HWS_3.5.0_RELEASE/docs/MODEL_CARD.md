# HWS 3.5.0 model card

## Intended role

HWS 3.5.0 is a candidate generic simulation Core for auditable,
institution-bound, non-Canonical experiments. It extends the frozen HWS 3.4.1
software mechanism without changing Canon, Day 0, Authorial Resolution, or any
consumer pack.

Its new qualified-candidate scope is narrow: explicit compound procedure
evaluation; stable member identity across multiple offices; dynamically
resolved affected-member consent; initiation and evidence preconditions;
exact-day temporary authorization expiry; ratification lifecycle; event replay;
checkpoint restore; schemas; and explicit state-only migration from 3.4.1.

## Status boundary

The technical evidence supports
`TECHNICALLY_QUALIFIED_CANDIDATE / PENDING_GOVERNANCE_ACCEPTANCE`. HWS 3.4.1
remains the frozen authoritative Core until governance accepts a successor.
Canonical Freeze remains disabled.

The candidate does not qualify:

- any historical person, office, institution, member, treaty, force structure,
  logistics system, campaign, or country ontology;
- the Europe-1890 pack or its EP-7 checkpoint;
- work for 1891 or later;
- ROM trajectory accuracy;
- any Canonical certificate or freeze decision.

## Decision semantics

`HWS35-COMPOUND-1` accepts coprime positive integer rational objects. Threshold
comparisons use exact integer/Fraction arithmetic. Each clause selects a basis
(`APPROVAL_WEIGHT` or `APPROVING_MEMBER_COUNT`) and a denominator population
(`ELIGIBLE` or `PARTICIPATING`). Every clause must pass. Office ballots are
resolved to stable member identities before counting or weighting.

Protected targets are bound through a registry at decision time. Every
dynamically affected active member must affirmatively consent. Missing target
bindings, missing consents, negative consents, conflicting ballots, malformed
ratios, and mixed semantic modes reject or fail closed with a causal procedure
report.

## Temporal semantics

The model keeps monthly structural dynamics while maintaining an exact
deadline queue for authorization lifecycle events. Deadlines crossed by a tick
are committed first as separate hash-chained events. A temporary authorization
is created once, may apply its effect once, and becomes terminally `RATIFIED`
or `EXPIRED`. Late ratification cannot resurrect it.

## Reproducibility and safeguards

State transitions remain executable JSON patches with before/after hashes,
event sequence, causal identities, and replay verification. RNG access remains
addressed and traced. Candidate state, procedure reports, manifests, traces,
and lifecycle records have Draft 2020-12 schemas. The archive uses a complete
SHA-256 inventory and fixed ZIP metadata.

The qualification suite includes 127 tests, an independently implemented
19-check audit, seven targeted semantic mutations with zero survivors, a
360-month detailed/replay run, a 100-year ROM stress run, deterministic wheel
and ZIP reproduction, and clean-install/unpack verification.

## Known limitations

HWS remains a model, not a source of historical fact. Monthly structural
cadence does not become submonthly simply because exact deadline events can be
inserted. The legacy procedure mode intentionally retains 3.4.1 behavior and
does not infer compound rules. State migration starts a newly identified 3.5.0
execution; binary checkpoints and old event logs are not claimed compatible.
