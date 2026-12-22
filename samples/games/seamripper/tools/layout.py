# The scene, run by stage.py (which has the helpers): the theatre, three acts' scenery, the
# lamps, the player, the gun and the styles the game draws with.
import math

cmd("set_environment", environment={
    "sun_toward": [0.2, 0.9, 0.3], "sun_color": [1.0, 0.85, 0.7], "sun_intensity": 0.0,
    "sky": [0.004, 0.003, 0.006], "ambient": [0.75, 0.62, 0.8], "ambient_intensity": 0.55,
    "exposure": 1.35, "bloom": 0.10, "fog_density": 0.006, "fog_height": 4.0, "fog_falloff": 0.12,
    "fog_distance": 60, "fog_albedo": [0.95, 0.88, 0.8], "fog_anisotropy": 0.1})

# --- the theatre ------------------------------------------------------------
entity("Theatre")
entity("Stage", "stage", parent="Theatre"); solid("Stage", (0, -0.5, -1), (20, 0.5, 14))
entity("Shell", "shell", parent="Theatre")
solid("Shell", (0, 7, -12.0), (18, 7, 0.4))
entity("Side left", at=(-14.6, 0, 0), parent="Theatre"); solid("Side left", (-0.5, 7, -1), (0.5, 7, 14))
entity("Side right", at=(14.6, 0, 0), parent="Theatre"); solid("Side right", (0.5, 7, -1), (0.5, 7, 14))
entity("Arch", "arch", parent="Theatre")
entity("Valance", "valance", (0, 0, 8.9), parent="Theatre")
entity("Lip", parent="Theatre"); solid("Lip", (0, 7, 9.1), (18, 7, 0.5), 1)
entity("Footlights", "footlights", parent="Theatre")
for i, z in enumerate((-8.4, -4.4, -0.4, 3.6)):
    entity(f"Border {i+1}", "border", (0, 9.2, z), parent="Theatre")
for i, z in enumerate((-6.4, -1.6, 3.2)):
    for s, n in ((-1, "left"), (1, "right")):
        entity(f"Leg {n} {i+1}", "leg", (s * 14.3, 0, z), (0, -18 * s, 0), parent="Theatre")
entity("House", "house", parent="Theatre"); solid("House", (0, 5, 28.6), (20, 10, 0.5), 2)
for s, n in ((-1, "House left"), (1, "House right")):
    entity(n, at=(s * 16.6, 0, 0), parent="Theatre"); solid(n, (0, 5, 19.5), (0.5, 10, 10), 2)
entity("Pit", parent="Theatre"); solid("Pit", (0, -2.2, 19.5), (20, 0.4, 10.5), 2)
entity("Flies", parent="Theatre"); solid("Flies", (0, 13.9, 8), (20, 0.5, 22), 2)
for r in range(5):
    entity(f"Seats {r+1}", "seats", (0.0 if r % 2 == 0 else 0.85, -1.2 + 0.42 * r, 14.45 + 1.9 * r), (0, 180, 0), parent="Theatre")
entity("Chandelier", "chandelier", (0, 8.6, 19.5), parent="Theatre")
entity("Curtain left", "curtain_left", (-15.5, 0, 9.2)); entity("Curtain right", "curtain_right", (15.5, 0, 9.2))


# --- lamps ------------------------------------------------------------------
def spot(name, at, to, color, power, reach, cone, shadows=True, act=None):
    d = [to[i] - at[i] for i in range(3)]
    l = math.sqrt(sum(x * x for x in d)); d = [x / l for x in d]
    # turned from -y: pitch about x after yaw about y
    yaw = math.degrees(math.atan2(-d[0], -d[2])); pitch = math.degrees(math.acos(max(-1, min(1, -d[1]))))
    entity(name, None, at, (pitch, yaw, 0))
    cmd("set_light", entity=name, kind="spot", color=srgb(color), intensity=power, unit="candela", range=reach,
        inner=cone[0], outer=cone[1], shadows=shadows)
    if act: component(name, "scenery", act=act, away=0)


def point(name, at, color, power, reach, act=None, shadows=False):
    entity(name, None, at)
    cmd("set_light", entity=name, kind="point", color=srgb(color), intensity=power, unit="candela", range=reach, shadows=shadows)
    if act: component(name, "scenery", act=act, away=0)


spot("Front lamp left", (-9, 9.0, 21), (2, 0.5, -4), "FFE2B8", 1700, 50, (18, 30))
spot("Front lamp right", (9, 9.0, 21), (-2, 0.5, -4), "FFD9A8", 1400, 50, (18, 30))
spot("Follow spot", (0, 8.6, 25.5), (0, 0, 5), "FFF4E0", 1100, 60, (3.2, 4.2))
for i, x in enumerate((-9, -3, 3, 9)):
    point(f"Footlight {i+1}", (x, 0.5, 8.4), "FFB46A", 12, 10)
# so that a puppet with the house behind it still shows its face
point("Stage fill", (0, 7.5, -7.0), "FFE6CC", 60, 20); point("Stage fill front", (0, 7.0, 5.0), "FFE6CC", 26, 14)
point("House glow", (0, 9.0, 19.5), "FFB870", 26, 26)
point("Box glow left", (-13.5, 4.5, 20), "FF9A50", 8, 12); point("Box glow right", (13.5, 4.5, 20), "FF9A50", 8, 12)
# an act's own colors, from above and the wings
for act, (top, side, back) in {1: ("CFE8A0", "FF9A3C", "5A7BFF"), 2: ("9FE8FF", "FF7A66", "3A8CFF"),
                               3: ("C7B0FF", "FF4F7A", "7A5CFF")}.items():
    spot(f"Act {act} top", (0, 12.5, -2), (0, 0, -4), top, 420, 24, (38, 62), False, act)
    spot(f"Act {act} wing left", (-13, 7.5, 2), (3, 0, -5), side, 480, 32, (24, 44), True, act)
    spot(f"Act {act} wing right", (13, 7.5, -3), (-3, 0, -2), back, 420, 32, (24, 44), True, act)
    point(f"Act {act} back left", (-7.5, 5.0, -9.3), side, 40, 13, act)
    point(f"Act {act} back right", (7.5, 5.0, -9.3), back, 40, 13, act)
for i, (x, z) in enumerate([(-9, 6.2), (-4.5, 6.2), (0, 6.2), (4.5, 6.2), (9, 6.2), (-7, -2.4), (0, -2.4), (7, -2.4)]):
    entity(f"Lamp {i+1}", "lamp", (x, 9.4, z), (-25 if i % 2 else 20, 0, 0), parent="Theatre")

# --- scenery ----------------------------------------------------------------
COVER = {"tree": ((0, 4, 0), (.32, 4, .32)), "fir": ((0, 4, 0), (.3, 4, .3)), "sea_rock": ((0, 2, 0), (.38, 2, .38)),
         "column": ((0, 5, 0), (.42, 5, .42)), "mound": ((0, .5, 0), (2, .5, 1.6)), "ship": ((0, .55, 0), (3, .55, 1.3)),
         "hedge": ((0, .45, 0), (1.4, .45, .3)), "sea_wave": ((0, .45, 0), (1.4, .45, .3)),
         "balustrade": ((0, .45, 0), (1.4, .45, .28)),
         "wood_wing": ((0, 3, 0), (.8, 3, .3)), "sea_wing": ((0, 2.6, -.1), (2.1, 2.6, .4)), "palace_wing": ((0, 4.8, .1), (1.95, 4.8, .3))}
count = {}


def prop(act, mesh, x, z, y=0.0, turn=0, away=13.0, scale=None):
    count[mesh] = count.get(mesh, 0) + 1
    name = f"{mesh.replace('_', ' ').capitalize()} {count[mesh]}"
    # the editor shows all three acts at once: each a few mm off the last, so that none shares a
    # plane with another (tools/coplanar.py checks)
    off = 0.004 * (act - 1)
    entity(name, mesh, (x + off, y - off, z + off), (0, turn, 0), scale=scale)
    component(name, "scenery", act=act, away=away)
    if mesh in COVER:
        c, h = COVER[mesh]
        solid(name, c, h, 2 + act)


prop(1, "wood_back", 0, -11.4)
for s in (-1, 1):
    prop(1, "wood_wing", s * 13.0, -7.6, turn=-12 * s); prop(1, "wood_wing", s * 13.4, -2.8, turn=-20 * s)
    prop(1, "garland", s * 7.5, -6.5 + s, y=9.6, away=6)
prop(1, "garland", 0, -9.6, y=9.8, away=6)
prop(1, "tree", -6, -3); prop(1, "tree", 5.6, -5.6, turn=60); prop(1, "fir", -10.2, -8.0); prop(1, "fir", 10.6, -0.8, turn=30)
prop(1, "fir", -11.6, 3.6, turn=50)
prop(1, "mound", 9.0, -7.5, away=-3)
prop(1, "hedge", -2.0, -1.0, away=-3); prop(1, "hedge", 4.0, 1.5, turn=35, away=-3); prop(1, "hedge", -7.0, 2.2, turn=-60, away=-3)
prop(1, "mushrooms", -8.6, -5.6, away=-3); prop(1, "mushrooms", 11.4, 2.6, turn=80, away=-3); prop(1, "mushrooms", 2.4, -9.6, away=-3)

prop(2, "sea_back", 0, -11.2)
for s in (-1, 1):
    prop(2, "sea_wing", s * 13.0, -7.4, turn=-12 * s, away=-7); prop(2, "sea_wing", s * 13.4, -2.4, turn=-20 * s, away=-7)
prop(2, "ship", -5.5, -6.0, turn=12, away=-9)
prop(2, "sea_rock", 6.5, -4.0, away=-6); prop(2, "sea_rock", -10.4, 1.6, turn=40, away=-6); prop(2, "sea_rock", 10.8, 3.4, turn=80, away=-6)
prop(2, "sea_wave", 1.5, -1.2, away=-3); prop(2, "sea_wave", -3.6, 2.4, turn=30, away=-3); prop(2, "sea_wave", 7.6, 0.6, turn=-50, away=-3)
prop(2, "sea_wave", 4.2, -8.4, away=-3)
for i, (x, z, y) in enumerate([(-8, -8.8, 8.4), (5, -9.4, 8.8), (10, -5, 8.2), (-11, -2, 8.6)]):
    prop(2, "cloud", x, z, y, away=6)
prop(2, "fish", 0.5, -8.8, 7.6, away=8); prop(2, "fish", 9.2, -7.6, 6.8, away=8)

prop(3, "palace_back", 0, -11.0)
for s in (-1, 1):
    prop(3, "palace_wing", s * 13.0, -7.4, turn=-14 * s); prop(3, "palace_wing", s * 13.4, -2.4, turn=-24 * s)
    prop(3, "column", s * 11.6, -9.4); prop(3, "column", s * 11.6, 2.6)
    prop(3, "stars", s * 8.0, -9.8, 9.0, away=6)
    prop(3, "balustrade", s * 7.2, 1.6, turn=s * 20, away=-3)
prop(3, "balustrade", 0, 2.4, away=-3)

# --- the player and what the game draws with --------------------------------
entity("Player", None, (0, 0, 6.0)); component("Player", "player")
entity("Gun tuning", parent="Player"); component("Gun tuning", "needlegun")
entity("Gun feel", parent="Player"); component("Gun feel", "feel")
entity("Viewmodel", None, (0, 1.4, 5.5)); entity("Needle gun", "needle_gun", parent="Viewmodel")
point("Muzzle light", (0, 0.06, -0.42), "FFC890", 5, 6)
cmd("set_parent", entity="Muzzle light", parent="Viewmodel")
entity("Styles", None, (0, -6, 0))
for k in sorted(STYLE):
    entity(f"Style {k}", STYLE[k], parent="Styles")
    component(f"Style {k}", "style", kind=k)
cmd("save_scene", path="scenes/theatre.lscene")
