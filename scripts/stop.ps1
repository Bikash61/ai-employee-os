. (Join-Path $PSScriptRoot "common.ps1")
if (Stop-AgencyOS) { Say "Agency OS has stopped. Your data is safe." } else { Say "Agency OS was not running." }
