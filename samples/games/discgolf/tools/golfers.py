"""The players' bodies, for tools/make_scene.py: `put` adds the scene's twelve, one for each seat and one for each
of the computer's players, and gives the rows of the scene's tables they need. Run by itself it makes their files anew:

    python tools/golfers.py            the motions (assets/golfers/moves.glb, tools/golfer_moves.py)
    python tools/golfers.py bodies     and the bodies (tools/golfer_bodies.py), which takes longer

Which motion follows which is assets/golfers/golfer.lanim, a file for people to change.
"""
import os, sys

import golfer_bodies as bodies

FOLDER = 'assets/golfers/'


def put(add, assets, materials, meshes):
    """`assets`, `materials` and `meshes` are how many rows the scene has already of each."""
    rows = {'assets': [], 'materials': [], 'meshes': []}

    def asset(kind, path, *bounds):
        rows['assets'].append({'kind': kind, 'path': FOLDER + path, 'bounds': list(bounds) or [0, 0, 0, 0]})
        return assets + len(rows['assets']) - 1

    machine, moves = asset('machine', 'golfer.lanim'), asset('file', 'moves.glb', 0, 0.9, 0, 1.4)
    for i, look in enumerate(bodies.LOOKS):
        model = asset('file', look['name'] + '.glb', 0, 0.9, 0, 1.3)
        p = add('Body of ' + look['name'], -1, None, (0, -50, 0), scale=look['scale'], components={'golfer': {'player': i + 1}},
                animator={'machine': machine, 'speed': 1.0, 'loop': True, 'autoplay': True, 'files': [moves]})
        for k, (name, color, rough) in enumerate(look['materials']):
            rows['materials'].append({'name': look['name'] + ', ' + name, 'base_color': [*[round(c, 4) for c in color], 1.0], 'roughness': rough,
                                      'metallic': 0.0, 'model': model, 'model_material': k})
            rows['meshes'].append({'asset': model, 'asset_mesh': k, 'bounds': [0, 0.9, 0, 1.3]})
            add(name, p, mesh=meshes + len(rows['meshes']) - 1, material=materials + len(rows['materials']) - 1)
    return rows


if __name__ == '__main__':
    import golfer_moves as moves
    where = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), *FOLDER.split('/')[:-1])
    os.makedirs(where, exist_ok=True)
    moves.write(os.path.join(where, 'moves.glb'))
    if sys.argv[1:] == ['bodies']:
        bodies.write(where)
