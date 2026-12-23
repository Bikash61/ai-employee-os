# First-time setup. Safe to run again: it keeps your settings and data.
. (Join-Path $PSScriptRoot "common.ps1")

Say "Checking what is installed"
$pythonExe = $null
foreach ($version in "3.14", "3.13", "3.12", "3.11") {
    $short = $version.Replace(".", "")
    # The first path is where the newer Python install manager puts it; the others are the classic installer's.
    foreach ($candidate in "$env:LOCALAPPDATA\Python\pythoncore-$version-64\python.exe",
                           "$env:LOCALAPPDATA\Programs\Python\Python$short\python.exe",
                           "$env:ProgramFiles\Python$short\python.exe") {
        if (-not $pythonExe -and (Test-Path $candidate)) { $pythonExe = $candidate }
    }
}
if (-not $pythonExe) { Fail "Python 3.11 or newer was not found. Install it from python.org, then run this again." }
if (-not (Get-Command node -ErrorAction SilentlyContinue)) { Fail "Node.js was not found. Install the LTS version from nodejs.org, then run this again." }
$nodeVersion = [version]((& node --version).TrimStart("v").Split("-")[0])
if ($nodeVersion -lt [version]"20.9.0") { Fail "Node.js $nodeVersion is too old. Install the LTS version from nodejs.org, then run this again." }
$psql = Get-ChildItem "$env:ProgramFiles\PostgreSQL\*\bin\psql.exe" -ErrorAction SilentlyContinue |
    Sort-Object { [double]($_.Directory.Parent.Name) } -Descending | Select-Object -First 1 -ExpandProperty FullName
if (-not $psql) { Fail "PostgreSQL was not found. Install version 16 or 17 from postgresql.org, then run this again." }
$drive = Get-PSDrive -Name $Root.Substring(0, 1)
if ($drive.Free -lt 3GB) { Fail "There is less than 3 GB free on this drive. Free some space, then run this again." }
Write-Host "Python: $pythonExe"
Write-Host "Node.js: $nodeVersion"
Write-Host "PostgreSQL: $psql"

Stop-AgencyOS | Out-Null

# ---------- Database ----------
if (-not (Get-EnvValue "DATABASE_URL")) {
    $dbPort = @(5432, 5433, 5434, 5435) | Where-Object { Test-Port $_ } | Select-Object -First 1
    if (-not $dbPort) { Fail "PostgreSQL is installed but not running. Open Services, start the one whose name begins with 'postgresql', then run this again." }
    Say "Creating the Agency OS database on port $dbPort"
    Write-Host "Your existing databases will not be touched."
    $connected = $false
    foreach ($try in 1..3) {
        $env:PGPASSWORD = Read-Hidden "Password for the PostgreSQL user 'postgres' (you chose it when installing PostgreSQL)"
        & $psql -h 127.0.0.1 -p $dbPort -U postgres -w -d postgres -tAc "SELECT 1" | Out-Null
        if ($LASTEXITCODE -eq 0) { $connected = $true; break }
        Write-Host "That did not work. Try again." -ForegroundColor Yellow
    }
    if (-not $connected) { Remove-Item Env:PGPASSWORD; Fail "Could not sign in to PostgreSQL. Check the password, then run this again." }
    $taken = & $psql -h 127.0.0.1 -p $dbPort -U postgres -w -d postgres -tAc "SELECT 1 FROM pg_roles WHERE rolname = 'agency_os' UNION ALL SELECT 1 FROM pg_database WHERE datname IN ('agency_os', 'agency_os_test')"
    if ($taken) { Remove-Item Env:PGPASSWORD; Fail "A database or user called agency_os already exists, but backend\.env is missing. Nothing was changed. Ask Claude how to reconnect it." }
    $bytes = New-Object byte[] 24
    $random = [Security.Cryptography.RandomNumberGenerator]::Create()
    $random.GetBytes($bytes); $random.Dispose()
    $dbPassword = -join ($bytes | ForEach-Object { $_.ToString("x2") })
    # Sent through standard input, so the new password never appears in a process list.
    @("CREATE ROLE agency_os LOGIN PASSWORD '$dbPassword';", "CREATE DATABASE agency_os OWNER agency_os;", "CREATE DATABASE agency_os_test OWNER agency_os;") |
        & $psql -h 127.0.0.1 -p $dbPort -U postgres -w -d postgres -q -v ON_ERROR_STOP=1
    $created = $LASTEXITCODE -eq 0
    Remove-Item Env:PGPASSWORD
    if (-not $created) { Fail "The database could not be created. The message above says why." }
    Set-EnvValue "DATABASE_URL" "postgresql+psycopg://agency_os:$dbPassword@127.0.0.1:$dbPort/agency_os"
    Set-EnvValue "COOKIE_SECURE" "false"
    Set-EnvValue "BUSINESS_TIMEZONE" "Australia/Sydney"
    # Only your Windows account can read the file that holds the password and API key.
    & icacls.exe $EnvFile /inheritance:r /grant:r "${env:USERNAME}:(F)" | Out-Null
}

# ---------- AI provider ----------
if (-not (Get-EnvValue "OPENAI_API_KEY") -and -not (Get-EnvValue "ANTHROPIC_API_KEY")) {
    Say "Which AI provider will your agents use?"
    Write-Host "1  Anthropic (Claude). Get a key at https://platform.claude.com"
    Write-Host "2  OpenAI. Get a key at https://platform.openai.com"
    Write-Host "3  Decide later. Tasks will wait until a key is added."
    Write-Host "API use is billed separately from a Claude or ChatGPT subscription."
    $choice = Read-Host "Type 1, 2 or 3"
    $keyName = @{ "1" = "ANTHROPIC_API_KEY"; "2" = "OPENAI_API_KEY" }[$choice.Trim()]
    if ($keyName) {
        $key = (Read-Hidden "Paste your API key (it stays hidden), then press Enter").Trim()
        if ($key) { Set-EnvValue $keyName $key; Write-Host "Saved in backend\.env on this computer only." }
    }
}

# ---------- Application ----------
Set-Location $Backend
if (-not (Test-Path $VenvPython)) { Invoke-Step "Preparing Python" { & $pythonExe -m venv .venv } }
Invoke-Step "Installing the backend" { & $VenvPython -m pip install --disable-pip-version-check -q -r requirements-dev.txt }
Invoke-Step "Setting up the database tables" { & $VenvPython -m alembic upgrade head }
& $VenvPython -m app.cli has-founder
if ($LASTEXITCODE -ne 0) { Invoke-Step "Creating your founder sign-in and 200 AI employees" { & $VenvPython -m app.cli setup } }
Set-Location $Frontend
Invoke-Step "Installing the website (a few minutes)" { & npm.cmd ci --no-audit --no-fund }
$env:API_URL = "http://127.0.0.1:$ApiPort"
$env:NEXT_TELEMETRY_DISABLED = "1"
Invoke-Step "Building the website" { & npm.cmd run build }

Set-Location $Root
Say "Setup is complete"
& (Join-Path $PSScriptRoot "start.ps1")
