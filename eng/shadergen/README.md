# Metadata-driven shader libraries

Use **Shaders > New shader** in a project, choose the domain, enter a Lane type name such as `Water`, then choose **Create and open**. The editor creates `src/shaders/Water.lane`, requests a build and opens the source in FastIDE. The author owns the struct, field metadata and evaluation function. The editor regenerates `src/shaders/generated.lane`, including the exported `lane_materials` entry point and renderer stage bindings.

```lane
import eng.material;

// @material(surface, "Water")
pub struct Water
{
    @range(0.0, 1.0) roughness: f32 = 0.2,
}

pub spmd fn shade_Water(s: varying material.SurfaceInput, p: varying Water) -> varying material.SurfaceOutput
{
    var o = material.surface_defaults(s);
    o.base_color = f32x3(0.12, 0.38, 0.8);
    o.roughness = p.roughness;
    return o;
}
```

Keep the two slashes. Lane supports reflected field attributes. The engine reads the declaration marker from a comment on its own line immediately above the public struct. The quoted name is the library key. Use a unique identifier up to 32 characters for each key and type. The function name is `shade_` followed by the type, and initial values come from the field defaults. Keep library keys stable when moving files so existing instances still resolve.

| Marker domain | Generated binding | Editable input |
| --- | --- | --- |
| `surface` | G-buffer fragment, including coverage and typed row access | Surface input and varying parameters |
| `post` | Post-tone-map fragment | Color and uniform parameters |
| `hdr` | HDR post fragment | Color and uniform parameters |
| `volume` | Shared fog injection stage | Volume input, parameters, noise |
| `cloud` | Shared cloud march and lighting kernels | Cloud input, parameters, noise |

For surfaces, select a material file in **Content** and set **Surface** in **Details**. A single definition can back many `.lmat` instances. A mesh draw selects an object through `first_instance`. Its material reference selects a shared 96-byte GPU row with 16 header bytes and 80 parameter bytes. The generated wrapper reads a typed view of that row. A shader does not need its own parameter buffer. Other domains use their own stage inputs.

## Generation and builds

The engine scans direct `.lane` children of `src/shaders`. The editor checks for changes about once a second and synchronizes before building. Definitions are sorted by key. A malformed marker or duplicate stops generation. A compiler error leaves the last working library in use. Save a correction to retry. Use the existing [hand-written library](../../samples/materials/README.md) approach for custom stage interfaces, particle kernels or custom budgets.

On first use the generator inserts `build.dll("materials", "src/shaders")` in a literal outputs list or creates a minimal manifest, and adds an `eng` mapping to `project.imports` if needed. The automatic mapping uses the local engine path. For portable projects replace it with a relative path. Existing hand-written libraries keep their own entry point. There is no automatic migration or mixing of the two registration methods.

For terminal or CI use, build the [shadergen tool](../../tools/shadergen/README.md). Direct `lane build` consumes the generated source as it stands. Run the generator before a terminal build after adding, renaming or removing definitions. Keep the generated file under version control for clean checkouts. The generator owns the entire file, including any local edits to it.
