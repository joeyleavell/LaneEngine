"""Watches the game play itself (bot.lane) in the editor and saves a sheet of what it looked
like: python tools/watch.py NAME FROM_SECONDS STEP_SECONDS [COUNT]"""
import os, sys
from PIL import Image
from editor_pipe import Editor, SHOTS

if __name__ == "__main__":
    name, start, step = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
    count = int(sys.argv[4]) if len(sys.argv) > 4 else 6
    ed = Editor()
    ed.raw("stop")
    ed.call("set_component", entity="Player", component="player", fields={"demo": 0})
    t = 0
    while t < start * 120:
        n = min(600, int(start * 120) - t)
        v = ed.step(n)
        t += n
    shots = []
    for i in range(count):
        v = ed.step(max(1, int(step * 120)), shot=f"{name}_{i}", width=1280)
        print(i, v["phase"], "act", v["act"], "wave", v["wave"], "stage", v["on_stage"], "out", v["out"], "crossing", v["crossing"], "hp", round(v["health"]))
        shots.append(Image.open(os.path.join(SHOTS, f"{name}_{i}.png")).convert("RGB"))
    ed.raw("stop")
    ed.raw("undo")
    w, h = shots[0].size
    cols = 2
    rows = (count + 1) // 2
    sheet = Image.new("RGB", (w * cols, h * rows))
    for i, im in enumerate(shots):
        sheet.paste(im, (w * (i % cols), h * (i // cols)))
    sheet.save(os.path.join(SHOTS, name + ".png"))
    print(sheet.size)
