# Joyride

Three vehicles to drive on [eng.physics](../../../eng/physics/README.md#vehicles): a rear-driven coupe, a light buggy on long springs and a truck of 7.5 tonnes on six wheels. One file of code ([src/joyride.lane](src/joyride.lane)) for all of them; what tells them apart is in the scene.

| Key | Controller | Does |
|---|---|---|
| WASD | Left stick | Drive; back brakes, then reverses |
| Space | A | Handbrake |
| Mouse | Right stick | Look round |
| Tab | Shoulders | Next vehicle |
| E | X | Set it upright |
| R | | Start over |

The course: straight ahead are speed bumps, a jump over a gap and a wall of crates; to the right of them the loop (take it at 90 km/h or more, steering slightly right), posts to weave through, ice, and rolling ground for the buggy; to the left a hill to park on, a seesaw and a plank bridge.

What to look at:

- **Car and Wheel** are components. A Car goes on an entity with a dynamic rigid body, looking down its -z; a Wheel on each child that is one, placed where it is as the car stands. Change a Car's numbers in the Inspector while you drive: they count at once.
- **The order of a step** (`step`): every vehicle is driven (`stage.drive`; the others have their handbrakes on), then the bodies move (`stage.step`), then the camera follows.
- **Ice** is a fixed rigid body with a friction of 0.05. The course's curved parts are mesh colliders.
- **Starting over** goes back to a `stage.mark` and copies the vehicles of the start back.

`lane request build` here, then open [Joyride.lproject](Joyride.lproject) in the editor and press Play, or run `lane-out\joyride\joyride.exe`. [tools/make_scene.py](tools/make_scene.py) wrote the scene and its meshes; running it again overwrites changes made in the editor.
