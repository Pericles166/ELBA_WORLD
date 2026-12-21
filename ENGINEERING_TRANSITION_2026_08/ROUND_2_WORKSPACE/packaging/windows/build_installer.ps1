[CmdletBinding()]
param(
    [string]$WorkspaceRoot,
    [string]$OutputRoot = 'runtime\scratch\install-rehearsal\candidate',
    [ValidatePattern('^[0-9]+\.[0-9]+\.[0-9]+$')][string]$Version = '3.0.0',
    [ValidateSet('Release')][string]$Configuration = 'Release',
    [string]$PythonExecutable,
    [string]$ExpectedPythonExecutableSha256,
    [string]$PythonRuntimeExecutable,
    [string]$ExpectedPythonRuntimeExecutableSha256,
    [string]$DotnetExecutable,
    [string]$ExpectedDotnetExecutableSha256,
    [string]$DependencyStateRoot,
    [string]$BuildStateRoot,
    [string]$ExpectedDependencyStateSha256,
    [string]$SignToolPath,
    [string]$SignToolSha256,
    [string]$CertificateThumbprint,
    [string]$SigningAuthorityPath,
    [string]$SigningAuthoritySha256,
    [string]$CommandBrokerExecutable,
    [string]$CommandBrokerExecutableSha256,
    [ValidateSet('ELBA_COMMAND_DRAFT_BROKER/1')][string]$CommandBrokerProtocol = 'ELBA_COMMAND_DRAFT_BROKER/1',
    [string]$PredecessorCommit = 'acbc07e266adbb62281e6748fe21aa84b0451c0c',
    [string]$PredecessorTag = 'round2/wp15-control-plane-integration-hardened',
    [string]$Wp15OriginCommit = '0e76b39ad6f93a1f51bd203f3d79816c02898247',
    [string]$Wp15OriginTag = 'round2/wp15-control-plane-complete'
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

$ApplicationDllName = 'ElbaWorld.ControlCenter.V3.dll'
$ApplicationExeName = 'ElbaWorld.ControlCenter.V3.exe'
$CandidateManifestName = 'ELBA_WORLD_V3_CONTROL_CENTER_CANDIDATE_MANIFEST.json'
$SourceManifestSelectionPolicy = 'EXACT_GIT_COMMIT_EXPLICIT_ALLOWLIST_V1'

function ConvertTo-Sha256Hex([byte[]]$Bytes) {
    $algorithm = [Security.Cryptography.SHA256]::Create()
    try { return -join ($algorithm.ComputeHash($Bytes) | ForEach-Object { $_.ToString('x2') }) } finally { $algorithm.Dispose() }
}
function ConvertFrom-Hex([string]$Value) {
    if (($Value.Length % 2) -ne 0) { throw 'INVALID_HEX' }
    [byte[]]$bytes = New-Object byte[] ($Value.Length / 2)
    for ($index = 0; $index -lt $bytes.Length; $index++) { $bytes[$index] = [Convert]::ToByte($Value.Substring($index * 2, 2), 16) }
    return $bytes
}
function Write-UInt32BigEndian([IO.Stream]$Stream, [uint32]$Value) {
    [byte[]]$bytes = [BitConverter]::GetBytes($Value)
    if ([BitConverter]::IsLittleEndian) { [Array]::Reverse($bytes) }
    $Stream.Write($bytes, 0, $bytes.Length)
}
function Write-UInt64BigEndian([IO.Stream]$Stream, [uint64]$Value) {
    [byte[]]$bytes = [BitConverter]::GetBytes($Value)
    if ([BitConverter]::IsLittleEndian) { [Array]::Reverse($bytes) }
    $Stream.Write($bytes, 0, $bytes.Length)
}
function Resolve-WorkspacePath([string]$Root, [string]$Value) {
    if ([IO.Path]::IsPathRooted($Value)) { return [IO.Path]::GetFullPath($Value) }
    return [IO.Path]::GetFullPath([IO.Path]::Combine($Root, $Value))
}
function Test-IsWithin([string]$Root, [string]$Candidate) {
    $rootFull = [IO.Path]::GetFullPath($Root).TrimEnd('\','/')
    $candidateFull = [IO.Path]::GetFullPath($Candidate).TrimEnd('\','/')
    return $candidateFull.Equals($rootFull, [StringComparison]::OrdinalIgnoreCase) -or
        $candidateFull.StartsWith($rootFull + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)
}
function Assert-SafeBoundaryPath([string]$Root, [string]$Candidate, [string]$Reason, [switch]$Strict) {
    $rootFull = [IO.Path]::GetFullPath($Root).TrimEnd('\','/')
    $candidateFull = [IO.Path]::GetFullPath($Candidate).TrimEnd('\','/')
    if (-not (Test-IsWithin $rootFull $candidateFull) -or ($Strict -and $candidateFull.Equals($rootFull, [StringComparison]::OrdinalIgnoreCase))) {
        throw $Reason
    }
    $cursor = if ([IO.File]::Exists($candidateFull) -or [IO.Directory]::Exists($candidateFull)) { $candidateFull } else { [IO.Path]::GetDirectoryName($candidateFull) }
    while ($cursor -and (Test-IsWithin $rootFull $cursor)) {
        if (([IO.File]::Exists($cursor) -or [IO.Directory]::Exists($cursor)) -and
            (([IO.File]::GetAttributes($cursor) -band [IO.FileAttributes]::ReparsePoint) -ne 0)) {
            throw "${Reason}_REPARSE_POINT"
        }
        if ($cursor.Equals($rootFull, [StringComparison]::OrdinalIgnoreCase)) { break }
        $cursor = [IO.Path]::GetDirectoryName($cursor)
    }
    return $candidateFull
}
function Assert-CleanDirectory([string]$Path, [string]$Reason) {
    if ([IO.Directory]::Exists($Path)) {
        if (@(Get-ChildItem -LiteralPath $Path -Force).Count -ne 0) { throw $Reason }
    }
    else { [IO.Directory]::CreateDirectory($Path) | Out-Null }
    if (([IO.File]::GetAttributes($Path) -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw "${Reason}_REPARSE_POINT" }
}
function New-SafeDirectory([string]$Root, [string]$Path, [string]$Reason) {
    Assert-SafeBoundaryPath $Root $Path $Reason | Out-Null
    [IO.Directory]::CreateDirectory($Path) | Out-Null
    Assert-SafeBoundaryPath $Root $Path "${Reason}_POST_CREATE" | Out-Null
    if (([IO.File]::GetAttributes($Path) -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw "${Reason}_POST_CREATE_REPARSE_POINT" }
}
function Assert-ExactPropertyOrder([object]$Value, [string[]]$Expected, [string]$Reason) {
    if ($null -eq $Value) { throw $Reason }
    [string[]]$actual = @($Value.PSObject.Properties.Name)
    if ($actual.Count -ne $Expected.Count) { throw $Reason }
    for ($index = 0; $index -lt $Expected.Count; $index++) {
        if (-not $actual[$index].Equals($Expected[$index], [StringComparison]::Ordinal)) { throw $Reason }
    }
}
function Assert-ExactPropertySet([object]$Value, [string[]]$Expected, [string]$Reason) {
    if ($null -eq $Value) { throw $Reason }
    [string[]]$actual = @($Value.PSObject.Properties.Name)
    [Array]::Sort($actual, [StringComparer]::Ordinal)
    [string[]]$orderedExpected = @($Expected)
    [Array]::Sort($orderedExpected, [StringComparer]::Ordinal)
    if ($actual.Count -ne $orderedExpected.Count) { throw $Reason }
    for ($index = 0; $index -lt $orderedExpected.Count; $index++) {
        if (-not $actual[$index].Equals($orderedExpected[$index], [StringComparison]::Ordinal)) { throw $Reason }
    }
}
function Get-RelativePath([string]$Root, [string]$Path) {
    return $Path.Substring($Root.TrimEnd('\','/').Length).TrimStart('\','/').Replace('\','/')
}
function Get-OrdinalFilePaths([string]$Root) {
    [string[]]$paths = @(Get-NoFollowFilePaths $Root)
    [Array]::Sort($paths, [StringComparer]::Ordinal)
    return $paths
}
function Test-ExcludedSourcePath([string]$Relative) {
    $segments = $Relative.Replace('\','/').Split('/')
    return @($segments | Where-Object { $_ -in @('bin','obj','__pycache__','.pytest_cache','.git','site-packages','test','tests') }).Count -ne 0 -or
        [IO.Path]::GetExtension($Relative) -in @('.pyc','.pdb','.ilk','.exp','.lib')
}
function Test-InSourceManifestAllowlist([string]$Relative) {
    $normalized = $Relative.Replace('\','/')
    if (@('Directory.Build.props','Directory.Packages.props','global.json','pyproject.toml','uv.lock') |
        Where-Object { [StringComparer]::Ordinal.Equals($_, $normalized) }) { return $true }
    foreach ($rule in @(
        [ordered]@{ prefix='src/dotnet/ElbaWorld.ControlCenter/src/ElbaWorld.ControlCenter/'; extensions=@('.cs','.xaml','.resx','.csproj','.json','.manifest') },
        [ordered]@{ prefix='src/python/elba_control/'; extensions=@('.py') },
        [ordered]@{ prefix='src/python/elba_ehs/'; extensions=@('.py') },
        [ordered]@{ prefix='src/python/elba_world_runtime/'; extensions=@('.py','.json') },
        [ordered]@{ prefix='contracts/v3/'; extensions=@('.json') },
        [ordered]@{ prefix='packaging/windows/'; extensions=@('.ps1','.md','.wxs','.wixproj','.json') }
    )) {
        if ($normalized.StartsWith($rule.prefix, [StringComparison]::Ordinal) -and
            -not (Test-ExcludedSourcePath $normalized) -and
            [IO.Path]::GetExtension($normalized).ToLowerInvariant() -in $rule.extensions) { return $true }
    }
    return $false
}
function Get-AllowlistedFilePaths([string]$Root, [string[]]$Extensions, [switch]$RequireGitTracked) {
    $rootFull = [IO.Path]::GetFullPath($Root).TrimEnd('\','/')
    [string[]]$paths = @(Get-NoFollowFilePaths $rootFull | Where-Object {
        $relative = Get-RelativePath $rootFull $_
        -not (Test-ExcludedSourcePath $relative) -and ($Extensions.Count -eq 0 -or [IO.Path]::GetExtension($_).ToLowerInvariant() -in $Extensions)
    })
    [Array]::Sort($paths, [StringComparer]::Ordinal)
    foreach ($path in $paths) {
        Assert-SafeBoundaryPath $rootFull $path 'SOURCE_PATH_BOUNDARY_INVALID' -Strict | Out-Null
        if ($RequireGitTracked) {
            $workspaceRelative = Get-RelativePath $script:WorkspaceForTrackedSourceValidation $path
            if (-not $script:TrackedWorkspaceFiles.Contains($workspaceRelative)) { throw "UNTRACKED_SOURCE_INGRESS_PROHIBITED: $workspaceRelative" }
        }
    }
    return $paths
}
function Get-NoFollowFilePaths([string]$Root) {
    $rootFull = [IO.Path]::GetFullPath($Root).TrimEnd('\','/')
    if (-not [IO.Directory]::Exists($rootFull)) { throw "ENUMERATION_ROOT_MISSING: $rootFull" }
    if (([IO.File]::GetAttributes($rootFull) -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'ENUMERATION_ROOT_REPARSE_POINT' }
    $pending = [Collections.Generic.Stack[string]]::new()
    $files = [Collections.Generic.List[string]]::new()
    $pending.Push($rootFull)
    while ($pending.Count -gt 0) {
        $directory = $pending.Pop()
        Assert-SafeBoundaryPath $rootFull $directory 'ENUMERATION_BOUNDARY_INVALID' | Out-Null
        foreach ($item in ([IO.DirectoryInfo]::new($directory).EnumerateFileSystemInfos())) {
            if (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'ENUMERATION_REPARSE_POINT' }
            if ($item -is [IO.DirectoryInfo]) { $pending.Push($item.FullName) }
            elseif ($item -is [IO.FileInfo]) { $files.Add($item.FullName) }
        }
    }
    return $files.ToArray()
}
function Copy-ContentTree([string]$Source, [string]$Destination, [string[]]$Extensions, [switch]$RequireGitTracked) {
    $sourceRoot = [IO.Path]::GetFullPath($Source).TrimEnd('\','/')
    foreach ($path in (Get-AllowlistedFilePaths $sourceRoot $Extensions -RequireGitTracked:$RequireGitTracked)) {
        $relative = Get-RelativePath $sourceRoot $path
        $target = [IO.Path]::Combine($Destination, $relative.Replace('/', [IO.Path]::DirectorySeparatorChar))
        Assert-SafeBoundaryPath $Destination $target 'PAYLOAD_COPY_BOUNDARY_INVALID' -Strict | Out-Null
        New-SafeDirectory $Destination ([IO.Path]::GetDirectoryName($target)) 'PAYLOAD_COPY_DIRECTORY_INVALID'
        Assert-SafeBoundaryPath $Destination $target 'PAYLOAD_COPY_BOUNDARY_CHANGED' -Strict | Out-Null
        [IO.File]::Copy($path, $target, $false)
    }
}
function Copy-SafeFile([string]$SourceRoot, [string]$Source, [string]$DestinationRoot, [string]$Destination) {
    Assert-SafeBoundaryPath $SourceRoot $Source 'RUNTIME_SOURCE_BOUNDARY_INVALID' -Strict | Out-Null
    Assert-SafeBoundaryPath $DestinationRoot $Destination 'RUNTIME_DESTINATION_BOUNDARY_INVALID' -Strict | Out-Null
    if (-not [IO.File]::Exists($Source)) { throw "RUNTIME_SOURCE_FILE_MISSING: $Source" }
    New-SafeDirectory $DestinationRoot ([IO.Path]::GetDirectoryName($Destination)) 'RUNTIME_DESTINATION_DIRECTORY_INVALID'
    Assert-SafeBoundaryPath $DestinationRoot $Destination 'RUNTIME_DESTINATION_BOUNDARY_CHANGED' -Strict | Out-Null
    [IO.File]::Copy($Source, $Destination, $false)
}
function Get-FileIdentity([string]$Path, [string]$Relative) {
    $signature = if ([IO.Path]::GetExtension($Path).ToLowerInvariant() -in @('.exe','.dll','.pyd')) { Get-AuthenticodeSignature -LiteralPath $Path } else { $null }
    return [ordered]@{
        path = $Relative.Replace('\','/')
        size = ([IO.FileInfo]::new($Path)).Length
        sha256 = (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
        authenticode_status = if ($signature) { [string]$signature.Status } else { 'NOT_APPLICABLE' }
        signer_thumbprint = if ($signature -and $signature.SignerCertificate) { $signature.SignerCertificate.Thumbprint } else { $null }
    }
}
function Copy-AppLocalDotnet([string]$Dotnet, [string]$DestinationRoot) {
    $dotnetFull = [IO.Path]::GetFullPath($Dotnet)
    $sourceRoot = [IO.Path]::GetDirectoryName($dotnetFull)
    $desktopRoot = [IO.Path]::Combine($sourceRoot, 'shared', 'Microsoft.WindowsDesktop.App')
    $coreRoot = [IO.Path]::Combine($sourceRoot, 'shared', 'Microsoft.NETCore.App')
    if (-not [IO.Directory]::Exists($desktopRoot) -or -not [IO.Directory]::Exists($coreRoot)) { throw 'APP_LOCAL_DOTNET_SHARED_RUNTIME_UNAVAILABLE' }
    $desktopVersions = @(Get-ChildItem -LiteralPath $desktopRoot -Directory | Where-Object { $_.Name -match '^10\.0\.[0-9]+$' } | Sort-Object { [version]$_.Name } -Descending)
    $runtimeVersion = $null
    foreach ($candidate in $desktopVersions) {
        if ([IO.Directory]::Exists([IO.Path]::Combine($coreRoot, $candidate.Name)) -and
            [IO.Directory]::Exists([IO.Path]::Combine($sourceRoot, 'host', 'fxr', $candidate.Name))) {
            $runtimeVersion = $candidate.Name
            break
        }
    }
    if (-not $runtimeVersion) { throw 'APP_LOCAL_DOTNET_MATCHED_RUNTIME_UNAVAILABLE' }
    $files = [Collections.Generic.List[object]]::new()
    foreach ($relative in @('dotnet.exe','LICENSE.txt','ThirdPartyNotices.txt')) {
        $sourcePath = [IO.Path]::Combine($sourceRoot, $relative)
        $destinationPath = [IO.Path]::Combine($DestinationRoot, $relative)
        Copy-SafeFile $sourceRoot $sourcePath $DestinationRoot $destinationPath
        $files.Add((Get-FileIdentity $destinationPath $relative))
    }
    foreach ($relativeRoot in @("host/fxr/$runtimeVersion", "shared/Microsoft.NETCore.App/$runtimeVersion", "shared/Microsoft.WindowsDesktop.App/$runtimeVersion")) {
        $sourceDirectory = [IO.Path]::Combine($sourceRoot, $relativeRoot.Replace('/', [IO.Path]::DirectorySeparatorChar))
        foreach ($sourcePath in (Get-AllowlistedFilePaths $sourceDirectory @('.dll','.json','.exe','.txt','.dat'))) {
            $relative = Get-RelativePath $sourceRoot $sourcePath
            $destinationPath = [IO.Path]::Combine($DestinationRoot, $relative.Replace('/', [IO.Path]::DirectorySeparatorChar))
            Copy-SafeFile $sourceRoot $sourcePath $DestinationRoot $destinationPath
            $files.Add((Get-FileIdentity $destinationPath $relative))
        }
    }
    return [ordered]@{
        runtime_version = $runtimeVersion
        bundle_kind = 'APP_LOCAL_FRAMEWORK_BUNDLE'
        source_dotnet_sha256 = (Get-FileHash -LiteralPath $dotnetFull -Algorithm SHA256).Hash.ToLowerInvariant()
        files = $files.ToArray()
    }
}
function Copy-AppLocalPython([string]$Python, [string]$DestinationRoot) {
    $pythonFull = [IO.Path]::GetFullPath($Python)
    $sourceRoot = [IO.Path]::GetDirectoryName($pythonFull)
    $versionText = (& $pythonFull -c 'import sys;print(sys.version_info.major*100+sys.version_info.minor)').Trim()
    if ($LASTEXITCODE -ne 0 -or $versionText -notmatch '^3[0-9]{2}$') { throw 'PYTHON_RUNTIME_IDENTITY_INVALID' }
    $files = [Collections.Generic.List[object]]::new()
    foreach ($relative in @('python.exe','python3.dll',"python$versionText.dll",'vcruntime140.dll','vcruntime140_1.dll','LICENSE.txt')) {
        $sourcePath = [IO.Path]::Combine($sourceRoot, $relative)
        $destinationPath = [IO.Path]::Combine($DestinationRoot, $relative)
        Copy-SafeFile $sourceRoot $sourcePath $DestinationRoot $destinationPath
        $files.Add((Get-FileIdentity $destinationPath $relative))
    }
    $libSource = [IO.Path]::Combine($sourceRoot, 'Lib')
    foreach ($sourcePath in (Get-AllowlistedFilePaths $libSource @('.py','.txt','.cfg','.pem','.json','.dat'))) {
        $relative = "Lib/$(Get-RelativePath $libSource $sourcePath)"
        $destinationPath = [IO.Path]::Combine($DestinationRoot, $relative.Replace('/', [IO.Path]::DirectorySeparatorChar))
        Copy-SafeFile $sourceRoot $sourcePath $DestinationRoot $destinationPath
        $files.Add((Get-FileIdentity $destinationPath $relative))
    }
    $dllSource = [IO.Path]::Combine($sourceRoot, 'DLLs')
    foreach ($sourcePath in (Get-AllowlistedFilePaths $dllSource @('.pyd','.dll'))) {
        $name = [IO.Path]::GetFileNameWithoutExtension($sourcePath)
        if ($name.EndsWith('_d', [StringComparison]::OrdinalIgnoreCase) -or $name.StartsWith('_test', [StringComparison]::OrdinalIgnoreCase) -or
            $name -in @('_tkinter','tcl86t','tk86t')) { continue }
        $relative = "DLLs/$(Get-RelativePath $dllSource $sourcePath)"
        $destinationPath = [IO.Path]::Combine($DestinationRoot, $relative.Replace('/', [IO.Path]::DirectorySeparatorChar))
        Copy-SafeFile $sourceRoot $sourcePath $DestinationRoot $destinationPath
        $files.Add((Get-FileIdentity $destinationPath $relative))
    }
    $pthRelative = "python$versionText._pth"
    $pthPath = [IO.Path]::Combine($DestinationRoot, $pthRelative)
    [IO.File]::WriteAllText($pthPath, ".`nLib`nDLLs`n..\..\python`nimport site`n", [Text.UTF8Encoding]::new($false))
    $files.Add((Get-FileIdentity $pthPath $pthRelative))
    return [ordered]@{
        python_abi = $versionText
        bundle_kind = 'APP_LOCAL_PYTHON_RUNTIME'
        source_python_sha256 = (Get-FileHash -LiteralPath $pythonFull -Algorithm SHA256).Hash.ToLowerInvariant()
        files = $files.ToArray()
    }
}
function Get-ModuleOriginSha256([string]$PackageRoot) {
    $root = [IO.Path]::GetFullPath($PackageRoot).TrimEnd('\','/')
    [string[]]$relativePaths = @(Get-NoFollowFilePaths $root | Where-Object {
        [IO.Path]::GetExtension($_).Equals('.py', [StringComparison]::OrdinalIgnoreCase)
    } | ForEach-Object { Get-RelativePath $root $_ })
    [Array]::Sort($relativePaths, [StringComparer]::Ordinal)
    $stream = [IO.MemoryStream]::new()
    try {
        foreach ($relative in $relativePaths) {
            [byte[]]$name = [Text.Encoding]::UTF8.GetBytes($relative)
            Write-UInt32BigEndian $stream ([uint32]$name.Length)
            $stream.Write($name, 0, $name.Length)
            [byte[]]$hash = ConvertFrom-Hex ((Get-FileHash -LiteralPath ([IO.Path]::Combine($root, $relative.Replace('/', [IO.Path]::DirectorySeparatorChar))) -Algorithm SHA256).Hash.ToLowerInvariant())
            $stream.Write($hash, 0, $hash.Length)
        }
        return ConvertTo-Sha256Hex $stream.ToArray()
    }
    finally { $stream.Dispose() }
}
function Get-MemberIdentitySha256([object[]]$Members) {
    $stream = [IO.MemoryStream]::new()
    try {
        foreach ($member in $Members) {
            [byte[]]$name = [Text.Encoding]::UTF8.GetBytes([string]$member.path)
            Write-UInt32BigEndian $stream ([uint32]$name.Length)
            $stream.Write($name, 0, $name.Length)
            Write-UInt64BigEndian $stream ([uint64]$member.size)
            [byte[]]$hash = ConvertFrom-Hex ([string]$member.sha256)
            $stream.Write($hash, 0, $hash.Length)
        }
        return ConvertTo-Sha256Hex $stream.ToArray()
    }
    finally { $stream.Dispose() }
}
function Sort-IdentityRowsOrdinal([object[]]$Rows) {
    $byPath = [Collections.Generic.Dictionary[string,object]]::new([StringComparer]::Ordinal)
    foreach ($row in $Rows) {
        $path = [string]$row.path
        if ([string]::IsNullOrEmpty($path) -or $byPath.ContainsKey($path)) { throw 'IDENTITY_ROW_PATH_DUPLICATE_OR_EMPTY' }
        $byPath.Add($path, $row)
    }
    [string[]]$paths = @($byPath.Keys)
    [Array]::Sort($paths, [StringComparer]::Ordinal)
    $sorted = [Collections.Generic.List[object]]::new()
    foreach ($path in $paths) { $sorted.Add($byPath[$path]) }
    return $sorted.ToArray()
}
function Write-Json([string]$Path, [object]$Value, [int]$Depth = 12) {
    [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($Path)) | Out-Null
    $temporary = "$Path.tmp-$([Guid]::NewGuid().ToString('N'))"
    [IO.File]::WriteAllText($temporary, ($Value | ConvertTo-Json -Depth $Depth), [Text.UTF8Encoding]::new($false))
    if ([IO.File]::Exists($Path)) {
        $backup = "$Path.backup-$([Guid]::NewGuid().ToString('N'))"
        [IO.File]::Replace($temporary, $Path, $backup)
        [IO.File]::Delete($backup)
        if ([IO.File]::Exists($backup)) { throw 'EVIDENCE_BACKUP_CLEANUP_FAILED' }
    }
    else { [IO.File]::Move($temporary, $Path) }
}
function ConvertTo-NativeProcessArgument([AllowEmptyString()][string]$Value) {
    if ([string]::IsNullOrEmpty($Value)) { return '""' }
    if ($Value -notmatch '[\s"]') { return $Value }
    $builder = [Text.StringBuilder]::new()
    [void]$builder.Append('"')
    $backslashes = 0
    foreach ($character in $Value.ToCharArray()) {
        if ($character -eq [char]92) { $backslashes++; continue }
        if ($character -eq [char]34) {
            if ($backslashes -ne 0) { [void]$builder.Append(('\' * ($backslashes * 2))) }
            [void]$builder.Append('\"')
            $backslashes = 0
            continue
        }
        if ($backslashes -ne 0) { [void]$builder.Append(('\' * $backslashes)); $backslashes = 0 }
        [void]$builder.Append($character)
    }
    if ($backslashes -ne 0) { [void]$builder.Append(('\' * ($backslashes * 2))) }
    [void]$builder.Append('"')
    return $builder.ToString()
}
function Set-ProcessArguments([Diagnostics.ProcessStartInfo]$StartInfo, [string[]]$Arguments) {
    if ($null -ne $StartInfo.PSObject.Properties['ArgumentList']) {
        foreach ($argument in $Arguments) { $StartInfo.ArgumentList.Add($argument) }
        return
    }
    $StartInfo.Arguments = (@($Arguments | ForEach-Object { ConvertTo-NativeProcessArgument $_ }) -join ' ')
}
function Get-TrackedWorkspaceFiles([string]$Workspace) {
    $start = [Diagnostics.ProcessStartInfo]::new()
    $start.FileName = 'git'
    $start.WorkingDirectory = $Workspace
    $start.UseShellExecute = $false
    $start.CreateNoWindow = $true
    $start.RedirectStandardOutput = $true
    $start.RedirectStandardError = $true
    Set-ProcessArguments $start @('-c',"safe.directory=$Workspace",'ls-files','-z')
    $process = [Diagnostics.Process]::Start($start)
    if (-not $process) { throw 'GIT_TRACKED_SOURCE_ENUMERATION_START_FAILED' }
    $output = $process.StandardOutput.ReadToEnd(); $errorText = $process.StandardError.ReadToEnd(); $process.WaitForExit()
    if ($process.ExitCode -ne 0 -or $errorText) { throw 'GIT_TRACKED_SOURCE_ENUMERATION_FAILED' }
    $set = [Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
    foreach ($relative in $output.Split([char]0, [StringSplitOptions]::RemoveEmptyEntries)) { [void]$set.Add($relative.Replace('\','/')) }
    return $set
}
function Invoke-GitText([string]$Workspace, [string[]]$Arguments, [string]$Reason) {
    $start = [Diagnostics.ProcessStartInfo]::new()
    $start.FileName = 'git'
    $start.WorkingDirectory = $Workspace
    $start.UseShellExecute = $false
    $start.CreateNoWindow = $true
    $start.RedirectStandardOutput = $true
    $start.RedirectStandardError = $true
    Set-ProcessArguments $start (@('-c',"safe.directory=$Workspace") + $Arguments)
    $process = [Diagnostics.Process]::Start($start)
    if (-not $process) { throw $Reason }
    $output = $process.StandardOutput.ReadToEnd()
    $errorText = $process.StandardError.ReadToEnd()
    $process.WaitForExit()
    $exitCode = $process.ExitCode
    $process.Dispose()
    if ($exitCode -ne 0 -or $errorText) { throw $Reason }
    return $output
}
function Get-GitBlobIdentity([string]$Workspace, [string]$Commit, [string]$Relative) {
    $start = [Diagnostics.ProcessStartInfo]::new()
    $start.FileName = 'git'
    $start.WorkingDirectory = $Workspace
    $start.UseShellExecute = $false
    $start.CreateNoWindow = $true
    $start.RedirectStandardOutput = $true
    $start.RedirectStandardError = $true
    Set-ProcessArguments $start @('-c',"safe.directory=$Workspace",'cat-file','blob',"${Commit}:$Relative")
    $process = [Diagnostics.Process]::Start($start)
    if (-not $process) { throw 'SOURCE_MANIFEST_GIT_BLOB_READ_FAILED' }
    $memory = [IO.MemoryStream]::new()
    try {
        $process.StandardOutput.BaseStream.CopyTo($memory)
        $errorText = $process.StandardError.ReadToEnd()
        $process.WaitForExit()
        if ($process.ExitCode -ne 0 -or $errorText) { throw "SOURCE_MANIFEST_GIT_BLOB_READ_FAILED: $Relative" }
        $bytes = $memory.ToArray()
        return [ordered]@{ size=[int64]$bytes.Length; sha256=ConvertTo-Sha256Hex $bytes }
    }
    finally { $memory.Dispose(); $process.Dispose() }
}
function Invoke-ProtectedPathGuard([string]$Workspace,[string]$Python,[string]$Baseline,[string]$Verifier) {
    $start=[Diagnostics.ProcessStartInfo]::new();$start.FileName=$Python;$start.WorkingDirectory=$Workspace;$start.UseShellExecute=$false;$start.CreateNoWindow=$true;$start.RedirectStandardOutput=$true;$start.RedirectStandardError=$true
    $isolatedVerifier="import runpy,sys;from pathlib import Path;verifier=sys.argv[1];sys.path.insert(0,str(Path(verifier).resolve().parent));sys.argv=[verifier,'--verify',sys.argv[2]];runpy.run_path(verifier,run_name='__main__')"
    Set-ProcessArguments $start @('-I','-c',$isolatedVerifier,$Verifier,$Baseline)
    $process=[Diagnostics.Process]::Start($start);if(-not$process){throw 'PROTECTED_PATH_GUARD_START_FAILED'}
    $output=$process.StandardOutput.ReadToEnd();$errorText=$process.StandardError.ReadToEnd();$process.WaitForExit();$exitCode=$process.ExitCode;$process.Dispose()
    if($exitCode-ne0-or$errorText){throw 'PROTECTED_PATH_GUARD_FAILED'}
    try{$document=$output|ConvertFrom-Json}catch{throw 'PROTECTED_PATH_GUARD_OUTPUT_INVALID'}
    if($document.status-ne'PASS'-or@($document.added).Count-ne0-or@($document.removed).Count-ne0-or@($document.changed).Count-ne0){throw 'PROTECTED_PATH_GUARD_DETECTED_DRIFT'}
    return [ordered]@{status='PASS';output_sha256=ConvertTo-Sha256Hex ([Text.Encoding]::UTF8.GetBytes($output));exit_code=$exitCode}
}
function Invoke-ControlCenterPackageSmoke(
    [string]$PublishRoot,
    [string]$ControlRoot,
    [string]$RuntimeModel,
    [string]$ExpectedApplicationVersion,
    [string]$BindingId,
    [string]$SchemaHash,
    [string]$RouteHash,
    [string]$CommandBrokerStatus,
    [string]$AmbientDotnetExecutable,
    [string]$TracePath
) {
    if ([IO.File]::Exists($TracePath)) { throw 'PACKAGE_SMOKE_TRACE_ALREADY_EXISTS' }
    $start = [Diagnostics.ProcessStartInfo]::new()
    $start.UseShellExecute = $false
    $start.CreateNoWindow = $true
    $start.RedirectStandardOutput = $true
    $start.RedirectStandardError = $true
    $start.WorkingDirectory = $PublishRoot
    if ($RuntimeModel -eq 'APP_LOCAL_FRAMEWORK_BUNDLE') {
        $start.FileName = [IO.Path]::Combine($PublishRoot, 'runtime', 'dotnet', 'dotnet.exe')
        Set-ProcessArguments $start @([IO.Path]::Combine($PublishRoot, $ApplicationDllName),'--package-smoke',[IO.Path]::Combine($ControlRoot, 'control-runtime-binding.json'))
    }
    elseif ($RuntimeModel -eq 'SELF_CONTAINED_WIN_X64') {
        $start.FileName = [IO.Path]::Combine($PublishRoot, $ApplicationExeName)
        Set-ProcessArguments $start @('--package-smoke',[IO.Path]::Combine($ControlRoot, 'control-runtime-binding.json'))
    }
    else { throw 'PACKAGE_SMOKE_RUNTIME_MODEL_INVALID' }
    $start.Environment.Clear()
    $systemRoot = [Environment]::GetEnvironmentVariable('SystemRoot')
    if ($systemRoot) {
        $start.Environment['SystemRoot'] = $systemRoot
        $start.Environment['WINDIR'] = $systemRoot
    }
    if ($RuntimeModel -eq 'APP_LOCAL_FRAMEWORK_BUNDLE') {
        $start.Environment['DOTNET_ROOT'] = [IO.Path]::Combine($PublishRoot, 'runtime', 'dotnet')
        $start.Environment['DOTNET_MULTILEVEL_LOOKUP'] = '0'
    }
    $start.Environment['COREHOST_TRACE'] = '1'
    $start.Environment['COREHOST_TRACEFILE'] = $TracePath
    $process = [Diagnostics.Process]::Start($start)
    if (-not $process) { throw 'PACKAGE_SMOKE_START_FAILED' }
    $outputTask = $process.StandardOutput.ReadToEndAsync()
    $errorTask = $process.StandardError.ReadToEndAsync()
    if (-not $process.WaitForExit(30000)) {
        try { $process.Kill() } catch { }
        throw 'PACKAGE_SMOKE_TIMEOUT'
    }
    $output = $outputTask.GetAwaiter().GetResult().Trim()
    $errorText = $errorTask.GetAwaiter().GetResult()
    $exitCode = $process.ExitCode
    $process.Dispose()
    if ($exitCode -ne 0 -or $errorText -or [string]::IsNullOrWhiteSpace($output)) { throw 'PACKAGE_SMOKE_PROCESS_FAILED' }
    if ($output.Contains("`n") -or $output.Contains("`r")) { throw 'PACKAGE_SMOKE_STDOUT_NOT_SINGLE_JSON' }
    try { $document = $output | ConvertFrom-Json } catch { throw 'PACKAGE_SMOKE_JSON_INVALID' }
    if ($null -eq $document) { throw 'PACKAGE_SMOKE_JSON_INVALID' }
    $applicationAssemblyPath = [IO.Path]::Combine($PublishRoot, $ApplicationDllName)
    if (-not [IO.File]::Exists($applicationAssemblyPath)) { throw 'CANONICAL_APPLICATION_ASSEMBLY_MISSING' }
    $applicationAssemblyHash = (Get-FileHash -LiteralPath $applicationAssemblyPath -Algorithm SHA256).Hash.ToLowerInvariant()
    $cultures = @($document.localization_cultures | Sort-Object) -join '|'
    if ($document.schema_version -ne 'elba.control-center.package-smoke.v1' -or $document.status -ne 'PASS' -or
        $document.application_assembly_sha256 -ne $applicationAssemblyHash -or $document.application_version -ne $ExpectedApplicationVersion -or
        -not $document.packaged_candidate_build -or
        -not $document.process_path_inside_package -or $document.expected_schema_manifest_sha256 -ne $SchemaHash -or
        $document.actual_schema_manifest_sha256 -ne $SchemaHash -or $document.expected_route_catalog_sha256 -ne $RouteHash -or
        $document.actual_route_catalog_sha256 -ne $RouteHash -or $document.control_binding_id -ne $BindingId -or
        $document.view_registry_count -ne 12 -or $document.principal_view_count -ne 12 -or
        $document.ui_resource_count -lt 12 -or $document.bootstrap_mode -ne 'HEADLESS_NO_WINDOW' -or
        $document.control_host_started -or $cultures -ne 'en-US|zh-CN') {
        throw 'PACKAGE_SMOKE_IDENTITY_OR_RESOURCE_INVALID'
    }
    if (-not [IO.File]::Exists($TracePath)) { throw 'PACKAGE_SMOKE_COREHOST_TRACE_MISSING' }
    $traceText = [IO.File]::ReadAllText($TracePath)
    $expectedRuntimeRoot = if ($RuntimeModel -eq 'APP_LOCAL_FRAMEWORK_BUNDLE') { [IO.Path]::Combine($PublishRoot, 'runtime', 'dotnet') } else { $PublishRoot }
    $ambientDotnetRoot = [IO.Path]::GetDirectoryName($AmbientDotnetExecutable)
    if ($traceText.IndexOf($expectedRuntimeRoot, [StringComparison]::OrdinalIgnoreCase) -lt 0 -or
        ($RuntimeModel -eq 'APP_LOCAL_FRAMEWORK_BUNDLE' -and
            $traceText.IndexOf($ambientDotnetRoot, [StringComparison]::OrdinalIgnoreCase) -ge 0)) {
        throw 'PACKAGE_SMOKE_GLOBAL_RUNTIME_RESOLUTION_DETECTED'
    }
    return [ordered]@{
        output_sha256 = ConvertTo-Sha256Hex ([Text.Encoding]::UTF8.GetBytes($output))
        trace_projection_sha256 = Get-CorehostTraceProjectionSha256 -TraceText $traceText -PackageRoot $PublishRoot
        application_assembly_sha256 = $applicationAssemblyHash
        command_broker_status = $CommandBrokerStatus
    }
}

if (-not $WorkspaceRoot) { $WorkspaceRoot = [IO.Path]::Combine($PSScriptRoot, '..', '..') }
$workspace = [IO.Path]::GetFullPath($WorkspaceRoot)
$script:WorkspaceForTrackedSourceValidation = $workspace
$script:TrackedWorkspaceFiles = Get-TrackedWorkspaceFiles $workspace
$policy = [IO.Path]::Combine($workspace, 'WORKSPACE_POLICY.md')
if (-not [IO.File]::Exists($policy)) { throw 'WORKSPACE_POLICY_MISSING' }
$scratch = [IO.Path]::Combine($workspace, 'runtime', 'scratch')
$evidenceRoot = [IO.Path]::Combine($workspace, 'evidence', 'builds')
Assert-SafeBoundaryPath $workspace $scratch 'SCRATCH_BOUNDARY_INVALID' -Strict | Out-Null
Assert-SafeBoundaryPath $workspace $evidenceRoot 'EVIDENCE_BOUNDARY_INVALID' -Strict | Out-Null
if (-not [IO.Directory]::Exists($scratch)) { New-SafeDirectory $workspace $scratch 'SCRATCH_CREATE_INVALID' }
if (-not [IO.Directory]::Exists($evidenceRoot)) { New-SafeDirectory $workspace $evidenceRoot 'EVIDENCE_CREATE_INVALID' }
$signingInputs = @($SignToolPath,$SignToolSha256,$CertificateThumbprint,$SigningAuthorityPath,$SigningAuthoritySha256)
if (@($signingInputs | Where-Object { -not [string]::IsNullOrWhiteSpace($_) }).Count -notin @(0,$signingInputs.Count)) {
    throw 'SIGNING_INPUTS_MUST_BE_SUPPLIED_TOGETHER'
}
$signedBuildRequested = @($signingInputs | Where-Object { -not [string]::IsNullOrWhiteSpace($_) }).Count -eq $signingInputs.Count
$blockingConditions = [Collections.Generic.List[string]]::new()
$expectedBuildInputHashes = @(
    $ExpectedPythonExecutableSha256,$ExpectedPythonRuntimeExecutableSha256,
    $ExpectedDotnetExecutableSha256,$ExpectedDependencyStateSha256
)
if ($signedBuildRequested -and @($expectedBuildInputHashes | Where-Object { -not [string]::IsNullOrWhiteSpace($_) }).Count -ne $expectedBuildInputHashes.Count) {
    throw 'SIGNED_BUILD_EXPECTED_TOOLCHAIN_HASHES_REQUIRED'
}
foreach ($expectedHash in $expectedBuildInputHashes) {
    if (-not [string]::IsNullOrWhiteSpace($expectedHash) -and $expectedHash -notmatch '^[0-9a-fA-F]{64}$') { throw 'EXPECTED_TOOLCHAIN_HASH_INVALID' }
}
if (-not $signedBuildRequested) {
    if ([string]::IsNullOrWhiteSpace($ExpectedPythonExecutableSha256)) { $blockingConditions.Add('EXTERNAL_PYTHON_EXECUTABLE_HASH_PIN_NOT_PROVIDED') }
    if ([string]::IsNullOrWhiteSpace($ExpectedPythonRuntimeExecutableSha256)) { $blockingConditions.Add('EXTERNAL_PYTHON_RUNTIME_EXECUTABLE_HASH_PIN_NOT_PROVIDED') }
    if ([string]::IsNullOrWhiteSpace($ExpectedDotnetExecutableSha256)) { $blockingConditions.Add('EXTERNAL_DOTNET_EXECUTABLE_HASH_PIN_NOT_PROVIDED') }
    if ([string]::IsNullOrWhiteSpace($ExpectedDependencyStateSha256)) { $blockingConditions.Add('EXTERNAL_DEPENDENCY_STATE_HASH_PIN_NOT_PROVIDED') }
}
$brokerInputs = @($CommandBrokerExecutable,$CommandBrokerExecutableSha256)
if (@($brokerInputs | Where-Object { -not [string]::IsNullOrWhiteSpace($_) }).Count -notin @(0,$brokerInputs.Count)) {
    throw 'COMMAND_BROKER_INPUTS_MUST_BE_SUPPLIED_TOGETHER'
}
$brokerProvisionRequested = -not [string]::IsNullOrWhiteSpace($CommandBrokerExecutable)
if ($brokerProvisionRequested -and @($signingInputs | Where-Object { -not [string]::IsNullOrWhiteSpace($_) }).Count -ne $signingInputs.Count) {
    throw 'PROVISIONED_COMMAND_BROKER_REQUIRES_SIGNED_RELEASE_INPUTS'
}
$candidateRoot = Resolve-WorkspacePath $workspace $OutputRoot
Assert-SafeBoundaryPath $scratch $candidateRoot 'OUTPUT_ROOT_MUST_BE_STRICTLY_UNDER_RUNTIME_SCRATCH' -Strict | Out-Null

$tagRevision = "$PredecessorTag^{commit}"
$actualPredecessor = (& git -c "safe.directory=$workspace" -C $workspace rev-parse --verify $tagRevision).Trim()
if ($LASTEXITCODE -ne 0 -or $actualPredecessor -ne $PredecessorCommit) { throw 'WP15_PREDECESSOR_BINDING_MISMATCH' }
$originTagRevision = "$Wp15OriginTag^{commit}"
$actualWp15Origin = (& git -c "safe.directory=$workspace" -C $workspace rev-parse --verify $originTagRevision).Trim()
if ($LASTEXITCODE -ne 0 -or $actualWp15Origin -ne $Wp15OriginCommit) { throw 'WP15_ORIGIN_BINDING_MISMATCH' }
& git -c "safe.directory=$workspace" -C $workspace merge-base --is-ancestor $Wp15OriginCommit $PredecessorCommit
if ($LASTEXITCODE -ne 0) { throw 'WP15_ORIGIN_NOT_ANCESTOR_OF_INTEGRATION_CHECKPOINT' }
$sourceScopes = @(
    'Directory.Build.props','Directory.Packages.props','global.json','pyproject.toml','uv.lock',
    'src/dotnet/ElbaWorld.ControlCenter/src/ElbaWorld.ControlCenter',
    'src/python/elba_control','src/python/elba_ehs','src/python/elba_world_runtime','contracts/v3','packaging/windows'
)
$sourceStatus = @(& git -c "safe.directory=$workspace" -C $workspace status --porcelain=v1 --untracked-files=all -- @sourceScopes)
if ($LASTEXITCODE -ne 0) { throw 'SOURCE_WORKTREE_STATE_PROBE_FAILED' }
if ($sourceStatus.Count -ne 0) { throw 'SOURCE_WORKTREE_NOT_COMMITTED_AND_CLEAN' }
$implementationSourceCommit=(& git -c "safe.directory=$workspace" -C $workspace rev-parse HEAD).Trim()
$implementationSourceTree=(& git -c "safe.directory=$workspace" -C $workspace rev-parse 'HEAD^{tree}').Trim()
if($LASTEXITCODE-ne0-or$implementationSourceCommit-notmatch'^[0-9a-f]{40}$'-or$implementationSourceTree-notmatch'^[0-9a-f]{40}$'){throw 'IMPLEMENTATION_SOURCE_IDENTITY_INVALID'}
$corehostTraceProjectionObject = "${implementationSourceCommit}:packaging/windows/corehost_trace_projection.ps1"
$corehostTraceProjectionSource = Invoke-GitText $workspace @('cat-file','blob',$corehostTraceProjectionObject) 'COREHOST_TRACE_PROJECTION_GIT_BLOB_LOAD_FAILED'
if ([string]::IsNullOrWhiteSpace($corehostTraceProjectionSource)) { throw 'COREHOST_TRACE_PROJECTION_GIT_BLOB_EMPTY' }
. ([ScriptBlock]::Create($corehostTraceProjectionSource))
if (-not (Get-Command Get-CorehostTraceProjectionSha256 -CommandType Function -ErrorAction SilentlyContinue)) { throw 'COREHOST_TRACE_PROJECTION_FUNCTION_MISSING' }
& git -c "safe.directory=$workspace" -C $workspace merge-base --is-ancestor $PredecessorCommit $implementationSourceCommit
if ($LASTEXITCODE -ne 0) { throw 'WP15_PREDECESSOR_NOT_ANCESTOR_OF_IMPLEMENTATION_SOURCE' }
$PythonExecutable = if ($PythonExecutable) { [IO.Path]::GetFullPath($PythonExecutable) } else { (Get-Command python -CommandType Application -ErrorAction Stop | Select-Object -First 1).Source }
if (-not [IO.File]::Exists($PythonExecutable)) { throw 'PYTHON_EXECUTABLE_NOT_FOUND' }
$pythonToolHash=(Get-FileHash -LiteralPath $PythonExecutable -Algorithm SHA256).Hash.ToLowerInvariant()
if ($ExpectedPythonExecutableSha256 -and $pythonToolHash -ne $ExpectedPythonExecutableSha256.ToLowerInvariant()) { throw 'PYTHON_EXECUTABLE_HASH_PIN_MISMATCH' }
$PythonRuntimeExecutable = if ($PythonRuntimeExecutable) { [IO.Path]::GetFullPath($PythonRuntimeExecutable) } else { $PythonExecutable }
if (-not [IO.File]::Exists($PythonRuntimeExecutable)) { throw 'PYTHON_RUNTIME_EXECUTABLE_NOT_FOUND' }
$pythonRuntimeToolHash=(Get-FileHash -LiteralPath $PythonRuntimeExecutable -Algorithm SHA256).Hash.ToLowerInvariant()
if ($ExpectedPythonRuntimeExecutableSha256 -and $pythonRuntimeToolHash -ne $ExpectedPythonRuntimeExecutableSha256.ToLowerInvariant()) { throw 'PYTHON_RUNTIME_EXECUTABLE_HASH_PIN_MISMATCH' }
$protectedBaseline=[IO.Path]::Combine($workspace,'evidence','imports','protected-input-baseline.json')
$protectedVerifier=[IO.Path]::Combine($workspace,'tools','verify_protected_paths.py')
foreach ($path in @($protectedBaseline,$protectedVerifier)) { if (-not [IO.File]::Exists($path)) { throw 'PROTECTED_PATH_GUARD_INPUT_MISSING' } }
$protectedBaselineHash=(Get-FileHash -LiteralPath $protectedBaseline -Algorithm SHA256).Hash.ToLowerInvariant()
$protectedVerifierHash=(Get-FileHash -LiteralPath $protectedVerifier -Algorithm SHA256).Hash.ToLowerInvariant()
$protectedGuardBefore=Invoke-ProtectedPathGuard $workspace $PythonExecutable $protectedBaseline $protectedVerifier

$buildKey = (ConvertTo-Sha256Hex ([Text.Encoding]::UTF8.GetBytes((Get-RelativePath $scratch $candidateRoot)))).Substring(0, 20)
$buildRoot = if ($BuildStateRoot) {
    Resolve-WorkspacePath $workspace $BuildStateRoot
} else {
    [IO.Path]::Combine($scratch, 'installer-build', $Version, $buildKey)
}
$DependencyStateRoot = if ($DependencyStateRoot) { Resolve-WorkspacePath $workspace $DependencyStateRoot } else { [IO.Path]::Combine($scratch, 'dotnet', 'obj', 'ElbaWorld.ControlCenter') }
$stateRoots = @($candidateRoot,$buildRoot,$DependencyStateRoot)
for ($left = 0; $left -lt $stateRoots.Count; $left++) {
    for ($right = $left + 1; $right -lt $stateRoots.Count; $right++) {
        $leftRoot = [IO.Path]::GetFullPath($stateRoots[$left]).TrimEnd('\','/')
        $rightRoot = [IO.Path]::GetFullPath($stateRoots[$right]).TrimEnd('\','/')
        if ($leftRoot.Equals($rightRoot, [StringComparison]::OrdinalIgnoreCase) -or
            (Test-IsWithin $leftRoot $rightRoot) -or (Test-IsWithin $rightRoot $leftRoot)) {
            throw 'BUILD_STATE_ROOTS_MUST_BE_DISJOINT'
        }
    }
}
$publish = [IO.Path]::Combine($buildRoot, 'p')
$selfContainedAttemptRoot = [IO.Path]::Combine($buildRoot, 's')
Assert-SafeBoundaryPath $scratch $buildRoot 'BUILD_BOUNDARY_INVALID' -Strict | Out-Null
Assert-SafeBoundaryPath $scratch $DependencyStateRoot 'DEPENDENCY_STATE_BOUNDARY_INVALID' -Strict | Out-Null
Assert-CleanDirectory $candidateRoot 'OUTPUT_ROOT_NOT_CLEAN'
Assert-SafeBoundaryPath $scratch $candidateRoot 'OUTPUT_ROOT_BOUNDARY_CHANGED' -Strict | Out-Null
Assert-CleanDirectory $buildRoot 'BUILD_ROOT_NOT_CLEAN'
Assert-SafeBoundaryPath $buildRoot $publish 'PUBLISH_BOUNDARY_INVALID' -Strict | Out-Null
Assert-CleanDirectory $publish 'PUBLISH_ROOT_NOT_CLEAN'

$project = [IO.Path]::Combine($workspace, 'src', 'dotnet', 'ElbaWorld.ControlCenter', 'src', 'ElbaWorld.ControlCenter', 'ElbaWorld.ControlCenter.csproj')
if (-not [IO.File]::Exists([IO.Path]::Combine($DependencyStateRoot, 'project.assets.json'))) { throw 'LOCKED_DEPENDENCY_STATE_MISSING' }
$dependencyStateIdentityRows = @(Sort-IdentityRowsOrdinal @(Get-ChildItem -LiteralPath $DependencyStateRoot -File | Where-Object { $_.Name -in @('project.assets.json','project.nuget.cache','ElbaWorld.ControlCenter.csproj.nuget.g.props','ElbaWorld.ControlCenter.csproj.nuget.g.targets','ElbaWorld.ControlCenter.csproj.nuget.dgspec.json') } | ForEach-Object {
    [ordered]@{ path=$_.Name; size=$_.Length; sha256=(Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant() }
}))
$dependencyStateIdentity = Get-MemberIdentitySha256 $dependencyStateIdentityRows
if ($ExpectedDependencyStateSha256 -and $dependencyStateIdentity -ne $ExpectedDependencyStateSha256.ToLowerInvariant()) { throw 'DEPENDENCY_STATE_HASH_PIN_MISMATCH' }
$DotnetExecutable = if ($DotnetExecutable) { [IO.Path]::GetFullPath($DotnetExecutable) } else { (Get-Command dotnet -CommandType Application -ErrorAction Stop | Select-Object -First 1).Source }
if (-not [IO.File]::Exists($DotnetExecutable)) { throw 'DOTNET_EXECUTABLE_NOT_FOUND' }
$dotnetHash = (Get-FileHash -LiteralPath $DotnetExecutable -Algorithm SHA256).Hash.ToLowerInvariant()
if ($ExpectedDotnetExecutableSha256 -and $dotnetHash -ne $ExpectedDotnetExecutableSha256.ToLowerInvariant()) { throw 'DOTNET_EXECUTABLE_HASH_PIN_MISMATCH' }
$dotnetRoot = [IO.Path]::GetDirectoryName($DotnetExecutable)
$netRuntimePack = [IO.Path]::Combine($dotnetRoot, 'packs', 'Microsoft.NETCore.App.Runtime.win-x64')
$desktopRuntimePack = [IO.Path]::Combine($dotnetRoot, 'packs', 'Microsoft.WindowsDesktop.App.Runtime.win-x64')
$runtimePacksAvailable = [IO.Directory]::Exists($netRuntimePack) -and [IO.Directory]::Exists($desktopRuntimePack)
$runtimeModel = 'APP_LOCAL_FRAMEWORK_BUNDLE'
$selfContainedAttempt = 'FAILED_LOCKED_WIN_X64_RUNTIME_PACKS_UNAVAILABLE'
$dotnetBundle = $null
$previousErrorAction = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
try {
    $selfContainedOutput = & $DotnetExecutable publish $project --configuration $Configuration --runtime win-x64 --self-contained true --no-restore --output $selfContainedAttemptRoot "-p:Version=$Version" -p:Deterministic=true -p:ContinuousIntegrationBuild=true -p:ElbaPackagedCandidate=true -p:UseAppHost=true "-p:Round2ScratchRoot=$([IO.Path]::Combine($buildRoot,'sobj'))\" "-p:MSBuildProjectExtensionsPath=$DependencyStateRoot\" 2>&1
    $selfContainedExitCode = $LASTEXITCODE
}
finally { $ErrorActionPreference = $previousErrorAction }
if ($selfContainedExitCode -eq 0) {
    foreach ($path in (Get-OrdinalFilePaths $selfContainedAttemptRoot)) {
        $relative = Get-RelativePath $selfContainedAttemptRoot $path
        $target = [IO.Path]::Combine($publish, $relative.Replace('/', [IO.Path]::DirectorySeparatorChar))
        New-SafeDirectory $publish ([IO.Path]::GetDirectoryName($target)) 'PUBLISH_COPY_DIRECTORY_INVALID'
        Assert-SafeBoundaryPath $publish $target 'PUBLISH_COPY_BOUNDARY_CHANGED' -Strict | Out-Null
        [IO.File]::Copy($path, $target, $false)
    }
    $runtimeModel = 'SELF_CONTAINED_WIN_X64'
    $selfContainedAttempt = 'PASS'
}
else {
    if (-not $runtimePacksAvailable) { $blockingConditions.Add('LOCKED_WIN_X64_RUNTIME_PACKS_UNAVAILABLE_APP_LOCAL_BUNDLE_USED') }
    else { $blockingConditions.Add('LOCKED_WIN_X64_SELF_CONTAINED_PUBLISH_FAILED_APP_LOCAL_BUNDLE_USED') }
    & $DotnetExecutable publish $project --configuration $Configuration --no-restore --output $publish "-p:Version=$Version" -p:Deterministic=true -p:ContinuousIntegrationBuild=true -p:ElbaPackagedCandidate=true -p:UseAppHost=false "-p:Round2ScratchRoot=$([IO.Path]::Combine($buildRoot,'fobj'))\" "-p:MSBuildProjectExtensionsPath=$DependencyStateRoot\"
    if ($LASTEXITCODE -ne 0) { throw 'CONTROL_CENTER_PUBLISH_FAILED' }
    $dotnetBundleRoot = [IO.Path]::Combine($publish, 'runtime', 'dotnet')
    New-SafeDirectory $publish $dotnetBundleRoot 'DOTNET_BUNDLE_ROOT_INVALID'
    $dotnetBundle = Copy-AppLocalDotnet $DotnetExecutable $dotnetBundleRoot
    $launcherPath = [IO.Path]::Combine($publish, 'ELBA_WORLD_CONTROL_CENTER.cmd')
    $launcher = "@echo off`r`nsetlocal`r`nset `"DOTNET_ROOT=%~dp0runtime\dotnet`"`r`nset `"DOTNET_MULTILEVEL_LOOKUP=0`"`r`n`"%~dp0runtime\dotnet\dotnet.exe`" `"%~dp0ElbaWorld.ControlCenter.V3.dll`" %*`r`nexit /b %errorlevel%`r`n"
    [IO.File]::WriteAllText($launcherPath, $launcher, [Text.ASCIIEncoding]::new())
}

$controlRoot = [IO.Path]::Combine($publish, 'control')
Assert-SafeBoundaryPath $publish $controlRoot 'CONTROL_PAYLOAD_BOUNDARY_INVALID' -Strict | Out-Null
New-SafeDirectory $publish $controlRoot 'CONTROL_PAYLOAD_ROOT_INVALID'
$pythonSource = [IO.Path]::Combine($controlRoot, 'python')
foreach ($pair in @(
    [ordered]@{ name='elba_control'; extensions=@('.py') },
    [ordered]@{ name='elba_ehs'; extensions=@('.py') },
    [ordered]@{ name='elba_world_runtime'; extensions=@('.py','.json') }
)) {
    Copy-ContentTree ([IO.Path]::Combine($workspace, 'src', 'python', $pair.name)) ([IO.Path]::Combine($pythonSource, $pair.name)) $pair.extensions -RequireGitTracked
}
Copy-ContentTree ([IO.Path]::Combine($workspace, 'contracts', 'v3')) ([IO.Path]::Combine($controlRoot, 'contracts', 'v3')) @('.json') -RequireGitTracked

$pythonExecutableResolved = [IO.Path]::GetFullPath($PythonRuntimeExecutable)
if (-not [IO.File]::Exists($pythonExecutableResolved)) { throw 'PYTHON_EXECUTABLE_NOT_FOUND' }
$pythonBundleRoot = [IO.Path]::Combine($controlRoot, 'runtime', 'python')
New-SafeDirectory $controlRoot $pythonBundleRoot 'PYTHON_BUNDLE_ROOT_INVALID'
$pythonBundle = Copy-AppLocalPython $pythonExecutableResolved $pythonBundleRoot
$pythonBundle['files'] = @(Sort-IdentityRowsOrdinal @($pythonBundle.files))
if ($dotnetBundle) {
    $dotnetBundle['files'] = @(Sort-IdentityRowsOrdinal @($dotnetBundle.files))
}
$packagedPythonRelative = 'runtime/python/python.exe'
$packagedPython = [IO.Path]::Combine($controlRoot, $packagedPythonRelative.Replace('/', [IO.Path]::DirectorySeparatorChar))
$pythonHash = (Get-FileHash -LiteralPath $packagedPython -Algorithm SHA256).Hash.ToLowerInvariant()
if ($pythonHash -ne $pythonRuntimeToolHash) { throw 'PACKAGED_PYTHON_EXECUTABLE_HASH_MISMATCH' }
$controlModuleHash = Get-ModuleOriginSha256 ([IO.Path]::Combine($pythonSource, 'elba_control'))
$ehsModuleHash = Get-ModuleOriginSha256 ([IO.Path]::Combine($pythonSource, 'elba_ehs'))
$worldRuntimeModuleHash = Get-ModuleOriginSha256 ([IO.Path]::Combine($pythonSource, 'elba_world_runtime'))
$schemaPath = [IO.Path]::Combine($controlRoot, 'contracts', 'v3', 'schema_catalog.json')
$routePath = [IO.Path]::Combine($controlRoot, 'contracts', 'v3', 'protocol', 'route-catalog.json')
$schemaHash = (Get-FileHash -LiteralPath $schemaPath -Algorithm SHA256).Hash.ToLowerInvariant()
$routeHash = (Get-FileHash -LiteralPath $routePath -Algorithm SHA256).Hash.ToLowerInvariant()
$routeDocument = Get-Content -LiteralPath $routePath -Raw -Encoding UTF8 | ConvertFrom-Json
$contractVersion = if ($routeDocument.contract_version) { [string]$routeDocument.contract_version } elseif ($routeDocument.schema_version) { [string]$routeDocument.schema_version } else { throw 'ROUTE_CONTRACT_VERSION_MISSING' }
[string[]]$requiredCapabilities = @($routeDocument.routes | ForEach-Object {
    $property = $_.PSObject.Properties['capability']
    if ($property -and -not [string]::IsNullOrWhiteSpace([string]$property.Value)) { [string]$property.Value }
} | Select-Object -Unique)
[Array]::Sort($requiredCapabilities, [StringComparer]::Ordinal)
if ($requiredCapabilities.Count -ne 0) { throw 'EXPLICIT_ROUTE_CAPABILITY_BINDING_UNSUPPORTED' }
$commandBrokerDescriptor = [ordered]@{
    status = 'UNPROVISIONED_EXTERNAL_AUTHENTICATION_BINDING_REQUIRED'
    protocol = $null
    executable = $null
    executable_sha256 = $null
    credentials_embedded = $false
    authority_requirement = 'SIGNED_PACKAGE_ACTIVE_RELEASE_TRUST_POLICY'
}
if ($brokerProvisionRequested) {
    $brokerSource = [IO.Path]::GetFullPath($CommandBrokerExecutable)
    if (-not [IO.File]::Exists($brokerSource) -or
        ([IO.File]::GetAttributes($brokerSource) -band [IO.FileAttributes]::ReparsePoint) -ne 0 -or
        $CommandBrokerExecutableSha256 -notmatch '^[0-9a-fA-F]{64}$') { throw 'COMMAND_BROKER_SOURCE_INVALID' }
    $brokerDestinationRoot = [IO.Path]::Combine($controlRoot, 'broker')
    New-SafeDirectory $controlRoot $brokerDestinationRoot 'COMMAND_BROKER_ROOT_INVALID'
    $brokerDestination = [IO.Path]::Combine($brokerDestinationRoot, 'command-broker.exe')
    $brokerStream = [IO.File]::Open($brokerSource, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::Read)
    try {
        $algorithm = [Security.Cryptography.SHA256]::Create()
        try { $brokerHash = -join ($algorithm.ComputeHash($brokerStream) | ForEach-Object { $_.ToString('x2') }) } finally { $algorithm.Dispose() }
        if ($brokerHash -ne $CommandBrokerExecutableSha256.ToLowerInvariant()) { throw 'COMMAND_BROKER_SOURCE_HASH_MISMATCH' }
        $brokerStream.Position = 0
        $destinationStream = [IO.File]::Open($brokerDestination, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::None)
        try { $brokerStream.CopyTo($destinationStream) } finally { $destinationStream.Dispose() }
    }
    finally { $brokerStream.Dispose() }
    if ((Get-FileHash -LiteralPath $brokerDestination -Algorithm SHA256).Hash.ToLowerInvariant() -ne $brokerHash) { throw 'COMMAND_BROKER_PACKAGE_COPY_DRIFTED' }
    $commandBrokerDescriptor = [ordered]@{
        status = 'PROVISIONED_PACKAGE_BOUND_EXTERNAL_CREDENTIALS'
        protocol = $CommandBrokerProtocol
        executable = 'broker/command-broker.exe'
        executable_sha256 = $brokerHash
        credentials_embedded = $false
        authority_requirement = 'SIGNED_PACKAGE_ACTIVE_RELEASE_TRUST_POLICY'
    }
}
$brokerBindingMaterial = "$($commandBrokerDescriptor.status)|$($commandBrokerDescriptor.protocol)|$($commandBrokerDescriptor.executable)|$($commandBrokerDescriptor.executable_sha256)|$($commandBrokerDescriptor.credentials_embedded)|$($commandBrokerDescriptor.authority_requirement)"
$brokerIdentityHash = ConvertTo-Sha256Hex ([Text.Encoding]::UTF8.GetBytes($brokerBindingMaterial))
$pythonRuntimeIdentity = Get-MemberIdentitySha256 @($pythonBundle.files)
$dotnetRuntimeIdentity = if ($dotnetBundle) { Get-MemberIdentitySha256 @($dotnetBundle.files) } else { $dotnetHash }
$bindingMaterial = @(
    '1.3.0', $Version, $contractVersion,
    $PredecessorCommit, $PredecessorTag, $Wp15OriginCommit, $Wp15OriginTag,
    $implementationSourceCommit, $implementationSourceTree,
    $packagedPythonRelative, $pythonHash, $pythonRuntimeIdentity, $dotnetRuntimeIdentity, 'python',
    $controlModuleHash, $ehsModuleHash, $worldRuntimeModuleHash,
    'contracts/v3/schema_catalog.json', $schemaHash,
    'contracts/v3/protocol/route-catalog.json', $routeHash,
    $requiredCapabilities.Count.ToString([Globalization.CultureInfo]::InvariantCulture),
    $brokerBindingMaterial, 'NONE', 'NONOFFICIAL_DEVELOPMENT'
) -join '|'
$bindingId = ConvertTo-Sha256Hex ([Text.Encoding]::UTF8.GetBytes($bindingMaterial))
$controlBinding = [ordered]@{
    schema_version = '1.3.0'
    binding_id = $bindingId
    component_version = $Version
    predecessor_commit = $PredecessorCommit
    predecessor_tag = $PredecessorTag
    wp15_origin_commit = $Wp15OriginCommit
    wp15_origin_tag = $Wp15OriginTag
    implementation_source_commit = $implementationSourceCommit
    implementation_source_tree = $implementationSourceTree
    python_executable = $packagedPythonRelative
    python_sha256 = $pythonHash
    python_runtime_identity_sha256 = $pythonRuntimeIdentity
    dotnet_runtime_identity_sha256 = $dotnetRuntimeIdentity
    python_source_root = 'python'
    control_module_origin_sha256 = $controlModuleHash
    ehs_module_origin_sha256 = $ehsModuleHash
    world_runtime_module_origin_sha256 = $worldRuntimeModuleHash
    schema_catalog = 'contracts/v3/schema_catalog.json'
    schema_catalog_sha256 = $schemaHash
    route_catalog = 'contracts/v3/protocol/route-catalog.json'
    route_catalog_sha256 = $routeHash
    contract_version = $contractVersion
    required_capabilities = $requiredCapabilities
    command_broker = $commandBrokerDescriptor
    authority_effect = 'NONE'
    profile = 'NONOFFICIAL_DEVELOPMENT'
}
Write-Json ([IO.Path]::Combine($controlRoot, 'control-runtime-binding.json')) $controlBinding

$smokeStart = [Diagnostics.ProcessStartInfo]::new()
$smokeStart.FileName = $packagedPython
$smokeStart.UseShellExecute = $false
$smokeStart.CreateNoWindow = $true
$smokeStart.RedirectStandardOutput = $true
$smokeStart.RedirectStandardError = $true
Set-ProcessArguments $smokeStart @('-B','-c','import json,sys,elba_control,elba_ehs,elba_world_runtime;print(json.dumps({"status":"PASS","prefix":sys.prefix,"modules":["elba_control","elba_ehs","elba_world_runtime"]},sort_keys=True,separators=(",",":")))')
$smokeStart.Environment.Clear()
$systemRoot = [Environment]::GetEnvironmentVariable('SystemRoot')
if ($systemRoot) { $smokeStart.Environment['SystemRoot'] = $systemRoot }
$smokeStart.Environment['PYTHONDONTWRITEBYTECODE'] = '1'
$pythonSmoke = [Diagnostics.Process]::Start($smokeStart)
if (-not $pythonSmoke) { throw 'PACKAGED_PYTHON_SMOKE_START_FAILED' }
$pythonSmokeOutput = $pythonSmoke.StandardOutput.ReadToEnd()
$pythonSmokeError = $pythonSmoke.StandardError.ReadToEnd()
$pythonSmoke.WaitForExit()
if ($pythonSmoke.ExitCode -ne 0 -or $pythonSmokeError -or -not ($pythonSmokeOutput | ConvertFrom-Json).status.Equals('PASS')) {
    throw 'PACKAGED_PYTHON_SMOKE_FAILED'
}
$pythonRuntimeAfterSmoke = @(Sort-IdentityRowsOrdinal @(
    Get-NoFollowFilePaths $pythonBundleRoot |
        ForEach-Object { Get-FileIdentity $_ (Get-RelativePath $pythonBundleRoot $_) }
))
if ((Get-MemberIdentitySha256 $pythonRuntimeAfterSmoke) -ne $pythonRuntimeIdentity) {
    throw 'PACKAGED_PYTHON_SMOKE_MUTATED_RUNTIME'
}
if (@(Get-NoFollowFilePaths $controlRoot | Where-Object {
    [IO.Path]::GetExtension($_).Equals('.pyc', [StringComparison]::OrdinalIgnoreCase)
}).Count -ne 0) { throw 'PACKAGED_PYTHON_BYTECODE_INGRESS_PROHIBITED' }

$metadataRoot = [IO.Path]::Combine($publish, 'release-metadata')
New-SafeDirectory $publish $metadataRoot 'METADATA_ROOT_INVALID'
$lockRoot = [IO.Path]::Combine($metadataRoot, 'locks')
$lockPaths = [Collections.Generic.List[string]]::new()
foreach ($relative in @('global.json','Directory.Build.props','Directory.Packages.props','pyproject.toml','uv.lock')) {
    if ([IO.File]::Exists([IO.Path]::Combine($workspace, $relative))) { $lockPaths.Add($relative) }
}
$lockEnumerationRoot = [IO.Path]::Combine($workspace, 'src', 'dotnet', 'ElbaWorld.ControlCenter')
foreach ($lockPath in (Get-NoFollowFilePaths $lockEnumerationRoot | Where-Object { [IO.Path]::GetFileName($_) -ceq 'packages.lock.json' })) {
    $lockPaths.Add((Get-RelativePath $workspace $lockPath))
}
[string[]]$orderedLocks = $lockPaths.ToArray()
[Array]::Sort($orderedLocks, [StringComparer]::Ordinal)
foreach ($relative in $orderedLocks) {
    $destination = [IO.Path]::Combine($lockRoot, $relative.Replace('/', [IO.Path]::DirectorySeparatorChar))
    New-SafeDirectory $lockRoot ([IO.Path]::GetDirectoryName($destination)) 'LOCK_COPY_DIRECTORY_INVALID'
    Assert-SafeBoundaryPath $lockRoot $destination 'LOCK_COPY_BOUNDARY_CHANGED' -Strict | Out-Null
    [IO.File]::Copy([IO.Path]::Combine($workspace, $relative.Replace('/', [IO.Path]::DirectorySeparatorChar)), $destination, $false)
}
[IO.File]::Copy([IO.Path]::Combine($workspace, 'packaging', 'windows', 'THIRD_PARTY_NOTICES.md'), [IO.Path]::Combine($metadataRoot, 'THIRD_PARTY_NOTICES.md'), $false)
[IO.File]::Copy([IO.Path]::Combine($workspace, 'packaging', 'windows', 'release-signing-trust-policy.json'), [IO.Path]::Combine($metadataRoot, 'RELEASE_SIGNING_TRUST_POLICY.json'), $false)

$sourceRows = [Collections.Generic.List[object]]::new()
$gitArguments = [Collections.Generic.List[string]]::new()
foreach ($argument in @('ls-tree','-r','-z','--name-only',$implementationSourceCommit,'--')) { $gitArguments.Add($argument) }
foreach ($scope in $sourceScopes) { $gitArguments.Add($scope) }
$gitTreeText = Invoke-GitText $workspace $gitArguments.ToArray() 'SOURCE_MANIFEST_GIT_TREE_ENUMERATION_FAILED'
[string[]]$allowlistedSourcePaths = @($gitTreeText.Split([char]0, [StringSplitOptions]::RemoveEmptyEntries) |
    ForEach-Object { $_.Replace('\','/') } | Where-Object { Test-InSourceManifestAllowlist $_ })
[Array]::Sort($allowlistedSourcePaths, [StringComparer]::Ordinal)
foreach ($relative in $allowlistedSourcePaths) {
    $path = [IO.Path]::Combine($workspace, $relative.Replace('/', [IO.Path]::DirectorySeparatorChar))
    Assert-SafeBoundaryPath $workspace $path 'SOURCE_MANIFEST_PATH_BOUNDARY_INVALID' -Strict | Out-Null
    if (-not [IO.File]::Exists($path) -or ([IO.File]::GetAttributes($path) -band [IO.FileAttributes]::ReparsePoint) -ne 0) {
        throw "SOURCE_MANIFEST_FILE_INVALID: $relative"
    }
    $gitIdentity = Get-GitBlobIdentity $workspace $implementationSourceCommit $relative
    $file = [IO.FileInfo]::new($path)
    $workingHash = (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($file.Length -ne $gitIdentity.size -or $workingHash -ne $gitIdentity.sha256) {
        throw "SOURCE_MANIFEST_WORKTREE_GIT_COMMIT_MISMATCH: $relative"
    }
    $sourceRows.Add([ordered]@{
        path = $relative.Replace('\','/')
        size = $gitIdentity.size
        sha256 = $gitIdentity.sha256
    })
}
Write-Json ([IO.Path]::Combine($metadataRoot, 'SOURCE_MANIFEST.json')) ([ordered]@{
    schema_version = '2.0.0'
    predecessor_commit = $PredecessorCommit
    predecessor_tag = $PredecessorTag
    wp15_origin_commit = $Wp15OriginCommit
    wp15_origin_tag = $Wp15OriginTag
    implementation_source_commit = $implementationSourceCommit
    implementation_source_tree = $implementationSourceTree
    acceptance_tag = 'round2/wp16-control-center-complete'
    acceptance_tag_binding = 'FINAL_ACCEPTANCE_COMMIT_CONTAINS_THIS_EVIDENCE_NOT_A_BUILD_INPUT'
    selection_policy = $SourceManifestSelectionPolicy
    sources = $sourceRows.ToArray()
})
$runtimeBundleManifest = [ordered]@{
    schema_version = '2.0.0'
    runtime_model = $runtimeModel
    dotnet = $dotnetBundle
    python = $pythonBundle
    dotnet_executable_sha256 = $dotnetHash
    python_executable_sha256 = $pythonToolHash
    python_runtime_executable_sha256 = $pythonRuntimeToolHash
    locked_dependency_state_sha256 = $dependencyStateIdentity
    locked_dependency_state_files = $dependencyStateIdentityRows
    packaged_python_sha256 = $pythonHash
    source_paths_embedded = $false
    toolchain_provenance_status = if ($signedBuildRequested) { 'EXTERNALLY_HASH_PINNED' } else { 'MEASURED_UNGOVERNED_DEVELOPMENT_INPUTS' }
}
Write-Json ([IO.Path]::Combine($metadataRoot, 'RUNTIME_BUNDLE_MANIFEST.json')) $runtimeBundleManifest 20
Write-Json ([IO.Path]::Combine($metadataRoot, 'SBOM.cdx.json')) ([ordered]@{
    bomFormat = 'CycloneDX'
    specVersion = '1.5'
    serialNumber = "urn:uuid:$([Guid]::Parse('2c44382b-e5c2-4dbc-9385-16e000000016'))"
    version = 1
    metadata = [ordered]@{ component = [ordered]@{ type = 'application'; name = 'ELBA WORLD V3 Control Center'; version = $Version } }
    components = @(
        [ordered]@{ type = 'application'; name = 'ElbaWorld.ControlCenter'; version = $Version; properties = @([ordered]@{ name='runtime_model'; value=$runtimeModel }) },
        [ordered]@{ type = 'library'; name = 'elba_control'; version = '3.0.0'; hashes = @([ordered]@{ alg='SHA-256'; content=$controlModuleHash }) },
        [ordered]@{ type = 'library'; name = 'elba_ehs'; version = '3.0.0'; hashes = @([ordered]@{ alg='SHA-256'; content=$ehsModuleHash }) },
        [ordered]@{ type = 'library'; name = 'elba_world_runtime'; version = '3.0.0'; hashes = @([ordered]@{ alg='SHA-256'; content=$worldRuntimeModuleHash }) }
    )
})
$dotnetVersion = (& $DotnetExecutable --version).Trim()
Write-Json ([IO.Path]::Combine($metadataRoot, 'BUILD_PROVENANCE.json')) ([ordered]@{
    schema_version = '2.0.0'
    build_profile = 'ROUND2_LOCKED_OFFLINE_NO_RESTORE'
    configuration = $Configuration
    deterministic = $true
    packaged_candidate_compile_time_marker = $true
    dotnet_sdk_version = $dotnetVersion
    dotnet_executable_sha256 = $dotnetHash
    locked_dependency_state_sha256 = $dependencyStateIdentity
    python_executable_sha256 = $pythonToolHash
    python_runtime_executable_sha256 = $pythonRuntimeToolHash
    toolchain_provenance_status = if ($signedBuildRequested) { 'EXTERNALLY_HASH_PINNED' } else { 'MEASURED_UNGOVERNED_DEVELOPMENT_INPUTS' }
    runtime_model = $runtimeModel
    self_contained_publish = ($runtimeModel -eq 'SELF_CONTAINED_WIN_X64')
    app_local_framework_bundle = ($runtimeModel -eq 'APP_LOCAL_FRAMEWORK_BUNDLE')
    self_contained_attempt = $selfContainedAttempt
    self_contained_attempt_exit_code = $selfContainedExitCode
    predecessor_commit = $PredecessorCommit
    predecessor_tag = $PredecessorTag
    wp15_origin_commit = $Wp15OriginCommit
    wp15_origin_tag = $Wp15OriginTag
    implementation_source_commit = $implementationSourceCommit
    implementation_source_tree = $implementationSourceTree
    write_boundaries = @('runtime/scratch','evidence/builds')
    protected_inputs_modified = 'MEASURED_BY_SEPARATE_PROTECTED_PATH_GUARD_EVIDENCE'
    source_selection_policy = 'EXPLICIT_ALLOWLIST'
})
Write-Json ([IO.Path]::Combine($metadataRoot, 'PROTOCOL_COMPATIBILITY_MATRIX.json')) ([ordered]@{
    schema_version = '2.0.0'
    gui_version = $Version
    protocol_version = '3.0'
    contract_version = $contractVersion
    schema_catalog_sha256 = $schemaHash
    route_catalog_sha256 = $routeHash
    control_module_origin_sha256 = $controlModuleHash
    ehs_module_origin_sha256 = $ehsModuleHash
    world_runtime_module_origin_sha256 = $worldRuntimeModuleHash
    supported_capability_count = $requiredCapabilities.Count
    compatibility = 'EXACT_HASH_AND_VERSION_REQUIRED'
})
Write-Json ([IO.Path]::Combine($metadataRoot, 'ROLLBACK_METADATA.json')) ([ordered]@{
    schema_version = '2.0.0'
    side_by_side = $true
    isolated_rehearsal_only = $true
    rollback_action = 'RESTORE_STAGING_POINTER_THEN_REMOVE_ONLY_STAGED_CANDIDATE'
    production_pointer_switch_authorized = $false
    A0_ACTIVATION_AUTHORIZED = $false
    predecessor_commit = $PredecessorCommit
    predecessor_tag = $PredecessorTag
    wp15_origin_commit = $Wp15OriginCommit
    wp15_origin_tag = $Wp15OriginTag
    implementation_source_commit = $implementationSourceCommit
    implementation_source_tree = $implementationSourceTree
})

$packageSmokeTrace = [IO.Path]::Combine($buildRoot, 'package-smoke-corehost-trace-pre-sign.txt')
$packageSmokeResult = Invoke-ControlCenterPackageSmoke $publish $controlRoot $runtimeModel "$Version+$implementationSourceCommit" $bindingId $schemaHash $routeHash $commandBrokerDescriptor.status $DotnetExecutable $packageSmokeTrace
$packageSmokeOutputHash = $packageSmokeResult.output_sha256
$packageSmokeTraceHash = $packageSmokeResult.trace_projection_sha256
$applicationAssemblyHash = $packageSmokeResult.application_assembly_sha256
$functionalSelfContained = $true
Write-Json ([IO.Path]::Combine($metadataRoot, 'PACKAGE_SMOKE.json')) ([ordered]@{
    schema_version = '2.0.0'
    status = 'PASS'
    package_smoke_stdout_sha256 = $packageSmokeOutputHash
    corehost_trace_validation = 'PACKAGE_LOCAL_ONLY_NO_GLOBAL_RUNTIME_PATH'
    runtime_model = $runtimeModel
    global_runtime_resolution = $false
    application_assembly_sha256 = $applicationAssemblyHash
    control_binding_id = $bindingId
    command_broker_status = $commandBrokerDescriptor.status
    command_broker_identity_sha256 = $brokerIdentityHash
    packaged_candidate_build = $true
    view_registry_count = 12
    principal_view_count = 12
    control_host_started = $false
})
$protectedGuardAfterPayload=Invoke-ProtectedPathGuard $workspace $PythonExecutable $protectedBaseline $protectedVerifier
Write-Json ([IO.Path]::Combine($metadataRoot,'PROTECTED_PATH_GUARD.json')) ([ordered]@{
    schema_version='2.0.0';status='PASS';baseline_sha256=$protectedBaselineHash;verifier_sha256=$protectedVerifierHash
    verifier_python_sha256=$pythonToolHash;before_output_sha256=$protectedGuardBefore.output_sha256
    after_payload_output_sha256=$protectedGuardAfterPayload.output_sha256;added=@();removed=@();changed=@()
})

$trustPolicyPath = [IO.Path]::Combine($workspace, 'packaging', 'windows', 'release-signing-trust-policy.json')
if (-not [IO.File]::Exists($trustPolicyPath)) { throw 'RELEASE_SIGNING_TRUST_POLICY_MISSING' }
$trustPolicyHash = (Get-FileHash -LiteralPath $trustPolicyPath -Algorithm SHA256).Hash.ToLowerInvariant()
$trustPolicy = Get-Content -LiteralPath $trustPolicyPath -Raw -Encoding UTF8 | ConvertFrom-Json
Assert-ExactPropertyOrder $trustPolicy @(
    'schema_version','status','product','certificate_thumbprint','sign_tool_sha256','authority_artifact_sha256',
    'authority_signer_thumbprint','rfc3161_timestamp_url','release_candidate_signing_authorized',
    'A0_ACTIVATION_AUTHORIZED','authority_effect','reason'
) 'RELEASE_SIGNING_TRUST_POLICY_SCHEMA_INVALID'
if ($trustPolicy.schema_version -ne 'elba.release-signing-trust-policy.v1' -or
    $trustPolicy.product -ne 'ELBA WORLD V3 Control Center' -or
    $trustPolicy.A0_ACTIVATION_AUTHORIZED -or $trustPolicy.authority_effect -ne 'NONE') {
    throw 'RELEASE_SIGNING_TRUST_POLICY_INVALID'
}
$signatureStatus = 'UNSIGNED_DEVELOPMENT_CANDIDATE'
$signingPipelineStatus = 'IMPLEMENTED'
$signerChainStatus = 'NOT_AVAILABLE'
$releaseAcceptance = 'BLOCKED_EXTERNAL_SIGNING_IDENTITY_AND_TOOL_REQUIRED'
$releaseSignatureName = $null
if (-not $SignToolPath -and ($trustPolicy.status -ne 'EXTERNAL_AUTHORITY_NOT_PROVISIONED' -or
    $null -ne $trustPolicy.certificate_thumbprint -or $null -ne $trustPolicy.sign_tool_sha256 -or
    $null -ne $trustPolicy.authority_artifact_sha256 -or $null -ne $trustPolicy.authority_signer_thumbprint -or
    $null -ne $trustPolicy.rfc3161_timestamp_url -or $trustPolicy.release_candidate_signing_authorized)) {
    throw 'UNSIGNED_RELEASE_SIGNING_TRUST_POLICY_INVALID'
}
if ($SignToolPath) {
    if ($trustPolicy.status -ne 'ACTIVE' -or -not $trustPolicy.release_candidate_signing_authorized -or
        ([string]$trustPolicy.certificate_thumbprint) -notmatch '^[0-9A-F]{40}$' -or
        ([string]$trustPolicy.sign_tool_sha256) -notmatch '^[0-9a-f]{64}$' -or
        ([string]$trustPolicy.authority_artifact_sha256) -notmatch '^[0-9a-f]{64}$' -or
        ([string]$trustPolicy.authority_signer_thumbprint) -notmatch '^[0-9A-F]{40}$' -or
        [string]::IsNullOrWhiteSpace([string]$trustPolicy.rfc3161_timestamp_url)) {
        throw 'RELEASE_SIGNING_TRUST_POLICY_NOT_ACTIVE'
    }
    if ($runtimeModel -ne 'SELF_CONTAINED_WIN_X64') { throw 'SIGNED_RELEASE_REQUIRES_NATIVE_SELF_CONTAINED_APPHOST' }
    $signTool = [IO.Path]::GetFullPath($SignToolPath)
    if (-not [IO.File]::Exists($signTool)) { throw 'SIGNTOOL_NOT_FOUND' }
    $actualSignToolHash = (Get-FileHash -LiteralPath $signTool -Algorithm SHA256).Hash.ToLowerInvariant()
    $thumbprint = $CertificateThumbprint.Replace(' ','').ToUpperInvariant()
    if ($actualSignToolHash -ne $SignToolSha256.ToLowerInvariant() -or $actualSignToolHash -ne [string]$trustPolicy.sign_tool_sha256 -or
        $thumbprint -ne ([string]$trustPolicy.certificate_thumbprint).Replace(' ','').ToUpperInvariant()) {
        throw 'SIGNING_TOOL_OR_IDENTITY_NOT_AUTHORIZED'
    }
    $authorityPath = [IO.Path]::GetFullPath($SigningAuthorityPath)
    if (-not [IO.File]::Exists($authorityPath)) { throw 'SIGNING_AUTHORITY_ARTIFACT_MISSING' }
    $authorityHash = (Get-FileHash -LiteralPath $authorityPath -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($authorityHash -ne $SigningAuthoritySha256.ToLowerInvariant() -or $authorityHash -ne [string]$trustPolicy.authority_artifact_sha256) {
        throw 'SIGNING_AUTHORITY_ARTIFACT_DRIFTED'
    }
    Add-Type -AssemblyName System.Security
    $authorityCms = [Security.Cryptography.Pkcs.SignedCms]::new()
    $authorityCms.Decode([IO.File]::ReadAllBytes($authorityPath))
    $authorityCms.CheckSignature($false)
    if ($authorityCms.SignerInfos.Count -ne 1 -or
        $authorityCms.SignerInfos[0].Certificate.Thumbprint -ne ([string]$trustPolicy.authority_signer_thumbprint).Replace(' ','').ToUpperInvariant()) {
        throw 'SIGNING_AUTHORITY_SIGNER_NOT_TRUSTED'
    }
    $authority = [Text.UTF8Encoding]::new($false,$true).GetString($authorityCms.ContentInfo.Content) | ConvertFrom-Json
    Assert-ExactPropertySet $authority @(
        'schema_version','status','release_candidate_signing_authorized','product','version',
        'predecessor_commit','predecessor_tag','wp15_origin_commit','wp15_origin_tag',
        'implementation_source_commit','implementation_source_tree','source_manifest_sha256','control_binding_id',
        'command_broker_identity_sha256','command_broker_status','command_broker_protocol','command_broker_executable_sha256',
        'python_executable_sha256','python_runtime_executable_sha256','dotnet_executable_sha256','locked_dependency_state_sha256','sign_tool_sha256',
        'certificate_thumbprint','not_before_utc','not_after_utc','A0_ACTIVATION_AUTHORIZED'
    ) 'SIGNING_AUTHORITY_SCHEMA_INVALID'
    $sourceManifestHash = (Get-FileHash -LiteralPath ([IO.Path]::Combine($metadataRoot,'SOURCE_MANIFEST.json')) -Algorithm SHA256).Hash.ToLowerInvariant()
    $now = [DateTimeOffset]::UtcNow
    if ($authority.schema_version -ne 'elba.release-signing-authority.v1' -or $authority.status -ne 'ACTIVE' -or
        -not $authority.release_candidate_signing_authorized -or $authority.product -ne 'ELBA WORLD V3 Control Center' -or
        $authority.version -ne $Version -or $authority.predecessor_commit -ne $PredecessorCommit -or
        $authority.predecessor_tag -ne $PredecessorTag -or $authority.source_manifest_sha256 -ne $sourceManifestHash -or
        $authority.wp15_origin_commit -ne $Wp15OriginCommit -or $authority.wp15_origin_tag -ne $Wp15OriginTag -or
        $authority.implementation_source_commit -ne $implementationSourceCommit -or
        $authority.implementation_source_tree -ne $implementationSourceTree -or
        $authority.control_binding_id -ne $bindingId -or $authority.command_broker_identity_sha256 -ne $brokerIdentityHash -or
        $authority.command_broker_status -ne $commandBrokerDescriptor.status -or
        $authority.command_broker_protocol -ne $commandBrokerDescriptor.protocol -or
        $authority.command_broker_executable_sha256 -ne $commandBrokerDescriptor.executable_sha256 -or
        $authority.python_executable_sha256 -ne $pythonToolHash -or
        $authority.python_runtime_executable_sha256 -ne $pythonRuntimeToolHash -or
        $authority.dotnet_executable_sha256 -ne $dotnetHash -or
        $authority.locked_dependency_state_sha256 -ne $dependencyStateIdentity -or
        $authority.sign_tool_sha256 -ne $actualSignToolHash -or
        ([string]$authority.certificate_thumbprint).Replace(' ','').ToUpperInvariant() -ne $thumbprint -or
        $now -lt [DateTimeOffset]::Parse([string]$authority.not_before_utc) -or $now -gt [DateTimeOffset]::Parse([string]$authority.not_after_utc) -or
        $authority.A0_ACTIVATION_AUTHORIZED) {
        throw 'SIGNING_AUTHORITY_CONTENT_INVALID'
    }
    $certificate = @(Get-ChildItem Cert:\CurrentUser\My, Cert:\LocalMachine\My -ErrorAction SilentlyContinue |
        Where-Object { $_.Thumbprint -eq $thumbprint -and $_.HasPrivateKey }) | Select-Object -First 1
    if (-not $certificate) { throw 'CODE_SIGNING_CERTIFICATE_NOT_FOUND' }
    $codeSigningEku = @($certificate.Extensions | Where-Object { $_.Oid.Value -eq '2.5.29.37' } | ForEach-Object { $_.EnhancedKeyUsages } |
        ForEach-Object { $_ } | Where-Object { $_.Value -eq '1.3.6.1.5.5.7.3.3' }).Count -gt 0
    if (-not $codeSigningEku -or $now.UtcDateTime -lt $certificate.NotBefore.ToUniversalTime() -or $now.UtcDateTime -gt $certificate.NotAfter.ToUniversalTime()) {
        throw 'CODE_SIGNING_CERTIFICATE_EKU_OR_VALIDITY_INVALID'
    }
    $applicationSignTargets = @(
        [IO.Path]::Combine($publish, $ApplicationExeName),
        [IO.Path]::Combine($publish, $ApplicationDllName)
    )
    foreach ($path in $applicationSignTargets) {
        if (-not [IO.File]::Exists($path)) { throw "APPLICATION_SIGN_TARGET_MISSING: $path" }
        & $signTool sign /sha1 $thumbprint /fd SHA256 /tr ([string]$trustPolicy.rfc3161_timestamp_url) /td SHA256 $path
        if ($LASTEXITCODE -ne 0) { throw "SIGNING_FAILED: $path" }
        & $signTool verify /pa /all $path
        if ($LASTEXITCODE -ne 0) { throw "SIGNATURE_VERIFICATION_FAILED: $path" }
        $signature = Get-AuthenticodeSignature -LiteralPath $path
        if ($signature.Status -ne 'Valid' -or -not $signature.SignerCertificate -or $signature.SignerCertificate.Thumbprint -ne $thumbprint) {
            throw "SIGNATURE_SIGNER_IDENTITY_INVALID: $path"
        }
    }
    $signatureStatus = 'AUTHENTICODE_AND_DETACHED_MANIFEST_SIGNED_VERIFIED'
    $signerChainStatus = 'VERIFIED'
    $releaseAcceptance = 'SIGNED_RELEASE_CANDIDATE_NOT_ACTIVATED'
    $releaseSignatureName = 'ELBA_WORLD_V3_CONTROL_CENTER_CANDIDATE_MANIFEST.json.p7s'
}
else {
    $blockingConditions.Add('BLOCKED_EXTERNAL_SIGNING_IDENTITY_AND_TOOL_REQUIRED')
}

if ($signatureStatus -eq 'AUTHENTICODE_AND_DETACHED_MANIFEST_SIGNED_VERIFIED') {
    $packageSmokeTrace = [IO.Path]::Combine($buildRoot, 'package-smoke-corehost-trace-post-sign.txt')
    $packageSmokeResult = Invoke-ControlCenterPackageSmoke $publish $controlRoot $runtimeModel "$Version+$implementationSourceCommit" $bindingId $schemaHash $routeHash $commandBrokerDescriptor.status $DotnetExecutable $packageSmokeTrace
    $packageSmokeOutputHash = $packageSmokeResult.output_sha256
    $packageSmokeTraceHash = $packageSmokeResult.trace_projection_sha256
    $applicationAssemblyHash = $packageSmokeResult.application_assembly_sha256
    Write-Json ([IO.Path]::Combine($metadataRoot, 'PACKAGE_SMOKE.json')) ([ordered]@{
        schema_version = '2.0.0'
        status = 'PASS'
        package_smoke_stdout_sha256 = $packageSmokeOutputHash
        corehost_trace_validation = 'PACKAGE_LOCAL_ONLY_NO_GLOBAL_RUNTIME_PATH'
        runtime_model = $runtimeModel
        global_runtime_resolution = $false
        application_assembly_sha256 = $applicationAssemblyHash
        control_binding_id = $bindingId
        command_broker_status = $commandBrokerDescriptor.status
        command_broker_identity_sha256 = $brokerIdentityHash
        packaged_candidate_build = $true
        view_registry_count = 12
        principal_view_count = 12
        control_host_started = $false
    })
}

$manifestName = $CandidateManifestName
$manifestPath = [IO.Path]::Combine($publish, $manifestName)
$members = @(Get-OrdinalFilePaths $publish | ForEach-Object {
    $file = [IO.FileInfo]::new($_)
    [ordered]@{
        path = Get-RelativePath $publish $_
        size = $file.Length
        sha256 = (Get-FileHash -LiteralPath $_ -Algorithm SHA256).Hash.ToLowerInvariant()
    }
})
$identityHash = Get-MemberIdentitySha256 $members
$wixDiscovered = $null -ne (Get-Command wix -CommandType Application -ErrorAction SilentlyContinue)
$manifest = [ordered]@{
    schema_version = '2.0.0'
    product = 'ELBA WORLD V3 Control Center'
    version = $Version
    candidate_id = "elba-control-center-v3-$identityHash"
    payload_binding_profile = 'ELBA_MEMBER_LIST_SHA256_V1'
    payload_sha256 = $identityHash
    signature_status = $signatureStatus
    signing_pipeline_status = $signingPipelineStatus
    signer_chain_status = $signerChainStatus
    release_signer_thumbprint = if ($signatureStatus -eq 'AUTHENTICODE_AND_DETACHED_MANIFEST_SIGNED_VERIFIED') { $thumbprint } else { $null }
    sign_tool_sha256 = if ($signatureStatus -eq 'AUTHENTICODE_AND_DETACHED_MANIFEST_SIGNED_VERIFIED') { $actualSignToolHash } else { $null }
    signing_authority_artifact_sha256 = if ($signatureStatus -eq 'AUTHENTICODE_AND_DETACHED_MANIFEST_SIGNED_VERIFIED') { $authorityHash } else { $null }
    release_signature = $releaseSignatureName
    release_acceptance = $releaseAcceptance
    release_eligible = ($signatureStatus -eq 'AUTHENTICODE_AND_DETACHED_MANIFEST_SIGNED_VERIFIED' -and
        $signerChainStatus -eq 'VERIFIED' -and $runtimeModel -eq 'SELF_CONTAINED_WIN_X64' -and $trustPolicy.status -eq 'ACTIVE')
    runtime_model = $runtimeModel
    self_contained = ($runtimeModel -eq 'SELF_CONTAINED_WIN_X64')
    functional_self_contained = $functionalSelfContained
    package_smoke_status = 'PASS'
    package_smoke_stdout_sha256 = $packageSmokeOutputHash
    package_smoke_global_runtime_resolution = $false
    installer_format = 'SIDE_BY_SIDE_HASH_BOUND_ZIP'
    wix_source_status = 'STATIC_SOURCE_TRACKED_NOT_COMPILED'
    wix_tool_discovery_status = if ($wixDiscovered) { 'DISCOVERED_NOT_EXECUTED' } else { 'NOT_FOUND_NOT_EXECUTED' }
    wix_tool_probe_status = 'NOT_EXECUTED_A0_AUTHORITY_ABSENT'
    msi_build_status = 'NOT_EXECUTED_A0_AUTHORITY_ABSENT'
    activation_gate = 'A0_ACTIVATION_AUTHORIZED'
    activation_gate_status = 'NOT_AUTHORIZED_IN_CURRENT_ROUND'
    activation_authorized = $false
    production_install_authorized = $false
    production_pointer_switch_authorized = $false
    side_by_side = $true
    predecessor_commit = $PredecessorCommit
    predecessor_tag = $PredecessorTag
    wp15_origin_commit = $Wp15OriginCommit
    wp15_origin_tag = $Wp15OriginTag
    implementation_source_commit = $implementationSourceCommit
    implementation_source_tree = $implementationSourceTree
    acceptance_tag = 'round2/wp16-control-center-complete'
    acceptance_tag_binding = 'FINAL_ACCEPTANCE_COMMIT_CONTAINS_THIS_EVIDENCE_NOT_A_BUILD_INPUT'
    control_binding_id = $bindingId
    command_broker_status = $commandBrokerDescriptor.status
    command_broker_identity_sha256 = $brokerIdentityHash
    packaged_candidate_build = $true
    python_build_executable_sha256 = $pythonToolHash
    python_runtime_executable_sha256 = $pythonRuntimeToolHash
    dotnet_build_executable_sha256 = $dotnetHash
    locked_dependency_state_sha256 = $dependencyStateIdentity
    toolchain_provenance_status = if ($signedBuildRequested) { 'EXTERNALLY_HASH_PINNED' } else { 'MEASURED_UNGOVERNED_DEVELOPMENT_INPUTS' }
    source_worktree_status = 'COMMITTED_TRACKED_CLEAN'
    protected_path_guard_status = 'PASS'
    protected_path_guard_baseline_sha256 = $protectedBaselineHash
    release_signing_trust_policy_sha256 = $trustPolicyHash
    release_signing_trust_policy_status = $trustPolicy.status
    python_runtime_identity_sha256 = $pythonRuntimeIdentity
    dotnet_runtime_identity_sha256 = $dotnetRuntimeIdentity
    control_module_origin_sha256 = $controlModuleHash
    ehs_module_origin_sha256 = $ehsModuleHash
    world_runtime_module_origin_sha256 = $worldRuntimeModuleHash
    blocking_conditions = $blockingConditions.ToArray()
    members = $members
}
Write-Json $manifestPath $manifest

$releaseSignaturePath = $null
if ($releaseSignatureName) {
    Add-Type -AssemblyName System.Security
    $content = [Security.Cryptography.Pkcs.ContentInfo]::new([IO.File]::ReadAllBytes($manifestPath))
    $cms = [Security.Cryptography.Pkcs.SignedCms]::new($content, $false)
    $signer = [Security.Cryptography.Pkcs.CmsSigner]::new($certificate)
    $signer.IncludeOption = [Security.Cryptography.X509Certificates.X509IncludeOption]::WholeChain
    $cms.ComputeSignature($signer)
    $releaseSignaturePath = [IO.Path]::Combine($publish, $releaseSignatureName)
    [IO.File]::WriteAllBytes($releaseSignaturePath, $cms.Encode())
    $verification = [Security.Cryptography.Pkcs.SignedCms]::new()
    $verification.Decode([IO.File]::ReadAllBytes($releaseSignaturePath))
    $verification.CheckSignature($false)
    if ($verification.SignerInfos.Count -ne 1 -or $verification.SignerInfos[0].Certificate.Thumbprint -ne $thumbprint -or
        (ConvertTo-Sha256Hex $verification.ContentInfo.Content) -ne (Get-FileHash -LiteralPath $manifestPath -Algorithm SHA256).Hash.ToLowerInvariant()) {
        throw 'DETACHED_MANIFEST_SIGNER_OR_CONTENT_INVALID'
    }
}

$zipPath = [IO.Path]::Combine($candidateRoot, "ELBA_WORLD_V3_CONTROL_CENTER_${Version}_$identityHash.zip")
Assert-SafeBoundaryPath $candidateRoot $zipPath 'CANDIDATE_ARCHIVE_BOUNDARY_INVALID' -Strict | Out-Null
if ([IO.File]::Exists($zipPath) -or [IO.File]::Exists("$zipPath.sha256")) { throw 'IMMUTABLE_CANDIDATE_ALREADY_EXISTS' }
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$zipTemporary = [IO.Path]::Combine($candidateRoot, "z-$([Guid]::NewGuid().ToString('N')).tmp")
Assert-SafeBoundaryPath $candidateRoot $zipTemporary 'CANDIDATE_TEMPORARY_BOUNDARY_INVALID' -Strict | Out-Null
$zipStream = [IO.File]::Open($zipTemporary, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::None)
try {
    $archive = [IO.Compression.ZipArchive]::new($zipStream, [IO.Compression.ZipArchiveMode]::Create, $false)
    try {
        foreach ($path in (Get-OrdinalFilePaths $publish)) {
            $relative = Get-RelativePath $publish $path
            $entry = $archive.CreateEntry($relative, [IO.Compression.CompressionLevel]::Optimal)
            $entry.LastWriteTime = [DateTimeOffset]::new(1980, 1, 1, 0, 0, 0, [TimeSpan]::Zero)
            $input = [IO.File]::OpenRead($path)
            $output = $entry.Open()
            try { $input.CopyTo($output) } finally { $output.Dispose(); $input.Dispose() }
        }
    } finally { $archive.Dispose() }
} finally { $zipStream.Dispose() }
Assert-SafeBoundaryPath $candidateRoot $zipTemporary 'CANDIDATE_TEMPORARY_BOUNDARY_CHANGED' -Strict | Out-Null
[IO.File]::Move($zipTemporary, $zipPath)
Assert-SafeBoundaryPath $candidateRoot $zipPath 'CANDIDATE_ARCHIVE_BOUNDARY_CHANGED' -Strict | Out-Null

$zipHash = (Get-FileHash -LiteralPath $zipPath -Algorithm SHA256).Hash.ToLowerInvariant()
$sidecarTemporary = [IO.Path]::Combine($candidateRoot, "h-$([Guid]::NewGuid().ToString('N')).tmp")
Assert-SafeBoundaryPath $candidateRoot $sidecarTemporary 'CANDIDATE_SIDECAR_TEMPORARY_BOUNDARY_INVALID' -Strict | Out-Null
[IO.File]::WriteAllText($sidecarTemporary, "$zipHash  $([IO.Path]::GetFileName($zipPath))" + [Environment]::NewLine, [Text.UTF8Encoding]::new($false))
[IO.File]::Move($sidecarTemporary, "$zipPath.sha256")
Assert-SafeBoundaryPath $candidateRoot "$zipPath.sha256" 'CANDIDATE_SIDECAR_BOUNDARY_CHANGED' -Strict | Out-Null
$finalSourceStatus = @(& git -c "safe.directory=$workspace" -C $workspace status --porcelain=v1 --untracked-files=all -- @sourceScopes)
if ($LASTEXITCODE -ne 0 -or $finalSourceStatus.Count -ne 0) { throw 'SOURCE_WORKTREE_DRIFTED_DURING_BUILD' }
$manifestHash = (Get-FileHash -LiteralPath $manifestPath -Algorithm SHA256).Hash.ToLowerInvariant()
$protectedGuardFinal=Invoke-ProtectedPathGuard $workspace $PythonExecutable $protectedBaseline $protectedVerifier
$receipt = [ordered]@{
    schema_version = '2.0.0'
    evidence_kind = 'CONTROL_CENTER_BUILD'
    status = 'PASS_WITH_EXTERNAL_RELEASE_BLOCKERS'
    product = $manifest.product
    component_version = $Version
    configuration = $Configuration
    predecessor_commit = $PredecessorCommit
    predecessor_tag = $PredecessorTag
    wp15_origin_commit = $Wp15OriginCommit
    wp15_origin_tag = $Wp15OriginTag
    implementation_source_commit = $implementationSourceCommit
    implementation_source_tree = $implementationSourceTree
    acceptance_tag = 'round2/wp16-control-center-complete'
    acceptance_tag_binding = 'FINAL_ACCEPTANCE_COMMIT_CONTAINS_THIS_EVIDENCE_NOT_A_BUILD_INPUT'
    candidate_id = $manifest.candidate_id
    payload_sha256 = $manifest.payload_sha256
    candidate_manifest_sha256 = $manifestHash
    candidate_sha256 = $zipHash
    candidate_path = Get-RelativePath $workspace $zipPath
    publish_root = Get-RelativePath $workspace $publish
    signature_status = $signatureStatus
    signing_pipeline_status = $signingPipelineStatus
    signer_chain_status = $signerChainStatus
    release_acceptance = $releaseAcceptance
    release_eligible = $manifest.release_eligible
    activation_gate_status = 'NOT_AUTHORIZED_IN_CURRENT_ROUND'
    activation_authorized = $false
    production_write = $false
    deterministic_archive_metadata = $true
    clean_build_root = 'MEASURED_EMPTY_BEFORE_BUILD'
    clean_candidate_root = 'MEASURED_EMPTY_BEFORE_BUILD'
    source_worktree_status = 'COMMITTED_TRACKED_CLEAN'
    protected_path_guard_status = 'PASS_BEFORE_PAYLOAD_AND_AFTER_ARCHIVE'
    protected_path_guard_baseline_sha256 = $protectedBaselineHash
    protected_path_guard_before_output_sha256 = $protectedGuardBefore.output_sha256
    protected_path_guard_after_payload_output_sha256 = $protectedGuardAfterPayload.output_sha256
    protected_path_guard_final_output_sha256 = $protectedGuardFinal.output_sha256
    member_count = $members.Count
    archive_member_count = $members.Count + 1 + $(if ($releaseSignatureName) { 1 } else { 0 })
    runtime_model = $runtimeModel
    self_contained = $manifest.self_contained
    functional_self_contained = $manifest.functional_self_contained
    package_smoke_status = 'PASS'
    package_smoke_stdout_sha256 = $packageSmokeOutputHash
    package_smoke_corehost_trace_projection = 'ELBA_COREHOST_TRACE_PROJECTION_V1'
    package_smoke_corehost_trace_projection_sha256 = $packageSmokeTraceHash
    package_smoke_global_runtime_resolution = $false
    self_contained_attempt = $selfContainedAttempt
    msi_build_status = $manifest.msi_build_status
    wix_tool_probe_status = $manifest.wix_tool_probe_status
    control_binding_id = $bindingId
    command_broker_status = $commandBrokerDescriptor.status
    command_broker_identity_sha256 = $brokerIdentityHash
    control_module_origin_sha256 = $controlModuleHash
    ehs_module_origin_sha256 = $ehsModuleHash
    world_runtime_module_origin_sha256 = $worldRuntimeModuleHash
    python_dependency_sha256 = $pythonHash
    python_runtime_identity_sha256 = $pythonRuntimeIdentity
    dotnet_runtime_identity_sha256 = $dotnetRuntimeIdentity
    dotnet_executable_sha256 = $dotnetHash
    python_executable_sha256 = $pythonToolHash
    locked_dependency_state_sha256 = $dependencyStateIdentity
    toolchain_provenance_status = $manifest.toolchain_provenance_status
    schema_catalog_sha256 = $schemaHash
    route_catalog_sha256 = $routeHash
    bundled_modules = @('elba_control','elba_ehs','elba_world_runtime')
    runtime_bundles = @('APP_LOCAL_PYTHON_RUNTIME', $runtimeModel)
    release_signing_trust_policy_sha256 = $trustPolicyHash
    release_signing_trust_policy_status = $trustPolicy.status
    blocking_conditions = $blockingConditions.ToArray()
}
$receiptPath = [IO.Path]::Combine($evidenceRoot, 'control-center-build.json')
Write-Json $receiptPath $receipt

[pscustomobject]@{
    candidate = $zipPath
    publish_root = $publish
    sha256 = $zipHash
    candidate_id = $manifest.candidate_id
    signature_status = $signatureStatus
    release_acceptance = $releaseAcceptance
    activation_authorized = $false
    evidence = $receiptPath
}
