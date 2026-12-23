# Runs the automated tests against the separate agency_os_test database.
. (Join-Path $PSScriptRoot "common.ps1")
$url = Get-EnvValue "DATABASE_URL"
if (-not $url) { Fail "Run Setup.cmd first." }
$env:TEST_DATABASE_URL = "${url}_test"
Set-Location $Backend
& $VenvPython -m pytest -q
