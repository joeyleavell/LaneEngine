# A material library

The material system's sample library ([`eng/material`](../../eng/material/README.md),
[`docs/materials/PROPOSAL.md`](../../docs/materials/PROPOSAL.md)): a project whose one output is
`build.dll("materials", "assets/shaders")`. The engine loads its working build and calls
`lane_materials`, which registers seven volume materials and the fog injection stage that
evaluates them.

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
- [`library.lane`](assets/shaders/library.lane): `lane_materials`, one `material.volume` call
  per definition (its case in the switch) and `material.volume_stage`.

```powershell
lane request samples\materials build      # or: lane build samples\materials
lane-out\sponza\sponza.exe --fog --volumes --materials samples\materials --custom 7
```

In Sponza's window the library reloads within a second of a new working build: edit a
material, `lane request samples\materials build`, and the volumes change. A build that fails
to compile never becomes the working build. A library that is refused (over its budgets, a
bad parameter struct, two volumes with one case) leaves the loaded one running and says
why once.
