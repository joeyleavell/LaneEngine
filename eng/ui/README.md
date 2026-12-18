# eng.ui: an immediate-mode GUI

Each frame the program calls the widgets it wants, and each widget draws itself
and returns what the user did to it. The GUI keeps no widget objects: only a
little state per window (position, size, scroll, z order) and the ids of the
widget under the mouse, the one being dragged, and the one with the keyboard.
It draws with `eng.draw2d`, so the whole GUI is part of the frame's one 2D draw.

```lane
var gui = ui.create(&arena, &font);            // once
...
ui.begin(&gui, render.canvas(&r), ui.input_of(&w, t));
if (ui.begin_window(&gui, "Scene", 20.0, 20.0, 300.0, 380.0))
{
    ui.checkbox(&gui, "spin", &spin);
    ui.same_line(&gui);
    ui.checkbox(&gui, "bob", &bob);
    ui.slider(&gui, "speed", &speed, 0.0, 4.0);
    if (ui.button(&gui, "Reset")) { reset(); }
}
ui.end_window(&gui);                            // always, even when collapsed
ui.end(&gui);
```

`samples/ui` shows every widget over the 3D scene. `samples/uibench` builds
the same GUI with no window or GPU and times it.

## Pieces

- **Input**: `input_of(&window, seconds)` takes the frame's mouse position,
  buttons, wheel, typed characters and keys from `eng.platform.window`. Another
  input source only has to fill in an `Input`.
- **Ids**: a widget's id is a hash of its label and the id stack (the window's
  title, then `push_id`/`push_id_u32`). Two widgets with the same label in one
  window need a `push_id` around them, as the list in `samples/ui` does.
- **Windows**: `begin_window` places a window the first time it sees the title.
  After that the user owns it: drag it by the title, collapse it with the arrow,
  resize it from the corner, scroll it with the wheel or the scrollbar. Clicking
  a window brings it to the front. Each window draws into its own shape buffer
  (`MAX_WINDOW_SHAPES`), and `end` copies the buffers into the frame's batch,
  back to front. That copy is what gives the z order, because draw2d draws in
  submission order.
- **Layout**: widgets stack down the window, the full width of the window.
  `same_line` puts the next widget to the right of the last one; `spacing`
  leaves a gap.
- **Widgets**:
  - text: `label`, `label_dim`, `value` (name: number), `separator`;
  - controls: `button`, `checkbox(*bool)`, `radio(*u32, option)`,
    `slider(*f32, lo, hi)`;
  - display: `progress`, `plot` (a line of values);
  - sections: `header` (a collapsible section, open or shut at first);
  - text entry: `input_text(buf, *length)`, edited in place, with backspace,
    Enter or Escape to finish, and a blinking caret.

  Controls return true when they changed the value (or, for a button, when it
  was clicked).
- **Sharing input with the game**: `wants_mouse` is true while the mouse is
  over a window or dragging a widget. `wants_keyboard` is true while a text
  field has the focus. Check them before letting the game act on the same input.
- **Style**: `Style` holds the colours and sizes; `dark_style()` is the
  default. Change `gui.style` at any time.

## Cost

The numbers below were measured on the samples' three windows (about 400 shapes):

| what | time per frame |
|------|----------------|
| `samples/uibench`: the GUI alone, into ordinary memory | ≈ 11 µs |
| `samples/ui`: the GUI writing into the mapped upload buffer | ≈ 35–45 µs |
| `samples/ui`: the whole frame's CPU time (1024 objects + GUI), not counting the vsync wait | ≈ 210–340 µs |

Two rules keep this low, and the code follows both:

- **Never read the batch's GPU memory.** The shape and clip buffers are
  write-combined upload memory, so writing them is fast but reading them back
  is very slow. The batch keeps the current clip rectangle and the clip stack
  in its own fields (`clip_rect`, `clip_rects`), so it never reads `clips`.
- **Index big arrays through a pointer.** `&array[i]` reads one element.
  `array[i]` on an array value may copy the whole array first. The font's glyph
  table is read this way.

## Limits, for now

- The font is ASCII only, with one size per `Font`.
- There is no keyboard navigation between widgets, and no text selection or
  clipboard in `input_text`.
- `create` fills the window table through a pointer (`&c.windows[i]`): writing
  a field of an element of a local struct's array of mixed-size structs is
  still L0701 in the x86 backend (reading one works now).
