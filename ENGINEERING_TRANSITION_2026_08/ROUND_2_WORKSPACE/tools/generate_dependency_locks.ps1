[CmdletBinding(SupportsShouldProcess = $true, ConfirmImpact = "High")]
param(
    [switch]$UpdatePython,
    [switch]$UpdateDotNet
)

$ErrorActionPreference = "Stop"
$workspaceRoot = Split-Path -Parent $PSScriptRoot

if (-not $UpdatePython -and -not $UpdateDotNet) {
    throw "Specify -UpdatePython and/or -UpdateDotNet. Lock changes are explicit maintainer actions."
}

Push-Location $workspaceRoot
try {
    if ($UpdatePython) {
        if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
            throw "uv is required to regenerate uv.lock; no dependency will be installed automatically."
        }
        if ($PSCmdlet.ShouldProcess("uv.lock", "Regenerate reviewed Python dependency lock")) {
            & uv lock
            if ($LASTEXITCODE -ne 0) { throw "uv lock failed" }
        }
    }

    if ($UpdateDotNet) {
        if (-not (Get-Command dotnet -ErrorAction SilentlyContinue)) {
            throw "dotnet is required to regenerate .NET package locks."
        }
        $solutions = Get-ChildItem -Path "src/dotnet" -Filter "*.sln" -Recurse
        foreach ($solution in $solutions) {
            if ($PSCmdlet.ShouldProcess($solution.FullName, "Regenerate reviewed .NET dependency locks")) {
                & dotnet restore $solution.FullName --use-lock-file --force-evaluate
                if ($LASTEXITCODE -ne 0) { throw "dotnet restore failed: $($solution.FullName)" }
            }
        }
    }

    & python -B tools/verify_dependency_locks.py
    if ($LASTEXITCODE -ne 0) { throw "Generated lock verification failed" }
}
finally {
    Pop-Location
}
