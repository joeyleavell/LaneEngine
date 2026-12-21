# eng.quality

Keeps a `render.Quality` (see [eng.render](../render/README.md#quality)) in a JSON file: a preset
and what differs from it, so a preset tuned later reaches the users who picked it.

```
let (q, _) = quality.load(path);   // High when there is no file
render.set_quality(r, q);
quality.save(q, path);             // from the options menu
```

The editor's file is `%APPDATA%\LaneEngine\quality.json` (`user_file`). Tools never use it.
