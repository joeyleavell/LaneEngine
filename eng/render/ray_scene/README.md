# eng.render.ray_scene

The renderer's scene as acceleration structures, for effects that trace rays with ray queries. Nothing
of it exists until something asks: no pass, no GPU memory (a list of where each mesh is, on the CPU, is
all that is always kept). On a GPU without ray queries it stays off, and says why.

| Where | What |
|---|---|
| `ray_scene.lane`, `pool.lane`, `together.lane` | the structures: built, compacted, refitted, freed; their memory; many builds in one command |
| `ground.lane` | the terrain: which chunks of it there are, and their builds |
| `../rays.lane` | the renderer's side: who asks, what changed this frame |
| `../shaders/rays/build.lane` | kernels that decode positions and write an instance per object row |
| `../shaders/rays/trace.lane` | **what a shader uses**: rays, hits, surfaces |
| `../shaders/rays/ground.lane` | a chunk's triangles, and what a hit on the terrain is |
| `../ray_tests`, `../ground_tests` | the tests, on the GPU |

## Using it

From the host, between frames:

```
render.set_ray_scene(&r, { on = true, .. });   // until { .. }; memory comes with the next frame
render.has_ray_queries(&r)                     // whether this GPU can
render.ray_scene_problem(&r)                   // "", or why there is none though it was asked for
render.ray_scene_ready(&r)                     // every loaded mesh is in it
render.ray_scene_stats(&r), render.ray_scene_bytes(&r)
```

An effect of the renderer asks by itself, in `ensure_rays` (`asked`), and then:

1. Its pass comes after `ray_scene` in `frame.build`, only with `Config.rays`, and has
   `use(.rays, .compute_trace)` (or `.fragment_trace`) among its accesses. That is all the
   synchronization there is.
2. It hands its kernel `ray_tables(r)`, one address, as a `*const rays.Tables`.
3. When `cfg.rays` is false though it asked (no ray queries, no memory), it does without.

In the shader:

```
import eng.render.shaders.rays;

pub kernel mirror(scene: *const rays.Tables, ..) grid(1) group(64)
{
    let t = rays.tables(scene);
    let h = rays.closest(t, rays.ray(from, dir, rays.SOLID));
    if (h.hit)
    {
        let s = rays.surface(t, h, dir, width);      // s.look: material.SurfaceOutput, as the G-buffer has it
        let start = rays.leave(s.position, s.face);  // where the next ray starts
        let dark = rays.blocked(t, rays.toward(start, lamp));
    }
}
```

- `ray` passes through the back of one-sided surfaces, as the G-buffer does; `toward` does not, as the
  shadow maps do not.
- The mask says what a ray meets: `SOLID` (what the G-buffer draws), `SHADOW` (of that, what casts
  shadows), `GLASS` (transparent surfaces, which `SOLID` leaves out), or-ed as wanted.
- `closest` and `blocked` handle alpha-tested surfaces. `h.id` and `s.object` are the object's row,
  or the terrain's: look at `is_ground(id)` before you read the object table with one.
- A ray that starts on something **drawn** goes through `over_ground` last (`reflect.lane`): far away
  the ground that rays meet is coarser than the drawn, and may lie a little over it. Rays that start
  at a hit need not.
- `width` is how wide the ray's cone is at the hit: it picks the textures' level. 0 reads them at full
  size.
- A hit's material goes through the G-buffer's own functions (`deferred.standard_values`, `perturb`).
- **Lanes that are off still read textures.** Lane masks loads and stores, but not texture reads, and a
  gang goes on while any of its rays does. A handle taken from a hit is undefined in a lane without one,
  and reading through it makes the GPU fault (device lost), or not, by luck. Choose it from a real one
  where the lane has a hit, as `read` in `trace.lane` does.
- Traces run on the GPU only, not in the interpreter or on the CPU: a test needs a real device
  (`ray_tests/tests.lane` has one to copy).

## How it works

**Loaded meshes** are built once from their finest LOD, up to `RaySettings.budget` triangles in a frame,
then compacted: frame n builds a batch, n + 2 knows how small each one gets and copies it there, n + 4
gives the first copy back. A mesh is in the scene from its small copy on; until then rays miss it.

**Skinned meshes** have a structure each, in the scene from their first frame. It is refitted to each new
pose, and built anew every 120 to 240 poses, in turn.

**The top level** has an instance per object row, whose index is the row. A kernel writes them from the
object table, so the CPU does nothing per object. It is built anew, in a frame where a row, a material
or a pose changed or a mesh arrived, and otherwise left as it is.

**The terrain** ([eng.terrain](../../terrain/README.md)) has no meshes, so its structures are chunks
of 32 x 32 cells, with the heights the drawn patches have at that level of detail. A quadtree cuts them
finer toward the camera: every sample within `RaySettings.ground` samples (96), every second one twice
as far, and so on to the terrain's end. (At High every sample is drawn out to 512.) Chunks go
through the meshes' batches, in what those leave of the budget: ground that rays do not meet at all
first, then what was edited, then finer detail, the nearest first. Until a chunk is built rays meet the
one it replaces, the coarser one or the ground as it was, so there is never a gap and never both. An
edit is there 3 to 6 frames later, a large one in as many batches as it needs. Where chunks of different levels meet, skirts close the cracks. Holes
are open, as they are drawn at that level.

A hit reads the height samples and the ground's materials itself, nothing more is stored: two materials
blended as `ground_fs` does, or the far map where the ray's cone is wide.

![Metal in samples/outdoor: rays pass through the ground (left), and meet it (right)](terrain.jpg)

**Builds are batched** (`together.lane`). `std.gpu` records one build a call, and the driver runs those one
after another: Sponza took 31.6 ms in one frame that way, and takes 2.8 ms with its builds in one call.

## Measured

RX 7900 XTX, medians, GPU time of the `ray scene` pass:

| | Time | Memory |
|---|---|---|
| 10,000 objects, 1,024 of them moving each frame | 0.07 ms | 22 MiB |
| 100,000 objects, the same | 0.19 ms | 70 MiB |
| Sponza, nothing moving (103 meshes, 262,267 triangles) | 0.001 ms | 21 MiB |
| Sponza, while its meshes are built (10 frames) | 3.4 ms in all, 1.8 ms in the worst frame | 48 MiB |
| 100 characters (400 skinned meshes, 372,000 triangles), all moving | 0.72 ms, 1.08 at most | 142 MiB |
| 1,000 characters (4,000 skinned meshes, 3.7 million triangles), all moving | 6.9 ms, 7.8 at most | 796 MiB |

The terrain, in `samples/outdoor` with `--mirrors --reflections rays` at 2560x1440: GPU ms, the lowest
median of three runs in turn, on a GPU that other programs used too:

| | Without it (`--ray-ground 0`) | With it | And a brush at work every frame |
|---|---|---|---|
| `ray scene`, camera still | 0.001 | 0.001 | 0.050 to 0.066 |
| `ray scene`, on a 40 s flight: median, 95% | 0.001, 0.002 | 0.001, 1.32 | 0.002, 1.41 |
| Light on what reflections hit, meadow and path | 0.039, 0.019 | 0.084, 0.050 | 0.084, 0.051 |
| Whole frame, on the flight | 4.68 | 4.91 | 5.00 |

The reflections' rays themselves take 0.3 to 0.5 ms there with and without it, too noisy to tell apart.
The CPU's median is 0.1 ms higher on the flight, and 0.2 while a brush is at work. Some 90 to 240 chunks
of 2,304 triangles each are in the scene. Memory: 17 MB without the terrain, 52 MB with it once builds have
rested for 240 frames, 80 while they go on, and up to 147 on the flight: the pool's blocks double in size
and are kept, and a camera that jumps has the chunks of both places for a while.

Off: no pass, 0 bytes, and the G-buffer takes what it did (0.374 ms in Sponza, the same image bit for
bit). A build costs about 0.3 ms and 9 ns a triangle.

```
lane-out\culling\culling.exe --headless --bench --objects 10000 --rays
lane-out\sponza\sponza.exe --bench --1440p --view 0 --rays [--ray-budget N]
lane-out\character\character.exe --bench --rays
lane-out\outdoor\outdoor.exe --bench --mirrors --reflections rays [--ray-ground N] [--edit]
lane-out\sponza\sponza.exe --shot FILE --view-mode 33 [--no-lod]   (debug.ViewMode.ray_error)
```

`ray_error` compares a ray per pixel with the G-buffer: 0.0004% of the pixels differ with nine animated
characters, and 0.27% in Sponza with `--no-lod`, nearly all on its plants (below);
0.36% where the G-buffer draws coarser LODs. Run that Sponza shot after a change to
`trace.lane`: its half-loaded frames found a fault that the tests do not find.

## What it leaves out

- **Only the finest LOD.** Where the G-buffer draws a coarser one, a ray that starts on it may be a
  little inside or outside the finest: start from a hit, or with an offset.
- **Alpha tests read the full-size texture**; the G-buffer reads the level the pixel needs, so the edges
  of far leaves differ.
- **Materials of a library's own** (`eng.material`): geometry and holes are right (holes by the base
  color map), but `surface` gives only their base color factor and map, roughness and metalness, with
  `custom` set.
- **Small holes in far terrain** are closed there, as they are drawn: a level has only its own samples.
- **Glass** is there under `GLASS`, but `surface` says nothing of how it transmits.
- Particles, fog and sprites are not in it.
- **Big crowds**: every skinned mesh that moves is refitted every frame, wherever it is.
- A mesh larger than the budget is built alone, in one frame.
- Texture sizes, which pick the level, are known for the renderer's own textures; others are taken to be
  1024 wide.
