# Whitefall

18 holes on a snowy mountain, par 63 and 2.5 km, 100 m from the lakes to the top. Course number 3, `snow` to the tools:

```
lane-out\course\course.exe land snow
python tools/make_scene.py snow
```

Once around: from the lodge down to the creek and over the first lake (1 to 3), up the valley and along the ridge to the top (4 to 9), down it under the chairlift (10 to 13), and around the great lake home (14 to 18).

| Hole | Par | Meters | |
|---|---|---|---|
| 1 First Tracks | 3 | 80 | From the lodge down to the creek |
| 2 Cold Creek | 4 | 167 | Up along a frozen creek: on its ice, or beside it |
| 3 Snow Island | 3 | 83 | To a small island in the ice; what misses it slides on |
| 4 The Draw | 3 | 93 | 10 m up between spruces |
| 5 Snowed Under | 3 | 69 | A narrow lane of heavy trees |
| 6 The Kettle | 3 | 97 | Over a tarn in a bowl, with a bank behind the basket |
| 7 Switchback | 4 | 173 | Up to the ridge, around the outside of the marked spruce |
| 8 The Cornice | 3 | 99 | Along the ridge, the wind across |
| 9 Last Breath | 4 | 190 | Up to the top, 19 m of it after the corner |
| 10 Whitefall | 3 | 119 | Off the top, 29 m down |
| 11 Under the Lift | 5 | 317 | The old ski run, 31 m down and twice under the chairs |
| 12 Slalom | 3 | 117 | Down between five gates |
| 13 Heavy Boughs | 3 | 77 | A lane of spruces, down toward the lake |
| 14 The Long Slide | 4 | 203 | Around the lake's end, or 166 m straight over the ice |
| 15 Drift Fences | 3 | 107 | Three snow fences |
| 16 The Horseshoe | 5 | 277 | Around a wood of high spruces |
| 17 Lights On | 3 | 109 | Past the cabin: beside it, or over its roof |
| 18 Home Over the Ice | 4 | 170 | Low onto the lake and let it run, then up to the lodge |

## What is different

- **The ground** (`snow_turf` in [src/at_snow.lane](../src/at_snow.lane)). Powder beside the fairway takes a disc where it lands. Groomed snow is about as firm as mown grass. High on the mountain the wind has packed the snow, so there a disc skips on beside the fairway too. Ice leaves a disc 93% of its speed at a bounce and hardly holds it: by these numbers one that comes in flat at 12 m/s slides some 45 m, at 14 m/s some 60.
- **Ice is land**, a layer one stands on: no penalty, and nothing is lost. Only the stakes count, and they are farther out on 3 and 18.
- **Thin air** (`SNOW_DENSE`, 0.85). By the flight's own formula, at full power on the flat: putter 59 m in place of 58, midrange 88 for 87, fairway driver 93 for 91, distance driver 133 for 128, with a little less turn and fade.
- **Weather.** Where it rains elsewhere, it snows here. The rest of rain and storm is as on the other courses: wet, with slips and thunder. No birds by day and no crickets.
- No throw has to carry anything: ice and creek may be landed on, the rest gone around.

## How it is made

- [tools/snow_holes.txt](../tools/snow_holes.txt): the holes, and where the lift, the cabins, fences and gates stand.
- [tools/course/site_snow.lane](../tools/course/site_snow.lane): the engine's "Taiga in snow" with a higher top. `snow_sheets` are the lakes, as rounds that flow together, `snow_levels` how high they lie, `snow_stream` the creek and `snow_run` the ski run, both with heights of their own. The order of the layers is what `snow_turf` goes by.
- [tools/at_snow.py](../tools/at_snow.py): what is built, and the light: a gold sun 15 degrees up in the southwest.
- `Crusted snow`, `Trodden snow` and `Blue ice` in `assets/materials` have numbers of their own (groomed snow is a shade bluer than powder, to be told from it); the bake leaves them as they are.
- The chairs go around by the round's clock (`show_lift`), only to look at: nothing hits them. The pylons, stations, gates, fences, cabins, the hut, the sleds and the snowman are solid.
