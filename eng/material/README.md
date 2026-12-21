# eng.material

Material definitions, instances and the bounded shader registry. The design, its budgets and
the plan are [`docs/materials/PROPOSAL.md`](../../docs/materials/PROPOSAL.md). This module is
Phase 1 of it: the layouts, parameter schemas, the registry and its pipeline accounting. The
renderer does not read these rows yet: it still draws `data.Material` rows, sorted into draw
buckets by coverage (`eng/render/README.md`, Culling and LOD).

| What | Where |
|---|---|
| `Row` (128 B): `Header` (32 B: `RowInfo` slot, domain, coverage, two-sided, geometry program, cutoff; the `@coverage` texture and its UV transform; schema revision) and a 96 B payload | `material.lane` |
| `Texture` (`packed struct : u32`): bindless image, sampler, UV transform | `material.lane` |
| `describe(comptime T, name, defaults, out)`: a parameter struct into a `Schema` | `material.lane` |
| `Budgets`, `HARD`, `check_budgets`, `worst_case` | `material.lane` |
| `Registry`: `init` (built-ins), `register`, `register_geometry`, `retire`, `slot_of`, `pipelines` | `material.lane` |

## Parameters

A definition's parameters are one struct. Its fields are `f32`, `i32`, `u32`, `bool`, `f32x2`,
`f32x3`, `f32x4` or `material.Texture`, at most 32 of them in at most 96 bytes, with at most 8
textures. Attributes are metadata, read with `std.meta` at compile time:

```lane
pub struct WetStone
{
    @color @label("Tint") @category("Surface") tint: f32x3,
    @range(0.0, 1.0) @label("Wetness") @tooltip("0 dry, 1 soaked") wetness: f32 = 0.5,
    @texture("srgb") @coverage @label("Albedo") albedo: material.Texture,
    @texture("normal") normal: material.Texture,
}
```

- `@label`, `@category`, `@tooltip`: what the editor shows (the label defaults to the name).
- `@range(lo, hi)`: a number's range.
- `@color`: an `f32x3` or `f32x4` is a color.
- `@texture("srgb" | "linear" | "normal")`: how a texture is read (default `"srgb"`).
- `@coverage`: the texture whose alpha the masked coverage tests, in every pass (the
  `rigid_masked` geometry program reads it from the row's header). At most one.

The field's name is its id in files; its offset is where it sits in the payload. `describe`
refuses anything else and says why (`Schema.why`).

## The registry

Each domain has a fixed array of slots (`HARD`: 32 surface, 16 geometry programs, 16 volume,
32 post). A project's `Budgets` say how many it may use (defaults 16, 8, 8, 16). Slot 0 of each
domain is the engine's: Standard Surface (opaque and masked, rigid), Standard Volume; geometry
programs 0 and 1 are `rigid` and `rigid_masked`.

- `register(&r, name, features)` gives a definition the slot it had (a reload: same slot,
  `generation` + 1), else the lowest free slot within the budget, else -1 and a message naming
  the definition and the budget to raise.
- `retire` frees a slot. The caller reuses it only once no row and no frame in flight uses it.
- `pipelines(&r)` is the proposal's formula for what the registered set costs:
  `Σ surface coverage modes + geometry programs × depth classes + volume injection (1, or 2
  with a custom volume) + post definitions`. `worst_case(budgets, editor)` is the same at full
  budgets: 74 pipelines at the defaults in the editor, 146 at `HARD`, plus the engine's 41
  (`ENGINE_PIPELINES`).

`lane test eng/material` checks the layouts, the reflection, refusals, slot lifetime and the
formula against 200 random registered sets.
