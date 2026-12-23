# tools/truth

Fixed views for measuring the real-time frame against the path traced one
([eng.render.compare](../../eng/render/compare/README.md)). Each file is a list of editor commands and
adds a row per view and part of the light to `lane-out/truth.md` (delete it first for a new table).
From the engine root, on a GPU with ray queries:

```powershell
lane build --target editor
.\lane-out\editor\editor.exe samples\lightlab\LightLab.lproject --commands tools\truth\lightlab.jsonl --exit-after-commands --no-remote
.\lane-out\editor\editor.exe samples\sponza\Sponza.lproject --commands tools\truth\sponza.jsonl --exit-after-commands --no-remote
.\lane-out\editor\editor.exe samples\games\breach\Breach.lproject --commands tools\truth\breach.jsonl --exit-after-commands --no-remote
```

Add `--quality low|medium|ultra` to measure another preset, and a `screenshot` command after a
comparison to keep its picture.
