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
cube/sphere primitives, an 8-color palette and a sun (a directional light).

![Lights in the editor: a point light, a spot light (selected: its cone) and the sun](../docs/editor-lights.jpg)

**Lights.** The toolbar's Add menu adds a point light, a spot light or a sun
(the Light button a point light), above the camera's target and undoably. Every
light has an icon in the viewport, in its color (a click selects it); the
selected one shows its reach: a point light's range as three circles, a spot's
cone, a sun's direction as rays. The Inspector's Light section edits the
component (kind, color, intensity, range, cone angles, shadows) or adds one to
any entity; spots and suns shine along their entity's local -Y, so the Rotate
gizmo aims them. With two suns, the first in the hierarchy lights the scene
(the other's icon is dim). The Render Settings panel (a tab behind the
Inspector; Window menu) edits the scene's environment: the sun used when there is
no directional light, sky and ambient colors, exposure, shadows and cascades,
clusters and the debug views. All of it is saved in the `.lscene` (see
`eng/scene/README.md`) and undoable.

The toolbar controls playback, scene files, gizmos, undo and redo, and entity creation.
Use its sun button to switch themes or start with --light. The panels dock around the
3D viewport (`eng.ui`'s dock space): at first Hierarchy over View & Stats on the left
and Inspector (with Render Settings behind it) on the right. Drag the edges between them (double-click one to put it
back), drag tabs to reorder them or out to float them, and drag a floating panel onto
the targets that appear to dock it as a tab or beside a panel. The toolbar's Window
menu opens closed panels and resets the layout. The layout is kept in
`lane-out\editor_layout.txt` (or `editor_layout.txt` where there is no `lane-out\`),
read at startup. The viewport's rectangle is the camera's aspect and where picking
and the gizmo work. The status bar shows scene messages, frame timings and entity count.

## Controls

| Input | Action |
|---|---|
| `RMB` + drag + `W/A/S/D/Q/E` (+ `Shift`) | Fly camera |
| `Alt` + `LMB` drag | Orbit around target |
| `MMB` drag | Pan camera |
| Scroll wheel | Zoom |
| `LMB` click (viewport) | Pick entity (a light by its icon, else CPU ray-sphere) |
| `LMB` drag (gizmo) | Translate / Rotate / Scale selected entity |
| `W` / `E` / `R` | Switch gizmo to Move / Rotate / Scale (when not flying) |
| `Ctrl + Z` / `Ctrl + Y` | Undo / Redo |
| `F` | Frame selected entity (or whole scene) |
| `Delete` | Delete selected entity |
| `Ctrl + S` | Save current `.lscene` |
| `Esc` | Clear selection (or exit when nothing is selected) |

## Files

- `main.lane`: window/renderer bootstrap, builtin shapes, `.glb`/`.lasset`/`.lscene` loading, the default dock layout and its file, main loop, Play-mode preview.
- `state.lane`: `Editor` state, CPU ray-sphere picking (`pick_entity`), spawn/duplicate/delete, Play-in-Editor snapshot toggle (`toggle_play`).
- `camera.lane`: unified fly/orbit/pan/zoom `EditorCamera`, `camera_frame`, `camera_ray`, and `camera_view_proj_rect`/`camera_ray_rect` for the docked viewport.
- `overlay.lane`: near-plane-clipped 3D→2D projected ground grid and projection helpers via `eng.draw2d`.
- `gizmo.lane`: interactive 3D→2D Translate / Rotate / Scale gizmo with hover highlight, parent-local delta conversion, and undo coalescing.
- `overlay_lights.lane`: light icons, the selected light's range / cone / direction, picking by icon (`pick_light_icon`).
- `history.lane`: fixed-capacity POD undo/redo ring buffer with drag coalescing; light, environment and Add > Light (`spawn_light`) steps.
- `panel_light.lane`: the Inspector's Light section and the Render Settings panel.
- `panel_hierarchy.lane`: toolbar (with the Window menu) and hierarchy tree (`ui.tree_item`), Play/Stop, Move/Rot/Scale, Undo/Redo, Save/Load `.lscene`, primitive spawning.
- `panel_inspector.lane`: in-place entity name editing (`scene.name_buf`), visibility, scrubbable `ui.drag_f32` TRS, live GPU material RGB/roughness/metallic editing, parent & world bounds readout.
- `panel_stats.lane`: FPS, CPU/GUI/GPU pass timings (`render.pass_ns`), `DrawStats`, and culling/overlay toggles.
- `tests.lane`, `tests_lights.lane`: `lane test editor`.
