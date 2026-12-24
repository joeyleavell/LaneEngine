# eng.wind

One wind over the land, for everything that moves in it. Plain math, the same on the CPU and in shaders: a
`wind.Field` of 48 bytes, copied into whoever's constants. No textures, no pass, nothing to bind.

```lane
let f = render.wind_now(&r);                 // this frame's field; wind_was: the last frame's, for motion vectors
wind.air_at(&f, p, late)                     // in shaders: the air at p, meters a second, `late` seconds on
render.wind_at(&r, p, 0.0)                   // on the CPU, for a game's sails, sounds and arrows
```

The scene says what it is like (`render.Lighting`, Render Settings > Wind, `set_environment`), and game code may
change it from frame to frame: the pattern speeds up or turns where one stands, and never jumps.

| | | |
| --- | --- | --- |
| `wind` | 4 | meters a second on average; 0 is still, and costs nothing |
| `wind_from` | 250 | degrees: 0 north (-z), 90 east (+x) |
| `wind_gusts` | 0.6 | 0 steady, 1 in gusts with calm between |
| `wind_size` | 40 | meters from the front of one gust to the next's, on average |

**Fronts** cross the land one after another, curved, unevenly far apart, strong here and weak there. The air rises
within a fifth of the way to the next front and dies away slowly. They travel at 1.3 times the wind and 3 m/s more,
so that one sees them go: at the defaults 8 m/s, one every 5 seconds, from 2 m/s in the calm to 9 in the strongest.
Ripples of a few meters run through them.

What bends does not read the air but the front: `gust_at` says how long ago it came and how strong it was, and
`answer` how far over a thing that swings by itself every so many seconds has gone by then: past where the wind holds
it, back, and still. `over` is the same as a share of how far it can go, and `held` leaves the swinging out. A branch asks for the same gust a little later than its trunk (`lag`), and a crown's far side with
`further`, so no history is kept.

`before` turns a gust into what it was the frame before without looking anything up: for motion vectors. Looking one up
is three noises (`front_at`: two), so do it once for a thing, not at each of its corners.

**Who reads it.** Grass (`eng/render/shaders/grass`), flowers, bushes and trees (`plants`), the far ground (`terrain`),
hair and fur (`hair`), and the ripples of water (`water`). Where a field lies over it is paler (`lies`, `shine`: 1 on
average, and exactly 1 without wind). That is what one sees of a gust far away, where nothing moves by a pixel any
more: far crowns and far grass carry only this. Leaves, butterflies and
trails in the air (`drift`) fly in it, and particles whose layer asks for it (`"world_wind"`, [eng.particles](../particles/README.md#what-the-wind-carries)).

`stream_at` says where the air carries something: ribbons an eighth of a front wide that lie along the wind and go
with the fronts, and how high each runs. Leaves gather in them.

It is the wind of the open field: no lee behind a wall, and nothing of how a flag flutters by itself.
