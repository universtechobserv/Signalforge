# Makes the portal start with Windows: Docker Desktop starts at sign-in, and a Startup-folder shortcut runs
# portal-autostart.ps1, which brings the portal up and opens it in the browser.
#   install:  powershell -ExecutionPolicy Bypass -File autostart-install.ps1
#   remove:   powershell -ExecutionPolicy Bypass -File autostart-install.ps1 -Remove
param([switch]$Remove)
$ErrorActionPreference = 'Stop'
$script = Join-Path (Split-Path -Parent $MyInvocation.MyCommand.Path) 'portal-autostart.ps1'
$link = Join-Path ([Environment]::GetFolderPath('Startup')) 'SignalForge portal.lnk'

if ($Remove) {
    if (Test-Path $link) { Remove-Item $link -Confirm:$false }
    Write-Output "Removed $link. Docker Desktop's own 'Start when you sign in' setting is left as it is."
    exit 0
}

# 1. Docker Desktop: "Start Docker Desktop when you sign in". Only the AutoStart value changes; the rest of the file
#    is kept byte for byte. (Settings > General shows the same switch.)
foreach ($name in 'settings-store.json', 'settings.json') {
    $f = Join-Path $env:APPDATA "Docker\$name"
    if (-not (Test-Path $f)) { continue }
    $text = [IO.File]::ReadAllText($f)
    $new = $text -replace '"(AutoStart|autoStart)"\s*:\s*false', '"$1": true'
    if ($new -ne $text) {
        [IO.File]::WriteAllText($f, $new, (New-Object Text.UTF8Encoding $false))
        Write-Output "Docker Desktop will start at sign-in ($name)."
    }
}

# 2. The Startup-folder shortcut. A shortcut needs no admin rights and is easy to see and remove.
$shell = New-Object -ComObject WScript.Shell
$lnk = $shell.CreateShortcut($link)
$lnk.TargetPath = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
$lnk.Arguments = "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$script`""
$lnk.WorkingDirectory = Split-Path -Parent $script
$lnk.WindowStyle = 7
$lnk.Description = 'Start Docker and open the SignalForge portal'
$lnk.Save()
Write-Output "Installed $link"
Write-Output 'At each sign-in: Docker Desktop starts, the portal comes up, and http://localhost:8088 opens.'
