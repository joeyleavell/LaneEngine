# Handing out games

`publish.py` packages a game and adds it to a store as a new version; [the launcher](../launcher/main.lane) shows the store's games to install, update and play. A store is a folder; `--upload` copies it to the internet, where the launcher needs an [invite code](#on-the-internet) to read it.

```powershell
lane build --target player
lane build --target launcher
python tools/store/publish.py samples/games/breach/Breach.lproject --to D:/LaneStore --about "Co-op against the drones" --notes "First version"
lane-out\launcher\launcher.exe --store D:\LaneStore
```

- **Versions** count up by themselves. `--to D:/LaneStore --list` shows them; `--latest breach 2` hands out version 2 again, and players get it as an update.
- **The cover** is `--cover PICTURE`, else `cover.png` or `cover.jpg` beside the project, else the one the game has, else a picture taken of the game as it starts (a window opens behind the others). `--art breach PICTURE` changes it without a new version. Covers need Pillow.
- **The launcher's store** is `--store` with a folder or an https address, else the line in a `store.txt` beside `launcher.exe`. Games go into `%LOCALAPPDATA%\LaneGames`, or `--games FOLDER`. `--install breach` installs one without a window.

## On the internet

The files are in a private Cloudflare R2 bucket. A small [Worker](worker/worker.js) in front of it hands them only to requests with an invite code.

**Once:**

1. In Cloudflare's dashboard open **R2** and go through its checkout (10 GB are free, and downloads always are).
2. In `tools/store/worker`: `npx wrangler login`, then `npx wrangler r2 bucket create lane-games`, then `npx wrangler deploy`. The last prints the Worker's address.
3. In the dashboard, R2 > Overview > API Tokens > **Manage**: create a token with **Object Read & Write** for the bucket `lane-games` only. It shows an Access Key ID and a Secret Access Key, once.
4. `python tools/store/publish.py --setup` asks for these, the account ID and the address, and tries them.

**Then:**

```powershell
python tools/store/publish.py --to D:/LaneStore --upload       # what the bucket lacks; or add --upload when publishing
python tools/store/publish.py --launcher LaneGames.zip         # the launcher, knowing the address
python tools/store/publish.py --invite ann                     # a code for Ann; --uninvite ann takes it back within a minute
```

Send a friend the zip and their code. The launcher asks for the code once. Give everyone their own, so that one can be taken back.

- **`~/.lane-store.json`** holds the bucket's key and the codes. Give it to nobody; the bucket has only the codes' hashes.
- **Keep the store's folder.** One begun anew would count its versions from 1 again; `--upload` refuses it.
- **Nothing is deleted** from the bucket, so old versions go on taking room.
- **Offline** the launcher shows the list it fetched last, and installed games still play.
- **Files come one at a time**, so a game of thousands of small ones takes longer than its size suggests.

## The store

| File | Holds |
|---|---|
| `store.json` | The games, their versions and which is the latest. Written last, so a version is listed once all of it is there |
| `games/<id>/<version>.json` | The version's program and files: path, size, SHA-256 |
| `files/<ab>/<sha256>` | The files' contents, by their hash: what two versions share is there once, and players fetch only what changed |

## Installing

All that is new is fetched to `.download` beside the games and checked against its hash; only then is the game changed. A game folder also holds what the game writes there itself, so only files that an earlier version brought are deleted. `.installed.json` in the game's folder says what is there; an install that was cut short leaves none, and the next one looks at every file. A list that names a file outside the game's folder is refused.

A download that breaks off is tried again, and the next install goes on with the files that had arrived.

Nothing is signed: whoever can write to the store or its bucket decides what its players run.
