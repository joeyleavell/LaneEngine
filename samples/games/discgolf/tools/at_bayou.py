"""Lantern Bayou: what stands on it besides the holes' own furniture, its materials and its light, for tools/make_scene.py."""

NAME = 'Lantern Bayou'
LOW = -100000.0            # the scene's Course.low, as in tools/course/site_bayou.lane
MASONRY = False      # True: tools/masonry.py's materials are there too (walls, lighthouse, chapel, rope bridge)
MATERIALS = []       # more of make_scene.py's: (name, [r, g, b], roughness, metallic)
FILES = {}           # materials with pictures: name: 'assets/timber/NAME.lmat', painted by paint()


def paint(where):
    """Writes the pictures and .lmat files of FILES into `where`, if they are not there or this file changed."""


def light(env):
    """Changes to the scene's environment, over the afternoon that make_scene.py has set."""


def put(add, mesh, spots, block, beside, spun, shapes):
    """`spots`: (kind, number): points on the ground, from the `thing` and `span` lines of the holes' file.
    `shapes`: make_scene.py's box, lathe, tube and ring. `block` makes a solid box."""
