# editor

Native in-process scene editor built in Lane on `eng.scene`, `eng.render`,
`eng.draw2d`, `eng.ui`, and `eng.asset`. Its entities are `eng.world` entities
(`eng.scene` is the authoring layer over `eng.world`), the same model the
runtime uses.

```text
..\Lane\bin\lane.exe build
lane-out\editor\editor.exe [scene.lscene | model.glb | model.lasset] [--validation] [--frames N] [--light]
```

Launched with no arguments, the editor creates a starter scene with builtin
cube/sphere primitives and an 8-color palette.

The toolbar controls playback, scene files, gizmos, undo and redo, and entity creation.
Use its sun button to switch themes or start with --light. Hierarchy and View & Stats
dock on the left, Inspector on the right. The status bar shows scene messages,
frame timings and entity count.

## Controls

| Input | Action |
|---|---|
| `RMB` + drag + `W/A/S/D/Q/E` (+ `Shift`) | Fly camera |
| `Alt` + `LMB` drag | Orbit around target |
| `MMB` drag | Pan camera |
| Scroll wheel | Zoom |
| `LMB` click (viewport) | Pick entity (CPU ray-sphere) |
| `LMB` drag (gizmo) | Translate / Rotate / Scale selected entity |
| `W` / `E` / `R` | Switch gizmo to Move / Rotate / Scale (when not flying) |
| `Ctrl + Z` / `Ctrl + Y` | Undo / Redo |
| `F` | Frame selected entity (or whole scene) |
| `Delete` | Delete selected entity |
| `Ctrl + S` | Save current `.lscene` |
| `Esc` | Clear selection (or exit when nothing is selected) |

## Files

- `main.lane`: window/renderer bootstrap, builtin shapes, `.glb`/`.lasset`/`.lscene` loading, main loop, Play-mode preview.
- `state.lane`: `Editor` state, CPU ray-sphere picking (`pick_entity`), spawn/duplicate/delete, Play-in-Editor snapshot toggle (`toggle_play`).
- `camera.lane`: unified fly/orbit/pan/zoom `EditorCamera`, `camera_frame`, `camera_ray`.
- `overlay.lane`: near-plane-clipped 3D→2D projected ground grid and projection helpers via `eng.draw2d`.
- `gizmo.lane`: interactive 3D→2D Translate / Rotate / Scale gizmo with hover highlight, parent-local delta conversion, and undo coalescing.
- `history.lane`: fixed-capacity POD undo/redo ring buffer with drag coalescing.
- `panel_hierarchy.lane`: toolbar and hierarchy tree (`ui.tree_item`), Play/Stop, Move/Rot/Scale, Undo/Redo, Save/Load `.lscene`, primitive spawning.
- `panel_inspector.lane`: in-place entity name editing (`scene.name_buf`), visibility, scrubbable `ui.drag_f32` TRS, live GPU material RGB/roughness/metallic editing, parent & world bounds readout.
- `panel_stats.lane`: FPS, CPU/GUI/GPU pass timings (`render.pass_ns`), `DrawStats`, and culling/overlay toggles.
- `tests.lane`: `lane test editor`.
