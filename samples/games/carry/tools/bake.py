"""Bakes the .lproc files stage.py listed (or those given): compiles the recipes once, then
runs four bakers side by side, each with a quarter of the threads.

    python tools/bake.py [file.lproc ...]        # LANE names the compiler
"""
import json, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(os.path.join(HERE, ".."))
ROOT = os.path.abspath("../../..")
BAKER = os.path.join(ROOT, "lane-out", "procbake", "procbake.exe")
JOBS = 4


def main():
    files = sys.argv[1:] or open(".cache/bakes.txt").read().split()
    lane = os.environ.get("LANE", "lane")
    b = subprocess.run([lane, "request", "--json", ".", "build"], capture_output=True, text=True)
    if b.returncode or json.loads(b.stdout).get("state") == "failed":
        sys.exit(b.stdout + b.stderr)
    threads = max(1, (os.cpu_count() or 4) // JOBS)
    start, runs = time.time(), []
    for k in range(min(JOBS, len(files))):
        runs.append(subprocess.Popen([BAKER, ".", *files[k::JOBS], "--threads", str(threads)],
                                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True))
    bad = 0
    for r in runs:
        text = r.communicate()[0]
        print(text)
        bad |= r.returncode
    print(f"{len(files)} bakes in {time.time() - start:.1f} s" + (", with failures" if bad else ""))
    sys.exit(bad)


main()
