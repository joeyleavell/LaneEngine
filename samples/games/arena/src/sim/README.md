# Arena simulation

The public boundary is make, step(Game, Input) and reset. The editor, the player (windowed and headless) and tests call the same step at 120 Hz. Keep platform input, timing, rendering and file access outside this directory. Test with lane test sim. See [Arena](../README.md) for controls and scenario commands.

[components.lane](components.lane) defines typed gameplay settings. Each numeric field has a range, Inspector label and default. Register new component types in level.register and copy their settings in level.configure. Use typed values as uniform inputs in simulation passes. Keep schema lookups and field reflection outside the fixed step.
