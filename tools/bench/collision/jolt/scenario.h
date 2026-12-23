#pragma once

#include <cstdint>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>

// ---------------------------------------------------------------------------
// The scenario file (see ../lane/scenarios.lane), shared by both Jolt harnesses.

enum Kind : uint32_t { SPONZA_RAYS = 1, MOVING_RAYS = 2, BROAD_PHASE = 3, SWEEPS = 4, OVERLAPS = 5, CHARACTERS = 6, DYNAMICS = 7, DYNAMICS_SPONZA = 8, DYNAMICS_SLEEP = 9, DYNAMICS_LAND = 10 };
enum Shp : uint32_t { SPHERE = 0, BOX = 1, CAPSULE = 2, HULL = 3 };

struct F3 { float x, y, z; };
struct BodyD { uint32_t kind; F3 pos; float rot[4]; F3 size; F3 vel; float friction, restitution; uint32_t flags; };   // flags: 1 starts asleep
struct QueryD { F3 origin; F3 dir; float max; uint32_t shape; float radius; float half; };
struct ScenarioD
{
    uint32_t kind, n, frames;
    float dt;
    std::string name;
    std::vector<BodyD> bodies;
    std::vector<QueryD> queries;
    std::vector<BodyD> walls;
};

struct Reader
{
    const std::vector<uint8_t> &b;
    size_t at = 0;
    bool ok = true;
    uint32_t u32()
    {
        if (at + 4 > b.size()) { ok = false; return 0; }
        uint32_t v;
        std::memcpy(&v, &b[at], 4);
        at += 4;
        return v;
    }
    float f32() { uint32_t u = u32(); float f; std::memcpy(&f, &u, 4); return f; }
    F3 f3() { F3 v; v.x = f32(); v.y = f32(); v.z = f32(); return v; }
    BodyD body()
    {
        BodyD d;
        d.kind = u32();
        d.pos = f3();
        for (float &q : d.rot) q = f32();
        d.size = f3();
        d.vel = f3();
        d.friction = f32();
        d.restitution = f32();
        d.flags = u32();
        return d;
    }
};

static bool load(const char *path, std::vector<F3> &tris, std::vector<ScenarioD> &out)
{
    FILE *f = std::fopen(path, "rb");
    if (!f) return false;
    std::fseek(f, 0, SEEK_END);
    long size = std::ftell(f);
    std::fseek(f, 0, SEEK_SET);
    std::vector<uint8_t> bytes((size_t)size);
    size_t got = std::fread(bytes.data(), 1, bytes.size(), f);
    std::fclose(f);
    if (got != bytes.size()) return false;
    Reader r{bytes};
    if (r.u32() != 0x4C4F434Cu || r.u32() != 1) return false;
    uint32_t nt = r.u32();
    tris.resize((size_t)nt * 3);
    for (auto &p : tris) p = r.f3();
    uint32_t count = r.u32();
    for (uint32_t k = 0; k < count; k++)
    {
        ScenarioD s;
        s.kind = r.u32();
        s.n = r.u32();
        s.frames = r.u32();
        s.dt = r.f32();
        uint32_t nl = r.u32();
        s.name.assign((const char *)&bytes[r.at], nl);
        r.at += nl;
        s.bodies.resize(r.u32());
        for (auto &b : s.bodies) b = r.body();
        s.queries.resize(r.u32());
        for (auto &q : s.queries)
        {
            q.origin = r.f3();
            q.dir = r.f3();
            q.max = r.f32();
            q.shape = r.u32();
            q.radius = r.f32();
            q.half = r.f32();
            r.u32();
        }
        s.walls.resize(r.u32());
        for (auto &w : s.walls) w = r.body();
        out.push_back(std::move(s));
    }
    return r.ok;
}
