# HWS 3.5 Procedure Semantics

## Scope

HWS 3.5 adds a generic, additive procedure mode without changing the meaning
of HWS 3.4.1 legacy procedures.  It contains no Europe-1890 actor identity,
member list, office name, voting weight, threshold, or historical rule.

## Explicit semantic modes

Every procedure is interpreted in exactly one mode.

- `HWS34-LEGACY-1`: the existing `quorum`, `approval_threshold`,
  `vote_weights`, and `veto_offices` calculation is preserved.
- `HWS35-COMPOUND-1`: ordered `threshold_clauses` are evaluated independently
  with conjunction `ALL`.

An unversioned mixture of legacy and compound fields is not assigned an
implicit precedence.  Evaluation produces a deterministic fail-closed
rejection report; state validation also identifies the malformed procedure.

## Compound membership and ballots

A compound procedure declares:

- an ordered, unique `eligible_members` array;
- `member_identity_by_office`, covering every eligible office;
- exact `member_vote_weights`, covering every eligible member;
- ordered `threshold_clauses` and conjunction `ALL`.

Member identity is the counting unit.  Two offices mapped to one member do not
create two member votes or two applications of that member's weight.  Multiple
ballots for the same member must agree; conflicting decisions fail closed.

## Exact threshold representation

Every compound threshold and member weight is a canonical rational object:

```json
{"numerator": 2, "denominator": 3}
```

The numerator and denominator are positive coprime integers, with the
numerator not exceeding the denominator for thresholds.  Comparisons use
integer cross-multiplication.  Binary floating-point division is not a decision
input.

The required clause bases are:

- `APPROVAL_WEIGHT`;
- `APPROVING_MEMBER_COUNT`.

Each clause selects `ELIGIBLE` or `PARTICIPATING` as its denominator.  No value
from one clause can compensate for failure of another clause.

## Dynamic affected-member consent

A compound procedure may declare `affected_member_consent`.  An action then
names protected target references.  Each reference is resolved through the
state's `protected_target_registry`, which supplies one or more stable affected
member identities.  Missing targets, type mismatches, unknown members, or an
empty mandatory resolution fail closed.  Every resolved member must have an
independent affirmative consent record; a negative or absent consent rejects.
Static veto lists are not used as a substitute.

## Initiation constraints

Compound procedures may restrict initiating offices and require action-local
precondition clauses.  A clause can require an exact action value and an
evidence SHA-256.  These are generic admission controls; evidentiary meaning
and historical bindings remain consumer content.

## Auditable report

The compound report binds the procedure and proposal causal identities,
semantic version, exact eligible and participating weight, stable eligible,
participating, approving and rejecting member sets, each ordered threshold
clause and exact operands, affected-target resolution, every consent result,
effective time, temporary authorization identity, expiry deadline,
ratification dependency, final authorization state, and a canonical report
SHA-256.

## Lifecycle coupling

A compound procedure may declare a generic temporary authorization lifecycle.
Successful evaluation creates exactly one temporary authorization and one
deadline record.  The original action effect can be applied once.  Timely
ratification changes the authorization state without reapplying that effect.
Expiry changes the correct active authorization to `EXPIRED`; late
ratification is explicitly rejected and cannot resurrect it.

