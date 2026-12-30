"""Packages a game and adds it to a store as a new version. README.md has the store's layout.

    python tools/store/publish.py samples/games/breach/Breach.lproject --to D:/LaneStore --notes "Louder drones"
    python tools/store/publish.py --to D:/LaneStore --latest breach 2      # hand out version 2 again
    python tools/store/publish.py --to D:/LaneStore --list
On the internet (add --upload to any of the above too):
    python tools/store/publish.py --setup                                 # once
    python tools/store/publish.py --to D:/LaneStore --upload
    python tools/store/publish.py --invite ann                            # or --uninvite ann
    python tools/store/publish.py --launcher LaneGames.zip                # what friends unpack and start
"""
import argparse, datetime, hashlib, json, os, re, subprocess, sys, tempfile, zipfile
from pathlib import Path

import cloud

ENGINE = Path(__file__).resolve().parents[2]


def read_json(path, fallback):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else fallback


def put(path, data):
    """Whole or not at all: whoever reads the store meanwhile sees the old file or the new one."""
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    part.write_bytes(data)
    os.replace(part, path)


def put_json(path, value):
    put(path, (json.dumps(value, indent=1, ensure_ascii=False) + "\n").encode("utf-8"))


def find_exe(package):
    exes = sorted(p.name for p in package.glob("*.exe"))
    if len(exes) != 1:
        sys.exit(f"The package has {len(exes)} programs, not one: {', '.join(exes)}")
    return exes[0]


def publish(store, project, player, notes, about):
    name = json.loads(project.read_text(encoding="utf-8-sig")).get("name") or project.stem
    game = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    if not game:
        sys.exit(f"{project}: its name has no letters or digits to call the game by")

    with tempfile.TemporaryDirectory(prefix="lane-publish-") as t:
        package = Path(t) / "package"
        if subprocess.run([str(player), str(project), "--package", str(package)]).returncode != 0:
            sys.exit("Not published: packaging failed")
        exe = find_exe(package)
        files, added = [], 0
        for p in sorted(package.rglob("*")):
            if not p.is_file():
                continue
            data = p.read_bytes()
            sha = hashlib.sha256(data).hexdigest()
            kept = store / "files" / sha[:2] / sha
            if not kept.exists():
                put(kept, data)
                added += len(data)
            files.append({"path": p.relative_to(package).as_posix(), "size": len(data), "sha256": sha})

    catalogue = read_json(store / "store.json", {"store": 1, "games": []})
    entry = next((g for g in catalogue["games"] if g["id"] == game), None)
    if entry is None:
        entry = {"id": game, "name": name, "about": "", "latest": 0, "versions": []}
        catalogue["games"].append(entry)
    version = max((v["version"] for v in entry["versions"]), default=0) + 1
    size = sum(f["size"] for f in files)
    put_json(store / "games" / game / f"{version}.json",
             {"id": game, "name": name, "version": version, "exe": exe, "bytes": size, "files": files})
    entry["name"], entry["latest"] = name, version
    if about is not None:
        entry["about"] = about
    entry["versions"].append({"version": version, "date": datetime.date.today().isoformat(),
                              "bytes": size, "notes": notes})
    put_json(store / "store.json", catalogue)   # last: a version is listed once all of it is there
    print(f"Published {name} version {version}: {len(files)} files, {size / 1e6:.1f} MB, "
          f"of which {added / 1e6:.1f} MB new to the store")


def zip_launcher(out):
    exe = ENGINE / "lane-out/launcher/launcher.exe"
    if not exe.exists():
        sys.exit("Build the launcher first: lane build --target launcher")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(exe, "Lane Games/Lane Games.exe")
        z.writestr("Lane Games/store.txt", cloud.load()["url"] + "\n")
    print(f"Wrote {out}: send it with an invite code")


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("project", nargs="?", type=Path, help="the game's .lproject")
    a.add_argument("--to", type=Path, help="the store's folder")
    a.add_argument("--notes", default="", help="what is new, for the players")
    a.add_argument("--about", help="one line about the game; kept from version to version")
    a.add_argument("--player", type=Path, default=ENGINE / "lane-out/player/player.exe")
    a.add_argument("--latest", nargs=2, metavar=("GAME", "VERSION"), help="hand out an earlier version again")
    a.add_argument("--list", action="store_true")
    a.add_argument("--upload", action="store_true", help="put the store on the internet, what is new of it")
    a.add_argument("--setup", action="store_true", help="where on the internet: asks for the bucket and its key")
    a.add_argument("--invite", metavar="NAME", help="make (or show) someone's invite code")
    a.add_argument("--uninvite", metavar="NAME")
    a.add_argument("--launcher", metavar="ZIP", type=Path, help="write a zip with the launcher for friends")
    o = a.parse_args()
    if o.setup or o.invite or o.uninvite or o.launcher:
        if o.setup:
            cloud.setup()
        if o.invite:
            cloud.invite(o.invite)
        if o.uninvite:
            cloud.uninvite(o.uninvite)
        if o.launcher:
            zip_launcher(o.launcher)
        return
    if o.to is None:
        a.error("name the store's folder: --to FOLDER")
    store = o.to.resolve()
    if o.latest or o.list:
        catalogue = read_json(store / "store.json", None)
        if catalogue is None:
            sys.exit(f"No store in {store}")
        if o.latest:
            game, version = o.latest[0], int(o.latest[1])
            entry = next((g for g in catalogue["games"] if g["id"] == game), None)
            if entry is None or all(v["version"] != version for v in entry["versions"]):
                sys.exit(f"The store has no {game} version {version}")
            entry["latest"] = version
            put_json(store / "store.json", catalogue)
        for g in catalogue["games"]:
            print(f"{g['id']}: {g['name']}, latest {g['latest']}")
            for v in g["versions"]:
                print(f"  {v['version']}  {v['date']}  {v['bytes'] / 1e6:.1f} MB  {v['notes']}")
    elif o.project is not None:
        publish(store, o.project.resolve(), o.player.resolve(), o.notes, o.about)
    elif not o.upload:
        a.error("name the game's .lproject")
    if o.upload:
        cloud.upload(store)


main()
