# eng.draw2d

Fast 2D drawing for UIs (our immediate-mode GUI, later) and 2D games.

```lane
let b = render.canvas(&r);                                    // this frame's batch, after begin_frame
draw2d.fill_round_rect(b, 40.0, 40.0, 380.0, 330.0, 12.0, draw2d.rgba(30, 33, 40, 235));
draw2d.gradient_rect(b, 40.0, 40.0, 380.0, 56.0, 12.0, draw2d.rgb(70, 110, 220), draw2d.rgb(40, 60, 140));
draw2d.stroke_rect(b, 40.0, 40.0, 380.0, 330.0, 12.0, 1.5, draw2d.rgba(255, 255, 255, 60));
draw2d.shadow(b, 40.0, 48.0, 380.0, 330.0, 16.0, 28.0, draw2d.rgba(0, 0, 0, 120));   // under a panel
draw2d.framed_rect(b, 60.0, 80.0, 120.0, 24.0, 4.0, fill, border, 1.0);              // fill + crisp 1-px border, one shape
draw2d.fill_round_rect_corners(b, 60.0, 120.0, 90.0, 26.0, f32x4(6.0, 6.0, 0.0, 0.0), color);   // a tab
draw2d.icon(b, &icons, 3, false, 200.0, 92.0, color);                                 // icon 3 of an icon font
draw2d.text(b, &font, 58.0, 50.0, "draw2d", draw2d.rgb(255, 255, 255));
draw2d.push_clip(b, x, y, w, h);  ...  draw2d.pop_clip(b);
let sprites = draw2d.reserve(b, 100000);                      // fill them from a kernel (cpu.dispatch)
```

## How it works

- **One shape, 48 bytes.** Rectangle, gradient, rounded rectangle, outline, framed rectangle, soft shadow, circle, line, image and glyph are all one `Shape`: a rectangle (or a line's end points), texture coordinates, two colors, a packed style (kind, corner radius, thickness, filter, per-corner flag) and packed refs (clip rectangle, bindless texture). Calls write it straight into the frame slot's upload memory; nothing is copied or sorted later.
- **Kinds** (`data.Kind`, 3 bits): `rect` (a fill or vertical gradient; with `width` > 0 its edge is blurred over that many pixels: `shadow`), `ring` (an outline `width` thick inside the rectangle), `line`, `image`, `glyph`, and `framed` (a fill in `color` with a `width` border inside it in `color2`: what a button or a text field needs, in one shape instead of two).
- **Per-corner radii.** With `style.corners` set, a plain shape's four corner radii (top-left, top-right, bottom-right, bottom-left, in pixels) are in `uv`, which plain shapes do not otherwise use (they sample a 1x1 white texture): `fill_round_rect_corners`, `framed_rect_corners`. The fragment stage picks the radius of the pixel's quadrant.
- **Crisp hairlines.** A rectangle on whole pixels has exact edges, and a 1-pixel `ring` or `framed` border on it covers exactly one row of pixels. `snap(v)` rounds a coordinate to a pixel edge; `eng.ui` places every widget on whole pixels.
- **One draw.** The GPU draws every shape of the frame with one `draw_indirect`, six vertices per shape, in the order they were written: later shapes cover earlier ones. The count is in a header the CPU writes each frame, so the recorded command buffers never change.
- **Distance fields, wave-uniform fast paths.** The vertex stage unpacks sRGB colors and per-shape parameters into flat varyings (so the fragment stage does zero buffer reads and zero sRGB `pow` calls) and clips lines with Liang-Barsky into tight oriented quads instead of screen-filling axis-aligned boxes. The fragment stage dispatches wave-uniform `all(...)` / `any(...)` branches per shape mode so plain rectangles, framed panels, lines, and rings skip texture sampling (and NonUniform descriptor waterfalls) and unrelated SDFs.
- **Clipping in the vertex stage.** Axis-aligned shapes are cut to their clip rectangle in the vertex stage (with texture coordinates and gradients following the shape's own rectangle), and lines are clipped against the padded clip rectangle before forming their oriented quad (with exact pixel clipping in the fragment stage), so clipped shapes cost only what still shows.
- **Files.** `batch.lane` (the shape calls), `canvas.lane` (the GPU side: pipeline, upload memory, recording), `font.lane`; the GPU layouts (`Shape`, `Style`, `Refs`, `Kind`, `Header`) in `data/` (`draw2d.Shape` names `data.Shape`); the vertex and fragment stages in `shaders/canvas/canvas.lane`.
- **Colors** are RGBA8 in sRGB with straight alpha; the stages convert them to linear, blend premultiplied, and the sRGB target encodes the result.
- **Set text** ([type.lane](type.lane)), for games: `load_type` keeps the font's kerning, and `set_text(b, f, x, y, text, color, { size = 48.0, spacing = 0.05, .. })` sets UTF-8 text at any size with it (`moving = true` places it between pixels, for titles that drift). `set_width` measures, `break_lines` breaks at spaces, and `break_even` makes the lines about as long as each other, as subtitles should be. Load a font near the largest size it is shown at.
- **Letters.** Every font has ASCII, Latin-1, curly quotes, dashes, arrows and a few signs (`font.lane`'s table); others show as `?`. The atlas grows with the size, up to 4096.
- **Turned images.** `turned_image(b, texture, cx, cy, w, h, angle, uv, tint)` draws one about its middle.
- **Text.** `load_font` reads a TrueType file (`C:\Windows\Fonts\segoeui.ttf`), flattens its quadratic outlines and rasterizes printable ASCII with exact area coverage (the accumulation method of font-rs) into an r8 atlas, all in Lane. `text` lays a string out on the CPU, one glyph shape per character. `Font.cap_height` (from the OS/2 table) lets callers centre text on its capitals. One size per `Font`: load several for several sizes. No hinting or kerning yet; CFF (.otf) outlines are not read.
- **Icons.** `load_icons(c, arena, path, codes, size, small)` rasterizes the given code points of an icon font (Segoe Fluent Icons `SegoeIcons.ttf`, or Segoe MDL2 Assets `segmdl2.ttf`; their icons are in the Private Use Area, read through the cmap like any other character) at two sizes into a 512x512 atlas; `icon(b, &icons, i, small, cx, cy, color)` draws the i-th one centred on a point, on whole pixels. `rasterize_icons` is the CPU half.
- **Bulk.** `reserve(b, n)` hands out the next n shapes. `samples/canvas` moves 100,000 sprites with an SPMD kernel on every core that writes their shapes directly into the frame's upload memory.

## Measured (RX 7900 XTX, Ryzen 9 5900X, 1280x720)

| `samples/canvas` | frame rate | CPU per frame | of which the sprite kernel |
|---|---|---|---|
| 100,000 sprites + UI panel, text, shapes | ≈1,900 fps (mailbox) | ≈0.42 ms | ≈0.29 ms |
| 1,000,000 sprites | ≈147 fps | ≈3.3 ms | ≈3.1 ms (48 MB of shapes a frame) |

Both run clean under the Khronos validation layer, synchronization validation included.

## In the renderer

`render.canvas(&r)` is the batch between `begin_frame` and `end_frame`. In a 3D frame (`LIT_PRESENT`) the canvas draws over the composed image inside the compose pass; `render.Desc{ scene = false, .. }` makes a 2D-only frame (`PRESENT_2D`: the canvas alone, then present). `render.load_font` loads a font for `draw2d.text`.

On something in the world (`eng/render/surfaces.lane`): `render.surface(r, name, width, height)` makes a picture of that size at load time, and `render.draw_surface(r, s, place)` returns its batch for the frame. The picture lies on the place's rectangle, for a screen; or with `far_spread` it is infinitely far away and seen through it, for a head-up display. It is drawn once a frame, both eyes of a headset share it, and what is in front hides it. `samples/games/cockpit/src/glass.lane` uses it.

## Shape layout

`Style` (32 bits): `kind` u3, `nearest` u1, `radius` u12 and `width` u12 (eighths of a pixel), `corners` u1, 3 spare bits. `corners` took one of the four spare bits; code that writes `Style` literals (a kernel filling shapes through `reserve`, say) names it: `{ kind = .rect, nearest = 0, radius = 12, width = 0, corners = 0, _ = 0 }`. `Shape` stays 48 bytes; `uv` holds the corner radii of a plain shape with `corners`, `color2` the border of a `framed` one, and `width` the blur of a `rect`.

## Next

Rotated sprites and arbitrary triangles (`eng.ui`, the GUI built on this, needs neither yet), font kerning and hinting, more than ASCII, and a GPU path that lets kernels write shapes into the frame (`reserve` from the GPU).
