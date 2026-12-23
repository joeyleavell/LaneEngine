# Networking: design

Status: **approved** (2026-12-22), with the recommended answer to all seven decisions, plus several packets a send ([below](#more-than-one-packet)). **Milestones 1 and 2 are done**; [Milestones](#milestones) says what changed on the way.

The server runs the game. At a fixed rate it writes the state once and sends every player a copy in one UDP packet. Players send their commands at a fixed rate. Playing solo is the same server and client in one process, joined by memory instead of a socket.

## Decisions

All answered as recommended.

| # | Question | Answer |
|---|---|---|
| 1 | What is multiplayer Breach? | **Co-op against the drones, up to 8 players**, no friendly fire. A dead player comes back after 5 s; when everyone is down, the run restarts. Other players are drawn as a simple figure with a rifle, since Breach has no character model. |
| 2 | Who owns a player's aim? | **The client.** It sends where it looks (absolute angles), not mouse movement, so the view turns instantly and a lost packet cannot leave the aim off. |
| 3 | One function that both writes and reads the state, or two? | **One.** The order of fields can then never differ between the two ends. |
| 4 | Resend one-off events until acknowledged? | **No, leave it out.** Counters and a short list of recent events in the state do the job ([Events](#events)). |
| 5 | A small private part per player in each state packet, beside the shared state? | **Yes.** Prediction needs about 81 bytes that only their owner uses. Sent to all 16 players, they would be 1,296 bytes and not fit. |
| 6 | Encryption: our own handshake, or a published one? | **A published one, Noise NK**, on Windows' own ciphers. Our own part is only the packet layout. |
| 7 | How do people join before encryption exists? | **Only from the same PC.** Until milestone 5 the socket accepts nothing but 127.0.0.1, LAN included. After it, players join with a link that contains the server's key. |

## Where I differ from the proposal

- **Mouse movement must not cross the network** (decision 2). `Input.look` is relative, so one lost step would turn the server's player differently for good.
- **No acknowledged events** (4). They also fight the "same body for everyone" rule, because each player would be waiting for different events.
- **A private part per player** (5). The shared body is still written once and is still identical for everyone.
- **Not our own handshake** (6). Our own packet layout is fine; our own key exchange is where home-made protocols usually break.
- **Breach fits at 16 players, but only with care** ([Breach's state](#does-breach-fit)). I would ship it at 8 and keep 16 as the engine's test target.

## The contract

A networked game gives its host a `Net`. The host then makes the game **more than once from the same `make`**: one instance is the server and only steps; each other instance is a client and only reads and presents. Both use the game's own `State` struct, so the drawing code looks the same as today.

```lane
// eng/game/net.lane
pub struct Net
{
    seats: u32 = 0,                                  // most players, at most 16
    command_bytes: u32 = 0,                          // a command's exact size, at most 24

    command: fn (*void, Input, *net.Stream) = null,  // client, each step: keys and mouse into a command
    step: fn (*void, []const Seat) = null,           // server, each step: every seat's command
    state: fn (*void, *net.Stream) = null,           // server writes, client reads: the shared state

    send_every: u32 = 2,                             // steps between sends (2: 60 a second)
    packets: u32 = 1,                                // packets a send, at most 4; Stream.part says which
    per_seat: bool = false,                          // write `state` once per player; Stream.seat says whose
    own: fn (*void, u32, *net.Stream) = null,        // both: what only this seat's player needs
    predict: fn (*void, u32, []const Seat) = null,   // client: steps of its own player, ahead of the server
}

// One player's place in a server, as a step sees it.
pub struct Seat
{
    here: bool,         // someone plays it; false for at least one step between two players
    late: bool,         // no new command came in time: this is the last one again (ignore its presses)
    command: []u8,      // what the client's `command` wrote; game.read_command opens it
    name: []const u8,   // given when joining, at most 24 bytes
    shown: f32,         // the server tick this player was looking at (for lag compensation)
}
```

`Game` gains `net: *Net = null`, and `Frame` gains `seat`, the player this client is. A game gives either `Game.step` (as today) or `net`; hosts refuse both or neither. There are no join and leave callbacks: a game compares `seat.here` with its own state.

In use (this pattern compiles and passes a test in my scratch folder):

```lane
fn state(p: *void, s: *net.Stream)
{
    let a = me(p);
    for (i in 0..MAX_PLAYERS)
    {
        let m = &a.men[i];
        net.flag(s, &m.here);
        if (!m.here) { continue; }
        net.vec(s, &m.feet, -32.0, 32.0, 16);       // range and bits: 1 mm steps
        net.real(s, &m.health, 0.0, 500.0, 9);
    }
    net.int(s, &a.drone_count, 0, MAX_DRONES);      // never read as more than MAX_DRONES
    for (i in 0..a.drone_count) { drone_fields(&a.drones[i], s); }
}
```

**Why reading works like stepping.** A client's `state` first keeps what it had as "previous", then overwrites it, exactly as Breach's step does today. `Frame.alpha` then means "between the last two states". The blending code in Breach, Stroll and Seam Ripper keeps its shape.

`Stream` also tells `state` the server's tick, and on reading whether this is the client's `first` state. Then there is nothing to blend from, and what the counters count happened before it came.

**The host's side** is one `Session`, used by the editor and the player in place of their two copies of the step loop. It holds a server, no server (joined elsewhere) or a server with local clients, plus remote players. Solo, hosting for friends and a dedicated server are the same code with different counts.

### Solo play

- **A game with `net`** goes through the same packets in memory, unencrypted, every step. A field you forget to send is missing in solo play at once. A state that is too big stops Play with its size in the message.
- **A game without `net`** is one instance that steps and draws, exactly as today: no packets, no size limit.
- **No added delay either way:** input, command, server step, state and draw all happen in the same frame.

Writing plus reading a full 16-player state took 75 µs in an unoptimized build. At 120 steps a second that is under 1% of the time.

### Events

- **Counters:** "shots fired: 17" was 15, so two shots happened. This covers most sounds, flashes and hit markers.
- **Recent events:** when details matter (where a shot landed), the state carries the last few with a running number. Clients show the numbers they have not shown yet.
- **Anything that must never be lost** (score, death, a door) is state, not an event.

## Packets

One packet per send, at most 1,200 bytes, never fragmented. Every packet after joining looks like this:

| Bytes | Part |
|---|---|
| 1 | Kind |
| 7 | Packet number: only goes up. Used for encryption, replay protection and measuring loss |
| 16 | Header (below), encrypted |
| up to 1,160 | Body, encrypted |
| 16 | Authentication tag |

Kind, number and tag are the 24 bytes of overhead.

| Server to player: header | Bytes | | Player to server: header | Bytes |
|---|---|---|---|---|
| Server tick of this state | 4 | | Number of the newest command | 4 |
| Your last command it used | 4 | | Server tick being shown, with fraction | 5 |
| Newest packet it got from you | 2 | | How many commands follow | 1 |
| How long ago that was | 2 | | Newest packet it got from the server | 2 |
| Your commands still waiting | 1 | | How long ago that was | 2 |
| Your seat | 1 | | Flags (leaving), spare | 2 |
| Length of the private part | 1 | | | |
| Flags (paused, closing) | 1 | | | |
| **Total** | **16** | | **Total** | **16** |

- **Server body:** the private part (`own`), then the shared state. A state older than what is on screen is dropped.
- **Player body:** the last 8 commands. At 8 bytes each (Breach) the whole packet is 104 bytes. Each command is sent in 4 packets, so it is lost only if 4 in a row are.
- **Missing commands:** the server repeats the last one and marks it `late`. When the missing ones arrive, it uses them in order, one a step. Nobody can move faster by sending more.
- **Ping** comes from "newest packet" and "how long ago"; **loss** from gaps in packet numbers.
- **A state that does not fit** is the game's to split ([below](#more-than-one-packet)). `game_state` shows the current and largest size.

### More than one packet

The game decides what goes in which packet, because only it knows what matters every time. The engine gives it slots and enforces the limit.

- **Splitting:** with `packets` at 2, `state` is called twice a send, with `Stream.part` 0 and 1. Each packet must make sense when the other is lost. They are never slices of one state: at 2% loss, a state cut into 3 slices would be lost 6% of the time.
- **Taking turns:** the game writes a different group each send, picked by `Stream.tick`. It costs no bandwidth, but a thing sent every fourth time arrives 15 times a second and needs about 67 ms of blending. It suits scores and slow or distant things.
- **The ceiling** is players × rate × packets × 1,200 bytes: 16 players at 60 a second are 9.4 Mbps with one packet and 18.9 with two. So take turns first, and split when things need the full rate.
- There is no automatic priority system. If games end up writing the same turn-taking, it becomes a helper then.

### Bandwidth

Server upload in Mbps, counting 28 bytes of IP and UDP header per packet:

| Players | Full packets, 30/s | **Full packets, 60/s** | Full packets, 120/s | Breach, 60/s, busy moment |
|---|---|---|---|---|
| 2 | 0.59 | **1.18** | 2.36 | 0.39 |
| 4 | 1.18 | **2.36** | 4.72 | 1.17 |
| 8 | 2.36 | **4.72** | 9.43 | 3.47 |
| 16 | 4.72 | **9.43** | 18.86 | 8.71 |

The bold column is the hard ceiling at the default rate. Each Breach player uploads 0.06 Mbps, so a 16-player server receives about 1 Mbps.

### Does Breach fit?

Yes. I wrote its state with a trial version of `net.Stream` and counted:

| Players | Drones | Bolts | Recent shots | Shared state, bytes | With private part, header and tag |
|---|---|---|---|---|---|
| 1 | 8 | 7 | 3 | 217 | 338 of 1,200 |
| 2 | 8 | 7 | 6 | 255 | 376 |
| 4 | 16 | 11 | 12 | 460 | 581 |
| 8 | 24 | 16 | 24 | 754 | 875 |
| 16 | 32 | 16 | 20 | 985 | 1,106 |

- **Bolt counts are measured:** I ran today's Breach for two minutes with 8, 16 and 32 drones that never die, firing at their fastest. At most 7, 11 and 16 bolts were in the air. That was with one player to shoot at; milestone 3 measures it again with more.
- **16 players needed two economies.** The first version was 1,144 bytes before the private part, 1,265 in all. Now scores, kills and hits go out for one player per packet, and at most 20 recent shots are kept.
- **Rigid bodies are not sent yet.** How they would be is in [eng.physics](../../eng/physics/README.md#what-comes-next-fits-here): places and speeds from the server, about 20 bytes a body awake and a bit asleep, and a client that steps only what its player touches.
- **Not sent:** sparks, tracers, bullet holes, bob, sway and recoil of the rifle model. Each client makes its own from the counters.

## Timing

Three small adjustments, all by the engine:

- **Showing the world:** a client shows the state slightly in the past, so there are always two states to blend between. The delay is one send interval (16.7 ms) plus the jitter it measures (at least 4 ms), and one more interval when over 1% of packets are lost. The clock corrects itself by at most 2% speed.
- **Command buffer:** the server aims to have 1 command waiting, plus enough for the measured jitter. It reports the number in every packet, and the client runs its steps up to 1% faster or slower to match.
- **If no state arrives:** the picture holds still. It does not guess ahead. After 5 s without a packet the connection ends.

Average delay added on top of a frame, in ms:

| | Solo | LAN (1 ms ping) | Internet (40 ms ping, 5 ms jitter) |
|---|---|---|---|
| **Turning the view** | 0 | 0 | 0 |
| **Seeing the world:** wait for the next send | 0 | 4 | 4 |
| half the ping | 0 | 0.5 | 20 |
| blending delay | 0 | 21 | 22 |
| *Total* | **0** | **about 25** | **about 46** |
| **My own move or shot, before prediction:** wait to send | 0 | 4 | 4 |
| half the ping | 0 | 0.5 | 20 |
| command buffer | 0 | 12 | 13 |
| then seeing the result (total above) | 0 | 25 | 46 |
| *Total* | **0** | **about 42** | **about 83** |
| **My own move, with prediction** | 0 | 0 | 0 |

**Prediction (milestone 4)** needs no state copying. When a packet arrives, `own` overwrites my player with the server's version, then `predict` runs again for each command the server has not used yet. Small corrections are smoothed over about 100 ms. The server is always right, so two PCs never need identical floating-point results.

**Lag compensation** (hitting what you saw, not where it is now) can come later without changing the contract: `Seat.shown` says which moment the player was looking at, and the game keeps its own short history. The engine limits it to the last 250 ms.

## What changes in the code

| Part | Change |
|---|---|
| Arena, Spin, Stroll, Prism Relay, Lantern Run, Seam Ripper, Carry the Day, the project template | **No source change**, only a rebuild (hosts already rebuild a game when the interface changes) |
| The game being built now in `samples/games` | None. To become multiplayer later, it follows Breach's steps below |
| `eng/net` (new) | Stream, packets, connections, the memory pipe, the fake network, the UDP socket, encryption. Knows nothing about games |
| `eng/game` | `Net`, `Seat`, `Session`. `GAME_API` goes up |
| Step reload | Replaces `Game.step`, or `Net.step` and `Net.predict` together. `STEP_API` goes up. `state` and `command` stay with the loaded game, as `pose` does now |
| Replays | The **server** is recorded: who was in each seat, their command and the digest, per step. The file format stays: a record is 5 bytes and a command per seat. Today's files still play |
| Editor and player | Both use `Session`. Command-line options below |

**Breach** is the real work:

1. Its single player becomes an array of players.
2. Drones choose a target.
3. Dying no longer resets the whole game.
4. Sparks, tracers, bullet holes and sounds move from the step to the client.
5. The aim moves into the command.

### The editor

- Play runs the server and 1 to 4 clients in the editor's process. One client is shown and has the keyboard and mouse; a **Player** picker switches. The others keep running with no input, or with a tool's.
- **Open another window** starts the player program and joins it to the editor's server over 127.0.0.1, to see two players side by side.
- **Connection** picks the fake network: Perfect, Good, Poor, Terrible.
- `play_step`, `game_state` and `screenshot` take a `player`; `game_state` can also show the server. An agent can then play both sides of a match and compare what each sees.
- Showing two clients inside one viewport is left out: it needs a second scene and a second renderer view.

### A server without a window

```
breach.exe --server [--port 27960] [--listen this-pc|network]
breach.exe --join ADDRESS
```

It loads the scene and the game, but no renderer, sound or window, as `--ticks` runs do today. It listens to this PC only unless `--listen network` is given. It never changes the firewall; Windows may show its own prompt. It runs on Windows only, like the engine. **Hosting from home needs the router to forward the port**: there is no relay server in this design.

## Hostile packets

- **Reading cannot go wrong.** A read past the end gives zero and marks the packet bad. Every number has a range and every list a maximum. NaN and infinity are refused. In the trial, 200,000 random packets gave no value out of range.
- **A bad packet ends that connection**, with the reason in the log. The other players do not notice.
- **Limits per player:** at most twice the expected packets a second, 16 waiting commands, one command used per step.
- **Limits per step:** a fixed number of packets is read, so a flood cannot stall the game.
- **Unknown addresses** can only ask to join.
- **A fuzz test runs for every networked game:** random, cut short and bit-flipped packets into its `state`, `own` and `step`.

This does not stop aimbots. `per_seat` lets a game hide what a player should not know, at the cost of writing the state once per player.

## Encryption and joining

**Ciphers** come from Windows (`bcrypt.dll`): X25519 for keys, AES-256-GCM for packets. On this PC, sealing a full packet took 0.9 µs, so 16 players at 60 a second cost under 1 ms of CPU a second. Letting one player in takes 0.8 ms.

**The handshake is Noise NK**, a small published pattern for exactly this case: the client already knows the server's public key and the server does not know the client.

| Step | Packet | Size |
|---|---|---|
| 1 | Client: "hello", padded | 1,200 |
| 2 | Server: a cookie tied to the client's address. It stores nothing | 29 |
| 3 | Client: cookie, its one-time key, and (encrypted) name, game build, scene | 1,200 |
| 4 | Server: its one-time key, and (encrypted) seat or the reason for refusing | 59 |

Each side repeats its packet every 250 ms and gives up after 10 s.

- **The right server:** the join link holds the server's address and public key, such as `lane://203.0.113.5:27960/<43 characters>`. Only the server with the matching private key can answer. The key is made on the server's first start and kept in the user's own folder (`%APPDATA%\LaneEngine\server.key`).
- **Spoofed requests:** the server's answer is always smaller than the request, and it does no costly work before the cookie comes back. It is useless for amplifying an attack.
- **Repeated packets:** each number is accepted once, within a window of the last 64.
- **Nonces:** the packet number, with a separate key for each direction, so none is ever used twice. New one-time keys for every connection keep old recordings unreadable if the server's key leaks later.
- **Different builds or scenes** are refused at step 4, with a message that says which.

Anyone with the link can join. Before internet play I would want someone other than me to review this part.

## Testing

**The fake network** sits between packets and the pipe or socket. It adds delay, jitter, loss, duplicates and reordering from a seed, on simulated time. So `lane test eng/net` runs a server and clients in one process, faster than real time, with the same result every run. The same settings work in the editor and as `--net-lag 80 --net-loss 5`.

## Milestones

| | What | Done when |
|---|---|---|
| 1, **done** | `Net`, `Seat`, `net.Stream`, `Session`; both hosts use it | Every sample's digests and old replays match today's |
| 2, **done** | Breach split into server and client, solo through memory packets | It plays as now: the feel and smoothness scripts give the same numbers, and no added delay |
| 3, **done** | UDP on this PC, fake network, `--server`, several clients in the editor | Two players finish a wave at 80 ms and 5% loss; fuzz tests pass; 16 scripted players stay under the bandwidth ceiling |
| 4, **done** | Prediction | Moving and shooting feel immediate at 80 ms, with no visible snapping |
| 5, **done** | Encryption, join links, play beyond this PC | Noise's published test vectors pass; replayed, altered and spoofed packets are refused |

**Milestone 1 as built** ([eng/net](../../eng/net/README.md), [eng/game](../../eng/game/README.md#more-than-one-player)): all eight samples gave the same digests for 3,000 steps with and without input, and recordings made before it replay. The parts for later milestones are `send_every` and `predict`, which nothing reads yet.

**Milestone 2 as built** ([Breach](../../samples/games/breach/README.md#several-players)):

- **It plays as before.** The feel script prints the same text, digit for digit. In the simulated 165 Hz test the camera and rifle move as evenly as before (0.23% and 1.2 mm). Standing still for 400 s under 8 drones takes 997 hits in both.
- **Size:** at most 248 bytes alone. The fullest possible yard is 1,143 of 1,160 bytes, so 8 players never need a second packet. For that, bolts are capped at 32 (16 was the most ever seen).
- **Kept recoil** is the server's, sent apart from the player's own aim. Otherwise the two would both be turning one number, and a late packet would throw the aim off.
- **Old Breach recordings do not play any more**, since its step changed. Other games' do.

**Milestone 3 as built** ([lines](../../eng/net/README.md#lines), [sessions](../../eng/game/README.md#more-than-one-player), [tools](../../tools/mcp/README.md#playing-the-game)):

- **Two players finish wave 1 at 80 ms and 5% loss**, as a test and in the editor. Each aims with what their own screen shows. The ping is 97 ms, because packets wait for the next step at both ends. The picture is 42 ms behind the newest state, and 5 to 7 commands of 977 came too late.
- **Bandwidth:** 16 scripted players with full packets on that line stay within 1.15 MB/s in all (9.2 Mbps). This is a test of the packets, not of a 16-player game. Breach with 8 real players over UDP sent each 20 KB/s (1.3 Mbps in all) and got 6 KB/s from each. They only walked about, so a hard fight costs more; the ceiling for 8 is 4.7 Mbps.
- **Fuzzing:** random, cut and altered packets to both ends, and nonsense commands to Breach. Only the sender's own line ends.

What differs from the text above:

- The command buffer has no target worked out from jitter. A late command makes it one longer by itself, and the client only ever runs slower, to shorten it.
- Commands go out every second step, whatever the state's rate is.
- A different build and a different scene get one message, since both show as the same mismatch.
- I did not count bolts again with more players. The cap of 32 keeps the packet small enough whatever the count.

**Milestone 4 as built** ([how a game does it](../../eng/game/README.md#ahead-of-the-server)), measured with one scripted player who walks, turns, jumps and fires:

| | Alone | Poor, before | Poor | Terrible |
|---|---|---|---|---|
| Key to moving, trigger to flash | same step | 150 ms | same step | same step |
| Most the eye moves in a step beyond its speed | 0 | not measured | 1.8 mm | 6.2 mm |
| Shots and footsteps heard, of those made | all, once | all, once | all, once | all, once |
| Where both ends have the player at rest | same | same | same | same |

- **On a poor line the walk is the one alone, to the millimetre.** In a window joined over UDP the camera's speed strays from the steps' by 0.4% (0.35% alone).
- **Corrections** come from commands that arrive too late, about 5 cm each, and fade over a tenth of a second.
- **Solo play is unchanged:** the feel script prints the same text.
- **`predict` takes a list**, not one step: the new command, or all the unused ones after an answer. The game then knows when an answer is worked through.
- **`Frame.own_alpha`** is new, since a player's own steps and the world now run on two clocks.
- **Hits are still the server's word.** Without lag compensation, a player at 80 ms must lead a moving drone by about 0.15 s more than alone.

**Milestone 5 as built** ([joining and encryption](../../eng/net/README.md#joining-and-encryption), [playing from other PCs](../../eng/player/README.md)):

- **Published values:** both handshake messages and the four packets after them match Noise's test vector for `Noise_NK_25519_AESGCM_SHA256` byte for byte, and X25519 matches RFC 7748.
- **Attacks, as tests:** repeated packets, every byte altered in turn, packets in another's name, a stolen cookie, a join packet sent again later, another server's key, and someone reading along. None gets a seat, moves a player or ends a line. Fuzzing now seals its nonsense as a real player would, so it still reaches the readers.
- **Network:** a server opened to the network was joined at this PC's network address, from this same PC. **A second PC, a router and the internet are untried.**

- **Reviewed** by a second AI agent that had not written it. It found no way to read packets, take a seat over or write out of bounds, but several ways to disturb a server, the worst a small flood of empty packets that stopped it. Those are fixed and tested. No person has reviewed it.

What differs from the text above:

- **The key is not beside the game,** since a game's folder gets zipped and given away.
- **A seated player cannot be pushed out** by another join from their address. A player whose program crashed can come back from the same address once the old seat has timed out, after 5 s.
- **A join packet that someone copied** can hold a free seat for 5 s while its cookie is good (at most 20 s). Nobody can play on it, and nobody is told of it.
- **Kicking and new links** came after the milestone: the editor's Players menu has Kick and New Join Link. A `--server` without a window has neither yet. Whoever has the link can still fill the seats.
- **On one PC the address is enough,** because server and player share the user's key file.

**Left out:** IPv6, names instead of addresses in links, matchmaking, accounts, a server browser, anti-cheat, relays, voice, text chat, and carrying a match over when the host leaves.
