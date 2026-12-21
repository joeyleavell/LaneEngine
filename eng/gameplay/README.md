# eng.gameplay

Fixed simulation rate and dense planar motion tables for Lane games. See [the gameplay handoff](../../docs/gameplay.md) and [Arena](../../samples/games/arena/README.md).

Allocate a Motion once with make(arena, capacity). The live prefix of each x, y, vx and vy column has count elements. spawn returns a transient row or NONE on overflow. erase swaps the last row into the hole and returns the old last index, or NONE for an invalid row. Apply that swap to any side columns. Rows are invalid as persistent IDs. Clear count to reuse storage on reset.

Set velocities in units per second, call advance once per HZ step, and keep structural changes outside SPMD passes. nearest scans the live rows within an inclusive nonnegative radius, returning NONE on a miss and the lowest row on a tie. The scan is linear. Use it for occasional queries and small batches.

Run lane test eng/gameplay. Inspect lane explain eng/gameplay integrate and closest for contiguous accesses.

A Motion can also view columns of an eng.table table (Arena does this): then spawn and erase rows through the table and keep count in step with it; spawn and erase here only touch the four motion columns.
