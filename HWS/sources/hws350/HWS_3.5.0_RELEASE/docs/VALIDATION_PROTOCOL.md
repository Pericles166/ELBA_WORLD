# HWS 3.5.0 validation protocol

## Reproduction order

Use the exact dependency versions in `requirements-tested.txt`, then run:

```bash
python tools/export_registries.py
python tools/mutation_review_350.py
python tools/audit_350.py
python tools/validate_release.py
python tools/generate_sha256s.py
python tools/verify_sha256s.py
```

The release harness executes the complete test suite, including the 360-month
detailed run and 100-year ROM stress test. It separately runs an identified
24-month simulation, ROM/Detailed identity and RNG coupling, registry
regeneration, and every HWS 3.5 schema check.

The independent audit reconstructs decisive compound-threshold cases without
calling test helpers. It also checks malformed ratios, member de-duplication,
consent, exact expiry, checkpoint restore, replay, 3.4.1 migration, freeze
blocking, genericity, and the unchanged EP-7 probe.

## Package qualification

Build the wheel twice with a fixed `SOURCE_DATE_EPOCH` and compare SHA-256.
Install it into a clean virtual environment without the source tree on
`PYTHONPATH`, run the CLI self-test, and verify the imported module path points
into that environment. Generate the complete file inventory, build the ZIP
twice with fixed metadata, compare hashes, extract into a clean directory,
verify the inventory, and rerun the audit plus smoke tests there.

## Acceptance rule

Technical qualification requires every recorded check to pass. It produces a
candidate pending governance; it cannot change the frozen predecessor,
consumer-pack status, future-period status, or Canonical Freeze policy.
