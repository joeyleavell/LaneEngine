# Cockpit

A seat in something that pitches and rolls, to try in a headset: the player tilts with the jet, and the cockpit stands still around them. The flying is only enough for that: the jet goes where its nose points, at one speed, through nothing it could hit.

```
lane build --target cockpit
lane-out\cockpit\cockpit.exe Cockpit.lproject --vr
```

- **In a headset:** sit, look straight ahead and press both sticks to take the seat. Close your right hand (grip) at the stick to hold it, then move the hand: sideways rolls, back lifts the nose. The left thumbstick does the same.
- **On a monitor** (without `--vr`): A and D roll, W and S push the nose down and up, R starts again.

How ([src/cockpit.lane](src/cockpit.lane)): `game.sit` each step remembers how the player sits, `game.seat_room` gives `View.room` for the jet as it is drawn between two steps, and the same with the jet at rest gives the hands in the cockpit's own space, where flying does not move them. Speed, roll and pitch are the `Jet` component's.

[tools/make_scene.py](tools/make_scene.py) writes the meshes and the scene.

Agents fly it without a headset: `play_step`'s `headset` and `eye` ([tools/mcp](../../../tools/mcp/README.md#playing-the-game)). The stick's grip is at `[0, -0.53, -0.36]` from the resting eyes.
