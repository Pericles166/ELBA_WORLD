# Parameterization and uncertainty

HWS separates reconstruction uncertainty, epistemic uncertainty, model-form
uncertainty, and aleatory variation. Ensemble frequency is always labeled as a
model-internal frequency, never objective historical probability.

The executable parameter registry contains 77 bounded coefficients with units,
evidence grade, uncertainty kind, calibration flag, and description. A 3.4
Realization Manifest resolves all 77 values from registry defaults, scenario
values, and explicit overrides. Unknown names, omissions, nonnumeric values,
and out-of-range values fail validation.

Ten model-form domains are resolved completely. Each selected form must belong
to its executable registry, and release tests execute every declared form.
Changing one parameter or form changes the RealizationID.

The stochastic root binds master seed, sample index, address schema, process
registry hash, and all 12 process versions. Aleatory accesses use semantic
random addresses. Two ROM-shared processes are coupled exactly; the remaining
ten are Detailed-only processes whose versions and potential use are still
bound by the realization.

Common-random-number comparisons are intentional: two epistemic realizations
may use the same master seed and sample index, preserving aleatory primitives
while their different parameters or forms give them different RealizationIDs.
This design isolates epistemic effects without weakening archived identity.

The deprecated 3.2.1 partial plan remains 6/77 and 1/10 and is never promoted.
Its coverage is recomputed by the engine and is not evidence for 3.4 identity.
