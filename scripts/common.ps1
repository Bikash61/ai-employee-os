# Shared by the setup, start and stop scripts. Works with the PowerShell built into Windows.
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root "backend"
$Frontend = Join-Path $Root "frontend"
$EnvFile = Join-Path $Backend ".env"
$VenvPython = Join-Path $Backend ".venv\Scripts\python.exe"
$RunDir = Join-Path $Root ".run"
$PidFile = Join-Path $RunDir "processes.json"
$ApiPort = 8010
$WebPort = 3000

function Say($text) { Write-Host ""; Write-Host $text -ForegroundColor Cyan }
function Fail($text) { Write-Host ""; Write-Host $text -ForegroundColor Red; exit 1 }

# Runs a program and stops the script if it fails.
function Invoke-Step($what, [scriptblock]$command) {
    Say $what
    & $command
    if ($LASTEXITCODE -ne 0) { Fail "Stopped: '$what' did not finish. The messages above say why. It is safe to run this again." }
}

function Read-Hidden($prompt) {
    $secure = Read-Host $prompt -AsSecureString
    $pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
    try { return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($pointer) }
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($pointer) }
}

function Test-Port([int]$port) {
    $client = New-Object Net.Sockets.TcpClient
    try { $client.Connect("127.0.0.1", $port); return $true } catch { return $false } finally { $client.Dispose() }
}

function Get-EnvValue($name) {
    if (-not (Test-Path $EnvFile)) { return "" }
    foreach ($line in [IO.File]::ReadAllLines($EnvFile)) {
        if ($line.StartsWith("$name=")) { return $line.Substring($name.Length + 1) }
    }
    return ""
}

function Set-EnvValue($name, $value) {
    $lines = @()
    if (Test-Path $EnvFile) { $lines = @([IO.File]::ReadAllLines($EnvFile) | Where-Object { -not $_.StartsWith("$name=") }) }
    $lines += "$name=$value"
    # No byte-order mark: it would corrupt the first setting's name.
    [IO.File]::WriteAllLines($EnvFile, [string[]]$lines, (New-Object Text.UTF8Encoding $false))
}

# Stops only processes that start.ps1 started. The start time guards against Windows reusing an ID.
function Stop-AgencyOS {
    if (-not (Test-Path $PidFile)) { return 0 }
    $stopped = 0
    # Assigned first because Windows PowerShell passes a JSON array down the pipeline as one item.
    $entries = Get-Content $PidFile -Raw | ConvertFrom-Json
    foreach ($entry in $entries) {
        $process = Get-Process -Id $entry.id -ErrorAction SilentlyContinue
        if ($process -and $process.StartTime.Ticks.ToString() -eq $entry.started) {
            & taskkill.exe /PID $entry.id /T /F | Out-Null
            $stopped++
        }
    }
    [IO.File]::WriteAllText($PidFile, "[]")
    return $stopped
}
