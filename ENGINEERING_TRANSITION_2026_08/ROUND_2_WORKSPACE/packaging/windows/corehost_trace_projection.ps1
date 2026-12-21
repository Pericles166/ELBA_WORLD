function ConvertTo-CorehostTraceProjection {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory=$true)][string]$TraceText,
        [Parameter(Mandatory=$true)][string]$PackageRoot
    )
    $normalized = $TraceText.Replace("`r`n", "`n").Replace("`r", "`n")
    if (-not $normalized.EndsWith("`n", [StringComparison]::Ordinal) -or
        $normalized.EndsWith("`n`n", [StringComparison]::Ordinal)) {
        throw 'COREHOST_TRACE_TERMINAL_NEWLINE_INVALID'
    }
    $normalized = $normalized.Substring(0, $normalized.Length - 1)
    $rootPattern = [Text.RegularExpressions.Regex]::Escape([IO.Path]::GetFullPath($PackageRoot).TrimEnd('\','/'))
    $packagePattern = $rootPattern + '(?=\\)'
    $options = [Text.RegularExpressions.RegexOptions]::IgnoreCase -bor [Text.RegularExpressions.RegexOptions]::CultureInvariant
    $rows = [Collections.Generic.List[string]]::new()
    $timestampCount = 0
    $contractCount = 0
    $packageRootCount = 0
    foreach ($line in $normalized.Split([char]10)) {
        if ($line.StartsWith('Tracing enabled @ ', [StringComparison]::Ordinal)) {
            if ($line -notmatch '^Tracing enabled @ (?:Mon|Tue|Wed|Thu|Fri|Sat|Sun) (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) [ 0-3][0-9] [0-2][0-9]:[0-5][0-9]:[0-6][0-9] [0-9]{4} GMT$') {
                throw 'COREHOST_TRACE_TIMESTAMP_FORMAT_INVALID'
            }
            $timestampCount++
            $rows.Add('Tracing enabled @ <TRACE_TIME>')
            continue
        }
        $matches = [Text.RegularExpressions.Regex]::Matches($line, $packagePattern, $options).Count
        $packageRootCount += $matches
        $projected = [Text.RegularExpressions.Regex]::Replace($line, $packagePattern, '<PACKAGE_ROOT>', $options)
        if ($projected.IndexOf('HOST_RUNTIME_CONTRACT', [StringComparison]::Ordinal) -ge 0) {
            if ($projected -notmatch '^\s*Property HOST_RUNTIME_CONTRACT\s*=\s*0x[0-9A-Fa-f]+\s*$') {
                throw 'COREHOST_TRACE_RUNTIME_CONTRACT_FORMAT_INVALID'
            }
            $contractCount++
            $projected = [Text.RegularExpressions.Regex]::Replace(
                $projected,
                '^(?<prefix>\s*Property HOST_RUNTIME_CONTRACT\s*=\s*)0x[0-9A-Fa-f]+(?<suffix>\s*)$',
                '${prefix}<ADDRESS>${suffix}',
                [Text.RegularExpressions.RegexOptions]::CultureInvariant
            )
        }
        if ($projected -match '(?i)\b(?:pid|process[-_ ]?id|thread[-_ ]?id)\b\s*[:=]\s*[0-9]+' -or
            $projected -match '0x[0-9A-Fa-f]{9,}' -or
            $projected -match '(?i)(?:^|[\s\[\(=])(?:[A-Z]:\\|\\\\)') {
            throw 'COREHOST_TRACE_UNDECLARED_EPHEMERAL_TOKEN'
        }
        $rows.Add($projected)
    }
    if ($timestampCount -ne 3) { throw 'COREHOST_TRACE_TIMESTAMP_COUNT_INVALID' }
    if ($contractCount -ne 1) { throw 'COREHOST_TRACE_RUNTIME_CONTRACT_COUNT_INVALID' }
    if ($packageRootCount -lt 1) { throw 'COREHOST_TRACE_PACKAGE_ROOT_MISSING' }
    return ([string]::Join("`n", $rows) + "`n")
}

function Get-CorehostTraceProjectionSha256 {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory=$true)][string]$TraceText,
        [Parameter(Mandatory=$true)][string]$PackageRoot
    )
    $projection = ConvertTo-CorehostTraceProjection -TraceText $TraceText -PackageRoot $PackageRoot
    $algorithm = [Security.Cryptography.SHA256]::Create()
    try {
        return -join ($algorithm.ComputeHash([Text.Encoding]::UTF8.GetBytes($projection)) | ForEach-Object { $_.ToString('x2') })
    }
    finally { $algorithm.Dispose() }
}
