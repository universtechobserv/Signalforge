# Runs at Windows sign-in (installed by autostart-install.ps1): starts Docker Desktop if it isn't running, brings
# the SignalForge portal up, waits until it answers, then opens it in the default browser.
# A log of each run is kept in Signalforge\data\autostart.log.
$ErrorActionPreference = 'Continue'
$sf = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$log = Join-Path $sf 'data\autostart.log'
$url = 'http://localhost:8088'
New-Item -ItemType Directory -Force (Join-Path $sf 'data') | Out-Null
function Write-Log($m) { "$(Get-Date -Format s) $m" | Out-File -Append -Encoding utf8 $log }

$docker = (Get-Command docker -ErrorAction SilentlyContinue).Source
if (-not $docker) { $docker = Join-Path $env:ProgramFiles 'Docker\Docker\resources\bin\docker.exe' }
function Test-Docker { & $docker info *> $null; return $LASTEXITCODE -eq 0 }
function Test-Portal {
    try { return (Invoke-WebRequest -UseBasicParsing -TimeoutSec 3 "$url/api/overview").StatusCode -eq 200 } catch { return $false }
}

Write-Log 'sign-in: starting'
if (-not (Test-Docker)) {
    $desktop = Join-Path $env:ProgramFiles 'Docker\Docker\Docker Desktop.exe'
    if (-not (Get-Process 'Docker Desktop' -ErrorAction SilentlyContinue) -and (Test-Path $desktop)) {
        Start-Process $desktop
        Write-Log 'started Docker Desktop'
    }
    $deadline = (Get-Date).AddMinutes(8)
    while (-not (Test-Docker) -and (Get-Date) -lt $deadline) { Start-Sleep -Seconds 5 }
}
if (-not (Test-Docker)) { Write-Log 'Docker engine not ready after 8 minutes; giving up'; exit 1 }

# The container has restart: unless-stopped, so it usually comes back by itself. This covers the case where it was
# stopped or removed (make sf-portal-down).
if (-not (Test-Portal)) {
    Push-Location $sf
    & $docker compose up -d *>> $log
    Pop-Location
}
$deadline = (Get-Date).AddMinutes(3)
while (-not (Test-Portal) -and (Get-Date) -lt $deadline) { Start-Sleep -Seconds 3 }
if (Test-Portal) { Start-Process $url; Write-Log 'portal up; browser opened' }
else { Write-Log 'portal did not answer within 3 minutes; see: make sf-portal-logs' }
