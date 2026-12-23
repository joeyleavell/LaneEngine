# tools/truth

Fixed views for measuring the real-time frame against the path traced one
([eng.render.compare](../../eng/render/compare/README.md)). Each file is a list of editor commands and
adds a row per view and part of the light to `lane-out/truth.md` (delete it first for a new table).
The scenes are measured as they ship, and Sponza's and Breach's ship without bounce light and reflections.
The `_gi` files measure the same views with voxel bounce light and screen reflections turned on (the
scene's file stays as it is). From the engine root, on a GPU with ray queries:

```powershell
lane build --target editor
.\lane-out\editor\editor.exe samples\lightlab\LightLab.lproject --commands tools\truth\lightlab.jsonl --exit-after-commands --no-remote
.\lane-out\editor\editor.exe samples\sponza\Sponza.lproject --commands tools\truth\sponza.jsonl --exit-after-commands --no-remote
.\lane-out\editor\editor.exe samples\games\breach\Breach.lproject --commands tools\truth\breach.jsonl --exit-after-commands --no-remote
```

And the same with `lightlab_gi.jsonl`, `sponza_gi.jsonl` and `breach_gi.jsonl`. `lightlab_rays.jsonl` has ray-traced
reflections instead of the screen's, `sponza_day.jsonl` a sun and a sky. The first results: [results.md](results.md). Add `--quality low|medium|ultra` to measure another preset, and a `screenshot` command after a
comparison to keep its picture.
