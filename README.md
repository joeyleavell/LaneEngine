# LaneEngine

A game engine written in [Lane](../Lane). The design is `../Lane/spec/engine.md`.

```
eng/        engine modules (platform, core, gfx, render, sim)
samples/    one project per prototype milestone (p0, p1, ...)
tools/      asset baker and other offline tools
```

Build with `..\Lane\bin\lane.exe build <project dir>`.

The pre-commit hook in `.githooks` runs `lane fmt` on the staged `.lane` files (Lane's canonical
layout) and stages the result. Turn it on in a clone with `git config core.hooksPath .githooks`.
