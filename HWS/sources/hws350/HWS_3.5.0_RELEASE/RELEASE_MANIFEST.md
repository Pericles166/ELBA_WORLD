# HWS 3.5.0 release manifest

HWS 3.5.0 is a sealed, generic Core successor candidate derived byte-for-byte
from the frozen HWS 3.4.1 release before additive engineering changes. Its
technical qualification is complete; governance acceptance is not.

## Controlling status

- HWS 3.5.0 = **TECHNICALLY_QUALIFIED_CANDIDATE / PENDING_GOVERNANCE_ACCEPTANCE**
- HWS 3.4.1 = **FROZEN AUTHORITATIVE CORE**
- Europe-1890 Pack = **NOT_QUALIFIED / BLOCKED_AT_EP7**
- 1891+ = **NOT STARTED**
- Canonical Freeze = **DISABLED**

## Candidate qualification

The candidate passes 127 tests, 19 independent audit checks, seven targeted
semantic mutations with zero survivors, a 360-month Detailed simulation with
full replay, a 100-year 400-member ROM stress test, a 24-month identified run,
schema and registry regeneration, exact-deadline checkpoint restore, two
byte-identical wheel builds, and a clean installed CLI run.

The unchanged EP-7 probe no longer produces the prior false authorization. Its
mixed legacy/new procedure fields now fail closed. This is a Core consumer
contract result only; it does not qualify or continue the Europe-1890 pack.

## Compatibility

HWS 3.4.1 procedures can retain their behavior under explicit mode
`HWS34-LEGACY-1`. New compound procedures use `HWS35-COMPOUND-1`, exact
rationals, stable member identity, and conjunction across every threshold
clause. A state-only migration is supplied. Old binary checkpoints and event
logs are not claimed compatible and must not be relabeled as 3.5 evidence.

## Package integrity

`SHA256SUMS.txt` is the complete lexical inventory of release files except for
itself. The wheel SHA-256 is
`466fe279754241be69dabe3b816c9e69d70a3c2a6ed20623d691a5683e8144f2`.
The outer ZIP is built with fixed timestamps and permissions; its detached hash
is provided beside the archive and in the detached acceptance-candidate JSON.

This manifest, `RELEASE_MANIFEST.json`, the model card, permissible-use
statement, qualification reports, and continuation checkpoint must be read
together. None enables Canonical Freeze or substitutes for governance action.
