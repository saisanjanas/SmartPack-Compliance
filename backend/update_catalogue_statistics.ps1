$ErrorActionPreference = "Stop"

# Run this script from anywhere. It updates only the statistics object
# in Regulatory_Knowledge/regulatory_rule_catalogue.json.
$backendPath = Split-Path -Parent $MyInvocation.MyCommand.Path
$projectPath = Split-Path -Parent $backendPath
$cataloguePath = Join-Path $projectPath "Regulatory_Knowledge\regulatory_rule_catalogue.json"

if (-not (Test-Path -LiteralPath $cataloguePath)) {
    throw "Catalogue not found: $cataloguePath"
}

$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$backupPath = "$cataloguePath.bak_$timestamp"
Copy-Item -LiteralPath $cataloguePath -Destination $backupPath

$catalogue = Get-Content -LiteralPath $cataloguePath -Raw -Encoding UTF8 | ConvertFrom-Json
$rules = @($catalogue.rules)
$evidence = @($catalogue.evidence_records)
$amendments = @($catalogue.amendments)

$verified = @($rules | Where-Object { $_.verification_status -eq "VERIFIED" }).Count
$pending = @($rules | Where-Object { $_.verification_status -eq "PENDING_LEGAL_REVIEW" }).Count

$catalogue.statistics.evidence_records = $evidence.Count
$catalogue.statistics.total_rules = $rules.Count
$catalogue.statistics.verified_rules = $verified
$catalogue.statistics.pending_rules = $pending
$catalogue.statistics.total_amendments = $amendments.Count

$tempPath = "$cataloguePath.tmp"
$json = $catalogue | ConvertTo-Json -Depth 100
[System.IO.File]::WriteAllText($tempPath, $json, [System.Text.UTF8Encoding]::new($false))
Move-Item -LiteralPath $tempPath -Destination $cataloguePath -Force

Write-Host "Catalogue statistics updated successfully." -ForegroundColor Green
Write-Host "Rules: $($rules.Count)"
Write-Host "Verified: $verified"
Write-Host "Pending legal review: $pending"
Write-Host "Evidence records: $($evidence.Count)"
Write-Host "Amendments: $($amendments.Count)"
Write-Host "Backup: $backupPath"
