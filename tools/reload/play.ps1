# Build the selected game in its own project. The editor is shared.
param(
    [Parameter(Mandatory, Position=0)] [string]$Project,
    [int]$Frames = 0,
    [switch]$RebuildEditor
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot\..\..").Path
$file = (Resolve-Path -LiteralPath $Project).Path
if ([IO.Path]::GetExtension($file) -ne '.lproject') { throw 'Expected a game .lproject file.' }
$dir = Split-Path -Parent $file
if (!(Test-Path -LiteralPath "$dir\project.lane")) { throw 'Missing game project.lane.' }
$lane = if ($env:LANE) { $env:LANE } else { "$root\..\Lane-stages\bin\lane.exe" }

function Request-WorkingBuild([string]$Folder) {
    $reply = & $lane request --json $Folder build
    $result = $reply | ConvertFrom-Json
    if ($LASTEXITCODE -ne 0 -or $result.state -ne 'ok') {
        Write-Host $result.log
        throw "Build failed in $Folder"
    }
    return $result.working_dir
}

$gameBuild = Request-WorkingBuild $dir
if (!(Test-Path -LiteralPath "$gameBuild\game\game.dll")) { throw 'Missing game/game.dll output.' }
$editor = "$root\lane-out\editor\editor.exe"
if ($RebuildEditor -or !(Test-Path -LiteralPath $editor) -or !(Test-Path -LiteralPath "$root\lane-out\editor\.compiler")) {
    $build = Request-WorkingBuild $root
    $editor = "$build\editor\editor.exe"
}
$options = @($file, '--play', '--reload')
if ($Frames -gt 0) { $options += @('--frames', "$Frames", '--validation') }
Push-Location $root
try {
    & $editor @options
    if ($LASTEXITCODE -ne 0) { throw "Editor exited with $LASTEXITCODE" }
} finally {
    Pop-Location
}
