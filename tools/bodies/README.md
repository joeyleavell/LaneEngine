# Bodies

[eng/game/bodies.lane](../../eng/game/bodies.lane), the game of projects that have none, as a DLL for
the editor: a scene with [rigid bodies](../../eng/scene/README.md#rigid-bodies) then plays without any
code. The editor builds it (`lane request build`, here) and loads it the first time it is needed.

It is not compiled into the editor because the editor is close to what one Lane program may hold
(4,096 functions in a development build). The player has room, and does compile it in.
