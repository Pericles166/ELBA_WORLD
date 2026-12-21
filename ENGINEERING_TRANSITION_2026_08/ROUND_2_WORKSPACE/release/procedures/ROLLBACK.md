# Candidate rollback procedure

Rollback is selection of an immutable predecessor, not mutation of historical
state.  The Round-2 rehearsal restores only the staging-local pointer to the
synthetic predecessor and verifies the pointer before removing the staged
candidate.  It never rewrites world checkpoints, traces, observations,
evidence, claims, Actual, Canon, EHS, Governance, or qualification records.

The release rollback package binds the exact candidate, predecessor tag,
component rollback metadata, these procedure bytes, and the isolated lifecycle
receipt.  Production rollback remains unavailable without a separately
governed activation and rollback authority for the exact installed subject.
