# Arena simulation

The public boundary is make, step(Game, Input) and reset. All three hosts call the same step at 120 Hz. Keep platform input, timing, rendering and file access outside this directory. Test with lane test games/arena/sim. See [Arena](../README.md) for controls and scenario commands.
