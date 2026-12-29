# eng.ui: an immediate-mode GUI

Each frame the program calls the widgets it wants, and each widget draws itself
and returns what the user did to it. The GUI keeps no widget objects: only a
little state per window (position, size, scroll, z order) and the ids of the
widget under the mouse, the one being dragged, and the one with the keyboard.
It draws with `eng.draw2d`, so the whole GUI is part of the frame's one 2D draw.

```lane
let (fonts, ok) = ui.load_fonts(&r.canvas, &arena, 14.0);   // once: Segoe UI at 4 sizes, icons
var gui = ui.create_fonts(&arena, fonts);
...
ui.begin(&gui, render.canvas(&r), ui.input_of(&w, t));
ui.begin_bar(&gui, "toolbar", 0.0, 0.0, width, 40.0);       // a row of widgets
if (ui.icon_button(&gui, "##save", .save, false)) { save(); }
ui.tooltip(&gui, "Save (Ctrl+S)");
ui.end_bar(&gui);
if (ui.begin_panel(&gui, "Inspector", width - 320.0, 39.0, 320.0, height - 39.0))   // docked
{
    if (ui.header(&gui, "Transform", true))
    {
        ui.drag_f32x3(&gui, "Position", &pos, 0.04, 0.0, 0.0);
        ui.color_edit3(&gui, "color", &color, .linear);
        ui.slider(&gui, "speed", &speed, 0.0, 4.0);
    }
}
ui.end_panel(&gui);
if (ui.begin_window(&gui, "Scene", 20.0, 60.0, 300.0, 380.0))   // floating
{
    ui.checkbox(&gui, "spin", &spin);
    if (ui.button(&gui, "Reset")) { reset(); }
}
ui.end_window(&gui);                            // always, even when collapsed
ui.end(&gui);
```

`samples/ui` shows every widget over the 3D scene (`--light` starts it in the
light style; the toolbar's sun switches). `samples/uibench` builds the same
GUI with no window or GPU and times it.

| before | after |
|---|---|
| ![](../../docs/ui/before-editor.jpg) | ![](../../docs/ui/after-editor.jpg) |
| ![](../../docs/ui/before-ui.jpg) | ![](../../docs/ui/after-ui.jpg) |

![the light style](../../docs/ui/after-ui-light.jpg)

The editor uses a dock space, a toolbar with a Window menu, a status bar, tree
rows and icon buttons.

## Docking

![dragging Inspector onto the Hierarchy leaf's lower target](../../docs/ui/docking.jpg)

A dock space fills a rectangle with panels the user arranges: drag the edges
between them, switch and reorder their tabs, drag a tab out to float it, drag
a floating panel back in. In the middle is the document, the area the
program draws itself (the editor's 3D view).

```lane
// Once, or from Window > Reset layout: the layout to start with.
let doc = ui.dock_clear(&gui);                          // the document alone
let left = ui.dock_split(&gui, doc, .left, 0.2);        // a leaf left of it, 20% wide
ui.dock_add(&gui, left, "Hierarchy");
let stats = ui.dock_split(&gui, left, .bottom, 0.375);  // under Hierarchy
ui.dock_add(&gui, stats, "View & Stats");
ui.dock_add(&gui, ui.dock_split(&gui, doc, .right, 0.25), "Inspector");

// Every frame, after begin:
ui.dock_space(&gui, 0.0, 39.0, width, height - 64.0);
if (ui.begin_dock_panel(&gui, "Inspector")) { ... }     // true when its tab is shown
ui.end_dock_panel(&gui);                                // always
...
ui.end(&gui);
let view = ui.dock_document(&gui);                      // corners: where to draw the 3D view
window.set_cursor(&w, ui.cursor(&gui));                 // resize arrows over the edges
```

- **The layout** is a tree in a fixed table (`Dock.nodes`, `MAX_DOCK_NODES`):
  a split node has two children side by side or one above the other and the
  first one's share (`ratio`); a leaf holds up to `MAX_DOCK_TABS` panels as
  tabs, one shown. One leaf is the document: it takes no tabs and is never
  closed. Panels are named by their titles (their ids are begin_panel's).
  Neighbouring nodes share their edge pixel, so outlines coincide.
- **Splitters**: the edge between two nodes takes the mouse 3 pixels either
  side, shows an accent line and a resize arrow, and drags; a double-click puts
  back the ratio the split was made with. Each node keeps a minimum size (a
  leaf 120 pixels wide and its tab strip plus 60 tall, the document 160 by
  120): drags stop there, and a window too small for all of them shares the
  room in proportion. A resized window keeps the ratios.
- **Tabs**: a click shows a tab, a drag along the strip reorders it, and a
  drag 18 pixels off the strip floats it under the mouse, the drag going on as
  the window's. The shown tab (and the one under the mouse) has an x that
  closes it. Tabs that do not fit are squeezed, their names cut with "...",
  down to 72 pixels; past that a run of them around the shown one is drawn and
  a chevron lists them all in a pop-up.
- **Docking**: while a floating panel is dragged by its title, targets appear
  over the leaf under the mouse (the middle: a tab there; the four sides: a
  split of that leaf) and at the middles of the dock space's edges (a split of
  the whole, the panel's own width). The one under the mouse shows a
  translucent preview of where the panel would go; letting go there docks it
  (at the next `dock_space`), anywhere else leaves it floating.
- **Real windows**: with `gui.hosting` set, a floating panel is drawn into a window that
  the program makes for it (`gui.hosts`, `hosts.lane`), so it can leave the main one;
  while it is dragged over the dock space it is drawn in the main window, under the
  targets. `editor/popouts.lane` makes the windows. Without it panels float inside.
- **Closing**: a closed panel's `begin_dock_panel` returns false.
  `dock_is_open`, `dock_open` (back where it was: floating, its old leaf, or
  else beside the document) and `dock_close` are what a Window menu needs.
  Empty leaves collapse into their neighbours.
- **Panels not in the layout** float, placed in the middle of the dock space
  the first time.
- **Saving**: `dock_save(&gui, &builder)` writes the layout as a few lines of
  text (`lane-dock 1`, then the panels and the nodes); `dock_load(&gui, text)`
  reads it back, or returns false and changes nothing when the text is not a
  layout it can trust (a node twice, a cycle, no document, a bad number).
  `dock_take_changed` says when the layout changed, to save it then.
- **Pop-ups and menus**: `menu_button(label)` in a bar opens the pop-up of the
  same name under it; `begin_popup(label)` draws it in front of everything
  (`menu_item(text, checked)` rows, `separator`, any widget) until a click
  elsewhere or on an item; `end_popup` sizes its background to what it held.
  `menus.lane` adds `menu_item_key(text, key, enabled)` (a shortcut on the right),
  `menu_caption`, `open_popup_at(label, anchor)` / `toggle_popup` (a pop-up opened
  by any button or a right-click at the mouse) and `popup_is_open`.
  A row `menu_submenu(text)` opens a side menu while the mouse is on it; draw
  it after the pop-up's `end_popup` with `begin_submenu(text)` .. `end_popup`.
- **Searchable lists**: `begin_search_popup(label, &list, w)` is a pop-up with a
  search field that has the keyboard while it is open; `search_item(&list, text,
  icon, hint)` rows hide unless the text or the hint holds what is typed (case
  aside); Up/Down move the highlight, Enter picks it, Escape shuts it;
  `search_filtering` says when to hide pinned rows. `end_search_popup` after them.
- **Floating bars and tools**: `begin_float_bar(name, x, y)` / `end_float_bar` is a
  rounded one-row bar over a 3D view, as wide as what it held; `tool_button(label,
  icon, on, color)` is filled with the accent while on (a segmented tool choice) or
  tints its icon (`color`); `bar_goto(x)` places a bar's next widget (centred
  groups, right-aligned ones); `badge`, `dot`, `icon_small`, `overlay_hint`.
  `axis_rgb(k)` is the vector rows' X/Y/Z colour, for gizmos to match.

`eng/ui/tests_menus.lane` drives the search pop-up (typing, arrows, Enter, a
click, Escape) and the floating bar. `eng/ui/tests.lane` covers the tree (splits, tabs, moves, collapsing), drops,
layout and its minimums, the text round trip and bad input, and the dock
driven by the mouse frame by frame (`lane test eng/ui`).

## Pieces

- **Input**: `input_of(&window, seconds)` takes the frame's mouse position,
  buttons, wheel, typed characters and keys from `eng.platform.window`. Another
  input source only has to fill in an `Input`.
- **Ids**: a widget's id is a hash of its label and the id stack (the
  container's name, then `push_id`/`push_id_u32`). Two widgets with the same
  label in one window need a `push_id` around them, as the list in `samples/ui`
  does. Text after `##` is part of the id but not shown (`"##save"`).
- **Containers**:
  - `begin_window`: a floating window, placed the first time it is seen. After
    that the user owns it: drag it by the title, collapse it with the chevron,
    resize it from the corner, scroll it with the wheel or the scrollbar.
    Clicking a window brings it to the front. It casts a soft shadow.
  - `begin_panel(title, x, y, w, h)`: a docked panel; the program gives its
    rectangle every frame (no dragging, no resizing). The title shows as a tab
    on a header strip; `"##name"` has no header. Lay neighbouring panels one
    pixel over each other so their outlines coincide. Panels draw under every
    floating window.
  - `dock_space` and `begin_dock_panel(title)`: panels the user arranges
    (see Docking).
  - `begin_bar(name, x, y, w, h)`: one row of widgets, left to right, centred
    down the bar: toolbars, menu rows, status bars. A custom window title
    bar is a bar too: `item_rect()` gives each widget's rectangle for
    `window.set_title_bar`, and `caption_button(kind, r)` draws minimize,
    maximize/restore and close (red under the mouse) at `r`. `separator` draws a
    vertical line in a bar, `spacing(px)` leaves a gap, `next_width(px)` sizes
    a field.

  Each draws into its own shape buffer (`MAX_WINDOW_SHAPES`), and `end` copies
  the buffers into the frame's batch: panels and bars first, then windows back
  to front. That copy is what gives the z order, because draw2d draws in
  submission order. Scrollbars are thin until the mouse comes near them.
- **Layout**: widgets stack down the container, the full width of it, on whole
  pixels (crisp edges). `same_line` puts the next widget to the right of the
  last one; `spacing` leaves a gap; `next_width` fixes the next widget's width;
  `indent`/`unindent` move the left edge by `style.indent`.
- **Widgets**:
  - text: `label`, `label_dim` (secondary), `label_small` (caption),
    `heading`, `value` (a property row: the name on the left, the number on
    the right), `icon`, `separator`;
  - buttons: `button`, `button_active` (filled with the accent while on: tool
    toggles), `icon_button` (flat until hovered, an icon and optional text),
    `selectable` (a list row), `tree_item` (a row with an icon, indented by
    depth);
  - toggles: `checkbox(*bool)`, `radio(*u32, option)`;
  - values, labelled on the left (`style.label_col` of the width, at most
    `style.label_max` pixels; longer labels are cut with "..."):
    `slider(*f32, lo, hi)` (a filled track), `drag_f32(*f32, speed, lo, hi)`
    (drag across to scrub), `drag_f32_precise(*f32, speed, lo, hi, decimals)`
    (same control with up to six decimal places), `input_text(buf, *length)`, and the vector and
    colour rows (see Value fields);
  - display: `progress`, `plot` (a line of values over a grid);
  - sections: `header` (a collapsible section, open or shut at first); `fold_buttons`
    expands or collapses all of a panel's.
  - grids: `image_tile(label, texture, uv, w, caption, detail, selected)`, a
    square picture (a draw2d texture and a uv rectangle) over a caption and a
    dim second line, text cut with "..."; `content_width` and `tile_height`
    lay out columns, and tiles outside the view are placed but not drawn
    (`samples/assets`' thumbnail grid);
  - views: `area(label, w, h) -> Area`, a rectangle that takes the mouse for
    a view drawn by the caller: `hovered`, `held`, `pressed`, `clicked`, the
    drag's delta (it holds the mouse while dragged) and the wheel (taken, so
    the panel does not scroll). The editor's viewers orbit, pan and zoom with it.

  Controls return true when they changed the value (or, for a button, when it
  was clicked). After any widget, `item_activated`, `item_deactivated` and
  `item_hovered` say what happened to it (for undo grouping), and
  `tooltip(text)` shows text by the mouse once it has rested there half a second.
- **States**: hover (lighter fill or border), pressed, focus (the text field
  with the keyboard, and a field being dragged, get an accent border and a
  focus ring), disabled (`begin_disabled`/`end_disabled`: greyed, ignores the
  mouse).
- **Text entry**: `input_text` takes the keyboard on a click, with its text
  selected (typing or backspace replaces it); then the usual editing: arrows,
  Home and End (Ctrl: by words, Shift: select), Backspace and Delete, Ctrl+A,
  C, X and V, click, drag and double click (`textedit.lane`). Enter or Escape
  finish. Typed values edit the same way.
- **Sharing input with the game**: `wants_mouse` is true while the mouse is
  over a window, panel or bar, or dragging a widget. `wants_keyboard` is true
  while a text field has focus or a pop-up is open. Escape dismisses the
  pop-up. Check them before letting the game act on
  the same input.
- **Style**: `Style` holds every colour and size: surfaces in four steps
  (header, window, section, button), inset fields, hairlines, text in three
  strengths, one accent with its fill and focus ring, scrollbar, shadow and
  tooltip colours, and the 4-pixel spacing grid (24-pixel rows, 4-pixel radii).
  `dark_style()` is the default, `light_style()` the light one. Change
  `gui.style` at any time.
- **Fonts**: `load_fonts(canvas, arena, size)` loads Segoe UI at `size` (body),
  Segoe UI Semibold at `size` (titles and section headers), Segoe UI at
  `size - 2` (captions, tooltips), Segoe UI Semibold at `size + 2` (headings),
  and the GUI's icons (`ui.Icon`, from Segoe Fluent Icons, or Segoe MDL2 Assets
  on Windows 10) at two sizes. `rasterize_fonts` does the same without a GPU.
  `create(arena, &font)` still works with one font; without an icon font the
  few icons the widgets need are drawn as shapes.

## Browsers

`browse.lane` has the pieces of an asset browser (the editor's Content panel):

- **Regions**: `begin_region(&gui, &region, label, w, h)` .. `end_region`
  place a rectangle like a widget and put the widgets between them in it,
  clipped, scrolled by the wheel over it and a thin scrollbar. The program
  keeps the `Region` (its scroll). Two regions with `same_line` between them
  sit side by side, each scrolling itself.
- **Splitter**: `splitter_v(label, w, h, &x, lo, hi)` is an edge to drag:
  it moves `x` (the width of what is left of it) with the mouse.
- **Breadcrumbs**: `crumb(label, first, current)` is a flat button with an
  arrow before it; `crumb_width` measures one, to fit a path.
- **Folders and rows**: `folder_tile` is the size of an `image_tile` with a
  folder for a picture; `image_row` is a list row with a small picture
  (texture 0: a folder), a caption and a dimmer column.
- **Context menus**: `item_right_clicked()` after a widget, then
  `open_popup_at_mouse(label)`; draw it with `begin_popup(label)` ..
  `end_popup` after the panel.

## Value fields

`values.lane`: one row per value, the label on the left and a box per
component, every box the same width, the numbers right-aligned.

![vector rows, colour rows and the picker](../../docs/ui/values-picker.png)
![the editor's Inspector](../../docs/ui/inspector-picker.png)

```lane
ui.next_default(&gui, f32x4(0.0, 0.0, 0.0, 0.0));        // right-click: back to this
if (ui.drag_f32x3(&gui, "Position", &pos, 0.04, 0.0, 0.0)) { moved = true; }
if (ui.item_deactivated(&gui)) { commit_undo(); }         // ended first...
if (ui.item_activated(&gui)) { begin_undo(); }            // ...then started
ui.drag_f32x3_linked(&gui, "Scale", &scale, &linked, 0.02, 0.01, 100.0);
ui.next_axes(&gui, "AE");                                 // tags A and E, not X and Y
ui.drag_f32x2(&gui, "sun", &angles, 0.5, 0.0, 0.0);
ui.color_edit3(&gui, "base color", &color, .linear);      // f32x3 in linear light
ui.color_edit4(&gui, "overlay", &rgba, .srgb);            // f32x4, sRGB-encoded, alpha
ui.color_edit_rgba8(&gui, "sky", &packed, false);         // u32 0xAABBGGRR, sRGB
```

- **Vector rows**: `drag_f32x2`, `drag_f32x3`, `drag_f32x4` and
  `slider_f32x2`, `slider_f32x3`. Each box has a coloured tag: X red, Y green,
  Z blue, W grey (`next_axes("AE")` gives the next row's boxes other letters,
  in grey). `drag_f32x3_linked(..., *linked, ...)` adds a link toggle at the
  end of the row: while it is on, changing one component scales the others
  by the same factor (uniform scale). `slider` and `drag_f32` are one-box
  rows of the same kind, so everything below holds for them too.
- **In a box**: drag across it to scrub by `speed` a pixel, Shift for a
  tenth of that, Alt for ten times (a 2-pixel dead zone first, so a click
  changes nothing; the pointer turns to a left-right arrow). Double-click or
  Ctrl+click to type: the number is selected, typing replaces it, Enter or a
  click elsewhere sets it (clamped), Escape leaves it. Right-click resets it
  to `next_default`'s value, when the program gave one for the row.
- **Colour rows**: a swatch (a checkerboard behind the right half when the
  colour has alpha) and an R, G, B (and A) box holding the stored values,
  0..1. How the floats are stored is explicit: `ColorSpace.linear` (linear
  light, as `eng.render`'s colours are) or `.srgb`; `color_edit_rgba8` edits
  a packed RGBA8 sRGB `u32` and keeps its alpha byte unless asked to edit it.
  An HDR intensity is a separate field (`drag_f32`) next to the colour.
- **The picker**: click the swatch. A saturation/value square, a hue bar, an
  alpha bar (`color_edit4`), the colour now over the colour before (click
  "before" to go back), R G B (A) boxes in 0..255 and H S V boxes as the
  screen shows the colour (sRGB), a hex field (`#RRGGBB`, `#RGB` or
  `#RRGGBBAA`) and up to eight recent colours. Its hue and saturation are
  kept through greys and black. A click outside it, Escape, or the swatch
  again shuts it; `wants_keyboard` is true while it is open, so Escape is
  the picker's. It is one pop-up for every colour row (`begin_popup`'s
  machinery, built inside the row's container), so it costs one container
  slot however many colour rows there are.
- **Undo**: `item_activated` / `item_deactivated` after a row bracket one
  edit, whatever it was: a drag (pressed, released; the value holds still on
  the release frame), a typed value or a reset (a change in one frame:
  activated that frame, deactivated the next, so the program has applied it
  before it takes the "after"), or the picker's whole session (opened, shut).
  Check `item_deactivated` before `item_activated`: one can end and another
  begin in the same frame. The editor's `track_*` helpers do this.
- **Conversions** (public, tested): `rgb_to_hsv`, `hsv_to_rgb`,
  `srgb_to_linear`, `linear_to_srgb` (and the `3` forms), `pack_rgba8`,
  `unpack_rgba8`, `format_hex`, `parse_hex`; and the drag math, `drag_step`
  and `linked_change`.
- **draw2d** gained `ramp(x, y, w, h, radius, from, to, across)`: a gradient
  across or down, interpolated in sRGB encoding (two new `Style` bits,
  `across` and `encoded`; the canvas fragment stage decodes such a ramp per
  pixel). The picker's square is one ramp a pixel high per row (grey to the
  hue at that value), exact both ways; the hue bar is six ramps.

## Cost

Measured on this machine while other work was running, so medians:

| what | before | after |
|------|--------|-------|
| `samples/uibench`: the three windows, into ordinary memory | ≈ 11.2 µs, 408 shapes | ≈ 11.2 µs, 389 shapes |
| `samples/ui`: the GUI writing into the mapped upload buffer | ≈ 27 µs | ≈ 31 µs (now also a toolbar, a status bar and more widgets) |
| the editor's GUI (hierarchy, inspector, stats) | ≈ 48 µs (floating windows) | ≈ 44 µs (docked panels, toolbar, status bar) |

With docking (the same machine, quieter, medians of 8 runs; minimums for uibench):

| what | fixed panels | dock space |
|------|--------------|------------|
| `samples/uibench`: the three windows | ≈ 9.6 µs | ≈ 9.2 µs (unchanged) |
| `samples/uibench`: the editor's layout in a dock space (toolbar, three panels, status bar) | | ≈ 9.4 µs, 358 shapes |
| the editor's GUI | ≈ 40 µs | ≈ 44.5 µs |

With the value fields (the same machine, minimums of 4 interleaved runs of
60000 frames; `uibench`'s first two scenes are unchanged):

| what | before | after |
|------|--------|-------|
| `samples/uibench`: the three windows | ≈ 9.4 µs, 390 shapes | ≈ 8.9 µs, 390 shapes |
| `samples/uibench`: the docked editor layout | ≈ 9.7 µs, 358 shapes | ≈ 9.5 µs, 358 shapes |
| `samples/uibench`: an Inspector of vector and colour rows (3 vector rows, 3 colour rows, a slider, a drag, 3 headers) | | ≈ 11.7 µs, 243 shapes |
| ... with the colour picker open | | ≈ 23.4 µs, 472 shapes |

`slider` and `drag_f32` now do more (typing, reset, the dead zone) for the
same shapes. What paid for it: draw2d built every glyph's packed `Style` bit
field by bit field, and two more bits made that cost about 1 µs a frame;
glyphs now take one constant. The open picker is about 230 shapes, most of
them the square's 160 one-pixel ramps.

The dock space costs one shape buffer, a walk of at most 40 nodes to lay it
out, and a frame and a tab strip per leaf.

The new look costs no more shapes: a field or button with its border is one
`framed` shape, an icon is one glyph, a shadow is one blurred rectangle.

Two rules keep this low, and the code follows both:

- **Never read the batch's GPU memory.** The shape and clip buffers are
  write-combined upload memory, so writing them is fast but reading them back
  is very slow. The batch keeps the current clip rectangle and the clip stack
  in its own fields (`clip_rect`, `clip_rects`), so it never reads `clips`.
- **Index big arrays through a pointer.** `&array[i]` reads one element.
  `array[i]` on an array value may copy the whole array first. The font's glyph
  table is read this way, and widgets read the style through `&c.style`.

## Limits, for now

- The fonts are ASCII only, with one size per `Font`, and no hinting.
- There is no keyboard navigation between widgets, and `input_text` edits at
  the end only (no caret movement, no partial selection, no clipboard).
- Value fields: no expressions in typed values; Ctrl+click needs Ctrl held
  across the click's frame; typing into a box while another box keeps an
  unfinished typed value drops the first. The picker has no eyedropper and
  no HDR range (an intensity is a separate field); its recent colours live
  in the `Context`, not on disk. A picker left open on a row that stops
  being drawn shuts without that row's `item_deactivated`.
- One floating dock panel per window: tabs only stack in leaves of the dock
  space. Menus can open one level of side menus. They open to the left when there
  is no room on the right. Pop-ups do not scroll.
