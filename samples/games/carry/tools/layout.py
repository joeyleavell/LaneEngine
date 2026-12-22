# The scene, run by stage.py (which has the helpers): the mountain and its water, the lamps and
# houses, what the game draws many of, and the carrier. Numbers of parts are src/look.lane's.
STAFF, LANTERN, FLAME, LANTERN_LIGHT, STARS, SEA, TARN, GROUND, GROUND_FAR = range(1, 10)
TUFT, PINE, ROCK, LEAF, LAMP_FLAME, LAMP_LIGHT, BEACON_FLAME, BEACON_LIGHT, WINDOW, HUT_WINDOW, ORB = 10, 15, 19, 24, 31, 38, 45, 46, 47, 48, 50
FIRE = [1.0, 0.56, 0.20]

cmd("set_environment", environment={
    "sky_mode": "atmosphere", "sun_toward": [-0.63, 0.53, 0.56], "sun_color": [1, 1, 1], "sun_intensity": 128000,
    "sun_through_air": True, "sun_size": 1.6, "environment_intensity": 37000, "exposure_mode": "manual", "ev100": 14.6,
    "fog_density": 0.0012, "fog_height": 0, "fog_falloff": 0.012, "fog_distance": 900, "fog_anisotropy": 0.6,
    "shadow_distance": 260, "shadow_back": 500, "contact_shadows": True, "contact_length": 0.8, "contact_thickness": 0.05, "bloom": 0.07, "ssgi": False, "ssr": True, "air_mie": 1.6})


def glow(light, color=FIRE, flicker=0.25, soft=0.6):
    return {"surface": "glow", "values": {"color": color, "light": light, "flicker": flicker, "soft": soft}}


# --- the mountain -------------------------------------------------------------
LAND = {"surface": "ground", "values": {}, "textures": {"map": f"{MAT}/land_color.png"}}
entity("Mountain", "ground", part=GROUND); paint("Mountain", LAND)
entity("Far ranges", "ground_far", part=GROUND_FAR); paint("Far ranges", LAND)
entity("Sea", "sea", part=SEA); paint("Sea", {"surface": "water", "values": {"waves": 0.55}})
entity("Tarn", "tarn", (300, 99, 60), part=TARN); paint("Tarn", {"surface": "water", "values": {"waves": 0.22, "deep": [0.01, 0.03, 0.035]}})
entity("Stars", "stars", part=STARS); paint("Stars", glow(0, [0.86, 0.92, 1.0], 0.0, 0.0))

# --- the lamps ----------------------------------------------------------------
LAMPS = [("Maren's", (6.4, 66.5), 65), ("Jetty", (11.2, 13.6), 90), ("Terraces", (67.0, -44.8), 40), ("Stones", (122.6, 44.0), 120),
         ("Beyond the gorge", (147.4, 123.6), 60), ("Tarn", (287.2, 27.4), 100), ("Hut", (320.4, -88.4), 20)]
ys = ground([l[1] for l in LAMPS])
for k, ((name, (x, z), yaw), y) in enumerate(zip(LAMPS, ys)):
    n = entity(f"{name} lamp", "shrine", (x, y, z), yaw)
    cmd("set_component", entity=n, component="lamp", fields={"order": k})
    entity(f"Flame {k}", "flame", (x, y + 1.35, z), scale=0.42, part=LAMP_FLAME + k); paint(f"Flame {k}", glow(0))
    entity(f"Light {k}", None, (x, y + 1.66, z), part=LAMP_LIGHT + k)
    cmd("set_light", entity=f"Light {k}", kind="point", color=FIRE, intensity=1, unit="candela", range=26, shadows=False)

# --- what people built ---------------------------------------------------------
def stand(name, mesh, x, z, yaw, dy=0.0, part=None, scale=None):
    return entity(name, mesh, (x, ground([(x, z)])[0] + dy, z), yaw, part=part, scale=scale)


stand("Maren's house", "house", 3.6, 71.8, 60, 0.35)
stand("Maren's window", "pane", 3.6, 71.8, 60, 0.35, part=WINDOW); paint("Maren's window", glow(0, FIRE, 0.1, 0.0))
stand("Hut", "hut", 326.0, -92.0, 200, 0.2)
stand("Hut window", "hut_pane", 326.0, -92.0, 200, 0.2, part=HUT_WINDOW); paint("Hut window", glow(0, FIRE, 0.1, 0.0))
entity("Jetty", "jetty", (0.4, 1.0, 12.4), 0)
entity("Boat", "boat", (-8.6, -0.16, 15.2), 12)
entity("Beacon", "beacon", (405, 166, 0), 15)
entity("Beacon fire", "flame", (405, 169.1, 0), scale=1.0, part=BEACON_FLAME); paint("Beacon fire", glow(0))
entity("Beacon light", None, (405, 170.6, 0), part=BEACON_LIGHT)
cmd("set_light", entity="Beacon light", kind="point", color=FIRE, intensity=1, unit="candela", range=140, shadows=False)
for k, (x, z, yaw, m) in enumerate([(116.2, 37.2, 25, 0), (124.6, 36.4, 95, 1), (127.4, 42.6, 170, 2), (124.2, 48.6, 240, 3), (117.2, 47.6, 300, 1), (113.8, 42.6, 10, 2)]):
    stand(f"Stone {k + 1}", f"menhir_{m}", x, z, yaw, -0.25)
for k, (x, z, m) in enumerate([(41, -21, "a"), (97, -17, "b"), (168, 37, "a"), (231.5, 80, "b"), (199, 153, "a"), (253, 139, "b"), (283, -23, "a"), (365, -75, "b"), (393, -45, "a"), (399, -9, "b")]):
    stand(f"Cairn {k + 1}", f"cairn_{m}", x, z, k * 47)

# --- what the game draws many of, or moves --------------------------------------
GRASSES = [([0.42, 0.29, 0.10], [0.17, 0.20, 0.055]), ([0.34, 0.22, 0.09], [0.13, 0.17, 0.05]), ([0.46, 0.34, 0.15], [0.24, 0.22, 0.08]),
           ([0.16, 0.20, 0.06], [0.10, 0.15, 0.045]), ([0.22, 0.13, 0.10], [0.13, 0.15, 0.06])]
HEADS = [[0.6, 0.45, 0.2], [0.55, 0.32, 0.2], [0.75, 0.6, 0.35], [0.8, 0.55, 0.7], [0.5, 0.2, 0.45]]
for k in range(5):
    a, b = GRASSES[k]
    entity(f"Tuft {k}", f"tuft_{k}", (-40 + 3 * k, -40, 240), part=TUFT + k)
    paint(f"Tuft {k}", {"surface": "plant", "values": {"a": a, "b": b, "standing": 0.75}},
          {"surface": "plant", "values": {"a": HEADS[k], "b": HEADS[k], "standing": 0.5, "glow": [0.25, 0.75, 1.0]}})
for k in range(4):
    entity(f"Pine {k}", f"pine_{k}", (-40 + 6 * k, -40, 230), part=PINE + k)
    paint(f"Pine {k}", {"surface": "plant", "values": {"a": [0.15, 0.095, 0.065], "b": [0.12, 0.08, 0.06], "standing": 0.0}},
          {"surface": "plant", "values": {"a": [0.045, 0.085, 0.04], "b": [0.075, 0.105, 0.035], "standing": 0.25}})
    entity(f"Rock {k}", f"rock_{k}", (-40 + 6 * k, -40, 220), part=ROCK + k)
for k in range(7):
    entity(f"Leaf {k}", "leaf", (133 + k, 43, 72 + 3 * k), scale=0.76, part=LEAF + k)
    paint(f"Leaf {k}", {"surface": "plant", "values": {"a": [0.30, 0.36, 0.07], "b": [0.20, 0.33, 0.07], "standing": 0.15}})
stand("Stalk", "stalk", 133.2, 70.6, 0, 0.0)
paint("Stalk", {"surface": "plant", "values": {"a": [0.16, 0.2, 0.06], "b": [0.16, 0.2, 0.06], "standing": 0.0}})
for k in range(7):
    entity(f"Orb {k}", "sphere", (0, -30, 0), scale=0.3, part=ORB + k); paint(f"Orb {k}", glow(0, FIRE, 0.1, 0.5))

# --- the carrier --------------------------------------------------------------
entity("Carrier", "carrier", (9.6, ground([(9.6, 70)])[0], 70), 175, scale=0.86)
cmd("set_component", entity="Carrier", component="carrier", fields={})
entity("Staff", "staff", (9.9, 4.2, 70.3), scale=0.86, part=STAFF)
entity("Lantern", "lantern", (9.9, 5, 70.7), part=LANTERN)
entity("Lantern flame", "flame", (9.9, 4.7, 70.7), scale=0.08, part=FLAME); paint("Lantern flame", glow(1000))
entity("Lantern light", None, (9.9, 4.75, 70.7), part=LANTERN_LIGHT)
cmd("set_light", entity="Lantern light", kind="point", color=FIRE, intensity=1, unit="candela", range=24, shadows=True)

cmd("set_camera", position=[0, 8, 92], target=[90, 40, -6])
cmd("save_scene", path="scenes/mountain.lscene")
