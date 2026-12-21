// The collision benchmark's Jolt harness: the shared scenarios (written by the
// Lane harness, see ../README.md) on Jolt Physics, collision only (no
// simulation step). Writes the same JSON as the Lane harness.
//
//   jolt_bench scenarios.bin results.json [--threads N] [--only NAME]
//
// Jolt is set up as its samples and docs recommend: two broad-phase layers
// (static, moving), a MeshShape for Sponza, OptimizeBroadPhase after adding
// bodies, the NarrowPhaseQuery for queries (its NoLock form: queries run
// while nothing changes the bodies, as eng.collision's do), CharacterVirtual
// with ExtendedUpdate for characters, and JobSystemThreadPool for threads.

#include <Jolt/Jolt.h>

#include <Jolt/Core/Factory.h>
#include <Jolt/Core/JobSystemThreadPool.h>
#include <Jolt/Core/TempAllocator.h>
#include <Jolt/Physics/Body/BodyCreationSettings.h>
#include <Jolt/Physics/Character/CharacterVirtual.h>
#include <Jolt/Physics/Collision/CastResult.h>
#include <Jolt/Physics/Collision/CollideShape.h>
#include <Jolt/Physics/Collision/CollisionCollectorImpl.h>
#include <Jolt/Physics/Collision/RayCast.h>
#include <Jolt/Physics/Collision/Shape/BoxShape.h>
#include <Jolt/Physics/Collision/Shape/CapsuleShape.h>
#include <Jolt/Physics/Collision/Shape/MeshShape.h>
#include <Jolt/Physics/Collision/Shape/RotatedTranslatedShape.h>
#include <Jolt/Physics/Collision/Shape/SphereShape.h>
#include <Jolt/Physics/Collision/ShapeCast.h>
#include <Jolt/Physics/PhysicsSettings.h>
#include <Jolt/Physics/PhysicsSystem.h>
#include <Jolt/RegisterTypes.h>

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <memory>
#include <string>
#include <thread>
#include <vector>

using namespace JPH;

// ---------------------------------------------------------------------------
// The scenario file (see ../lane/scenarios.lane)

enum Kind : uint32_t { SPONZA_RAYS = 1, MOVING_RAYS = 2, BROAD_PHASE = 3, SWEEPS = 4, OVERLAPS = 5, CHARACTERS = 6 };
enum Shp : uint32_t { SPHERE = 0, BOX = 1, CAPSULE = 2 };

struct F3 { float x, y, z; };
struct BodyD { uint32_t kind; F3 pos; float rot[4]; F3 size; F3 vel; };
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
        u32(); u32(); u32();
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

// The walking velocity of character `c` in frame `f` (scenarios.lane's walk_velocity).
static F3 walk_velocity(F3 start, uint32_t c, uint32_t f)
{
    uint32_t h = c * 2654435761u + (f / 60u) * 40503u;
    h = (h ^ (h >> 15)) * 2246822519u;
    h = h ^ (h >> 13);
    float turn = float(h >> 8) / 16777216.0f * 6.2831853f * (f >= 60 ? 1.0f : 0.0f);
    float cs = std::cos(turn), sn = std::sin(turn);
    return F3{start.x * cs - start.z * sn, 0.0f, start.x * sn + start.z * cs};
}

// ---------------------------------------------------------------------------
// Layers: static and moving, as in Jolt's HelloWorld

namespace Layers { static constexpr ObjectLayer NON_MOVING = 0, MOVING = 1, NUM = 2; }
namespace BPLayers { static constexpr BroadPhaseLayer NON_MOVING(0), MOVING(1); static constexpr uint NUM = 2; }

class BPLayerInterface final : public BroadPhaseLayerInterface
{
public:
    uint GetNumBroadPhaseLayers() const override { return BPLayers::NUM; }
    BroadPhaseLayer GetBroadPhaseLayer(ObjectLayer l) const override { return l == Layers::NON_MOVING ? BPLayers::NON_MOVING : BPLayers::MOVING; }
#if defined(JPH_EXTERNAL_PROFILE) || defined(JPH_PROFILE_ENABLED)
    const char *GetBroadPhaseLayerName(BroadPhaseLayer l) const override { return l == BPLayers::NON_MOVING ? "NON_MOVING" : "MOVING"; }
#endif
};

class ObjVsBP final : public ObjectVsBroadPhaseLayerFilter
{
public:
    bool ShouldCollide(ObjectLayer, BroadPhaseLayer) const override { return true; }
};

class ObjPair final : public ObjectLayerPairFilter
{
public:
    bool ShouldCollide(ObjectLayer, ObjectLayer) const override { return true; }
};

static BPLayerInterface g_bp_layers;
static ObjVsBP g_obj_vs_bp;
static ObjPair g_obj_pair;

static Vec3 v3(F3 f) { return Vec3(f.x, f.y, f.z); }

struct World
{
    std::unique_ptr<PhysicsSystem> sys;
    std::vector<uint32_t> index_of;   // BodyID index -> scenario body index
    std::vector<BodyID> ids;
};

static std::unique_ptr<PhysicsSystem> make_system(uint32_t bodies)
{
    auto s = std::make_unique<PhysicsSystem>();
    uint32_t cap = bodies + 16;
    s->Init(cap, 0, std::max<uint32_t>(cap, 1024), std::max<uint32_t>(cap, 1024), g_bp_layers, g_obj_vs_bp, g_obj_pair);
    return s;
}

static RefConst<Shape> body_shape(const BodyD &b)
{
    if (b.kind == SPHERE) return new SphereShape(b.size.x);
    if (b.kind == BOX) return new BoxShape(Vec3(b.size.x, b.size.y, b.size.z), 0.0f);   // sharp corners, as eng.collision's boxes
    return new CapsuleShape(b.size.y, b.size.x);
}

// Bodies into a system, then the broad phase optimized (as after any big load).
static void add_bodies(World &w, const std::vector<BodyD> &bodies, bool moving)
{
    BodyInterface &bi = w.sys->GetBodyInterfaceNoLock();
    w.index_of.assign(bodies.size() + 64, UINT32_MAX);
    w.ids.resize(bodies.size());
    for (size_t i = 0; i < bodies.size(); i++)
    {
        const BodyD &b = bodies[i];
        BodyCreationSettings cs(body_shape(b), RVec3(b.pos.x, b.pos.y, b.pos.z), Quat(b.rot[0], b.rot[1], b.rot[2], b.rot[3]).Normalized(),
                                moving ? EMotionType::Kinematic : EMotionType::Static, moving ? Layers::MOVING : Layers::NON_MOVING);
        BodyID id = bi.CreateAndAddBody(cs, EActivation::DontActivate);
        w.ids[i] = id;
        if (id.GetIndex() >= w.index_of.size()) w.index_of.resize(id.GetIndex() + 1, UINT32_MAX);
        w.index_of[id.GetIndex()] = (uint32_t)i;
    }
    w.sys->OptimizeBroadPhase();
}

// ---------------------------------------------------------------------------
// Timing and threads

using Clock = std::chrono::steady_clock;
static uint64_t now_ns() { return (uint64_t)std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now().time_since_epoch()).count(); }

static const uint32_t CHUNK = 32;

// Runs f(chunk) for every chunk: in a loop, or as jobs on Jolt's pool.
// f(first, last) over ranges of the n items. Jolt's barrier holds at most
// 2048 jobs, so a batch is at most 1024 jobs: chunks of CHUNK items, larger
// when there are more than 32k.
template <typename F>
static void for_chunks(JobSystem *js, uint32_t n, F &&f)
{
    uint32_t size = std::max(CHUNK, (n + 1023) / 1024);
    uint32_t nc = (n + size - 1) / size;
    if (!js)
    {
        for (uint32_t c = 0; c < nc; c++) f(c * size, std::min(n, (c + 1) * size));
        return;
    }
    JobSystem::Barrier *barrier = js->CreateBarrier();
    for (uint32_t c = 0; c < nc; c++)
    {
        JobHandle h = js->CreateJob("chunk", Color::sGreen, [&f, c, size, n]() { f(c * size, std::min(n, (c + 1) * size)); });
        barrier->AddJob(h);
    }
    js->WaitForJobs(barrier);
    js->DestroyBarrier(barrier);
}

struct Record
{
    uint32_t phases = 1, frames = 0;
    std::vector<uint64_t> ns;
    uint64_t setup_ns = 0;
};

static TempAllocatorImpl &temp()
{
    thread_local TempAllocatorImpl t(16 * 1024 * 1024);
    return t;
}

// ---------------------------------------------------------------------------
// Scenarios

// Rays (unit direction, a distance) or sweeps (the whole motion) against
// what is in the world. hit_t: distance (rays) or fraction (sweeps); -1: none.
static void query_rows(PhysicsSystem &sys, const ScenarioD &s, uint32_t first, uint32_t last, std::vector<float> &t, std::vector<int64_t> &id,
                       const std::vector<uint32_t> *index_of, const std::vector<RefConst<Shape>> &shapes)
{
    const NarrowPhaseQuery &q = sys.GetNarrowPhaseQueryNoLock();
    for (uint32_t i = first; i < last; i++)
    {
        const QueryD &d = s.queries[i];
        if (s.kind != SWEEPS)   // rays (shape 0 is also SPHERE: the scenario's kind decides)
        {
            RRayCast ray{RVec3(d.origin.x, d.origin.y, d.origin.z), v3(d.dir) * d.max};
            RayCastSettings rs;
            rs.mBackFaceModeTriangles = EBackFaceMode::CollideWithBackFaces;   // triangles are two-sided, as in eng.collision
            rs.mTreatConvexAsSolid = true;                                     // starting inside a body is a hit at 0
            ClosestHitCollisionCollector<CastRayCollector> c;
            q.CastRay(ray, rs, c);
            if (c.HadHit())
            {
                t[i] = c.mHit.mFraction * d.max;
                id[i] = index_of ? (int64_t)(*index_of)[c.mHit.mBodyID.GetIndex()] : 0;
            }
            else { t[i] = -1.0f; id[i] = -1; }
        }
        else
        {
            const Shape *shape = shapes[d.shape == SPHERE ? 0 : 1].GetPtr();
            RShapeCast cast(shape, Vec3::sReplicate(1.0f), RMat44::sTranslation(RVec3(d.origin.x, d.origin.y, d.origin.z)), v3(d.dir));
            ShapeCastSettings ss;
            ss.mBackFaceModeTriangles = EBackFaceMode::CollideWithBackFaces;
            ss.mBackFaceModeConvex = EBackFaceMode::CollideWithBackFaces;
            ClosestHitCollisionCollector<CastShapeCollector> c;
            q.CastShape(cast, ss, RVec3::sZero(), c);
            if (c.HadHit()) { t[i] = c.mHit.mFraction; id[i] = 0; }
            else { t[i] = -1.0f; id[i] = -1; }
        }
    }
}

static Record static_queries(PhysicsSystem &sys, JobSystem *js, const ScenarioD &s, uint32_t warm, std::vector<float> &t, std::vector<int64_t> &id)
{
    Record rec;
    rec.frames = s.frames;
    uint32_t n = (uint32_t)s.queries.size();
    std::vector<RefConst<Shape>> shapes{new SphereShape(0.25f), new CapsuleShape(0.5f, 0.25f)};
    for (uint32_t f = 0; f < warm + s.frames; f++)
    {
        uint64_t a = now_ns();
        for_chunks(js, n, [&](uint32_t a0, uint32_t a1) { query_rows(sys, s, a0, a1, t, id, nullptr, shapes); });
        uint64_t b = now_ns();
        if (f >= warm) rec.ns.push_back(b - a);
    }
    return rec;
}

static Record moving_rays(JobSystem *js, const ScenarioD &s, uint32_t warm, std::vector<float> &t, std::vector<int64_t> &id)
{
    Record rec;
    rec.phases = 2;
    rec.frames = s.frames;
    World w;
    w.sys = make_system((uint32_t)s.bodies.size());
    uint64_t t0 = now_ns();
    add_bodies(w, s.bodies, true);
    rec.setup_ns = now_ns() - t0;
    uint32_t n = (uint32_t)s.queries.size();
    std::vector<float> st(n);
    std::vector<int64_t> sid(n);
    std::vector<RefConst<Shape>> none;
    BodyInterface &bi = w.sys->GetBodyInterface();
    for (uint32_t f = 0; f < warm + s.frames; f++)
    {
        float k = f == 0 ? 0.0f : (float)f;
        uint64_t a = now_ns();
        if (f > 0)
        {
            for (size_t i = 0; i < s.bodies.size(); i++)
            {
                const BodyD &b = s.bodies[i];
                float m = s.dt * k;
                bi.SetPosition(w.ids[i], RVec3(b.pos.x + b.vel.x * m, b.pos.y + b.vel.y * m, b.pos.z + b.vel.z * m), EActivation::DontActivate);
            }
            w.sys->OptimizeBroadPhase();
        }
        uint64_t b = now_ns();
        std::vector<float> &tt = f == 0 ? t : st;
        std::vector<int64_t> &ii = f == 0 ? id : sid;
        for_chunks(js, n, [&](uint32_t a0, uint32_t a1) { query_rows(*w.sys, s, a0, a1, tt, ii, &w.index_of, none); });
        uint64_t e = now_ns();
        if (f >= warm) { rec.ns.push_back(b - a); rec.ns.push_back(e - b); }
    }
    return rec;
}

// The broad phase's update alone: every body moved (SetPosition updates its
// broad-phase bounds), then OptimizeBroadPhase (the tree rebuild Jolt's own
// step does). One thread: both calls are.
static Record broad_phase(const ScenarioD &s, uint32_t warm)
{
    Record rec;
    rec.frames = s.frames;
    World w;
    w.sys = make_system((uint32_t)s.bodies.size());
    add_bodies(w, s.bodies, true);
    std::vector<F3> pos(s.bodies.size());
    for (size_t i = 0; i < pos.size(); i++) pos[i] = s.bodies[i].pos;
    BodyInterface &bi = w.sys->GetBodyInterface();
    for (uint32_t f = 0; f < warm + s.frames; f++)
    {
        uint64_t a = now_ns();
        for (size_t i = 0; i < pos.size(); i++)
        {
            const F3 &v = s.bodies[i].vel;
            pos[i].x += v.x * s.dt;
            pos[i].y += v.y * s.dt;
            pos[i].z += v.z * s.dt;
            bi.SetPosition(w.ids[i], RVec3(pos[i].x, pos[i].y, pos[i].z), EActivation::DontActivate);
        }
        w.sys->OptimizeBroadPhase();
        uint64_t b = now_ns();
        if (f >= warm) rec.ns.push_back(b - a);
    }
    return rec;
}

static Record overlaps(JobSystem *js, const ScenarioD &s, uint32_t warm, std::vector<std::vector<uint32_t>> &sets)
{
    Record rec;
    rec.frames = s.frames;
    World w;
    w.sys = make_system((uint32_t)s.bodies.size());
    uint64_t t0 = now_ns();
    add_bodies(w, s.bodies, false);
    rec.setup_ns = now_ns() - t0;
    uint32_t n = (uint32_t)s.queries.size();
    sets.assign(n, {});
    std::vector<RefConst<Shape>> shapes(n);
    for (uint32_t i = 0; i < n; i++)
    {
        const QueryD &d = s.queries[i];
        shapes[i] = d.shape == CAPSULE ? (RefConst<Shape>)new CapsuleShape(d.half, d.radius) : (RefConst<Shape>)new SphereShape(d.radius);
    }
    const NarrowPhaseQuery &q = w.sys->GetNarrowPhaseQueryNoLock();
    for (uint32_t f = 0; f < warm + s.frames; f++)
    {
        uint64_t a = now_ns();
        for_chunks(js, n, [&](uint32_t a0, uint32_t a1) {
            for (uint32_t i = a0; i < a1; i++)
            {
                const QueryD &d = s.queries[i];
                CollideShapeSettings cs;
                AllHitCollisionCollector<CollideShapeCollector> col;
                q.CollideShape(shapes[i], Vec3::sReplicate(1.0f), RMat44::sTranslation(RVec3(d.origin.x, d.origin.y, d.origin.z)), cs, RVec3::sZero(), col);
                std::vector<uint32_t> &out = sets[i];
                out.clear();
                for (const CollideShapeResult &h : col.mHits) out.push_back(w.index_of[h.mBodyID2.GetIndex()]);
                std::sort(out.begin(), out.end());
                out.erase(std::unique(out.begin(), out.end()), out.end());
            }
        });
        uint64_t b = now_ns();
        if (f >= warm) rec.ns.push_back(b - a);
    }
    return rec;
}

// Capsule characters (radius 0.3, half height 0.5, feet at the position) in
// the maze, walking with gravity: CharacterVirtual::ExtendedUpdate with stair
// stepping and floor sticking of 0.3, max slope acos(0.7).
static Record characters(JobSystem *js, const ScenarioD &s, uint32_t warm, std::vector<F3> &feet)
{
    Record rec;
    rec.frames = s.frames;
    World w;
    w.sys = make_system((uint32_t)s.walls.size());
    uint64_t t0 = now_ns();
    add_bodies(w, s.walls, false);
    uint32_t n = (uint32_t)s.bodies.size();
    Ref<CharacterVirtualSettings> cs = new CharacterVirtualSettings();
    cs->mShape = RotatedTranslatedShapeSettings(Vec3(0.0f, 0.5f + 0.3f, 0.0f), Quat::sIdentity(), new CapsuleShape(0.5f, 0.3f)).Create().Get();
    cs->mMaxSlopeAngle = std::acos(0.7f);
    cs->mSupportingVolume = Plane(Vec3::sAxisY(), -0.3f);
    std::vector<Ref<CharacterVirtual>> ch(n);
    for (uint32_t i = 0; i < n; i++)
    {
        const BodyD &b = s.bodies[i];
        ch[i] = new CharacterVirtual(cs, RVec3(b.pos.x, b.pos.y, b.pos.z), Quat::sIdentity(), 0, w.sys.get());
    }
    rec.setup_ns = now_ns() - t0;
    std::vector<float> vy(n, 0.0f);
    CharacterVirtual::ExtendedUpdateSettings us;
    us.mWalkStairsStepUp = Vec3(0.0f, 0.3f, 0.0f);
    us.mStickToFloorStepDown = Vec3(0.0f, -0.3f, 0.0f);
    const Vec3 gravity(0.0f, -9.81f, 0.0f);
    for (uint32_t f = 0; f < warm + s.frames; f++)
    {
        uint64_t a = now_ns();
        for_chunks(js, n, [&](uint32_t a0, uint32_t a1) {
            for (uint32_t i = a0; i < a1; i++)
            {
                CharacterVirtual &k = *ch[i];
                F3 v = walk_velocity(s.bodies[i].vel, i, f);
                bool grounded = k.GetGroundState() == CharacterVirtual::EGroundState::OnGround;
                vy[i] = grounded ? 0.0f : vy[i] + gravity.GetY() * s.dt;
                k.SetLinearVelocity(Vec3(v.x, vy[i], v.z));
                k.ExtendedUpdate(s.dt, gravity, us, w.sys->GetDefaultBroadPhaseLayerFilter(Layers::MOVING),
                                 w.sys->GetDefaultLayerFilter(Layers::MOVING), {}, {}, temp());
            }
        });
        uint64_t b = now_ns();
        if (f >= warm) rec.ns.push_back(b - a);
    }
    feet.resize(n);
    for (uint32_t i = 0; i < n; i++)
    {
        RVec3 p = ch[i]->GetPosition();
        feet[i] = F3{(float)p.GetX(), (float)p.GetY(), (float)p.GetZ()};
    }
    return rec;
}

// ---------------------------------------------------------------------------

static void append_record(std::string &o, const char *name, const Record &r)
{
    o += "\"";
    o += name;
    o += "\":{\"setup_ns\":" + std::to_string(r.setup_ns) + ",\"phases\":" + std::to_string(r.phases) + ",\"ns\":[";
    for (size_t i = 0; i < r.ns.size(); i++) { if (i) o += ','; o += std::to_string(r.ns[i]); }
    o += "]}";
}

static void append_float(std::string &o, float v)
{
    char buf[32];
    std::snprintf(buf, sizeof buf, "%.6f", v);
    o += buf;
}

static double median_ms(const Record &r)
{
    std::vector<uint64_t> v;
    for (uint32_t f = 0; f < r.frames; f++)
    {
        uint64_t s = 0;
        for (uint32_t p = 0; p < r.phases; p++) s += r.ns[f * r.phases + p];
        v.push_back(s);
    }
    if (v.empty()) return 0.0;
    std::sort(v.begin(), v.end());
    return v[v.size() / 2] / 1.0e6;
}

int main(int argc, char **argv)
{
    if (argc < 3)
    {
        std::printf("jolt_bench scenarios.bin results.json [--threads N] [--only NAME]\n");
        return 2;
    }
    uint32_t threads = std::thread::hardware_concurrency();
    std::string only;
    for (int k = 3; k + 1 < argc; k++)
    {
        if (!std::strcmp(argv[k], "--threads")) { uint32_t t = (uint32_t)std::atoi(argv[k + 1]); if (t) threads = t; }
        if (!std::strcmp(argv[k], "--only")) only = argv[k + 1];
    }
    std::vector<F3> tris;
    std::vector<ScenarioD> scenarios;
    if (!load(argv[1], tris, scenarios)) { std::printf("bad scenario file\n"); return 1; }

    RegisterDefaultAllocator();
    Factory::sInstance = new Factory();
    RegisterTypes();
    JobSystemThreadPool pool(cMaxPhysicsJobs, cMaxPhysicsBarriers, (int)threads - 1);

    // Sponza: one static body with a MeshShape.
    uint64_t t0 = now_ns();
    TriangleList list;
    list.reserve(tris.size() / 3);
    for (size_t i = 0; i + 2 < tris.size(); i += 3)
        list.push_back(Triangle(Float3(tris[i].x, tris[i].y, tris[i].z), Float3(tris[i + 1].x, tris[i + 1].y, tris[i + 1].z), Float3(tris[i + 2].x, tris[i + 2].y, tris[i + 2].z)));
    MeshShapeSettings ms(list);
    ms.mActiveEdgeCosThresholdAngle = -1.0f;   // every edge active: exact contacts, as eng.collision's
    Shape::ShapeResult mesh = ms.Create();
    if (mesh.HasError()) { std::printf("mesh: %s\n", mesh.GetError().c_str()); return 1; }
    World sponza;
    sponza.sys = make_system(4);
    sponza.sys->GetBodyInterfaceNoLock().CreateAndAddBody(BodyCreationSettings(mesh.Get(), RVec3::sZero(), Quat::sIdentity(), EMotionType::Static, Layers::NON_MOVING), EActivation::DontActivate);
    sponza.sys->OptimizeBroadPhase();
    uint64_t sponza_ns = now_ns() - t0;
    std::printf("Sponza: %zu triangles, MeshShape built in %.1f ms; %u threads\n", tris.size() / 3, sponza_ns / 1.0e6, threads);

    std::string out = "{\"engine\":\"Jolt " + std::to_string(JPH_VERSION_MAJOR) + "." + std::to_string(JPH_VERSION_MINOR) + "." + std::to_string(JPH_VERSION_PATCH) +
                      "\",\"threads\":" + std::to_string(threads) + ",\"sponza_build_ns\":" + std::to_string(sponza_ns) + ",\"scenarios\":[";
    bool first = true;
    for (const ScenarioD &s : scenarios)
    {
        if (!only.empty() && s.name != only) continue;
        uint32_t warm = s.n >= 100000 ? 1 : 2;
        size_t nq = std::max(s.queries.size(), s.bodies.size());
        std::vector<float> t(nq, -1.0f), t2(nq);
        std::vector<int64_t> id(nq, -1), id2(nq);
        std::vector<std::vector<uint32_t>> sets, sets2;
        std::vector<F3> feet, feet2;
        Record one, many;
        if (s.kind == SPONZA_RAYS || s.kind == SWEEPS)
        {
            one = static_queries(*sponza.sys, nullptr, s, warm, t, id);
            many = static_queries(*sponza.sys, &pool, s, warm, t2, id2);
        }
        else if (s.kind == MOVING_RAYS) { one = moving_rays(nullptr, s, warm, t, id); many = moving_rays(&pool, s, warm, t2, id2); }
        else if (s.kind == BROAD_PHASE) { one = broad_phase(s, warm); many = one; }
        else if (s.kind == OVERLAPS) { one = overlaps(nullptr, s, warm, sets); many = overlaps(&pool, s, warm, sets2); }
        else if (s.kind == CHARACTERS) { one = characters(nullptr, s, warm, feet); many = characters(&pool, s, warm, feet2); }
        if (!first) out += ',';
        first = false;
        out += "{\"name\":\"" + s.name + "\",\"kind\":" + std::to_string(s.kind) + ",\"n\":" + std::to_string(s.n) + ",\"warm\":" + std::to_string(warm) + ",";
        append_record(out, "one", one);
        out += ',';
        append_record(out, "many", many);
        out += ",\"answers\":[";
        if (s.kind == SPONZA_RAYS || s.kind == SWEEPS || s.kind == MOVING_RAYS)
        {
            for (size_t i = 0; i < s.queries.size(); i++)
            {
                if (i) out += ',';
                out += '[';
                if (id[i] < 0) out += "-1"; else append_float(out, t[i]);
                out += ',' + std::to_string(id[i]) + ']';
            }
        }
        else if (s.kind == OVERLAPS)
        {
            for (size_t i = 0; i < sets.size(); i++)
            {
                if (i) out += ',';
                out += '[';
                for (size_t h = 0; h < sets[i].size(); h++) { if (h) out += ','; out += std::to_string(sets[i][h]); }
                out += ']';
            }
        }
        else if (s.kind == CHARACTERS)
        {
            for (size_t i = 0; i < feet.size(); i++)
            {
                if (i) out += ',';
                out += '[';
                append_float(out, feet[i].x); out += ',';
                append_float(out, feet[i].y); out += ',';
                append_float(out, feet[i].z); out += ']';
            }
        }
        out += "]}";
        std::printf("%-20s one thread %9.3f ms   %u threads %9.3f ms\n", s.name.c_str(), median_ms(one), threads, median_ms(many));
        std::fflush(stdout);
    }
    out += "]}\n";
    FILE *f = std::fopen(argv[2], "wb");
    if (!f) return 1;
    std::fwrite(out.data(), 1, out.size(), f);
    std::fclose(f);
    UnregisterTypes();
    delete Factory::sInstance;
    Factory::sInstance = nullptr;
    return 0;
}
