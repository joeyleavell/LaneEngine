# eng.project

A game's project: the `.lproject` file at its root, which names where the
assets live, where conversions are cached, which scene starts the game, and
the editor's settings. The module reads, validates, writes and creates
projects, turns paths between project-relative and absolute, and keeps the
editor's list of recent projects.

```text
lane test eng/project
```

## The file

```json
{
  "version": 1,
  "name": "Sample",
  "roots": ["assets", "scenes"],
  "cache": ".cache",
  "startup_scene": "scenes/main.lscene",
  "editor": {
    "layout": ".cache/editor_layout.txt"
  }
}
```

| Member | Meaning | Default |
|---|---|---|
| `version` | the format, 1 | required |
| `name` | the project's name (also its file name in New Project) | the file's stem |
| `roots` | asset folders the asset database indexes and watches, at most 8 | `["assets"]` |
| `cache` | conversions (`.lasset`), thumbnails and the asset index | `".cache"` |
| `startup_scene` | the scene the editor (and a game) opens first | none |
| `editor` | free-form settings, at most 32: each kept as its raw JSON value and written back as it was | `{}` |

Every path is relative to the folder the `.lproject` is in, with forward
slashes, or absolute. Members left out take the defaults; unknown members are
skipped. `editor.layout` names the dock layout file; without it the layout
goes to `<cache>/editor_layout.txt`.

**The cache is per project**, in the project's own folder (`.cache/` by
default, ignored by git): the converted assets, the thumbnails and the asset
index belong to one project's sources, and a project moved or copied
elsewhere takes its cache along or rebuilds it. The repository's
`.gitignore` ignores `.cache/` everywhere.

**Validation.** `open` refuses, with a message and nothing opened, a file
that is: missing or unreadable, larger than 64 KB, not JSON, of another
version, with a member of the wrong type (a number for `name`, a string for
`roots`, a non-object `editor`), a path or name too long (519 bytes, 63 for
the name), too many roots or settings, or a setting key too long. A refused
read leaves the `Project` at its defaults. `save` writes `<file>.partial` and
then replaces the file, so a failed write never leaves half a project.

## API

- `open(arena, path) -> (*Project, ok, message)`, `save(p) -> bool`,
  `create(arena, dir, name) -> (*Project, ok, message)`.
- `read_text(p, bytes)` / `write_text(builder, p)`: the same without files.
- `absolute(p, rel, out)`, `relative(p, path, out)`: a path against the
  project's folder. `relative` gives forward slashes inside the project and
  keeps a path outside it absolute.
- `root_path(p, k, out)`, `cache_path`, `startup_path`, `layout_path`:
  absolute paths of the members.
- `setting(p, key)` (raw JSON), `setting_text`, `setting_bool`,
  `set_setting_raw` (refuses anything but one JSON value), `set_setting_text`,
  `set_setting_bool`.
- Paths (`paths.lane`): `is_absolute`, `same_path` (case and separator
  blind), `normalize(p, sep, out)` (folds `.` and `..`, keeps a drive or UNC
  root and leading `..` of a relative path), `absolute_in(dir, rel, out)`,
  `relative_in(dir, path, out)`, `parent_of`, `file_name`, `stem_of`,
  `has_extension`, `is_inside`.
- Files (`win32.lane`): `full_path`, `exists`, `is_folder`, `make_folders`,
  `replace_file`.
- Recent projects (`recent.lane`): `load_recent`, `add_recent` (newest first,
  no doubles, at most 8), `remove_recent`, `save_recent`, `recent_file(out)`:
  `%APPDATA%\LaneEngine\recent.json`, `{ "version": 1, "recent": [paths] }`.
  A bad file reads as an empty list.
- Scenes (`scenes.lane`): `relativize_scene(p, world)` rewrites a scene's file
  references (models and `.lmat` materials) relative to the project, so the
  next save writes them so; `asset_file(p, world, id, out)` gives an asset's
  absolute path. Absolute references in older scenes still load.

## New Project

`create(arena, dir, name)` makes `dir` when it is missing and lays out:

```text
<name>.lproject          roots ["assets"], cache ".cache", startup scenes/main.lscene,
                         editor.layout ".cache/editor_layout.txt"
assets/models/
assets/textures/
assets/materials/
assets/audio/
scenes/main.lscene       the starter scene: a floor, a cube, a sphere and a sun
```

It refuses an invalid name and a folder that already has that project; files
already there are left alone.

## The sample project

`samples/project/Sample.lproject` is the editor's default project: three
scenes (`main`, with a sun, `gallery`, and `effects`, with a fountain, a campfire and smoke), two models (`cases.glb`,
`textures.glb`), a bricks texture set, three `.lmat` materials (bricks with
textures, gold, clay) and a chime. `samples/project/make_project.py`
regenerates it.
