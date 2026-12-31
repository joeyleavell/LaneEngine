# eng.game

The contract between a host and a game. A `Game` is a value: the game's own state behind a pointer and the functions a host calls on it. The host owns the frame clock, input, Play/Stop, snapshots, live tuning and replays; the game owns its components, systems and presentation. The editor ([editor/play.lane](../../editor/play.lane)) and [eng.player](../player/README.md) (a game's own executable, and the engine's player.exe) host games this way, loading the game named by the project's `editor.gameplay` setting from the project's working build.

| Function | When the host calls it |
|---|---|
| `register(state, world)` | Before loading the project's scenes: put the game's components in the world's schema (the host clears the schema first, so switching projects switches components) |
| `configure(state, world)` | Play: read the authored world and reset; "" or why not (shown in the status bar) |
| `retune(state, world)` | At a step boundary in Play, when authored data changed: take new tuning without resetting; "" or why not, and then the game is unchanged |
| `step(state, Input)` | Each fixed step (a networked game gives [`net.step`](#more-than-one-player) instead). `Input` is movement axes in screen space (`move`, WASD), the buttons pressed since the last step (`buttons`) and those held down during it (`held`): `RESTART` on R, `USE` on E, `USE_BACK` on Q, `JUMP` on Space, `PRIMARY` and `SECONDARY` on the mouse buttons; and `look`, the mouse's movement since the last step in pixels (mouse look). Games map them |
| `seed`, `ticks`, `digest`, `summary` | Replays (seed and per-tick digests), the Play clock, end-of-run reports |
| `bind_support(state, support)` | Once, before `configure` (optional): what the host lends, a [`Support`](support.lane): worker threads for physics and the data of models, for mesh colliders. Keep the pointer and hand `physics_options(support)` to [eng.physics.stage](../physics/README.md#scenes-and-games) and `nav_options(support, more)` to [eng.nav.stage](../nav/README.md#scenes-and-games). `wind_at(support, p, late)` is the air at a place as the picture has it ([eng.wind](../wind/README.md)), for sails and for sounds: a gust that goes through the grass is heard as it comes by. Only for what is shown, never in `step` |
| `reserve(state, arena, renderer)` | Once per renderer: render rows of its own, if it draws any, and the fonts and pictures of its HUD. `arena` lives as long as the game, so what `draw2d.load_type` puts in it stays good (a host of a plugin calls `reserve_drawing`, never `reserve` with scratch memory) |
| `pose(state, world)` | After the steps of a frame: write the game's state into authored entities |
| `frame(state, Frame)` | Once a frame, after its steps and before `pose` (optional): `alpha`, where the frame falls between the last two steps (0 the one before, 1 the last); `look`, the mouse movement the next step will get; the frame's `seconds`; `mouse_locked`. A frame can hold no step or several (165 Hz over 120 Hz steps holds one or none), so a game that draws between its last two steps and turns its view by the pending look is smooth at any display rate ([Breach](../../samples/games/breach/README.md#smooth-at-any-frame-rate) does) |
| `draw`, `clear`, `hud`, `view` | Presentation: its own rows, the overlay, the camera the host shows in Play (the host reads `view` after `pose`; `focus` and `f_stop` in it take over the scene's, as for aiming down sights; `sharp_near` and `sharp_far` keep everything between two distances sharp, for a whole character before a soft room) |
| `overlay(state, overlay)` | Tools: lines over the picture in Play while the editor's Navigation overlay is on ([eng.nav.draw](../nav/README.md#scenes-and-games)). null (the default): the editor draws the scene's navmesh |
| `inspect(state, values)` | Tools: named values for the editor's `game_state` (and `play_step`'s replies), so an agent playing the game sees what a player would. null (the default) for none |
| `command(state, line, answer)` | Tools: a line of text for the game (go to a scene, set a flag), from the editor's `game_command` and the player's `--command`. The answer goes in the builder; false: not understood. null (the default) for none |
| `definitions`, `sources` | Development: the file that defines its components and the systems that use each (the Inspector's links to FastIDE) |

Replays record `Input` with `encode_input` (32 bytes per step; `decode_input` reads older 24-byte and 12-byte recordings with what they lack left zero), so recordings are the host's, not a game's. Live tuning makes a Play unrepeatable from its recording, so the editor does not keep such a Play for Replay.

A game shows tools its state with a few lines (`put_number`, `put_int`, `put_bool`, `put_text`, `put_vec2`, `put_vec3`), each a JSON member of `game_state`'s `values`:

~~~lane
fn inspect(p: *const void, v: *game.Values)
{
    let s = ptr_cast(State, p);
    game.put_vec3(v, "player", s.position);
    game.put_number(v, "health", s.health);
    game.put_bool(v, "won", s.phase == .won);
}
~~~

[Step reload](reload.lane) can replace the single fixed-step callback in an opted-in editor. See [the launch instructions and contract](../../docs/gameplay.md#native-fixed-step-reload). The module must retain no jobs, callbacks or pointers into DLL data across steps. Keep the game's layout and the API version current when adding fields or systems.

([src/arena.lane](../../samples/games/arena/src/arena.lane)) adapts Arena; ([Spin](../../samples/games/spin/README.md)) is a minimal second game that keeps the host honest (its own component, posing scene entities, no render rows of its own).

## Menus, controllers and cutscenes

`Input` has the buttons of games with menus and lists, on keys and controllers alike ([devices.lane](devices.lane)); hosts read them for every game:

| Button | Keys | Controller |
|---|---|---|
| `JUMP`, `USE`, `USE_BACK` | Space, E, Q | A, X, Y |
| `PRIMARY`, `SECONDARY` | mouse buttons | right and left trigger |
| `MENU`, `MAP`, `BACK` | Escape, M, Backspace | Start, Back, B |
| `NEXT`, `PREVIOUS` | Tab, none | shoulders |
| `UP`, `DOWN`, `LEFT`, `RIGHT` | arrows | D-pad |
| `RUN` | Shift | left stick pressed |
| `NUMBER_1 << n` | 1 to 8 | none |

- The left stick is `move`, and says how fast by how far; the right one is `look`. `PAD` is held while a controller was used last: name its buttons in prompts then.
- `pointer` is where the mouse is over the view, 0 to 1 from its top left, for menus that are clicked. (0, 0) is nowhere: off the view, taken for mouse look, or a controller in use.
- `View.menu`: Escape is the game's `MENU` instead of the host's. The game then ends with `View.quit` (the player closes, the editor stops Play).
- `View.roll` and `View.exposure` are for a camera that leans or is brighter than the scene. Count `View.cuts` up when the camera jumps: the host then drops what the renderer kept of the last frames. [eng.cine](../cine/README.md) makes such cameras.

## In a headset

The player's `--vr` ([eng.player](../player/README.md#in-a-headset)) plays any game: the controllers are its gamepad (A `JUMP`, B `BACK`, X `USE`, Y `USE_BACK`, triggers, grips `PREVIOUS` and `NEXT`), the eyes are put where its camera is, upright, and its HUD hangs before the head. A game that knows about headsets ([headset.lane](headset.lane)) gets more:

- `Input.headset` has the head and both hands in the player's room (null: nobody wears one): where the palm is and points, how fast it moves, what the fingers press. Recordings made in a headset have it too.
- `View.room` says where the room's floor is in the game's world, and how it is turned; it points into the game's state. The game moves it to walk the player (`turn_room` turns them on the spot).
- `placed(input.headset, room)` is head and hands in the world.
- Someone who sits in what flies or drives pitches and rolls with it (`Room.tilt`): keep a `PilotSeat`, call `sit(&seat, input.headset)` in each step, and give `View.room` the `seat_room(&seat, eye, rotation)` of the vehicle as it is drawn. Pressing both sticks takes the seat again. [Cockpit](../../samples/games/cockpit/README.md) does that.
- `Frame.headset` is where they will be when the picture is shown: draw hands from it.

A scene without a game can be walked in: left stick moves, right stick turns, and goes up and down ([bodies.lane](bodies.lane) is the example). A networked game's commands are too small for hands yet.

## Files and saves

[files.lane](files.lane), with the `Support` a game got in `bind_support`:

- `read_project_file(support, arena, "story/party.txt")` reads a file of the project. A package has it when the project's `editor.ship` names its folder (`"ship": "story"`).
- `write_save(support, arena, "slot 1", bytes)` returns "" or why not, and `read_save(support, arena, "slot 1")` reads it back. They are in `%USERPROFILE%\Saved Games\<project>` (or the folder `LANE_SAVES` names, for tests). A save is written beside the old one and swapped in one step, so a crash never leaves half of one.

## More than one player

A networked game gives its host a [`Net`](net.lane) (`Game.net`, allocated in `make`) instead of `step`. The host then makes the game twice or more from the same `make`: one instance is the server, which only steps, and each other is a client, which only reads the state and shows it. Why it is so, and what comes next: [the design](../../docs/networking/DESIGN.md).

| `Net` | Which instance, when |
|---|---|
| `seats`, `command_bytes` | The most players (up to 16), and the size of every command (up to 24 bytes) |
| `command(state, Input, stream)` | Client, each step: the keys and the mouse into a command. Send where the player looks, not how the mouse moved |
| `step(state, seats)` | Server, each step: every seat's command. Players come and go by `Seat.here` |
| `state(state, stream)` | The server writes with it, clients read with it: what every player sees, as values, not changes ([eng.net](../net/README.md)) |
| `own(state, seat, stream)`, `predict(state, seat, commands)` | Optional: what only one player needs, and [stepping that player ahead of the server](#ahead-of-the-server) |
| `packets`, `per_seat`, `send_every` | Several packets a send; a state of its own for each player; steps between sends |

~~~lane
fn command_fields(c: *Command, s: *net.Stream)   // one function, both directions
{
    net.vec2(s, &c.move, -1.0, 1.0, 8);
    net.angle(s, &c.yaw, 16);
    net.bits(s, &c.pressed, 6);
}

fn net_step(p: *void, seats: []const game.Seat)
{
    for (i in 0..len(seats))
    {
        let m = &me(p).men[i];
        m.here = seats[i].here;
        if (!m.here) { continue; }
        var c = Command{ .. };
        var s = game.read_command(&seats[i]);
        command_fields(&c, &s);
        if (seats[i].late) { c.pressed = 0; }    // the last command again: no new presses
        ...
    }
}
~~~

- Its DLL's entry is `game.entry_net(out, make, destroy, step_layout(), net_step, null)`, with its `predict` last when it has one.
- `state` on a client first keeps what it had as its last state, as a step does; `Frame.alpha` then falls between the two. `Stream.first` says there was nothing before.
- `digest`, `ticks`, `seed` and `summary` are asked of the server; `pose`, `draw`, `hud`, `view`, `inspect` and sounds are the client's.
- Alone, everything goes through the same packets in memory within one step, so there is no added delay, and a field that was not sent is missing at once.
- Mistakes stop Play with what is wrong: a state larger than its packets, a list longer than its maximum, reading other fields than were written. `game_state` shows the state's size as `packet`.

**Hosts** step a [`Session`](session.lane), never a game: `session(client, server)` (`server_of` gives a loaded game's server), `begin` for Play, then `step` a tick; `digest`, `ticks`, `record_of` and `step_record` for replays. Games of one player run through it as they are.

### Ahead of the server

Without `predict`, a player on a line sees their own steps and shots a whole round trip late. With it they see them in the same step:

- **A new command** steps the player at once, on their own client: `predict` gets that one command.
- **Each answer** from the server is read by `own` as soon as it arrives. Then `predict` gets every command the server had not used yet, and steps them again from there. There may be none.
- **`state` still waits** for its time, so the rest of the world is shown a little in the past. `Frame.alpha` is for that, `Frame.own_alpha` for the player's own steps.
- **Alone, or on a perfect line,** the state comes within the step and `predict` is never called.

What a game needs for it:

1. One function that steps one player from a command, used by both `net.step` and `predict`. It may read the level and the tuning, but nothing only the server knows.
2. Everything that function goes on from, sent whole in `own` (`net.exact`). Then both ends agree to the last bit until something happens that only the server knew.
3. Its own handling of steps taken again: show each shot and sound once, and let a correction fade rather than jump. [Breach's view.lane](../../samples/games/breach/src/view.lane) does it with counts and one offset (`predict_steps`, `correct`).

Put `predict` in both the `Net` and `entry_net`; a host refuses a game that has it in only one.

**Several players** in one host ([online.lane](online.lane)): `make_client` makes another instance of a loaded game (4 at most), and `add_player` seats it. One is shown (`show_player`), hears and is heard, and gets the host's input; the others get what `hold_input` last gave them. Call `game.show` once a frame instead of the game's `frame`.

With `session.online = make_online(arena)`, set before `begin`:

| | |
|---|---|
| `set_conditions` | The fake network on the players here, at any time. A perfect one is no line at all: the state arrives within the step |
| `listen(port, network, key_file)` | Others may join over UDP, from this PC or with `network` from others; returns the join link. The server's key is the user's own, `%APPDATA%\LaneEngine\server.key` ([keys.lane](keys.lane)), unless a file is given. Call `attend` once a frame, paused or not |
| `kick(seat)` | Throws out a player who joined from elsewhere. They read why, and their address cannot join until the next `begin` (on this PC it can). The game only sees them leave. This is for hosts: a game has no way to ask for it yet |
| `new_link(key_file)` | While listening: a new server key, in the file too. Links given out before stop working, and who plays already goes on |
| `join(link, name)` | This session plays on a server elsewhere. On this PC the address alone does. `standing` and `parted` say how it goes; run the clock with `clock_skew` |
| `seat_state`, `line_stats` | Who sits where, their ping, loss, rates and late commands |
| `finish` | At the end of Play: the others are told, and the port closes |

Recordings hold every seat's commands as the server used them, so a Play with others replays without them.

### From a game's own menu

A host may lend a game a [`Lobby`](lobby.lane) (`Support.lobby`; the player does in a window, the editor does not and has its Players menu). The game writes a `wish` into it in a step, and the host does it between two frames:

| Wish | |
|---|---|
| `.host` | Others may join this game at `link`; with `network` from other PCs too. Only when a person chose it |
| `.join`, `.leave` | To the game at `link`, and back. One's own game stands still meanwhile and goes on where it was |
| `.copy`, `.paste` | The link to the clipboard, and from it: anything else there is refused and not shown |
| `.scene` | The program ends and starts again with `scene` (`set_lobby_scene`), for a game with several: a world is made for one. In someone else's game it joins that one again there |

`name` is who plays here, `typed` the letters typed since the game set `typed_size` to 0 (for asking a name), `why` what did not work. [Disc golf's menu.lane](../../samples/games/discgolf/src/menu.lane) uses all of it.

## Sound

A game makes sound through the `game.Audio` its host hands it once (`Game.bind_audio`, set
it in `make`; `null`, the default, is a silent game), before `configure`. Keep the pointer
in the game's state and call [sound.lane](sound.lane)'s functions with it:

~~~lane
fn bind_audio(p: *void, a: *const game.Audio) { me(p).audio = a; }

// configure: look sounds up once by project path (a missing file plays nothing)
s.shot = game.find_sound(s.audio, "assets/sounds/gunshot.wav");
// step or pose
game.play_at(s.audio, s.shot, muzzle, 1.0);                                 // a 3D one-shot
let hum = game.play_sound(s.audio, s.motor, { spatial = true, position = p, looping = true, .. });
game.move_sound(s.audio, hum, p, velocity);                                // velocity: Doppler
game.play_emitter(s.audio, door);                                           // an entity's emitter
game.set_listener(s.audio, { position = head, forward = look, .. });        // this frame only
~~~

Music (`.lmus` files, layers, changes on the beat: [eng.audio](../audio/README.md#music)) goes
through the same `Audio`:

```lane
s.tavern = game.find_music(s.audio, "assets/music/tavern.lmus");
game.play_music(s.audio, s.tavern, { fade_in = 1.0, layers = 1, .. });
game.set_music_layer(s.audio, 1, 1.0, 2.0, .bar);
game.duck_music(s.audio, 0.4, 0.3);                                  // somebody speaks
let bar = game.music_mark(s.audio, s.title, "bold");                 // for MusicParams.from
```

What a place sounds like all the time is a bed, a file of the same kind that loops under everything:

```lane
s.sea = game.find_music(s.audio, "assets/sfx/sea.lmus");
game.set_bed(s.audio, s.sea, 0.4, 3.0, 0.0);     // comes in over 3 s; again: a new volume; 0: it goes
```

Spoken lines are files of the same kind, one a line, read when they are spoken:

```lane
let line = game.speak(s.audio, "assets/voice/one.lmus", 1.0, 0.08);  // cuts the last one short
let seconds = game.speech_seconds(s.audio, line);                    // 0: no recording, only text
game.stop_speech(s.audio, 0.15);
```

A sound the host cannot load when it is looked up (the editor binds a game while its asset
database is still reading the project) comes back deferred: the host looks it up again when it
plays. One that never loads plays nothing, and the host counts it (`SoundHost.stats`: `finds`,
`unresolved`, `silent_plays`, `loudest`) and tells it once (`Resolver.warn`: the editor's status
bar and log, the player's console), with the reason: no such file, still loading, its
conversion failed, or the mixer's pool is full (`audio.Desc.max_samples`, 16.8 million samples
for all of a project's sounds together). The editor's `game_state` shows them as `sound`, with
the sounds the game looked up that have not loaded (`not_loaded`). A play before the sound is
loaded returns `NO_VOICE` and starts nothing later: a game that must hear it tries again.

Any `audio.PlayParams` work (volume, pitch, looping, group, fade-in, 3D: position, radius,
cone, Doppler; [eng.audio](../audio/README.md#3d)). Sounds are presentation: they never
change the game's state, so digests and replays do not depend on them.

The host's side is `SoundHost` (sound.lane), the same in the editor's Play and in
[eng.player](../player/README.md): `start_play` starts the scene's autoplay [sound
emitters](../scene/README.md#sound-emitters) where their entities are, `play_frame` (once a
frame, after `pose`) puts the listener at the camera the host shows (unless the game set it
that frame; its velocity from the camera's motion, a cut of more than 60 m/s counting as no
motion), moves emitters with their entities (velocity for Doppler), takes live edits (volume
and pitch at once; a new sound, loop, 3D, group, near or radius restarts the emitter) and
stops emitters whose entity or component went away, and `stop_play` fades out every voice
Play started, the game's included (50 ms). A muted host (replays, headless runs) plays
nothing. Sounds come from a `Resolver`: the editor asks its asset database (a `.wav` loaded
once per version), the player loads the project's files (cached by path). `lane test
eng/game` checks the host with a mixer and no device.

## Particles

A game makes particles through the `game.Particles` its host hands it once
(`Game.bind_particles`), with [particles.lane](particles.lane)'s functions. Effects are `.lfx`
files ([eng.particles](../particles/README.md)):

~~~lane
// bind_particles or configure: look effects up once by project path
s.hit = game.find_effect(s.fx, "assets/effects/hit.lfx");
s.smoke = game.find_effect(s.fx, "assets/effects/smoke.lfx");
// pose: a one-shot, its up turned to the surface's normal
game.burst(s.fx, s.hit, point, normal);
// pose: one that goes on and follows something
let at = particles.at(rocket);
if (!game.move_effect(s.fx, s.trail, at)) { s.trail = game.start_effect(s.fx, s.smoke, at); }
game.stop_effect(s.fx, s.trail);         // no more births; what lives goes on
game.start_particles(s.fx, s.torch);     // a scene entity's emitter
~~~

Move first and start when that fails, as above: Play, Stop and a rebuilt game end every effect,
and a handle from before then moves nothing. `burst_at` and `start_effect` take a
`particles.Placement` (rotation, size, tint, velocity, seed). There is nothing to read back, so
digests and replays do not depend on particles; in replays and headless runs the calls do
nothing. A missing file, or one that does not read, is reported once with the reason.

The host's side is `ParticleHost`, the same in the editor and in [eng.player](../player/README.md):
`particle_frame` (once a frame, after `pose`) keeps the scene's [particle
emitters](../scene/README.md#particle-emitters) at their entities and moves everything on by the
frame's seconds, and runs the [spray of a land's falls](../water/README.md#falls). `effects_changed`
reads changed files again, and `append_particle_stats` is `game_state`'s `particles`.

## Animation

The scene's [animators](../scene/README.md#animators) play one clip each with no code. To choose
clips in a game, keep an [`anim.Playback`](../anim/README.md#playback) in the game's state (it has
no pointers, so digests, replays and restarts work) and hand it over in `pose`:

~~~lane
// configure: look the clips up once, by name
s.idle = scene.find_clip(w, s.hero, "idle");
s.walk = scene.find_clip(w, s.hero, "walk");
// step: play() carries on when the clip is already playing, else fades to it
anim.play(&s.body, select(moving, s.walk, s.idle), 0.2);
s.body.speed = select(moving, speed / WALK_COVERS, 1.0);   // feet that do not slide
anim.advance(&s.body, gameplay.DT);
// pose: as far between the last two steps as everything else (Frame.alpha)
scene.set_playback(w, s.hero, anim.earlier(s.body, (1.0 - s.alpha) * gameplay.DT));
~~~

`anim.restart` plays a clip from its start, `anim.finished` says when one that does not loop is
over, `anim.weight` how far a fade is. [Stroll](../../samples/games/stroll/README.md) is this and
little else.

With more than a few clips, let a [state machine](../anim/README.md#state-machines) choose: a
`.lanim` file on the character's animator, which can be changed while the game runs. The game sets
values, and keeps an `anim.Machine` where it kept the playback:

~~~lane
// configure
s.rig = scene.find_rig(w, s.hero);          // null: it has no state machine
s.speed = anim.value_of(s.rig, "speed");
anim.begin(s.rig, &s.machine);
// step
anim.set(&s.machine, s.speed, speed);
anim.step(s.rig, &s.machine, gameplay.DT);
// pose
scene.set_machine(w, s.hero, &s.machine, (1.0 - s.alpha) * gameplay.DT);
~~~

[Parade](../../samples/games/parade/README.md) does this, for one character and for a thousand.

Footsteps, the moment a strike lands and a roll that moves the character are in that file too
([events](../anim/README.md#events-and-moving-by-the-clip)): `anim.step_told` says in the step what
its clips passed and how far they went.

So are feet on stairs and slopes, a hand kept on a weapon and a head that looks at something: name the
limbs in the file's `"ik"` and call `scene.settle_limbs` at the end of `pose`
([limbs](../scene/README.md#animators)).

A clip that goes somewhere (a walk not made "in place") can move the character, so its feet do not
slide whatever its speed. Turn on **Root motion** in its animator, and step it with
`anim.advance_moving`, which says how far the clips took it, in its own space:

~~~lane
// step, instead of anim.advance; clips: the ClipRefs find_clip gave
let by = anim.advance_moving(&s.body, s.clips[..], gameplay.DT);
s.position += scene.quat_rotate(s.rotation, by.move);   // times the entity's scale
s.rotation = scene.quat_mul(s.rotation, by.turn);
~~~

What a character holds is an entity [on one of its bones](../scene/README.md#bones), with no code;
`scene.bone_transform(w, s.hero, "RightHand")` in `pose` says where a hand is.

## Rigid bodies without a game

A project whose `.lproject` names no game still plays when its scene has [rigid bodies](../scene/README.md#rigid-bodies): [bodies.lane](bodies.lane) is that game. It steps them, and shows them from a camera that sees them all. The player has it compiled in; the editor loads it from [tools/bodies](../../tools/bodies/README.md). R starts over. A game with bodies of its own uses [eng.physics.stage](../physics/README.md#scenes-and-games) in its step, as [Tumble](../../samples/games/tumble/README.md) does.

## A game's DLL

A game is a project whose `project.lane` builds `build.dll("game", "src")`. Its root module exports one function, filled in by `entry`:

~~~lane
@export pub fn lane_game(out: *game.Module) { game.entry(out, make, destroy, step_layout(), step); }
~~~

`Module` carries the interface hash (`interface_id`, so a host refuses a game built against another engine, or against other animation tables: `scene.rigs_id`), the step API, the reload contract (`layout`) and the create, destroy and fixed-step functions. [host.lane](host.lane) loads a project's game for any host: `load_working` reads `lane-out/builds/current.json` and loads that build's `game/game.dll`. When there is no working build, or another Lane compiler made it, it first runs `lane request <project> build` with the compiler that built the host (`.compiler-path` beside the host's build), since a game must come from the host's compiler. A game that does not compile is refused with its first errors.

The editor calls a game through [eng.guard](../guard/guard.lane): a runtime error in it stops Play and is shown with its file and line, and the editor goes on. The player does not: there the error ends the program, as before.
