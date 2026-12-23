# A material library

The material system's sample library ([`eng/material`](../../eng/material/README.md),
[`docs/materials/PROPOSAL.md`](../../docs/materials/PROPOSAL.md)): a project whose one output is
`build.dll("materials", "assets/shaders")`. The engine loads its working build and calls
`lane_materials`, which registers seven volume materials and the fog injection stage that
evaluates them, and two cloud materials with their kernels.

| Definition | Case | What it shows |
|---|---|---|
| `mist` | 1 | wind-driven noise eroded to wisps, thinner toward the volume's top |
| `smoke` | 2 | a rising, widening column, swirling |
| `wisp` | 3 | a faint glowing core with flickering emission |
| `poison` | 4 | a dense green cloud with a faint glow, backscattering |
| `dust` | 5 | thin, strongly forward-scattering bands |
| `embers` | 6 | sparse rising emissive specks |
| `curtain` | 7 | slow vertical bands of colored light |

- [`media.lane`](assets/shaders/media.lane): each definition's parameter struct (its fields'
  attributes are what the editor shows) and its evaluation function.
- [`volumes.lane`](assets/shaders/volumes.lane): the library's injection stage, the engine's
  steps (`eng.render.shaders.fog`) with a `switch` on each volume's case. The case is uniform
  (one volume at a time), so a volume runs only its own material's code.
- [`clouds.lane`](assets/shaders/clouds.lane): two cloud materials, `rolls` (long parallel
  clouds) and `thunderhead` (heaps that flicker from inside, and light the land through the
  sky), and the two kernels that evaluate them. Open `scenes/clouds.lscene`, then Render
  Settings > **Clouds**; or `lane-out\clouds\clouds.exe --shot x.ppm --kind cumulonimbus
  --material thunderhead --sun -6,40 --ev 4 --view 1 --time 120.6`.
- [`post.lane`](assets/shaders/post.lane): four post-process materials, each its own fragment
  stage: `haze` (after lighting: distance tints toward a color), `grade` (before tone mapping:
  exposure, contrast, saturation, tint), `vignette` and `fringe` (chromatic aberration), both
  after tone mapping. The scene's environment runs `grade` and `vignette`.
- [`surfaces.lane`](assets/shaders/surfaces.lane): four surface materials: `wet` (darker and
  glossier with wetness, the material's albedo and normal maps), `posterize` (color bands and
  a rim glow), `hologram` (animated emissive scan lines) and `marble` (procedural veins in
  world space). [`variants.lane`](assets/shaders/variants.lane) has twelve tinted ones, so 16
  distinct surface definitions can be measured (the library raises its surface budget to 20).
- [`library.lane`](assets/shaders/library.lane): `lane_materials`, one `material.volume` call
  per definition (its case in the switch) and `material.volume_stage`.

```powershell
lane-out\editor\editor.exe samples\materials\Materials.lproject
lane request samples\materials build      # or: lane build samples\materials
lane-out\sponza\sponza.exe --fog --volumes --materials samples\materials --custom 7
lane-out\sponza\sponza.exe --materials samples\materials --post "haze@lighting,grade,vignette,fringe"
lane-out\sponza\sponza.exe --materials samples\materials --surfaces 4
lane-out\sponza\sponza.exe --materials samples\materials --post "grade,vignette@ui"
```

`@ui` runs a post material before UI, after anti-aliasing.

It is also an editor project, opening `scenes/showcase.lscene`: the volumes, the post chain,
and spheres with `wet` (bricks), `posterize`, `hologram` and `marble` as scene materials and
two `.lmat` instances (`assets/materials/wet_bricks.lmat`, `hologram_red.lmat`).
`scenes/volumes.lscene` puts each volume material in a fog box
beside a pillar and a lamp. Select a box to see its material's parameters in the Inspector,
edit `assets/shaders/media.lane` and save to see it rebuild, and open the **Shaders** panel.
Embers stay coarse: froxel fog cannot draw specks smaller than a froxel, which is the
Particle domain's job.

In Sponza's window the library reloads within a second of a new working build: edit a
material, `lane request samples\materials build`, and the volumes change. A build that fails
to compile never becomes the working build. A library that is refused (over its budgets, a
bad parameter struct, two volumes with one case) leaves the loaded one running and says
why once.
