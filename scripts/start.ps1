# Starts the API, the worker and the website in the background, then opens the browser.
. (Join-Path $PSScriptRoot "common.ps1")

if (-not (Test-Path $EnvFile) -or -not (Test-Path (Join-Path $Frontend ".next\BUILD_ID"))) { Fail "Agency OS is not set up yet. Run Setup.cmd first." }
Stop-AgencyOS | Out-Null
Start-Sleep -Seconds 1
foreach ($port in $ApiPort, $WebPort) {
    if (Test-Port $port) { Fail "Another program is using port $port. Close it, then run Start.cmd again." }
}
New-Item -ItemType Directory -Force $RunDir | Out-Null
Say "Starting Agency OS"
$env:PYTHONUNBUFFERED = "1"
$started = @()

function Start-Part($name, $file, $arguments, $folder) {
    $process = Start-Process -FilePath $file -ArgumentList $arguments -WorkingDirectory $folder -WindowStyle Hidden -PassThru `
        -RedirectStandardOutput (Join-Path $RunDir "$name.log") -RedirectStandardError (Join-Path $RunDir "$name.errors.log")
    $script:started += @{ name = $name; id = $process.Id; started = $process.StartTime.Ticks.ToString() }
    [IO.File]::WriteAllText($PidFile, (ConvertTo-Json @($script:started)))
}

Start-Part "api" $VenvPython "-m uvicorn app.main:app --host 127.0.0.1 --port $ApiPort" $Backend
Start-Part "worker" $VenvPython "-m app.worker" $Backend
$node = (Get-Command node).Source
Start-Part "web" $node "node_modules\next\dist\bin\next start --hostname 127.0.0.1 --port $WebPort" $Frontend

$ready = $false
foreach ($second in 1..60) {
    Start-Sleep -Seconds 1
    try {
        # Goes through the website to the API and the database, so all three must be working.
        $reply = Invoke-WebRequest -UseBasicParsing -TimeoutSec 5 "http://127.0.0.1:$WebPort/api/health"
        if ($reply.StatusCode -eq 200) { $ready = $true; break }
    } catch { }
}
$worker = $started | Where-Object { $_.name -eq "worker" }
if (-not $ready -or -not (Get-Process -Id $worker.id -ErrorAction SilentlyContinue)) {
    foreach ($name in "api", "worker", "web") { Get-Content (Join-Path $RunDir "$name.errors.log") -Tail 8 -ErrorAction SilentlyContinue }
    Stop-AgencyOS | Out-Null
    Fail "Agency OS did not start. The messages above say why. Full logs are in the .run folder."
}
Say "Agency OS is running at http://localhost:$WebPort"
Write-Host "You can close this window. To stop Agency OS, run Stop.cmd."
Start-Process "http://localhost:$WebPort"
