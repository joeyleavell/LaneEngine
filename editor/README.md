# editor

Native in-process scene editor built in Lane on `eng.scene`, `eng.render`,
`eng.draw2d`, `eng.ui`, and `eng.asset`. Its entities are `eng.world` entities
(`eng.scene` is the authoring layer over `eng.world`), the same model the
runtime uses.

```text
..\Lane\bin\lane.exe build
lane-out\editor\editor.exe [game.lproject | scene.lscene | model.glb | model.lasset] [--validation] [--frames N] [--light] [--select name] [--secondary] [--unattended] [--gpu-profiler]
```

Use `--secondary` to open on the first non-primary display only, and `--unattended` for an editor that
a script or an agent drives: it opens behind the other windows and does not take the focus.

A project can frame its startup scene by adding
`"startup_camera": {"position": [0, 2, 10], "target": [0, 1, 0]}`
to the `editor` object in its `.lproject`. Without a valid camera the usual
scene framing applies. Opening other scenes leaves that setting unused.

**Tools and AI agents.** The editor serves its commands on a named pipe for
`tools/mcp` (an MCP server: see `tools/mcp/README.md`), so an agent can edit the
open scene, make assets, take screenshots and build the game while you watch;
each of its edits is one undo step, and `notify_user` shows its messages in a
banner over the viewport. `--commands FILE` runs the same requests from a file
(answers on stdout), `--exit-after-commands` quits after them, `--no-remote`
leaves the pipe closed. If no secondary display is available the editor exits before creating a window.

**An editor nobody works in rests.** Three seconds after another window takes the keyboard, with the
mouse elsewhere, nothing loading and no tool waiting, it draws 30 frames a second; one that tools
started (`--pipe`, `--commands`, `--secondary`) draws 8, or 30 in Play. A command, a click or the mouse
over it wakes it at once. Read frame times within those three seconds, or measure with `--frames N`,
which never rests.

**Projects.** The editor works in a project (`eng/project/README.md`): a
`.lproject` named on the command line, else the sample project
(`samples\project\Sample.lproject`, from the repository's root), else the
last one opened. File > New Project makes one (a folder, its `.lproject`,
`assets\{models,textures,materials,audio}`, `scenes\` and a starter scene with a
sun) and File > Open Project opens another; the File menu also lists the
recent projects (`%APPDATA%\LaneEngine\recent.json`) and opens or saves a
scene. The project's startup scene opens with it. The asset database's roots
and cache come from the project, and so does the layout file. Scenes saved in
a project write model and material paths relative to it; absolute paths in
older scenes still load. With a scene or model argument, or with no project
at all, the editor starts as before: that file, or the starter scene (builtin
cube/sphere primitives, an 8-color palette and a sun).

**Content.** Under the viewport, Content (the asset browser) and Details (the
selected asset's viewer, then its file, what it uses and what uses it).
Content has the project's folder tree on the left and the folder shown on the
right, with a splitter between them (its place is kept with the layout):
- **the way:** back, forward and up buttons, and the folder's path
  (`Sample > assets > textures`): click a segment to go there. When the panel
  is too narrow for the tree, the tree folds away and the path is the way
  (its first segments give way to `...`); the first button shows or hides it;
- **the folder:** its folders first (double-click one to go in), then its
  assets, as tiles (a size slider) or a list (name, kind, size). Searching or
  choosing a kind looks in the folders under it too; the layers button does
  that always;
- search, a filter per kind, generated assets on or off, sort by name, size or
  date, rescan; a status line with the counts and the panel's cost;
- **right-click** an asset to open or view it, show it in Explorer or convert
  it again; a folder to open it or show it in Explorer; empty space for **New
  folder**, **New material** (Standard, or one of the material library's surface
  materials), **Import..**, **Show in Explorer** and **Rescan** in the folder
  shown. Empty folders are listed too;
- **drag a model** from the grid into the viewport: it is spawned where the
  ray under the cursor meets the ground (y = 0), selected, one undo step;
- **drag a material** (`.lmat`) onto an entity: it is assigned, one undo step.
  All the entities using a `.lmat` share its GPU row, so an edit shows on all
  of them at once;
- **double-click a scene** to open it (asking to save the current one when it
  has unsaved changes); double-click another asset to show it in Details.

**Viewers** (`editor/viewers`), the preview at the top of Details. It grows with the panel: for
a large view make Details larger, or drag its tab out to a window of its own. Drawn from `eng.assetdb`'s live preview:
- **model:** orbit (drag; wheel zooms), lit, normals or wireframe, its meshes
  and their LODs, the materials it uses;
- **texture:** zoom about the cursor and pan, mip level, channel (RGBA, R, G,
  B, A), sRGB or linear, the compressed image or its source, the PSNR of the
  compression;
- **material:** a lit sphere, cube or plane; base color, normal scale,
  roughness, metalness, emission with HDR intensity and ambient occlusion.
  Pick the same ORM texture for roughness/metalness and occlusion. Adjust UV
  tiling, offset and rotation globally or per texture. Surface controls include
  Unlit, Double sided, Opaque and Masked with a cutoff. Changes appear live.
  Save writes the `.lmat` and Revert reloads it.
- **effect** (a `.lfx`): it runs over a floor (hold it still, restart it, frame it; one that
  ends starts again), with its layers: add, duplicate, move, delete, name, or hide one in the
  preview only. Every setting of the chosen layer is below, with its color, opacity and size over
  life as a strip whose keys can be dragged. A change shows at once and is written to the file
  as you drag, so emitters in the scene follow; each finished edit is one undo step. A file that
  does not read shows why and is left alone. **New effect** in the Content panel's menu makes one;
  **Edit effect** in the Inspector's Particles section opens an emitter's;
- **audio:** the waveform, Play, Stop and Loop with a playhead, its length,
  rate and channels;
- **scene:** its thumbnail, entity and asset counts, Open.

**Nature** (Content: New, Nature...; in the Modeling window: Add, Nature...) has a picture of every tree,
plant and rock the engine can make, by kind, with a search; saplings, stumps and autumn are under
their species. Pick one to turn it, change its sliders and materials, get **Another One**, or make
several variations. The blue button puts it in the scene, plants it on the land with the brush, or
adds it to the open model. **Edit by Hand** opens a copy as an ordinary model. The pictures are made
the first time in the background and kept in `%LOCALAPPDATA%\LaneEngine\nature`.
**Whole places**, on top of its list, are a land with its ground, plants, stones, light and weather in one
go: into the open scene (one undo step), on the land you have, or as a new scene. The first time a
project gets one, its files take a minute or two to make; you can go on working meanwhile.

The Inspector's **Rendering** section shows the mesh an entity draws and a
**Material** picker: the scene's own materials, then the project's `.lmat`
files. Below it says where the material is kept (this scene, a model or a
file) and how many objects use it, since an edit changes them all. **Make
Unique** gives the object a copy of its own. **Save as Asset** writes a scene
material to `assets/materials` as a `.lmat`, which its users then draw with
(undo hands it back to the scene and leaves the file); a model's materials,
whose maps live in the model, and surface materials cannot be saved this way.
A scene material's color, roughness, metallic, emissive and intensity are
edited there; a file's in Details, with **Edit in Details**. Models, textures and materials changed on disk reload into the open
scene: a model's entities are remounted on its new meshes, a texture or
material rewrites the shared rows.

![Lights in the editor: a point light, a spot light (selected: its cone) and the sun](../docs/editor-lights.jpg)

**Viewport display.** The upper-right dropdown shows the active mode. Choose Lit,
Base Color (unlit), World Normals, Roughness, Metallic, Ambient Occlusion, Shadow
Cascades, Cluster Light Count, Scene Depth or Motion Vectors. The eye menu toggles
the grid, transform gizmo, selection bounds, light icons and selected light range.
Game View (G with viewport focus) temporarily switches to Lit and hides these
overlays. Press G again to restore the previous view. These controls are local to
the editor session and leave scene files and undo history unchanged.

**Lights.** The Add menu adds a point light, a spot light or a sun, above the
camera's target (or under the Hierarchy's selection) and undoably. Every
light has an icon in the viewport, in its color (a click selects it); the
selected one shows its reach: a point light's range as three circles, a spot's
cone, a sun's direction as rays. The Inspector's Light section edits the
component (kind, color, intensity, range, cone angles, shadows) or adds one to
any entity; spots and suns shine along their entity's local -Y, so the Rotate
gizmo aims them. With two suns, the first in the hierarchy lights the scene
(the other's icon is dim). The Render Settings panel (a tab behind the
Inspector; Window menu) edits the scene's environment: the sun used when there is
no directional light, sky and ambient colors, exposure, fog, shadows, reflections, wind, the season and
the rest of the look. What only costs frame time is in the **Quality** menu (below). All of it is saved in the `.lscene` (see
`eng/scene/README.md`) and undoable.

The Inspector and Render Settings use `eng.ui`'s value fields: Position,
Rotation (degrees) and Scale are one row each of X/Y/Z boxes (Scale's link
stays on: an object has one scale); colors are a swatch with R/G/B boxes and
a picker (material base color and light color in linear light, the sky and
ambient as packed sRGB), the sun's direction is one row of azimuth and
elevation. Drag a box, double-click or Ctrl+click to type, right-click to
reset (position and rotation to 0, scale to 1, a light to white). One drag,
typed value, reset or picker session is one undo step.

The top row is the editor's own title bar (`titlebar.lane`): the File (projects,
Open Scene, recent scenes, Save, Save As, Revert), Edit (Undo, Redo, Duplicate,
Delete, Frame Selection, with their keys), Add and Window menus, the project and
scene in the middle (`Sample > main`, a dot while there are unsaved changes), and
minimize, maximize and close. Its empty part moves the window like Windows' caption
(double-click maximizes, Aero Snap works, the maximize button offers Windows 11's
snap layouts). `--native-frame` keeps Windows' title bar instead.

The tool row under it (`toolbar.lane`) is one row: Save on the left (its dot: unsaved
changes), Play in the middle (green; while playing, Pause and a red Stop: Pause
freezes play mode's updates without restoring, Stop restores the scene), + Add and
the settings (theme, layout) on the right. + Add opens the Add menu: a
search field, the common things (empty, cube, sphere, the three lights), then the
project's models, filtered as you type (Up/Down, Enter). Right-click an entity in
the Hierarchy or viewport to select it and choose Add Child, Duplicate, Delete,
or Frame Selection. Add Child and the Hierarchy's + open the Add menu under the
selection (a sun stays at the root). Right-click empty space in either view to
add at the root. Escape dismisses the menu. A floating bar in the viewport's top left holds
Move/Rotate/Scale (W/E/R, Space for the next), World/Local, snapping (0.5 units, 15
degrees, 0.1 scale) and the fly speed in meters a second (a menu; opening a scene sets it by the scene's size); the keys are the viewport's while the mouse is
over it or it was clicked last, and not while typing or flying. In play mode the
viewport is framed in orange and editing waits: saving, adding, undo, duplicate,
delete, the gizmo, drops and the Inspector (`--play` starts in play mode). Start
with --light for the light theme. The panels dock around the
3D viewport (`eng.ui`'s dock space): at first Hierarchy over View & Stats on the left
Content and Details under the viewport, and Inspector
(with Render Settings behind it) on the right. Drag the edges between them (double-click one to put it
back), and drag tabs to reorder them. A tab dragged out becomes a window of its own, which can
go anywhere, on another monitor too (`popouts.lane`; six at most, more float inside the editor).
Resize it by its bottom right corner. Drag it by its title over the editor's window and onto
the targets that appear to dock it as a tab or beside a panel. The toolbar's Window
menu opens closed panels and resets the layout. In a project the layout is
kept in the project's `editor.layout` file (`.cache\editor_layout.txt`);
without one, in `lane-out\editor_layout.txt` (or `editor_layout.txt` where there
is no `lane-out\`). It is read at startup and when a project opens. The viewport's rectangle is the camera's aspect and where picking
and the gizmo work. The status bar shows scene messages, frame timings and entity count.

### GPU profiler

The viewport shading button opens **View Mode**. Choose **Lit** to return to normal shading.
Hover a category to open its views. **Geometry > Wireframe** draws visible mesh triangles
at the current LOD (also available with `--view 36`). Glass and separate passes such as
terrain, hair strands and particles are omitted. **Geometry** also holds depth, motion,
culling and its freeze switch. The material, lighting, voxel, ray and probe views each
have their own groups. **Reference** contains path tracing and real-time error.
While comparing, **Comparison settings** selects the picture and the part to measure.

**View & Stats** also switches what the renderer leaves out (Frustum, LOD, Occlusion, For the sun), for this session, and counts draws, what is hidden and, with Triangles, triangles. **Freeze culling** (there and in the view mode menu) keeps the draw lists as they are while you fly on; the **Culling and LODs** view mode tints surfaces by LOD and boxes what is not drawn, by the reason.

**Path Traced** in the view mode menu shows the picture that light would really make, on GPUs with ray queries: a path per pixel and frame, added up until something moves. The button counts the samples; the menu sets the bounces and where to stop (0: never). **Error of Real Time** compares the lit frame with it: side by side, too bright (red) or too dark (blue), or how visible the difference is, for all light or one part of it, with numbers ([eng.render.compare](../eng/render/compare/README.md)).

Click **GPU profiler** in View & Stats or launch with `--gpu-profiler`. Scroll the window for the full frame in execution order. Passes are grouped by technique: culling, shadows, light culling, GTAO, deferred shading, SSGI, SSR, fog, transparency and so on, each with its total. Each row shows microseconds and the fraction of GPU frame time. **Freeze frame** holds a single completed frame while rendering continues. The UI overlay has its own timestamp after tone mapping. Present and host barrier rows measure GPU synchronization only. They exclude display latency and CPU work.

### Rendering

Each selected mesh has a golden box fitted to its local bounds. It follows the
object's world transform. Its edges stay two pixels wide and fade behind geometry.
Viewport clicks and material drops use the unjittered object ID at the pointer.
The result arrives two frames later. Empty space clears selection. Light icons
and transform handles still respond immediately.

Use **Add** > **Fog volume** for a box at the camera target, or expand
**Fog volume** in an entity's Inspector to attach one to a moving object.
Select a box or sphere, then adjust its bounds with the transform gizmo and
**Half size** or **Radius**. The selected wireframe is blue for added fog and
orange for **Subtract fog**, which carves a clearing. **Soft edge** blends
the boundary. Albedo controls scattered light and emission adds light within
the volume.

Raise **Strength** under **Animated 3D noise** to see variation. **Tile size**
sets the repeat distance. **Wind** controls motion along the three world axes.
Set it to zero to freeze the pattern. **Erosion** opens gaps and **Turbulence**
adds finer detail. Local volumes work with global density at zero. Save with
Ctrl+S. A scene supports up to 32 volumes.

**Volume materials.** In a project with a material library (`build.dll("materials", ...)`
in its `project.lane`; `samples\materials\Materials.lproject` is one, see
`eng/material/README.md`), a fog volume's **Material** picks Standard or one of the
library's volume materials. A material shows its own parameters, made from its
parameter struct's fields and attributes (`@label`, `@range`, `@color`, `@tooltip`,
`@category`); edits undo like the volume's other fields. **Density** scales the
material's medium, and the shape, **Soft edge** and **Subtract fog** apply to every
material. The editor builds the library when the project opens, when a `.lane` file
under an asset root is saved, and from **Rebuild** in the **Shaders** panel. Any
working build reloads it within a second. A build that fails, or a library over its
budgets, leaves the loaded one running. The **Shaders** panel (a tab beside **Details**,
or **Window** > **Shaders**) shows the library's build, each domain's slots against its
budget and hard maximum, pipeline costs and build errors with file and line.

Choose **Shaders** > **New shader** to create a [metadata-driven library](../eng/shadergen/README.md). Edit the source under `src/shaders`. The editor watches that folder, regenerates registrations and rebuilds the project. Existing hand-written libraries retain their own registration workflow. **Usage** shows slot budgets (including built-in slots) and pipeline totals. **Custom shaders** groups project definitions by domain. Search by name or domain, expand a definition to inspect its parameter defaults and textures, and use **Open in FastIDE** to edit its source. Browse saved `.lmat` assets in **Content** > **Materials** and edit them in **Details**.

**File** > **Open Project in FastIDE** (or the code button left of **Add**) opens the project's folder (the one its `.lproject` is in) in FastIDE; a FastIDE window already on that folder takes it. A scene material's **Surface** in the Inspector (under **Rendering**) picks Standard or one of the library's surface materials, and shows that material's parameters, textures (**Pick** from the project's textures, **Clear**) and **Open in FastIDE**; each change is one undo step, and Play's stop puts them back. An `.lmat`'s **Surface** in the **Details** panel does the same for a file instance (saved with **Save**). The `set_surface_material` command does it for tools (`surface`, `values`, `textures`, `own`). **Post Processing**, beside **Content**, lists the scene's post-process materials, in the order they run: **Add** one of the library's, check or uncheck it, choose where it **Runs** (an HDR one after lighting or before tone mapping, the others after tone mapping or before UI, after anti-aliasing), **Up**, **Down** or **Remove** it, and edit its parameters (each change one undo step). At most 8, 4 at each point. **Open in FastIDE** (beside a fog volume's **Material**, and **Open in FastIDE** per definition in **Shaders**) opens the material's parameter struct, and **Open library in FastIDE** its `lane_materials`, in FastIDE with the library's project as the window's folder. Scenes save a volume's
material by name, its parameters by name and as bytes. A volume whose material the
library lacks is kept, and not drawn.

In **Render Settings** > **Volumetric fog**, set **Density** to 0.022 to try the
Sponza sample's fog, or to zero to turn fog off. **Base height** is world Y.
Set **Height falloff** to zero for uniform fog. **Fog distance** limits how far
fog accumulates. **Albedo** colors the scattered light. Positive **Anisotropy**
brightens fog toward lights. Right-click a field to reset it. Save the scene with Ctrl+S.

**Render Settings** > **Mist** fills the valleys out to the horizon: check **Mist**, then set
**Amount**, **Level** and **Softness**. **Pooling** at 0 makes one level sea over **Base height**.
A fog volume with **Seen from afar** on puts a bank where you want one, such as on a mountainside.

Open **Render Settings** beside the Inspector. It holds the scene's look, saved in the scene, with undo: **Sun**, **Lighting** (environment and ambient), **Exposure** (Manual at an EV100, Auto between two, or Camera, from the f-stop, shutter and ISO; compensation in all three), **Camera** (f-stop, shutter, ISO, sensor height, the view's focal length, and the focus: a distance, a point clicked in the view with Pick focus, or an entity with Follow selected; and **Depth of field**, with its largest blur and the aperture's blades; and **Motion blur**, by the shutter's time or an angle, with its longest blur and how much the camera's own motion counts), **Volumetric fog**, **Shadows** (distance and softness), **Ambient Occlusion** (strength, radius, power), **Global Illumination** (the Diffuse method: None, Screen Space or Voxel; the Specular method: None or Screen Space; it says when your quality runs less), **Bloom and tone mapping**, and **Advanced** (cascade splits, caster reach, the cluster range).

Lights are in real units: a point or spot light in lumens or candela, a sun in lux (buttons for full sun, overcast and moonlight), the environment and emissive colors in nits. A new light, sun or emissive color starts bright enough to see at the scene's current exposure. A new scene is daylight: 100,000 lux at EV 15. Scenes from before keep their numbers and their look (EV -0.26, where 1 nit shows as 1; their old exposure is the compensation).

### Reusable profiles

In **Content** > **Profiles**, click **New profile**. In **Details**, choose a type and, where applicable, a source layer, plant set or body of water. Enter a name and click **Save new profile**. This creates `assets/profiles/Name.lprofile` in the project. The editor refuses to overwrite an existing file.

Select a profile in **Content** (filter **Profiles**), then check its settings in **Details**. Check the target and click **Apply selected profile**. Applying copies the settings in one undoable edit. Save the scene or terrain to keep that edit. Later changes to the profile do not propagate. Referenced material and model files stay shared.

| Type | What transfers | What stays local |
| --- | --- | --- |
| Ground layer | Material, scale, rotation, bump and distribution rule | Grass and seasonal layer links, painted indices |
| Vegetation set | One named set, placement rules and model kinds | Density maps and individual placements |
| Biome | Ordered layers with their links, named grasses and vegetation sets | Heightfield, paths, water, paint and individual placements |
| Water | Color, clarity, ripples, foam and still water waves | Level, geometry, flow, bed and digging |
| Wind | Scene wind controls and butterflies | Seasonal regions |
| Atmosphere | Sky, air, clouds, fog and mist | Mist boundary, exposure and sun lighting |
| Post processing | Ordered post materials with parameters and insertion points | Tone mapping and quality |

Biome layers match by slot. A painted slot can therefore look different after applying a biome. Grasses and plant sets merge by name. Kind order matters for hand-placed plants. A profile that would drop layer slots or existing kinds, or substitute a hand-placed model, is refused. Check the destination project's model files, material files and shader library before reusing a profile across projects.

Profiles are versioned JSON authoring assets. The editor and the `material_profile` command use the same scene and terrain readers. Games still load the authored scene and terrain directly.

### Modeling

Low-poly models are made in the editor and kept as `.lmodel` files (`eng/model`): points, faces of
any number of corners, a color a face. The asset database bakes them to `.lasset` as it does a
`.glb`, so games and scenes use them like any other model.

The **Modeling** window is a real window of its own, to put on any monitor. **New > Model** in
Content makes an empty model in that folder, asks for its name and opens it, to add shapes to; **Add > Model** makes a box in `assets/models` and puts it
in the scene too. **Starting Shape**, on the right until the first change, makes it a cylinder, sphere or plane.
**Tab** opens the selected one, a double-click in Content opens any `.lmodel`, and the window has
**New Model** and **Open Model** too. The scene shows the file: it follows when the model is saved, by
Ctrl+S, closing the window, opening another model, Play or quitting.

- The bar: save, undo and redo (the window's own steps, not the scene's), **Points / Edges / Faces**
  (1, 2, 3), **Snap** (Shift+Tab; Ctrl held switches it for one drag, here and in the scene view), **Along Face** (N), **View** (a menu, also at the mouse with `` ` `` above Tab),
  **Fly** (Shift+F: how the right button moves the camera), **Place** (in the scene).
- At the top right of the view: the eye is **See Through** (Alt+Z: clicks and boxes reach what the model hides). The
  picker beside it says how the view draws the model: **Materials**, **Checker** (squares in place
  of the textures) or **Wireframe** (Shift+Z: every edge and no faces). Nothing else changes it.
- The keys are Blender's. **G / R / S** move, turn and scale with the mouse, no button held: X, Y or Z
  keeps to an axis (again: the face's own), Shift+X, Y or Z to the other two, Ctrl goes in steps. A
  click or Enter keeps it, a right click or Esc puts it back.
- A number typed meanwhile is the exact amount, in place of the mouse's: meters for a move (along X until
  an axis is chosen), degrees for a turn, times for a scale. So G X 2 Enter moves by 2 m along X. - turns
  it the other way (a scale by less than 0 mirrors, and the faces still look outward), Backspace takes a digit off; without any, the mouse has it again. The
  tools below take one too: Extrude, Inset and Bevel in meters, a sliding Loop Cut from 0 to 1.
- The tools on the left follow the mouse the same way, from the key or the button: Extrude (E),
  Inset (I), Bevel (Ctrl+B), Loop Cut (Ctrl+R: point at an edge, click, slide, click). Also Fill or
  Join (F), Merge (M), Delete (X), Paint (P), Select without handles (W). A tool is dim until
  something it works on is selected. A selects all, Alt+A none, Ctrl+I what is not selected instead.
- **L** selects all that hangs together with what is under the mouse, Ctrl+L with what is selected; Ctrl and
  + or - (beside the zero, or on the number pad) add a ring of faces around the selection or take one off.
- **H** hides what is selected, Shift+H everything else, Alt+H shows it all again: faces, or whole objects.
  What is hidden cannot be clicked, painted or selected. It is hidden in this window only: the scene has it,
  and so does the model when it is opened again.
- **View** looks from the front, back, right, left, top or bottom, without perspective (Ctrl+1, 3 and 7, with
  Shift the opposite side; Ctrl+5 switches the perspective by itself). Orbiting out of a side brings the
  perspective back. Home shows the whole model, `.` the selection, which the camera then orbits. **Lengths of
  Selected Edges** writes them in the view.
- **Snap to** steps, points, edges or faces (Ctrl+Shift+Tab, or under Moving): with Snap on or Ctrl held, a move,
  a dragged arrow or an extrude ends at what the mouse points at, on any object. The nearest moving point goes there.
- **Turn around** the middle, the 3D cursor, what was selected last, or each piece or object by itself
  (Ctrl+.). C puts the 3D cursor under the mouse, Shift+C at 0, 0, 0.
- **Falloff** (O): what is near comes along with the selection, less the farther it is. The wheel changes how far
  while it moves.
- The wheel gives a loop cut more cuts and a bevel more segments, while they follow the mouse. With points
  selected, Bevel cuts off the corners. **G G** slides along the edges beside the selection.
- Under **Edit**: Connect (J: cut a face between two points), Rip (V: tear apart, the side at the mouse
  follows it), Dissolve (Ctrl+X: take out, no hole), Merge Close (Shift+M), Subdivide, Triangles (Ctrl+T), Quads
  (Alt+J), Flip (Alt+N), Face Outward (Shift+N). Fill (F) also bridges two borders with different numbers of edges.
- **Unwrap** (U, or on the right) lays faces out flat, side by side in one picture, all at the same scale, so
  that every spot has its own place in it. **Mark Seam** says where it is cut: along the selected edges, or
  around the selected faces. Seams are red and are saved. What cannot lie flat between its seams is cut further,
  and the line below says so. **Automatic Unwrap** cuts where the model bends most, whatever its seams; **Seams
  from Texture** then marks where that was, to change it. While faces are what is selected, only those are
  unwrapped; else the whole object, or all selected objects in one picture. The view's
  **Checker** mode shows how it lies: even squares lie well.
- The **UV pane** (Shift+U, or in the View menu) shows the pieces in their picture, over the texture or the checker. It
  splits the view; drag it by its title to another side, or its edge to size it. What is selected there is
  selected on the model, and the other way round. Click a piece, Shift+click for more, or drag a box; drag a piece to
  move it, a corner of the box to scale it, the knob to turn it. **G / R / S** work there too, with X, Y, typed
  amounts and Ctrl for steps. The right button moves the picture, the wheel zooms, Home shows all of it, `.` the
  selection. **Pack** puts every piece in the picture, none over another, as large beside each other as they are;
  **Same Scale** makes them as large as they are on the model. In Objects mode Pack takes all selected objects.
- **Painting and holes.** An object with a cut-out material keeps its holes when it is painted, and the saved material is a
  cut-out too. A **Holes** layer (+ in Layers) changes what is there and no color: the brush cuts, **Torn** frays the edge,
  **Mend** (E) puts back, also where the material itself has a hole. Hide or delete the layer and all is as before. A material
  layer with **Cut out** has its own material's holes. Paintings without holes are saved as they always were; one with holes
  cannot be opened by an older editor.
- Under **Whole Model**: what lies at 0, 0, 0, where the scene turns the model around. Copies that are in a
  scene already move by as much.
- On the right: the last tool's amount (change it and the tool runs again), smooth and hard edges,
  the face colors, the live mirror, roughness and metalness. A click on the palette colors the
  selected faces.
- The view: click to select, Shift to add, drag a box, double-click an edge for its loop. Shift and
  drag a move handle to extrude. Drag with Alt and the left button to orbit, with the middle one to pan,
  and use the wheel to zoom. With **Fly** on, the right button looks around and W A S D, Q and E fly while
  it is held, as in the scene view; off, it orbits until one of those keys is used. The project's cache
  remembers which. Space goes from the move handles to rotate to scale.

**A model can have several objects**, up to 64, in the **Hierarchy** pane. It is above the options on
the right; drag it by its title to below them, to either side of the view, or over the view, where it
floats. It stays in the window, and where it is is kept in the project's cache. **Objects** (4, or
Tab to and fro) selects whole objects: click, Shift+click, a box; G, R, S and the handles then move all of
them, X deletes them, all of them too, a color paints them. In the other modes one object is worked on; a click on another,
in the pane or the view, changes to it. Shift+D duplicates the selected objects, or faces, and moves the
copy. **Add** (Shift+A) puts a box, cylinder, sphere, plane, cone, torus, ball or grid beside them, selected; until it is
changed, **Starting Shape** has its number of sides. **Separate Selected Faces**
makes them an object; a row's menu has **Join**. A mirrored object mirrors around the model's middle, also
when it is moved. The eye hides one in this window only. Each has its own mirror; roughness and metalness
are the model's. To the engine it stays one model: one asset, one entity. Files with more than one object
say `"lane_model": 2`, which older editors refuse rather than lose objects.
- Objects can be under one another: drag a row onto another in the Hierarchy (onto no row: out again), or
  Ctrl+P puts the selected ones under the one selected last, Alt+P takes them out. What is under an object
  moves, turns, scales and is duplicated with it; deleting it moves them up. Each has an **Origin**, the dot,
  which it turns around and where its mirror stands: type it, or put it at the object's **Middle**, **Bottom**
  or the **Selection** (a hinge's edge).

**Materials.** Under **Material**, a click on one of the project's `.lmat` files gives it to the selected
faces, or objects in the Objects mode; or drag one from Content onto a face. A color then tints it. The view
shows its color and normal map. The texture lies flat on each face, a repeat a meter, and goes on straight
in the next face and over what is cut, beveled or pulled out. **Size**, **Turn** and **Offset** change that.
**Fit to Face** puts one repeat just over each face, which then has UVs of its own, that the tools carry
along; **Lay Flat** goes back. A moved object takes its texture along. In the scene a model has a part for
each of its materials (32 at most); one that was given another material there keeps it. Scenes that are not
open get new parts when they are opened, and keep them once saved. Files with any of this say
`"lane_model": 3`; the others are written as before.

**Any model can be edited.** Tab on an object, or **Edit Model** in its menu, opens what it draws. For a
`.glb`, `.fbx` or `.lasset` that is an editable copy, a `.lmodel` beside the original, which stays as it
is; the object then draws the copy (one undo step; other objects with the original keep it).
**Edit a Copy as Model** in Content makes the copy alone. Triangles are joined into four-cornered faces
where they lie flat and their texture goes on over the edge. The copy keeps the UVs and the materials:
`.lmat` files that the original names, and those it holds itself, which are written to a folder beside the
copy (`tree_materials` for `tree.lmodel`) with their images as they were in it. A material that is only a color
becomes face colors, and so do vertex colors, one a face. Skeletons are not kept; 32 materials and 30,000
triangles are the most.
A character in the scene stays as it is, since the copy could not move.

The keys are the window's while the mouse is over it or it was clicked last. The tool command
`edit_model` runs the same tools: with `watch` its steps show in the window one after another, each a
`Ctrl+Z`, and `Esc` stops them. `get_model` says what a model is made of and `model_screenshot` shows it
from any side, or the whole window. Bounced light does not see face colors.

### Terrain

The **Terrain** tab beside **Content** makes a terrain for the scene, or opens a `.lterrain` file. The
scene then stands on it: new entities and dropped assets land on the ground, and Play walks on it.

Select a mode at the top of **Terrain**. On narrow docks use the **Mode** menu.
Wide docks keep brush controls, the palette and selected item settings in separate scrolling panes.
Switching modes turns off the previous brush. Press Esc or choose **Off** to stop editing the viewport.

- **Sculpt** has Raise, Lower, Smooth, Flatten and Noise. Hold Shift to reverse Raise or Lower,
  or Ctrl to smooth. Each stroke is one undo step. Terrain updates while dragging. Trees
  and their collision trunks update together on release for sculpt and paint strokes.
- **Paint** selects one of up to 31 material layers. Edit its distribution rules or assign
  a grass. Paint overrides the rules, Erase restores them and Hole cuts away ground.
- **Grass** edits a grass type. Choose it on a layer in Paint to make it grow there.
- **Foliage** selects a plant set. Grow and Thin paint density, Place adds one model from
  the selected set and Remove takes away hand-placed plants. Edit spacing, slopes,
  heights, patches and ground layers in the selected set. Model settings control
  shares, sizes, seasonal leaf colors and [growth variation](../eng/plants/README.md#where-they-stand).
- **Setup** holds the terrain file, dimensions and procedural shape. Reshape regenerates
  the heights, replacing sculpted changes while keeping paint. It also contains heightmap import.
- **Water** lists rivers and still water. **Add River**, then click its points on the ground going downstream
 ; **Add Still Water**, then click its outline. Each has its
  depth, banks, the material of its bed, and its color, clearness, ripples and foam, and still water its
  swell: long low waves that what floats rides on. **Foam on waves** gives those white crests, surf at the shore, and a
  ring and a wake to ships. A ship's **Dry hull** in the Inspector
  keeps the water from being drawn inside it. The land is dug when a river has two points, or an outline three.
- **Import** stretches a 16-bit gray PNG or a square `.r16`/`.raw` over the terrain.

`Ctrl+S` saves the terrain with the scene, only the tiles that changed. Tools do the same with
`create_terrain`, `get_terrain`, `set_terrain`, `edit_terrain` and `import_heightmap`
([tools/mcp](../tools/mcp/README.md)). How it works: [eng.terrain](../eng/terrain/README.md).

### Quality

The toolbar's **Quality** button shows the current preset and opens its menu: **Low**, **Medium**, **High** (the default) or **Ultra** for everything, then one setting per group (anti-aliasing, sun shadows, local shadows, fog, ambient occlusion, global illumination, reflections, stochastic lights) and **Advanced**. A mix shows as **Custom**.

Quality is yours, not the scene's: it is kept in `%APPDATA%\LaneEngine\quality.json`, makes no undo step and does not mark the scene unsaved. The rule for a new setting: if an artist would be upset that it changed, it belongs to the scene; if only frame time and noise change, it is quality. Where both have a say, the scene says what it wants and quality can only scale it down (`render.combine`, `eng/render/quality.lane`).

`--quality LEVEL` starts the editor at a preset without saving it. Runs for tools (`--commands`, `--frames`, `--pipe`) start at High and never read or write your choice. The `set_quality` command changes the running editor and leaves the saved choice alone.

A scene saved with quality settings in it still loads: they are ignored, and the log names the ones that were not at their default. The next save leaves them out.

## Selecting entities

Click an entity to select it. Ctrl-click toggles membership in either view.
Shift-click adds in the viewport and selects a range in the Hierarchy.
Ctrl+Shift-click adds a range. Ranges and Ctrl+A respect the Hierarchy filter.
Right-clicking a selected entity keeps the group and makes that entity active.

The last selected entity is the pivot for rotation and scale. The Inspector
shows the selection count and edits the active entity. Add Child uses that
entity as its parent. The gizmo, Frame Selection, Duplicate and Delete act on
the whole selection. Selected children follow their selected ancestors once.
Duplicate copies complete subtrees and selects the copies. One gizmo drag,
duplicate or delete is one undo step.

## Controls

| Input | Action |
|---|---|
| `RMB` click (viewport or Hierarchy) | Entity commands or Add at the root |
| `RMB` + drag + `W/A/S/D/Q/E` (+ `Shift`) | Fly camera (4 times as fast, up to 16 times the longer `Shift` is held) |
| Scroll wheel while flying | Fly faster or slower |
| `Alt` + `LMB` drag | Orbit around target |
| `MMB` drag | Pan camera |
| Scroll wheel | Zoom |
| `LMB` click (viewport) | Pick entity (a light by its icon, otherwise the visible mesh under the pointer) |
| `LMB` drag (gizmo) | Translate / Rotate / Scale selection |
| `W` / `E` / `R` | Switch gizmo to Move / Rotate / Scale (when not flying) |
| `Ctrl + Z` / `Ctrl + Y` | Undo / Redo |
| `F` | Frame selection (or whole scene) |
| `Shift + F`, or `RMB` click on an entity > **Go Here** | Fly to what is under the pointer, terrain too |
| `Ctrl + A` | Select all matching entities |
| `Ctrl + D` | Duplicate selection |
| `Delete` | Delete selection |
| `Ctrl + S` | Save current `.lscene` |
| `LMB` drag (Assets grid) | Drag a model into the viewport, or a material onto an entity |
| Double-click (Assets grid) | Open a scene; show any other asset in Details |
| `LMB` drag / wheel (a viewer) | Orbit a model or a material's shape / zoom; pan / zoom a texture |
| `Esc` | Clear selection (or exit when nothing is selected) |

## Files

- `main.lane`: window/renderer bootstrap, builtin shapes, `.glb`/`.lasset`/`.lscene` loading, projects (open, New Project, recent), the default dock layout and its file, main loop, Play-mode preview. `--select name` selects an asset at startup (for checks of a viewer under validation).
- `selection.lane` and `groups.lane`: ordered selection, filtered ranges and undoable group operations.
- `picking.lane`: delayed viewport picks and validation of the entity handles for the submitted frame.
- `moves.lane`: an asset or folder renamed with every project file that names it (JSON strings only;
  Lane and Python source is listed, not changed). `asset_dialog.lane`: Rename, Duplicate, Delete (to
  the Recycle Bin) and Find uses in the Content panel.
- `state.lane`: `Editor` state, spawn/duplicate/delete, Play-in-Editor snapshot toggle (`toggle_play`).
- `camera.lane`: unified fly/orbit/pan/zoom `EditorCamera`, `camera_frame`, `camera_ray`, and `camera_view_proj_rect`/`camera_ray_rect` for the docked viewport.
- `overlay.lane`: near-plane-clipped 3D→2D projection helpers and the selection overlay via `eng.draw2d`. The ground grid is drawn by the renderer (`eng/render/shaders/ground`), hidden behind the scene by depth.
- `gizmo.lane`: interactive 3D→2D Translate / Rotate / Scale gizmo with hover highlight, parent-local delta conversion, and undo coalescing.
- `overlay_lights.lane`: light icons, the selected light's range / cone / direction, picking by icon (`pick_light_icon`).
- `history.lane`: fixed-capacity POD undo/redo ring buffer with drag coalescing; light, environment and Add > Light (`spawn_light`) steps; a dropped-in model (`spawn`): undo keeps its subtree (names, parents, transforms, meshes, materials, lights) and redo makes it again, pointing the history at the new handles.
- `quality.lane`: the Quality menu, and the user's choice (kept with `eng.quality`).
- `panel_light.lane`: the Inspector's Light section and the Render Settings panel.
- `animators.lane`: the Inspector's Animation section (the clip, other files' clips, Speed, Loop,
  Autoplay, Root motion; Preview plays the scene's animators while editing and Time scrubs the selected one) and
  loading the clip files animators name. An animation file dropped on the viewport joins the
  selected character's clips. Under each file it says how many of the character's bones have a
  counterpart in it and the size its clips are [fitted](../eng/anim/README.md#clips-from-other-files)
  at. `commands_animator.lane`: `set_component "animator"` for tools.
- `machines.lane`: [state machines](../eng/anim/README.md#state-machines) (`.lanim`). State machine in the
  Animation section chooses the character's file (or drop one on it). Below it, a bar a layer says
  the state it is in and how far along, and each value has its control: a slider, a checkbox, or a
  button for a trigger; Last event says what the file's events told last, and a bar a limb says how much
  of its `ik` shows. Feet stand on the scene's colliders while editing too, a moment after those were moved. They try the file while editing (Preview on); in Play they show what the game
  sets. A clip or a bone the character does not have is said there. Edit the file in any text
  editor: it is read again when saved, characters go on where they were, and an error is
  in the status bar and the log with its line while the last good version plays on. **New state
  machine** in the Content panel's menu makes one. `commands_machine.lane`: `write_machine` and
  `set_machine_values` for tools.
- `panel_body.lane`: the Inspector's Rigid body section (Kind, Mass or Density, Friction,
  Restitution, Gravity, damping, Start asleep, and why a body cannot move). `commands_body.lane`:
  `set_component "body"` for tools. Play in a project without a game moves its scene's bodies
  (`load_bodies` in `play.lane` builds and loads [tools/bodies](../tools/bodies/README.md)).
- `panel_joint.lane`: the Inspector's Joint section (Point, Hinge, Distance, Joined to, its limits and
  motor, and why a joint does nothing). `commands_joint.lane`: `set_component "joint"` for tools. The
  eye menu's Colliders draws hulls by their edges and joints too: lines to what each joins, a hinge's axle, red when it does
  nothing.
- `decals.lane`: [decals](../eng/scene/README.md#decals): the Inspector's Decal section, the box around a selected one and `set_component "decal"` for tools.
- `cloth.lane`: [flags, banners and clothes](../eng/cloth/README.md): the Inspector's Cloth section and `set_component "cloth"` for tools.
- `hair.lane`, `panel_hair.lane`, `commands_hair.lane`: [strands of hair](../eng/hair/README.md) (`.hair.glb`): the viewport's, read again
  when the file changes; the Inspector's Hair section, for fur too; `set_component "hair"` for tools.
- `panel_ragdoll.lane`: the Inspector's Ragdoll section (what it is made of, or why it has none).
  `commands_ragdoll.lane`: `set_component "ragdoll"` for tools. The eye menu's Colliders draws its
  parts in pink, except in Play.
- `bones.lane`: the Inspector's Attachment section: Character puts the selected entity under a
  character, where it is; Bone puts it on one of its bones (the first time, at the bone itself).
  Tools: `set_parent` with `bone`.
- `sounds.lane`: Play's sound (eng.game's `SoundHost` on the asset previews' mixer: the
  game's sounds and the scene's emitters, the listener at the camera, everything stopped
  with Stop, replays muted) and the Inspector's Sound section (the sound from the
  project's `.wav` files, volume, pitch, near and radius, Loop, Autoplay, 3D, the group,
  Preview); `commands_sound.lane`: `set_component "sound"` and `play_sound` for tools.
- `effects.lane`: particles (eng.game's `ParticleHost`): the scene's emitters while editing
  (Overlays > Preview particles) and in Play, files and textures read again when they change, a full
  pool told in the status bar, and the Inspector's Particles section (the effect from the project's
  `.lfx` files, Size, Strength, Tint, Seed, Autoplay). + Add > Particles, or an effect dropped on the
  viewport, makes an entity with one. `commands_effects.lane`: `set_component "particles"`,
  `write_effect`, `list_effects` and `preview_effect` for tools.
- `cutscenes.lane`: Window > Cutscene: a `.lcine` in the viewport, scrubbed or played, through its
  camera or its rails from outside, read again when it changes ([eng.cine](../eng/cine/README.md#in-the-editor));
  `preview_cutscene` for tools.
- `titlebar.lane`: the title bar (menus, project and scene name, caption buttons) and what it tells the window for hit-testing (`window.set_title_bar`).
- `in_headset.lane`: the **VR** button, Play in headset: the engine's player (`lane build --target player`) in a window of its own, with a copy of the scene as it is now in the project's cache (`headset.lscene`); why it stopped is in the status bar and `headset.log` beside it. Unsaved terrain edits are not in the copy.
- `toolbar.lane`: the tool row (Save, Play/Pause/Stop, + Add, settings), the Add menu, the viewport's floating tool bar and play mode's frame, the W/E/R/Space keys, recent scenes.
- `panel_hierarchy.lane`: `draw_toolbar` (title bar, tool row, viewport bar), the File/Edit/Window menus, the hierarchy tree and the scene context menu shared with the viewport.
- `panel_inspector.lane`: only the components the entity has are listed; **Add component** (`panel_components.lane`) is a searched menu of the others; in-place entity name editing (`scene.name_buf`), visibility, vector rows for position/rotation/scale (`ui.drag_f32x3`, uniform scale behind the link), parent & world bounds readout.
- `panel_rendering.lane`: the Inspector's Rendering section: the mesh, the material picker, where a material is kept and who uses it, Make Unique, Save as Asset, and a scene material's constants (`change_mesh`, `make_material_unique`, `save_material_asset`).
- `panel_stats.lane`: FPS, CPU/GUI/GPU pass timings (`render.pass_ns`), `DrawStats`, and culling toggles.
- `workspace.lane`: the open project and its asset database (`Assets`), opening a project, scene assets loaded from the database's cache, `.lmat` materials bound to shared rows, drop handling (`ground_point`, `place_spawned`, `assign_file_material`) and hot reload (`follow_changes`).
- `popouts.lane`: the windows of panels dragged out of the editor's.
- `panel_assets.lane`: the Content and Details panels, the drag ghost and the save prompt.
- `viewers/viewers.lane`: the viewer widget for each kind (`editor.viewers`); `viewers/effect.lane`: the effect editor.
- `dialogs.lane`: the Windows open and save dialogs.
- `tests.lane`, `tests_lights.lane`: `lane test editor`.

The window's icon (taskbar, Alt+Tab) is `editor/icon.lane`, generated with the
files in `docs/branding/` by `python tools/icon.py` (needs Pillow).

## Arena Play

The editor hosts the project's game through [eng.game](../eng/game/README.md) ([play.lane](play.lane)): the project's game is the `game/game.dll` of its working build (its own `lane serve` builds it; see [eng.game](../eng/game/README.md)), its components replace the scene schema before the project's scenes load, and Play, Pause, single step, live tuning and Replay last Play work the same for every game. Open a sample from File > Samples (the engine's bundled projects by group: games, then the `sample_group` each `.lproject` names in its `editor` object), or open Arena.lproject ([Arena.lproject](../samples/games/arena/Arena.lproject)) or Spin.lproject ([Spin.lproject](../samples/games/spin/Spin.lproject)). Projects without a game retain the spinning preview. Inspector edits made during Play reach the running game at the next step when they validate (the status bar says why when they do not); such a Play is not kept for Replay. Arena authoring and controls ([README.md#edit-and-play](../samples/games/arena/README.md#edit-and-play)) covers component placement, the Inspector, the paused single-step button and Replay last Play (recordings via [eng/replay](../eng/replay/README.md)). The generic component controls in panel_components.lane use the schema registered when the editor creates its scene. Changes participate in history and Play snapshots.

### Project switching regression check

Run from the engine root with sync validation enabled. This opens Sample, draws 36 frames, then uses the same project switch as File > Open Project and Recent Projects. With --play the destination enters Play. Expect a successful exit, Arena ticks and zero validation messages. After changes to game hosting, render rows or project loading, also run it from Sample to Spin and between Arena and Spin, with and without --play: Sample to Arena lost the device once when the game's render rows were reserved at the switch, among Sample's asset rows. Games' rows are now reserved at startup (reserve_games).

~~~powershell
.\lane-out\editor\editor.exe samples/project/Sample.lproject --switch-project games/arena/Arena.lproject --play --validation --frames 140
~~~

Submit the outgoing frame before closing the old database. Its atlas, previews and streamed textures can still be referenced by that frame. The database waits for submitted GPU work before freeing them.

## Build status

The status bar's last field is the Lane build coordinator (`lane serve`) of the engine's source folder, when one runs ([build_status.lane](build_status.lane)): the build in progress, the latest result and its error count, or "Build N ready: restart the editor to use it" when this editor runs from an older working build (`lane-out\builds\<id>\`). Start one with `lane request build` from the engine root, or F7 in FastIDE.

**When something fails.** A project that does not open, or a game that stops on a runtime error, shows a window with the whole reason ([faults.lane](faults.lane)); the status bar cuts long texts with "..." and has them whole in its tooltip. A project that fails to open leaves the one before it open. A build made through the `build_game` tool is loaded into the open project with its new components; one made outside the editor needs the project reopened for more than its step.

## Native fixed-step reload

From the LaneEngine root, run `powershell -ExecutionPolicy Bypass -File tools/reload/play.ps1` for Arena. Add `-Game Spin` for Spin. The launcher uses LANE or the adjacent Lane-stages compiler, asks for a build and runs that snapshot's editor with `--play --reload`. An existing ordinary editor can stay open. Lane 91c17d0 links directly into the snapshot when the ordinary executable is locked. Use that revision or later and restart any older coordinator with `lane request stop`.

Open a system from the Inspector. For example, change the cooldown assignment in Arena's fire, then save in FastIDE. FastIDE notifies a running coordinator. From another tool run `lane request build` in the engine root. Watch for the gameplay step build number in the status bar. The editor polls once a second and installs compatible code before the next batch of fixed steps. A failed build keeps the last successful snapshot. An incompatible candidate leaves the active function untouched. Start a new snapshot editor for changed layouts, defaults, registration, rendering, the Inspector or compiler changes.

Run `python tools/reload/check.py` for the native headless check in an isolated project. Use `-Frames 120` with the launcher for a short validation run.

## Prefab files

`prefab_files.lane` (make, place, update, revert, unlink, follow), `prefab_view.lane` (one open by itself), `commands_prefab.lane` (the tools'). The file format and what follows it: eng/scene's README.

Double-click a `.lprefab` in Content, or Edit Prefab on a placed one: it opens in a window of its own (`prefab_window.lane`), and the scene stays open in the first. That window is another editor process on the same project, started with `--prefab PATH` and `--prefab-light SCENE` (whose environment, post processing and sun it borrows; none of its entities or models load). Saving writes the file, which the scene's placed prefabs follow as any change on disk. Opening a prefab that has a window brings that forward. Closing the window asks when there are unsaved changes. Its panel layout is `prefab_layout.txt` in the project's cache folder. It keeps the game's components as they were when it opened: reopen it after a build changes them.

In an editor that tools drive or nobody watches (`--pipe`, `--commands`, `--unattended`), and through the `open_prefab` command, a prefab opens in place. The scene is set aside in a snapshot with its undo steps and camera; Save writes the prefab, never the scene; Close Prefab (or Escape with nothing selected) puts the scene back, and its placed prefabs follow the file. Entities beside the root go under it on save, all but `Preview light (not saved)`. While one is open Play is off, and a rebuilt game loads only when it is closed: the scene in the snapshot has the old game's components. Whatever replaces the scene calls `leave_prefab_view` first.
