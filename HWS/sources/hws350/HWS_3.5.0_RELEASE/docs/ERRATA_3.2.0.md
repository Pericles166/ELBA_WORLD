# HWS 3.2.0 formal erratum

Date issued: 2026-08-12  
Corrective release: HWS 3.2.1

## Withdrawn claims

HWS 3.2.0 stated that its ROM plan preserved the same parameter draw, model
forms, realization identity, and counter-addressed shocks through Detailed
lifting. That statement was broader than the executable evidence supports.

The 3.2.0 ROM plan contains six sampled parameter values from a registry of 77
parameters and one model-form choice from ten registered domains. Lifting
replaced the Detailed epistemic maps with those partial maps. Only the economy
output and finance stress shocks explicitly read the ROM counter address in the
Detailed kernels. The consistency report assigned
`same_counter_shock_addressing = true` without deriving that result from a
complete process registry or RNG access trace.

Accordingly, the following 3.2.0 claims are withdrawn:

- full-system ROM-to-Detailed realization identity;
- complete stochastic coupling between ROM and Detailed;
- Canonical accreditation of the engine for campaigns that rely on those
  properties;
- zero unresolved blocker/critical issues.

## Claims retained within tested scope

The erratum does not negate the independently rerun properties of transactional
state commits, executable event replay, anchor immutability, entity/edge scoped
Detailed randomness, the generic state machines, or the synthetic long-run
numeric bounds. Those remain software properties, not historical validation.

## Release-archive correction

The original ZIP contains 159 regular files. `SHA256SUMS.txt` lists 109. The 50
unlisted entries are the checksum file itself and 49 generated Python bytecode
cache files. No additional unknown source file was found. HWS 3.2.1 removes all
bytecode caches and rejects any unlisted release file; the checksum file is the
sole explicit self-exclusion because a file cannot contain its own stable
cryptographic digest.

## Canonical effect

Any Canonical certificate or campaign authorization relying on HWS 3.2.0's
withdrawn realization-identity claim must be treated as invalid. HWS 3.2.1
cannot issue a Canonical certificate. Existing HWS 3.0.2 material at the
1918-02-28 `PORTOFERRAIO PEACE-SIGNED STATE` is historical project archive and
is not silently revised by this software erratum.
