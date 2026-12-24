"""Finds textures sampled with a handle that some pixels never read. No graphics card needed.

    python tools/shaders/handles.py              compiles every shader module of eng and editor
                                                 and checks it
    python tools/shaders/handles.py DIR ...      these modules only (directories of .lane files)
    python tools/shaders/handles.py A.spv ...    compiled modules

Each run also tries itself on trap/, whose shaders have the fault or not. Exit code 1 if it finds
one, or could not check something. Needs VULKAN_SDK (spirv-dis), and lane.exe from LANE or the
usual place. See README.md here.
"""
import concurrent.futures as cf
import glob
import os
import re
import subprocess
import sys
import tempfile

sys.setrecursionlimit(20000)
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
LANE = os.environ.get("LANE") or "C:/Development/Lane-stages/bin/lane.exe"
DIS = os.path.join(os.environ.get("VULKAN_SDK", ""), "Bin", "spirv-dis")
CHAINS = 40000  # at most so many ways through a module's calls

# Inputs that are the same for a whole group, and operations that make a value so.
SAME_INPUTS = {"WorkgroupId", "SubgroupId", "NumWorkgroups"}
SAME_OPS = {
    "OpGroupNonUniformAny", "OpGroupNonUniformAll", "OpGroupNonUniformAllEqual",
    "OpGroupNonUniformBroadcastFirst", "OpGroupNonUniformBallot",
}


class Function:
    def __init__(self):
        self.params, self.calls, self.samples, self.returns = [], [], [], []


class Module:
    """One compiled module. A context `ctx` is None in the entry point, else the call that led
    here: (function, arguments, the caller's context)."""

    def __init__(self, path):
        text = subprocess.run([DIS, "--no-color", "--raw-id", path], capture_output=True,
                              text=True, check=True).stdout
        self.defs, self.functions, self.names, self.builtin = {}, {}, {}, {}
        self.branch, self.stores, self.entries = {}, {}, []
        self.memo, self.joined = {}, {}
        fn = block = None
        for line in text.splitlines():
            line = line.strip()
            words = line.split()
            if not words:
                continue
            m = re.match(r"(%\S+) = (\S+)\s*(.*)", line)
            if m:
                i, op, a = m[1], m[2], m[3].split()
                if op == "OpFunction":
                    fn = self.functions[i] = Function()
                elif op == "OpFunctionParameter":
                    fn.params.append(i)
                elif op == "OpLabel":
                    block = i
                elif op == "OpFunctionCall":
                    fn.calls.append((a[1], tuple(a[2:])))
                elif re.match(r"OpImage(Sparse)?(Sample|.*Gather)", op):
                    fn.samples.append(a[1])
                self.defs[i] = (op, a)
            elif words[0] == "OpEntryPoint":
                self.entries.append((words[2], re.search(r'"(.*?)"', line)[1]))
            elif words[0] == "OpName":
                self.names[words[1]] = re.search(r'"(.*)"', line)[1]
            elif words[0] == "OpDecorate" and words[2] == "BuiltIn":
                self.builtin[words[1]] = words[3]
            elif words[0] == "OpReturnValue":
                fn.returns.append(words[1])
            elif words[0] == "OpStore":
                self.stores.setdefault(words[1], []).append(words[2])
            elif words[0] == "OpBranchConditional":
                self.branch[block] = words[1]

    def op(self, i):
        return self.defs.get(i, ("", []))[0]

    def argument(self, i, ctx):
        """What the call gave for the parameter `i`, and the context that it is from."""
        fn, args, up = ctx
        return args[self.functions[fn].params.index(i)], up

    def results(self, i, ctx):
        """The values that the call `i` may return, each with its context."""
        a = self.defs[i][1]
        return [(r, (a[1], tuple(a[2:]), ctx)) for r in self.functions[a[1]].returns]

    def simple(self, i):
        """A mask without the halves of an `if` that have come together again: (m and x) or
        (m and not x) is m, and so is a phi of m and m."""
        if i in self.joined:
            return self.joined[i]
        self.joined[i] = i  # (a loop's phi comes back to itself)
        op, a = self.defs.get(i, ("", []))
        out = i
        if op == "OpPhi":
            values = {self.simple(v) for v in a[1::2]}
            if len(values) == 1:
                out = values.pop()
        elif op == "OpLogicalOr":
            x, y = self.simple(a[1]), self.simple(a[2])
            if self.op(x) == self.op(y) == "OpLogicalAnd":
                (m, p), (n, q) = self.defs[x][1][1:3], self.defs[y][1][1:3]
                m = self.simple(m)
                if m == self.simple(n) and (self.opposite(p, q) or self.opposite(q, p)):
                    out = m
        self.joined[i] = out
        return out

    def opposite(self, a, b):
        return self.op(b) == "OpLogicalNot" and self.defs[b][1][1] == a

    def varies(self, i, ctx):
        """The things that differ between pixels or threads which the value `i` comes from."""
        i = self.simple(i)
        if i not in self.defs:
            return frozenset()
        key = (i, ctx)
        if key in self.memo:
            return self.memo[key]
        self.memo[key] = frozenset()  # (a loop's phi comes back to itself)
        op, a = self.defs[i]
        out = set()
        if op == "OpFunctionParameter":
            if ctx:
                out |= self.varies(*self.argument(i, ctx))
        elif op == "OpFunctionCall":
            for value, inner in self.results(i, ctx):
                out |= self.varies(value, inner)
        elif op == "OpVariable":
            if a[1] == "Input" and self.builtin.get(i) not in SAME_INPUTS:
                out.add(self.builtin.get(i, "input"))
            elif a[1] == "Function":
                for value in self.stores.get(i, []):
                    out |= self.varies(value, ctx)
        elif op.startswith("OpImage") and not op.startswith("OpImageQuery"):
            out.add("texture")
        elif op.startswith("OpAtomic"):
            out.add("atomic")
        elif op in SAME_OPS or (op.startswith("OpGroupNonUniform") and "Reduce" in a):
            pass
        elif op.startswith(("OpConstant", "OpType")) or op in ("OpUndef", "OpLabel", "OpFunction"):
            pass
        else:
            for x in a[1:]:
                if x[0] == "%":
                    out |= self.varies(x, ctx)
        self.memo[key] = frozenset(out)
        return self.memo[key]

    def masked(self, i, ctx, seen):
        """The reads that `i` may come from which have a branch around them, so are undefined
        where that is not taken: each with the branch's condition and its context."""
        if i not in self.defs or (i, ctx) in seen:
            return []
        seen.add((i, ctx))
        op, a = self.defs[i]
        out = []
        if op == "OpFunctionParameter":
            return self.masked(*self.argument(i, ctx), seen) if ctx else []
        if op == "OpFunctionCall":
            return [m for v, inner in self.results(i, ctx) for m in self.masked(v, inner, seen)]
        if op == "OpPhi":
            values = a[1::2]
            for value, block in zip(values, a[2::2]):
                if self.op(value) == "OpUndef" and block in self.branch:
                    out.append((self.branch[block], ctx))
        elif op == "OpSelect":
            values = a[2:]
        elif op == "OpLoad":  # (of the bindless array: its index)
            values = [a[1]] if self.op(a[1]) == "OpAccessChain" else []
        elif op == "OpAccessChain":
            values = a[2:]
        elif op.startswith("OpConstant"):
            values = []
        else:
            values = [x for x in a[1:] if x[0] == "%"]
        for value in values:
            out += self.masked(value, ctx, seen)
        return out

    def faults(self):
        """{(the functions down to the sample, what its handle's mask comes from): how many}"""
        found, left = {}, [CHAINS]

        def walk(fn, ctx, chain):
            left[0] -= 1
            if left[0] < 0:
                raise RuntimeError("too many ways through its calls")
            for image in self.functions[fn].samples:
                why = set()
                for mask, where in self.masked(image, ctx, set()):
                    why |= self.varies(mask, where)
                if why:
                    key = (" > ".join(chain), ", ".join(sorted(why)))
                    found[key] = found.get(key, 0) + 1
            for callee, args in self.functions[fn].calls:
                walk(callee, (callee, args, ctx), chain + (self.names.get(callee, callee),))

        for fn, name in self.entries:
            walk(fn, None, (name,))
        return found


def check(path):
    try:
        return path, Module(path).faults(), None
    except Exception as e:  # (a module it cannot read is a failure, not a pass)
        return path, {}, f"{type(e).__name__}: {e}"


def compile_module(job):
    """Writes a directory's stages as .spv files; gives how many kernels are not for the card
    (processor code, or tests' with other groups: no build makes shaders of them), and errors."""
    directory, out = job
    r = subprocess.run([LANE, "spirv", "-o", out, directory], cwd=ROOT, capture_output=True,
                       text=True)
    lines = (r.stdout + r.stderr).splitlines()
    errors = [x for x in lines if "error" in x]
    if r.returncode != 0 and not errors:
        errors = lines[-1:] or [f"exit code {r.returncode}"]
    skipped = [x for x in errors if "error L0601" in x or "error L0602" in x]
    return directory, len(skipped), [x for x in errors if x not in skipped]


def shader_modules():
    stage = re.compile(r"^(pub )?(kernel|fragment|vertex) ", re.M)
    found = set()
    for top in ("eng", "editor"):
        for path in glob.glob(f"{ROOT}/{top}/**/*.lane", recursive=True):
            with open(path, encoding="utf-8") as f:
                if stage.search(f.read()):
                    found.add(os.path.relpath(os.path.dirname(path), ROOT).replace("\\", "/"))
    return sorted(found)


def main(args):
    files = [p for a in args if a.endswith(".spv") for p in sorted(glob.glob(a)) or [a]]
    modules = [a for a in args if not a.endswith(".spv")]
    if not args:
        modules = shader_modules()
    trap = "tools/shaders/trap"
    failed, tried, skipped = False, 0, 0
    with tempfile.TemporaryDirectory() as tmp, cf.ThreadPoolExecutor(6) as threads, \
            cf.ProcessPoolExecutor(6) as pool:
        jobs = [(m, os.path.join(tmp, str(k))) for k, m in enumerate([trap] + modules)]
        for directory, n, errors in threads.map(compile_module, jobs):
            skipped += n
            for e in errors:
                print(f"{directory}: not compiled: {e}")
                failed = True
        where = {out: m for m, out in jobs}
        for _, out in jobs:
            files += sorted(glob.glob(os.path.join(out, "*.spv")))
        for path, faults, error in pool.map(check, files, chunksize=4):
            name = os.path.basename(path)[:-4]
            directory = where.get(os.path.dirname(path), os.path.dirname(path))
            if directory == trap:
                tried += 1
                if error or bool(faults) != name.startswith("bad"):
                    print(f"{trap}: {name}: this check no longer tells good from bad"
                          f" ({error or 'see trap.lane'})")
                    failed = True
                continue
            if error:
                print(f"{directory}: {name}: {error}")
                failed = True
            for (chain, why), n in faults.items():
                print(f"{directory}: {chain}: {n} sample{'s' if n > 1 else ''} with a handle"
                      f" read only for some pixels or threads (by {why})")
                failed = True
    if tried == 0:
        print(f"{trap}: nothing to try this check on")
        failed = True
    left_out = f" ({skipped} kernels left out, not for the card)" if skipped else ""
    print(f"{len(files) - tried} stages checked{left_out}: "
          + ("see above" if failed else "no fault"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
