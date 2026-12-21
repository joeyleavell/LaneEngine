"""Lantern Run's maze: a 6 x 6 room maze (recursive backtracker, fixed seed) on
a 13 x 13 grid of 2 m hedge blocks centred on the origin. Prints the map and
the editor batch commands that build the hedges under the "Maze" entity."""
import json, random, sys

R = 6
G = 2 * R + 1
rng = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 5)
open_ = [[False] * G for _ in range(G)]
seen = [[False] * R for _ in range(R)]
stack = [(0, R - 1)]
seen[R - 1][0] = True
while stack:
    x, y = stack[-1]
    open_[2 * y + 1][2 * x + 1] = True
    nbrs = [(x + dx, y + dy, dx, dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
            if 0 <= x + dx < R and 0 <= y + dy < R and not seen[y + dy][x + dx]]
    if not nbrs:
        stack.pop(); continue
    nx, ny, dx, dy = rng.choice(nbrs)
    seen[ny][nx] = True
    open_[2 * y + 1 + dy][2 * x + 1 + dx] = True
    open_[2 * ny + 1][2 * nx + 1] = True
    stack.append((nx, ny))
# A few extra openings so there is more than one way through.
for gx, gy in ((4, 5), (8, 7), (5, 10), (10, 3)):
    open_[gy][gx] = True
open_[0][2 * (R - 1) + 1] = True   # the exit, top right
world = lambda g: (g - R) * 2.0
for gy in range(G):
    print("".join("." if open_[gy][gx] else "#" for gx in range(G)), file=sys.stderr)
cmds = []
for gy in range(G):
    for gx in range(G):
        if not open_[gy][gx]:
            cmds.append({"command": "create_entity", "args": {
                "name": f"Hedge {gx},{gy}", "mesh": "cube", "material": "assets/materials/hedge.lmat",
                "parent": "Maze", "position": [world(gx), 0.35, world(gy)], "scale": 1}})
print(json.dumps(cmds))
