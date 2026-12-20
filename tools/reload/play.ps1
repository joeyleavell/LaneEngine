# Run from an immutable working build so subsequent saves can link the editor.
param(
    [ValidateSet('Arena','Spin')] [string]$Game = 'Arena',
    [int]$Frames = 0
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot\..\..").Path
$lane = if ($env:LANE) { $env:LANE } else { "$root\..\Lane-stages\bin\lane.exe" }
Push-Location $root
try {
    $reply = & $lane request --json build
    $result = $reply | ConvertFrom-Json
    if ($LASTEXITCODE -ne 0 -or $result.state -ne 'ok') {
        Write-Output $result.log
        throw 'Lane build failed. If the ordinary editor.exe is locked, close it before the first reload build.'
    }
    if (!(Test-Path -LiteralPath "$($result.working_dir)\.compiler")) {
        throw 'This snapshot has no compiler identity. Update Lane and restart the project coordinator.'
    }
    $options = @("games/$($Game.ToLowerInvariant())/$Game.lproject", '--play', '--reload')
    if ($Frames -gt 0) { $options += @('--frames', "$Frames", '--validation') }
    & "$($result.working_dir)\editor\editor.exe" @options
    if ($LASTEXITCODE -ne 0) { throw "Editor exited with $LASTEXITCODE" }
} finally {
    Pop-Location
}
