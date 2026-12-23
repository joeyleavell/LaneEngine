// The dynamics benchmark's Jolt harness: the shared scenarios (written by the
// Lane harness, see ../README.md) stepped by PhysicsSystem::Update.
//
//   jolt_dynamics dynamics.bin results.json poses.bin [--threads N] [--only NAME] [--fine N]
//
// --fine N: N collision steps a frame, to see what a finer step changes (not for timing).
//
// Jolt runs with its defaults (10 velocity and 2 position iterations, convex
// radius 0.05, body pair cache, manifold reduction, warm starting, discrete
// motion) at one collision step of 1/60 s. One thread is its
// JobSystemSingleThreaded, all threads its JobSystemThreadPool. Every body is
// awake throughout except in the sleeping scenario.

#include <Jolt/Jolt.h>

#include <Jolt/Core/Factory.h>
#include <Jolt/Core/JobSystemSingleThreaded.h>
#include <Jolt/Core/JobSystemThreadPool.h>
#include <Jolt/Core/TempAllocator.h>
#include <Jolt/Physics/Body/BodyCreationSettings.h>
#include <Jolt/Physics/Body/BodyLock.h>
#include <Jolt/Physics/Collision/Shape/BoxShape.h>
#include <Jolt/Physics/Collision/Shape/CapsuleShape.h>
#include <Jolt/Physics/Collision/Shape/ConvexHullShape.h>
#include <Jolt/Physics/Collision/Shape/HeightFieldShape.h>
#include <Jolt/Physics/Collision/Shape/MeshShape.h>
#include <Jolt/Physics/Collision/Shape/SphereShape.h>
#include <Jolt/Physics/Collision/GroupFilterTable.h>
#include <Jolt/Physics/Constraints/HingeConstraint.h>
#include <Jolt/Physics/Constraints/PointConstraint.h>
#include <Jolt/Physics/Constraints/SwingTwistConstraint.h>
#include <Jolt/Physics/PhysicsSettings.h>
#include <Jolt/Physics/PhysicsSystem.h>
#include <Jolt/RegisterTypes.h>

#include <algorithm>
#include <chrono>
#include <cmath>
#include <memory>
#include <thread>

#include "scenario.h"

using namespace JPH;

namespace Layers { static constexpr ObjectLayer NON_MOVING = 0, MOVING = 1; }
namespace BPLayers { static constexpr BroadPhaseLayer NON_MOVING(0), MOVING(1); static constexpr uint NUM = 2; }

class BPLayerInterface final : public BroadPhaseLayerInterface
{
public:
    uint GetNumBroadPhaseLayers() const override { return BPLayers::NUM; }
    BroadPhaseLayer GetBroadPhaseLayer(ObjectLayer l) const override { return l == Layers::NON_MOVING ? BPLayers::NON_MOVING : BPLayers::MOVING; }
#if defined(JPH_EXTERNAL_PROFILE) || defined(JPH_PROFILE_ENABLED)
    const char *GetBroadPhaseLayerName(BroadPhaseLayer) const override { return "layer"; }
#endif
};

class ObjVsBP final : public ObjectVsBroadPhaseLayerFilter
{
public:
    bool ShouldCollide(ObjectLayer l, BroadPhaseLayer b) const override { return l == Layers::MOVING || b == BPLayers::MOVING; }
};

class ObjPair final : public ObjectLayerPairFilter
{
public:
    bool ShouldCollide(ObjectLayer a, ObjectLayer b) const override { return a == Layers::MOVING || b == Layers::MOVING; }
};

static int g_fine = 1;   // collision steps a frame (--fine)
static BPLayerInterface g_bp_layers;
static ObjVsBP g_obj_vs_bp;
static ObjPair g_obj_pair;

using Clock = std::chrono::steady_clock;
static uint64_t now_ns() { return (uint64_t)std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now().time_since_epoch()).count(); }

// The points of hull `which`: as hull_points in ../lane/dynamics_scenarios.lane.
static RefConst<Shape> hull_shape(uint32_t which)
{
    static RefConst<Shape> made[6];
    if (made[which]) return made[which];
    Array<Vec3> p;
    auto ring = [&](int sides, float low, float top, float tall) {
        for (int k = 0; k < sides; k++)
        {
            float a = 6.2831853f / sides * k;
            p.push_back(Vec3(std::cos(a) * low, -tall, std::sin(a) * low));
            p.push_back(Vec3(std::cos(a) * top, tall, std::sin(a) * top));
        }
    };
    uint32_t seed = which + 77;
    auto next = [&]() { seed = seed * 1664525u + 1013904223u; return (float)(seed >> 8) / 16777216.0f * 2.0f - 1.0f; };
    auto rock = [&](int n, Vec3 size) {
        for (int k = 0; k < n; k++)
        {
            float x = next(), y = next(), z = next();
            float l = std::max(std::sqrt(x * x + y * y + z * z), 0.05f);
            p.push_back(Vec3(x / l, y / l, z / l) * size);
        }
    };
    if (which == 0) ring(6, 0.35f, 0.35f, 0.25f);
    if (which == 1) ring(3, 0.4f, 0.4f, 0.2f);
    if (which == 2) ring(8, 0.4f, 0.25f, 0.25f);
    if (which == 3) rock(20, Vec3(0.45f, 0.3f, 0.35f));
    if (which == 4) rock(32, Vec3(0.35f, 0.35f, 0.35f));
    if (which == 5) ring(4, 0.45f, 0.35f, 0.3f);
    ConvexHullShapeSettings s(p);   // its defaults: convex radius 0.05, hull tolerance 1 mm
    made[which] = s.Create().Get();
    return made[which];
}

// The terrain: as land_height in ../lane/dynamics_scenarios.lane.
static RefConst<Shape> land_shape()
{
    auto hill = [](uint32_t at, uint32_t wide, uint32_t tall) {
        uint32_t k = at % (wide * 2), m = std::min(k, wide * 2 - k);
        return tall * m * m * (wide * 3 - m * 2) / (wide * wide * wide);
    };
    constexpr uint32_t n = 256;
    std::vector<float> h(n * n);
    for (uint32_t z = 0; z < n; z++)
        for (uint32_t x = 0; x < n; x++)
            h[z * n + x] = (float)(hill(x * 2 + z, 48, 7000) + hill(x + 512 - z * 2, 36, 4000) + (x * 7919 + z * 104729) % 13 * 15) * 0.001f;
    HeightFieldShapeSettings s(h.data(), Vec3(-128.0f, 0.0f, -128.0f), Vec3::sReplicate(1.0f), n);   // its defaults: 8 bits a sample, blocks of 2
    Shape::ShapeResult r = s.Create();
    if (r.HasError()) { std::printf("height field: %s\n", r.GetError().c_str()); std::exit(1); }
    return r.Get();
}

static RefConst<Shape> body_shape(const BodyD &b)
{
    if (b.kind == HULL) return hull_shape((uint32_t)b.size.x);
    if (b.kind == SPHERE) return new SphereShape(b.size.x);
    if (b.kind == BOX) return new BoxShape(Vec3(b.size.x, b.size.y, b.size.z));   // the default convex radius, 0.05
    return new CapsuleShape(b.size.y, b.size.x);
}

// A scenario's queries are joints (../lane/scenarios.lane): origin the point,
// dir the axle, shape body a, max body b (-1: the world), radius the kind
// (0 point, 1 hinge, 2 cone, 3 elbow), half the limit.
static void add_joints(PhysicsSystem &sys, const ScenarioD &s, const std::vector<BodyID> &ids)
{
    BodyInterface &bi = sys.GetBodyInterfaceNoLock();
    if (s.queries.empty()) return;
    // Joined bodies do not touch each other: one filter for all, by a group a body.
    static constexpr uint cMost = 64;
    std::vector<uint32_t> first(ids.size()), sub(ids.size());
    for (uint32_t i = 0; i < ids.size(); i++) first[i] = i;
    for (const QueryD &q : s.queries) if (q.max >= 0.0f) first[q.shape] = first[(uint32_t)q.max];
    std::vector<uint32_t> count(ids.size());
    for (uint32_t i = 0; i < ids.size(); i++) sub[i] = count[first[i]]++;
    std::vector<Ref<GroupFilterTable>> filters(ids.size());
    for (const QueryD &q : s.queries)
    {
        if (q.max < 0.0f) continue;
        uint32_t f = first[q.shape];
        if (!filters[f]) filters[f] = new GroupFilterTable(cMost);
        filters[f]->DisableCollision(sub[q.shape], sub[(uint32_t)q.max]);
    }
    for (uint32_t i = 0; i < ids.size(); i++)
        if (filters[first[i]]) bi.SetCollisionGroup(ids[i], CollisionGroup(filters[first[i]], first[i], sub[i]));
    for (const QueryD &q : s.queries)
    {
        Body *a = sys.GetBodyLockInterfaceNoLock().TryGetBody(ids[q.shape]);
        Body *b = q.max >= 0.0f ? sys.GetBodyLockInterfaceNoLock().TryGetBody(ids[(uint32_t)q.max]) : &Body::sFixedToWorld;
        RVec3 at(q.origin.x, q.origin.y, q.origin.z);
        Vec3 axle = Vec3(q.dir.x, q.dir.y, q.dir.z).Normalized();
        Vec3 side = axle.GetNormalizedPerpendicular();
        if (q.radius == 0.0f)
        {
            PointConstraintSettings c;
            c.mPoint1 = c.mPoint2 = at;
            sys.AddConstraint(c.Create(*b, *a));
        }
        else if (q.radius > 3.0f)
        {
            // A person's: a cone (2) or a bend (4), braked (+8) or driven to its first pose (+16).
            bool driven = q.radius >= 16.0f, bend = q.radius == 12.0f || q.radius == 20.0f;
            SwingTwistConstraintSettings c;
            c.mPosition1 = c.mPosition2 = at;
            c.mTwistAxis1 = c.mTwistAxis2 = axle;
            c.mPlaneAxis1 = c.mPlaneAxis2 = side;
            c.mNormalHalfConeAngle = c.mPlaneHalfConeAngle = bend ? 0.3f : q.half;
            c.mTwistMinAngle = bend ? 0.0f : -q.half * 0.5f;
            c.mTwistMaxAngle = bend ? q.half : q.half * 0.5f;
            if (!driven) c.mMaxFrictionTorque = 3.0f;
            // (critically damped; 20 / s)
            c.mSwingMotorSettings = c.mTwistMotorSettings = MotorSettings(3.2f, 1.0f, 0.0f, 60.0f);
            auto *k = static_cast<SwingTwistConstraint *>(c.Create(*b, *a));
            if (driven)
            {
                k->SetSwingMotorState(EMotorState::Position);
                k->SetTwistMotorState(EMotorState::Position);
                k->SetTargetOrientationCS(Quat::sIdentity());
            }
            sys.AddConstraint(k);
        }
        else if (q.radius == 2.0f)
        {
            SwingTwistConstraintSettings c;
            c.mPosition1 = c.mPosition2 = at;
            c.mTwistAxis1 = c.mTwistAxis2 = axle;
            c.mPlaneAxis1 = c.mPlaneAxis2 = side;
            c.mNormalHalfConeAngle = c.mPlaneHalfConeAngle = q.half;
            c.mTwistMinAngle = -q.half * 0.5f;
            c.mTwistMaxAngle = q.half * 0.5f;
            sys.AddConstraint(c.Create(*b, *a));
        }
        else
        {
            HingeConstraintSettings c;
            c.mPoint1 = c.mPoint2 = at;
            c.mHingeAxis1 = c.mHingeAxis2 = axle;
            c.mNormalAxis1 = c.mNormalAxis2 = side;
            if (q.radius == 3.0f) { c.mLimitsMin = 0.0f; c.mLimitsMax = q.half; }
            sys.AddConstraint(c.Create(*b, *a));
        }
    }
}

struct Run
{
    std::vector<uint64_t> ns;
    std::vector<uint32_t> awake;     // bodies awake after each frame
    std::vector<double> energy;      // kinetic energy, each frame
    std::vector<float> poses;        // 7 per body: position, rotation
};

static Run run(const ScenarioD &s, const Shape *sponza, JobSystem &js)
{
    Run r;
    uint32_t n = (uint32_t)s.bodies.size();
    PhysicsSystem sys;
    sys.Init(n + (uint32_t)s.walls.size() + 8, 0, std::max(65536u, n * 16), std::max(65536u, n * 16), g_bp_layers, g_obj_vs_bp, g_obj_pair);
    PhysicsSettings ps = sys.GetPhysicsSettings();
    ps.mAllowSleeping = s.kind == DYNAMICS_SLEEP;
    sys.SetPhysicsSettings(ps);
    sys.SetGravity(Vec3(0.0f, -9.81f, 0.0f));
    TempAllocatorImpl temp(512 * 1024 * 1024);
    BodyInterface &bi = sys.GetBodyInterfaceNoLock();
    if (s.kind == DYNAMICS_SPONZA || s.kind == DYNAMICS_LAND)
    {
        RefConst<Shape> land = s.kind == DYNAMICS_LAND ? land_shape() : nullptr;
        BodyCreationSettings cs(land ? land.GetPtr() : sponza, RVec3::sZero(), Quat::sIdentity(), EMotionType::Static, Layers::NON_MOVING);
        cs.mFriction = 0.5f;
        bi.CreateAndAddBody(cs, EActivation::DontActivate);
    }
    for (const BodyD &w : s.walls)
    {
        BodyCreationSettings cs(new BoxShape(Vec3(w.size.x, w.size.y, w.size.z)), RVec3(w.pos.x, w.pos.y, w.pos.z), Quat(w.rot[0], w.rot[1], w.rot[2], w.rot[3]), EMotionType::Static, Layers::NON_MOVING);
        cs.mFriction = w.friction;
        bi.CreateAndAddBody(cs, EActivation::DontActivate);
    }
    std::vector<BodyID> ids(n), awake;
    std::vector<BodyID> sleeping;
    for (uint32_t i = 0; i < n; i++)
    {
        const BodyD &b = s.bodies[i];
        BodyCreationSettings cs(body_shape(b), RVec3(b.pos.x, b.pos.y, b.pos.z), Quat(b.rot[0], b.rot[1], b.rot[2], b.rot[3]).Normalized(), EMotionType::Dynamic, Layers::MOVING);
        cs.mFriction = b.friction;
        cs.mRestitution = b.restitution;
        cs.mLinearVelocity = Vec3(b.vel.x, b.vel.y, b.vel.z);
        ids[i] = bi.CreateBody(cs)->GetID();
        ((b.flags & 1) ? sleeping : awake).push_back(ids[i]);
    }
    if (!sleeping.empty())
    {
        std::vector<BodyID> v(sleeping);
        BodyInterface::AddState st = bi.AddBodiesPrepare(v.data(), (int)v.size());
        bi.AddBodiesFinalize(v.data(), (int)v.size(), st, EActivation::DontActivate);
    }
    if (!awake.empty())
    {
        std::vector<BodyID> v(awake);
        BodyInterface::AddState st = bi.AddBodiesPrepare(v.data(), (int)v.size());
        bi.AddBodiesFinalize(v.data(), (int)v.size(), st, EActivation::Activate);
    }
    add_joints(sys, s, ids);
    sys.OptimizeBroadPhase();
    for (uint32_t f = 0; f < s.frames; f++)
    {
        uint64_t a = now_ns();
        EPhysicsUpdateError e = sys.Update(s.dt, g_fine, &temp, &js);
        uint64_t b = now_ns();
        if (e != EPhysicsUpdateError::None) std::printf("  %s: update error %u in frame %u\n", s.name.c_str(), (unsigned)e, f);
        r.ns.push_back(b - a);
        r.awake.push_back(sys.GetNumActiveBodies(EBodyType::RigidBody));
        double ke = 0.0;
        for (uint32_t i = 0; i < n; i++)
        {
            const Body *body = sys.GetBodyLockInterfaceNoLock().TryGetBody(ids[i]);
            if (!body->IsActive()) continue;
            const MotionProperties *mp = body->GetMotionProperties();
            Vec3 v = body->GetLinearVelocity(), w = body->GetRotation().Conjugated() * body->GetAngularVelocity();
            w = mp->GetInertiaRotation().Conjugated() * w;
            Vec3 inv = mp->GetInverseInertiaDiagonal();
            ke += 0.5 * v.LengthSq() / mp->GetInverseMass() + 0.5 * (w * w / inv).Dot(Vec3::sReplicate(1.0f));
        }
        r.energy.push_back(ke);
    }
    for (uint32_t i = 0; i < n; i++)
    {
        RVec3 p = bi.GetPosition(ids[i]);
        Quat q = bi.GetRotation(ids[i]);
        for (float v : {(float)p.GetX(), (float)p.GetY(), (float)p.GetZ(), q.GetX(), q.GetY(), q.GetZ(), q.GetW()}) r.poses.push_back(v);
    }
    return r;
}

static void put(std::string &o, const char *name, const Run &r)
{
    char buf[64];
    o += "\"" + std::string(name) + "\":{\"ns\":[";
    for (size_t i = 0; i < r.ns.size(); i++) o += (i ? "," : "") + std::to_string(r.ns[i]);
    o += "],\"awake\":[";
    for (size_t i = 0; i < r.awake.size(); i++) o += (i ? "," : "") + std::to_string(r.awake[i]);
    o += "],\"energy\":[";
    for (size_t i = 0; i < r.energy.size(); i++) { std::snprintf(buf, sizeof buf, "%s%.6g", i ? "," : "", r.energy[i]); o += buf; }
    o += "]}";
}

static double median_ms(std::vector<uint64_t> v)
{
    std::sort(v.begin(), v.end());
    return v[v.size() / 2] / 1.0e6;
}

int main(int argc, char **argv)
{
    if (argc < 4)
    {
        std::printf("jolt_dynamics dynamics.bin results.json poses.bin [--threads N] [--only NAME]\n");
        return 2;
    }
    uint32_t threads = std::thread::hardware_concurrency();
    std::string only;
    for (int k = 4; k + 1 < argc; k++)
    {
        if (!std::strcmp(argv[k], "--threads")) { uint32_t t = (uint32_t)std::atoi(argv[k + 1]); if (t) threads = t; }
        if (!std::strcmp(argv[k], "--fine")) g_fine = std::max(std::atoi(argv[k + 1]), 1);
        if (!std::strcmp(argv[k], "--only")) only = argv[k + 1];
    }
    std::vector<F3> tris;
    std::vector<ScenarioD> scenarios;
    if (!load(argv[1], tris, scenarios)) { std::printf("bad scenario file\n"); return 1; }
    RegisterDefaultAllocator();
    Factory::sInstance = new Factory();
    RegisterTypes();
    RefConst<Shape> sponza;
    if (!tris.empty())
    {
        TriangleList list;
        for (size_t i = 0; i + 2 < tris.size(); i += 3)
            list.push_back(Triangle(Float3(tris[i].x, tris[i].y, tris[i].z), Float3(tris[i + 1].x, tris[i + 1].y, tris[i + 1].z), Float3(tris[i + 2].x, tris[i + 2].y, tris[i + 2].z)));
        MeshShapeSettings ms(list);   // Jolt's defaults: active edges found from the mesh
        Shape::ShapeResult mesh = ms.Create();
        if (mesh.HasError()) { std::printf("mesh: %s\n", mesh.GetError().c_str()); return 1; }
        sponza = mesh.Get();
    }
    std::string out = "{\"engine\":\"Jolt " + std::to_string(JPH_VERSION_MAJOR) + "." + std::to_string(JPH_VERSION_MINOR) + "." + std::to_string(JPH_VERSION_PATCH) +
                      "\",\"threads\":" + std::to_string(threads) + ",\"scenarios\":[";
    std::vector<float> poses;
    bool first = true;
    for (const ScenarioD &s : scenarios)
    {
        if (!only.empty() && s.name != only) continue;
        Run one, many;
        {
            JobSystemSingleThreaded js(cMaxPhysicsJobs);
            one = run(s, sponza.GetPtr(), js);
        }
        {
            JobSystemThreadPool js(cMaxPhysicsJobs, cMaxPhysicsBarriers, (int)threads - 1);
            many = run(s, sponza.GetPtr(), js);
        }
        if (!first) out += ',';
        first = false;
        out += "{\"name\":\"" + s.name + "\",\"n\":" + std::to_string(s.n) + ",";
        put(out, "one", one);
        out += ',';
        put(out, "many", many);
        out += "}";
        poses.insert(poses.end(), one.poses.begin(), one.poses.end());
        std::printf("%-16s one thread %9.3f ms   %u threads %9.3f ms   awake at the end %u\n", s.name.c_str(), median_ms(one.ns), threads, median_ms(many.ns), one.awake.back());
        std::fflush(stdout);
    }
    out += "]}\n";
    FILE *f = std::fopen(argv[2], "wb");
    if (!f) return 1;
    std::fwrite(out.data(), 1, out.size(), f);
    std::fclose(f);
    f = std::fopen(argv[3], "wb");
    if (!f) return 1;
    std::fwrite(poses.data(), 4, poses.size(), f);
    std::fclose(f);
    UnregisterTypes();
    delete Factory::sInstance;
    Factory::sInstance = nullptr;
    return 0;
}
