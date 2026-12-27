# Reviewing engine features

Start with a controlled comparison at the camera distance you expect in a game. Then move the camera, push the workload and inspect the transition back to normal. A clean still can hide a shimmer, a one-frame pop or an expensive first frame.

[Packed material instances](packed/README.md) exercises custom shader parameters, packed halves, normalized bit fields and reusable material files.

## Generate a comparison report

From the engine root with Python 3, Pillow and Lane (on PATH or set LANE):

```powershell
python samples/review.py --bench
python samples/review.py --only cloth hair
```

Open the printed index.html under lane-out/review. Switch between **Enabled** and **Control** at the same position. Use **Toggle actual pixels** to inspect edges without browser scaling. Each run keeps its own pictures, revision and optional GPU timings. A full run also keeps ten uncompressed PPM files (about 60 MiB). No editor or game project is needed for these captures.

| Case | What changes | Where to look |
| --- | --- | --- |
| hair | Strands on and off | Fine backlit edges, clumps and shadow noise |
| skin | Scattering on and off, hair disabled in both | Light through ears, nose and the boundary of shadow |
| fur | Coat on and off | Silhouette, exposed mesh, separation of strands |
| cloth | Simulation and animated mesh | Hem, attachment points and contact with legs during a run |
| lens | Depth of field on and off | Halos around near posts, distant highlights and blur leaking into the subject |

The lens benchmark sweeps three views and all four quality levels, with 40 warm-up and 200 timed frames per combination. It reports a median for each pass and for their per-frame sum. Other cases show the sample's own timing output for both configurations. Use median GPU frame time for comparisons and inspect individual passes to explain changes. The difference between separate runs includes unrelated GPU work. Repeat on a quiet machine and record GPU, driver, resolution and revision before setting a budget.

## Inspect motion and stress cases

After the report builds the targets, run these from the engine root. See each target's main.lane header for options.

```powershell
.\lane-out\hair\hair.exe --flicker --light behind --glide --uneven
.\lane-out\fur\fur.exe --bench --count 16 --light behind
.\lane-out\cloth\cloth.exe --bench --walkers 12 --run --wind 12
.\lane-out\lens\lens.exe --flicker --view 2
.\lane-out\lens\lens.exe --compare lane-out/wires --view 2 --move
.\lane-out\lens\lens.exe --motion --bench
```

For thin wires compare wires.ppm to wires_true.ppm (reference) and wires_off.ppm (amplified error). For motion, [Light Lab's camera reel](lightlab/README.md#camera-reel) gives repeatable cuts and blends.

## Editor projects

Open the linked project in the editor. Use View & Stats > GPU profiler. Compare High with a single feature disabled before changing whole presets. Start a separate validation run with --validation and synchronization validation enabled. Keep validation overhead out of performance results.

| Project | Try this | Watch for |
| --- | --- | --- |
| [Hair](hair/Hair.lproject), [Fur](fur/Fur.lproject) | Orbit, back away and return | Shimmer, missing edges, changes to the fallback mesh |
| [Cloth](cloth/Cloth.lproject) | Change wind, restart Play and inspect pins | Stretch, clipping, stale simulation after reset |
| [Hair](hair/Hair.lproject), `scenes/skin.lscene` | Compare three heads with the sun behind them: scattering off, 2.5 mm, 8 mm | Red light through the ears, soft shadow edges |
| [Hair](hair/Hair.lproject), `scenes/wind.lscene` | Watch gusts pass over long, short and braided hair; change Render Settings > Wind | Hair through the head or shoulders, jitter, hair that never settles |
| [Procgen](procgen/Procgen.lproject), `scenes/rough.lscene` | Five plaster balls alike but for their diffuse roughness, 0 to 1, left to right; open one's material and drag it. Flip Render Settings > Lighting > Rough diffuse (Oren-Nayar) | Balls that all look the same with it on, or differ with it off |
| [Surfaces](surfaces/README.md) | Every setting of the built-in material as a row of five balls, little to much; open one and drag its values | A row that does not change evenly, or an edge that glows |
| [Eye](eye/Eye.lproject), [Frost](frost/Frost.lproject) | Move across a highlight or past a pane | Swimming highlights, halos on objects touching glass |
| [Parade](games/parade/Parade.lproject) | Inspect different rigs on stairs and during recovery | Foot slide, broken hand contact, snapping between poses |
| [Throng](games/throng/Throng.lproject), [Tumble](games/tumble/Tumble.lproject) | Observe a busy doorway or wake a sleeping stack | Jams, tunnelling, unstable contacts and frame spikes |
| [Joyride](games/joyride/Joyride.lproject) | Drive each vehicle over the bumps, the jump and the bridge; park on the hill; change springs and grip in the Inspector while driving | Wheels that sink in or float, a parked car that creeps, a car that tips in a bend |
| [Outdoor](outdoor/README.md) | Bake first, then fly from waterfall to treeline | Water seams, foliage popping, terrain cracks and overdraw |
| [Sky](sky/Sky.lproject), [Reflections](reflections/Reflections.lproject) | Pan across the horizon or the edge of a reflection | Temporal trails and sudden loss of detail |
| [Light Lab](lightlab/LightLab.lproject) | Switch diffuse and specular methods separately | Color leaks, reflection noise and ghosting |
| [City](city/City.lproject) | Move rapidly past occluders | Late visibility and culling cost |
| [Sound](sound/Sound.lproject) | Walk past emitters, turn and restart | Direction, attenuation, clicks and sounds left playing |

For a new feature include an editable example or a small executable, a repeatable control, a moving or stress case, expected behavior and a timing command. Report the frame or time, camera, settings and hardware with each issue.
