[CmdletBinding()]
param(
    [string]$WorkspaceRoot = (Split-Path -Parent $PSScriptRoot),
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$SourceCommit,
    [string]$WorkRoot = 'runtime\scratch\w19v',
    [string]$OutputReceipt = 'runtime\scratch\w19v\clean-build-input.json',
    [string]$PythonExecutable,
    [string]$DotnetExecutable,
    [string]$UvExecutable
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

$Wp18Tag = 'round2/wp18-conformance-complete'
$Wp18Subject = 'test(conformance): complete architecture and qualification evidence'
$ExpectedWp18TagObject = 'df8875b4768b6e636e74cb49862cc41548771ffe'
$ExpectedWp18Commit = 'aeafe085262de3b0f3b2009132847a21f04a1c78'
$Branch = 'engineering/v3-complete-implementation'

function Test-IsWithin([string]$Root, [string]$Candidate) {
    $rootFull = [IO.Path]::GetFullPath($Root).TrimEnd('\','/')
    $candidateFull = [IO.Path]::GetFullPath($Candidate).TrimEnd('\','/')
    return $candidateFull.StartsWith($rootFull + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)
}

function Test-IsWithinOrEqual([string]$Root, [string]$Candidate) {
    $rootFull = [IO.Path]::GetFullPath($Root).TrimEnd('\','/')
    $candidateFull = [IO.Path]::GetFullPath($Candidate).TrimEnd('\','/')
    return $candidateFull.Equals($rootFull, [StringComparison]::OrdinalIgnoreCase) -or
        (Test-IsWithin $rootFull $candidateFull)
}

function Assert-NoReparseChain([string]$Boundary, [string]$Path) {
    $root = [IO.Path]::GetFullPath($Boundary).TrimEnd('\','/')
    $candidate = [IO.Path]::GetFullPath($Path).TrimEnd('\','/')
    if (-not (Test-IsWithinOrEqual $root $candidate)) { throw "PATH_ESCAPES_BOUNDARY: $candidate" }
    if ([IO.File]::Exists($root) -or [IO.Directory]::Exists($root)) {
        if (([IO.File]::GetAttributes($root) -band [IO.FileAttributes]::ReparsePoint) -ne 0) {
            throw "REPARSE_BOUNDARY_PROHIBITED: $root"
        }
    }
    $cursor = if ([IO.File]::Exists($candidate) -or [IO.Directory]::Exists($candidate)) { $candidate } else { [IO.Path]::GetDirectoryName($candidate) }
    while ($cursor -and (Test-IsWithinOrEqual $root $cursor)) {
        if ([IO.File]::Exists($cursor) -or [IO.Directory]::Exists($cursor)) {
            if (([IO.File]::GetAttributes($cursor) -band [IO.FileAttributes]::ReparsePoint) -ne 0) {
                throw "REPARSE_PATH_PROHIBITED: $cursor"
            }
        }
        $cursor = [IO.Path]::GetDirectoryName($cursor)
    }
}

function Resolve-ScratchPath([string]$Root, [string]$Value, [string]$Reason) {
    $scratch = [IO.Path]::Combine($Root, 'runtime', 'scratch')
    $candidate = if ([IO.Path]::IsPathRooted($Value)) { [IO.Path]::GetFullPath($Value) } else { [IO.Path]::GetFullPath([IO.Path]::Combine($Root, $Value)) }
    if (-not (Test-IsWithin $scratch $candidate)) { throw $Reason }
    Assert-NoReparseChain $scratch $candidate
    return $candidate
}

function Write-JsonAtomic([string]$Path, [object]$Value) {
    $temporary = "$Path.partial-$([Guid]::NewGuid().ToString('N'))"
    $json = ($Value | ConvertTo-Json -Depth 100) + "`n"
    [IO.File]::WriteAllText($temporary, $json, [Text.UTF8Encoding]::new($false))
    [IO.File]::Move($temporary, $Path)
}

function ConvertTo-Sha256Hex([byte[]]$Bytes) {
    $algorithm = [Security.Cryptography.SHA256]::Create()
    try { return -join ($algorithm.ComputeHash($Bytes) | ForEach-Object { $_.ToString('x2') }) }
    finally { $algorithm.Dispose() }
}

function Assert-SameFile([string]$Expected, [string]$Observed, [string]$Reason) {
    if (-not [IO.File]::Exists($Expected) -or -not [IO.File]::Exists($Observed)) { throw $Reason }
    $left = [IO.FileInfo]::new($Expected)
    $right = [IO.FileInfo]::new($Observed)
    if ($left.Length -ne $right.Length -or
        (Get-FileHash -LiteralPath $Expected -Algorithm SHA256).Hash -ne
        (Get-FileHash -LiteralPath $Observed -Algorithm SHA256).Hash) { throw $Reason }
}

function Get-ReleaseEvidenceIdentity([string]$Clone) {
    [string[]]$paths = @(
        'evidence/EVIDENCE_INDEX.json',
        'evidence/release/ELBA_WORLD_V3_ACTIVATION_GATE_MATRIX.json',
        'evidence/release/ELBA_WORLD_V3_CLAIM_REGISTER.json',
        'evidence/release/ELBA_WORLD_V3_CLEAN_BUILD_RECEIPT.json',
        'evidence/release/ELBA_WORLD_V3_CONTROL_CENTER_COMPONENT_MANIFEST.json',
        'evidence/release/ELBA_WORLD_V3_LIMITATIONS_REGISTER.json',
        'evidence/release/ELBA_WORLD_V3_MIGRATION_DRY_RUN_RECEIPT.json',
        'evidence/release/ELBA_WORLD_V3_MIGRATION_PACKAGE_MANIFEST.json',
        'evidence/release/ELBA_WORLD_V3_PACKAGE_MANIFEST.json',
        'evidence/release/ELBA_WORLD_V3_RELEASE_CANDIDATE_MANIFEST.json',
        'evidence/release/ELBA_WORLD_V3_ROLLBACK_PACKAGE_MANIFEST.json',
        'evidence/release/ELBA_WORLD_V3_ROLLBACK_REHEARSAL.json',
        'evidence/release/ELBA_WORLD_V3_RUNTIME_MANIFEST.json',
        'evidence/release/ELBA_WORLD_V3_SBOM.spdx.json',
        'evidence/release/ELBA_WORLD_V3_SOURCE_MANIFEST.json',
        'evidence/release/ELBA_WORLD_V3_UNGRANTED_AUTHORITY_LIST.json'
    )
    [Array]::Sort($paths, [StringComparer]::Ordinal)
    $releaseRoot = [IO.Path]::Combine($Clone, 'evidence', 'release')
    if (-not [IO.Directory]::Exists($releaseRoot)) { throw 'FULL_RELEASE_EVIDENCE_ABSENT' }
    $actualReleaseFiles = @([IO.Directory]::GetFiles($releaseRoot, '*', [IO.SearchOption]::TopDirectoryOnly))
    if ($actualReleaseFiles.Count -ne 15) { throw 'FULL_RELEASE_EVIDENCE_OUTPUT_SET_INEXACT' }
    $rows = [Collections.Generic.List[object]]::new()
    foreach ($relative in $paths) {
        $path = [IO.Path]::Combine($Clone, $relative.Replace('/', [IO.Path]::DirectorySeparatorChar))
        if (-not [IO.File]::Exists($path)) { throw "FULL_RELEASE_EVIDENCE_MEMBER_ABSENT: $relative" }
        $file = [IO.FileInfo]::new($path)
        $rows.Add([ordered]@{
            path = $relative
            size = $file.Length
            sha256 = (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()
        })
    }
    $manifestPath = [IO.Path]::Combine($releaseRoot, 'ELBA_WORLD_V3_RELEASE_CANDIDATE_MANIFEST.json')
    $sbomPath = [IO.Path]::Combine($releaseRoot, 'ELBA_WORLD_V3_SBOM.spdx.json')
    $indexPath = [IO.Path]::Combine($Clone, 'evidence', 'EVIDENCE_INDEX.json')
    $manifest = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
    $index = Get-Content -LiteralPath $indexPath -Raw | ConvertFrom-Json
    if ($manifest.status -ne 'READY_FOR_SEPARATELY_GOVERNED_RELEASE_REVIEW' -or
        ([string]$manifest.release_content_root_sha256) -notmatch '^[0-9a-f]{64}$') {
        throw 'FULL_RELEASE_MANIFEST_INVALID'
    }
    if ($index.status -ne 'COMPLETE' -or $index.completion_phase -ne 'WP19' -or
        [int]$index.entry_count -ne 98 -or ([string]$index.content_root_sha256) -notmatch '^[0-9a-f]{64}$') {
        throw 'FULL_RELEASE_EVIDENCE_INDEX_INVALID'
    }
    $rootRows = @($rows.ToArray() | ForEach-Object {
        [ordered]@{ path = $_.path; sha256 = $_.sha256 }
    })
    $identityBytes = [Text.UTF8Encoding]::new($false).GetBytes(($rootRows | ConvertTo-Json -Depth 10 -Compress))
    return [ordered]@{
        status = 'PASS_FULL_RELEASE_EVIDENCE_GENERATED_AND_CHECKED'
        artifact_count = $rows.Count
        artifact_manifest = $rows.ToArray()
        artifact_root_sha256 = ConvertTo-Sha256Hex $identityBytes
        release_manifest_sha256 = (Get-FileHash -LiteralPath $manifestPath -Algorithm SHA256).Hash.ToLowerInvariant()
        sbom_sha256 = (Get-FileHash -LiteralPath $sbomPath -Algorithm SHA256).Hash.ToLowerInvariant()
        evidence_index_sha256 = (Get-FileHash -LiteralPath $indexPath -Algorithm SHA256).Hash.ToLowerInvariant()
        evidence_index_content_root_sha256 = [string]$index.content_root_sha256
        release_content_root_sha256 = [string]$manifest.release_content_root_sha256
    }
}

function Invoke-Checked([string]$Executable, [string[]]$Arguments, [string]$WorkingDirectory, [string]$Reason) {
    Push-Location -LiteralPath $WorkingDirectory
    try {
        & $Executable @Arguments
        if ($LASTEXITCODE -ne 0) { throw $Reason }
    }
    finally { Pop-Location }
}

function Select-ExactStructuredResult(
    [object[]]$Values,
    [string[]]$RequiredProperties,
    [string]$Reason,
    [switch]$ExactProperties
) {
    $matches = [Collections.Generic.List[object]]::new()
    foreach ($value in $Values) {
        if ($null -eq $value) { continue }
        [string[]]$actualProperties = if ($value -is [Collections.IDictionary]) {
            @($value.Keys | ForEach-Object { [string]$_ })
        }
        else { @($value.PSObject.Properties.Name) }
        if ($ExactProperties -and $actualProperties.Count -ne $RequiredProperties.Count) { continue }
        $complete = $true
        foreach ($name in $RequiredProperties) {
            $present = $false
            foreach ($actualName in $actualProperties) {
                if ($actualName.Equals($name, [StringComparison]::Ordinal)) {
                    $present = $true
                    break
                }
            }
            if (-not $present) {
                $complete = $false
                break
            }
        }
        if ($complete) { $matches.Add($value) }
    }
    if ($matches.Count -ne 1) { throw "$Reason`: $($matches.Count)" }
    return $matches[0]
}

function Get-RelativePath([string]$Root, [string]$Path) {
    $rootUri = [Uri]::new(([IO.Path]::GetFullPath($Root).TrimEnd('\') + '\'))
    return [Uri]::UnescapeDataString($rootUri.MakeRelativeUri([Uri]::new([IO.Path]::GetFullPath($Path))).ToString()).Replace('/', [IO.Path]::DirectorySeparatorChar)
}

function Copy-RunArtifacts(
    [string]$Clone,
    [string]$RunRoot,
    [object]$Build,
    [object]$Security,
    [string]$BuildReceipt,
    [string]$RehearsalReceipt,
    [string]$SnapshotPath,
    [string]$MigrationReceipt,
    [string]$WheelPath,
    [string]$RollbackPackage
) {
    [IO.Directory]::CreateDirectory($RunRoot) | Out-Null
    $candidateSource = [IO.Path]::GetFullPath([string]$Build.candidate)
    $candidateTarget = [IO.Path]::Combine($RunRoot, 'control-center-candidate.zip')
    [IO.File]::Copy($candidateSource, $candidateTarget, $false)
    [IO.File]::Copy($SnapshotPath, [IO.Path]::Combine($RunRoot, 'snapshot.json'), $false)
    [IO.File]::Copy($MigrationReceipt, [IO.Path]::Combine($RunRoot, 'migration-rehearsal-receipt.json'), $false)
    Write-JsonAtomic ([IO.Path]::Combine($RunRoot, 'installer-security-result.json')) $Security
    [IO.File]::Copy($RehearsalReceipt, [IO.Path]::Combine($RunRoot, 'installer-rehearsal-result.json'), $false)
    [IO.File]::Copy($BuildReceipt, [IO.Path]::Combine($RunRoot, 'control-center-build.json'), $false)
    $wheelTarget = [IO.Path]::Combine($RunRoot, [IO.Path]::GetFileName($WheelPath))
    [IO.File]::Copy($WheelPath, $wheelTarget, $false)
    $rollbackTarget = [IO.Path]::Combine($RunRoot, 'rollback-package.zip')
    [IO.File]::Copy($RollbackPackage, $rollbackTarget, $false)
    return [ordered]@{
        candidate_path = $candidateTarget
        candidate_sha256 = (Get-FileHash -LiteralPath $candidateTarget -Algorithm SHA256).Hash.ToLowerInvariant()
        build_receipt = [IO.Path]::Combine($RunRoot, 'control-center-build.json')
        rehearsal_receipt = [IO.Path]::Combine($RunRoot, 'installer-rehearsal-result.json')
        security_receipt = [IO.Path]::Combine($RunRoot, 'installer-security-result.json')
        migration_receipt = [IO.Path]::Combine($RunRoot, 'migration-rehearsal-receipt.json')
        snapshot = [IO.Path]::Combine($RunRoot, 'snapshot.json')
        wheel_path = $wheelTarget
        wheel_sha256 = (Get-FileHash -LiteralPath $wheelTarget -Algorithm SHA256).Hash.ToLowerInvariant()
        rollback_path = $rollbackTarget
        rollback_sha256 = (Get-FileHash -LiteralPath $rollbackTarget -Algorithm SHA256).Hash.ToLowerInvariant()
    }
}

function Invoke-FullReleaseEvidence(
    [string]$Clone,
    [object]$Run,
    [object]$CleanReceipt,
    [string]$ReceiptRelative,
    [string]$RunSuffix
) {
    $cloneScratch = [IO.Path]::Combine($Clone, 'runtime', 'scratch')
    $inputRoot = [IO.Path]::Combine($cloneScratch, 'wp19-release-inputs', $SourceCommit)
    Assert-NoReparseChain $cloneScratch $inputRoot
    if (-not [IO.Directory]::Exists($inputRoot)) { throw 'CLONE_SELECTED_INPUT_ROOT_ABSENT' }
    $candidateInput = [IO.Path]::Combine($inputRoot, 'control-center-candidate.zip')
    $buildInput = [IO.Path]::Combine($inputRoot, 'control-center-build.json')
    $rehearsalInput = [IO.Path]::Combine($inputRoot, 'control-center-install-rehearsal.json')
    $securityInput = [IO.Path]::Combine($inputRoot, 'installer-security-result.json')
    Assert-SameFile ([string]$Run.copied_inputs.candidate_path) $candidateInput 'CLONE_SELECTED_CANDIDATE_DIVERGED'
    Assert-SameFile ([string]$Run.copied_inputs.build_receipt) $buildInput 'CLONE_SELECTED_BUILD_RECEIPT_DIVERGED'
    Assert-SameFile ([string]$Run.copied_inputs.rehearsal_receipt) $rehearsalInput 'CLONE_SELECTED_REHEARSAL_RECEIPT_DIVERGED'
    Assert-SameFile ([string]$Run.copied_inputs.security_receipt) $securityInput 'CLONE_SELECTED_SECURITY_RECEIPT_DIVERGED'

    $migrationInput = [IO.Path]::Combine($inputRoot, 'migration-rehearsal-receipt.json')
    $snapshotInput = [IO.Path]::Combine($inputRoot, 'clean-checkout-snapshot.json')
    $wheelInput = [IO.Path]::Combine($inputRoot, [IO.Path]::GetFileName([string]$Run.copied_inputs.wheel_path))
    foreach ($copy in @(
        [ordered]@{ source = [string]$Run.copied_inputs.migration_receipt; destination = $migrationInput },
        [ordered]@{ source = [string]$Run.copied_inputs.snapshot; destination = $snapshotInput },
        [ordered]@{ source = [string]$Run.copied_inputs.wheel_path; destination = $wheelInput }
    )) {
        if ([IO.File]::Exists($copy.destination)) { throw 'CLONE_FINAL_SELECTED_INPUT_ALREADY_EXISTS' }
        [IO.File]::Copy($copy.source, $copy.destination, $false)
    }

    $cloneReceipt = [IO.Path]::Combine($Clone, $ReceiptRelative.Replace('/', [IO.Path]::DirectorySeparatorChar))
    if (-not (Test-IsWithin $cloneScratch $cloneReceipt)) { throw 'CLONE_CLEAN_RECEIPT_OUTSIDE_SCRATCH' }
    Assert-NoReparseChain $cloneScratch $cloneReceipt
    if ([IO.File]::Exists($cloneReceipt) -or [IO.Directory]::Exists($cloneReceipt)) { throw 'CLONE_CLEAN_RECEIPT_ALREADY_EXISTS' }
    [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($cloneReceipt)) | Out-Null
    Write-JsonAtomic $cloneReceipt $CleanReceipt

    $env:TEMP = [IO.Path]::Combine($hostTempRoot, 'e4', "$verificationId$RunSuffix")
    $env:TMP = $env:TEMP
    if (Test-IsWithinOrEqual $workspace $env:TEMP) { throw 'FINALIZATION_TEMP_ROOT_INSIDE_WORKSPACE' }
    Assert-NoReparseChain $hostTempRoot $env:TEMP
    [IO.Directory]::CreateDirectory($env:TEMP) | Out-Null
    $env:UV_CACHE_DIR = [IO.Path]::Combine($env:TEMP, 'uv')
    $env:UV_PYTHON_INSTALL_DIR = [IO.Path]::Combine($env:TEMP, 'up')
    [IO.Directory]::CreateDirectory($env:UV_CACHE_DIR) | Out-Null
    [IO.Directory]::CreateDirectory($env:UV_PYTHON_INSTALL_DIR) | Out-Null

    $packageRoot = [IO.Path]::Combine($cloneScratch, 'wp19-release', $SourceCommit.Substring(0, 12))
    $migrationPackage = [IO.Path]::Combine($packageRoot, 'ELBA_WORLD_V3_MIGRATION_3.0.0.zip')
    $rollbackPackage = [IO.Path]::Combine($packageRoot, 'ELBA_WORLD_V3_ROLLBACK_3.0.0.zip')
    $common = @(
        '--source-commit',$SourceCommit,
        '--control-center-build-receipt',$buildInput,
        '--control-center-rehearsal-receipt',$rehearsalInput,
        '--installer-security-result',$securityInput,
        '--migration-dry-run-input',$migrationInput,
        '--clean-build-input',$cloneReceipt,
        '--migration-package',$migrationPackage,
        '--rollback-package',$rollbackPackage,
        '--python-wheel',$wheelInput
    )
    Invoke-Checked $python (@('tools/release_candidate.py','--write') + $common) $Clone 'WP19_FULL_RELEASE_EVIDENCE_WRITE_FAILED'
    Invoke-Checked $python (@('tools/release_candidate.py','--check') + $common) $Clone 'WP19_FULL_RELEASE_EVIDENCE_CHECK_FAILED'
    return Get-ReleaseEvidenceIdentity $Clone
}

function Invoke-CleanRun([string]$Clone, [string]$RunId, [string]$RunRoot, [string]$StateRoot) {
    $stateRoot = [IO.Path]::GetFullPath($StateRoot)
    if ([IO.Directory]::Exists($stateRoot) -or [IO.File]::Exists($stateRoot)) {
        throw 'CANONICAL_STATE_ROOT_MUST_BE_ABSENT'
    }
    Assert-NoReparseChain $work $stateRoot
    $runSuffix = if ($RunId -eq 'clean-clone-a') { 'a' } elseif ($RunId -eq 'clean-clone-b') { 'b' } else { throw 'UNKNOWN_CLEAN_RUN_ID' }
    foreach ($name in $ambientClearNames) {
        [Environment]::SetEnvironmentVariable($name, $null, [EnvironmentVariableTarget]::Process)
    }
    $env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = '1'
    $env:TEMP = [IO.Path]::Combine($hostTempRoot, 'e3', "$verificationId$runSuffix")
    $env:TMP = $env:TEMP
    if (Test-IsWithinOrEqual $workspace $env:TEMP) { throw 'PROCESS_TEMP_ROOT_INSIDE_WORKSPACE' }
    Assert-NoReparseChain $hostTempRoot $env:TEMP
    $env:UV_CACHE_DIR = [IO.Path]::Combine($env:TEMP, 'uv')
    $env:UV_PYTHON_INSTALL_DIR = [IO.Path]::Combine($env:TEMP, 'up')
    $env:UV_NO_PYTHON_DOWNLOADS = '1'
    $env:UV_LINK_MODE = 'copy'
    $env:UV_CONFIG_FILE = [IO.Path]::Combine($env:TEMP, 'uv.toml')
    [IO.Directory]::CreateDirectory($env:TEMP) | Out-Null
    [IO.File]::WriteAllText($env:UV_CONFIG_FILE, '', [Text.UTF8Encoding]::new($false))
    $env:NUGET_PACKAGES = [IO.Path]::Combine($stateRoot, 'nuget-packages')
    $env:NUGET_HTTP_CACHE_PATH = [IO.Path]::Combine($stateRoot, 'nuget-http-cache')
    $env:NUGET_PLUGINS_CACHE_PATH = [IO.Path]::Combine($stateRoot, 'nuget-plugins-cache')
    $env:DOTNET_CLI_HOME = [IO.Path]::Combine($stateRoot, 'dotnet-cli-home')
    $env:DOTNET_SKIP_FIRST_TIME_EXPERIENCE = '1'
    $env:DOTNET_NOLOGO = '1'
    $env:DOTNET_CLI_TELEMETRY_OPTOUT = '1'
    foreach ($statePath in @(
        $env:TEMP,$env:UV_CACHE_DIR,$env:UV_PYTHON_INSTALL_DIR,$env:NUGET_PACKAGES,
        $env:NUGET_HTTP_CACHE_PATH,$env:NUGET_PLUGINS_CACHE_PATH,$env:DOTNET_CLI_HOME
    )) { [IO.Directory]::CreateDirectory($statePath) | Out-Null }
    Invoke-Checked 'git' @('clone','--no-hardlinks','--no-checkout',$workspace,$Clone) $workspace 'CLEAN_CLONE_FAILED'
    Invoke-Checked 'git' @('-c',"safe.directory=$Clone",'config','core.autocrlf','false') $Clone 'CLEAN_CLONE_GIT_CONFIG_FAILED'
    Invoke-Checked 'git' @('-c',"safe.directory=$Clone",'config','core.eol','lf') $Clone 'CLEAN_CLONE_GIT_CONFIG_FAILED'
    Invoke-Checked 'git' @('-c',"safe.directory=$Clone",'config','core.longpaths','true') $Clone 'CLEAN_CLONE_GIT_CONFIG_FAILED'
    Invoke-Checked 'git' @('-c',"safe.directory=$Clone",'checkout','-B',$Branch,$SourceCommit) $Clone 'EXACT_SOURCE_CHECKOUT_FAILED'
    $head = (& git -c "safe.directory=$Clone" -C $Clone rev-parse HEAD).Trim()
    $tree = (& git -c "safe.directory=$Clone" -C $Clone rev-parse 'HEAD^{tree}').Trim()
    if ($head -ne $SourceCommit -or $tree -ne $sourceTree) { throw 'CLEAN_CHECKOUT_SUBJECT_MISMATCH' }
    $initialStatus = @(& git -c "safe.directory=$Clone" -C $Clone status --porcelain=v1 --untracked-files=all)
    if ($initialStatus.Count -ne 0) { throw 'CLEAN_CHECKOUT_NOT_CLEAN' }

    $protectedSnapshot = [IO.Path]::Combine($Clone, 'runtime', 'scratch', 'wp19', 'protected-before.json')
    Invoke-Checked $python @('tools/verify_protected_paths.py','--snapshot',$protectedSnapshot) $Clone 'PROTECTED_SNAPSHOT_FAILED'
    Invoke-Checked $python @('tools/verify_dependency_locks.py','--root',$Clone) $Clone 'LOCKED_DEPENDENCY_VERIFICATION_FAILED'
    Invoke-Checked $python @('tools/import_protected_artifacts.py','--rehydrate') $Clone 'PROTECTED_IMPORT_REHYDRATION_FAILED'
    $dependencyState = [IO.Path]::Combine($Clone, 'runtime', 'scratch', 'wp19', 'dependency-state')
    $packageCache = $env:NUGET_PACKAGES
    $solutionArtifacts = [IO.Path]::Combine($Clone, 'runtime', 'scratch', 'wp19', 'solution-artifacts')
    [IO.Directory]::CreateDirectory($dependencyState) | Out-Null
    [IO.Directory]::CreateDirectory($packageCache) | Out-Null
    [IO.Directory]::CreateDirectory($solutionArtifacts) | Out-Null
    $solution = [IO.Path]::Combine($Clone, 'src', 'dotnet', 'ElbaWorld.ControlCenter', 'ElbaWorld.ControlCenter.sln')
    Invoke-Checked $dotnet @('restore',$solution,'--locked-mode','--packages',$packageCache,'--artifacts-path',$solutionArtifacts) $Clone 'LOCKED_SOLUTION_RESTORE_FAILED'
    Invoke-Checked $python @('tools/architecture_conformance.py','--verify-recorded-ref',$Wp18Tag) $Clone 'WP18_CONFORMANCE_REHYDRATION_FAILED'

    $project = [IO.Path]::Combine($Clone, 'src', 'dotnet', 'ElbaWorld.ControlCenter', 'src', 'ElbaWorld.ControlCenter', 'ElbaWorld.ControlCenter.csproj')
    Invoke-Checked $dotnet @(
        'restore',$project,'--locked-mode',
        "-p:RestorePackagesPath=$packageCache",
        "-p:MSBuildProjectExtensionsPath=$dependencyState\"
    ) $Clone 'LOCKED_DOTNET_RESTORE_FAILED'
    Invoke-Checked $dotnet @('test',$solution,'--no-restore','--configuration','Release','--artifacts-path',$solutionArtifacts) $Clone 'DOTNET_TESTS_FAILED'

    Invoke-Checked $uv @('lock','--check','--directory',$Clone) $Clone 'UV_LOCK_CHECK_FAILED'
    Invoke-Checked $uv @('sync','--frozen','--all-extras','--python',$python,'--directory',$Clone) $Clone 'UV_FROZEN_SYNC_FAILED'
    $venvPython = [IO.Path]::Combine($Clone, '.venv', 'Scripts', 'python.exe')
    if (-not [IO.File]::Exists($venvPython)) { throw 'UV_SYNC_PYTHON_ABSENT' }
    $pytestRoot = [IO.Path]::Combine($env:TEMP, 'pt')
    $pytestBootstrap = "import sys;from pathlib import Path;sys.path.insert(0,str(Path.cwd()));import pytest;raise SystemExit(pytest.main(sys.argv[1:]))"
    Invoke-Checked $venvPython @('-I','-B','-c',$pytestBootstrap,'tests/python','-q','-p','no:cacheprovider','--basetemp',$pytestRoot) $Clone 'PYTHON_TESTS_FAILED'
    $wheelRoot = [IO.Path]::Combine($Clone, 'runtime', 'scratch', 'wp19', 'wheel')
    $wheelSourceArchive = [IO.Path]::Combine($env:TEMP, 'ws.zip')
    $wheelSource = [IO.Path]::Combine($env:TEMP, 'ws')
    [IO.Directory]::CreateDirectory($wheelRoot) | Out-Null
    [IO.Directory]::CreateDirectory($wheelSource) | Out-Null
    Invoke-Checked 'git' @('-c',"safe.directory=$Clone",'-C',$Clone,'archive','--format=zip',"--output=$wheelSourceArchive",$SourceCommit,'pyproject.toml','README.md','src/python') $Clone 'PYTHON_WHEEL_SOURCE_ARCHIVE_FAILED'
    Expand-Archive -LiteralPath $wheelSourceArchive -DestinationPath $wheelSource
    $oldEpoch = $env:SOURCE_DATE_EPOCH
    try {
        $env:SOURCE_DATE_EPOCH = (& git -c "safe.directory=$Clone" -C $Clone show -s --format=%ct $SourceCommit).Trim()
        $buildConstraints = [IO.Path]::Combine($Clone, 'release', 'build-constraints.txt')
        Invoke-Checked $uv @('build','--wheel','--python',$python,'--build-constraint',$buildConstraints,'--require-hashes','--out-dir',$wheelRoot,$wheelSource) $Clone 'PYTHON_WHEEL_BUILD_FAILED'
    }
    finally {
        if ($null -eq $oldEpoch) { Remove-Item Env:SOURCE_DATE_EPOCH -ErrorAction SilentlyContinue }
        else { $env:SOURCE_DATE_EPOCH = $oldEpoch }
    }
    $wheels = @([IO.Directory]::GetFiles($wheelRoot, '*.whl', [IO.SearchOption]::TopDirectoryOnly))
    if ($wheels.Count -ne 1) { throw 'PYTHON_WHEEL_OUTPUT_SET_INEXACT' }
    $wheel = $wheels[0]
    $wheelVenv = [IO.Path]::Combine($Clone, 'runtime', 'scratch', 'wp19', 'wheel-venv')
    Invoke-Checked $uv @('venv','--python',$python,$wheelVenv) $Clone 'PYTHON_WHEEL_TEST_ENV_FAILED'
    $wheelVenvPython = [IO.Path]::Combine($wheelVenv, 'Scripts', 'python.exe')
    Invoke-Checked $uv @('pip','install','--python',$wheelVenvPython,'--no-deps',$wheel) $Clone 'PYTHON_WHEEL_INSTALL_FAILED'
    Invoke-Checked $wheelVenvPython @('-I','-B','-c','import elba_world_runtime, elba_ehs, elba_control') $Clone 'PYTHON_WHEEL_IMPORT_FAILED'

    $candidateRoot = [IO.Path]::Combine($Clone, 'runtime', 'scratch', 'o')
    $buildOutput = @(& ([IO.Path]::Combine($Clone, 'packaging', 'windows', 'build_installer.ps1')) `
        -WorkspaceRoot $Clone -OutputRoot $candidateRoot -PythonExecutable $python `
        -PythonRuntimeExecutable $pythonRuntime `
        -DotnetExecutable $dotnet -DependencyStateRoot $dependencyState `
        -BuildStateRoot ([IO.Path]::Combine($Clone, 'runtime', 'scratch', 'i')))
    $buildExitCode = $LASTEXITCODE
    $build = Select-ExactStructuredResult $buildOutput @('candidate','evidence','release_acceptance') 'WP16_COMPONENT_BUILD_RESULT_INEXACT'
    if ($buildExitCode -ne 0 -or $build.release_acceptance -ne 'BLOCKED_EXTERNAL_SIGNING_IDENTITY_AND_TOOL_REQUIRED') {
        throw 'WP16_COMPONENT_BUILD_FAILED'
    }
    $securityOutput = @(& ([IO.Path]::Combine($Clone, 'packaging', 'windows', 'test_installer_security.ps1')) `
        -WorkspaceRoot $Clone -CandidateZip ([string]$build.candidate) `
        -ScratchRoot ([IO.Path]::Combine($Clone, 'runtime', 'scratch', 'q')))
    $securityExitCode = $LASTEXITCODE
    $security = Select-ExactStructuredResult $securityOutput @('status','case_count','candidate_sha256') 'WP16_INSTALLER_SECURITY_RESULT_INEXACT'
    if ($securityExitCode -ne 0 -or $security.status -ne 'PASS' -or $security.case_count -ne 22) {
        throw 'WP16_INSTALLER_SECURITY_FAILED'
    }
    $rehearsalOutput = @(& ([IO.Path]::Combine($Clone, 'packaging', 'windows', 'rehearse_installer.ps1')) `
        -WorkspaceRoot $Clone -CandidateZip ([string]$build.candidate) `
        -RehearsalRoot ([IO.Path]::Combine($Clone, 'runtime', 'scratch', 'r')))
    $rehearsalExitCode = $LASTEXITCODE
    $rehearsal = Select-ExactStructuredResult $rehearsalOutput @('status','candidate_sha256','evidence') 'WP16_REHEARSAL_RESULT_INEXACT'
    if ($rehearsalExitCode -ne 0 -or $rehearsal.status -ne 'REHEARSAL_FULL_COMPLETE') {
        throw 'WP16_ISOLATED_LIFECYCLE_FAILED'
    }

    $inputRoot = [IO.Path]::Combine($Clone, 'runtime', 'scratch', 'wp19-release-inputs', $SourceCommit)
    $cloneScratch = [IO.Path]::Combine($Clone, 'runtime', 'scratch')
    Assert-NoReparseChain $cloneScratch $inputRoot
    if ([IO.Directory]::Exists($inputRoot) -or [IO.File]::Exists($inputRoot)) { throw 'CLONE_SELECTED_INPUT_ROOT_MUST_BE_ABSENT' }
    [IO.Directory]::CreateDirectory($inputRoot) | Out-Null
    $candidateInput = [IO.Path]::Combine($inputRoot, 'control-center-candidate.zip')
    $buildInput = [IO.Path]::Combine($inputRoot, 'control-center-build.json')
    $rehearsalInput = [IO.Path]::Combine($inputRoot, 'control-center-install-rehearsal.json')
    $securityInput = [IO.Path]::Combine($inputRoot, 'installer-security-result.json')
    [IO.File]::Copy([string]$build.candidate, $candidateInput, $false)
    $normalizedBuild = Get-Content -LiteralPath ([string]$build.evidence) -Raw | ConvertFrom-Json
    $normalizedBuild.candidate_path = (Get-RelativePath $Clone $candidateInput).Replace('\','/')
    Write-JsonAtomic $buildInput $normalizedBuild
    [IO.File]::Copy([string]$rehearsal.evidence, $rehearsalInput, $false)
    Write-JsonAtomic $securityInput $security
    Invoke-Checked 'git' @('-c',"safe.directory=$Clone",'restore','--source',$SourceCommit,'--','evidence/builds/control-center-build.json','evidence/builds/control-center-install-rehearsal.json') $Clone 'EPHEMERAL_EVIDENCE_RESTORE_FAILED'
    $evidenceStatus = @(& git -c "safe.directory=$Clone" -C $Clone status --porcelain=v1 --untracked-files=no -- evidence)
    if ($evidenceStatus.Count -ne 0) { throw 'WP18_EVIDENCE_CHANGED_BY_COMPONENT_REHEARSAL' }

    $migrationRoot = [IO.Path]::Combine($Clone, 'runtime', 'scratch', 'm')
    Invoke-Checked $python @(
        'tools/rehearse_migration.py',
        '--plan','migrations/plans/europe1890-hws35-to-world-v3.json',
        '--output',$migrationRoot
    ) $Clone 'NONOFFICIAL_MIGRATION_REHEARSAL_FAILED'
    $migrationReceipt = [IO.Path]::Combine($migrationRoot, 'migration-rehearsal-receipt.json')
    $snapshotPath = [IO.Path]::Combine($Clone, 'runtime', 'scratch', 'wp19', 'snapshot.json')
    $migrationPackage = [IO.Path]::Combine($Clone, 'runtime', 'scratch', 'wp19', 'migration-package.zip')
    $rollbackPackage = [IO.Path]::Combine($Clone, 'runtime', 'scratch', 'wp19', 'rollback-package.zip')
    Invoke-Checked $python @(
        'tools/release_candidate.py','--snapshot','--source-commit',$SourceCommit,
        '--control-center-build-receipt',$buildInput,
        '--control-center-rehearsal-receipt',$rehearsalInput,
        '--installer-security-result',$securityInput,
        '--migration-dry-run-input',$migrationReceipt,
        '--migration-package',$migrationPackage,
        '--rollback-package',$rollbackPackage,
        '--python-wheel',$wheel,
        '--snapshot-output',$snapshotPath
    ) $Clone 'WP19_CLEAN_SNAPSHOT_FAILED'
    Invoke-Checked $python @('tools/verify_protected_paths.py','--verify',$protectedSnapshot) $Clone 'PROTECTED_ROOTS_CHANGED'

    $copied = Copy-RunArtifacts $Clone $RunRoot $build $security $buildInput $rehearsalInput $snapshotPath $migrationReceipt $wheel $rollbackPackage
    $snapshot = Get-Content -LiteralPath ([string]$copied.snapshot) -Raw | ConvertFrom-Json
    return [ordered]@{
        run_id = $RunId
        status = 'PASS'
        source_commit = $head
        source_tree = $tree
        git_clean_before_build = $true
        test_status = 'PASS'
        protected_before_after_equal = $true
        snapshot_sha256 = [string]$snapshot.snapshot_sha256
        snapshot_file_sha256 = (Get-FileHash -LiteralPath ([string]$copied.snapshot) -Algorithm SHA256).Hash.ToLowerInvariant()
        candidate_sha256 = [string]$copied.candidate_sha256
        wheel_sha256 = [string]$copied.wheel_sha256
        rollback_sha256 = [string]$copied.rollback_sha256
        copied_inputs = $copied
    }
}

$workspace = [IO.Path]::GetFullPath($WorkspaceRoot)
$scratch = [IO.Path]::Combine($workspace, 'runtime', 'scratch')
$hostTempRoot = [IO.Path]::GetFullPath([IO.Path]::GetTempPath())
if (Test-IsWithinOrEqual $workspace $hostTempRoot) { throw 'HOST_TEMP_ROOT_INSIDE_WORKSPACE' }
$verificationId = [Guid]::NewGuid().ToString('N').Substring(0, 8)
$work = Resolve-ScratchPath $workspace $WorkRoot 'WORK_ROOT_OUTSIDE_RUNTIME_SCRATCH'
$receiptPath = Resolve-ScratchPath $workspace $OutputReceipt 'OUTPUT_RECEIPT_OUTSIDE_RUNTIME_SCRATCH'
$workspaceBranch = (& git -c "safe.directory=$workspace" -C $workspace branch --show-current).Trim()
$workspaceHead = (& git -c "safe.directory=$workspace" -C $workspace rev-parse HEAD).Trim()
if ($LASTEXITCODE -ne 0 -or $workspaceBranch -ne $Branch -or $workspaceHead -ne $SourceCommit) {
    throw 'SOURCE_COMMIT_MUST_BE_CURRENT_IMPLEMENTATION_BRANCH_TIP'
}
$trackedSourceStatus = @(& git -c "safe.directory=$workspace" -C $workspace status --porcelain=v1 --untracked-files=no)
if ($LASTEXITCODE -ne 0 -or $trackedSourceStatus.Count -ne 0) {
    throw 'SOURCE_WORKTREE_TRACKED_CHANGES_PRESENT'
}
if ([IO.Directory]::Exists($work) -or [IO.File]::Exists($work)) { throw 'WORK_ROOT_MUST_BE_ABSENT' }
[IO.Directory]::CreateDirectory($work) | Out-Null
$python = if ($PythonExecutable) { [IO.Path]::GetFullPath($PythonExecutable) } else { (Get-Command python -CommandType Application -ErrorAction Stop | Select-Object -First 1).Source }
$dotnet = if ($DotnetExecutable) { [IO.Path]::GetFullPath($DotnetExecutable) } else { (Get-Command dotnet -CommandType Application -ErrorAction Stop | Select-Object -First 1).Source }
$uv = if ($UvExecutable) { [IO.Path]::GetFullPath($UvExecutable) } else { (Get-Command uv -CommandType Application -ErrorAction Stop | Select-Object -First 1).Source }
foreach ($executable in @($python,$dotnet,$uv)) { if (-not [IO.File]::Exists($executable)) { throw "TOOLCHAIN_EXECUTABLE_ABSENT: $executable" } }
if ([IO.Path]::GetFileName($dotnet) -ne 'dotnet.exe') { throw 'DOTNET_EXECUTABLE_NAME_INVALID' }
$pythonRuntime = (& $python -I -c 'import sys;print(sys._base_executable)').Trim()
if ($LASTEXITCODE -ne 0 -or -not [IO.File]::Exists($pythonRuntime)) { throw 'PYTHON_BASE_EXECUTABLE_BINDING_FAILED' }
$environmentNames = @(
    'PATH','TEMP','TMP','UV_CACHE_DIR','UV_PYTHON_INSTALL_DIR','UV_NO_PYTHON_DOWNLOADS','UV_LINK_MODE',
    'NUGET_PACKAGES','NUGET_HTTP_CACHE_PATH','NUGET_PLUGINS_CACHE_PATH','DOTNET_CLI_HOME',
    'DOTNET_SKIP_FIRST_TIME_EXPERIENCE','DOTNET_NOLOGO','DOTNET_CLI_TELEMETRY_OPTOUT',
    'PYTHONPATH','PYTHONHOME','PYTEST_ADDOPTS','PYTEST_PLUGINS','PYTEST_DISABLE_PLUGIN_AUTOLOAD','VIRTUAL_ENV',
    'UV_CONFIG_FILE','UV_INDEX','UV_DEFAULT_INDEX','UV_INDEX_URL','UV_EXTRA_INDEX_URL','UV_FIND_LINKS','UV_INSECURE_HOST','UV_OFFLINE',
    'PIP_CONFIG_FILE','PIP_INDEX_URL','PIP_EXTRA_INDEX_URL','PIP_FIND_LINKS','PIP_TRUSTED_HOST',
    'DOTNET_ROOT','DOTNET_ROOT_X64','MSBuildSDKsPath','MSBUILD_EXE_PATH','NUGET_CONFIG_FILE'
)
$ambientClearNames = @(
    'PYTHONPATH','PYTHONHOME','PYTEST_ADDOPTS','PYTEST_PLUGINS','PYTEST_DISABLE_PLUGIN_AUTOLOAD','VIRTUAL_ENV',
    'UV_CONFIG_FILE','UV_INDEX','UV_DEFAULT_INDEX','UV_INDEX_URL','UV_EXTRA_INDEX_URL','UV_FIND_LINKS','UV_INSECURE_HOST','UV_OFFLINE',
    'PIP_CONFIG_FILE','PIP_INDEX_URL','PIP_EXTRA_INDEX_URL','PIP_FIND_LINKS','PIP_TRUSTED_HOST',
    'DOTNET_ROOT','DOTNET_ROOT_X64','MSBuildSDKsPath','MSBUILD_EXE_PATH','NUGET_CONFIG_FILE'
)
$priorEnvironment = @{}
foreach ($name in $environmentNames) {
    $priorEnvironment[$name] = [Environment]::GetEnvironmentVariable($name, [EnvironmentVariableTarget]::Process)
}
try {
$env:PATH = ([IO.Path]::GetDirectoryName($dotnet)) + [IO.Path]::PathSeparator + $env:PATH
$resolvedDotnet = (Get-Command dotnet -CommandType Application -ErrorAction Stop | Select-Object -First 1).Source
if (-not ([IO.Path]::GetFullPath($resolvedDotnet)).Equals($dotnet, [StringComparison]::OrdinalIgnoreCase)) { throw 'DOTNET_PATH_BINDING_FAILED' }
$uvVersion = (& $uv --version).Trim()
if ($LASTEXITCODE -ne 0 -or -not $uvVersion) { throw 'UV_VERSION_PROBE_FAILED' }

$tagType = (& git -c "safe.directory=$workspace" -C $workspace cat-file -t $Wp18Tag).Trim()
$wp18TagObject = (& git -c "safe.directory=$workspace" -C $workspace rev-parse $Wp18Tag).Trim()
$wp18Commit = (& git -c "safe.directory=$workspace" -C $workspace rev-parse "$Wp18Tag^{commit}").Trim()
$wp18Subject = (& git -c "safe.directory=$workspace" -C $workspace show -s --format=%s $wp18Commit).Trim()
$sourceTree = (& git -c "safe.directory=$workspace" -C $workspace rev-parse "$SourceCommit^{tree}").Trim()
if ($tagType -ne 'tag' -or $wp18TagObject -ne $ExpectedWp18TagObject -or $wp18Commit -ne $ExpectedWp18Commit -or $wp18Subject -ne $Wp18Subject) { throw 'WP18_ANNOTATED_PREDECESSOR_INVALID' }
& git -c "safe.directory=$workspace" -C $workspace merge-base --is-ancestor $wp18Commit $SourceCommit
if ($LASTEXITCODE -ne 0) { throw 'WP18_NOT_ANCESTOR_OF_RELEASE_SOURCE' }

# Keep clone prefixes short enough for generated MSBuild paths on Windows.
$checkout = [IO.Path]::Combine($work, 'c')
if (Test-IsWithin $checkout $receiptPath) { throw 'OUTPUT_RECEIPT_INSIDE_DISPOSABLE_CHECKOUT' }
$stateRoot = [IO.Path]::Combine($work, 's')
$runResultProperties = @(
    'run_id','status','source_commit','source_tree','git_clean_before_build','test_status',
    'protected_before_after_equal','snapshot_sha256','snapshot_file_sha256','candidate_sha256',
    'wheel_sha256','rollback_sha256','copied_inputs'
)
$runAValues = @(Invoke-CleanRun $checkout 'clean-clone-a' ([IO.Path]::Combine($work, 'run-a')) $stateRoot)
$runA = Select-ExactStructuredResult $runAValues $runResultProperties 'CLEAN_RUN_A_RESULT_INEXACT' -ExactProperties
Assert-NoReparseChain $work $checkout
if (-not [IO.Directory]::Exists([IO.Path]::Combine($checkout, '.git'))) { throw 'FIRST_CHECKOUT_RETAIN_SUBJECT_INVALID' }
$retainedA = [IO.Path]::Combine($work, 'a')
if ([IO.Directory]::Exists($retainedA) -or [IO.File]::Exists($retainedA)) { throw 'RETAINED_CHECKOUT_DESTINATION_EXISTS' }
Assert-NoReparseChain $work $retainedA
[IO.Directory]::Move($checkout, $retainedA)
if ([IO.Directory]::Exists($checkout) -or -not [IO.Directory]::Exists($retainedA)) { throw 'FIRST_CHECKOUT_RETAIN_FAILED' }
$retainedStateA = [IO.Path]::Combine($work, 'sa')
if (-not [IO.Directory]::Exists($stateRoot)) { throw 'FIRST_CANONICAL_STATE_ROOT_ABSENT' }
if ([IO.Directory]::Exists($retainedStateA) -or [IO.File]::Exists($retainedStateA)) { throw 'RETAINED_STATE_DESTINATION_EXISTS' }
Assert-NoReparseChain $work $stateRoot
Assert-NoReparseChain $work $retainedStateA
[IO.Directory]::Move($stateRoot, $retainedStateA)
if ([IO.Directory]::Exists($stateRoot) -or -not [IO.Directory]::Exists($retainedStateA)) { throw 'FIRST_CANONICAL_STATE_RETAIN_FAILED' }
$runBValues = @(Invoke-CleanRun $checkout 'clean-clone-b' ([IO.Path]::Combine($work, 'run-b')) $stateRoot)
$runB = Select-ExactStructuredResult $runBValues $runResultProperties 'CLEAN_RUN_B_RESULT_INEXACT' -ExactProperties

$equalSnapshot = $runA.snapshot_sha256 -eq $runB.snapshot_sha256
$equalSnapshotFile = $runA.snapshot_file_sha256 -eq $runB.snapshot_file_sha256
$equalCandidate = $runA.candidate_sha256 -eq $runB.candidate_sha256
$equalWheel = $runA.wheel_sha256 -eq $runB.wheel_sha256
$equalRollback = $runA.rollback_sha256 -eq $runB.rollback_sha256
if (-not $equalSnapshot -or -not $equalSnapshotFile -or -not $equalCandidate -or -not $equalWheel -or -not $equalRollback) { throw 'TWO_CLEAN_CHECKOUTS_NOT_REPRODUCIBLE' }

$selected = [IO.Path]::Combine($workspace, 'runtime', 'scratch', 'wp19-release-inputs', $SourceCommit)
Assert-NoReparseChain $scratch $selected
if ([IO.Directory]::Exists($selected) -or [IO.File]::Exists($selected)) { throw 'SELECTED_RELEASE_INPUT_ROOT_MUST_BE_ABSENT' }
[IO.Directory]::CreateDirectory($selected) | Out-Null
[IO.File]::Copy([string]$runB.copied_inputs.candidate_path, [IO.Path]::Combine($selected, 'control-center-candidate.zip'), $false)
[IO.File]::Copy([string]$runB.copied_inputs.build_receipt, [IO.Path]::Combine($selected, 'control-center-build.json'), $false)
[IO.File]::Copy([string]$runB.copied_inputs.rehearsal_receipt, [IO.Path]::Combine($selected, 'control-center-install-rehearsal.json'), $false)
[IO.File]::Copy([string]$runB.copied_inputs.security_receipt, [IO.Path]::Combine($selected, 'installer-security-result.json'), $false)
[IO.File]::Copy([IO.Path]::Combine($work, 'run-b', 'migration-rehearsal-receipt.json'), [IO.Path]::Combine($selected, 'migration-rehearsal-receipt.json'), $false)
[IO.File]::Copy([string]$runB.copied_inputs.wheel_path, [IO.Path]::Combine($selected, [IO.Path]::GetFileName([string]$runB.copied_inputs.wheel_path)), $false)
[IO.File]::Copy([string]$runB.copied_inputs.snapshot, [IO.Path]::Combine($selected, 'clean-checkout-snapshot.json'), $false)

$receiptRuns = @($runA,$runB | ForEach-Object {
    [ordered]@{
        run_id = $_.run_id
        status = $_.status
        source_commit = $_.source_commit
        source_tree = $_.source_tree
        git_clean_before_build = $_.git_clean_before_build
        test_status = $_.test_status
        protected_before_after_equal = $_.protected_before_after_equal
        snapshot_sha256 = $_.snapshot_sha256
        snapshot_file_sha256 = $_.snapshot_file_sha256
        candidate_sha256 = $_.candidate_sha256
        wheel_sha256 = $_.wheel_sha256
        rollback_sha256 = $_.rollback_sha256
    }
})
if ($receiptRuns.Count -ne 2 -or $receiptRuns[0].run_id -ne 'clean-clone-a' -or
    $receiptRuns[1].run_id -ne 'clean-clone-b') { throw 'CLEAN_RECEIPT_RUN_SET_INEXACT' }

$receipt = [ordered]@{
    schema = 'ELBA-V3-WP19-CLEAN-BUILD-INPUT-2'
    status = 'PASS_TWO_CLEAN_CHECKOUT_BUILD_PRODUCTS_REPRODUCED'
    source_commit = $SourceCommit
    source_tree = $sourceTree
    wp18_predecessor_tag = $Wp18Tag
    wp18_predecessor_commit = $wp18Commit
    runs = $receiptRuns
    snapshot_reproduction_equal = $equalSnapshot -and $equalSnapshotFile
    candidate_reproduction_equal = $equalCandidate
    wheel_reproduction_equal = $equalWheel
    rollback_reproduction_equal = $equalRollback
    protected_roots_unchanged = $true
    all_tests_passed = $true
    rehydration_toolchain = [ordered]@{
        python_executable_sha256 = (Get-FileHash -LiteralPath $python -Algorithm SHA256).Hash.ToLowerInvariant()
        dotnet_executable_sha256 = (Get-FileHash -LiteralPath $dotnet -Algorithm SHA256).Hash.ToLowerInvariant()
        uv_executable_sha256 = (Get-FileHash -LiteralPath $uv -Algorithm SHA256).Hash.ToLowerInvariant()
        uv_version = $uvVersion
    }
    selected_release_inputs = [ordered]@{
        candidate = (Get-RelativePath $workspace ([IO.Path]::Combine($selected, 'control-center-candidate.zip')).Replace('\','/'))
        control_center_build_receipt = (Get-RelativePath $workspace ([IO.Path]::Combine($selected, 'control-center-build.json')).Replace('\','/'))
        control_center_rehearsal_receipt = (Get-RelativePath $workspace ([IO.Path]::Combine($selected, 'control-center-install-rehearsal.json')).Replace('\','/'))
        installer_security_result = (Get-RelativePath $workspace ([IO.Path]::Combine($selected, 'installer-security-result.json')).Replace('\','/'))
        migration_dry_run_input = (Get-RelativePath $workspace ([IO.Path]::Combine($selected, 'migration-rehearsal-receipt.json')).Replace('\','/'))
        python_wheel = (Get-RelativePath $workspace ([IO.Path]::Combine($selected, [IO.Path]::GetFileName([string]$runB.copied_inputs.wheel_path))).Replace('\','/'))
        clean_checkout_snapshot = (Get-RelativePath $workspace ([IO.Path]::Combine($selected, 'clean-checkout-snapshot.json')).Replace('\','/'))
    }
    official = $false
    production_installation = $false
    authority_effect = 'NONE'
}
$receiptRelative = (Get-RelativePath $workspace $receiptPath).Replace('\','/')
$releaseResultProperties = @(
    'status','artifact_count','artifact_manifest','artifact_root_sha256','release_manifest_sha256',
    'sbom_sha256','evidence_index_sha256','evidence_index_content_root_sha256','release_content_root_sha256'
)
$releaseAValues = @(Invoke-FullReleaseEvidence $retainedA $runA $receipt $receiptRelative 'a')
$releaseA = Select-ExactStructuredResult $releaseAValues $releaseResultProperties 'FULL_RELEASE_A_RESULT_INEXACT' -ExactProperties
$releaseBValues = @(Invoke-FullReleaseEvidence $checkout $runB $receipt $receiptRelative 'b')
$releaseB = Select-ExactStructuredResult $releaseBValues $releaseResultProperties 'FULL_RELEASE_B_RESULT_INEXACT' -ExactProperties
$releaseFields = @(
    'artifact_count','artifact_root_sha256','release_manifest_sha256','sbom_sha256',
    'evidence_index_sha256','evidence_index_content_root_sha256','release_content_root_sha256'
)
foreach ($field in $releaseFields) {
    if ($releaseA.$field -ne $releaseB.$field) { throw "TWO_CLEAN_CHECKOUT_RELEASE_EVIDENCE_DIVERGED: $field" }
}
if (($releaseA.artifact_manifest | ConvertTo-Json -Depth 20 -Compress) -cne
    ($releaseB.artifact_manifest | ConvertTo-Json -Depth 20 -Compress)) {
    throw 'TWO_CLEAN_CHECKOUT_RELEASE_DOCUMENT_BYTES_DIVERGED'
}
$cleanInputArtifact = [ordered]@{
    path = $receiptRelative
    size = ([IO.FileInfo]::new([IO.Path]::Combine($retainedA, $receiptRelative.Replace('/', [IO.Path]::DirectorySeparatorChar)))).Length
    sha256 = (Get-FileHash -LiteralPath ([IO.Path]::Combine($retainedA, $receiptRelative.Replace('/', [IO.Path]::DirectorySeparatorChar))) -Algorithm SHA256).Hash.ToLowerInvariant()
}
if ([IO.File]::Exists($receiptPath)) { throw 'OUTPUT_RECEIPT_ALREADY_EXISTS' }
[IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($receiptPath)) | Out-Null
Write-JsonAtomic $receiptPath $receipt
$cloneCleanReceipt = [IO.Path]::Combine($retainedA, $receiptRelative.Replace('/', [IO.Path]::DirectorySeparatorChar))
Assert-SameFile $cloneCleanReceipt $receiptPath 'PARENT_CLEAN_RECEIPT_DIVERGED'

$releaseReproduction = [ordered]@{
    schema = 'ELBA-V3-WP19-FULL-RELEASE-REPRODUCIBILITY-1'
    status = 'PASS_TWO_CLEAN_CHECKOUT_FULL_RELEASE_EVIDENCE_REPRODUCED'
    source_commit = $SourceCommit
    source_tree = $sourceTree
    clean_build_input = $cleanInputArtifact
    runs = @(
        [ordered]@{ run_id = 'clean-clone-a'; release_identity = $releaseA },
        [ordered]@{ run_id = 'clean-clone-b'; release_identity = $releaseB }
    )
    exact_release_document_set_equal = $true
    release_manifest_equal = $true
    sbom_equal = $true
    evidence_index_equal = $true
    release_content_root_equal = $true
    official = $false
    authority_effect = 'NONE'
}
$reproductionPath = [IO.Path]::Combine($work, 'release-reproduction-result.json')
if ([IO.File]::Exists($reproductionPath)) { throw 'RELEASE_REPRODUCTION_RESULT_ALREADY_EXISTS' }
Write-JsonAtomic $reproductionPath $releaseReproduction
$reproductionRelative = (Get-RelativePath $workspace $reproductionPath).Replace('\','/')
foreach ($clone in @($retainedA,$checkout)) {
    $cloneReproduction = [IO.Path]::Combine($clone, $reproductionRelative.Replace('/', [IO.Path]::DirectorySeparatorChar))
    if ([IO.File]::Exists($cloneReproduction) -or [IO.Directory]::Exists($cloneReproduction)) { throw 'CLONE_RELEASE_REPRODUCTION_RESULT_ALREADY_EXISTS' }
    [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($cloneReproduction)) | Out-Null
    [IO.File]::Copy($reproductionPath, $cloneReproduction, $false)
    Invoke-Checked $python @('tools/verify_release_candidate.py','--release-reproduction-input',$cloneReproduction) $clone 'WP19_FULL_RELEASE_REPRODUCTION_ADMISSION_FAILED' | Out-Host
}
[ordered]@{
    status = 'PASS_TWO_CLEAN_CHECKOUTS_AND_FULL_RELEASE_EVIDENCE_REPRODUCED'
    clean_build_input = $receipt
    release_reproduction = $releaseReproduction
    release_reproduction_result = (Get-RelativePath $workspace $reproductionPath).Replace('\','/')
} | ConvertTo-Json -Depth 100
}
finally {
    foreach ($name in $environmentNames) {
        [Environment]::SetEnvironmentVariable(
            $name,
            $priorEnvironment[$name],
            [EnvironmentVariableTarget]::Process
        )
    }
}
