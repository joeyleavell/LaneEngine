# The dynamics benchmark, end to end (from this folder): eng.physics against
# Jolt. Needs what run.ps1 needs. The Lane side is built with --release
# (LLVM), as Jolt is with MSVC's Release: the fair pair.
$ErrorActionPreference = 'Stop'
$lane = if ($env:LANE) { $env:LANE } else { 'C:\Development\Lane-stages\bin\lane.exe' }
New-Item -ItemType Directory -Force results | Out-Null
Push-Location lane; & $lane build . --release; Pop-Location
cmake -S jolt -B build -G "Visual Studio 17 2022" -A x64
cmake --build build --config Release -j --target jolt_dynamics
$cores = (Get-CimInstance Win32_Processor | Measure-Object NumberOfCores -Sum).Sum
$bench = '.\lane\lane-out\collision_bench\collision_bench.exe'
if (-not (Test-Path results\dynamics.bin)) {
    & $bench export-dynamics ..\..\..\samples\sponza\assets\models\Sponza.glb results\dynamics.bin
}
& $bench dynamics results\dynamics.bin results\lane_dyn.json results\lane_dyn.poses --threads $cores
# Jolt on one thread a core, and on every hardware thread: the table takes its better.
.\build\Release\jolt_dynamics.exe results\dynamics.bin results\jolt_cores.json results\jolt_cores.poses --threads $cores
.\build\Release\jolt_dynamics.exe results\dynamics.bin results\jolt_dyn.json results\jolt_dyn.poses
& $bench check results\dynamics.bin results\lane_dyn.poses | Out-File -Encoding ascii results\lane_check.txt
& $bench check results\dynamics.bin results\jolt_dyn.poses | Out-File -Encoding ascii results\jolt_check.txt
python compare_dynamics.py results\lane_dyn.json 'results\jolt_dyn.json,results\jolt_cores.json' results\lane_check.txt results\jolt_check.txt results\dynamics.md
