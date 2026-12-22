# eng.net

What games send between players. Today that is the packet's contents, [stream.lane](stream.lane); connections, sockets and encryption come with later milestones of [the design](../../docs/networking/DESIGN.md). It knows nothing about games: [eng.game](../game/README.md#more-than-one-player) uses it.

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

Run `lane test eng/net`.
