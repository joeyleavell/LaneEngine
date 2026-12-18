# eng.draw2d

Fast 2D drawing for UIs (our immediate-mode GUI, later) and 2D games.

```lane
let b = render.canvas(&r);                                    // this frame's batch, after begin_frame
draw2d.fill_round_rect(b, 40.0, 40.0, 380.0, 330.0, 12.0, draw2d.rgba(30, 33, 40, 235));
draw2d.gradient_rect(b, 40.0, 40.0, 380.0, 56.0, 12.0, draw2d.rgb(70, 110, 220), draw2d.rgb(40, 60, 140));
draw2d.stroke_rect(b, 40.0, 40.0, 380.0, 330.0, 12.0, 1.5, draw2d.rgba(255, 255, 255, 60));
draw2d.text(b, &font, 58.0, 50.0, "draw2d", draw2d.rgb(255, 255, 255));
draw2d.push_clip(b, x, y, w, h);  ...  draw2d.pop_clip(b);
let sprites = draw2d.reserve(b, 100000);                      // fill them from a kernel (cpu.dispatch)
```

## How it works

- **One shape, 48 bytes.** Rectangle, gradient, rounded rectangle, outline, circle, line, image and glyph are all one `Shape`: a rectangle (or a line's end points), texture coordinates, two colors, a packed style (kind, corner radius, thickness, filter) and packed refs (clip rectangle, bindless texture). Calls write it straight into the frame slot's upload memory; nothing is copied or sorted later.
- **One draw.** The GPU draws every shape of the frame with one `draw_indirect`, six vertices per shape, in the order they were written: later shapes cover earlier ones. The count is in a header the CPU writes each frame, so the recorded command buffers never change.
- **Distance fields, no branches.** The fragment stage computes the rounded-box, outline and capsule distances for every fragment, picks the one its shape needs with `select`, and turns it into coverage over one pixel. Every shape samples a texture (plain ones a 1x1 white texture), so lanes drawing different kinds never diverge.
- **Clipping in the vertex stage.** A shape's quad is cut to its clip rectangle before rasterization, with texture coordinates and gradients following the shape's own rectangle, so a clipped shape costs only what still shows.
- **Files.** `batch.lane` (the shape calls), `canvas.lane` (the GPU side: pipeline, upload memory, recording), `font.lane`; the GPU layouts (`Shape`, `Style`, `Refs`, `Kind`, `Header`) in `data/` (`draw2d.Shape` names `data.Shape`); the vertex and fragment stages in `shaders/canvas/canvas.lane`.
- **Colors** are RGBA8 in sRGB with straight alpha; the stages convert them to linear, blend premultiplied, and the sRGB target encodes the result.
- **Text.** `load_font` reads a TrueType file (`C:\Windows\Fonts\segoeui.ttf`), flattens its quadratic outlines and rasterizes printable ASCII with exact area coverage (the accumulation method of font-rs) into an r8 atlas, all in Lane. `text` lays a string out on the CPU, one glyph shape per character. No hinting or kerning yet; CFF (.otf) outlines are not read.
- **Bulk.** `reserve(b, n)` hands out the next n shapes. `samples/canvas` moves 100,000 sprites with an SPMD kernel on every core that writes their shapes directly into the frame's upload memory.

## Measured (RX 7900 XTX, Ryzen 9 5900X, 1280x720)

| `samples/canvas` | frame rate | CPU per frame | of which the sprite kernel |
|---|---|---|---|
| 100,000 sprites + UI panel, text, shapes | ≈1,900 fps (mailbox) | ≈0.42 ms | ≈0.29 ms |
| 1,000,000 sprites | ≈147 fps | ≈3.3 ms | ≈3.1 ms (48 MB of shapes a frame) |

Both run clean under the Khronos validation layer, synchronization validation included.

## In the renderer

`render.canvas(&r)` is the batch between `begin_frame` and `end_frame`. In a 3D frame (`GBUFFER_PRESENT`) the canvas draws over the composed image inside the compose pass; `render.Desc{ scene = false, .. }` makes a 2D-only frame (`PRESENT_2D`: the canvas alone, then present). `render.load_font` loads a font for `draw2d.text`.

## Next

Rotated sprites and arbitrary triangles (`eng.ui`, the GUI built on this, needs neither yet), font kerning and hinting, more than ASCII, and a GPU path that lets kernels write shapes into the frame (`reserve` from the GPU).
