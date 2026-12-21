# ELBA WORLD V3

This repository is the isolated implementation of the approved ELBA WORLD V3 architecture. It contains the successor historical-world runtime, EHS V3, governed control plane, WPF Control Center, legacy compatibility adapters, migrations, tests, and release evidence.

The repository grants no authority to modify protected ELBA WORLD roots or to perform an official run, Canon decision, publication, production activation, qualification, or requalification. See `WORKSPACE_POLICY.md`.

## Development entry points

```powershell
$env:PYTHONPATH = (Join-Path (Get-Location) 'src\python')
python -m pytest tests\python
python tools\verify_controlling_inputs.py
python tools\verify_dependency_locks.py
dotnet build src\dotnet\ElbaWorld.ControlCenter\ElbaWorld.ControlCenter.sln --configuration Release
```

Nonofficial integration and migration outputs are confined to ignored `runtime/scratch/`. Production and protected input paths are always read-only.

