# eng.asset: `.lasset`, a file that is the GPU's data

A `.lasset` file holds meshes, materials, instances and textures in exactly the formats the renderer's GPU streams and images use (`eng.render.data`; BC7 and BC5 blocks for textures). Loading one is: read the file, check every offset in it, and copy each section into the renderer's tables and images: one copy per section (per mip level for textures), no decoding. `.glb` files are converted to it by a converter written in Lane, fast enough to run when a game loads (`asset.load_or_convert`) as well as offline (`tools/assetc`).

```lane
var pool = cpu.create_pool(&arena, cpu.PoolDesc{ threads = 0 });
let loaded = asset.load_or_convert(&arena, &pool, "level.glb");   // its cache when current, else converted (and cached)
if (!loaded.ok) { io.print(loaded.message); return 1; }
let (first_mesh, first_material, ok) = render.add_asset(&r, &loaded.asset);   // one copy per section
let (first_row, placed) = render.add_instances(&r, &arena, &loaded.asset, first_mesh, first_material, f32x4(0.0, 0.0, 0.0, 1.0));
```

| File | What |
|---|---|
| `format.lane` | The header, section table and records; `layout`; `open`, which validates a file's bytes and returns views into them (`Asset`) |
| `convert.lane` | `.glb` or binary `.fbx` → `.lasset` in memory: `convert(arena, pool, bytes) -> Result` (bytes, stats) |
| `skeleton.lane` | The converter's skeletons, skins, vertex weights and clips |
| `textures.lane` | The converter's textures: which images the materials use, decoded, mip-mapped and compressed into the textures section |
| `image_asset.lane` | Texture assets, a `.lasset` holding only a textures section: `convert_image(arena, pool, png_or_jpeg, role)` (BC7 sRGB for color, BC5 for normals and linear BC7 for ORM, the full mip chain, PSNR of level 0 from sampled blocks) and `extract_texture(arena, asset, k)` (one texture of an asset, its blocks copied). `eng.assetdb` uses both |
| `cache.lane` | `load(arena, path)` for a `.lasset`; `load_or_convert(arena, pool, glb_path)`, `load_or_convert_in(..., dir)`, `load_or_convert_to(..., cache_path)`; `cache_path`, `make_dirs` |
| `hash.lane` | The source hash a cache is checked with |
| `verify.lane` | `verify(arena, pool, glb, asset)`: every triangle decoded (with the vertex stage's functions) against the source |
| `json/` | A minimal JSON tokenizer (`eng.asset.json`) |
| `gltf/` | The `.glb` container and the glTF tables the converter needs (`eng.asset.gltf`) |
| `fbx/` | Binary FBX: the container (`read.lane`), and its scene as a `.glb` in memory (`scene.lane`, `write.lane`) (`eng.asset.fbx`) |
| `image/` | PNG and baseline JPEG decoding into RGBA8, zlib inflate (`eng.asset.image`); `image/testdata` holds its test vectors |
| `bc/` | Mip chains, BC7 and BC5 encoders (kernels, a lane per 4x4 block), BC7/BC5 decoders for tests and measurements (`eng.asset.bc`) |
| `tests.lane` | `lane test eng/asset` from the repository's root |
| `animtests/` | Skeletons, clips and FBX: `lane test eng/asset/animtests`, in seconds |

`tools/assetc` is the command-line converter, `tools/assetc/make_test_glbs.py` makes synthetic test files (`textures.glb` among them), `tools/assetc/make_test_images.py` the image test vectors, and `samples/model` is a viewer.

## The format

Little-endian. A header, a section table right after it, then sections, each at an offset that is a multiple of 16 and padded with zeros to a multiple of 16. Offsets and sizes are `u32`: a file is under 4 GiB.

### Header (80 bytes, at 0)

| Offset | Type | Field | |
|---|---|---|---|
| 0 | u32 | magic | `0x5453414C`, the bytes `LAST` |
| 4 | u32 | version | 4 (112-byte materials). Reconvert older standalone assets from source |
| 8 | u32 | converter | 5. A version mismatch rebuilds the source cache |
| 12 | u32 | section_count | entries in the section table |
| 16 | u32 × 2 | source_hash | the source `.glb`'s hash (`hash.lane`), low word first |
| 24 | u32 × 2 | source_size | the source's size in bytes, low word first |
| 32 | u32 | file_size | this file's size: a shorter or longer file is refused |
| 36 | u32 | vertex_count | vertices in the positions and attrs sections |
| 40 | u32 | index_count | indices in the index section (with the pads, below) |
| 44 | u32 | mesh_count | |
| 48 | u32 | material_count | |
| 52 | u32 | instance_count | |
| 56 | u32 | triangles | of the full meshes (`index_count` has their LODs' too) |
| 60 | u32 | texture_count | records in the textures section; 0: the file has no textures section |
| 64 | f32 × 4 | bounds | every instance's bounds in the asset's space: center xyz, half-diagonal (a viewer frames the camera with it) |

### Section table (16 bytes per entry, at 80)

| Offset | Type | Field | |
|---|---|---|---|
| 0 | u32 | kind | 1 positions, 2 attrs, 3 indices, 4 meshes, 5 materials, 6 instances, 7 textures |
| 4 | u32 | count | elements |
| 8 | u32 | offset | from the start of the file; a multiple of 16, past the table |
| 12 | u32 | size | bytes, ≥ count × the element's size (rounded up to 16) |

Kinds 1–6 must each appear exactly once; their counts must equal the header's. Kind 7 appears once when `texture_count` is not 0, and not at all when it is. Kinds 8–16 are skeletal animation's, in files that have some. The converter writes them in this order, but any order that validates loads.

### Sections

The first three are the renderer's vertex and index streams byte for byte (`eng.render.data`), so they are copied to the GPU as they are.

**1. positions**: `u32x2` (8 bytes) per vertex. x, y and z quantized to 21 bits each within the vertex's mesh's bounds cube, `bounds.xyz ± bounds.w`:

| Word | Bits | |
|---|---|---|
| 0 | 0–20 | x |
| 0 | 21–31 | y, its low 11 bits |
| 1 | 0–9 | y, its high 10 bits |
| 1 | 10–30 | z |
| 1 | 31 | 0 |

`q = round(clamp((p − c) · 0.5 / r + 0.5, 0, 1) · (2²¹ − 1))` per axis; decoding is `p = c + (q · 2 / (2²¹ − 1) − 1) · r` (`data.pack_position`, `data.decode_position`). A step is 2r / (2²¹ − 1), about a millionth of the mesh's size; decoding is within half a step of the source (and f32 rounding: the tests allow 0.6 steps).

**2. attrs**: `data.VertexAttr` (8 bytes) per vertex.

| Offset | Bits | |
|---|---|---|
| 0 | 0–15, 16–31 | normal: octahedral x, y as snorm16 (`round(v · 32767)`) |
| 4 | 0–15, 16–31 | uv: u, v as IEEE half floats (round to nearest even; below 2⁻¹⁴ is zero, as Lane flushes f16 denormals). Tiling UVs outside [0, 1] keep 11 significant bits |

**3. indices**: `u16` per index, relative to the mesh's first vertex (the draw's `vertex_offset` adds it), so a mesh has at most 65536 vertices. Every mesh's index range starts at an even index: after a mesh with an odd count comes one pad index (0), not part of any mesh.

**4. meshes**: 100 bytes per mesh: one glTF primitive, or one piece of a primitive with more than 65536 vertices.

| Offset | Type | Field | |
|---|---|---|---|
| 0 | u32 | first_index | in the index section: every LOD's indices lie in [first_index, first_index + index_count) |
| 4 | u32 | index_count | a multiple of 3 |
| 8 | u32 | vertex_offset | the mesh's first vertex in the positions and attrs sections |
| 12 | u32 | vertex_count | 1..65536 |
| 16 | f32 × 4 | bounds | object space: the AABB's center and half-diagonal. The renderer's culling sphere, and the cube positions are quantized in |
| 32 | u32 | material | the primitive's material, in the materials section |
| 36 | u32 | lod_count | 1..4 (as many as simplification made, and the full mesh) |
| 40 | u32 | skin | the skin that moves it + 1, 0: static |
| 44 | u32 | first_weight | skinned: vertex 0's in the weights section |
| 48 | `data.Lod` × 4 | lods | each 12 bytes: first_index (u32, in the index section), index_count (u32), error (f32: object-space geometric error; 0 for LOD 0). Entries past lod_count are zero |
| 96 | u32 | colors | painted: 1 + vertex 0's in the colors section, 0: not |

**5. materials**: `data.Material` (112 bytes) per material, the renderer's row with the asset's own references in the map and sampler fields (`render.add_asset` rewrites them to bindless indices):

| Offset | Type | Field | |
|---|---|---|---|
| 0 | u32 | base_color | RGBA8 factor (linear; R in bits 0–7, A in 24–31), from `baseColorFactor` |
| 4 | u8 | params.roughness | `roughnessFactor` × 255 |
| 5 | u8 | params.metalness | `metallicFactor` × 255 |
| 6 | u8 | params.sampler | a `SamplerMode`: bits 0–1 wrap u, 2–3 wrap v (0 repeat, 1 clamp, 2 mirror), bit 4 nearest filtering; 5–7 zero. From the base color map's glTF sampler, else the normal map's, then metallic-roughness, emission or occlusion in that order; 0 (repeat, linear) without one |
| 7 | u8 | params.alpha_cutoff | 0: opaque. glTF's `alphaMode` `MASK`: `alphaCutoff` (0.5 when absent) × 255, at least 1; the renderer discards fragments whose base color alpha is below it. `BLEND` uses flag bit 7 |
| 8 | u16 | base_color_map | texture k + 1 in the textures section, 0: none (`baseColorTexture`) |
| 10 | u16 | normal_map | the same (`normalTexture`) |
| 12 | u16 | metal_rough_map | the same (`metallicRoughnessTexture`) |
| 14 | u16 | flags | bit 0 double sided, bit 1 unlit, bit 7 alpha blend, bit 13 transmission, bit 14 light through (blended, without transmission) or scatter (not blended) |
| 16 | u16 x 2 | surface maps | emissive and occlusion, same indexing |
| 20 | u32 | emissive | linear factor in RGB9E5 |
| 24 | f32 x 3 | factors | emissive intensity, normal scale and occlusion strength. With transmission, the last word holds occlusion strength (low 8 bits), transmission factor (next 8 bits) and linear texture index (high 16 bits). With light through, occlusion strength and that factor in the same bits; with scatter, occlusion strength and tenths of a millimeter |
| 36 | 12 B x 5 | UV transforms | base, normal, metallic-roughness, emissive, occlusion. Each has half2 scale, half2 offset and f32 rotation in radians |

A primitive without a material gets glTF's default (white, roughness 1, metallic 1, no maps), added as the last material.

**6. instances**: 32 bytes per instance: an object to place.

| Offset | Type | Field | |
|---|---|---|---|
| 0 | f32 × 4 | pos_scale | world position, uniform scale |
| 16 | u32 × 2 | rotation | unit quaternion, snorm16 × 4 (`data.pack_quat`) |
| 24 | u32 | mesh | in the meshes section |
| 28 | u32 | material | in the materials section |

**7. textures**: `texture_count` records of 80 bytes, then the textures' blocks. Each level is copied into its image as it is (`gpu.copy_buffer_to_image` per level).

| Offset | Type | Field | |
|---|---|---|---|
| 0 | u32 | format | 1 BC7 sRGB (base color), 2 BC7 linear (ORM), 3 BC5 (normal maps) |
| 4 | u32 | width | 1..16384 |
| 8 | u32 | height | 1..16384 |
| 12 | u32 | mip_count | 1..16, at most down to 1×1 (the converter writes every level) |
| 16 | u32 × 16 | mips | each level's first byte from the start of the file; a multiple of 16; entries past mip_count are 0 |

Level m is `max(width >> m, 1)` × `max(height >> m, 1)` texels: `ceil(w / 4) × ceil(h / 4)` 16-byte blocks, rows of blocks top to bottom (what `copy_buffer_to_image` reads with a zero row length). The converter writes the records, then every level of every texture in order, with no gaps; records are 80 bytes, so the first block is 16-aligned.

- **BC7 sRGB** (base color and emission): RGBA. The GPU decodes it to linear.
- **BC5** of a normal map: X and Y of the tangent-space normal (glTF's R and G), as unorm; Z is rebuilt (`sqrt(1 − x² − y²)`).
- **BC7 linear** preserves occlusion in R, roughness in G and metallic in B. A shared ORM image takes one texture. A separate occlusion map uses its red channel.

**8-15. skeletal animation** (none of them, or as needed; the records are
[`eng.anim`](../anim/README.md)'s, whose README says what they mean):

| Kind | Element | |
|---|---|---|
| 8 weights | `u32x2` | per vertex of a skinned mesh: joints u8 x 4 (in the mesh's skin), weights unorm8 x 4 summing to 255. A mesh's start at `mesh.first_weight` |
| 9 joints | `anim.Joint` (64 B) | the skeleton, parents first |
| 10 skins | `anim.Skin` (64 B) | a mesh names its skin with `mesh.skin` (index + 1; 0: static) |
| 11 skin_joints | `anim.SkinJoint` (80 B) | at most 256 per skin |
| 12 clips | `anim.Clip` (32 B) | |
| 13 tracks | `anim.Track` (24 B) | one per joint per clip |
| 14 rotations | `u32x2` | snorm16 x 4 quaternions |
| 15 vectors | `f32x3` | translations and scales |

The names of joints and clips are in section **16 names** (bytes).

**17. colors**: `u32` per vertex of a painted mesh: `COLOR_0`, RGB or RGBA, as unorm8 x 4 (linear, R in bits 0–7). Other meshes, and those white
all over, take no space here nor on the GPU.

### Loading and validation

`asset.open(bytes)` checks, before anything is used: the header's size, magic, version and converter; the file size; the section table's bounds; every section's kind (known, not repeated), alignment, range inside the file, and size against its count; the required sections' counts against the header, and the textures section's presence and count against `texture_count`; every mesh's vertex range, index range, LOD ranges (inside the mesh's), index counts (multiples of 3), material, LOD count and bounds (finite, positive radius); **every index against its mesh's vertex count** (an SPMD pass, so a corrupt file can never make the GPU read outside a mesh); every instance's mesh and material; every texture's format, size (1..16384), mip count (1..16 and no more than its size has), and **every level's blocks inside the textures section, past the records, 16-aligned**; every material's maps (at most `texture_count`) and sampler mode (below 32). A failure is an `asset.Error` (`bad_texture` for the textures), never a crash: the tests cut converted files at every length and flip bytes all over their header, table and records, textures and materials included.

`render.add_asset` copies the positions, attrs and indices sections through staging (in pieces when larger than the staging buffer), makes an image per texture and copies each level into it (a level larger than what staging has left goes in bands of block rows), and writes the mesh and material rows rebased: `vertex_offset` and every LOD's `first_index` move by where the asset's vertices and indices landed, and a material's maps become the images' bindless indices (the renderer's 1×1 defaults for none) and its sampler mode a sampler (`eng/render/README.md`). `render.add_instances` turns instances into object rows, with mesh and material rebased.

## FBX

`convert` tells a binary FBX (7.0 to 7.7) by its first bytes and makes a `.glb` of it in memory first (`fbx.to_glb`), so FBX has no second path through the converter, and `source_glb` gives that `.glb` to whoever wants to compare. The reader takes what Mixamo writes:

- **Meshes** as polygons (fans), with normals and the first UV set by corner, control point, polygon or for all, direct or indexed; a primitive per material.
- **Skins**: clusters with their bind matrices. The mesh is baked to where it was bound, whatever node, geometric offset or units it had. A mesh without a skin that hangs from a bone moves with that bone.
- **Clips**: each animation stack's first layer, evaluated at 30 frames a second (constant, linear and cubic keys, the last without weighted tangents) through FBX's whole transform: rotation orders, pre- and post-rotation, pivots and offsets. Clips called `mixamo.com` or `Take 001` come out without a name. A stack without curves is not a clip.
- **Materials**: diffuse color and map, normal map, emission, roughness from the shininess; a transparency map makes the material alpha tested, its brightness (white is solid) put in the base color's alpha when it is an image of its own, as Mixamo's hair and lashes have it. Embedded PNG and JPEG textures, found by file name when several textures share one; one the file only names is counted (`Stats.images_missing`).
- **Units and axes** are baked in: metres, y up. Bone scale compensation and spheric rotation are not read; a character is as tall as its file says (Mixamo's Remy is 3.8 m: scale the entity). Text FBX, files older than 7.0 and left-handed axes are refused with a message saying what to do.

`tools/assetc/make_fbx.py` writes the test files (nothing in them is Mixamo's). Checked by hand with Mixamo's Remy, Walking and Hip Hop Dancing (FBX 7.7): 66 joints, all 52 of each animation's matched.

## The converter

A `.glb` (one JSON chunk, one BIN chunk; buffers with a `uri` are refused). It reads triangle lists (other modes are skipped and counted); `POSITION` (float VEC3), `NORMAL` (float VEC3), `TEXCOORD_0` (float, or normalized unsigned byte or short, VEC2); indices as unsigned byte, short or int; `byteStride` and `byteOffset`. Sparse accessors are refused with a message saying so.

- **Skins and clips.** The skeleton is the joints of every skin and the nodes above them (a file without meshes, a clip on its own, takes every animated node). A vertex keeps its four largest influences of up to eight (`JOINTS_0`/`_1`), as unorm8 weights that sum to exactly 255. A skin keeps only the joints that move a vertex, at most 256, each with a sphere around what it moves (`eng.anim`'s bounds). Clips are resampled to 30 keys a second (`STEP`, `LINEAR`, `CUBICSPLINE`) and start at 0; a channel that does not change keeps one key, and none when it is the skeleton's rest. A skinned mesh's instance is where its bind pose stands. Morph targets are counted and ignored. Joints or weights that are missing, out of range or of a kind glTF does not allow are errors.
- **Meshes.** Each glTF mesh is converted once, however many nodes use it. A primitive with at most 65536 vertices is one mesh (its indices narrowed to u16). An indexed primitive with more is split greedily: triangles in order, each piece taking vertices until the next triangle would not fit; the pieces' vertices are gathered through a remap list. A non-indexed primitive becomes pieces of 65535 vertices with indices 0, 1, 2, ...
- **Bounds** come from `POSITION`'s `min`/`max` (which glTF requires), else from the positions; a piece of a split primitive keeps the primitive's.
- **Normals.** Missing normals are computed: every triangle's area-weighted normal added to its corners (smooth across shared vertices; a non-indexed primitive gets flat faces). Missing UVs are 0.
- **Instances.** One per mesh piece per node with a mesh, walking the default scene's hierarchy (else every root node) and multiplying world matrices (`matrix`, or translation · rotation · scale). A world matrix becomes position, rotation and a uniform scale: **the largest axis's scale, so non-uniform scale is approximated**, and a mirroring matrix loses its mirror. A file with no nodes gets one instance per mesh at the origin.
- **LODs** (`eng.asset.simplify`): up to three below the full mesh, each at most a quarter of the last one's triangles, or as few as its shape allows (one that saves less than 30% is not kept; meshes under 32 triangles have none). They are index lists over the mesh's own vertices, right after its indices, so they add at most about a third to the indices and no vertices.
  - That is also their limit: where every face of a piece has normals or UVs of its own (bevelled bricks, paving, a wall with its frame), no collapse leaves right attributes at a vertex the mesh has, and all its LODs keep the full triangle count. Making vertices for LODs would need room for them in the format.
  - It collapses edges, cheapest first by quadric error (position, plus normal, UV and bones). A collapse never opens a hole, folds a sheet, turns a triangle over or removes the last of a separate piece. A border only slides along itself. UV seams and hard edges hold: a vertex only becomes one on its own side of the seam. A triangle keeps facing as its normals do (`FACING`): a bevelled brick's front never gets a side's normals, which would light it as that side. Points where meshes of one object meet (material borders, a split primitive's pieces) do not move at all, so no gap opens between two that show different LODs.
  - A LOD's error is measured, not estimated: every vertex of the full mesh against the surface left. It is the farthest one's distance, or, if more, what 19 of 20 are off by with the slide of their texture and the turn of their normal counted a third (`SLIDE`), and a vertex that follows other bones. The culling pass shows a LOD where that is under the view's error in pixels (`Settings.lod_error_px`).
  - One mesh is one workgroup, so an asset with one huge mesh uses one thread for it. `assetc --lods` lists every mesh's. Boxes and other shapes with nothing to spare keep only the full mesh.

### Textures

The textures materials use (`baseColorTexture`, `normalTexture`, `metallicRoughnessTexture`, `emissiveTexture`, `occlusionTexture`) become the textures section, one texture per image and role (an image used as two roles is two textures). An image comes from its `bufferView`; its bytes decide PNG or JPEG (the `mimeType` is not trusted).

```
plan     the materials' maps: probe each image's header (size, the memory decoding needs)
decode   every image at once, a task each on the pool's threads: PNG whole, JPEG's Huffman
         decoding; then JPEG's IDCT and color conversion on every core (tasks of 256 blocks,
         then a kernel, a lane per pixel)
mips     each level from the one above, a kernel per level (a lane per texel): a 2x2 box
         (a level of odd size repeats its edge), in linear light for sRGB color (alpha
         linear), plainly for metallic-roughness, averaged and renormalized for normal maps
encode   one dispatch for every block of every level of every texture, straight into the
         file: 64 blocks to a workgroup, a lane per block
```

- **PNG** (`image/png.lane`): every color type (gray, RGB, palette, gray + alpha, RGBA), depths 1, 2, 4, 8 and 16 (16-bit samples keep their high byte), `tRNS` (palette alpha and color keys), Adam7 interlacing, every filter. CRCs and the zlib Adler-32 are not checked (a corrupt stream fails on its codes or its length, or decodes to wrong pixels; never a crash). 8-bit RGB and RGBA without interlacing, almost every large texture, take a fast path: the rows are unfiltered as a **wavefront**, lane k on row y0 + k one pixel behind lane k − 1, so the pixels above and above-left are done when a lane needs them (from the next lane over, by a shuffle): lane_count rows at once, where a scanline is a serial chain.
- **zlib** (`image/inflate.lane`): stored, fixed and dynamic blocks; a 64-bit bit buffer refilled 8 bytes at a time, a 10-bit first-level table (stb_image's scheme, the canonical search for longer codes), matches copied 8 bytes at a time when they do not overlap.
- **JPEG** (`image/jpeg.lane`): baseline and extended sequential Huffman with 8-bit samples (SOF0, SOF1); gray or YCbCr (RGB with an Adobe marker saying so); sampling ratios of 1, 2 or 4 to the largest (4:4:4, 4:2:2, 4:2:0, 4:4:0, 4:1:1); restart intervals; interleaved and non-interleaved scans; 8- and 16-bit quantization tables. Chroma is upsampled with libjpeg's "fancy" triangle filter and converted with stb_image's fixed point, as stb_image does: Lane's output is within 2 of stb_image's for every test file and the Siamese Cat's 4096² JPEG (4:2:2 differs by up to 10 in its last column only, where stb_image's horizontal upsampler weights the last pair differently). **Not supported, refused as `Error.unsupported`**: progressive (SOF2), lossless and arithmetic-coded JPEG, 12-bit samples, CMYK (4 components), and heights given by a DNL marker.
- **BC7** (`bc/bc7.lane`), for base color: mode 6 (one subset, RGBA endpoints of 7 bits + a p-bit, 4-bit indices) for every block: endpoints from the block's principal axis (power iteration on the 4×4 covariance), quantized with the better p-bit, indices by projection checked against the neighboring index, then two least-squares refits kept when better. An opaque block whose mode 6 error is above 256 (squared, summed over its 16 texels) also tries **mode 1** (two subsets of RGB, 6 bits + a shared p-bit, 3-bit indices) over the 4 partitions closest, in Hamming distance, to the split of its texels by its principal axis, each subset fitted the same way, and keeps the better. The bitstream is checked against the GPU: an RX 7900 XTX decodes every block within 1 of the CPU decoder (`bc/decode.lane`).
- **BC5** (`bc/bc5.lane`), for normal maps (X, Y) and metallic-roughness maps (roughness, metalness): each channel's endpoints at its extremes in the 8-value mode, indices by rounding, one least-squares refit kept when better.
- An image that cannot be read (no `bufferView`: a `uri`; neither PNG nor JPEG; a bad header) is dropped: its materials use the renderer's default for that map. One that fails to decode is filled with the map's neutral value (white; a flat normal). Both are counted in `Stats` (`textures_dropped`, `textures_failed`, `texture_message`); conversion goes on.
- Supports `KHR_texture_transform` per map, `KHR_materials_unlit`, `KHR_materials_emissive_strength`, normal scale, occlusion strength and `doubleSided`. The factors of `KHR_materials_ior`, `KHR_materials_specular` and `KHR_materials_clearcoat` are read, their textures are not. Masked and opaque materials can each be single or double sided. A positive `KHR_materials_transmission.transmissionFactor` selects the forward path even for opaque coverage. Its optional texture uses the linear red channel at UV0, without a separate transform. `KHR_materials_diffuse_transmission.diffuseTransmissionFactor` is read for `BLEND` materials without transmission, as light through sheer cloth; its color and textures are not. A material's `extras` may hold `scatter`, how many millimeters light spreads under it as in skin.
- `BLEND` uses base color alpha for coverage. All maps use `TEXCOORD_0`. Other requested UV sets are counted. Tangents are reconstructed in the G-buffer.

### How it runs

```
parse    glb chunks; JSON tokens (SWAR scanning of strings and numbers); glTF tables.
         Accessors are read only when a primitive needs them (animation data never is)
plan     every primitive's pieces and the file's layout; the scalar jobs (computed normals,
         splits) as tasks, run on the pool's threads at once
encode   two kernels over every core write the vertex and index sections straight into the
         file: one workgroup per 1024-vertex block of any mesh, so one dispatch covers the file
finish   mesh records, materials, instances, header, section table
```

In the vertex kernel a gang's lanes are consecutive vertices. Their interleaved source floats (x, y, z, x, …) are read as whole contiguous vectors and dealt to the lanes with `shuffle`, and their two output words go out the same way; only strided or remapped sources use gathers. Indices go out as u32 pairs (made with shuffles), never as u16 stores. Rounding to integers is done by the float adder (adding 1.5 · 2²³). The reasons are in the codegen notes below.

### The cache

`load_or_convert_to(arena, pool, glb_path, cache_path)` reads the `.glb`, hashes it, and reads `cache_path`; the cache is used when it opens and its header has the `.glb`'s hash and size and this converter's version. Otherwise the `.glb` is converted in memory, opened (validated) and written to `cache_path`. `load_or_convert` keeps caches in `lane-out\cache` under the working directory (`default_cache_dir()`; `load_or_convert_in` takes another folder, and makes it if missing). A cache is named for the `.glb`'s stem and a hash of its full path: `C:\models\plaza.glb` → `lane-out\cache\plaza-1f0c3a9e5b7d2468.lasset`. So two models with one name in different folders keep separate caches. **Nothing is ever written next to the source**, which may be in another project, a read-only folder or a download. `assetc` without an output path writes that same cache.

The hash sums murmur3's finalizer of every 32-bit word mixed with its position, twice with different keys (64 bits), plus the tail and the length. A sum does not depend on the order of its terms, so any split of the work over lanes and threads gives the same value, and it runs on every core at memory speed (≈30 GB/s here). It is a change detector, not a cryptographic hash.

## Sizes

| | Before | After |
|---|---|---|
| position | `f32x3`, 12 B | `u32x2`, 8 B |
| attributes | 8 B (normal snorm16×2, uv unorm16×2) | 8 B (normal snorm16×2, uv half×2) |
| per vertex | 20 B | **16 B** (−20%) |
| per index | 4 B (`u32`) | **2 B** (`u16`, −50%) |

| File | Vertices | Indices | `.glb` | `.lasset` | Geometry before → after |
|---|---|---|---|---|---|
| plaza.glb (real, non-indexed) | 641,052 | 641,060 | 30.8 MB | 11.5 MB | 15.4 → 11.5 MB |
| ship.glb (real) | 404,685 | 404,692 | 19.4 MB | 7.3 MB | 9.7 → 7.3 MB |
| Siamese Cat.glb (real; 3.6 MB JSON, textures) | 7,914 | 36,912 | 68.4 MB | 67.3 MB (67.1 MB of BC7 / BC5 textures) | 0.31 → 0.20 MB |
| huge.glb (synthetic, 48 × 65536 vertices) | 3,145,728 | 18,727,200 | 175.6 MB | 87.8 MB | 137.8 → 87.8 MB |

The `.glb`s are float positions, normals and UVs (and animation the converter skips); the Siamese Cat's textures are in its `.lasset` now (below).

## Speed

Measured on a Ryzen 9 5900X (12 cores, 24 threads), the `.glb` in memory (disk excluded), best of 20 runs × 3 rounds, each process pinned (single thread: one core). The C baseline is cgltf 1.15 (`cgltf_parse` + `cgltf_load_buffers` from memory) followed by a straightforward, reasonably optimized single-threaded encoder writing the same format into a preallocated buffer (direct pointer reads of the accessors, F16C for halves, the same bounds, split and normals algorithms, instances from `cgltf_node_transform_world`), built with `clang-cl /O2 /arch:AVX2`. Times in ms; MB/s is the `.glb`'s size over the total.

**Lane on every core (24 threads) vs C on one:**

| File | MB | Lane parse | plan | encode | total | C parse | plan | encode | total | Lane ÷ C |
|---|---|---|---|---|---|---|---|---|---|---|
| plaza.glb | 30.8 | 0.036 | 0.019 | 0.462 | **0.536** (57 GB/s) | 0.064 | 0.000 | 6.716 | 6.784 | 12.7× faster |
| ship.glb | 19.4 | 0.047 | 0.024 | 0.229 | **0.308** | 0.087 | 0.000 | 4.053 | 4.145 | 13.4× |
| Siamese Cat.glb | 68.4 | 9.371 | 0.005 | 0.051 | **9.432** | 16.710 | 0.000 | 0.094 | 16.805 | 1.78× |
| Cat_Simple_anim_RM.glb | 5.2 | 6.290 | 0.003 | 0.045 | **6.341** | 11.310 | 0.000 | 0.087 | 11.403 | 1.80× |
| huge.glb | 175.6 | 0.106 | 0.139 | 13.417 | **13.674** (12.8 GB/s) | 0.221 | 0.000 | 38.535 | 38.778 | 2.84× |
| split.glb (90,000 vertices, split, no normals) | 3.4 | 0.005 | 1.783 | 0.334 | **2.125** | 0.005 | 1.353 | 1.004 | 2.398 | 1.13× |
| split_n.glb (the same with normals) | 4.5 | 0.004 | 1.745 | 0.293 | 2.099 | 0.005 | 0.609 | 0.885 | 1.501 | **0.71×** |

**Single-threaded, Lane vs C:**

| File | Lane parse | plan | encode | total | C parse | plan | encode | total | Lane ÷ C |
|---|---|---|---|---|---|---|---|---|---|
| plaza.glb | 0.032 | 0.018 | 3.366 | 3.419 | 0.072 | 0.000 | 6.974 | 7.061 | 2.07× faster |
| ship.glb | 0.044 | 0.022 | 2.060 | 2.127 | 0.091 | 0.000 | 4.102 | 4.203 | 1.98× |
| Siamese Cat.glb | 9.299 | 0.010 | 0.056 | 9.373 | 16.789 | 0.000 | 0.094 | 16.885 | 1.80× |
| Cat_Simple_anim_RM.glb | 6.483 | 0.004 | 0.044 | 6.533 | 12.079 | 0.000 | 0.089 | 12.176 | 1.86× |
| huge.glb | 0.107 | 0.112 | 23.913 | 24.142 | 0.229 | 0.001 | 39.669 | 39.931 | 1.65× |
| split.glb | 0.004 | 2.050 | 0.967 | 3.021 | 0.005 | 1.386 | 1.020 | 2.420 | **0.80×** |
| split_n.glb | 0.004 | 1.272 | 0.992 | 2.271 | 0.005 | 0.620 | 0.908 | 1.540 | **0.68×** |

- **Parse** (glb, JSON, glTF tables) is 1.8–2.2× cgltf's on JSON-heavy files (Siamese Cat's 3.6 MB of JSON: 9.3 vs 16.8 ms, 390 MB/s of JSON): SWAR scanning, one pass over each object's members, accessors read only when used. Lane's plan includes reading the accessors it uses, which cgltf does in its parse; parse + plan is still below cgltf's parse on every file.
- **Encode** is 1.7–2.1× C's on one core, and 3–15× on all of them (memory bound on huge.glb: 175 MB read and 88 MB written in 13.4 ms).
- **Where Lane is slower: splitting a primitive over 65536 vertices.** The split is a sequential greedy loop in scalar code, and the native backend's scalar loops run at about half the speed of clang's (see below): 1.2 ms against C's 0.62 ms for split_n.glb. Computed normals (the corners' sums are scalar too) cost 0.85 against 0.74 ms. On all cores the two run at once as tasks, so split.glb (both) is faster than C end to end, but split_n.glb (a split alone) is not. Encoding the split pieces (gathers through the remap) is at parity with C on one core.
- **The hash** (for the cache) is not in these numbers: 0.2–0.5 ms on all cores for these files, 4–6 ms on one core for huge.glb.

### Textures

The Siamese Cat (68.4 MB `.glb`, `C:\Users\joeyl\Documents\Models\Cat\Siamese Cat`): three 4096² maps the material uses, a base color PNG (RGBA, 18.1 MB), a normal map PNG (RGB, 26.5 MB) and a metallic-roughness PNG (RGB, 10.5 MB); its fourth image, a 4096² baseline 4:2:0 JPEG, is the emissive map, which was excluded from this historical benchmark. 67.1 Mpixels with their mips (268 MB as RGBA8) become 67.1 MB of BC7 / BC5. `assetc --repeat 9`, medians, the `.glb` in memory; the machine was shared with other work, so times vary by ±20%.

| Stage | Lane, 24 threads | Lane, 1 thread | C, 1 thread |
|---|---|---|---|
| decode (3 PNGs) | **380 ms** (the three at once: the largest PNG's time) | 952 ms | 834 ms (stb_image 2.30: 338 + 291 + 205) |
| mips | 27 ms | 242 ms | |
| BC7 (base color) + BC5 (2 maps) | **249 ms** (269 Mpixels/s) | 3.7 s (18 Mpixels/s) | no C BC7 encoder on this machine; stb_dxt's BC5: 163 ms per 4096² level 0 |
| conversion in all | **680 ms** | 4.9 s | |

Each image alone, one thread, medians of 7–9 (Lane `image.decode`, against stb_image's `stbi_load_from_memory` built with `clang-cl /O2 /arch:AVX2`):

| Image | Lane | stb_image | |
|---|---|---|---|
| normal map, PNG RGB 4096², 26.5 MB (85% Paeth rows) | 434 ms (inflate ≈ 215 ms, 233 MB/s out) | 338 ms | 0.78× |
| base color, PNG RGBA 4096², 18.1 MB | 308 ms (inflate ≈ 170 ms) | 291 ms | 0.94× |
| emissive, JPEG 4:2:0 4096², 0.29 MB (mostly flat) | 62 ms (on every core after the Huffman decoding) | 38 ms | 0.61× |

- **Decoding is at about stb_image's speed per image, and images decode at once**, so a model's decode costs its largest image. The unfilter wavefront took the 8-bit RGB/RGBA unfilter from 7–21 ns a pixel (a scalar loop) to ≈ 7 ns with the bytes gathered from the scanline (RGB) and ≈ 5.5 ns (RGBA); a scalar `fn` loop here runs at about half of clang's speed (codegen notes, item 8). The JPEG's time is mostly memory: 140 MB of coefficients, planes and pixels touched for the first time.
- **Compression is the main cost on one core, and scales**: 15× on 24 threads (BC7 mode search per lane, no shared state). BC5 runs at ≈ 510 Mpixels/s on every core (stb_dxt: 103 on one).
- `textures.glb` (4 maps of 64 × 48: a PNG and a JPEG base color, a normal map, a metallic-roughness map) converts in 3.8 ms; the BC dispatch is most of it.

**Quality** (PSNR of the decoded blocks against the source, `bc/tests.lane` and measurements):

| Image | Format | PSNR |
|---|---|---|
| Siamese Cat base color (RGBA) | BC7, mode 6 only / with mode 1 | 52.5 / 52.6 dB |
| `tex_color` (smooth color, hard edges, alpha) | BC7, mode 6 only / with mode 1 | 41.1 / 42.1 dB |
| `tex_normal` as BC7 (for comparison) | BC7, mode 6 only / with mode 1 | 38.3 / 41.1 dB |
| Siamese Cat normal map | BC5 | 42.7 dB |
| `tex_normal` | BC5 | 44.7 dB |
| `tex_color`, G and B | BC5 | 48.3 dB |

**Loading** (`samples/model`, files in the OS's cache, 24 threads):

| File | Converted (first time) | From the cache | `.lasset` alone | `add_asset` + `add_instances` (to the GPU) |
|---|---|---|---|---|
| plaza.glb | 17.7 ms (read 9.0, hash 1.2, convert 3.2) | ≈12–16 ms (read both files ≈11, hash 1.2) | 4.0 ms | 1.2–1.8 ms |
| ship.glb | 12.9 ms | ≈9–10 ms | 2.4–3.9 ms | 1.3–2.0 ms |
| Siamese Cat.glb | 35.8 ms without textures; ≈0.7–1.0 s with its three 4096² maps (decode, mips, BC7 / BC5) | ≈55–80 ms (reading the 68 MB `.glb` to hash it, and the 67 MB cache) | 0.22 ms | 0.25 ms; 16–20 ms with its textures (67 MB through staging, 39 levels) |
| huge.glb | 143 ms | ≈80 ms | 43 ms | 12 ms |

Reading dominates: `fs.read_file` into a fresh arena runs at 2–3 GB/s here (page faults as the arena commits). A cached load still reads the whole `.glb` to hash it; a game that ships `.lasset` files loads them directly (`asset.load`). Reading sections straight into the renderer's staging memory would skip the arena copy (std.fs has no partial reads yet).

## Codegen notes (Lane's native backend)

What the converter works around today, found by profiling (`bench/tools/sample.c` and llvm-symbolizer on the PDB). Each has a minimal snippet, what it lowers to, what it should lower to, and its measured cost here.

1. **Masked contiguous `u16` stores are scalarized.** `foreach (k in 0..n) { o[k] = trunc(u16, src[k]); }` (o: `[]u16`) stores each lane separately, from the stack, even for full gangs:
   ```
   vmovdqu %ymm9, 0x100(%rsp)        ; the mask, spilled
   cmpl $0x0, 0x100(%rsp) ; je  ...   ; per lane:
   movl 0xc0(%rsp), %eax ; imulq $2 ; addq %r15, %rax ; movl 0x2c0(%rsp), %ecx ; movw %cx, (%rax)
   ... × 8
   ```
   Should be, when every lane is on (the common case), `vpackusdw` + `vpermq` + one 16-byte `vmovdqu`; for a partial gang, a blend with the destination or the scalar path. Cost: the u32 → u16 index loop took 29% of the samples of huge.glb's single-threaded conversion (≈23 of its 62 ms). Worked around by writing index pairs as `u32`.
2. **Varying struct loads and stores (`f32x2`, `f32x3`, `u32x2`) of contiguous elements** go through 128-bit halves and the stack: `uv = us[k]` (us: `[]const f32x2`) is eight `vmovsd`, four `vunpcklps/vunpckhps`, `vmovlhps/vmovhlps`, two 16-byte stores to the stack and a 32-byte reload (a store-forwarding stall). Should be two `vmovups`, `vshufps $0x88/$0xdd`, `vpermpd $0xd8` (f32x3: three loads and a fixed blend/permute sequence). Worked around with contiguous `f32`/`u32` vector loads and `shuffle`.
3. **`lane_id` is rebuilt through memory at every use as a value**: `movabsq $0x100000000, %rax; movq %rax, 0xc0(%rsp)` × 4, then `vmovdqu 0xc0(%rsp), %ymm11` (four 8-byte stores read back as one 32-byte load: a store-forwarding stall), inside the loop. Should be one `vmovdqa` of a constant (or `vpmovzxbd` of a byte constant), hoisted. Worked around by `let lid: varying u32 = lane_id;` once per kernel, using `lane_id` only in indices (where lane 0's value is all a contiguous access needs).
4. **Varying `u32` division by a power-of-two constant** (`i / lane_count`) is not a shift: that line alone was 12.8% of plaza.glb's samples. Worked around with compares.
5. **`u32(f)` / `i32(f)` on varying f32 go through f64**: `vcvtps2pd`, `vroundpd`, `vmaxpd`/`vminpd` clamps, `vsubpd`, `vcvttpd2dq`, `vinserti128`, about 14 instructions per 8 lanes. Should be `vcvttps2dq` with a compare/blend for the saturating range and NaN (or nothing more when the value is known in range after a `clamp`). Worked around with `bitcast(u32, x + 1.5 · 2²³)`. Measured on plaza.glb's single-threaded encode: struct loads and stores (2) 6.6 ms; with word loads, shuffles, the hoisted `lane_id` and no division (2–4) 4.7 ms; with the rounding and item 9 3.4 ms.
6. **Every `gather` re-derives its bounds check and index-width dispatch**: `len − 1` broadcast, sign-flip `vpxor`, `vpcmpgtd`, `vpand` with the mask, `vmovmskps`, branch; then a second `vmovmskps` of the indices' sign bits to choose `vpgatherdd` or two `vpgatherqd`; the mask reloaded from the stack. About 20 instructions per gather, none hoisted out of the loop though the slice is loop-invariant. Should be: the length broadcast hoisted, and the signed/unsigned split skipped when the slice is shorter than 2³¹ elements (known per slice, once). This is most of why the remapped (split) encode is only at parity with C.
7. **Calls between modules are never inlined** (`native_inline.c` inlines within a unit): `data.encode_position`, `encode_normal` and `encode_half2`, called per vertex from `eng.asset`'s kernel, stayed calls (15% of samples were inside them, plus the calls' argument blocks). Worked around by local copies of the encoders, held to `eng.render.data`'s bit for bit by a test.
8. **Scalar `fn` loops keep slices and locals in stack slots.** In the split loop every `tag[a]` reloads the slice's base and length from the stack (`movq 0x5b0(%rsp), %r10`), element addresses are computed and spilled for the later store (`movq %r10, 0x648(%rsp)`), and `u32(u1(a != b))` becomes `setne; movzbl; negq; mov 0; subq; movl`. The same loop in C (clang) runs in half the time: 1.2 vs 0.62 ms for split_n.glb. This is the one stage still slower than C.
9. **`if (uniform && varying) { gather(...) }`** spent 7% of samples in the gather's check sequence with the uniform side false; nesting `if (uniform) { if (varying) { ... } }` removed it.
10. Language/library: matrix column indexing `m[c]` (spec §3.2) is not implemented (L0200 "f32x4x4 cannot be indexed"; worked around with `m * f32x4(1, 0, 0, 0)`); `cpu.dispatch` gives a dispatch one helper thread per 1024 lanes, so a kernel whose items are big blocks gets too few threads (worked around with one workgroup per block, and `group(1024)` for the task kernel).

Found while adding textures (reported, with minimal snippets, to the compiler's session; 11 to 15 are fixed by Lane adb076c, and their workarounds are gone):

11. ~~**A local array in a kernel loses its lane masks**~~ (fixed in Lane b3bb1b2): in a kernel whose `if` body had a local array, masked-off lanes still stored (`if (i < n) { var t: [4]u32 = ...; out[i] = ... }` wrote past `n`), `select(global_id.x < n, global_id.x, n - 1)` returned the unselected value, and a local copy of a constant array broke a later masked store the same way. The workarounds are gone; the converter's output is byte-identical with the fix and without the workarounds.
12. ~~**A uniform 64-bit value flowing into a varying loop value** was refused~~ (L0701), e.g. `var idx: u64 = 0; for (...) { idx |= u64(k) << ... }` in an `spmd fn` (fixed in Lane adb076c).
13. ~~**A large struct local loses a field across calls**~~ (fixed in Lane 898055d: values not kept across a call that starts a block): `load_or_convert_to` returned an `Asset` whose `header.bounds.x` was pointer-like garbage. The re-open workaround is gone.
14. ~~**Zeroing a struct with a large array field**~~ (`[2048]u32` in `render.Renderer`): L0900 "cannot lower a zero value of this type yet" (fixed in Lane adb076c).
15. ~~**Gathers in an `spmd fn` called from `fn` code**, outside a `foreach`~~: "a uniform mask on a vector access" (L0701; fixed in Lane adb076c).
16. ~~`bitcast(u8x4, u32)` was not supported natively~~ (fixed in Lane adb076c). Still so: vector `&&` is refused in `fn` code (`select(a <= min(b, c), ...)` instead), and module constants cannot be sliced (`gather(TABLE[..], i)`, L0214), so the converter's kernels take their tables (sRGB, BC7 partitions) as slice parameters, which also spares every workgroup a copy.


## Tests and tools

```
lane test eng/asset                       # from the repository's root
lane-out\assetc\assetc.exe in.glb [out.lasset] [--repeat N] [--threads N] [--verify]
python tools/assetc/make_test_glbs.py <dir> [--huge N]
lane-out\model\model.exe [file.glb | file.lasset] [--cache path] [--validation] [--frames N]
```

The tests cover JSON (escapes, skipping, malformed text, depth), fast float parsing against the general parser, the f16 and 21-bit position round trips with their error bounds (in `eng/render/data`), the converter's encoders against `eng.render.data`'s bit for bit, `cases.glb` decoded triangle by triangle (u8, u16 and u32 indices, an interleaved strided buffer, normalized u8 and u16 UVs, tiling UVs, missing normals, a non-indexed primitive, a hierarchy with rotation, non-uniform scale and a matrix, a node outside the scene, a primitive without a material), a primitive over 65536 vertices split and decoded, truncated and corrupted files, and the hash. `samples/model/data/cases.glb` comes from `make_test_glbs.py`; the larger synthetic files (`split.glb`, `huge.glb`) are made on demand and not kept in git. `assetc --verify` checks any `.glb` the same way.

The texture tests (`lane test eng/asset`, which runs `image` and `bc` too): zlib streams of every block kind against their raw bytes (`make_test_images.py`, Python's zlib), with every truncation and flipped bytes; PNGs of every color type, depth 1–16, `tRNS`, Adam7 and every filter against their reference pixels; baseline JPEGs (4:4:4, 4:2:2, 4:2:0, restart intervals, separate scans, gray; encoded by `make_test_images.py`'s own encoder) against their source within PSNR bounds, progressive refused, every truncation and flipped bytes; BC7 and BC5 round trips within PSNR bounds, flat blocks, partial blocks, a mode 6 block decoded by hand; mip sizes and the three filters; `textures.glb` converted (formats, mip chains, materials' maps and sampler modes, level 0 of each map against its source image); a corrupt textures section or material map (every 16-byte truncation of the section, every byte of the records and materials flipped).
