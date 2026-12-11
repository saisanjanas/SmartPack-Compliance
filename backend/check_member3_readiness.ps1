$ErrorActionPreference = 'Continue'
$Backend = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Backend

Write-Host "`n========== SMARTPACK MEMBER 3 READINESS CHECK ==========" -ForegroundColor Cyan
Write-Host "Backend: $Backend"

Write-Host "`n[1/4] Running complete backend unit-test suite..." -ForegroundColor Yellow
python -m unittest discover -v
$TestExit = $LASTEXITCODE
Write-Host "UNIT_TEST_EXIT_CODE=$TestExit"

Write-Host "`n[2/4] Checking regulatory rule readiness..." -ForegroundColor Yellow
@'
from app.services.regulatory_rule_manager import get_all_rules, get_verified_rules, get_catalogue_statistics
rules = get_all_rules()
print("CATALOGUE_STATS:", get_catalogue_statistics())
print("RULES_TOTAL:", len(rules))
print("RULES_VERIFIED:", sum(r.get("verification_status") == "VERIFIED" for r in rules))
print("RULES_AUTOMATION_ENABLED:", sum(r.get("automation_status") == "ENABLED" for r in rules))
print("RULES_CURRENTLY_USABLE:", len(get_verified_rules()))
for r in rules:
    print("RULE:", r.get("rule_id"), "| verification=", r.get("verification_status"), "| automation=", r.get("automation_status"), "| effective_from=", r.get("effective_period", {}).get("effective_from"))
'@ | python -
$RulesExit = $LASTEXITCODE
Write-Host "RULE_CHECK_EXIT_CODE=$RulesExit"

Write-Host "`n[3/4] Checking Gemini SDK availability (no API call is made)..." -ForegroundColor Yellow
python -c "import importlib.util; print('GOOGLE_GENAI_INSTALLED=' + str(importlib.util.find_spec('google.genai') is not None))"
$GeminiExit = $LASTEXITCODE
Write-Host "GEMINI_IMPORT_CHECK_EXIT_CODE=$GeminiExit"

Write-Host "`n[4/4] Checking whether requirements mention the Gemini SDK..." -ForegroundColor Yellow
if (Select-String -Path '.\requirements.txt' -Pattern '^google-genai([<=>!~].*)?$' -Quiet) {
    Write-Host "GEMINI_REQUIREMENT_PRESENT=True"
} else {
    Write-Host "GEMINI_REQUIREMENT_PRESENT=False"
}

Write-Host "`n========== CHECK COMPLETE ==========" -ForegroundColor Cyan
Write-Host "Paste the full output here. No project files were changed."
