# Side-by-side candidate installation procedure

## Round-2 rehearsal

The only installation operation authorized during Round 2 is extraction of an
exactly verified candidate into a fresh isolated directory beneath
`runtime/scratch/install-rehearsal/`.  The verifier must hold the candidate
stream from hashing through extraction, validate every declared member, reject
links and path traversal, and use only a staging-local selection pointer.

The rehearsal must verify all of the following before reporting success:

1. the candidate archive, manifest, source binding, runtime binding, SBOM,
   build provenance, compatibility matrix, and rollback metadata agree;
2. the target version directory is new and remains within the isolated root;
3. a pre-existing synthetic staging version remains separately addressable;
4. selecting the candidate changes only the staging pointer;
5. no production path or production application pointer changes; and
6. `A0_ACTIVATION_AUTHORIZED` remains false.

## Production boundary

Possession of an installable candidate, a successful rehearsal, a local
setting, or an implementation-complete tag is not production installation
authority.  Production installation is prohibited unless a separate,
content-bound A0 artifact authorizes the exact source, migration, package,
runtime, GUI, destination, and pointer.  No such authority is created by this
procedure.
