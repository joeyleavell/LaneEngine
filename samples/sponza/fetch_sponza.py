"""Downloads Sponza (Khronos glTF-Sample-Assets; licence and credits: ATTRIBUTION.md)
and packs it into the one-file .glb the engine reads.

  python samples/sponza/fetch_sponza.py

  assets/sponza/          Sponza.gltf, Sponza.bin and its textures, as published
                          (git-ignored; files already there are not downloaded again)
  assets/models/Sponza.glb   the same model in one file: the JSON, and one BIN chunk
                          holding the buffer and every image (git-ignored)

eng.asset reads .glb only (one BIN chunk, images in buffer views), so the
images are appended to the buffer and each image's "uri" becomes a
"bufferView" with its "mimeType". Nothing else in the model changes.
"""
import json, os, struct, sys, urllib.request

BASE = "https://raw.githubusercontent.com/KhronosGroup/glTF-Sample-Assets/main/Models/Sponza/glTF/"
here = os.path.dirname(os.path.abspath(__file__))
raw_dir = os.path.join(here, "assets", "sponza")
glb_path = os.path.join(here, "assets", "models", "Sponza.glb")


def fetch(name):
    """The file `name` of the model's folder, downloaded unless it is already here."""
    path = os.path.join(raw_dir, *name.split("/"))
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return path
    os.makedirs(os.path.dirname(path), exist_ok=True)
    url = BASE + urllib.request.quote(name)
    print("fetching", name)
    with urllib.request.urlopen(url, timeout=60) as r:
        data = r.read()
    with open(path + ".partial", "wb") as f:
        f.write(data)
    os.replace(path + ".partial", path)
    return path


def read(path):
    with open(path, "rb") as f:
        return f.read()


def pad4(b, fill=b"\x00"):
    return b + fill * ((4 - len(b) % 4) % 4)


def main():
    gltf = json.loads(read(fetch("Sponza.gltf")))
    if len(gltf.get("buffers", [])) != 1:
        sys.exit("expected one buffer in Sponza.gltf")
    bin_data = bytearray(read(fetch(gltf["buffers"][0]["uri"])))
    for image in gltf.get("images", []):
        uri = urllib.request.unquote(image["uri"])
        data = read(fetch(uri))
        while len(bin_data) % 4:
            bin_data.append(0)
        gltf.setdefault("bufferViews", []).append(
            {"buffer": 0, "byteOffset": len(bin_data), "byteLength": len(data)})
        bin_data += data
        image["bufferView"] = len(gltf["bufferViews"]) - 1
        image["mimeType"] = "image/png" if uri.lower().endswith(".png") else "image/jpeg"
        del image["uri"]
    bin_data = pad4(bytes(bin_data))
    gltf["buffers"] = [{"byteLength": len(bin_data)}]
    js = pad4(json.dumps(gltf, separators=(",", ":")).encode("utf-8"), b" ")
    total = 12 + 8 + len(js) + 8 + len(bin_data)
    os.makedirs(os.path.dirname(glb_path), exist_ok=True)
    with open(glb_path + ".partial", "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, total))
        f.write(struct.pack("<II", len(js), 0x4E4F534A) + js)
        f.write(struct.pack("<II", len(bin_data), 0x004E4942) + bin_data)
    os.replace(glb_path + ".partial", glb_path)
    print("wrote", glb_path, f"({total / 1e6:.1f} MB, {len(gltf.get('images', []))} images)")


if __name__ == "__main__":
    main()
