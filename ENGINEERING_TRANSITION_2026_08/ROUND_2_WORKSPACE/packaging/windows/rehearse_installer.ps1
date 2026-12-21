[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$WorkspaceRoot,
    [Parameter(Mandatory=$true)][string]$CandidateZip,
    [string]$RehearsalRoot = 'runtime\scratch\install-rehearsal\lifecycle',
    [ValidateSet('Full')][string]$Mode = 'Full',
    [string]$RollbackCandidateId,
    [string]$ExternalTrustPolicyPath,
    [string]$ExternalTrustPolicySha256,
    [string]$ExternalSigningAuthorityPath,
    [string]$ExternalSigningAuthoritySha256
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

if ($RollbackCandidateId) {
    $unsafeSegments = @($RollbackCandidateId.Replace('\','/').Split('/') | Where-Object { $_ -in @('','.','..') })
    if ([IO.Path]::IsPathRooted($RollbackCandidateId) -or $RollbackCandidateId.Contains(':') -or
        $unsafeSegments.Count -ne 0) {
        throw 'ROLLBACK_CANDIDATE_ID_INVALID'
    }
    throw 'ROLLBACK_CANDIDATE_SELECTION_NOT_ACCEPTED_BY_ATOMIC_FULL_REHEARSAL'
}

$workspace = [IO.Path]::GetFullPath($WorkspaceRoot)
$verifier = [IO.Path]::Combine($workspace, 'packaging', 'windows', 'verify_installer.ps1')
if (-not [IO.File]::Exists($verifier)) { throw 'INSTALLER_VERIFIER_MISSING' }
$result = & $verifier -WorkspaceRoot $workspace -CandidateZip $CandidateZip -RehearsalRoot $RehearsalRoot `
    -ExternalTrustPolicyPath $ExternalTrustPolicyPath -ExternalTrustPolicySha256 $ExternalTrustPolicySha256 `
    -ExternalSigningAuthorityPath $ExternalSigningAuthorityPath -ExternalSigningAuthoritySha256 $ExternalSigningAuthoritySha256
if ($LASTEXITCODE -ne 0 -or $result.rehearsal_status -ne 'INSTALL_ROLLBACK_UNINSTALL_VERIFIED') {
    throw 'ATOMIC_FULL_REHEARSAL_FAILED'
}
[pscustomobject]@{
    status = 'REHEARSAL_FULL_COMPLETE'
    candidate_id = $result.candidate_id
    candidate_sha256 = $result.candidate_sha256
    install = 'PASS'
    rollback = 'PASS'
    uninstall = 'PASS'
    archive_payload_execution = $result.archive_payload_execution
    authenticode_verification = $result.authenticode_verification
    production_write = $false
    production_pointer_changed = $false
    activation_gate_status = 'NOT_AUTHORIZED_IN_CURRENT_ROUND'
    A0 = $false
    evidence = $result.rehearsal_evidence
}
