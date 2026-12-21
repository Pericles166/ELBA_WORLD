# HWS 3.5.0 Core candidate

HWS 3.5.0 is a generic, additive successor to the frozen HWS 3.4.1 Core. It
adds explicit compound institutional procedure semantics, stable-member vote
accounting, affected-member consent, exact-day deadlines, temporary
authorization lifecycles, and a state-only 3.4.1 migration path.

## Status

- HWS 3.5.0 = **TECHNICALLY_QUALIFIED_CANDIDATE / PENDING_GOVERNANCE_ACCEPTANCE**
- HWS 3.4.1 = **FROZEN AUTHORITATIVE CORE**
- Europe-1890 Pack = **NOT_QUALIFIED / BLOCKED_AT_EP7**
- 1891+ = **NOT STARTED**
- Canonical Freeze = **DISABLED**

This archive is not a governance acceptance, Canonical certificate, historical
content pack, or continuation of the Europe-1890 mainline.

## Install and smoke test

Python 3.11 or newer is required.

```bash
python -m venv .venv
.venv/bin/pip install dist/hws32-3.5.0-py3-none-any.whl
.venv/bin/hws32 selftest \
  --anchor examples/SYNTHETIC_1890_ANCHOR_NONCANONICAL.json \
  --scenario examples/SYNTHETIC_1890_SCENARIO_NONCANONICAL.json \
  --months 2
```

The examples are synthetic non-Canonical fixtures. They make no historical
claim.

## Procedure compatibility

HWS 3.5.0 supports two explicit modes:

- `HWS34-LEGACY-1` preserves the 3.4.1 quorum, approval-weight, and veto
  calculation for migrated or intentionally legacy procedures.
- `HWS35-COMPOUND-1` evaluates every declared threshold clause with exact
  rational arithmetic and conjunction `ALL`. Weight on one axis cannot
  compensate for a failing member-count axis.

Mixed, undeclared, malformed, or ambiguous procedure semantics fail closed.
The unchanged EP-7 static probe is retained under
`provenance/consumer_contract/` and now receives a fail-closed decision without
editing the probe.

## Exact temporal behavior

Structural federates remain monthly. Temporary authorization deadlines are
exact absolute-time transitions inserted before a crossed monthly boundary.
`T24:00:00` is normalized to the following day at `T00:00:00`; durations are
calendar-day additions. At an equal timestamp, expiry precedes ratification.

## Qualification evidence

Run the complete reproducible qualification harness:

```bash
python tools/validate_release.py
python tools/audit_350.py
python tools/verify_sha256s.py
```

The release includes full-suite, 360-month detailed/replay, 100-year ROM
stress, identified 24-month, mutation, independent audit, package, clean-install,
archive, migration, temporal, and reproducibility evidence under `provenance/`.

Start with `RELEASE_MANIFEST.md`, `docs/PROCEDURE_SEMANTICS_3.5.md`,
`docs/TEMPORAL_SUBSTRATE_3.5.md`, `docs/MIGRATION_3.4.1_TO_3.5.0.md`, and
`docs/PERMISSIBLE_USE_3.5.0.md`.
