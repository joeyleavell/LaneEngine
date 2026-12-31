"""Paints the jet's liveries: assets/liveries/*.png and .lmat, and their pictures for the PNT page.

    python samples/games/cockpit/tools/make_liveries.py                 (all of them, about two minutes)
    python samples/games/cockpit/tools/make_liveries.py granite comet   (these)
    python samples/games/cockpit/tools/make_liveries.py --draft DIR ... (small, with a large picture of each, in DIR)

Runs Blender for its numpy and fonts. It paints what make_cockpit.py left in assets/jet.glb, so run it
again after that one. A livery is a function of a Skin: where each point of the paint is on the jet
(metres, y up, -z ahead), which way it faces and which part it is on. The schemes are in schemes.py.
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
ASSETS = os.path.join(os.path.dirname(HERE), 'assets')
OUT = os.path.join(ASSETS, 'liveries')
import livery_names

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
draft = None
if '--draft' in args:
    k = args.index('--draft')
    draft = args[k + 1]
    del args[k:k + 2]
which = args or [n for n, *_ in livery_names.LIVERIES]

try:
    import bpy
except ImportError:
    import shutil, subprocess
    os.makedirs(draft or OUT, exist_ok=True)
    blender = os.environ.get('BLENDER') or shutil.which('blender') or r'F:\SteamLibrary\steamapps\common\Blender\blender.exe'
    more = ['--draft', draft] if draft else []
    groups = [which[k::6] for k in range(6) if which[k::6]]      # (six at a time: each takes a gigabyte)
    runs = [subprocess.Popen([blender, '-b', '--factory-startup', '--python-exit-code', '1', '-P', os.path.abspath(__file__), '--', *more, *g]) for g in groups]
    if any([r.wait() for r in runs]):
        sys.exit(1)
    if not draft:
        sys.exit(subprocess.call([blender, '-b', '--factory-startup', '--python-exit-code', '1', '-P', os.path.join(HERE, 'livery_pictures.py')]))
    sys.exit(0)

import numpy as np
import schemes, skin

size = 1024 if draft else skin.SIZE
s = skin.read(os.path.join(ASSETS, 'jet.glb'), size)
for name in which:
    _, title, squadron, look = next(l for l in livery_names.LIVERIES if l[0] == name)
    s.begin()
    getattr(schemes, name)(s)
    s.finish()
    color = s.picture(s.color)
    metal = s.picture(np.stack([np.ones_like(s.rough), s.rough, s.metal], -1)) if s.own_metal else None
    into = draft or OUT
    if draft:
        skin.save(os.path.join(into, name + '.png'), skin.views(s, color, 1600, 900))
        continue
    skin.save(os.path.join(into, name + '.png'), color)
    lmat = {'version': 1, 'base_color': {'texture': f'assets/liveries/{name}.png'}, 'metal_rough': {'roughness': look, 'metalness': 0.0}}
    if metal is not None:
        skin.save(os.path.join(into, name + '_mr.png'), metal)
        lmat['metal_rough'] = {'roughness': 1.0, 'metalness': 1.0, 'texture': f'assets/liveries/{name}_mr.png'}
    with open(os.path.join(into, name + '.lmat'), 'w', newline='\n') as f:
        f.write(json.dumps(lmat, indent=2) + '\n')
    np.save(os.path.join(os.path.dirname(HERE), '.cache', 'livery-' + name + '.npy'), skin.thumbnail(s, color))
    print('painted', name)
