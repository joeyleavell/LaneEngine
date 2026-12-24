# tools/shaders

`handles.py` finds textures sampled with a handle that some pixels never read. Run it before
pushing a change to a shader:

```
python tools/shaders/handles.py                              every shader module of eng and editor
python tools/shaders/handles.py eng/render/shaders/sprites   one module
```

It takes seconds, needs no graphics card (`lane spirv` and the Vulkan SDK's `spirv-dis`), and ends
with exit code 1 if it finds something. A line names the stage, the functions down to the sample
and what the branch depends on:

```
eng/render/shaders/sprites: sprite_vs > light_at > sun_left > sun_left_by: 1 sample with a handle
read only for some pixels or threads (by VertexIndex)
```

The fault: below a varying `if`, `return` or `discard`, a read has a branch around it, but a
sample does not. The other pixels of the group sample with a handle that they never got, and the
driver can lose the device, which resets the graphics of the whole PC. The cure is in
`eng/render/README.md`, "A texture sampled inside a varying `if` is sampled on every lane": sample
before the branch, or read the handle before it and pass it on.

What it does not see:

- `load` of a texel: those have the branch around them too.
- A handle that is read by all, but is wrong for some (a row without a map).
- Shaders of a game's own modules, unless you name their directories or `.spv` files.
- It believes that every varying mask can be off for some pixel. It knows the two halves of an
  `if` that come together again, but a condition that merely happens to be always true would be
  reported.

`trap/` holds small shaders with and without the fault. Every run checks them first, so a compiler
that writes its branches another way does not make the check pass by seeing nothing.
