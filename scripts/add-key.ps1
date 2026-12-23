# Adds or replaces an AI provider key without showing it.
. (Join-Path $PSScriptRoot "common.ps1")
if (-not (Test-Path $EnvFile)) { Fail "Run Setup.cmd first." }
$choice = Read-Host "1 for Anthropic, 2 for OpenAI"
$keyName = @{ "1" = "ANTHROPIC_API_KEY"; "2" = "OPENAI_API_KEY" }[$choice.Trim()]
if (-not $keyName) { Fail "Type 1 or 2." }
$key = (Read-Hidden "Paste your API key (it stays hidden), then press Enter").Trim()
if (-not $key) { Fail "Nothing was entered, so nothing changed." }
Set-EnvValue $keyName $key
Say "Saved"
& (Join-Path $PSScriptRoot "start.ps1")
