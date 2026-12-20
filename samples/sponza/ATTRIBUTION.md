# Sponza: credits and licence

`fetch_sponza.py` downloads the Sponza model from the Khronos glTF Sample Assets
repository: <https://github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models/Sponza>
(`Models/Sponza/glTF`: `Sponza.gltf`, `Sponza.bin` and its 69 textures). The files
are not part of this repository: they are fetched into `assets/sponza/` and packed into
`assets/models/Sponza.glb`, both git-ignored.

## Licence

As stated in the model's `LICENSE.md` in that repository:

- The model's files (geometry, textures, the glTF): © 2016 Crytek, under the
  [Cryengine Limited License Agreement](https://github.com/KhronosGroup/glTF-Sample-Assets/blob/main/LICENSES/LicenseRef-CRYENGINE-Agreement.txt).
  Crytek confirmed the model's availability on 2023-03-08
  (<https://www.cryengine.com/marketplace/product/crytek/sponza-sample-scene>).
- The repository's metadata and documentation for the model: Creative Commons
  Attribution 4.0 International (CC-BY-4.0).

Read the agreement before redistributing the model or anything made from it.

## Credits

- The Atrium Sponza Palace, Dubrovnik: original model by Marko Dabrovic (2002); the
  improved model by Frank Meinl at Crytek (2010).
- Fixes to Crytek's OBJ export by Morgan McGuire (2011).
- PBR textures by Alexandre Pestana (<http://www.alexandre-pestana.com/pbr-textures-sponza/>).
- glTF conversion in Khronos' glTF Sample Assets (tangents with MikkTSpace, metallic and
  roughness packed as glTF's G and B, the mesh optimized).

The lights, the night and the camera path in `scenes/night.lscene` and `main.lane` are
this repository's.
