# eng.table

Live gameplay storage: entities are rows of tables, one table per set of components (an archetype), one column per component field. Systems take a table's columns as plain slices into SPMD passes. Authoring data (eng.scene components and prefabs) is separate; games copy it in when they spawn. See [the gameplay handoff](../../docs/gameplay.md) and Arena's sim ([sim/game.lane](../../samples/games/arena/sim/game.lane)), which keeps its enemies and shots here.

```lane
var s = table.create(&arena, { max_entities = 4096 });
let body = table.register(Body, &s, "body");              // any struct; a column per field
let state = table.register(EnemyState, &s, "enemy");
let enemies = table.make_table(&s, table.bit(body) | table.bit(state), 512);
let e = table.spawn(&s, enemies);                          // a zeroed row at the end
table.set(Body, &s, e, body, &b);                          // or write the columns directly
let x = table.column(f32, &s, enemies, body, 0);           // rows 0..count(&s, enemies) are live
let q = table.query(&s, table.bit(body));                  // every table with at least these components
table.destroy(&s, e);                                      // the last row moves into the hole
```

**Handles.** An Entity is a slot and a generation. A slot records the table and row of its entity; a swap-remove updates the moved entity's slot, so handles stay valid while rows move. Destroying an entity makes its handle stale (`valid` is false, every call refuses it), and a reused slot gets a new generation.

**Columns.** Each column is a typed slice of the table's capacity (`column(T, ...)` checks T's size). Columns live in the store's own arena, each starting on a 64-byte boundary (ALIGN), so SIMD loads are aligned and rows never share a column's cache line with another column. Capacity is fixed when the table is made; spawn returns NO_ENTITY when it is full.

**Structural changes.** spawn and destroy are immediate and belong between passes. Inside a pass (or a scalar loop that must not move rows) record them in a Commands buffer: `defer_destroy`, `defer_spawn`, then `commit`, which destroys in record order (stale and repeated handles are skipped, so two hits that both kill one target destroy it once) and then spawns in record order, giving their entities in `made`. Events (`events`, `event`) record source, target and amount in order for a consumer to apply between passes.

Reflection and name lookups (register, id, component_named, column_index) are setup work: resolve columns once and keep them out of SPMD passes. set and get copy field by field and suit spawning, not inner loops.

Limits: 64 component types, 32 tables, 512 columns. Run lane test eng/table.
