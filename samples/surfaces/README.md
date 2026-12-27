# Surfaces

What the engine's own material, Standard Surface, can do: a row of five balls for each of its settings, from little to much.
(Materials with shaders of their own are in [samples/materials](../materials/README.md).)

```powershell
.\lane-out\editor\editor.exe samples\surfaces\Surfaces.lproject
```

Select a row in the scene tree and press F to go to it.

| Left, from the front | Right, from the front |
|---|---|
| Roughness | Fuzz |
| Roughness of a metal | Fuzz roughness |
| Metalness | Coat (varnish over a matte red) |
| Five metals | Roughness of the coat (over a blue metal) |
| Specular (how much a black reflects) | Scatter (light under skin) |
| Index of refraction | Transmission |
| Diffuse roughness | Frost |
| Normal scale | Glass balls, index of refraction |
| Anisotropy (brushed steel: how far highlights stretch) | Glass balls, how deep their color is |
| Anisotropy, which way they stretch | Emission |
| Decals: dirt, a crack, a sign, a puddle, gold leaf | How opaque a decal is |
| Detail maps: grit over bricks, more and more | How finely it is tiled |
| Triplanar bricks, sharper to softer between sides | One rock texture: by a shape's UVs, then triplanar on four shapes |
| Depth: one cobble texture, flat to deep (and the strip of floor in front) | |
| | Layers: more and more moss on rock, by the project's own shader ([Layered](src/shaders/Layered.lane)) |
| | Painted: the same moss on five rocks, only where their vertex colors are red |
| | Scatter color: none, skin, wax, jade, marble |

Double-click a ball's material in Content and drag its values to see what else they do.

`make.py` writes the materials, labels and scene. A new feature of the material is a line in its lists `LEFT` or `RIGHT`
and, if it is a new value in the file, one in `lmat`. Changes saved from the editor are lost when it runs again.
