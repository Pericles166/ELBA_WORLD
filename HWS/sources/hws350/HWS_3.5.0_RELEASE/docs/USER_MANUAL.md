# HWS 3.5.0 user manual

## Command line

Use the installed `hws32` command or `python -m hws32`.

```bash
hws32 selftest --anchor ANCHOR.json --scenario SCENARIO.json --months 24
hws32 run --anchor ANCHOR.json --scenario SCENARIO.json --months 24 --output trace.json
hws32 replay --trace trace.json
hws32 ensemble --anchor ANCHOR.json --scenario SCENARIO.json --samples 10000 --output rom.json
hws32 migrate341 --state legacy-state.json --output state-3.5.json --report migration.json
```

`selftest` and `run` create identified scenario, realization, and execution
manifests. `replay` independently applies the event patches. `migrate341`
performs state-only migration and marks the result non-Canonical pending a new
3.5 identity manifest and governance.

## Selecting procedure semantics

Legacy procedures must declare `HWS34-LEGACY-1` after migration. New compound
procedures declare `HWS35-COMPOUND-1` and cannot contain legacy quorum,
approval-threshold, vote-weight, or veto fields.

A minimal compound procedure has:

```json
{
  "procedure_semantics": "HWS35-COMPOUND-1",
  "conjunction": "ALL",
  "eligible_offices": ["office-1", "office-2", "office-3"],
  "eligible_members": ["member-1", "member-2", "member-3"],
  "member_identity_by_office": {
    "office-1": "member-1",
    "office-2": "member-2",
    "office-3": "member-3"
  },
  "member_vote_weights": {
    "member-1": {"numerator": 1, "denominator": 2},
    "member-2": {"numerator": 1, "denominator": 3},
    "member-3": {"numerator": 1, "denominator": 6}
  },
  "threshold_clauses": [
    {
      "clause_id": "weight",
      "basis": "APPROVAL_WEIGHT",
      "denominator": "ELIGIBLE",
      "threshold": {"numerator": 2, "denominator": 3}
    },
    {
      "clause_id": "count",
      "basis": "APPROVING_MEMBER_COUNT",
      "denominator": "ELIGIBLE",
      "threshold": {"numerator": 2, "denominator": 3}
    }
  ]
}
```

Rational objects must contain exactly `numerator` and `denominator`, use
positive coprime integers, and represent a threshold in `(0, 1]`.

## Protected targets and consent

Set `affected_member_consent.mode` to `REQUIRED`, conjunction to `ALL`, and
declare allowed protected target types. Each action then references protected
targets. The active target registry must resolve each reference to one or more
active member identities. Consent is member-bound even when a member has
several offices.

## Temporary authorization

Set `authorization_lifecycle.mode` to `TEMPORARY`, choose a positive exact day
count, name a different ratification procedure, and use tie-break
`EXPIRY_BEFORE_RATIFICATION_AT_EQUAL_INSTANT`. The resulting report records the
authorization ID, exact expiry, and ratification dependency. Do not mutate the
deadline queue directly.

## Verification

Before relying on a candidate archive:

```bash
python tools/verify_sha256s.py
python tools/audit_350.py
python tools/validate_release.py
```

These checks do not confer governance acceptance or enable Canonical Freeze.
