# The collision benchmark, end to end (from this folder). Needs Jolt's source
# in third_party\JoltPhysics: git clone --depth 1 --branch v5.7.0
# https://github.com/jrouwe/JoltPhysics.git third_party\JoltPhysics
# (MIT; untracked, never committed), CMake and Visual Studio 2022.
$ErrorActionPreference = 'Stop'
$lane = if ($env:LANE) { $env:LANE } else { 'C:\Development\Lane-stages\bin\lane.exe' }
New-Item -ItemType Directory -Force results | Out-Null
Push-Location lane; & $lane build; Pop-Location
cmake -S jolt -B build -G "Visual Studio 17 2022" -A x64
cmake --build build --config Release -j
.\lane\lane-out\collision_bench\collision_bench.exe export ..\..\..\samples\sponza\assets\models\Sponza.glb results\scenarios.bin
.\lane\lane-out\collision_bench\collision_bench.exe run results\scenarios.bin results\lane.json
.\build\Release\jolt_bench.exe results\scenarios.bin results\jolt.json
python compare.py results\lane.json results\jolt.json results\table.md
