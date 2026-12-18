# eng.app

The game loop: a window, the renderer, gamepads, named input actions, and a fixed-step clock with interpolated rendering.

```lane
var desc = app.Desc{ title = "My game", .. };          // 1280 x 720, 120 Hz steps, at most 8 a frame
app.parse_args(&arena, &desc);                         // --validation, --frames N
let (a, ok) = app.create(&arena, desc);                // window + renderer + XInput (the App lives in the arena)
defer app.destroy(a);

let jump = app.add(&a.input, "jump");
app.bind(&a.input, jump, { key = window.KEY_SPACE });
app.bind(&a.input, jump, { pad_button = gamepad.A });
let move_x = app.add(&a.input, "move x");
app.bind(&a.input, move_x, { keys = { negative = 'A', positive = 'D' } });
app.bind(&a.input, move_x, { pad_axis = .left_x });

while (app.next_frame(a))                              // window, pads, input, clock
{
    while (app.tick(a))                                // each due step of a.dt seconds
    {
        if (app.pressed(&a.input, jump)) { ... }
        x += app.value(&a.input, move_x) * speed * a.dt;
        world.update(&w);
    }
    if (!app.begin_render(a)) { break; }               // render.begin_frame
    world.sync(&w, &a.renderer, a.alpha);              // between the last two steps
    if (!app.end_render(a, app.view_of(a, eye, forward, 1.0))) { break; }
}
```

Or `app.run(a, &state, { tick = step, render = draw })`: the same loop, with two function values, `fn (*void, *app.App)` and `fn (*void, *app.App) -> data.View`, that get the game's state back as a `*void` (`samples/ui`).

| File | What |
|---|---|
| `app.lane` | `Desc`, `App`, `create`, `next_frame`, `tick`, `begin_render`, `end_render`, `run`, `Stats`, `view_of` |
| `clock.lane` | The fixed-step accumulator: `advance`, `take`, `alpha`, `pause` |
| `input.lane` | Controls (actions and axes), `Source`, `bind`, `sample`, `begin_tick`, the queries |
| `tests.lane` | `lane test eng/app` |

Gamepads are `eng.platform.gamepad` (XInput).

## The loop

- **Fixed steps.** `next_frame` adds the real time since the last frame to an accumulator, in integer nanoseconds so it never drifts. `tick` then hands out as many whole steps (`a.dt`, 1/120 s by default) as it holds. A frame takes at most `max_ticks` (8); time past that is dropped and counted (`stats.dropped`), so a stall (a debugger, a slow load) does not turn into a spiral of catching up. A minimized window pauses the clock.
- **Interpolation.** What is left in the accumulator, as a fraction of a step, is `a.alpha`. Rendering draws the state between the step before the last (0) and the last (1), so motion is smooth at any frame rate, with one step (8.3 ms) of latency. `eng.world` keeps both states for every entity; `samples/world` and `samples/ui` keep their cameras' too.
- **Stats** (`a.stats`, averaged every half second): fps, a ring of the last 120 frame times (for `ui.plot`), the worst frame, steps per frame, time per step and per frame in steps, CPU time from `begin_render` to `end_render` (less the time blocked on the swapchain, which is the display's pace: `wait_us`), and the input's time.

## Input

A control is an action or an axis, made with `add(&input, name)`, and both have both views: a value (−1..1, the bindings summed and clamped) and a digital state (held while the value's magnitude is at least `threshold`, 0.5). A `Source` is a tagged union:

| Source | Value |
|---|---|
| `{ key = vk }` | 0 or 1 (virtual-key codes: `window.KEY_*`, `'A'`..`'Z'`) |
| `{ keys = { negative, positive } }` | −1, 0 or 1 |
| `{ mouse_button = window.MOUSE_RIGHT }` | 0 or 1 |
| `{ mouse = .x }` (`.y`, `.wheel`) | motion since the last step, in pixels or notches |
| `{ pad_button = gamepad.A }` | 0 or 1 |
| `{ pad_axis = .left_x }` (`left_y`, `right_x`, `right_y`, `left_trigger`, `right_trigger`) | −1..1 (sticks, y up) or 0..1 (triggers) |

`bind_scaled` multiplies a source (−1 inverts). `input.pad` picks which pad drives the controls; `ANY_PAD`, the default, takes the stick pushed furthest and every pad's buttons.

**Edges per step, none lost.** Devices are read once a frame (`sample`), and the simulation reads controls once a step (`begin_tick`, which `app.tick` calls). Rendering faster than the simulation gives frames with no step, and rendering slower gives frames with several, so `sample` latches edges: a press seen in any frame is `pressed` in the next step there is, and in that step only. A key pressed and released within one frame (`window.pressed` without `down`) is `pressed`, `held` and `released` in that step. Mouse motion and the wheel add up between steps and the next step gets all of it. The tests check each case.

**Gamepads** (`eng.platform.gamepad`). `xinput1_4.dll` is loaded at run time and `XInputGetState` is called through an `extern "C" fn` value, so a machine without XInput just has no pads. Sticks get XInput's recommended radial dead zones, rescaled so that the dead zone's edge is 0 and full deflection is 1 in any direction. Triggers have a threshold of 30/255. `Pads.connected[i]` and `disconnected[i]` flag changes. Reading an empty slot is slow in XInput (it probes the hardware), so connected pads are read every frame and one empty slot is probed every 250 ms: a new pad appears within a second, and a frame's cost does not depend on how many pads are plugged in.

## Measured

Medians of 5 runs of 1,200 frames (`samples/world`) and 3 of 900 (`samples/ui`), at the display's 145 Hz, on a machine also running other work, so these are upper bounds:

| Sample | Steps a frame | A step | Render CPU a frame | Input a frame |
|---|---|---|---|---|
| `samples/world` (7,969 entities, all moving; `world.sync` and two GUI windows) | 0.83 | 374 µs | 301 µs | 6.4 µs |
| `samples/ui` (1,024 objects written a frame, three GUI windows) | 0.83 | <1 µs | 215 µs in all (the GUI 26 µs) | |

Render CPU runs from `begin_render` to `end_render`, without the waits for the frame slot and the swapchain.

- **Input is ≈6 µs a frame:** the window's messages, the pads, and sampling 12 controls with 22 bindings.
- **The loop's own bookkeeping** (clock, stats) is too small to show.

## Threads

The task offered overlapping the simulation of frame N+1 with recording and submitting frame N on another thread. This loop does not do that. The renderer records its command buffers once, at startup, so a frame's render CPU is row updates (`world.sync`), the 2D overlay and a submit: there is no recording to overlap. Overlapping would also need two copies of every row the simulation writes and `sync` reads. The `eng.world` pool already spreads the one cost that grows with the scene, the update of big levels, across cores.

## What this needs from Lane

1. **A struct built in a local and returned by value is very slow when it holds arrays.** `devices_of` filled a 600-byte `Devices` element by element and returned it, which cost 180 µs a frame in the x86 backend. Written through a pointer (`read_devices`) it costs 0.9 µs.
2. **The x86 backend cannot return a tuple holding a struct with a function value or a union** (`(App, bool)`: L0701, "a result type"), so `create` puts the App in the arena and returns `(*App, bool)`.
3. **`..` cannot zero a function value** (L0900, "cannot lower a zero value of this type yet"): `Pads{ get_state = null, .. }`.
4. **A field's default must be a number, bool, enum value or null:** `Desc.title` has none.
