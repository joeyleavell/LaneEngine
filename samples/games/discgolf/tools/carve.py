"""Paints the wood the game's screens are made of (assets/timber/Board.png), with the grain of the
signs on the course (timber.py). Which part is what: src/wood.lane.

    python samples/games/discgolf/tools/carve.py
"""
import os, random

from PIL import Image, ImageDraw, ImageFilter

import timber

SIZE = 1024
PLANK, PLANKS = 128, 6                 # the boards a screen is made of
BEAM = (768, 32)                       # y and height of what frames it
CHIPS = ((804, 48), (856, 48), (908, 48))   # a plate one can press, the one that is chosen, a dim one


def lit(image, top, bottom, deep=2):
    """Light on a board's upper edge, shade on its lower one."""
    w, h = image.size
    over = Image.new('RGBA', image.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    for k in range(deep):
        a = 1 - k / deep
        d.line([(0, k), (w, k)], fill=(255, 226, 176, int(top * a)))
        d.line([(0, h - 1 - k), (w, h - 1 - k)], fill=(0, 0, 0, int(bottom * a)))
    return Image.alpha_composite(image.convert('RGBA'), over)


def knots(image, dice, n):
    d = ImageDraw.Draw(image)
    w, h = image.size
    for _ in range(n):
        x, y, r = dice.randrange(60, w - 60), dice.randrange(30, h - 30), dice.uniform(5, 10)
        for j in range(4):
            q = r * (1 - j * 0.22)
            c = (30 + j % 2 * 22, 19 + j % 2 * 15, 11 + j % 2 * 10)
            d.ellipse((x - q * 2.0, y - q, x + q * 2.0, y + q), fill=c)


def chip(grain_seed, dark, light, ends):
    """A plate with rounded, burned edges, on nothing."""
    w, h = SIZE, 48
    face = lit(timber.colored(timber.grain(w, h, grain_seed), dark, light), 90, 120, 3)
    big = Image.new('L', (w * 4, h * 4), 0)
    ImageDraw.Draw(big).rounded_rectangle((4, 4, w * 4 - 5, h * 4 - 5), 28, fill=255)
    shape = big.resize((w, h), Image.LANCZOS)
    inner = shape.filter(ImageFilter.GaussianBlur(3)).point([max(0, min(255, int((i - 128) * 2.4))) for i in range(256)])
    burned = Image.composite(face, Image.new('RGBA', face.size, (*ends, 255)), inner)
    burned.putalpha(shape)
    return burned


def main():
    sheet = Image.new('RGBA', (SIZE, SIZE), (0, 0, 0, 0))
    dice = random.Random(17)
    tones = [((40, 26, 17), (92, 62, 39)), ((36, 24, 16), (84, 58, 38)), ((44, 29, 18), (98, 66, 41)),
             ((38, 26, 18), (86, 61, 41)), ((42, 27, 16), (95, 62, 37)), ((35, 24, 17), (82, 58, 40))]
    for k in range(PLANKS):
        wood = timber.colored(timber.grain(SIZE, PLANK, 900 + k * 10), *tones[k])
        knots(wood, dice, dice.choice((0, 1, 1)))
        wood = wood.filter(ImageFilter.GaussianBlur(0.4))
        sheet.paste(lit(wood, 46, 190, 3), (0, k * PLANK))
    beam = timber.colored(timber.grain(SIZE, BEAM[1], 1000), (74, 49, 30), (150, 108, 68))
    sheet.paste(lit(beam, 110, 170, 5), (0, BEAM[0]))
    for (y, _), (seed, dark, light, ends) in zip(CHIPS, (
            (1010, (70, 47, 29), (146, 104, 65), (38, 24, 14)),
            (1020, (176, 78, 20), (240, 128, 48), (92, 38, 10)),
            (1030, (52, 35, 22), (112, 78, 49), (30, 19, 11)))):
        part = chip(seed, dark, light, ends)
        sheet.paste(part, (0, y), part)
    where = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets', 'timber')
    os.makedirs(where, exist_ok=True)
    sheet.save(os.path.join(where, 'Board.png'), optimize=True)


if __name__ == '__main__':
    main()
