"""Build isolated render samples and write a local A/B review under lane-out."""
import argparse
from datetime import datetime
import html
import os
from pathlib import Path
import subprocess

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
# Target, common flags, control flags, visual check
CASES = {
    "hair": ("hair", "--light behind --view close", "--bald", "Inspect the backlit fringe and individual strands."),
    "skin": ("hair", "--bald --light behind --view close", "--skin 0", "Compare light through the ears and the shadow boundary."),
    "fur": ("fur", "--light behind --view side", "--bald", "Check the silhouette against the underlying mesh."),
    "cloth": ("cloth", "--follow --run --wind 9", "--off", "Inspect the hem, pins and leg contact."),
    "lens": ("lens", "--view 0", "--sharp", "Look for halos at occlusions and noise in defocused lights."),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", choices=CASES, nargs="+", default=list(CASES))
    parser.add_argument("--bench", action="store_true", help="Include sample benchmarks (lens sweeps presets)")
    args = parser.parse_args()
    out = ROOT / "lane-out" / "review" / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    out.mkdir(parents=True)
    print(out, flush=True)
    lane = os.environ.get("LANE") or "lane"
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    page = ['''<!doctype html><meta charset="utf-8"><title>LaneEngine sample review</title>
<style>body{background:#17191e;color:#eee;font:16px system-ui;margin:3vw}
img{display:block;max-width:100%}button,a{font:inherit;color:#9de4dc}
button{background:#25343c;padding:6px 14px;cursor:pointer}pre{overflow:auto}
section{overflow:auto;margin:12px 0}body.full img{max-width:none}</style>
<h1>LaneEngine sample review</h1>
<p>1920 × 1080 · High captures · Switch images in place to inspect edges.</p>
<button onclick="document.body.classList.toggle('full')">Toggle actual pixels</button>''',
            f"<p>Source revision <code>{revision}</code></p>"]
    built = set()
    for name in dict.fromkeys(args.only):
        target, common, control, check = CASES[name]
        if target not in built:
            subprocess.run([lane, "build", "--target", target], cwd=ROOT, check=True)
            built.add(target)
        exe = ROOT / "lane-out" / target / (target + ".exe")
        page.append(f"<h2>{name.title()}</h2><p>{check}</p>")
        timings = []
        page.append(f"<p><code>{target} {common}</code></p>")
        for label, extra in [("Enabled", ""), ("Control", control)]:
            stem = name + "-" + label.lower()
            flags = [*common.split(), *extra.split()]
            ppm = out / (stem + ".ppm")
            # The lens sample appends the extension even for a single frame.
            path = out / stem if target == "lens" else ppm
            subprocess.run([exe, *flags, "--quality", "high", "--shot", path], cwd=ROOT, check=True)
            with Image.open(ppm) as frame:
                frame.save(out / (stem + ".png"))
            page.append(f"""<button onclick="document.getElementById('{name}').src='{stem}.png';
document.getElementById('{name}-label').textContent='{label}'">{label} {extra}</button> """)
            if args.bench and (name != "lens" or not extra):
                result = subprocess.run([exe, *flags, "--bench"], cwd=ROOT, check=True,
                                        stdout=subprocess.PIPE, text=True)
                timings.append(f"{target} {' '.join(flags)} --bench\n{result.stdout}")
        page.append(f'<strong id="{name}-label">Enabled</strong><section>'
                    f'<img id="{name}" alt="{name}" src="{name}-enabled.png"></section>')
        if timings:
            page.append("<pre>" + html.escape("\n".join(timings)) + "</pre>")
        (out / "index.html").write_text("\n".join(page), encoding="utf-8")
    print(out / "index.html")


if __name__ == "__main__":
    main()
