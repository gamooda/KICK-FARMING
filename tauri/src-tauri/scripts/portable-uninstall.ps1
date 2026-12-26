param([int]$TargetPid,[string]$InstallDir)
$ErrorActionPreference = 'SilentlyContinue'
while (Get-Process -Id $TargetPid -ErrorAction SilentlyContinue) {
    Start-Sleep -Milliseconds 250
}
$InstallDir = [System.IO.Path]::GetFullPath($InstallDir)
Set-Location -LiteralPath ([System.IO.Path]::GetTempPath())
Remove-ItemProperty -Path 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run' -Name 'RewardDock' -ErrorAction SilentlyContinue
$files = @(
    'RewardDock.exe',
    'config.json',
    'kick.session',
    '.RewardDock.update.zip',
    '.RewardDock.update.exe'
)
$directories = @(
    'cookies',
    'cache',
    'logs',
    'history'
)
foreach ($name in $files) {
    $target = Join-Path $InstallDir $name
    if (Test-Path -LiteralPath $target -PathType Leaf) {
        Remove-Item -LiteralPath $target -Force -ErrorAction SilentlyContinue
    }
}
foreach ($name in $directories) {
    $target = Join-Path $InstallDir $name
    if (Test-Path -LiteralPath $target -PathType Container) {
        Remove-Item -LiteralPath $target -Recurse -Force -ErrorAction SilentlyContinue
    }
}
if (Test-Path -LiteralPath $InstallDir -PathType Container) {
    for ($attempt = 0; $attempt -lt 12; $attempt++) {
        try {
            $remaining = Get-ChildItem -LiteralPath $InstallDir -Force -ErrorAction Stop | Select-Object -First 1
            if ($remaining) {
                break
            }
            Remove-Item -LiteralPath $InstallDir -Force -ErrorAction Stop
            if (-not (Test-Path -LiteralPath $InstallDir)) {
                break
            }
        } catch {
        }
        Start-Sleep -Milliseconds 300
    }
}
Remove-Item -LiteralPath $PSCommandPath -Force -ErrorAction SilentlyContinue
