# Windows candidate packaging

This directory builds a side-by-side ELBA WORLD V3 Control Center candidate. Candidate, publish, install, uninstall and rollback writes are confined to `runtime/scratch`; deterministic, content-bound receipts are written to `evidence/builds`. No script changes a production product directory or application pointer.

The stable Round-2 entry points are:

```powershell
powershell -NoProfile -File packaging\windows\build_installer.ps1 -OutputRoot runtime\scratch\install-rehearsal\candidate
powershell -NoProfile -File packaging\windows\verify_installer.ps1 -InstallerRoot runtime\scratch\install-rehearsal\candidate -RehearsalRoot runtime\scratch\install-rehearsal\image
```

Both relative roots resolve against the validated Round-2 workspace, must remain under `runtime/scratch`, and fail closed on ambiguous candidates or a non-clean rehearsal image. `CandidateZip` and `WorkspaceRoot` remain available for explicit automation. `rehearse_installer.ps1` performs one atomic full install/rollback/uninstall lifecycle against the isolated rehearsal image.

The candidate manifest always starts with `activation_authorized=false`. The
Round-2 MSI source is intentionally non-installing (`Condition="0"`); a caller
property cannot turn itself into authority. Only a later, separately governed,
content-bound A0 procedure or transform may enable production installation.
Possession of the package, a local setting, or successful rehearsal is not
activation authority.

The WiX project uses only an explicitly preinstalled `WixTargetsPath`; it never restores or downloads a toolset implicitly. The ZIP candidate remains the dependency-free installable side-by-side payload when WiX is unavailable.

The build is offline and lock-preserving. It bundles exact `elba_control`,
`elba_ehs`, `elba_world_runtime`, contract, lock, SBOM, provenance,
compatibility and rollback records, and it requires a clean output root.
Without locked win-x64 desktop runtime packs the payload is explicitly
framework-dependent. Without an externally authorized signing identity and
SignTool it remains `UNSIGNED_DEVELOPMENT_CANDIDATE`; the signing/verification
pipeline exists, but release acceptance remains fail-closed.
