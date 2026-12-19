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
        ui.drag_f32(&gui, "pos x", &x, 0.04, 0.0, 0.0);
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

The editor uses docked panels, a toolbar, a status bar, tree rows and icon buttons.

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
  - `begin_bar(name, x, y, w, h)`: one row of widgets, left to right, centred
    down the bar: toolbars, menu rows, status bars. `separator` draws a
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
  - values, labelled on the left (`style.label_col` of the width):
    `slider(*f32, lo, hi)` (a filled track), `drag_f32(*f32, speed, lo, hi)`
    (drag across to scrub), `input_text(buf, *length)`;
  - display: `progress`, `plot` (a line of values over a grid);
  - sections: `header` (a collapsible section, open or shut at first).
  - grids: `image_tile(label, texture, uv, w, caption, detail, selected)`, a
    square picture (a draw2d texture and a uv rectangle) over a caption and a
    dim second line, text cut with "..."; `content_width` and `tile_height`
    lay out columns, and tiles outside the view are placed but not drawn
    (`samples/assets`' thumbnail grid).

  Controls return true when they changed the value (or, for a button, when it
  was clicked). After any widget, `item_activated`, `item_deactivated` and
  `item_hovered` say what happened to it (for undo grouping), and
  `tooltip(text)` shows text by the mouse once it has rested there half a second.
- **States**: hover (lighter fill or border), pressed, focus (the text field
  with the keyboard, and a field being dragged, get an accent border and a
  focus ring), disabled (`begin_disabled`/`end_disabled`: greyed, ignores the
  mouse).
- **Text entry**: `input_text` takes the keyboard on a click, with its text
  selected (typing or backspace replaces it); then backspace, Enter or Escape
  to finish, and a caret that stays lit while typing and blinks when idle.
- **Sharing input with the game**: `wants_mouse` is true while the mouse is
  over a window, panel or bar, or dragging a widget. `wants_keyboard` is true
  while a text field has the focus. Check them before letting the game act on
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

## Cost

Measured on this machine while other work was running, so medians:

| what | before | after |
|------|--------|-------|
| `samples/uibench`: the three windows, into ordinary memory | ≈ 11.2 µs, 408 shapes | ≈ 11.2 µs, 389 shapes |
| `samples/ui`: the GUI writing into the mapped upload buffer | ≈ 27 µs | ≈ 31 µs (now also a toolbar, a status bar and more widgets) |
| the editor's GUI (hierarchy, inspector, stats) | ≈ 48 µs (floating windows) | ≈ 44 µs (docked panels, toolbar, status bar) |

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
- Panels are placed by the program: no dragging panels into docks or tabs yet,
  and no menus or pop-ups.
