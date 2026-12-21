# ELBA WORLD V3 release handoff assets

This directory contains the governed, source-controlled procedures and
registers consumed by the WP19 release-candidate generator.  It is not a
production installer and it grants no qualification, activation, official-run,
Actual, Canon, or publication authority.

Generated release evidence belongs under `evidence/release/`.  Build products,
migration packages, clean-clone checkouts, and isolated install images belong
under `runtime/scratch/`.  Production roots and application pointers are never
valid WP19 destinations.

The release candidate is layered deliberately:

1. the exact committed implementation and WP18 predecessor are bound first;
2. component, dependency, environment, migration, GUI, test, and evidence
   projection roots are bound into the release-candidate manifest;
3. the final evidence index includes the release manifest; and
4. the annotated acceptance tag is the outer binding for the manifest and
final evidence-index bytes.

This ordering prevents a release manifest/evidence-index self-hash cycle.
The PEP 517 backend is separately constrained by `build-constraints.txt` with
an exact published wheel SHA-256 and is included in the release SBOM; it is not
left to an ambient or unconstrained build environment.
