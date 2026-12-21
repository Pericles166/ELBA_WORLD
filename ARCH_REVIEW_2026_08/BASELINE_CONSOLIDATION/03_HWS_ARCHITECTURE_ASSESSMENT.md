# 03 — HWS Architecture Assessment

**Scope:** HWS 3.5.0 Core, Europe-1890 capability integration, Windows execution lane, hwsctl, tranchectl, and Control Center  
**Method:** static file/hash/source analysis only

## 1. Assessment boundary

This document distinguishes the intended HWS architecture from formal qualification/authority, current local implementation, and review findings. It does not decide how any finding should be remediated.

## 2. HWS and control-plane design

### A — Design Intent

HWS 3.5.0 is the generic historical simulation engine. The Core architecture comprises:

1. identity and input binding;
2. agency separation among persons, offices, institutions, members, factions, and organizations;
3. explicitly versioned legacy/compound procedures;
4. authorization lifecycle and exact deadlines;
5. transactional monthly federates;
6. event sourcing, patch/contribution/RNG trace and hash chains;
7. audit, replay, schema, inventory, and deterministic packaging.

The Europe-1890 Capability Pack owns world-specific ontology, evidence, institutions, actors, economy, military, space, perception, initial state, and adapters. HWS convenience must not rewrite the world model or Canon.

hwsctl is intended as a mechanical local control plane. Its responsibilities are authority/job validation, isolation, one-shot latch, HWS child invocation, replay/checkpoint validation, protected-artifact checks, evidence packaging, and result manifest generation. It must not implement federates, RNG, scheduling, or state transitions.

The bounded tranche workflow preserves one-month HWS atomicity while changing the Project Author interaction unit. tranchectl derives and sequences single-use monthly work from one finite parent authority. Control Center is the production cockpit and delivery surface; it does not grant authority.

## 3. Governance and qualification baseline

### B — Governance Truth

| Surface | Formal local status | Binding |
|---|---|---|
| HWS Core | 3.5.0 frozen authoritative | sealed ZIP SHA `75a1eb96…23af` |
| Capability Pack | v1.3.1 campaign-qualified | SHA `f0ac5c25…0880d` |
| Day-1 Launch Package | v1.0.2 | SHA `46882cbd…bbc8c` |
| Windows execution profile | qualified | `EUROPE1890_WINDOWS_EXECUTION_PROFILE_V1` |
| hwsctl base/controller | v1.1.0 represented as qualified in active config | base and official-mode qualification artifacts |
| Official-mode policy | qualified policy-only/zero-tick record | binds policy SHA from the 41-file baseline |
| Tranche workflow | approved bounded production workflow | Project Author decision, delegation addendum, SOP, architecture v3.1 |
| Official results | valid actual outputs pending Freeze/Canon | result manifests and latches |

The HWS release archive internally retains candidate/PENDING wording. External HWS governance acceptance expressly binds the existing archive SHA and promotes status without rebuilding the ZIP. This is an intentional sealed-bytes/governance separation, not a Core version conflict.

The formal Windows lane uses Python 3.12.10 and package versions within the qualified constraints. Release validation used a different qualified environment. The platform qualification treats the Windows lane independently and prohibits silent upgrades without review.

## 4. Runtime asset baseline

### C — Runtime Reality

| Asset | Local path/state |
|---|---|
| Authoritative Core ZIP | `HWS/authoritative/sealed/HWS_3.5.0_RELEASE.zip` |
| Extracted Core source | `HWS/sources/hws350/HWS_3.5.0_RELEASE`, 212 files |
| Wheel | `dist/hws32-3.5.0-py3-none-any.whl`, SHA `466fe279…144f2` |
| Installed Core | Windows execution venv, 78 `hws32` source files |
| Live hwsctl config | `HWS/config/hwsctl/europe1890.json`, SHA `e0c395bc…daf52` |
| hwsctl current source | `HWS/controller/hwsctl`, 40 inventory-managed files |
| hwsctl qualified baseline | 41 files preserved in qualification evidence and `D:\HWS` legacy validated origin |
| hwsctl runtime binding | `.pth` points directly to current `D:\ELBA_WORLD\HWS\controller\hwsctl\src` |
| tranche controller | `HWS/tools/tranchectl/tranchectl.py`, version 1.0.0 |
| Control Center | `HWS/apps/HWSControlCenter/current/HWSControlCenter.exe`, product 1.2.0 |
| Official execution evidence | February plus six March–August official run directories |
| Tranche terminal state | `TERMINAL_PASS`, six of six children completed |

Read-only byte verification established:

- sealed HWS ZIP and extracted 212-file source: zero differences;
- `SHA256SUMS.txt`: 211/211 entries valid;
- installed 78-file `hws32` source and extracted source subset: zero differences;
- all seven official trace manifests identify model version 3.5.0 and replay verification;
- active config binds the expected sealed ZIP and wheel hashes.

Official Day-1/month execution loads the hash-bound HWS source embedded in the Capability/launch package before other paths. The installed wheel is also byte-aligned and supports replay/probing.

## 5. Controller qualification drift

### C — Runtime Reality

The exact comparison is:

| Metric | Qualified baseline | Current source |
|---|---:|---:|
| Inventory-managed files | 41 | 40 |
| Inventory SHA-256 | `b7687b15…09a3` | `a2a1a084…e8f7` |
| Added | — | 0 |
| Removed | — | 1 |
| Modified | — | 4 |
| Unchanged | — | 36 |
| Hash mismatches against each inventory | 0 | 0 |

Changed payload:

| File | Static effect | Evidence classification |
|---|---|---|
| `src/hwsctl/official_policy.py` | Removes activation-authority load/hash/status/issuer prerequisite from the official admission path | `POTENTIAL_MATERIAL_CHANGE` |
| `src/hwsctl/doctor.py` | Removes the corresponding governance check and still has no inventory/source/policy binding check | `CONFIRMED_DEFECT` |
| `src/hwsctl/bootstrap.py` | Stops installing the bundled activation authority during init | `NONMATERIAL_CHANGE` for the already provisioned production root |
| `src/hwsctl/defaults/europe1890.json` | Removes activation-authority path/hash from fallback defaults; active config retains them | `NONMATERIAL_CHANGE` for current active config |
| `src/hwsctl/defaults/official_mode_activation_authority_v1.0.json` | Bundled copy removed; Governance copy remains | `NONMATERIAL_CHANGE` for current root, but part of binding drift |

The official admission call chain reaches `verify_governance_prerequisites`; therefore the `official_policy.py` deletion statically broadens the states that can pass that prerequisite. It changes governance admission, not HWS numerical simulation code.

Execution, job, runtime, child runner, replay, compare, qualification, schemas, and tests are among the 36 unchanged files. No HWS Core tick-semantic source drift was found within this controller delta.

### D — Review Findings

- Active runtime loads the changed 40-file source.
- Doctor does not read `PROJECT_INVENTORY.json`, hash the source tree, or compare the live policy hash with the qualification artifact.
- Doctor can therefore report PASS while live `official_policy.py` is `b936785e…824c3` and the qualification binds `2e767956…509db`.
- The qualification artifact and latch contain no automatic same-version successor clause found by the review.
- Later clean-production/localization/run authorities show operational use but do not bind the current inventory or current policy hash.
- No exact local requalification/rebinding of the 40-file bytes was found in ordinary files or the searched workspace/legacy archives.

The provenance conclusion is `PROVENANCE_UNRESOLVED`. This does not assert that external evidence does not exist.

## 6. Platform and path reality

### A — Design Intent

The Windows platform is intended to reproduce formal runs byte-for-byte within the frozen native profile. Cross-platform replay is an audit/portability concern and is not required to be bitwise identical unless divergence changes discrete historical behavior.

### B — Governance Truth

The Windows qualification records a first Linux-to-Windows difference of one ULP in the environment/weather path and classifies it as a nonblocking legacy cross-platform limitation. Native Windows repetitions are byte-identical under the frozen profile.

### C — Runtime Reality

- `pyvenv.cfg` retains `D:\HWS` as its home/executable origin and also records a staging path.
- activation scripts retain stale staging-root references.
- hwsctl's no-argument CLI default root is `D:\HWS`.
- supported command shims explicitly pass `D:\ELBA_WORLD\HWS`.
- installed dist-info provenance points to the legacy origin even though package bytes reconcile.

### D — Review Findings

The qualified lane is not fully self-contained from a path/provenance perspective and can misroute direct module invocation to the legacy root. Current shims avoid that default, but the portability/coupling remains an architecture fact.

## 7. Core provenance and compatibility observations

### D — Review Findings

- The reproducibility report and governance acceptance reference `HWS_3.5.0_RELEASE.sha256` and `HWS_3.5.0_ACCEPTANCE_CANDIDATE.json`; those detached files were not found in the workspace or reviewed ZIP entries.
- The acceptance requires preservation of predecessor 3.4.1, but its source/archive/wheel is not present in the workspace; the legacy origin is referenced instead.
- The package/distribution name remains `hws32`, and legacy HWS32/HWS34 schemas remain for compatibility. These are not evidence of an active 3.4/3.5 version split.
- Several low-level docstrings still say HWS 3.4; this is stale text, not active version identity.
- Old trace/checkpoint formats are not imported as 3.5-native evidence; the Core architecture explicitly defines that compatibility boundary.

## 8. Control Center and tranche integration

### A — Design Intent

Control Center v1.2.0 supports bounded tranche packages, compact review output, and Canon delivery while displaying EHS/Source Ecology status. It is not intended to run EHS as a simulator or collapse execution and Canon.

### C — Runtime Reality

Static source inspection indicates that the installed v1.2.0 UI reads:

- Canon boundary from hwsctl/config surfaces;
- terminal tranche state separately;
- EHS and Source Ecology identity/status;
- prose disposition to hide superseded January/February General History drafts.

The review did not launch the GUI.

### D — Review Findings

Control Center and tranchectl do not implement identical EHS/Source Ecology readiness checks. Control Center checks status strings; tranchectl checks EHS status plus release SHA and Source Ecology release SHA; neither reviewed path recomputes all live package content. This is a conformance-contract question, not a finding that either program is unauthorized.

## 9. Assessment summary by class

### A — Design Intent

Core, world capability, platform, controller, tranche sequencing, GUI, and Canon governance are deliberately separated.

### B — Governance Truth

HWS 3.5.0 and the Windows lane are formally accepted/qualified; bounded production authority exists; output does not self-grant Canon.

### C — Runtime Reality

Core bytes are internally consistent, official execution reached August, and the active runtime uses a controller source tree that differs from the qualified inventory.

### D — Review Findings

The primary unresolved architecture issue is control-plane qualification binding, accompanied by diagnostic blindness, legacy-root coupling, and detached provenance gaps. No remediation is selected here.

**PHASE 2 COMPLETE — NO REMEDIATION PERFORMED**
