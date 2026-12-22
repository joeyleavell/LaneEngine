# eng.replay

Fixed-step replays for Lane games. See [the gameplay handoff](../../docs/gameplay.md) and [Arena](../../samples/games/arena/README.md).

A Recording holds what a run started from (seed, a scene identity chosen by the game, and build_id) and, per tick, a fixed-size input record and a 64-bit digest of the state that tick produced. The game chooses the input encoding and the digest; Arena's are encode_input, decode_input and digest in games/arena/sim. Call record after each step. To replay, make a fresh game from the recorded seed, step input_at(r, t) for each t and compare with check(r, t, digest). The first false is the first step that diverged: digests are kept for every tick, so no search is needed.

Hashes are FNV-1a over bytes (hash_bytes, hash_u32, hash_f32, hash_f32s). Floats hash by bits, so -0.0 and 0.0 differ. hash_file hashes a file. build_id hashes the running executable's size and modification time, so a rebuilt game reports a different build and its replays may legitimately diverge. (Hashing its contents took seconds under lane test.) arena.exe uses the scene file's hash as the scene identity; the editor uses the digest of the game state when Play starts, which also covers unsaved edits.

Files are little-endian: a 48-byte header (magic LANEPRY1, seed, input size, tick count, scene, build), the inputs, then the digests. A networked game's record is its server's seats (eng.game's session.lane). A 30-minute 120 Hz recording of 9-byte inputs is about 3.7 MB. decode rejects a wrong magic, an input size over MAX_INPUT and a length that does not match.

copy moves a recording into another's buffers, and load_into reads a file into existing buffers using an arena only for scratch. hash_file, save and load_into give back their scratch memory zeroed, as mem.alloc promises. Run lane test eng/replay.
