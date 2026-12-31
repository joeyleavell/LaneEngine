"""Puts the liveries' small pictures on one sheet for the PNT page: assets/liveries/pictures.png, four in a
row in the order of their numbers. make_liveries.py runs it in Blender, last."""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import numpy as np
import skin
from livery_names import LIVERIES

GAME = os.path.dirname(HERE)
small = [np.load(os.path.join(GAME, '.cache', 'livery-' + n + '.npy')) for n, *_ in LIVERIES]
while len(small) % 4:
    small.append(np.zeros_like(small[0]))
skin.save(os.path.join(GAME, 'assets', 'liveries', 'pictures.png'), np.concatenate([np.concatenate(small[k:k + 4], 1) for k in range(0, len(small), 4)]))
