param([int]$TargetPid,[string]$InstallDir)
$ErrorActionPreference = 'SilentlyContinue'
while (Get-Process -Id $TargetPid -ErrorAction SilentlyContinue) {
    Start-Sleep -Milliseconds 250
}
$InstallDir = [System.IO.Path]::GetFullPath($InstallDir)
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
    'logs'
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
    try {
        $remaining = Get-ChildItem -LiteralPath $InstallDir -Force -ErrorAction Stop | Select-Object -First 1
        if (-not $remaining) {
            Remove-Item -LiteralPath $InstallDir -Force -ErrorAction Stop
        }
    } catch {
    }
}
Remove-Item -LiteralPath $PSCommandPath -Force -ErrorAction SilentlyContinue
