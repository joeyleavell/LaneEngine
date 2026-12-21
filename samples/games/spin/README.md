# Spin

A minimal sample game behind [eng.game](../../../eng/game/README.md), there to keep the host honest: its own component (Spinner: speed and bob height), a step that turns each spinner and a pose that writes the turn into its entity. It draws nothing of its own.

Spin is bundled with LaneEngine and is a Lane project of its own: `project.imports` maps `eng` to the engine's modules (`../../../eng`), and nothing else of the engine. Build here with `lane request build`, run `lane test spin`, then open [Spin.lproject](Spin.lproject) in the editor (`..\..\..\lane-out\editor\editor.exe Spin.lproject`) and press Play; A and D change the spin, R restarts. To edit the step during Play, run `tools/reload/play.ps1 samples\games\spin\Spin.lproject` from the engine root ([native fixed-step reload](../../../docs/gameplay.md#native-fixed-step-reload)).
