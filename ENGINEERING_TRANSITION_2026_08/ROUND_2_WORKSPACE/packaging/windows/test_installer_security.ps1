[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$WorkspaceRoot,
    [Parameter(Mandatory=$true)][string]$CandidateZip,
    [string]$ScratchRoot = 'runtime\scratch\install-rehearsal\security-negative'
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

function Test-IsWithin([string]$Root,[string]$Candidate) {
    $rootFull=[IO.Path]::GetFullPath($Root).TrimEnd('\','/');$candidateFull=[IO.Path]::GetFullPath($Candidate).TrimEnd('\','/')
    return $candidateFull.StartsWith($rootFull+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)
}
function ConvertTo-ExtendedLengthPath([string]$Path) {
    if ($Path.StartsWith('\\?\', [StringComparison]::Ordinal)) { return $Path }
    $fullPath = [IO.Path]::GetFullPath($Path)
    if ($fullPath.StartsWith('\\', [StringComparison]::Ordinal)) { return '\\?\UNC\' + $fullPath.Substring(2) }
    return '\\?\' + $fullPath
}
function Write-Sidecar([string]$Path) {
    $hash=(Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
    $sidecar="$Path.sha256"
    $temporary=[IO.Path]::Combine([IO.Path]::GetDirectoryName($Path),"s-$([Guid]::NewGuid().ToString('N')).tmp")
    [IO.File]::WriteAllText((ConvertTo-ExtendedLengthPath $temporary),"$hash  $([IO.Path]::GetFileName($Path))`n",[Text.UTF8Encoding]::new($false))
    [IO.File]::Move((ConvertTo-ExtendedLengthPath $temporary),(ConvertTo-ExtendedLengthPath $sidecar))
}
function ConvertTo-Sha256Hex([byte[]]$Bytes){$algorithm=[Security.Cryptography.SHA256]::Create();try{return -join($algorithm.ComputeHash($Bytes)|ForEach-Object{$_.ToString('x2')})}finally{$algorithm.Dispose()}}
function Read-EntryBytes([IO.Compression.ZipArchiveEntry]$Entry){$input=$Entry.Open();$memory=[IO.MemoryStream]::new();try{$input.CopyTo($memory);return $memory.ToArray()}finally{$memory.Dispose();$input.Dispose()}}
function ConvertFrom-Hex([string]$Value){[byte[]]$bytes=New-Object byte[] 32;for($i=0;$i-lt32;$i++){$bytes[$i]=[Convert]::ToByte($Value.Substring($i*2,2),16)};return $bytes}
function Write-U32([IO.Stream]$Stream,[uint32]$Value){[byte[]]$bytes=[BitConverter]::GetBytes($Value);if([BitConverter]::IsLittleEndian){[Array]::Reverse($bytes)};$Stream.Write($bytes,0,4)}
function Write-U64([IO.Stream]$Stream,[uint64]$Value){[byte[]]$bytes=[BitConverter]::GetBytes($Value);if([BitConverter]::IsLittleEndian){[Array]::Reverse($bytes)};$Stream.Write($bytes,0,8)}
function Get-MemberIdentity([object[]]$Rows){$stream=[IO.MemoryStream]::new();try{foreach ($row in $Rows){[byte[]]$name=[Text.Encoding]::UTF8.GetBytes([string]$row.path);Write-U32 $stream ([uint32]$name.Length);$stream.Write($name,0,$name.Length);Write-U64 $stream ([uint64]$row.size);[byte[]]$hash=ConvertFrom-Hex ([string]$row.sha256);$stream.Write($hash,0,32)};return ConvertTo-Sha256Hex $stream.ToArray()}finally{$stream.Dispose()}}
function Sort-ObjectsOrdinal([object[]]$Values,[string]$Property) {
    $byKey=[Collections.Generic.Dictionary[string,object]]::new([StringComparer]::Ordinal)
    foreach($value in $Values){if($value-is[Collections.IDictionary]-and$value.Contains($Property)){$key=[string]$value[$Property]}else{$propertyValue=$value.PSObject.Properties[$Property];if($null-eq$propertyValue){throw 'ORDINAL_SORT_PROPERTY_MISSING'};$key=[string]$propertyValue.Value};if([string]::IsNullOrEmpty($key)-or$byKey.ContainsKey($key)){throw 'ORDINAL_SORT_KEY_DUPLICATE_OR_EMPTY'};$byKey.Add($key,$value)}
    [string[]]$keys=@($byKey.Keys);[Array]::Sort($keys,[StringComparer]::Ordinal);$sorted=[Collections.Generic.List[object]]::new();foreach($key in $keys){$sorted.Add($byKey[$key])};return $sorted.ToArray()
}
function New-Archive([string]$Path,[scriptblock]$Populate) {
    $stream=[IO.File]::Open($Path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
    try{$archive=[IO.Compression.ZipArchive]::new($stream,[IO.Compression.ZipArchiveMode]::Create,$false);try{&$Populate $archive}finally{$archive.Dispose()}}finally{$stream.Dispose()}
    Write-Sidecar $Path
}
function Normalize-ArchiveOrder([string]$Path){
    $temporary="$Path.ordered-$([Guid]::NewGuid().ToString('N'))";$input=[IO.Compression.ZipFile]::OpenRead($Path)
    try{$outputStream=[IO.File]::Open($temporary,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None);try{$output=[IO.Compression.ZipArchive]::new($outputStream,[IO.Compression.ZipArchiveMode]::Create,$false);try{foreach ($entry in @(Sort-ObjectsOrdinal @($input.Entries) 'FullName')){$created=$output.CreateEntry($entry.FullName,[IO.Compression.CompressionLevel]::NoCompression);$created.LastWriteTime=$entry.LastWriteTime;$created.ExternalAttributes=$entry.ExternalAttributes;$source=$entry.Open();$destination=$created.Open();try{$source.CopyTo($destination)}finally{$destination.Dispose();$source.Dispose()}}}finally{$output.Dispose()}}finally{$outputStream.Dispose()}}finally{$input.Dispose()}
    [IO.File]::Delete($Path);[IO.File]::Move($temporary,$Path)
}
function Add-Entry([IO.Compression.ZipArchive]$Archive,[string]$Name,[string]$Content,[int]$ExternalAttributes=0,[IO.Compression.CompressionLevel]$Compression=[IO.Compression.CompressionLevel]::NoCompression) {
    $entry=$Archive.CreateEntry($Name,$Compression);$entry.LastWriteTime=[DateTimeOffset]::new(1980,1,1,0,0,0,[TimeSpan]::Zero);$entry.ExternalAttributes=$ExternalAttributes
    $writer=[IO.StreamWriter]::new($entry.Open(),[Text.UTF8Encoding]::new($false));try{$writer.Write($Content)}finally{$writer.Dispose()}
}
function Assert-GuardUnchanged {
    if(-not [IO.File]::Exists($guardFile)-or(Get-FileHash -LiteralPath $guardFile -Algorithm SHA256).Hash.ToLowerInvariant()-ne$guardHash){throw 'NEGATIVE_TEST_OUTSIDE_GUARD_CHANGED'}
}
function Assert-Rejected([string]$Name,[string]$Zip,[string]$ExpectedReason) {
    $actual=$null
    try{&$verify -WorkspaceRoot $workspace -CandidateZip $Zip|Out-Null;$actual='ACCEPTED'}catch{$actual=$_.Exception.Message}
    Assert-GuardUnchanged
    if($actual-eq'ACCEPTED'){throw "NEGATIVE_CASE_ACCEPTED: $Name"}
    if(-not($actual-eq$ExpectedReason-or$actual.StartsWith("${ExpectedReason}:",[StringComparison]::Ordinal))){throw "NEGATIVE_CASE_WRONG_REASON: $Name expected=$ExpectedReason actual=$actual"}
    $script:results.Add([ordered]@{case=$Name;result='REJECTED_BEFORE_EXTRACTION';reason=$ExpectedReason;outside_guard='UNCHANGED'})
}

$workspace=[IO.Path]::GetFullPath($WorkspaceRoot);$scratch=[IO.Path]::Combine($workspace,'runtime','scratch')
$root=if([IO.Path]::IsPathRooted($ScratchRoot)){[IO.Path]::GetFullPath($ScratchRoot)}else{[IO.Path]::GetFullPath([IO.Path]::Combine($workspace,$ScratchRoot))}
if(-not(Test-IsWithin $scratch $root)){throw 'SECURITY_TEST_ROOT_OUTSIDE_RUNTIME_SCRATCH'}
if([IO.Directory]::Exists($root)-and@(Get-ChildItem -LiteralPath $root -Force).Count-ne 0){throw 'SECURITY_TEST_ROOT_NOT_CLEAN'}
[IO.Directory]::CreateDirectory($root)|Out-Null
$candidate=[IO.Path]::GetFullPath($CandidateZip);if(-not(Test-IsWithin $scratch $candidate)-or-not [IO.File]::Exists($candidate)){throw 'CANDIDATE_BOUNDARY_INVALID'}
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$verify=[IO.Path]::Combine($workspace,'packaging','windows','verify_installer.ps1');$build=[IO.Path]::Combine($workspace,'packaging','windows','build_installer.ps1')
$rehearse=[IO.Path]::Combine($workspace,'packaging','windows','rehearse_installer.ps1')
$baselineVerification=&$verify -WorkspaceRoot $workspace -CandidateZip $candidate
if($baselineVerification.status-ne'VERIFIED_NONACTIVATED_CANDIDATE'-or
    $baselineVerification.signature_status-ne'UNSIGNED_DEVELOPMENT_CANDIDATE'-or
    $baselineVerification.archive_payload_execution-ne'NOT_EXECUTED_NO_REHEARSAL') { throw 'BASELINE_CANDIDATE_VERIFICATION_FAILED' }
$originalArchive=[IO.Compression.ZipFile]::OpenRead($candidate)
try{
    $originalManifestEntry=$originalArchive.GetEntry('ELBA_WORLD_V3_CONTROL_CENTER_CANDIDATE_MANIFEST.json')
    if(-not$originalManifestEntry){throw 'BASELINE_CANDIDATE_MANIFEST_MISSING'}
    [byte[]]$originalManifestBytes=Read-EntryBytes $originalManifestEntry
    try{$originalManifest=[Text.UTF8Encoding]::new($false,$true).GetString($originalManifestBytes)|ConvertFrom-Json}catch{throw 'BASELINE_CANDIDATE_MANIFEST_INVALID'}
}finally{$originalArchive.Dispose()}
$candidateSha256=(Get-FileHash -LiteralPath $candidate -Algorithm SHA256).Hash.ToLowerInvariant()
$candidateManifestSha256=ConvertTo-Sha256Hex $originalManifestBytes
if($originalManifest.signature_status-ne'UNSIGNED_DEVELOPMENT_CANDIDATE'-or
    ([string]$originalManifest.implementation_source_commit)-notmatch'^[0-9a-f]{40}$'-or
    ([string]$originalManifest.implementation_source_tree)-notmatch'^[0-9a-f]{40}$'){throw 'BASELINE_CANDIDATE_IDENTITY_INVALID'}
$guardRoot=[IO.Path]::Combine($scratch,'wp16-security-outside-guard');if([IO.Directory]::Exists($guardRoot)){throw 'OUTSIDE_GUARD_ROOT_NOT_CLEAN'};[IO.Directory]::CreateDirectory($guardRoot)|Out-Null
$guardFile=[IO.Path]::Combine($guardRoot,'sentinel.txt');[IO.File]::WriteAllText($guardFile,'WP16_OUTSIDE_WRITE_GUARD',[Text.UTF8Encoding]::new($false));$guardHash=(Get-FileHash $guardFile -Algorithm SHA256).Hash.ToLowerInvariant()
$results=[Collections.Generic.List[object]]::new()

$tampered=[IO.Path]::Combine($root,'tampered-manifest.zip');[IO.File]::Copy($candidate,$tampered,$false)
$archive=[IO.Compression.ZipFile]::Open($tampered,[IO.Compression.ZipArchiveMode]::Update)
try{$entry=$archive.GetEntry('ELBA_WORLD_V3_CONTROL_CENTER_CANDIDATE_MANIFEST.json');$reader=[IO.StreamReader]::new($entry.Open(),[Text.UTF8Encoding]::new($false,$true));try{$manifest=$reader.ReadToEnd()|ConvertFrom-Json}finally{$reader.Dispose()};$entry.Delete();$manifest.payload_sha256='0'*64;$manifest.candidate_id="elba-control-center-v3-$($manifest.payload_sha256)";Add-Entry $archive 'ELBA_WORLD_V3_CONTROL_CENTER_CANDIDATE_MANIFEST.json' ($manifest|ConvertTo-Json -Depth 20)}finally{$archive.Dispose()}
Normalize-ArchiveOrder $tampered;Write-Sidecar $tampered;Assert-Rejected 'manifest-payload-and-candidate-id-tamper-with-rewritten-sidecar' $tampered 'MANIFEST_INTERNAL_PAYLOAD_BINDING_MISMATCH'

$statusTamperedTemporary=[IO.Path]::Combine($root,'tampered-release-status.zip');[IO.File]::Copy($candidate,$statusTamperedTemporary,$false)
$statusTampered=$statusTamperedTemporary
$archive=[IO.Compression.ZipFile]::Open($statusTampered,[IO.Compression.ZipArchiveMode]::Update)
try{$entry=$archive.GetEntry('ELBA_WORLD_V3_CONTROL_CENTER_CANDIDATE_MANIFEST.json');$reader=[IO.StreamReader]::new($entry.Open(),[Text.UTF8Encoding]::new($false,$true));try{$manifest=$reader.ReadToEnd()|ConvertFrom-Json}finally{$reader.Dispose()};$entry.Delete();$manifest.release_eligible=$true;Add-Entry $archive 'ELBA_WORLD_V3_CONTROL_CENTER_CANDIDATE_MANIFEST.json' ($manifest|ConvertTo-Json -Depth 20)}finally{$archive.Dispose()}
Normalize-ArchiveOrder $statusTamperedTemporary
$statusTampered=[IO.Path]::Combine($root,[IO.Path]::GetFileName($candidate));[IO.File]::Move($statusTamperedTemporary,$statusTampered);Write-Sidecar $statusTampered
Assert-Rejected 'unsigned-release-eligibility-tamper' $statusTampered 'UNSIGNED_RELEASE_STATUS_INCONSISTENT'

$memberTampered=[IO.Path]::Combine($root,'tampered-member.zip');[IO.File]::Copy($candidate,$memberTampered,$false)
$archive=[IO.Compression.ZipFile]::Open($memberTampered,[IO.Compression.ZipArchiveMode]::Update)
try{$entry=$archive.GetEntry('control/python/elba_control/__init__.py');$entry.Delete();Add-Entry $archive 'control/python/elba_control/__init__.py' '# tampered'}finally{$archive.Dispose()}
Normalize-ArchiveOrder $memberTampered;Write-Sidecar $memberTampered;Assert-Rejected 'declared-payload-byte-tamper' $memberTampered 'MEMBER_INTEGRITY_INVALID'

$brokerTampered=[IO.Path]::Combine($root,'tampered-provisioned-broker.zip');[IO.File]::Copy($candidate,$brokerTampered,$false)
$archive=[IO.Compression.ZipFile]::Open($brokerTampered,[IO.Compression.ZipArchiveMode]::Update)
try{
    $bindingEntry=$archive.GetEntry('control/control-runtime-binding.json');$reader=[IO.StreamReader]::new($bindingEntry.Open(),[Text.UTF8Encoding]::new($false,$true));try{$binding=$reader.ReadToEnd()|ConvertFrom-Json}finally{$reader.Dispose()}
    $binding.command_broker.status='PROVISIONED_PACKAGE_BOUND_EXTERNAL_CREDENTIALS';$binding.command_broker.protocol='ELBA_COMMAND_DRAFT_BROKER/1';$binding.command_broker.executable='runtime/python/python.exe';$binding.command_broker.executable_sha256=$binding.python_sha256
    $brokerMaterial="$($binding.command_broker.status)|$($binding.command_broker.protocol)|$($binding.command_broker.executable)|$($binding.command_broker.executable_sha256)|$($binding.command_broker.credentials_embedded)|$($binding.command_broker.authority_requirement)"
    $brokerIdentityHash=ConvertTo-Sha256Hex ([Text.Encoding]::UTF8.GetBytes($brokerMaterial))
    $bindingMaterial=@(
        $binding.schema_version,$binding.component_version,$binding.contract_version,
        $binding.predecessor_commit,$binding.predecessor_tag,$binding.wp15_origin_commit,$binding.wp15_origin_tag,
        $binding.implementation_source_commit,$binding.implementation_source_tree,
        $binding.python_executable,$binding.python_sha256,$binding.python_runtime_identity_sha256,$binding.dotnet_runtime_identity_sha256,$binding.python_source_root,
        $binding.control_module_origin_sha256,$binding.ehs_module_origin_sha256,$binding.world_runtime_module_origin_sha256,
        $binding.schema_catalog,$binding.schema_catalog_sha256,$binding.route_catalog,$binding.route_catalog_sha256,
        @($binding.required_capabilities).Count.ToString([Globalization.CultureInfo]::InvariantCulture),
        $brokerMaterial,$binding.authority_effect,$binding.profile
    )-join'|'
    $binding.binding_id=ConvertTo-Sha256Hex ([Text.Encoding]::UTF8.GetBytes($bindingMaterial));$bindingText=$binding|ConvertTo-Json -Depth 20;[byte[]]$bindingBytes=[Text.Encoding]::UTF8.GetBytes($bindingText)
    $manifestEntry=$archive.GetEntry('ELBA_WORLD_V3_CONTROL_CENTER_CANDIDATE_MANIFEST.json');$reader=[IO.StreamReader]::new($manifestEntry.Open(),[Text.UTF8Encoding]::new($false,$true));try{$manifest=$reader.ReadToEnd()|ConvertFrom-Json}finally{$reader.Dispose()}
    $bindingRow=@($manifest.members|Where-Object{$_.path-eq'control/control-runtime-binding.json'})[0];$bindingRow.size=$bindingBytes.Length;$bindingRow.sha256=ConvertTo-Sha256Hex $bindingBytes
    $smokeEntry=$archive.GetEntry('release-metadata/PACKAGE_SMOKE.json');$reader=[IO.StreamReader]::new($smokeEntry.Open(),[Text.UTF8Encoding]::new($false,$true));try{$smoke=$reader.ReadToEnd()|ConvertFrom-Json}finally{$reader.Dispose()}
    $smoke.control_binding_id=$binding.binding_id;$smoke.command_broker_status=$binding.command_broker.status;$smoke.command_broker_identity_sha256=$brokerIdentityHash;$smokeText=$smoke|ConvertTo-Json -Depth 20;[byte[]]$smokeBytes=[Text.Encoding]::UTF8.GetBytes($smokeText)
    $smokeRow=@($manifest.members|Where-Object{$_.path-eq'release-metadata/PACKAGE_SMOKE.json'})[0];$smokeRow.size=$smokeBytes.Length;$smokeRow.sha256=ConvertTo-Sha256Hex $smokeBytes
    $manifest.control_binding_id=$binding.binding_id;$manifest.command_broker_status=$binding.command_broker.status;$manifest.command_broker_identity_sha256=$brokerIdentityHash;$manifest.members=@(Sort-ObjectsOrdinal @($manifest.members) 'path');$manifest.payload_sha256=Get-MemberIdentity $manifest.members;$manifest.candidate_id="elba-control-center-v3-$($manifest.payload_sha256)"
    $bindingEntry.Delete();$smokeEntry.Delete();$manifestEntry.Delete();Add-Entry $archive 'control/control-runtime-binding.json' $bindingText;Add-Entry $archive 'release-metadata/PACKAGE_SMOKE.json' $smokeText;Add-Entry $archive 'ELBA_WORLD_V3_CONTROL_CENTER_CANDIDATE_MANIFEST.json' ($manifest|ConvertTo-Json -Depth 20)
}finally{$archive.Dispose()}
Normalize-ArchiveOrder $brokerTampered
$brokerCanonical=[IO.Path]::Combine($root,"ELBA_WORLD_V3_CONTROL_CENTER_$($manifest.version)_$($manifest.payload_sha256).zip")
[IO.File]::Move($brokerTampered,$brokerCanonical);Write-Sidecar $brokerCanonical
Assert-Rejected 'unsigned-candidate-cannot-enable-package-bound-broker' $brokerCanonical 'UNSIGNED_RELEASE_STATUS_INCONSISTENT'

foreach($case in @(
    [ordered]@{name='parent-traversal';entry='../escape.txt';attributes=0;reason='UNSAFE_ARCHIVE_MEMBER_COMPONENT'},
    [ordered]@{name='absolute-path';entry='/escape.txt';attributes=0;reason='UNSAFE_ARCHIVE_MEMBER_NAME'},
    [ordered]@{name='drive-relative';entry='C:payload.txt';attributes=0;reason='UNSAFE_ARCHIVE_MEMBER_NAME'},
    [ordered]@{name='ads-colon';entry='payload/file.txt:stream';attributes=0;reason='UNSAFE_ARCHIVE_MEMBER_NAME'},
    [ordered]@{name='dot-component';entry='payload/./file.txt';attributes=0;reason='UNSAFE_ARCHIVE_MEMBER_COMPONENT'},
    [ordered]@{name='empty-component';entry='payload//file.txt';attributes=0;reason='UNSAFE_ARCHIVE_MEMBER_COMPONENT'},
    [ordered]@{name='reserved-device';entry='payload/CON.txt';attributes=0;reason='UNSAFE_ARCHIVE_RESERVED_DEVICE_NAME'},
    [ordered]@{name='trailing-dot';entry='payload/name.';attributes=0;reason='UNSAFE_ARCHIVE_TRAILING_DOT_OR_SPACE'},
    [ordered]@{name='trailing-space';entry='payload/name ';attributes=0;reason='UNSAFE_ARCHIVE_TRAILING_DOT_OR_SPACE'},
    [ordered]@{name='symlink-external-attributes';entry='payload/link';attributes=(0xA000-shl 16);reason='ARCHIVE_LINK_OR_REPARSE_MEMBER_PROHIBITED'}
)){$zip=[IO.Path]::Combine($root,"$($case.name).zip");New-Archive $zip {param($value)Add-Entry $value $case.entry 'unsafe' $case.attributes};Assert-Rejected $case.name $zip $case.reason}

$duplicate=[IO.Path]::Combine($root,'case-fold-duplicate.zip');New-Archive $duplicate {param($value)Add-Entry $value 'payload/Item.txt' 'one';Add-Entry $value 'payload/item.txt' 'two'};Assert-Rejected 'case-fold-duplicate' $duplicate 'DUPLICATE_ARCHIVE_MEMBER'

$ratio=[IO.Path]::Combine($root,'compression-ratio.zip');New-Archive $ratio {param($value)$entry=$value.CreateEntry('payload/zeros.bin',[IO.Compression.CompressionLevel]::Optimal);$entry.LastWriteTime=[DateTimeOffset]::new(1980,1,1,0,0,0,[TimeSpan]::Zero);$stream=$entry.Open();try{$block=New-Object byte[] 1048576;$stream.Write($block,0,$block.Length);$stream.Write($block,0,$block.Length)}finally{$stream.Dispose()}};Assert-Rejected 'compression-ratio' $ratio 'ARCHIVE_COMPRESSION_RATIO_EXCEEDED'

$tooMany=[IO.Path]::Combine($root,'too-many-entries.zip');New-Archive $tooMany {param($value)for($index=0;$index-le 20000;$index++){Add-Entry $value ("payload/e{0:D5}"-f$index) ''}};Assert-Rejected 'entry-count-limit' $tooMany 'ARCHIVE_ENTRY_COUNT_EXCEEDED'

$oversized=[IO.Path]::Combine($root,'oversized-member.zip');New-Archive $oversized {param($value)$entry=$value.CreateEntry('payload/oversized.bin',[IO.Compression.CompressionLevel]::Optimal);$entry.LastWriteTime=[DateTimeOffset]::new(1980,1,1,0,0,0,[TimeSpan]::Zero);$stream=$entry.Open();try{$block=New-Object byte[] 1048576;for($index=0;$index-lt 129;$index++){$stream.Write($block,0,$block.Length)}}finally{$stream.Dispose()}};Assert-Rejected 'member-size-limit' $oversized 'ARCHIVE_MEMBER_TOO_LARGE'

$staleRoot=[IO.Path]::Combine($root,'stale-build-output');[IO.Directory]::CreateDirectory($staleRoot)|Out-Null;[IO.File]::WriteAllText([IO.Path]::Combine($staleRoot,'stale.bin'),'stale',[Text.UTF8Encoding]::new($false))
$staleReason=$null;try{&$build -WorkspaceRoot $workspace -OutputRoot $staleRoot|Out-Null;$staleReason='ACCEPTED'}catch{$staleReason=$_.Exception.Message};Assert-GuardUnchanged
if($staleReason-ne'OUTPUT_ROOT_NOT_CLEAN'){throw "STALE_BUILD_ROOT_WRONG_RESULT: $staleReason"};$results.Add([ordered]@{case='stale-build-output';result='REJECTED_BEFORE_PUBLISH';reason=$staleReason;outside_guard='UNCHANGED'})

$junctionTarget=[IO.Path]::Combine($root,'junction-target');$junctionPath=[IO.Path]::Combine($root,'junction-link');[IO.Directory]::CreateDirectory($junctionTarget)|Out-Null
$junctionCreated=$false
try{New-Item -ItemType Junction -Path $junctionPath -Target $junctionTarget -ErrorAction Stop|Out-Null;$junctionCreated=$true}catch{}
if($junctionCreated){
    $junctionOutput=[IO.Path]::Combine($junctionPath,'candidate-output');$junctionReason=$null
    try{&$build -WorkspaceRoot $workspace -OutputRoot $junctionOutput|Out-Null;$junctionReason='ACCEPTED'}catch{$junctionReason=$_.Exception.Message};Assert-GuardUnchanged
    if($junctionReason-ne'OUTPUT_ROOT_MUST_BE_STRICTLY_UNDER_RUNTIME_SCRATCH_REPARSE_POINT'){throw "JUNCTION_BUILD_ROOT_WRONG_RESULT: $junctionReason"}
    $results.Add([ordered]@{case='build-root-junction';result='REJECTED_BEFORE_WRITE';reason=$junctionReason;outside_guard='UNCHANGED'})
}else{
    $scriptText=[IO.File]::ReadAllText($build);if(-not$scriptText.Contains('ENUMERATION_REPARSE_POINT')-or-not$scriptText.Contains('OUTPUT_ROOT_BOUNDARY_CHANGED')-or-not$scriptText.Contains('${Reason}_REPARSE_POINT')){throw 'REPARSE_SCANNER_UNIT_POLICY_MISSING'}
    $results.Add([ordered]@{case='build-root-junction';result='PLATFORM_CREATION_UNAVAILABLE_STATIC_POLICY_VERIFIED';reason='REPARSE_SCANNER_FAIL_CLOSED';outside_guard='UNCHANGED'})
}

$rollbackReason=$null;try{&([IO.Path]::Combine($workspace,'packaging','windows','rehearse_installer.ps1')) -WorkspaceRoot $workspace -CandidateZip $candidate -RollbackCandidateId '..\escape'|Out-Null;$rollbackReason='ACCEPTED'}catch{$rollbackReason=$_.Exception.Message};Assert-GuardUnchanged
if($rollbackReason-ne'ROLLBACK_CANDIDATE_ID_INVALID'){throw "ROLLBACK_ID_WRONG_RESULT: $rollbackReason"};$results.Add([ordered]@{case='rollback-candidate-path-injection';result='REJECTED_BEFORE_VERIFY';reason=$rollbackReason;outside_guard='UNCHANGED'})

$wix=[IO.File]::ReadAllText([IO.Path]::Combine($workspace,'packaging','windows','Package.wxs'))
if($wix.Contains('A0_ACTIVATION_AUTHORIZED = 1')-or-not$wix.Contains('Condition="0"')){throw 'MSI_A0_CALLER_PROPERTY_SELF_AUTHORIZATION_PRESENT'}
$results.Add([ordered]@{case='msi-a0-caller-property';result='STATIC_FAIL_CLOSED';reason='A0_AUTHORITY_ABSENT_CONDITION_FALSE'})

[pscustomobject]@{
    schema_version='2.0.0';status='PASS';case_count=$results.Count;cases=$results
    archive_ingress_negative_coverage='SUBSTANTIVE';outside_write=$false;outside_guard_sha256=$guardHash
    extraction_attempted=$false;archive_payload_execution='NOT_EXECUTED_UNSIGNED_NEGATIVE_SUITE'
    baseline_candidate_verification='PASS';candidate_sha256=$candidateSha256;candidate_manifest_sha256=$candidateManifestSha256
    candidate_id=$originalManifest.candidate_id;payload_sha256=$originalManifest.payload_sha256
    implementation_source_commit=$originalManifest.implementation_source_commit;implementation_source_tree=$originalManifest.implementation_source_tree
    security_test_script_sha256=(Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256).Hash.ToLowerInvariant()
    verifier_script_sha256=(Get-FileHash -LiteralPath $verify -Algorithm SHA256).Hash.ToLowerInvariant()
    builder_script_sha256=(Get-FileHash -LiteralPath $build -Algorithm SHA256).Hash.ToLowerInvariant()
    rehearsal_script_sha256=(Get-FileHash -LiteralPath $rehearse -Algorithm SHA256).Hash.ToLowerInvariant()
}
