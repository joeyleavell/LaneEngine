# Handing out games

`publish.py` packages a game and adds it to a store as a new version; [the launcher](../launcher/main.lane) shows the store's games to install, update and play. For now a store is a folder, on this PC or a network share; the launcher does not download from the internet yet.

```powershell
lane build --target player
lane build --target launcher
python tools/store/publish.py samples/games/breach/Breach.lproject --to D:/LaneStore --about "Co-op against the drones" --notes "First version"
lane-out\launcher\launcher.exe --store D:\LaneStore
```

- **Versions** count up by themselves. `--to D:/LaneStore --list` shows them; `--latest breach 2` hands out version 2 again, and players get it as an update.
- **The launcher's store** is `--store FOLDER`, else the line in a `store.txt` beside `launcher.exe`. Games go into `%LOCALAPPDATA%\LaneGames`, or `--games FOLDER`. `--install breach` installs one without a window.

## The store

| File | Holds |
|---|---|
| `store.json` | The games, their versions and which is the latest. Written last, so a version is listed once all of it is there |
| `games/<id>/<version>.json` | The version's program and files: path, size, SHA-256 |
| `files/<ab>/<sha256>` | The files' contents, by their hash: what two versions share is there once, and players fetch only what changed |

## Installing

All that is new is copied to `.download` beside the games and checked against its hash; only then is the game changed. A game folder also holds what the game writes there itself, so only files that an earlier version brought are deleted. `.installed.json` in the game's folder says what is there; an install that was cut short leaves none, and the next one looks at every file. A list that names a file outside the game's folder is refused.

Nothing is signed: whoever can write to the store decides what its players run.
