[CmdletBinding()]
param(
    [string]$WorkspaceRoot,
    [string]$CandidateZip,
    [string]$InstallerRoot,
    [string]$RehearsalRoot,
    [string]$ExpectedPredecessorCommit = 'acbc07e266adbb62281e6748fe21aa84b0451c0c',
    [string]$ExpectedPredecessorTag = 'round2/wp15-control-plane-integration-hardened',
    [string]$ExpectedWp15OriginCommit = '0e76b39ad6f93a1f51bd203f3d79816c02898247',
    [string]$ExpectedWp15OriginTag = 'round2/wp15-control-plane-complete',
    [string]$ExpectedImplementationSourceCommit,
    [string]$ExpectedImplementationSourceTree,
    [string]$ExternalTrustPolicyPath,
    [string]$ExternalTrustPolicySha256,
    [string]$ExternalSigningAuthorityPath,
    [string]$ExternalSigningAuthoritySha256,
    [ValidatePattern('^[0-9]+\.[0-9]+\.[0-9]+$')][string]$ExpectedVersion = '3.0.0'
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

$MaximumEntries = 20000
$MaximumMemberBytes = 134217728
$MaximumTotalBytes = 1073741824
$MaximumCompressionRatio = 250
$ManifestName = 'ELBA_WORLD_V3_CONTROL_CENTER_CANDIDATE_MANIFEST.json'
$ApplicationDllName = 'ElbaWorld.ControlCenter.V3.dll'
$ApplicationExeName = 'ElbaWorld.ControlCenter.V3.exe'
$SourceManifestSelectionPolicy = 'EXACT_GIT_COMMIT_EXPLICIT_ALLOWLIST_V1'

function ConvertTo-Sha256Hex([byte[]]$Bytes) {
    $algorithm = [Security.Cryptography.SHA256]::Create()
    try { return -join ($algorithm.ComputeHash($Bytes) | ForEach-Object { $_.ToString('x2') }) } finally { $algorithm.Dispose() }
}
function Get-StreamSha256Hex([IO.Stream]$Stream) {
    $algorithm = [Security.Cryptography.SHA256]::Create()
    try { return -join ($algorithm.ComputeHash($Stream) | ForEach-Object { $_.ToString('x2') }) } finally { $algorithm.Dispose() }
}
function ConvertTo-ExtendedLengthPath([string]$Path) {
    if ($Path.StartsWith('\\?\', [StringComparison]::Ordinal)) { return $Path }
    $fullPath = [IO.Path]::GetFullPath($Path)
    if ($fullPath.StartsWith('\\', [StringComparison]::Ordinal)) { return '\\?\UNC\' + $fullPath.Substring(2) }
    return '\\?\' + $fullPath
}
function Test-NativePathExists([string]$Path) {
    $nativePath = ConvertTo-ExtendedLengthPath $Path
    return ([IO.File]::Exists($nativePath) -or [IO.Directory]::Exists($nativePath))
}
function Get-NativePathAttributes([string]$Path) {
    return [IO.File]::GetAttributes((ConvertTo-ExtendedLengthPath $Path))
}
function ConvertFrom-Hex([string]$Value) {
    if ($Value -notmatch '^[0-9a-f]{64}$') { throw 'INVALID_SHA256' }
    [byte[]]$bytes = New-Object byte[] 32
    for ($index = 0; $index -lt 32; $index++) { $bytes[$index] = [Convert]::ToByte($Value.Substring($index * 2, 2), 16) }
    return $bytes
}
function Write-UInt32BigEndian([IO.Stream]$Stream, [uint32]$Value) {
    [byte[]]$bytes = [BitConverter]::GetBytes($Value)
    if ([BitConverter]::IsLittleEndian) { [Array]::Reverse($bytes) }
    $Stream.Write($bytes, 0, 4)
}
function Write-UInt64BigEndian([IO.Stream]$Stream, [uint64]$Value) {
    [byte[]]$bytes = [BitConverter]::GetBytes($Value)
    if ([BitConverter]::IsLittleEndian) { [Array]::Reverse($bytes) }
    $Stream.Write($bytes, 0, 8)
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
            $stream.Write($hash, 0, 32)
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
function Get-ModuleOriginSha256FromRows([object[]]$Rows, [string]$Prefix) {
    $selected = @(Sort-IdentityRowsOrdinal @($Rows | Where-Object {
        ([string]$_.path).StartsWith($Prefix, [StringComparison]::Ordinal) -and
        ([string]$_.path).EndsWith('.py', [StringComparison]::Ordinal)
    }))
    if ($selected.Count -eq 0) { throw "MODULE_PAYLOAD_EMPTY: $Prefix" }
    $stream = [IO.MemoryStream]::new()
    try {
        foreach ($row in $selected) {
            $relative = ([string]$row.path).Substring($Prefix.Length)
            [byte[]]$name = [Text.Encoding]::UTF8.GetBytes($relative)
            Write-UInt32BigEndian $stream ([uint32]$name.Length)
            $stream.Write($name, 0, $name.Length)
            [byte[]]$hash = ConvertFrom-Hex ([string]$row.sha256)
            $stream.Write($hash, 0, 32)
        }
        return ConvertTo-Sha256Hex $stream.ToArray()
    }
    finally { $stream.Dispose() }
}
function Get-PrefixedMemberIdentitySha256([object[]]$Rows, [string]$Prefix) {
    $selected = @(Sort-IdentityRowsOrdinal @($Rows |
        Where-Object { ([string]$_.path).StartsWith($Prefix, [StringComparison]::Ordinal) } |
        ForEach-Object { [ordered]@{ path=([string]$_.path).Substring($Prefix.Length); size=[int64]$_.size; sha256=[string]$_.sha256 } }
    ))
    if ($selected.Count -eq 0) { throw "RUNTIME_PAYLOAD_EMPTY: $Prefix" }
    return Get-MemberIdentitySha256 $selected
}
function Get-ValidatedIdentityRowsSha256([object[]]$Rows, [string[]]$ExpectedProperties, [string]$Reason) {
    $validated = [Collections.Generic.List[object]]::new()
    $previousPath = $null
    foreach ($row in @($Rows)) {
        Assert-ExactPropertyOrder $row $ExpectedProperties "${Reason}_ROW_SCHEMA_INVALID"
        $path = [string]$row.path
        Assert-SafeMemberName $path ([int64]$row.size) ([int64]$row.size) 0 ([DateTimeOffset]::new(1980,1,1,0,0,0,[TimeSpan]::Zero)) | Out-Null
        if ($previousPath -and [StringComparer]::Ordinal.Compare($previousPath,$path) -ge 0) { throw "${Reason}_ROW_ORDER_INVALID" }
        if (([string]$row.sha256) -notmatch '^[0-9a-f]{64}$' -or [int64]$row.size -lt 0) { throw "${Reason}_ROW_IDENTITY_INVALID" }
        $previousPath = $path
        $validated.Add([ordered]@{path=$path;size=[int64]$row.size;sha256=[string]$row.sha256})
    }
    if ($validated.Count -eq 0) { throw "${Reason}_ROWS_EMPTY" }
    return Get-MemberIdentitySha256 $validated.ToArray()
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
    if (-not (Test-IsWithin $rootFull $candidateFull) -or ($Strict -and $candidateFull.Equals($rootFull, [StringComparison]::OrdinalIgnoreCase))) { throw $Reason }
    $cursor = if (Test-NativePathExists $candidateFull) { $candidateFull } else { [IO.Path]::GetDirectoryName($candidateFull) }
    while ($cursor -and (Test-IsWithin $rootFull $cursor)) {
        if ((Test-NativePathExists $cursor) -and
            (((Get-NativePathAttributes $cursor) -band [IO.FileAttributes]::ReparsePoint) -ne 0)) { throw "${Reason}_REPARSE_POINT" }
        if ($cursor.Equals($rootFull, [StringComparison]::OrdinalIgnoreCase)) { break }
        $cursor = [IO.Path]::GetDirectoryName($cursor)
    }
    return $candidateFull
}
function Assert-CleanDirectory([string]$Root, [string]$Path, [string]$Reason) {
    Assert-SafeBoundaryPath $Root $Path $Reason -Strict | Out-Null
    if ([IO.Directory]::Exists($Path)) {
        if (@(Get-ChildItem -LiteralPath $Path -Force).Count -ne 0) { throw $Reason }
    }
    else { New-SafeDirectory $Root $Path "${Reason}_CREATE" }
    Assert-SafeBoundaryPath $Root $Path $Reason -Strict | Out-Null
}
function New-SafeDirectory([string]$Root, [string]$Path, [string]$Reason) {
    Assert-SafeBoundaryPath $Root $Path $Reason | Out-Null
    [IO.Directory]::CreateDirectory((ConvertTo-ExtendedLengthPath $Path)) | Out-Null
    Assert-SafeBoundaryPath $Root $Path "${Reason}_POST_CREATE" | Out-Null
    if (((Get-NativePathAttributes $Path) -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw "${Reason}_POST_CREATE_REPARSE_POINT" }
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
function Get-ExternallyPinnedFile([string]$Workspace, [string]$Path, [string]$ExpectedSha256, [string]$Reason) {
    $fullPath = Resolve-WorkspacePath $Workspace $Path
    if (Test-IsWithin $Workspace $fullPath) { throw 'EXTERNAL_TRUST_INPUT_MUST_BE_OUTSIDE_WORKSPACE' }
    if (-not [IO.File]::Exists($fullPath)) { throw $Reason }
    $cursor = $fullPath
    while ($cursor) {
        if (([IO.File]::Exists($cursor) -or [IO.Directory]::Exists($cursor)) -and
            (([IO.File]::GetAttributes($cursor) -band [IO.FileAttributes]::ReparsePoint) -ne 0)) {
            throw "${Reason}_REPARSE_POINT"
        }
        $parent = [IO.Path]::GetDirectoryName($cursor)
        if (-not $parent -or $parent.Equals($cursor, [StringComparison]::OrdinalIgnoreCase)) { break }
        $cursor = $parent
    }
    $stream = [IO.File]::Open($fullPath, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::Read)
    $memory = [IO.MemoryStream]::new()
    try { $stream.CopyTo($memory); $bytes = $memory.ToArray() }
    finally { $memory.Dispose(); $stream.Dispose() }
    $actualSha256 = ConvertTo-Sha256Hex $bytes
    if ($actualSha256 -ne $ExpectedSha256.ToLowerInvariant()) { throw "${Reason}_HASH_PIN_MISMATCH" }
    return [ordered]@{ path=$fullPath; sha256=$actualSha256; bytes=$bytes }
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
function Invoke-GitText([string]$Workspace, [string[]]$Arguments, [string]$Reason) {
    $start=[Diagnostics.ProcessStartInfo]::new();$start.FileName='git';$start.WorkingDirectory=$Workspace;$start.UseShellExecute=$false;$start.CreateNoWindow=$true;$start.RedirectStandardOutput=$true;$start.RedirectStandardError=$true
    Set-ProcessArguments $start (@('-c',"safe.directory=$Workspace") + $Arguments)
    $process=[Diagnostics.Process]::Start($start);if(-not$process){throw $Reason};$output=$process.StandardOutput.ReadToEnd();$errorText=$process.StandardError.ReadToEnd();$process.WaitForExit();$exitCode=$process.ExitCode;$process.Dispose()
    if($exitCode-ne0-or$errorText){throw $Reason};return $output
}
function Get-GitBlobIdentity([string]$Workspace,[string]$Commit,[string]$Relative) {
    $start=[Diagnostics.ProcessStartInfo]::new();$start.FileName='git';$start.WorkingDirectory=$Workspace;$start.UseShellExecute=$false;$start.CreateNoWindow=$true;$start.RedirectStandardOutput=$true;$start.RedirectStandardError=$true
    Set-ProcessArguments $start @('-c',"safe.directory=$Workspace",'cat-file','blob',"${Commit}:$Relative")
    $process=[Diagnostics.Process]::Start($start);if(-not$process){throw 'SOURCE_MANIFEST_GIT_BLOB_READ_FAILED'};$memory=[IO.MemoryStream]::new()
    try{$process.StandardOutput.BaseStream.CopyTo($memory);$errorText=$process.StandardError.ReadToEnd();$process.WaitForExit();if($process.ExitCode-ne0-or$errorText){throw "SOURCE_MANIFEST_GIT_BLOB_READ_FAILED: $Relative"};$bytes=$memory.ToArray();return [ordered]@{size=[int64]$bytes.Length;sha256=ConvertTo-Sha256Hex $bytes}}finally{$memory.Dispose();$process.Dispose()}
}
function Assert-SafeMemberName([string]$Name, [int64]$Length, [int64]$CompressedLength, [int]$ExternalAttributes, [DateTimeOffset]$Timestamp) {
    $normalized = $Name.Replace('\','/')
    if ([string]::IsNullOrWhiteSpace($normalized) -or $normalized.EndsWith('/') -or $normalized.Length -gt 512 -or
        $normalized -ne $normalized.Normalize([Text.NormalizationForm]::FormC)) { throw 'UNSAFE_ARCHIVE_MEMBER_NAME' }
    if ([IO.Path]::IsPathRooted($normalized) -or $normalized.StartsWith('/') -or $normalized -match '^[A-Za-z]:' -or
        $normalized.Contains(':') -or @($normalized.ToCharArray() | Where-Object { [char]::IsControl($_) }).Count -ne 0) { throw 'UNSAFE_ARCHIVE_MEMBER_NAME' }
    foreach ($segment in $normalized.Split('/')) {
        if ([string]::IsNullOrEmpty($segment) -or $segment -eq '.' -or $segment -eq '..' -or $segment.Length -gt 255) { throw 'UNSAFE_ARCHIVE_MEMBER_COMPONENT' }
        if ($segment.TrimEnd(' ','.') -ne $segment) { throw 'UNSAFE_ARCHIVE_TRAILING_DOT_OR_SPACE' }
        $baseName = ($segment -split '\.')[0]
        if ($baseName -match '^(?i:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])$') { throw 'UNSAFE_ARCHIVE_RESERVED_DEVICE_NAME' }
    }
    $unixKind = ($ExternalAttributes -shr 16) -band 0xF000
    $windowsAttributes = $ExternalAttributes -band 0xFFFF
    if ($unixKind -eq 0xA000 -or ($windowsAttributes -band 0x0400) -ne 0) { throw 'ARCHIVE_LINK_OR_REPARSE_MEMBER_PROHIBITED' }
    if ($Length -gt $MaximumMemberBytes) { throw 'ARCHIVE_MEMBER_TOO_LARGE' }
    if ($Length -gt 0 -and $CompressedLength -eq 0) { throw 'ARCHIVE_COMPRESSION_RATIO_EXCEEDED' }
    if ($Length -gt 1048576 -and ($Length / [Math]::Max(1, $CompressedLength)) -gt $MaximumCompressionRatio) { throw 'ARCHIVE_COMPRESSION_RATIO_EXCEEDED' }
    if ($Timestamp.Year -ne 1980) { throw 'NONDETERMINISTIC_ARCHIVE_TIMESTAMP' }
    return $normalized
}
function Read-EntryBytes([IO.Compression.ZipArchiveEntry]$Entry) {
    $input = $Entry.Open()
    $memory = [IO.MemoryStream]::new()
    try { $input.CopyTo($memory); return $memory.ToArray() }
    finally { $memory.Dispose(); $input.Dispose() }
}
function Write-JsonAtomic([string]$Path, [object]$Value, [int]$Depth = 14) {
    [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($Path)) | Out-Null
    $temporary = "$Path.tmp-$([Guid]::NewGuid().ToString('N'))"
    [IO.File]::WriteAllText($temporary, ($Value | ConvertTo-Json -Depth $Depth), [Text.UTF8Encoding]::new($false))
    if ([IO.File]::Exists($Path)) {
        # Windows PowerShell 5.1 rejects a null backup path for File.Replace on
        # substituted drives.  Keep the replacement atomic by using a unique
        # same-directory backup, then remove only that function-owned backup.
        $backup = "$Path.bak-$([Guid]::NewGuid().ToString('N'))"
        [IO.File]::Replace($temporary, $Path, $backup)
        [IO.File]::Delete($backup)
    }
    else { [IO.File]::Move($temporary, $Path) }
}
function Write-PointerAtomic([string]$Path, [Collections.IDictionary]$Value) { Write-JsonAtomic $Path $Value 8 }
function Assert-NoReparseTree([string]$Root) {
    $pending = [Collections.Generic.Stack[string]]::new()
    $pending.Push([IO.Path]::GetFullPath($Root))
    while ($pending.Count -ne 0) {
        $directory = $pending.Pop()
        foreach ($item in [IO.DirectoryInfo]::new((ConvertTo-ExtendedLengthPath $directory)).EnumerateFileSystemInfos()) {
            if (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'DELETE_REPARSE_POINT_PROHIBITED' }
            if (($item.Attributes -band [IO.FileAttributes]::Directory) -ne 0) { $pending.Push($item.FullName) }
        }
    }
}
function Assert-SignedArchiveAuthenticode(
    [string]$Scratch,
    [string]$CandidateHash,
    [hashtable]$Entries,
    [hashtable]$Declared,
    [string]$SignerThumbprint
) {
    $verificationBase = [IO.Path]::Combine($Scratch, 'installer-authenticode-verification')
    New-SafeDirectory $Scratch $verificationBase 'AUTHENTICODE_VERIFICATION_ROOT_INVALID'
    $target = [IO.Path]::Combine($verificationBase, "$CandidateHash-$([Guid]::NewGuid().ToString('N'))")
    New-SafeDirectory $verificationBase $target 'AUTHENTICODE_VERIFICATION_TARGET_INVALID'
    try {
        foreach ($relative in @($ApplicationExeName,$ApplicationDllName)) {
            $key = $relative.ToLowerInvariant()
            if (-not $Entries.ContainsKey($key) -or -not $Declared.ContainsKey($key)) { throw "AUTHENTICODE_TARGET_MISSING: $relative" }
            $destination = [IO.Path]::Combine($target, $relative)
            Assert-SafeBoundaryPath $target $destination 'AUTHENTICODE_TARGET_BOUNDARY_INVALID' -Strict | Out-Null
            $input = $Entries[$key].Open()
            $output = [IO.File]::Open($destination, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::None)
            try { $input.CopyTo($output) } finally { $output.Dispose(); $input.Dispose() }
            Assert-SafeBoundaryPath $target $destination 'AUTHENTICODE_TARGET_BOUNDARY_CHANGED' -Strict | Out-Null
            if (([IO.FileInfo]::new($destination)).Length -ne $Declared[$key].size -or
                (Get-FileHash -LiteralPath $destination -Algorithm SHA256).Hash.ToLowerInvariant() -ne $Declared[$key].sha256) {
                throw "AUTHENTICODE_TARGET_INTEGRITY_INVALID: $relative"
            }
            $signature = Get-AuthenticodeSignature -LiteralPath $destination
            if ($signature.Status -ne 'Valid' -or -not $signature.SignerCertificate -or
                $signature.SignerCertificate.Thumbprint -ne $SignerThumbprint) {
                throw "AUTHENTICODE_SIGNATURE_INVALID: $relative"
            }
        }
    }
    finally {
        if ([IO.Directory]::Exists($target)) {
            Assert-SafeBoundaryPath $verificationBase $target 'AUTHENTICODE_DELETE_BOUNDARY_INVALID' -Strict | Out-Null
            Assert-NoReparseTree $target
            [IO.Directory]::Delete($target, $true)
        }
    }
    return 'VERIFIED_WITH_EXTERNAL_TRUST_ANCHOR'
}
function Get-NoFollowFiles([string]$Root) {
    $rootFull=[IO.Path]::GetFullPath($Root);$pending=[Collections.Generic.Stack[string]]::new();$files=[Collections.Generic.List[string]]::new();$pending.Push($rootFull)
    while($pending.Count-ne0){$directory=$pending.Pop();Assert-SafeBoundaryPath $rootFull $directory 'INSTALLER_ENUMERATION_BOUNDARY_INVALID'|Out-Null
        foreach ($item in [IO.DirectoryInfo]::new($directory).EnumerateFileSystemInfos()) {
            if(($item.Attributes-band[IO.FileAttributes]::ReparsePoint)-ne0){throw 'INSTALLER_ENUMERATION_REPARSE_POINT'}
            if($item-is[IO.DirectoryInfo]){$pending.Push($item.FullName)}elseif($item-is[IO.FileInfo]){$files.Add($item.FullName)}
        }}
    return $files.ToArray()
}
function Invoke-ExtractedPackageSmoke([string]$Target, [string]$TracePath, [object]$Manifest, [object]$Binding) {
    $start = [Diagnostics.ProcessStartInfo]::new()
    $start.UseShellExecute = $false
    $start.CreateNoWindow = $true
    $start.RedirectStandardOutput = $true
    $start.RedirectStandardError = $true
    $start.WorkingDirectory = $Target
    if ($Manifest.runtime_model -eq 'APP_LOCAL_FRAMEWORK_BUNDLE') {
        $start.FileName = [IO.Path]::Combine($Target, 'runtime', 'dotnet', 'dotnet.exe')
        Set-ProcessArguments $start @([IO.Path]::Combine($Target, 'ElbaWorld.ControlCenter.V3.dll'),'--package-smoke',[IO.Path]::Combine($Target, 'control', 'control-runtime-binding.json'))
    }
    elseif ($Manifest.runtime_model -eq 'SELF_CONTAINED_WIN_X64') {
        $start.FileName = [IO.Path]::Combine($Target, 'ElbaWorld.ControlCenter.V3.exe')
        Set-ProcessArguments $start @('--package-smoke',[IO.Path]::Combine($Target, 'control', 'control-runtime-binding.json'))
    }
    else { throw 'PACKAGE_SMOKE_RUNTIME_MODEL_INVALID' }
    $start.Environment.Clear()
    $systemRoot = [Environment]::GetEnvironmentVariable('SystemRoot')
    if ($systemRoot) {
        $start.Environment['SystemRoot'] = $systemRoot
        $start.Environment['WINDIR'] = $systemRoot
    }
    if ($Manifest.runtime_model -eq 'APP_LOCAL_FRAMEWORK_BUNDLE') {
        $start.Environment['DOTNET_ROOT'] = [IO.Path]::Combine($Target, 'runtime', 'dotnet')
        $start.Environment['DOTNET_MULTILEVEL_LOOKUP'] = '0'
    }
    $start.Environment['COREHOST_TRACE'] = '1'
    $start.Environment['COREHOST_TRACEFILE'] = $TracePath
    $process = [Diagnostics.Process]::Start($start)
    if (-not $process) { throw 'EXTRACTED_PACKAGE_SMOKE_START_FAILED' }
    $outputTask = $process.StandardOutput.ReadToEndAsync(); $errorTask = $process.StandardError.ReadToEndAsync()
    if (-not $process.WaitForExit(30000)) { try { $process.Kill() } catch { }; throw 'EXTRACTED_PACKAGE_SMOKE_TIMEOUT' }
    $output = $outputTask.GetAwaiter().GetResult().Trim(); $errorText = $errorTask.GetAwaiter().GetResult(); $exitCode = $process.ExitCode; $process.Dispose()
    if ($exitCode -ne 0 -or $errorText -or [string]::IsNullOrWhiteSpace($output)) { throw 'EXTRACTED_PACKAGE_SMOKE_PROCESS_FAILED' }
    if ($output.Contains("`n") -or $output.Contains("`r")) { throw 'EXTRACTED_PACKAGE_SMOKE_STDOUT_NOT_SINGLE_JSON' }
    try { $document = $output | ConvertFrom-Json } catch { throw 'EXTRACTED_PACKAGE_SMOKE_JSON_INVALID' }
    if ($null -eq $document) { throw 'EXTRACTED_PACKAGE_SMOKE_JSON_INVALID' }
    $assemblyHash = (Get-FileHash -LiteralPath ([IO.Path]::Combine($Target, 'ElbaWorld.ControlCenter.V3.dll')) -Algorithm SHA256).Hash.ToLowerInvariant()
    $expectedApplicationVersion = "$($Manifest.version)+$($Manifest.implementation_source_commit)"
    $cultures = @($document.localization_cultures | Sort-Object) -join '|'
    if ($document.schema_version -ne 'elba.control-center.package-smoke.v1' -or
        $document.status -ne 'PASS' -or $document.application_assembly_sha256 -ne $assemblyHash -or
        -not $document.packaged_candidate_build -or
        $document.application_version -ne $expectedApplicationVersion -or -not $document.process_path_inside_package -or
        $document.actual_schema_manifest_sha256 -ne $Binding.schema_catalog_sha256 -or
        $document.expected_schema_manifest_sha256 -ne $Binding.schema_catalog_sha256 -or
        $document.actual_route_catalog_sha256 -ne $Binding.route_catalog_sha256 -or
        $document.expected_route_catalog_sha256 -ne $Binding.route_catalog_sha256 -or
        $document.control_binding_id -ne $Binding.binding_id -or $document.view_registry_count -ne 12 -or
        $document.principal_view_count -ne 12 -or $document.ui_resource_count -lt 12 -or
        $document.bootstrap_mode -ne 'HEADLESS_NO_WINDOW' -or $document.control_host_started -or $cultures -ne 'en-US|zh-CN') {
        throw 'EXTRACTED_PACKAGE_SMOKE_IDENTITY_OR_RESOURCE_INVALID'
    }
    $outputHash = ConvertTo-Sha256Hex ([Text.Encoding]::UTF8.GetBytes($output))
    if ($outputHash -ne $Manifest.package_smoke_stdout_sha256) { throw 'EXTRACTED_PACKAGE_SMOKE_OUTPUT_DRIFT' }
    if (-not [IO.File]::Exists($TracePath)) { throw 'EXTRACTED_PACKAGE_SMOKE_COREHOST_TRACE_MISSING' }
    $trace = [IO.File]::ReadAllText($TracePath)
    $expectedRuntime = if ($Manifest.runtime_model -eq 'APP_LOCAL_FRAMEWORK_BUNDLE') { [IO.Path]::Combine($Target, 'runtime', 'dotnet') } else { $Target }
    $ambientDotnet = Get-Command dotnet -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    $ambientRoot = if ($ambientDotnet) { [IO.Path]::GetDirectoryName($ambientDotnet.Source) } else { $null }
    if ($trace.IndexOf($expectedRuntime, [StringComparison]::OrdinalIgnoreCase) -lt 0 -or
        ($Manifest.runtime_model -eq 'APP_LOCAL_FRAMEWORK_BUNDLE' -and $ambientRoot -and
            $trace.IndexOf($ambientRoot, [StringComparison]::OrdinalIgnoreCase) -ge 0)) {
        throw 'EXTRACTED_PACKAGE_SMOKE_GLOBAL_RUNTIME_RESOLUTION_DETECTED'
    }
    return [ordered]@{ status='PASS'; stdout_sha256=$outputHash; corehost_trace_projection_sha256=(Get-CorehostTraceProjectionSha256 -TraceText $trace -PackageRoot $Target); global_runtime_resolution=$false }
}

if (-not $WorkspaceRoot) { $WorkspaceRoot = [IO.Path]::Combine($PSScriptRoot, '..', '..') }
$workspace = [IO.Path]::GetFullPath($WorkspaceRoot)
$scratch = [IO.Path]::Combine($workspace, 'runtime', 'scratch')
if (-not [IO.File]::Exists([IO.Path]::Combine($workspace, 'WORKSPACE_POLICY.md'))) { throw 'WORKSPACE_POLICY_MISSING' }
Assert-SafeBoundaryPath $workspace $scratch 'SCRATCH_BOUNDARY_INVALID' -Strict | Out-Null
$externalTrustInputs=@($ExternalTrustPolicyPath,$ExternalTrustPolicySha256,$ExternalSigningAuthorityPath,$ExternalSigningAuthoritySha256)
if(@($externalTrustInputs|Where-Object{-not[string]::IsNullOrWhiteSpace($_)}).Count-notin@(0,$externalTrustInputs.Count)){throw 'EXTERNAL_TRUST_INPUTS_MUST_BE_SUPPLIED_TOGETHER'}
foreach($expectedHash in @($ExternalTrustPolicySha256,$ExternalSigningAuthoritySha256)){if($expectedHash-and$expectedHash-notmatch'^[0-9a-fA-F]{64}$'){throw 'EXTERNAL_TRUST_HASH_PIN_INVALID'}}
$externalTrustInputsSupplied = @($externalTrustInputs | Where-Object { -not [string]::IsNullOrWhiteSpace($_) }).Count -eq $externalTrustInputs.Count
if ($CandidateZip -and $InstallerRoot) { throw 'CANDIDATE_ZIP_AND_INSTALLER_ROOT_ARE_MUTUALLY_EXCLUSIVE' }
if ($InstallerRoot) {
    $installer = Resolve-WorkspacePath $workspace $InstallerRoot
    Assert-SafeBoundaryPath $scratch $installer 'INSTALLER_ROOT_MUST_BE_UNDER_RUNTIME_SCRATCH' -Strict | Out-Null
    $candidates = @(Get-NoFollowFiles $installer|Where-Object{[IO.Path]::GetExtension($_)-eq'.zip'}|ForEach-Object{[IO.FileInfo]::new($_)})
    if ($candidates.Count -ne 1) { throw "INSTALLER_ROOT_MUST_CONTAIN_EXACTLY_ONE_ZIP: $($candidates.Count)" }
    $CandidateZip = $candidates[0].FullName
}
if (-not $CandidateZip) { throw 'CANDIDATE_ZIP_OR_INSTALLER_ROOT_REQUIRED' }
$candidate = Resolve-WorkspacePath $workspace $CandidateZip
Assert-SafeBoundaryPath $scratch $candidate 'CANDIDATE_OUTSIDE_RUNTIME_SCRATCH' -Strict | Out-Null
if (-not [IO.File]::Exists($candidate)) { throw 'CANDIDATE_NOT_FOUND' }
$sidecar = "$candidate.sha256"
Assert-SafeBoundaryPath $scratch $sidecar 'CANDIDATE_SIDECAR_OUTSIDE_RUNTIME_SCRATCH' -Strict | Out-Null
if (-not [IO.File]::Exists($sidecar)) { throw 'CANDIDATE_SIDECAR_MISSING' }
$sidecarText = [IO.File]::ReadAllText($sidecar, [Text.UTF8Encoding]::new($false, $true)).Trim()

Add-Type -AssemblyName System.IO.Compression
$candidateStream = [IO.File]::Open($candidate, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::Read)
$archive = $null
try {
    $candidateHash = Get-StreamSha256Hex $candidateStream
    $candidateStream.Position = 0
    $expectedSidecar = "^$candidateHash\s{2}$([regex]::Escape([IO.Path]::GetFileName($candidate)))$"
    if ($sidecarText -notmatch $expectedSidecar) { throw 'CANDIDATE_SIDECAR_HASH_MISMATCH' }
    $archive = [IO.Compression.ZipArchive]::new($candidateStream, [IO.Compression.ZipArchiveMode]::Read, $true)
    if ($archive.Entries.Count -gt $MaximumEntries) { throw 'ARCHIVE_ENTRY_COUNT_EXCEEDED' }
    $entries = @{}
    [uint64]$totalBytes = 0
    $previousArchiveName=$null
    foreach ($entry in $archive.Entries) {
        $name = Assert-SafeMemberName $entry.FullName $entry.Length $entry.CompressedLength $entry.ExternalAttributes $entry.LastWriteTime
        if($previousArchiveName-and[StringComparer]::Ordinal.Compare($previousArchiveName,$name)-ge0){throw 'ARCHIVE_MEMBER_ORDER_INVALID'}
        $previousArchiveName=$name
        $key = $name.ToLowerInvariant()
        if ($entries.ContainsKey($key)) { throw 'DUPLICATE_ARCHIVE_MEMBER' }
        $entries[$key] = $entry
        $totalBytes += [uint64]$entry.Length
        if ($totalBytes -gt $MaximumTotalBytes) { throw 'ARCHIVE_TOTAL_SIZE_EXCEEDED' }
    }
    $manifestKey = $ManifestName.ToLowerInvariant()
    if (-not $entries.ContainsKey($manifestKey)) { throw 'CANDIDATE_MANIFEST_MISSING' }
    [byte[]]$manifestBytes = Read-EntryBytes $entries[$manifestKey]
    try {
        $manifestText = [Text.UTF8Encoding]::new($false, $true).GetString($manifestBytes)
        $manifest = $manifestText | ConvertFrom-Json
    }
    catch { throw 'CANDIDATE_MANIFEST_JSON_INVALID' }
    if ($manifest.schema_version -ne '2.0.0' -or $manifest.product -ne 'ELBA WORLD V3 Control Center' -or -not $manifest.side_by_side) { throw 'CANDIDATE_IDENTITY_INVALID' }
    if ($manifest.version -ne $ExpectedVersion) { throw 'COMPONENT_VERSION_DRIFT' }
    if ($manifest.predecessor_commit -ne $ExpectedPredecessorCommit -or $manifest.predecessor_tag -ne $ExpectedPredecessorTag) { throw 'WP15_PREDECESSOR_BINDING_MISMATCH' }
    if ($manifest.wp15_origin_commit -ne $ExpectedWp15OriginCommit -or $manifest.wp15_origin_tag -ne $ExpectedWp15OriginTag) { throw 'WP15_ORIGIN_ANCESTRY_BINDING_MISMATCH' }
    if(([string]$manifest.implementation_source_commit)-notmatch'^[0-9a-f]{40}$'-or([string]$manifest.implementation_source_tree)-notmatch'^[0-9a-f]{40}$'-or
        ($ExpectedImplementationSourceCommit-and$manifest.implementation_source_commit-ne$ExpectedImplementationSourceCommit)-or
        ($ExpectedImplementationSourceTree-and$manifest.implementation_source_tree-ne$ExpectedImplementationSourceTree)-or
        $manifest.acceptance_tag-ne'round2/wp16-control-center-complete'-or
        $manifest.acceptance_tag_binding-ne'FINAL_ACCEPTANCE_COMMIT_CONTAINS_THIS_EVIDENCE_NOT_A_BUILD_INPUT'){throw 'WP16_IMPLEMENTATION_SOURCE_BINDING_MISMATCH'}
    $resolvedSourceTree=(& git -c "safe.directory=$workspace" -C $workspace rev-parse "$($manifest.implementation_source_commit)^{tree}" 2>$null).Trim()
    if($LASTEXITCODE-ne0-or$resolvedSourceTree-ne$manifest.implementation_source_tree){throw 'WP16_IMPLEMENTATION_SOURCE_GIT_OBJECT_UNAVAILABLE'}
    $resolvedPredecessor=(& git -c "safe.directory=$workspace" -C $workspace rev-parse --verify "$ExpectedPredecessorTag^{commit}" 2>$null).Trim()
    $resolvedOrigin=(& git -c "safe.directory=$workspace" -C $workspace rev-parse --verify "$ExpectedWp15OriginTag^{commit}" 2>$null).Trim()
    if($LASTEXITCODE-ne0-or$resolvedPredecessor-ne$ExpectedPredecessorCommit-or$resolvedOrigin-ne$ExpectedWp15OriginCommit){throw 'WP15_CHECKPOINT_TAG_BINDING_MISMATCH'}
    & git -c "safe.directory=$workspace" -C $workspace merge-base --is-ancestor $ExpectedWp15OriginCommit $ExpectedPredecessorCommit
    if($LASTEXITCODE-ne0){throw 'WP15_ORIGIN_NOT_ANCESTOR_OF_PREDECESSOR'}
    & git -c "safe.directory=$workspace" -C $workspace merge-base --is-ancestor $ExpectedPredecessorCommit ([string]$manifest.implementation_source_commit)
    if($LASTEXITCODE-ne0){throw 'WP15_PREDECESSOR_NOT_ANCESTOR_OF_IMPLEMENTATION_SOURCE'}
    if ($manifest.activation_authorized -or $manifest.production_install_authorized -or $manifest.production_pointer_switch_authorized) { throw 'CANDIDATE_MUST_NOT_SELF_AUTHORIZE_ACTIVATION' }
    if ($manifest.activation_gate_status -ne 'NOT_AUTHORIZED_IN_CURRENT_ROUND') { throw 'A0_GATE_STATUS_INVALID' }
    if ($manifest.payload_binding_profile -ne 'ELBA_MEMBER_LIST_SHA256_V1') { throw 'PAYLOAD_BINDING_PROFILE_INVALID' }

    $declared = @{}
    $verifiedRows = [Collections.Generic.List[object]]::new()
    $previousPath = $null
    foreach ($member in @($manifest.members)) {
        $path = [string]$member.path
        Assert-SafeMemberName $path ([int64]$member.size) ([int64]$member.size) 0 ([DateTimeOffset]::new(1980,1,1,0,0,0,[TimeSpan]::Zero)) | Out-Null
        if ($previousPath -and [StringComparer]::Ordinal.Compare($previousPath, $path) -ge 0) { throw 'MANIFEST_MEMBER_ORDER_INVALID' }
        $previousPath = $path
        $key = $path.ToLowerInvariant()
        if ($declared.ContainsKey($key) -or $key -eq $manifestKey -or $key.EndsWith('.p7s')) { throw 'DUPLICATE_OR_RESERVED_MANIFEST_MEMBER' }
        if (-not $entries.ContainsKey($key)) { throw "DECLARED_MEMBER_MISSING: $path" }
        if (([string]$member.sha256) -notmatch '^[0-9a-f]{64}$') { throw "MEMBER_SHA256_INVALID: $path" }
        $stream = $entries[$key].Open()
        try { $actual = Get-StreamSha256Hex $stream } finally { $stream.Dispose() }
        if ($actual -ne [string]$member.sha256 -or $entries[$key].Length -ne [int64]$member.size) { throw "MEMBER_INTEGRITY_INVALID: $path" }
        $row = [ordered]@{ path = $path; size = [int64]$member.size; sha256 = $actual }
        $verifiedRows.Add($row)
        $declared[$key] = $row
    }
    $payload = Get-MemberIdentitySha256 $verifiedRows.ToArray()
    if ($manifest.payload_sha256 -ne $payload -or $manifest.candidate_id -ne "elba-control-center-v3-$payload") { throw 'MANIFEST_INTERNAL_PAYLOAD_BINDING_MISMATCH' }
    $canonicalCandidateName = "ELBA_WORLD_V3_CONTROL_CENTER_$($manifest.version)_$payload.zip"
    if (-not [IO.Path]::GetFileName($candidate).Equals($canonicalCandidateName,[StringComparison]::Ordinal)) { throw 'CANDIDATE_FILENAME_INVALID' }
    foreach ($required in @(
        'ElbaWorld.ControlCenter.V3.dll', 'control/control-runtime-binding.json', 'control/python/elba_control/__init__.py',
        'control/python/elba_ehs/__init__.py', 'control/python/elba_world_runtime/__init__.py',
        'release-metadata/SOURCE_MANIFEST.json', 'release-metadata/SBOM.cdx.json',
        'release-metadata/BUILD_PROVENANCE.json', 'release-metadata/PROTOCOL_COMPATIBILITY_MATRIX.json',
        'release-metadata/RUNTIME_BUNDLE_MANIFEST.json', 'release-metadata/ROLLBACK_METADATA.json',
        'release-metadata/PACKAGE_SMOKE.json', 'release-metadata/PROTECTED_PATH_GUARD.json',
        'release-metadata/RELEASE_SIGNING_TRUST_POLICY.json', 'release-metadata/THIRD_PARTY_NOTICES.md'
    )) {
        if (-not $declared.ContainsKey($required.ToLowerInvariant())) { throw "REQUIRED_RELEASE_MEMBER_MISSING: $required" }
    }

    try { $sourceManifest = [Text.UTF8Encoding]::new($false,$true).GetString((Read-EntryBytes $entries['release-metadata/source_manifest.json'])) | ConvertFrom-Json }
    catch { throw 'SOURCE_MANIFEST_JSON_INVALID' }
    Assert-ExactPropertyOrder $sourceManifest @(
        'schema_version','predecessor_commit','predecessor_tag','wp15_origin_commit','wp15_origin_tag',
        'implementation_source_commit','implementation_source_tree','acceptance_tag','acceptance_tag_binding',
        'selection_policy','sources'
    ) 'SOURCE_MANIFEST_SCHEMA_INVALID'
    if($sourceManifest.schema_version-ne'2.0.0'-or$sourceManifest.predecessor_commit-ne$ExpectedPredecessorCommit-or
        $sourceManifest.predecessor_tag-ne$ExpectedPredecessorTag-or$sourceManifest.wp15_origin_commit-ne$ExpectedWp15OriginCommit-or
        $sourceManifest.wp15_origin_tag-ne$ExpectedWp15OriginTag-or$sourceManifest.implementation_source_commit-ne$manifest.implementation_source_commit-or
        $sourceManifest.implementation_source_tree-ne$manifest.implementation_source_tree-or$sourceManifest.acceptance_tag-ne$manifest.acceptance_tag-or
        $sourceManifest.acceptance_tag_binding-ne$manifest.acceptance_tag_binding-or$sourceManifest.selection_policy-ne$SourceManifestSelectionPolicy){throw 'SOURCE_MANIFEST_BINDING_INVALID'}
    $sourceScopes=@('Directory.Build.props','Directory.Packages.props','global.json','pyproject.toml','uv.lock','src/dotnet/ElbaWorld.ControlCenter/src/ElbaWorld.ControlCenter','src/python/elba_control','src/python/elba_ehs','src/python/elba_world_runtime','contracts/v3','packaging/windows')
    $gitArguments = [Collections.Generic.List[string]]::new()
    foreach ($argument in @('ls-tree','-r','-z','--name-only',[string]$manifest.implementation_source_commit,'--')) {
        $gitArguments.Add($argument)
    }
    foreach ($scope in $sourceScopes) { $gitArguments.Add($scope) }
    $gitTreeText=Invoke-GitText $workspace $gitArguments.ToArray() 'SOURCE_MANIFEST_GIT_TREE_ENUMERATION_FAILED'
    [string[]]$expectedSourcePaths=@($gitTreeText.Split([char]0,[StringSplitOptions]::RemoveEmptyEntries)|ForEach-Object{$_.Replace('\','/')}|Where-Object{Test-InSourceManifestAllowlist $_})
    [Array]::Sort($expectedSourcePaths,[StringComparer]::Ordinal)
    $sourceRows=@($sourceManifest.sources)
    if($sourceRows.Count-ne$expectedSourcePaths.Count){throw 'SOURCE_MANIFEST_ALLOWLIST_CLOSURE_INVALID'}
    for($index=0;$index-lt$sourceRows.Count;$index++){
        $row=$sourceRows[$index];Assert-ExactPropertyOrder $row @('path','size','sha256') 'SOURCE_MANIFEST_ROW_SCHEMA_INVALID'
        $relative=[string]$row.path
        if(-not$relative.Equals($expectedSourcePaths[$index],[StringComparison]::Ordinal)-or-not(Test-InSourceManifestAllowlist $relative)-or
            ([string]$row.sha256)-notmatch'^[0-9a-f]{64}$'-or[int64]$row.size-lt0){throw 'SOURCE_MANIFEST_ALLOWLIST_CLOSURE_INVALID'}
        $gitIdentity=Get-GitBlobIdentity $workspace ([string]$manifest.implementation_source_commit) $relative
        if([int64]$row.size-ne$gitIdentity.size-or[string]$row.sha256-ne$gitIdentity.sha256){throw "SOURCE_MANIFEST_GIT_COMMIT_CONTENT_MISMATCH: $relative"}
    }
    $currentVerifierCommit = (& git -c "safe.directory=$workspace" -C $workspace rev-parse HEAD).Trim()
    $currentVerifierTree = (& git -c "safe.directory=$workspace" -C $workspace rev-parse 'HEAD^{tree}').Trim()
    if ($LASTEXITCODE -ne 0 -or $currentVerifierCommit -notmatch '^[0-9a-f]{40}$' -or
        $currentVerifierTree -notmatch '^[0-9a-f]{40}$') { throw 'CURRENT_VERIFIER_SOURCE_IDENTITY_INVALID' }
    & git -c "safe.directory=$workspace" -C $workspace merge-base --is-ancestor ([string]$manifest.implementation_source_commit) $currentVerifierCommit
    if ($LASTEXITCODE -ne 0) { throw 'CANDIDATE_SOURCE_NOT_ANCESTOR_OF_CURRENT_VERIFIER' }
    & git -c "safe.directory=$workspace" -C $workspace diff --quiet ([string]$manifest.implementation_source_commit) $currentVerifierCommit -- @sourceScopes
    if ($LASTEXITCODE -ne 0) { throw 'CANDIDATE_SOURCE_DIFFERS_FROM_CURRENT_VERIFIER_SURFACE' }
    $corehostTraceProjectionObject = "$($manifest.implementation_source_commit):packaging/windows/corehost_trace_projection.ps1"
    $corehostTraceProjectionSource = Invoke-GitText $workspace @('cat-file','blob',$corehostTraceProjectionObject) 'COREHOST_TRACE_PROJECTION_GIT_BLOB_LOAD_FAILED'
    if ([string]::IsNullOrWhiteSpace($corehostTraceProjectionSource)) { throw 'COREHOST_TRACE_PROJECTION_GIT_BLOB_EMPTY' }
    . ([ScriptBlock]::Create($corehostTraceProjectionSource))
    if (-not (Get-Command Get-CorehostTraceProjectionSha256 -CommandType Function -ErrorAction SilentlyContinue)) { throw 'COREHOST_TRACE_PROJECTION_FUNCTION_MISSING' }

    $bindingBytes = Read-EntryBytes $entries['control/control-runtime-binding.json']
    try { $binding = [Text.UTF8Encoding]::new($false, $true).GetString($bindingBytes) | ConvertFrom-Json }
    catch { throw 'CONTROL_RUNTIME_BINDING_INVALID' }
    Assert-ExactPropertyOrder $binding @(
        'schema_version','binding_id','component_version','predecessor_commit','predecessor_tag','wp15_origin_commit','wp15_origin_tag',
        'implementation_source_commit','implementation_source_tree','python_executable','python_sha256','python_runtime_identity_sha256',
        'dotnet_runtime_identity_sha256','python_source_root','control_module_origin_sha256','ehs_module_origin_sha256',
        'world_runtime_module_origin_sha256','schema_catalog','schema_catalog_sha256','route_catalog','route_catalog_sha256',
        'contract_version','required_capabilities','command_broker','authority_effect','profile'
    ) 'CONTROL_RUNTIME_BINDING_SCHEMA_INVALID'
    foreach ($relativeField in @('python_executable','python_source_root','schema_catalog','route_catalog')) {
        $value = [string]$binding.$relativeField
        if ([string]::IsNullOrWhiteSpace($value) -or [IO.Path]::IsPathRooted($value) -or $value.Contains(':') -or
            $value.Replace('\','/').Split('/') -contains '..') { throw 'CONTROL_RUNTIME_BINDING_PATH_INVALID' }
    }
    foreach ($field in @('python_sha256','python_runtime_identity_sha256','dotnet_runtime_identity_sha256','control_module_origin_sha256','ehs_module_origin_sha256','world_runtime_module_origin_sha256','schema_catalog_sha256','route_catalog_sha256','binding_id')) {
        if (([string]$binding.$field) -notmatch '^[0-9a-f]{64}$') { throw "CONTROL_RUNTIME_BINDING_HASH_INVALID: $field" }
    }
    $routeKey = "control/$(([string]$binding.route_catalog).Replace('\','/'))".ToLowerInvariant()
    try { $routeDocument = [Text.UTF8Encoding]::new($false,$true).GetString((Read-EntryBytes $entries[$routeKey])) | ConvertFrom-Json }
    catch { throw 'CONTROL_ROUTE_CATALOG_JSON_INVALID' }
    [string[]]$expectedCapabilities = @($routeDocument.routes | ForEach-Object {
        $property = $_.PSObject.Properties['capability']
        if ($property -and -not [string]::IsNullOrWhiteSpace([string]$property.Value)) { [string]$property.Value }
    } | Select-Object -Unique)
    [Array]::Sort($expectedCapabilities, [StringComparer]::Ordinal)
    [string[]]$actualCapabilities = @($binding.required_capabilities | ForEach-Object { [string]$_ })
    if ($binding.contract_version -ne $routeDocument.contract_version -or $actualCapabilities.Count -ne $expectedCapabilities.Count -or
        $actualCapabilities.Count -ne 0) {
        throw 'CONTROL_RUNTIME_CAPABILITY_CLOSURE_INVALID'
    }
    for ($index = 0; $index -lt $expectedCapabilities.Count; $index++) {
        if ([string]::IsNullOrWhiteSpace($actualCapabilities[$index]) -or
            -not $actualCapabilities[$index].Equals($expectedCapabilities[$index], [StringComparison]::Ordinal)) {
            throw 'CONTROL_RUNTIME_CAPABILITY_CLOSURE_INVALID'
        }
    }
    Assert-ExactPropertyOrder $binding.command_broker @(
        'status','protocol','executable','executable_sha256','credentials_embedded','authority_requirement'
    ) 'COMMAND_BROKER_DESCRIPTOR_SCHEMA_INVALID'
    if ($binding.command_broker.credentials_embedded -or
        $binding.command_broker.authority_requirement -ne 'SIGNED_PACKAGE_ACTIVE_RELEASE_TRUST_POLICY') { throw 'COMMAND_BROKER_DESCRIPTOR_INVALID' }
    $brokerProvisioned = $binding.command_broker.status -eq 'PROVISIONED_PACKAGE_BOUND_EXTERNAL_CREDENTIALS'
    if ($brokerProvisioned) {
        if ($binding.command_broker.protocol -ne 'ELBA_COMMAND_DRAFT_BROKER/1' -or
            ([string]$binding.command_broker.executable_sha256) -notmatch '^[0-9a-f]{64}$') { throw 'COMMAND_BROKER_DESCRIPTOR_INVALID' }
        $brokerRelative = [string]$binding.command_broker.executable
        if ([string]::IsNullOrWhiteSpace($brokerRelative) -or [IO.Path]::IsPathRooted($brokerRelative) -or $brokerRelative.Contains(':') -or
            $brokerRelative.Replace('\','/').Split('/') -contains '..') { throw 'COMMAND_BROKER_PATH_INVALID' }
        $brokerMemberKey = "control/$($brokerRelative.Replace('\','/'))".ToLowerInvariant()
        if (-not $declared.ContainsKey($brokerMemberKey) -or
            $declared[$brokerMemberKey].sha256 -ne $binding.command_broker.executable_sha256) { throw 'COMMAND_BROKER_MEMBER_BINDING_INVALID' }
    }
    elseif ($binding.command_broker.status -ne 'UNPROVISIONED_EXTERNAL_AUTHENTICATION_BINDING_REQUIRED' -or
        $null -ne $binding.command_broker.protocol -or $null -ne $binding.command_broker.executable -or
        $null -ne $binding.command_broker.executable_sha256) { throw 'COMMAND_BROKER_DESCRIPTOR_INVALID' }
    $bindingPathKey = "control/$(([string]$binding.python_executable).Replace('\','/'))".ToLowerInvariant()
    if (-not $declared.ContainsKey($bindingPathKey) -or $declared[$bindingPathKey].sha256 -ne $binding.python_sha256) { throw 'PACKAGED_PYTHON_BINDING_INVALID' }
    $schemaKey = "control/$(([string]$binding.schema_catalog).Replace('\','/'))".ToLowerInvariant()
    if (-not $declared.ContainsKey($schemaKey) -or $declared[$schemaKey].sha256 -ne $binding.schema_catalog_sha256 -or
        -not $declared.ContainsKey($routeKey) -or $declared[$routeKey].sha256 -ne $binding.route_catalog_sha256) { throw 'CONTROL_CATALOG_BINDING_INVALID' }
    if ((Get-ModuleOriginSha256FromRows $verifiedRows.ToArray() 'control/python/elba_control/') -ne $binding.control_module_origin_sha256 -or
        (Get-ModuleOriginSha256FromRows $verifiedRows.ToArray() 'control/python/elba_ehs/') -ne $binding.ehs_module_origin_sha256 -or
        (Get-ModuleOriginSha256FromRows $verifiedRows.ToArray() 'control/python/elba_world_runtime/') -ne $binding.world_runtime_module_origin_sha256) { throw 'CONTROL_MODULE_ORIGIN_BINDING_INVALID' }
    if ((Get-PrefixedMemberIdentitySha256 $verifiedRows.ToArray() 'control/runtime/python/') -ne $binding.python_runtime_identity_sha256) { throw 'PYTHON_RUNTIME_IDENTITY_INVALID' }
    if ($manifest.runtime_model -eq 'APP_LOCAL_FRAMEWORK_BUNDLE' -and
        (Get-PrefixedMemberIdentitySha256 $verifiedRows.ToArray() 'runtime/dotnet/') -ne $binding.dotnet_runtime_identity_sha256) { throw 'DOTNET_RUNTIME_IDENTITY_INVALID' }
    if ($binding.schema_version -ne '1.3.0' -or $binding.component_version-ne$manifest.version-or
        $binding.python_executable-ne'runtime/python/python.exe'-or$binding.python_source_root-ne'python'-or
        $binding.schema_catalog-ne'contracts/v3/schema_catalog.json'-or$binding.route_catalog-ne'contracts/v3/protocol/route-catalog.json'-or
        $binding.authority_effect-ne'NONE'-or$binding.profile-ne'NONOFFICIAL_DEVELOPMENT'-or
        $binding.predecessor_commit -ne $ExpectedPredecessorCommit -or
        $binding.predecessor_tag -ne $ExpectedPredecessorTag -or $binding.wp15_origin_commit -ne $ExpectedWp15OriginCommit -or
        $binding.wp15_origin_tag -ne $ExpectedWp15OriginTag-or$binding.implementation_source_commit-ne$manifest.implementation_source_commit-or
        $binding.implementation_source_tree-ne$manifest.implementation_source_tree) { throw 'CONTROL_RUNTIME_PREDECESSOR_BINDING_INVALID' }
    $brokerBindingMaterial = "$($binding.command_broker.status)|$($binding.command_broker.protocol)|$($binding.command_broker.executable)|$($binding.command_broker.executable_sha256)|$($binding.command_broker.credentials_embedded)|$($binding.command_broker.authority_requirement)"
    $brokerIdentityHash = ConvertTo-Sha256Hex ([Text.Encoding]::UTF8.GetBytes($brokerBindingMaterial))
    $bindingMaterial = @(
        $binding.schema_version, $binding.component_version, $binding.contract_version,
        $binding.predecessor_commit, $binding.predecessor_tag, $binding.wp15_origin_commit, $binding.wp15_origin_tag,
        $binding.implementation_source_commit, $binding.implementation_source_tree,
        $binding.python_executable, $binding.python_sha256, $binding.python_runtime_identity_sha256,
        $binding.dotnet_runtime_identity_sha256, $binding.python_source_root,
        $binding.control_module_origin_sha256, $binding.ehs_module_origin_sha256, $binding.world_runtime_module_origin_sha256,
        $binding.schema_catalog, $binding.schema_catalog_sha256, $binding.route_catalog, $binding.route_catalog_sha256,
        $actualCapabilities.Count.ToString([Globalization.CultureInfo]::InvariantCulture),
        $brokerBindingMaterial, $binding.authority_effect, $binding.profile
    ) -join '|'
    if ((ConvertTo-Sha256Hex ([Text.Encoding]::UTF8.GetBytes($bindingMaterial))) -ne $binding.binding_id -or
        $manifest.control_binding_id -ne $binding.binding_id -or $manifest.command_broker_status -ne $binding.command_broker.status -or
        $manifest.command_broker_identity_sha256 -ne $brokerIdentityHash -or -not $manifest.packaged_candidate_build) { throw 'CONTROL_BINDING_ID_INVALID' }
    try { $packagedSmokeEvidence = [Text.UTF8Encoding]::new($false,$true).GetString((Read-EntryBytes $entries['release-metadata/package_smoke.json'])) | ConvertFrom-Json }
    catch { throw 'PACKAGE_SMOKE_EVIDENCE_INVALID' }
    Assert-ExactPropertyOrder $packagedSmokeEvidence @(
        'schema_version','status','package_smoke_stdout_sha256','corehost_trace_validation','runtime_model',
        'global_runtime_resolution','application_assembly_sha256','control_binding_id','command_broker_status',
        'command_broker_identity_sha256','packaged_candidate_build','view_registry_count','principal_view_count','control_host_started'
    ) 'PACKAGE_SMOKE_EVIDENCE_SCHEMA_INVALID'
    if ($packagedSmokeEvidence.schema_version -ne '2.0.0' -or $packagedSmokeEvidence.status -ne 'PASS' -or
        $packagedSmokeEvidence.package_smoke_stdout_sha256 -ne $manifest.package_smoke_stdout_sha256 -or
        $packagedSmokeEvidence.corehost_trace_validation -ne 'PACKAGE_LOCAL_ONLY_NO_GLOBAL_RUNTIME_PATH' -or
        $packagedSmokeEvidence.runtime_model -ne $manifest.runtime_model -or $packagedSmokeEvidence.control_binding_id -ne $binding.binding_id -or
        $packagedSmokeEvidence.application_assembly_sha256 -ne $declared[$ApplicationDllName.ToLowerInvariant()].sha256 -or
        $packagedSmokeEvidence.global_runtime_resolution -or $packagedSmokeEvidence.command_broker_status -ne $binding.command_broker.status -or
        $packagedSmokeEvidence.command_broker_identity_sha256 -ne $brokerIdentityHash -or -not $packagedSmokeEvidence.packaged_candidate_build -or
        $manifest.package_smoke_status -ne 'PASS' -or $manifest.package_smoke_global_runtime_resolution -or
        $manifest.command_broker_status -ne $binding.command_broker.status -or $packagedSmokeEvidence.view_registry_count -ne 12 -or
        $packagedSmokeEvidence.principal_view_count -ne 12 -or $packagedSmokeEvidence.control_host_started) { throw 'PACKAGE_SMOKE_EVIDENCE_BINDING_INVALID' }
    try { $runtimeBundle = [Text.UTF8Encoding]::new($false,$true).GetString((Read-EntryBytes $entries['release-metadata/runtime_bundle_manifest.json'])) | ConvertFrom-Json }
    catch { throw 'RUNTIME_BUNDLE_MANIFEST_INVALID' }
    Assert-ExactPropertyOrder $runtimeBundle @(
        'schema_version','runtime_model','dotnet','python','dotnet_executable_sha256','python_executable_sha256','python_runtime_executable_sha256',
        'locked_dependency_state_sha256','locked_dependency_state_files','packaged_python_sha256','source_paths_embedded',
        'toolchain_provenance_status'
    ) 'RUNTIME_BUNDLE_MANIFEST_SCHEMA_INVALID'
    Assert-ExactPropertyOrder $runtimeBundle.python @('python_abi','bundle_kind','source_python_sha256','files') 'PYTHON_RUNTIME_BUNDLE_SCHEMA_INVALID'
    $pythonRuntimeManifestIdentity = Get-ValidatedIdentityRowsSha256 @($runtimeBundle.python.files) @(
        'path','size','sha256','authenticode_status','signer_thumbprint'
    ) 'PYTHON_RUNTIME_BUNDLE'
    $dependencyStateIdentity = Get-ValidatedIdentityRowsSha256 @($runtimeBundle.locked_dependency_state_files) @(
        'path','size','sha256'
    ) 'LOCKED_DEPENDENCY_STATE'
    $expectedToolchainStatus = if ($manifest.signature_status -eq 'AUTHENTICODE_AND_DETACHED_MANIFEST_SIGNED_VERIFIED') { 'EXTERNALLY_HASH_PINNED' } else { 'MEASURED_UNGOVERNED_DEVELOPMENT_INPUTS' }
    if ($runtimeBundle.schema_version -ne '2.0.0' -or $runtimeBundle.runtime_model -ne $manifest.runtime_model -or
        $runtimeBundle.python.bundle_kind -ne 'APP_LOCAL_PYTHON_RUNTIME' -or
        $runtimeBundle.python.source_python_sha256 -ne $manifest.python_runtime_executable_sha256 -or
        $runtimeBundle.python_executable_sha256 -ne $manifest.python_build_executable_sha256 -or
        $runtimeBundle.python_runtime_executable_sha256 -ne $manifest.python_runtime_executable_sha256 -or
        $runtimeBundle.dotnet_executable_sha256 -ne $manifest.dotnet_build_executable_sha256 -or
        $runtimeBundle.locked_dependency_state_sha256 -ne $manifest.locked_dependency_state_sha256 -or
        $dependencyStateIdentity -ne $manifest.locked_dependency_state_sha256 -or
        $runtimeBundle.packaged_python_sha256 -ne $manifest.python_runtime_executable_sha256 -or
        $binding.python_sha256 -ne $manifest.python_runtime_executable_sha256 -or
        $pythonRuntimeManifestIdentity -ne $binding.python_runtime_identity_sha256 -or
        $runtimeBundle.source_paths_embedded -or $runtimeBundle.toolchain_provenance_status -ne $expectedToolchainStatus -or
        $manifest.toolchain_provenance_status -ne $expectedToolchainStatus) { throw 'RUNTIME_OR_TOOLCHAIN_PROVENANCE_BINDING_INVALID' }
    if ($manifest.runtime_model -eq 'APP_LOCAL_FRAMEWORK_BUNDLE') {
        Assert-ExactPropertyOrder $runtimeBundle.dotnet @('runtime_version','bundle_kind','source_dotnet_sha256','files') 'DOTNET_RUNTIME_BUNDLE_SCHEMA_INVALID'
        $dotnetRuntimeManifestIdentity = Get-ValidatedIdentityRowsSha256 @($runtimeBundle.dotnet.files) @(
            'path','size','sha256','authenticode_status','signer_thumbprint'
        ) 'DOTNET_RUNTIME_BUNDLE'
        if ($runtimeBundle.dotnet.bundle_kind -ne 'APP_LOCAL_FRAMEWORK_BUNDLE' -or
            $runtimeBundle.dotnet.source_dotnet_sha256 -ne $manifest.dotnet_build_executable_sha256 -or
            $dotnetRuntimeManifestIdentity -ne $binding.dotnet_runtime_identity_sha256) { throw 'DOTNET_RUNTIME_PROVENANCE_BINDING_INVALID' }
    }
    elseif ($manifest.runtime_model -eq 'SELF_CONTAINED_WIN_X64') {
        if ($null -ne $runtimeBundle.dotnet -or $binding.dotnet_runtime_identity_sha256 -ne $manifest.dotnet_build_executable_sha256) {
            throw 'SELF_CONTAINED_DOTNET_RUNTIME_PROVENANCE_INVALID'
        }
    }
    else { throw 'RUNTIME_MODEL_INVALID' }
    try { $buildProvenance = [Text.UTF8Encoding]::new($false,$true).GetString((Read-EntryBytes $entries['release-metadata/build_provenance.json'])) | ConvertFrom-Json }
    catch { throw 'BUILD_PROVENANCE_INVALID' }
    Assert-ExactPropertyOrder $buildProvenance @(
        'schema_version','build_profile','configuration','deterministic','packaged_candidate_compile_time_marker','dotnet_sdk_version','dotnet_executable_sha256',
        'locked_dependency_state_sha256','python_executable_sha256','python_runtime_executable_sha256','toolchain_provenance_status','runtime_model',
        'self_contained_publish','app_local_framework_bundle','self_contained_attempt','self_contained_attempt_exit_code',
        'predecessor_commit','predecessor_tag','wp15_origin_commit','wp15_origin_tag','implementation_source_commit',
        'implementation_source_tree','write_boundaries','protected_inputs_modified','source_selection_policy'
    ) 'BUILD_PROVENANCE_SCHEMA_INVALID'
    if ($buildProvenance.schema_version -ne '2.0.0' -or $buildProvenance.build_profile -ne 'ROUND2_LOCKED_OFFLINE_NO_RESTORE' -or
        $buildProvenance.configuration -ne 'Release' -or -not $buildProvenance.deterministic -or
        -not $buildProvenance.packaged_candidate_compile_time_marker -or
        $buildProvenance.dotnet_executable_sha256 -ne $manifest.dotnet_build_executable_sha256 -or
        $buildProvenance.python_executable_sha256 -ne $manifest.python_build_executable_sha256 -or
        $buildProvenance.python_runtime_executable_sha256 -ne $manifest.python_runtime_executable_sha256 -or
        $buildProvenance.locked_dependency_state_sha256 -ne $manifest.locked_dependency_state_sha256 -or
        $buildProvenance.toolchain_provenance_status -ne $expectedToolchainStatus -or
        $buildProvenance.runtime_model -ne $manifest.runtime_model -or
        $buildProvenance.predecessor_commit -ne $ExpectedPredecessorCommit -or $buildProvenance.predecessor_tag -ne $ExpectedPredecessorTag -or
        $buildProvenance.wp15_origin_commit -ne $ExpectedWp15OriginCommit -or $buildProvenance.wp15_origin_tag -ne $ExpectedWp15OriginTag -or
        $buildProvenance.implementation_source_commit -ne $manifest.implementation_source_commit -or
        $buildProvenance.implementation_source_tree -ne $manifest.implementation_source_tree -or
        (@($buildProvenance.write_boundaries) -join '|') -ne 'runtime/scratch|evidence/builds' -or
        $buildProvenance.source_selection_policy -ne 'EXPLICIT_ALLOWLIST') { throw 'BUILD_PROVENANCE_BINDING_INVALID' }
    $protectedGuardKey='release-metadata/protected_path_guard.json'
    try{$protectedGuard=[Text.UTF8Encoding]::new($false,$true).GetString((Read-EntryBytes $entries[$protectedGuardKey]))|ConvertFrom-Json}catch{throw 'PROTECTED_PATH_GUARD_EVIDENCE_INVALID'}
    if($protectedGuard.schema_version-ne'2.0.0'-or$protectedGuard.status-ne'PASS'-or
        ([string]$protectedGuard.baseline_sha256)-notmatch'^[0-9a-f]{64}$'-or
        ([string]$protectedGuard.verifier_sha256)-notmatch'^[0-9a-f]{64}$'-or
        ([string]$protectedGuard.verifier_python_sha256)-notmatch'^[0-9a-f]{64}$'-or
        ([string]$protectedGuard.before_output_sha256)-notmatch'^[0-9a-f]{64}$'-or
        ([string]$protectedGuard.after_payload_output_sha256)-notmatch'^[0-9a-f]{64}$'-or
        @($protectedGuard.added).Count-ne0-or@($protectedGuard.removed).Count-ne0-or@($protectedGuard.changed).Count-ne0-or
        $manifest.protected_path_guard_status-ne'PASS'-or$manifest.protected_path_guard_baseline_sha256-ne$protectedGuard.baseline_sha256-or
        $manifest.source_worktree_status-ne'COMMITTED_TRACKED_CLEAN'){throw 'PROTECTED_OR_SOURCE_GUARD_BINDING_INVALID'}
    if($manifest.wix_source_status-ne'STATIC_SOURCE_TRACKED_NOT_COMPILED'-or
        $manifest.wix_tool_probe_status-ne'NOT_EXECUTED_A0_AUTHORITY_ABSENT'-or
        $manifest.wix_tool_discovery_status-notin@('DISCOVERED_NOT_EXECUTED','NOT_FOUND_NOT_EXECUTED')-or
        $manifest.msi_build_status-ne'NOT_EXECUTED_A0_AUTHORITY_ABSENT'){throw 'MSI_OR_WIX_EXECUTION_STATUS_INVALID'}

    $signatureName = [string]$manifest.release_signature
    $expectedCount = $declared.Count + 1
    $detachedSignature = $null
    $trustPolicyKey = 'release-metadata/release_signing_trust_policy.json'
    if ($declared[$trustPolicyKey].sha256 -ne $manifest.release_signing_trust_policy_sha256) { throw 'RELEASE_SIGNING_TRUST_POLICY_BINDING_INVALID' }
    try { $packagedTrustPolicy = [Text.UTF8Encoding]::new($false,$true).GetString((Read-EntryBytes $entries[$trustPolicyKey])) | ConvertFrom-Json }
    catch { throw 'RELEASE_SIGNING_TRUST_POLICY_INVALID' }
    Assert-ExactPropertyOrder $packagedTrustPolicy @(
        'schema_version','status','product','certificate_thumbprint','sign_tool_sha256','authority_artifact_sha256',
        'authority_signer_thumbprint','rfc3161_timestamp_url','release_candidate_signing_authorized',
        'A0_ACTIVATION_AUTHORIZED','authority_effect','reason'
    ) 'RELEASE_SIGNING_TRUST_POLICY_SCHEMA_INVALID'
    if ($packagedTrustPolicy.schema_version -ne 'elba.release-signing-trust-policy.v1' -or
        $packagedTrustPolicy.product -ne 'ELBA WORLD V3 Control Center' -or
        $packagedTrustPolicy.A0_ACTIVATION_AUTHORIZED -or $packagedTrustPolicy.authority_effect -ne 'NONE') {
        throw 'RELEASE_SIGNING_TRUST_POLICY_INVALID'
    }
    $authenticodeVerificationStatus = 'NOT_APPLICABLE_UNSIGNED_CANDIDATE'
    if ($manifest.signature_status -eq 'UNSIGNED_DEVELOPMENT_CANDIDATE') {
        if ($externalTrustInputsSupplied) { throw 'EXTERNAL_TRUST_INPUTS_NOT_APPLICABLE_TO_UNSIGNED_CANDIDATE' }
        if ($signatureName -or $manifest.release_signer_thumbprint -or $manifest.sign_tool_sha256 -or $manifest.signing_authority_artifact_sha256 -or
            $manifest.signer_chain_status -ne 'NOT_AVAILABLE' -or $manifest.release_eligible -or
            $manifest.release_acceptance -ne 'BLOCKED_EXTERNAL_SIGNING_IDENTITY_AND_TOOL_REQUIRED' -or $brokerProvisioned -or
            $manifest.signing_pipeline_status -ne 'IMPLEMENTED' -or $packagedTrustPolicy.status -ne 'EXTERNAL_AUTHORITY_NOT_PROVISIONED' -or
            $null -ne $packagedTrustPolicy.certificate_thumbprint -or $null -ne $packagedTrustPolicy.sign_tool_sha256 -or
            $null -ne $packagedTrustPolicy.authority_artifact_sha256 -or $null -ne $packagedTrustPolicy.authority_signer_thumbprint -or
            $null -ne $packagedTrustPolicy.rfc3161_timestamp_url -or $packagedTrustPolicy.release_candidate_signing_authorized) {
            throw 'UNSIGNED_RELEASE_STATUS_INCONSISTENT'
        }
    }
    elseif ($manifest.signature_status -eq 'AUTHENTICODE_AND_DETACHED_MANIFEST_SIGNED_VERIFIED') {
        if (-not $externalTrustInputsSupplied) { throw 'SIGNED_RELEASE_EXTERNAL_TRUST_REQUIRED' }
        if (-not $signatureName -or ([string]$manifest.release_signer_thumbprint) -notmatch '^[0-9A-F]{40}$' -or
            ([string]$manifest.sign_tool_sha256) -notmatch '^[0-9a-f]{64}$' -or
            ([string]$manifest.signing_authority_artifact_sha256) -notmatch '^[0-9a-f]{64}$' -or
            $manifest.signer_chain_status-ne'VERIFIED'-or$manifest.signing_pipeline_status-ne'IMPLEMENTED'-or
            -not$manifest.release_eligible-or$manifest.release_acceptance-ne'SIGNED_RELEASE_CANDIDATE_NOT_ACTIVATED'-or
            $manifest.runtime_model-ne'SELF_CONTAINED_WIN_X64'-or-not$manifest.self_contained-or-not$manifest.functional_self_contained-or
            $manifest.source_worktree_status-ne'COMMITTED_TRACKED_CLEAN'-or$manifest.protected_path_guard_status-ne'PASS') { throw 'SIGNED_RELEASE_PROVENANCE_INVALID' }
        $externalPolicyFile = Get-ExternallyPinnedFile $workspace $ExternalTrustPolicyPath $ExternalTrustPolicySha256 'EXTERNAL_RELEASE_TRUST_POLICY_INVALID'
        if ($externalPolicyFile.sha256 -ne $manifest.release_signing_trust_policy_sha256) { throw 'EXTERNAL_RELEASE_TRUST_POLICY_BINDING_MISMATCH' }
        try { $externalTrustPolicy = [Text.UTF8Encoding]::new($false,$true).GetString($externalPolicyFile.bytes) | ConvertFrom-Json }
        catch { throw 'EXTERNAL_RELEASE_TRUST_POLICY_JSON_INVALID' }
        Assert-ExactPropertyOrder $externalTrustPolicy @(
            'schema_version','status','product','certificate_thumbprint','sign_tool_sha256','authority_artifact_sha256',
            'authority_signer_thumbprint','rfc3161_timestamp_url','release_candidate_signing_authorized',
            'A0_ACTIVATION_AUTHORIZED','authority_effect','reason'
        ) 'EXTERNAL_RELEASE_TRUST_POLICY_SCHEMA_INVALID'
        if ($externalTrustPolicy.schema_version -ne 'elba.release-signing-trust-policy.v1' -or $externalTrustPolicy.status -ne 'ACTIVE' -or
            $externalTrustPolicy.product -ne 'ELBA WORLD V3 Control Center' -or
            $externalTrustPolicy.certificate_thumbprint -ne $manifest.release_signer_thumbprint -or
            $externalTrustPolicy.sign_tool_sha256 -ne $manifest.sign_tool_sha256 -or
            $externalTrustPolicy.authority_artifact_sha256 -ne $manifest.signing_authority_artifact_sha256 -or
            ([string]$externalTrustPolicy.authority_signer_thumbprint) -notmatch '^[0-9A-F]{40}$' -or
            [string]::IsNullOrWhiteSpace([string]$externalTrustPolicy.rfc3161_timestamp_url) -or
            -not $externalTrustPolicy.release_candidate_signing_authorized -or $externalTrustPolicy.A0_ACTIVATION_AUTHORIZED -or
            $externalTrustPolicy.authority_effect -ne 'NONE') { throw 'EXTERNAL_RELEASE_TRUST_POLICY_INVALID' }
        if ((ConvertTo-Sha256Hex (Read-EntryBytes $entries[$trustPolicyKey])) -ne $externalPolicyFile.sha256) {
            throw 'PACKAGED_AND_EXTERNAL_TRUST_POLICY_DIVERGED'
        }
        $authorityFile = Get-ExternallyPinnedFile $workspace $ExternalSigningAuthorityPath $ExternalSigningAuthoritySha256 'EXTERNAL_SIGNING_AUTHORITY_INVALID'
        if ($authorityFile.sha256 -ne $manifest.signing_authority_artifact_sha256 -or
            $authorityFile.sha256 -ne $externalTrustPolicy.authority_artifact_sha256) { throw 'EXTERNAL_SIGNING_AUTHORITY_BINDING_MISMATCH' }
        Add-Type -AssemblyName System.Security
        $authorityCms = [Security.Cryptography.Pkcs.SignedCms]::new()
        $authorityCms.Decode($authorityFile.bytes)
        $authorityCms.CheckSignature($false)
        if ($authorityCms.SignerInfos.Count -ne 1 -or
            $authorityCms.SignerInfos[0].Certificate.Thumbprint -ne $externalTrustPolicy.authority_signer_thumbprint) {
            throw 'EXTERNAL_SIGNING_AUTHORITY_SIGNER_INVALID'
        }
        try { $authority = [Text.UTF8Encoding]::new($false,$true).GetString($authorityCms.ContentInfo.Content) | ConvertFrom-Json }
        catch { throw 'EXTERNAL_SIGNING_AUTHORITY_CONTENT_INVALID' }
        Assert-ExactPropertySet $authority @(
            'schema_version','status','release_candidate_signing_authorized','product','version',
            'predecessor_commit','predecessor_tag','wp15_origin_commit','wp15_origin_tag',
            'implementation_source_commit','implementation_source_tree','source_manifest_sha256','control_binding_id',
            'command_broker_identity_sha256','command_broker_status','command_broker_protocol','command_broker_executable_sha256',
            'python_executable_sha256','python_runtime_executable_sha256','dotnet_executable_sha256','locked_dependency_state_sha256','sign_tool_sha256',
            'certificate_thumbprint','not_before_utc','not_after_utc','A0_ACTIVATION_AUTHORIZED'
        ) 'EXTERNAL_SIGNING_AUTHORITY_SCHEMA_INVALID'
        $sourceManifestSha256 = ConvertTo-Sha256Hex (Read-EntryBytes $entries['release-metadata/source_manifest.json'])
        try { $authorityNotBefore = [DateTimeOffset]::Parse([string]$authority.not_before_utc); $authorityNotAfter = [DateTimeOffset]::Parse([string]$authority.not_after_utc) }
        catch { throw 'EXTERNAL_SIGNING_AUTHORITY_VALIDITY_INVALID' }
        $now = [DateTimeOffset]::UtcNow
        if ($authority.schema_version -ne 'elba.release-signing-authority.v1' -or $authority.status -ne 'ACTIVE' -or
            -not $authority.release_candidate_signing_authorized -or $authority.product -ne 'ELBA WORLD V3 Control Center' -or
            $authority.version -ne $manifest.version -or $authority.predecessor_commit -ne $ExpectedPredecessorCommit -or
            $authority.predecessor_tag -ne $ExpectedPredecessorTag -or $authority.wp15_origin_commit -ne $ExpectedWp15OriginCommit -or
            $authority.wp15_origin_tag -ne $ExpectedWp15OriginTag -or
            $authority.implementation_source_commit -ne $manifest.implementation_source_commit -or
            $authority.implementation_source_tree -ne $manifest.implementation_source_tree -or
            $authority.source_manifest_sha256 -ne $sourceManifestSha256 -or $authority.control_binding_id -ne $binding.binding_id -or
            $authority.command_broker_identity_sha256 -ne $brokerIdentityHash -or
            $authority.command_broker_status -ne $binding.command_broker.status -or
            $authority.command_broker_protocol -ne $binding.command_broker.protocol -or
            $authority.command_broker_executable_sha256 -ne $binding.command_broker.executable_sha256 -or
            $authority.python_executable_sha256 -ne $manifest.python_build_executable_sha256 -or
            $authority.python_runtime_executable_sha256 -ne $manifest.python_runtime_executable_sha256 -or
            $authority.dotnet_executable_sha256 -ne $manifest.dotnet_build_executable_sha256 -or
            $authority.locked_dependency_state_sha256 -ne $manifest.locked_dependency_state_sha256 -or
            $authority.sign_tool_sha256 -ne $manifest.sign_tool_sha256 -or
            $authority.certificate_thumbprint -ne $manifest.release_signer_thumbprint -or
            $now -lt $authorityNotBefore -or $now -gt $authorityNotAfter -or $authority.A0_ACTIVATION_AUTHORIZED) {
            throw 'EXTERNAL_SIGNING_AUTHORITY_CONTENT_INVALID'
        }
        $signatureKey = $signatureName.ToLowerInvariant()
        if (-not $entries.ContainsKey($signatureKey)) { throw 'RELEASE_SIGNATURE_MISSING' }
        $expectedCount++
        $detachedSignature = Read-EntryBytes $entries[$signatureKey]
        $cms = [Security.Cryptography.Pkcs.SignedCms]::new()
        $cms.Decode($detachedSignature)
        $cms.CheckSignature($false)
        if ($cms.SignerInfos.Count -ne 1 -or $cms.SignerInfos[0].Certificate.Thumbprint -ne $manifest.release_signer_thumbprint -or
            (ConvertTo-Sha256Hex $cms.ContentInfo.Content) -ne (ConvertTo-Sha256Hex $manifestBytes)) { throw 'DETACHED_SIGNATURE_SIGNER_OR_CONTENT_INVALID' }
        if ($packagedTrustPolicy.status -ne 'ACTIVE' -or $packagedTrustPolicy.certificate_thumbprint -ne $manifest.release_signer_thumbprint -or
            $packagedTrustPolicy.sign_tool_sha256 -ne $manifest.sign_tool_sha256 -or
            $packagedTrustPolicy.authority_artifact_sha256 -ne $manifest.signing_authority_artifact_sha256 -or
            $packagedTrustPolicy.authority_signer_thumbprint -ne $externalTrustPolicy.authority_signer_thumbprint -or
            -not $packagedTrustPolicy.release_candidate_signing_authorized -or $packagedTrustPolicy.A0_ACTIVATION_AUTHORIZED) {
            throw 'SIGNED_RELEASE_TRUST_POLICY_MISMATCH'
        }
        $authenticodeVerificationStatus = Assert-SignedArchiveAuthenticode $scratch $candidateHash $entries $declared ([string]$manifest.release_signer_thumbprint)
    }
    else { throw 'SIGNATURE_STATUS_INVALID' }
    if ($entries.Count -ne $expectedCount) { throw 'UNDECLARED_ARCHIVE_MEMBER' }

    $rehearsalStatus = 'NOT_REQUESTED'
    $receiptPath = $null
    if ($RehearsalRoot) {
        $rehearsal = Resolve-WorkspacePath $workspace $RehearsalRoot
        Assert-CleanDirectory $scratch $rehearsal 'REHEARSAL_ROOT_NOT_CLEAN'
        $versions = [IO.Path]::Combine($rehearsal, 'versions')
        $baseline = [IO.Path]::Combine($versions, 'preexisting-side-by-side-fixture')
        $target = [IO.Path]::Combine($versions, [string]$manifest.version, $candidateHash)
        $pointer = [IO.Path]::Combine($rehearsal, 'current.json')
        foreach ($path in @($versions,$baseline,$target,$pointer)) { Assert-SafeBoundaryPath $rehearsal $path 'REHEARSAL_BOUNDARY_INVALID' -Strict | Out-Null }
        New-SafeDirectory $rehearsal $versions 'REHEARSAL_VERSIONS_ROOT_INVALID'
        New-SafeDirectory $versions $baseline 'REHEARSAL_BASELINE_ROOT_INVALID'
        [IO.File]::WriteAllText([IO.Path]::Combine($baseline, 'fixture.txt'), 'PREEXISTING_SIDE_BY_SIDE_FIXTURE', [Text.UTF8Encoding]::new($false))
        Write-PointerAtomic $pointer ([ordered]@{ candidate_id='preexisting-side-by-side-fixture'; scope='ISOLATED_REHEARSAL'; A0=$false })
        New-SafeDirectory $versions $target 'REHEARSAL_TARGET_ROOT_INVALID'
        foreach ($entry in $archive.Entries) {
            $relative = $entry.FullName.Replace('/', [IO.Path]::DirectorySeparatorChar)
            $destination = [IO.Path]::GetFullPath([IO.Path]::Combine($target, $relative))
            Assert-SafeBoundaryPath $target $destination 'EXTRACTION_BOUNDARY_INVALID' -Strict | Out-Null
            New-SafeDirectory $target ([IO.Path]::GetDirectoryName($destination)) 'EXTRACTION_DIRECTORY_INVALID'
            Assert-SafeBoundaryPath $target ([IO.Path]::GetDirectoryName($destination)) 'EXTRACTION_BOUNDARY_CHANGED' | Out-Null
            Assert-SafeBoundaryPath $target $destination 'EXTRACTION_BOUNDARY_CHANGED' -Strict | Out-Null
            $input = $entry.Open()
            $ioDestination = ConvertTo-ExtendedLengthPath $destination
            $output = [IO.File]::Open($ioDestination, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::None)
            try { $input.CopyTo($output) } finally { $output.Dispose(); $input.Dispose() }
            $key = $entry.FullName.ToLowerInvariant()
            $verificationStream = [IO.File]::Open($ioDestination, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::Read)
            try {
                $extractedLength = $verificationStream.Length
                $extractedHash = Get-StreamSha256Hex $verificationStream
            }
            finally { $verificationStream.Dispose() }
            if ($declared.ContainsKey($key)) {
                if ($extractedLength -ne $declared[$key].size -or $extractedHash -ne $declared[$key].sha256) { throw "EXTRACTED_MEMBER_INTEGRITY_INVALID: $($entry.FullName)" }
            }
            elseif ($key -eq $manifestKey) {
                if ($extractedHash -ne (ConvertTo-Sha256Hex $manifestBytes)) { throw 'EXTRACTED_MANIFEST_DRIFT' }
            }
            elseif ($signatureName -and $key -eq $signatureName.ToLowerInvariant()) {
                if ($extractedHash -ne (ConvertTo-Sha256Hex $detachedSignature)) { throw 'EXTRACTED_SIGNATURE_DRIFT' }
            }
            else { throw 'UNDECLARED_ARCHIVE_MEMBER' }
        }
        $extractedPackageSmoke = $null
        $archivePayloadExecution = 'NOT_EXECUTED_UNSIGNED_ARCHIVE'
        if ($manifest.signature_status -eq 'AUTHENTICODE_AND_DETACHED_MANIFEST_SIGNED_VERIFIED') {
            foreach ($relative in @($ApplicationExeName,$ApplicationDllName)) {
                $path = [IO.Path]::Combine($target, $relative)
                $signature = Get-AuthenticodeSignature -LiteralPath $path
                if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Thumbprint -ne $manifest.release_signer_thumbprint) { throw "EXTRACTED_AUTHENTICODE_INVALID: $relative" }
            }
            $packageSmokeTracePath = [IO.Path]::Combine($rehearsal, 'package-smoke-corehost-trace.txt')
            Assert-SafeBoundaryPath $rehearsal $packageSmokeTracePath 'PACKAGE_SMOKE_TRACE_BOUNDARY_INVALID' -Strict | Out-Null
            $extractedPackageSmoke = Invoke-ExtractedPackageSmoke $target $packageSmokeTracePath $manifest $binding
            $archivePayloadExecution = 'SIGNED_ARCHIVE_PACKAGE_SMOKE_PASS'
        }
        Write-PointerAtomic $pointer ([ordered]@{ candidate_id=$manifest.candidate_id; candidate_sha256=$candidateHash; scope='ISOLATED_REHEARSAL'; A0=$false })
        $installComplete = [IO.Directory]::Exists($target)
        Write-PointerAtomic $pointer ([ordered]@{ candidate_id='preexisting-side-by-side-fixture'; scope='ISOLATED_REHEARSAL'; rehearsal_only=$true; production_effect=$false; A0=$false })
        $rollbackComplete = (Get-Content -LiteralPath $pointer -Raw | ConvertFrom-Json).candidate_id -eq 'preexisting-side-by-side-fixture'
        foreach ($deleteTarget in @($target,$baseline)) {
            Assert-SafeBoundaryPath $rehearsal $deleteTarget 'DELETE_BOUNDARY_INVALID' -Strict | Out-Null
            if (([IO.File]::GetAttributes($deleteTarget) -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'DELETE_REPARSE_POINT_PROHIBITED' }
            Assert-NoReparseTree $deleteTarget
            [IO.Directory]::Delete((ConvertTo-ExtendedLengthPath $deleteTarget), $true)
        }
        [IO.File]::Delete($pointer)
        $uninstallComplete = -not [IO.Directory]::Exists($target)
        if (-not $installComplete -or -not $rollbackComplete -or -not $uninstallComplete) {
            throw 'INSTALL_ROLLBACK_UNINSTALL_REHEARSAL_INCOMPLETE'
        }
        $rehearsalStatus = 'INSTALL_ROLLBACK_UNINSTALL_VERIFIED'
        $evidenceRoot = [IO.Path]::Combine($workspace, 'evidence', 'builds')
        Assert-SafeBoundaryPath $workspace $evidenceRoot 'EVIDENCE_BOUNDARY_INVALID' -Strict | Out-Null
        New-SafeDirectory $workspace $evidenceRoot 'EVIDENCE_ROOT_INVALID'
        $receipt = [ordered]@{
            schema_version='2.0.0'; evidence_kind='CONTROL_CENTER_ISOLATED_INSTALL_REHEARSAL'; status='PASS'
            rehearsal_status=$rehearsalStatus
            predecessor_commit=$ExpectedPredecessorCommit; predecessor_tag=$ExpectedPredecessorTag
            wp15_origin_commit=$ExpectedWp15OriginCommit;wp15_origin_tag=$ExpectedWp15OriginTag
            implementation_source_commit=$manifest.implementation_source_commit;implementation_source_tree=$manifest.implementation_source_tree
            acceptance_tag=$manifest.acceptance_tag;acceptance_tag_binding=$manifest.acceptance_tag_binding
            candidate_id=$manifest.candidate_id; candidate_sha256=$candidateHash; candidate_manifest_sha256=(ConvertTo-Sha256Hex $manifestBytes)
            payload_sha256=$payload; component_version=$manifest.version
            install=if($installComplete){'PASS'}else{'FAIL'}; rollback=if($rollbackComplete){'PASS'}else{'FAIL'}; uninstall=if($uninstallComplete){'PASS'}else{'FAIL'}
            archive_ingress_validation='PASS'; manifest_internal_binding='PASS'; extracted_member_rehash='PASS'
            packaged_application_smoke=if($extractedPackageSmoke){'PASS_SIGNED_TRUSTED_ARCHIVE'}else{'NOT_EXECUTED_UNSIGNED_ARCHIVE'}
            archive_payload_execution=$archivePayloadExecution
            package_smoke_stdout_sha256=if($extractedPackageSmoke){$extractedPackageSmoke.stdout_sha256}else{$null}
            package_smoke_corehost_trace_projection=if($extractedPackageSmoke){'ELBA_COREHOST_TRACE_PROJECTION_V1'}else{$null}
            package_smoke_corehost_trace_projection_sha256=if($extractedPackageSmoke){$extractedPackageSmoke.corehost_trace_projection_sha256}else{$null}
            package_smoke_global_runtime_resolution=if($extractedPackageSmoke){$false}else{$null}
            candidate_stream_lock='HELD_FROM_HASH_THROUGH_EXTRACTION'; production_write=$false; production_pointer_changed=$false
            activation_gate_status='NOT_AUTHORIZED_IN_CURRENT_ROUND'; A0=$false
            release_acceptance=$manifest.release_acceptance; signature_status=$manifest.signature_status
            command_broker_status=$binding.command_broker.status;protected_path_guard_status=$manifest.protected_path_guard_status
        }
        $receiptPath = [IO.Path]::Combine($evidenceRoot, 'control-center-install-rehearsal.json')
        Write-JsonAtomic $receiptPath $receipt
    }
    [pscustomobject]@{
        status='VERIFIED_NONACTIVATED_CANDIDATE'; candidate_id=$manifest.candidate_id; candidate_sha256=$candidateHash
        payload_sha256=$payload; member_count=$manifest.members.Count; signature_status=$manifest.signature_status
        release_acceptance=$manifest.release_acceptance; activation_gate_status='NOT_AUTHORIZED_IN_CURRENT_ROUND'; A0=$false
        archive_ingress_validation='PASS'; manifest_internal_binding='PASS'; control_runtime_binding='PASS'; candidate_stream_lock='HELD'
        authenticode_verification=$authenticodeVerificationStatus
        archive_payload_execution=if($RehearsalRoot){$archivePayloadExecution}else{'NOT_EXECUTED_NO_REHEARSAL'}
        rehearsal_status=$rehearsalStatus; rehearsal_evidence=$receiptPath
    }
}
finally {
    if ($archive) { $archive.Dispose() }
    $candidateStream.Dispose()
}
