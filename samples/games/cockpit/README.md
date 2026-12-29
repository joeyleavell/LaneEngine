# Cockpit

A jet to fly from its cockpit, in a headset or on a monitor: the player tilts with it, and the cockpit stands still around them. It flies up a valley of a 16 x 16 km mountain land with half a million trees. No weapons, gear or runway yet: it starts in the air, and flying into the ground starts it again. Trees don't stop it.

Bake the land's materials, trees and rocks once (290 MB, about a minute; the editor also does it when it opens the project), then build and fly, here in this folder:

```
..\..\..\lane-out\procbake\procbake.exe .
lane build --target cockpit
lane-out\cockpit\cockpit.exe Cockpit.lproject --vr
```

- **In a headset:** sit, look straight ahead and press both sticks to take the seat. Close your right hand (grip) at the stick to hold it, then move the hand: sideways rolls, back pulls. The left hand holds the throttle on the left console the same way: forward is more, and it stays where you let go. The left thumbstick is the rudder; X and Y move the throttle too.
- **On a monitor** (without `--vr`): A and D roll, W and S push and pull, E and Q more and less throttle, the arrows the rudder, Space the air brake, R starts again.

## How it flies

[src/flight.lane](src/flight.lane) knows nothing of the game: a rigid body, with the forces and moments of a light single-engined fighter.

- **Wing:** lift grows with the angle of attack until the flow leaves it (20 to 35 degrees); past that it is a flat plate, mostly drag. Lift costs drag, and so does nearing the speed of sound.
- **Engine:** takes seconds to follow the lever, weakens in thin air, and lights its afterburner over 85% throttle.
- **Flight computer:** the stick asks for G and for a rate of roll, within the most G, least G and angle of attack of the `Jet` component. Let go, the jet keeps its path. It turns the jet with surfaces that are only as strong as the air over them, so a jet that is too slow does not answer: its nose falls until it is fast enough.

Mass, thrust, limits and rate of roll are the `Jet` component's. Fuel, wind, gear and hovering are not there yet.

## How the seat works

[src/cockpit.lane](src/cockpit.lane): `game.sit` each step remembers how the player sits, `game.seat_room` gives `View.room` for the jet as it is drawn between two steps, and the same with the jet at rest gives the hands in the cockpit's own space, where flying does not move them.

[tools/make_scene.py](tools/make_scene.py) writes the meshes and the scene.

## The land

[Alps.lterrain](Alps.lterrain): the "Alpine peaks" landscape over 16 x 16 tiles with a sample every 4 m, with the ground and trees of the "Alpine forest" place. Trees stand further apart and are larger than in a land to walk in, so that one land holds them all (at most a million plants). The first start shapes the land, which takes about half a minute; later ones read it from `.cache`. It is loaded whole: there is no streaming yet, and past its edge is only haze.

Agents fly it without a headset: `play_step`'s `headset` and `eye` ([tools/mcp](../../../tools/mcp/README.md#playing-the-game)). From the resting eyes the stick's grip is at `[0, -0.53, -0.36]`, and the throttle's at `[-0.33, -0.53, -0.10 - 0.22 * throttle]`.
