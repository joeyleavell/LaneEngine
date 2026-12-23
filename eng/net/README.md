# eng.net

What games send between players: the packet's contents ([stream.lane](stream.lane)) and the lines they go over ([below](#lines)). Everything that leaves the process is [encrypted](#joining-and-encryption). The reasons are in [the design](../../docs/networking/DESIGN.md). It knows nothing about games: [eng.game](../game/README.md#more-than-one-player) uses it.

A `Stream` writes or reads a packet, bit by bit. One function describes the packet for both, so the two ends cannot disagree about the order of its fields:

~~~lane
fn drone(d: *Drone, s: *net.Stream)
{
    net.int(s, &d.id, 0, 255);                // 8 bits
    net.vec(s, &d.at, -32.0, 32.0, 14);       // 42 bits, 4 mm steps
    net.real(s, &d.hp, 0.0, 1.0, 6);
    net.flag(s, &d.charging);
}

net.int(s, &a.count, 0, MAX_DRONES);          // a list: its count, then its rows
for (i in 0..a.count) { drone(&a.drones[i], s); }
~~~

| Function | Sends |
|---|---|
| `flag` | A bool, 1 bit |
| `int(lo, hi)` | A whole number, in as few bits as the range takes |
| `real`, `vec2`, `vec` `(lo, hi, bits)` | Numbers in a range, brought into it when outside. A range around zero keeps 0 exactly |
| `angle(bits)` | Radians, any number of turns, read as -pi to pi |
| `exact`, `exact2`, `exact3` | All 32 bits, for state that goes on being stepped from |
| `bits(n)` | The low n bits of a u32: buttons, a random generator's state |

**Reading trusts nothing.** Whatever the bytes are, every value is inside its range, a list is never longer than its maximum, and NaN and infinity never come out. `fault` keeps the first thing that was wrong; the rest of a short packet reads as each range's low end.

**Writing says when it does not fit.** Past the packet's end nothing is written, but `used` goes on counting, so a host can say how big the packet wanted to be. `room` is what is left, for games that fill packets by priority. An `int` outside its range is a fault to write, since a reader would then look for the wrong number of rows.

Fields read only sometimes may depend only on what was read before them (`if (m.here) { ... }` after `flag(s, &m.here)`), never on something only one end knows.

## Lines

A `Server` has seats; a `Client` asks for one and plays on it. Both send on a `Port`, which is a place in this process (`Air`) or a UDP socket. eng.net moves bytes, times them and counts them; what they mean is the host's ([eng.game's online.lane](../game/online.lane)).

- **Commands** go up every second step, each packet with the last 8, so a lost one is in the next. The server uses one a step. When one is missing it uses the last again (`late`), which leaves one more waiting afterwards: a bad line grows its own buffer. The client shrinks it again by running 1% slower (5% when it is far too long).
- **Answers:** what a state says of the player's own part is handed over as soon as it arrives (`client_answer`), with how many commands the server had not used (`client_unused`), so a game can [run ahead](../game/README.md#ahead-of-the-server).
- **States** come down at the game's rate. The client shows them a little late, by one send plus nearly all of the jitter it measures, so there are two to blend between. Its clock moves by at most 2%, and never back. When nothing comes the picture holds still.
- **Silence** for 5 s ends a line. A paused game goes on sending, so nobody is dropped from it.
- **Joining** checks that both ends have the same game, the same packets, and the same build and scene. If not, the player reads why.
- **Bad packets:** one that no player sends ends that player's line and nobody else's. More than twice the normal rate is not read. Unknown addresses can only ask to join.
- **The fake network** (`Conditions`, `preset`: Good 30 ms, Poor 80 ms and 5% lost, Terrible 200 ms and 15% lost) delays, loses, repeats and reorders packets from a seed. In one process it runs on simulated time, the same every run.
- **Sockets are for this PC only** (127.0.0.1) unless `open_socket` is told `network`, and hosts do that only when a person says so. IPv4 only. Nothing here changes the firewall.

Run `lane test eng/net` (about a minute at four lane counts).

## Joining and encryption

A player joins with a link: the server's address and its public key.

```
lane://203.0.113.5:27960/<43 characters>
```

1. **Hello:** the client asks; the server sends back a cookie made for that address and remembers nothing.
2. **Join:** the client returns the cookie with a [Noise NK](https://noiseprotocol.org/noise.html) message that only the link's server can read: the name, the game, and its build and scene.
3. **Answer:** a seat or the reason for refusing, which only that server could have written. From here on both ends have keys nobody else has, new for every connection.

- **Files:** [crypto.lane](crypto.lane) calls Windows' ciphers (`bcrypt.dll`), [noise.lane](noise.lane) is the handshake and the sealing of packets, and [link.lane](link.lane) has every packet's layout.
- **Every packet is sealed** with AES-256-GCM. Its number is the cipher's nonce, so `stamp` must never give a number twice with the same keys.
- **A packet counts only once it opens.** One that was copied, altered or sent in someone's name changes nothing, not even its player's allowance. One that opens and still makes no sense ends that player's line.
- **Lines within the process** (`tie_seat`) are not sealed, and such packets are never sent to a socket or taken from one.
- **Throwing someone out:** `kick_seat` ends a player's line, tells them, and gives their address no seat until the next `make_server`. Everyone behind one router has the same address, so others there cannot join either; those who play already stay. On this PC nobody is kept out. An address is easy to change, so `change_key` is the way to keep someone out for good: links with the old key stop working.
- **Cost on this PC:** 0.9 µs to seal a full packet, 0.8 ms for the server to let someone in. It does at most two of those a step.
- **Against floods:** junk is thrown away at a glance, up to 4,096 packets a step besides the 512 worth working on. One address gets two seats at a time that nobody has played from yet, and one try with a wrong key a second. Nothing but the answer is sent to a client before it has shown to have the keys.
- **Tests:** [tests_crypto.lane](tests_crypto.lane) has the published values of RFC 7748 and Noise; [tests_attack.lane](tests_attack.lane) has what an attacker can send.
