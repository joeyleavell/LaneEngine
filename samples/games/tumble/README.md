# Tumble

Things to knock over, on [eng.physics](../../../eng/physics/README.md): six stacks of ten crates, a brick wall, a pile of 150 that falls when Play starts, a light and a heavy crate to push, a lift to ride, a sweeper among skittles, and things on joints: double doors, a rope bridge and a wrecking ball on a chain. 376 bodies, one file of code ([src/tumble.lane](src/tumble.lane)).

| Key | Does |
|---|---|
| WASD, mouse, Space | Walk, look, jump |
| Click | Throw a steel ball |
| E | Push away what is near and ahead |
| R | Start over |

What to look at in the code:

- **The order of a step** (`step`): what moves by itself (`stage.move_entity`), the character (`physics.walk`), throws and pushes, the bodies (`stage.step`), then what they hit (`physics.events`).
- **Bodies are the scene's.** Each is an entity with a collider and a [rigid body](../../../eng/scene/README.md#rigid-bodies): change them in the Inspector. The balls wait below the floor, asleep, and a throw puts the next one in front of the eye (`stage.place_entity`). There are 24, thrown in turn.
- **Joints are the scene's too** ([how](../../../eng/scene/README.md#joints)): each is an entity under a body, placed where the two meet. The doors turn on hinges with limits, the bridge is planks hinged one to the next, and the chain is links at fixed distances. The wrecking ball is placed pulled back and asleep: hit it with a throw and it swings.
- **Starting over** goes back to a `stage.mark` taken when Play began, to the same bits, so recordings with restarts replay.
- **Components:** Walker (one entity: where the player starts, its speed, strength and mass), Mover (a kinematic body's path) and Shot (a ball, and its speed).

`lane request build` here, then open [Tumble.lproject](Tumble.lproject) in the editor and press Play, or run `lane-out\tumble\tumble.exe` (headless with `--ticks 600`). `lane test src` runs its test, on the scene without its pile and wall. [tools/make_scene.py](tools/make_scene.py) wrote the scene; running it again overwrites changes made in the editor.
