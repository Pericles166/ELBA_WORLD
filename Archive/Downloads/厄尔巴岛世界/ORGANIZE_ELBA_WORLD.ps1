param([switch]$Execute)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

$Generated = @(
  "ORGANIZE_ELBA_WORLD.ps1",
  "ORGANIZE_ELBA_WORLD_DRYRUN.bat",
  "ORGANIZE_ELBA_WORLD_APPLY.bat",
  "ELBA_WORLD_ORGANIZATION_PLAN.csv",
  "ELBA_WORLD_FILE_INVENTORY_BEFORE_ORGANIZATION.csv",
  "ELBA_WORLD_FILE_INVENTORY_AFTER_ORGANIZATION.csv",
  "ELBA_WORLD_ORGANIZATION_LOG.txt"
)

$Dirs = @(
  "00_ACTIVE_SIMULATION\01_DAY1_LAUNCH_PACKAGE",
  "00_ACTIVE_SIMULATION\02_LAUNCH_AUTHORITY",
  "00_ACTIVE_SIMULATION\03_CANONICAL_RUNS",
  "01_FROZEN_AUTHORITY\01_PRE_SIMULATION_BASELINE",
  "01_FROZEN_AUTHORITY\02_FOUNDATIONAL_CANON",
  "01_FROZEN_AUTHORITY\03_AUTHORIAL_STRUCTURE",
  "01_FROZEN_AUTHORITY\04_HWS_3.5.0",
  "01_FROZEN_AUTHORITY\05_EUROPE_1890_CAPABILITY_PACK",
  "01_FROZEN_AUTHORITY\06_STYLE_AND_TERMINOLOGY",
  "80_ENGINEERING_ARCHIVE\01_EP_PROGRAM",
  "80_ENGINEERING_ARCHIVE\02_CAPABILITY_CANDIDATES",
  "80_ENGINEERING_ARCHIVE\03_GOVERNANCE_AND_AUTHORIZATIONS",
  "80_ENGINEERING_ARCHIVE\04_EVIDENCE_AND_REGISTRIES",
  "80_ENGINEERING_ARCHIVE\05_ACCOUNT_MIGRATION",
  "80_ENGINEERING_ARCHIVE\06_PROJECT_STATE_AND_ROADMAP",
  "80_ENGINEERING_ARCHIVE\07_HWS_ENGINEERING",
  "90_LEGACY_ARCHIVE\01_OLD_HWS",
  "90_LEGACY_ARCHIVE\02_OLD_1891_1918_TIMELINE",
  "98_UNCLASSIFIED_REVIEW",
  "99_DUPLICATE_QUARANTINE"
)

function Dest([string]$n) {
  if ($n -match '\(\d+\)' -or $n -eq "更新后的 ZIP.zip") { return "99_DUPLICATE_QUARANTINE" }

  if ($n -eq "ELBA_WORLD_EUROPE_1890_DAY1_LAUNCH_PACKAGE_v1.0.0.zip" -or
      $n -like "EUROPE_1890_DAY1_LAUNCH_PACKAGE_*1.0.0*") { return "00_ACTIVE_SIMULATION\01_DAY1_LAUNCH_PACKAGE" }

  if ($n -like "*DAY1_LAUNCH_AUTHORITY*" -or $n -like "*CANONICAL_RUN_*_AUTHORIZATION*") {
      return "00_ACTIVE_SIMULATION\02_LAUNCH_AUTHORITY"
  }

  if ($n -like "*CANONICAL_RUN_*" -or $n -like "*ACTUAL_REALIZATION_RUN_*") {
      return "00_ACTIVE_SIMULATION\03_CANONICAL_RUNS"
  }

  if ($n -like "ELBA_WORLD_PRE_SIMULATION_BASELINE*") { return "01_FROZEN_AUTHORITY\01_PRE_SIMULATION_BASELINE" }
  if ($n -like "FOUNDATIONAL_CANON_*") { return "01_FROZEN_AUTHORITY\02_FOUNDATIONAL_CANON" }
  if ($n -eq "AUTHORIAL_WORLD_STRUCTURE_RESOLUTION_1890_v1.0.md") { return "01_FROZEN_AUTHORITY\03_AUTHORIAL_STRUCTURE" }

  if ($n -in @("HWS_3.5.0_RELEASE.zip","HWS_3.5.0_RELEASE.sha256","HWS_3.5.0_RELEASE_MANIFEST.json",
               "HWS_3.5.0_SHA256SUMS.txt","HWS_3.5.0_GOVERNANCE_ACCEPTANCE.json")) {
      return "01_FROZEN_AUTHORITY\04_HWS_3.5.0"
  }

  if ($n -eq "ELBA_WORLD_EUROPE_1890_CAPABILITY_PACK_DYNAMIC_CAMPAIGN_HARDENED_CANDIDATE_v1.3.0.zip" -or
      $n -like "EUROPE_1890_DYNAMIC_CAMPAIGN_HARDENED_CANDIDATE_*1.3.0*" -or
      $n -eq "EUROPE_1890_CAMPAIGN_QUALIFICATION_ACCEPTANCE_v1.3.0.json") {
      return "01_FROZEN_AUTHORITY\05_EUROPE_1890_CAPABILITY_PACK"
  }

  if ($n -in @("HISTORICAL_PROSE_STYLE_STANDARD_v1.0.md","CONTROLLED_TERMINOLOGY.md")) {
      return "01_FROZEN_AUTHORITY\06_STYLE_AND_TERMINOLOGY"
  }

  if ($n -like "HWS_3.0.2*" -or $n -like "HWS_3.1_*" -or
      $n -eq "HWS_3.2.0_RELEASE.zip" -or $n -eq "HWS_3.4.0_RELEASE.zip" -or
      $n -like "HWS_3.4.1*" -or $n -eq "HWS_3.5.0_ACCEPTANCE_CANDIDATE.json") {
      return "90_LEGACY_ARCHIVE\01_OLD_HWS"
  }

  if ($n -in @("厄尔巴岛世界线_1814-1918年2月_史学文学.md",
               "厄尔巴王国军事力量档案_1814-1918年2月.md",
               "厄尔巴王国国家详述_1918-02-28冻结点.md")) {
      return "90_LEGACY_ARCHIVE\02_OLD_1891_1918_TIMELINE"
  }

  if ($n -like "EP1_*" -or $n -like "EP2_*" -or $n -like "EP7_*" -or $n -like "EP10_*" -or
      $n -like "EUROPE_1890_EP0_*" -or $n -like "ELBA_WORLD_EUROPE_1890_EP1_*" -or
      $n -like "ELBA_WORLD_EUROPE_1890_EP7_*") {
      return "80_ENGINEERING_ARCHIVE\01_EP_PROGRAM"
  }

  if ($n -eq "ELBA_WORLD_EUROPE_1890_CAPABILITY_PACK_RELEASE_CANDIDATE_v1.0.0.zip" -or
      $n -eq "ELBA_WORLD_EUROPE_1890_CAPABILITY_PACK_CAMPAIGN_CANDIDATE_v1.1.0.zip" -or
      $n -like "ELBA_WORLD_EUROPE_1890_CAPABILITY_PACK_DYNAMIC_CAMPAIGN_CANDIDATE_v1.2.0*" -or
      $n -like "EUROPE_1890_CAPABILITY_PACK_RC_*" -or $n -like "EUROPE_1890_CAMPAIGN_CANDIDATE_*" -or
      $n -like "EUROPE_1890_DYNAMIC_CAMPAIGN_CANDIDATE_*" -or $n -like "EUROPE_1890_RC_GOVERNANCE_REVIEW_*") {
      return "80_ENGINEERING_ARCHIVE\02_CAPABILITY_CANDIDATES"
  }

  if ($n -like "*AUTHORIZATION*" -or $n -like "*GOVERNANCE_REVIEW*" -or $n -like "*WORK_HANDOFF*" -or
      $n -eq "AUTHORIAL_WORLD_STRUCTURE_DECISION_REQUIRED.json") {
      return "80_ENGINEERING_ARCHIVE\03_GOVERNANCE_AND_AUTHORIZATIONS"
  }

  if ($n -in @("entity_identity_registry.json","provenance_registry.json","EUROPE_WIDE_EVIDENCE_COVERAGE_CLOSURE.json",
               "CAMPAIGN_QUALIFICATION_MATRIX.json","CAMPAIGN_QUALIFICATION_REPORT.md","FINAL_QUALIFICATION_REPORT.md",
               "COMPLETE_VALIDATION.json","QUALIFICATION.json")) {
      return "80_ENGINEERING_ARCHIVE\04_EVIDENCE_AND_REGISTRIES"
  }

  if ($n -like "ELBA_WORLD_ACCOUNT_MIGRATION_*" -or $n -like "ELBA_WORLD_PRIVATE_ACCOUNT_SYNC_*" -or
      $n -like "PRIVATE_ACCOUNT_*" -or $n -like "PRIVATE_WORK_*") {
      return "80_ENGINEERING_ARCHIVE\05_ACCOUNT_MIGRATION"
  }

  if ($n -like "ELBA_WORLD_EUROPE_1890_PROGRAM_BASELINE_*" -or $n -like "EUROPE_1890_ROADMAP_*" -or
      $n -like "PROJECT_STATE_*") {
      return "80_ENGINEERING_ARCHIVE\06_PROJECT_STATE_AND_ROADMAP"
  }

  if ($n -in @("HWS_CORE_CHANGE_REQUIRED.md","HWS_CORE_COMPATIBILITY_AUDIT.json")) {
      return "80_ENGINEERING_ARCHIVE\07_HWS_ENGINEERING"
  }

  return "98_UNCLASSIFIED_REVIEW"
}

function Hash([string]$p) {
  return (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()
}

# 当前关键正式文件哈希保护
$Critical = @{
  "ELBA_WORLD_EUROPE_1890_DAY1_LAUNCH_PACKAGE_v1.0.0.zip" = "344ef5235b3479c7a695cf6de988725434b91bf4778455f6703b469788912f0b"
  "ELBA_WORLD_PRE_SIMULATION_BASELINE_v1.0.zip" = "d65c1a4ede3b1f52cd1e84616dd2d36455a3fc692c0dc49ddeca4df2abca838d"
  "ELBA_WORLD_PRE_SIMULATION_BASELINE_ACCEPTANCE_v1.0.json" = "c12e2708996803193ecd213281adabd1dfddb807958c3846ce913ca12eff40c6"
  "ELBA_WORLD_EUROPE_1890_CAPABILITY_PACK_DYNAMIC_CAMPAIGN_HARDENED_CANDIDATE_v1.3.0.zip" = "114b8f2037a1194f2886c769df7efde7c890e14c2770341283a2a1b2b793055d"
  "HWS_3.5.0_RELEASE.zip" = "75a1eb96b2d0f3443e969dd1689abb960b4f925bcc16d34c99e41340c3f723af"
}

Write-Host ""
Write-Host "==== ELBA WORLD ORGANIZER ====" -ForegroundColor Cyan
if ($Execute) { Write-Host "MODE: EXECUTE" -ForegroundColor Yellow }
else { Write-Host "MODE: DRY RUN" -ForegroundColor Green }
Write-Host "ROOT: $Root"
Write-Host ""

# 对关键文件做保护性检查。若同名文件有多个，只要求至少一个副本匹配权威哈希。
foreach ($k in $Critical.Keys) {
  $matches = @(Get-ChildItem -LiteralPath $Root -File -Recurse | Where-Object { $_.Name -eq $k })
  if ($matches.Count -eq 0) {
    Write-Host "[NOT FOUND] $k" -ForegroundColor DarkYellow
    continue
  }
  $ok = $false
  foreach ($m in $matches) {
    if ((Hash $m.FullName) -eq $Critical[$k]) { $ok = $true; break }
  }
  if (-not $ok) {
    Write-Host "[HASH FAIL] $k" -ForegroundColor Red
    Write-Host "脚本停止：关键权威文件哈希不匹配。" -ForegroundColor Red
    exit 2
  }
  Write-Host "[HASH OK] $k" -ForegroundColor DarkGreen
}

$files = @(Get-ChildItem -LiteralPath $Root -File | Where-Object { $Generated -notcontains $_.Name })
$plan = foreach ($f in $files) {
  [PSCustomObject]@{
    FileName = $f.Name
    SizeBytes = $f.Length
    SHA256 = Hash $f.FullName
    Destination = Dest $f.Name
  }
}

$planPath = Join-Path $Root "ELBA_WORLD_ORGANIZATION_PLAN.csv"
$plan | Sort-Object Destination,FileName | Export-Csv -LiteralPath $planPath -NoTypeInformation -Encoding UTF8

Write-Host ""
Write-Host "计划文件：$planPath" -ForegroundColor Cyan
$plan | Group-Object Destination | Sort-Object Name | ForEach-Object {
  Write-Host ("[{0}] {1} files" -f $_.Name,$_.Count) -ForegroundColor Cyan
  $_.Group | Sort-Object FileName | ForEach-Object { Write-Host ("  - " + $_.FileName) }
}

if (-not $Execute) {
  Write-Host ""
  Write-Host "DRY RUN 完成：没有移动、覆盖或删除任何文件。" -ForegroundColor Green
  Write-Host "确认计划后，双击 ORGANIZE_ELBA_WORLD_APPLY.bat。" -ForegroundColor Green
  exit 0
}

$before = Join-Path $Root "ELBA_WORLD_FILE_INVENTORY_BEFORE_ORGANIZATION.csv"
Get-ChildItem -LiteralPath $Root -File -Recurse |
  Where-Object { $_.Name -ne "ELBA_WORLD_FILE_INVENTORY_BEFORE_ORGANIZATION.csv" } |
  ForEach-Object {
    [PSCustomObject]@{
      RelativePath = $_.FullName.Substring($Root.Length).TrimStart('\')
      SizeBytes = $_.Length
      SHA256 = Hash $_.FullName
    }
  } | Sort-Object RelativePath | Export-Csv -LiteralPath $before -NoTypeInformation -Encoding UTF8

foreach ($d in $Dirs) {
  $p = Join-Path $Root $d
  if (-not (Test-Path -LiteralPath $p)) { New-Item -ItemType Directory -Path $p -Force | Out-Null }
}

$log = Join-Path $Root "ELBA_WORLD_ORGANIZATION_LOG.txt"
"ELBA WORLD ORGANIZATION LOG - $(Get-Date -Format o)" | Set-Content -LiteralPath $log -Encoding UTF8

foreach ($x in $plan) {
  $src = Join-Path $Root $x.FileName
  if (-not (Test-Path -LiteralPath $src)) { continue }
  $dstDir = Join-Path $Root $x.Destination
  $dst = Join-Path $dstDir $x.FileName

  if (Test-Path -LiteralPath $dst) {
    Write-Host "[SKIP: TARGET EXISTS] $($x.FileName)" -ForegroundColor Yellow
    "[SKIP TARGET EXISTS] $($x.FileName)" | Add-Content -LiteralPath $log
    continue
  }

  Move-Item -LiteralPath $src -Destination $dstDir
  Write-Host "[MOVED] $($x.FileName) -> $($x.Destination)" -ForegroundColor Green
  "[MOVED] $($x.FileName) -> $($x.Destination)" | Add-Content -LiteralPath $log
}

$after = Join-Path $Root "ELBA_WORLD_FILE_INVENTORY_AFTER_ORGANIZATION.csv"
Get-ChildItem -LiteralPath $Root -File -Recurse |
  Where-Object { $_.Name -ne "ELBA_WORLD_FILE_INVENTORY_AFTER_ORGANIZATION.csv" } |
  ForEach-Object {
    [PSCustomObject]@{
      RelativePath = $_.FullName.Substring($Root.Length).TrimStart('\')
      SizeBytes = $_.Length
      SHA256 = Hash $_.FullName
    }
  } | Sort-Object RelativePath | Export-Csv -LiteralPath $after -NoTypeInformation -Encoding UTF8

Write-Host ""
Write-Host "整理完成。未删除任何文件，未覆盖任何已有文件。" -ForegroundColor Green
Write-Host "请运行 tree /f，并重点查看 98_UNCLASSIFIED_REVIEW 与 99_DUPLICATE_QUARANTINE。" -ForegroundColor Cyan
