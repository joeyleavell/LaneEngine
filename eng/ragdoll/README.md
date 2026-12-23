# eng.ragdoll

A character as rigid bodies made from its skeleton: it falls, is moved by a hit while it walks on, and
gets up again. On top of [eng.physics](../physics/README.md) and [eng.anim](../anim/README.md).

A game with a scene does not start here: give the character a Ragdoll component
([eng.scene](../scene/README.md#ragdolls)) and use the [stage](../physics/README.md#scenes-and-games).
[Parade](../../samples/games/parade/README.md) shows all of it.

```lane
let (form, ok) = ragdoll.make_form(&lib, model, skin, &options);   // once a skeleton
ragdoll.fall(&world, &form, &r, &before, &now, dt, &who);          // two poses a step apart
ragdoll.hit(&world, &form, &r, part, impulse, point);              // kg m/s
ragdoll.advance(&world, &form, &r, dt);                            // before each physics.step
let n = ragdoll.rows(&world, &form, &r, root, alpha, out);         // for eng.anim: joints to hold
```

## The form

`make_form` looks for a person among the joints: 16 parts (pelvis, belly, chest, head, and on each side
arm, forearm, hand, thigh, shin, foot). It finds them by name with [eng.anim](../anim/README.md)'s list
(Mixamo, Unreal, Blender and others). A skeleton without hands or a belly gets fewer parts.

- **Shape:** as long as the bone, as thick as people of that build are. **Weight:** a person's shares.
- **Limits** are those of the joint of a person, counted from the way the limbs point. A T-pose and an
  A-pose come out the same.
- Joints between (collarbones, the neck) go with the part above them.
- `Options` changes it: `scale`, `mass`, `thickness`, `looseness`, `strength`, and by role `thicker` and
  `looser` (0.2 is a fifth more). The scene's component has the whole-body ones; by role is for code.

## What it does

| | |
|---|---|
| `fall` | All of it goes limp, from the pose it has and at the speed it had. No pop. Its joints are braked by `Who.stiffness` of its muscles |
| `flinch` | Only the parts under one (`parts_under`) are let go. `follow`, each step, moves the rest with the pose and pulls these along with muscles, and after the seconds given they fade back |
| `hit` | Pushes a part. What it can't take (more than 8 m/s of its own weight) goes on to the part above and then to the whole body, so 170 kg m/s on a wrist fells the person and does not tear at the arm |
| `lying` | Where, which way, face up or down, how fast, asleep: to choose a clip to get up by |
| `rise` | The bodies go; the pose it lay in fades into the clip |
| `part_on_ray`, `nearest_part`, `part_at` | Which part a shot, a blow or a touching body meets |

- **On screen** it is rows of held joints ([eng.anim](../anim/README.md#joints-held-from-outside)), about 20
  a character. The GPU still poses it.
- **State:** a `Ragdoll` has no pointers. Saved with the world it goes on to the same bits.
- **For a network:** `pack` is 76 bytes, enough to show it; `blend_packets` goes between two. The
  receiver needs no bodies. It is a picture, not the simulation's state.

## Limits

- Only what is built like a person: no tails, wings or four legs. `make_form` returns false.
- The model is scaled evenly.
- What the pose is at the fall comes from the clips. Feet placed on stairs, a turned head and a hand put on a
  gun (IK) are not in it: at the fall those limbs move by as much as the IK did, in one frame.
- A part pulled along by muscles strays farther from its joint than Jolt's does: see the
  [benchmark](../physics/README.md#against-jolt-physics).
- `rise` fades to the clip through the air. It does not look for room: someone who lay under a
  table gets up through it.
