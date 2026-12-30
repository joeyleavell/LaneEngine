"""The cockpit's switch panels: what is on each and where. make_cockpit.py makes the switches from
this, and draw() the sheet with their labels, so the two agree.

Metres; on a panel u goes right and v down, from its upper left corner.
"""
SHEET = (4096, 2048)   # pixels
DENSE = 3600.0        # pixels a metre
GAP = 24

T, K, G, B, W = 'toggle', 'knob', 'guard', 'button', 'wheel'

# name: (wide, high, title, [(kind, u, v, name, upper position, lower position)])
PANELS = {
    'left 1': (0.165, 0.200, 'ENGINE START', [
        (G, 0.030, 0.062, 'FUEL', 'OPEN', 'SHUT'), (T, 0.066, 0.062, 'PUMP', 'ON', 'OFF'), (T, 0.100, 0.062, 'IGN', 'ON', 'OFF'),
        (T, 0.134, 0.062, 'APU', 'RUN', 'OFF'), (K, 0.045, 0.140, 'IDLE TRIM', '', ''), (B, 0.090, 0.140, 'CRANK', '', ''),
        (G, 0.130, 0.140, 'FIRE', 'ARM', 'SAFE')]),
    'left 3': (0.165, 0.190, 'RADIO', [
        (K, 0.034, 0.066, 'VOL 1', '', ''), (K, 0.082, 0.066, 'VOL 2', '', ''), (K, 0.130, 0.066, 'TONE', '', ''),
        (T, 0.034, 0.138, 'GUARD', 'ON', 'OFF'), (W, 0.082, 0.138, 'CHANNEL', '', ''), (T, 0.130, 0.138, 'KEY', 'VOICE', 'DATA')]),
    'left 4': (0.165, 0.190, 'OXYGEN', [
        (T, 0.034, 0.066, 'SUPPLY', 'ON', 'OFF'), (T, 0.082, 0.066, 'MIX', 'NORM', '100%'), (T, 0.130, 0.066, 'TEST', 'MASK', ''),
        (K, 0.055, 0.140, 'FLOW', '', ''), (K, 0.110, 0.140, 'SUIT', '', '')]),
    'right 1': (0.165, 0.200, 'ELECTRIC', [
        (T, 0.030, 0.062, 'BATT', 'ON', 'OFF'), (T, 0.064, 0.062, 'GEN 1', 'ON', 'OFF'), (T, 0.098, 0.062, 'GEN 2', 'ON', 'OFF'),
        (G, 0.134, 0.062, 'BUS TIE', 'OPEN', 'AUTO'), (B, 0.040, 0.140, 'RESET', '', ''), (K, 0.084, 0.140, 'INVERTER', '', ''),
        (T, 0.128, 0.140, 'PROBE', 'HEAT', 'OFF')]),
    'right 2': (0.165, 0.200, 'LIGHTS', [
        (K, 0.034, 0.066, 'PANEL', '', ''), (K, 0.082, 0.066, 'FLOOD', '', ''), (K, 0.130, 0.066, 'SCREENS', '', ''),
        (T, 0.034, 0.142, 'STROBE', 'ON', 'OFF'), (T, 0.066, 0.142, 'POSITION', 'BRT', 'DIM'), (T, 0.098, 0.142, 'FORM', 'ON', 'OFF'),
        (T, 0.130, 0.142, 'LANDING', 'ON', 'OFF')]),
    'right 3': (0.165, 0.190, 'AIR', [
        (K, 0.040, 0.066, 'TEMP', '', ''), (K, 0.094, 0.066, 'DEFOG', '', ''), (T, 0.138, 0.066, 'BLEED', 'AUTO', 'OFF'),
        (T, 0.040, 0.138, 'CABIN', 'NORM', 'DUMP'), (T, 0.082, 0.138, 'RAM', 'OPEN', 'SHUT'), (B, 0.124, 0.138, 'ICE', '', '')]),
    'right 4': (0.165, 0.190, 'SENSORS', [
        (T, 0.034, 0.066, 'RADAR', 'ON', 'STBY'), (T, 0.082, 0.066, 'INS', 'NAV', 'ALIGN'), (T, 0.130, 0.066, 'ALT', 'ON', 'OFF'),
        (W, 0.055, 0.140, 'CODE', '', ''), (K, 0.110, 0.140, 'GAIN', '', '')]),
    'middle': (0.176, 0.150, '', [
        (G, 0.088, 0.040, 'MASTER ARM', 'ARM', 'SAFE'), (T, 0.030, 0.050, 'HOOK', 'UP', 'DOWN'), (T, 0.146, 0.050, 'LAUNCH BAR', 'UP', 'DOWN'),
        (B, 0.040, 0.112, 'WARN', '', ''), (B, 0.072, 0.112, 'CAUT', '', ''), (B, 0.104, 0.112, 'TEST', '', ''), (B, 0.136, 0.112, 'DIM', '', '')]),
    'quadrant': (0.165, 0.345, '', []),
    'gear': (0.050, 0.150, 'GEAR', []),
}


def places():
    """name -> (x, y, w, h) on the sheet, in pixels."""
    out, x, y, tall = {}, GAP, GAP, 0
    for name, (w, h, _, _) in PANELS.items():
        w, h = round(w * DENSE), round(h * DENSE)
        if x + w + GAP > SHEET[0]:
            x, y, tall = GAP, y + tall + GAP, 0
        out[name] = (x, y, w, h)
        x, tall = x + w + GAP, max(tall, h)
    assert y + tall < SHEET[1]
    return out


def draw(path):
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new('RGB', SHEET, (26, 27, 28))
    d = ImageDraw.Draw(im)
    face = lambda mm: ImageFont.truetype(r'C:\Windows\Fonts\bahnschrift.ttf', round(mm * DENSE / 1000 * 1.35))
    title, label, small = face(5.4), face(4.0), face(3.1)
    ink, dim = (214, 218, 210), (168, 172, 166)
    for name, (x, y, w, h) in places().items():
        px = lambda u, v: (x + u * DENSE, y + v * DENSE)
        d.rectangle((x - 10, y - 10, x + w + 10, y + h + 10), fill=(26, 27, 28))
        what, controls = PANELS[name][2:]
        if what:
            u, v = PANELS[name][0] / 2, 0.013
            d.text(px(u, v), what, ink, title, 'mm')
            half = d.textlength(what, title) / 2 + 16
            for s in (-1, 1):   # a line on either side, that turns down at the panel's edge
                far = (w / 2 - 0.013 * DENSE) * s + x + w / 2
                if abs(far - (x + w / 2)) > half + 10:
                    d.line([(x + w / 2 + half * s, px(0, v)[1]), (far, px(0, v)[1]), (far, px(0, v + 0.007)[1])], dim, 4)
        for kind, u, v, words, above, below in controls:
            up = {T: 0.0175, K: 0.0225, G: 0.0245, B: 0.0145, W: 0.0165}[kind]
            if above:
                d.text(px(u, v - up + 0.001), above, dim, small, 'mm')
                d.text(px(u, v - up - 0.0048), words, ink, label, 'mm')
            else:
                d.text(px(u, v - up), words, ink, label, 'mm')
            if below:
                d.text(px(u, v + up - 0.002), below, dim, small, 'mm')
            if kind == K:       # its scale
                import math
                for k in range(11):
                    a = math.radians(-135 + 27 * k)
                    r0, r1 = 0.0145, 0.0175 if k % 5 == 0 else 0.0163
                    d.line([px(u + r0 * math.sin(a), v - r0 * math.cos(a)), px(u + r1 * math.sin(a), v - r1 * math.cos(a))], ink, 5 if k % 5 == 0 else 3)
    x, y, w, h = places()['quadrant']
    for k in range(9):          # the throttle's scale, beside its slot
        yy = y + (0.085 + k * 0.0275) * DENSE
        d.line([(x + 0.112 * DENSE, yy), (x + (0.124 if k % 4 == 0 else 0.118) * DENSE, yy)], ink, 6)
    for words, v in (('AB', 0.096), ('MIL', 0.122), ('IDLE', 0.305)):
        d.text((x + 0.142 * DENSE, y + v * DENSE), words, ink, title, 'mm')
    d.text((x + w / 2, y + 0.045 * DENSE), 'THROTTLE', ink, title, 'mm')
    x, y, w, h = places()['gear']
    d.text((x + w / 2, y + 0.040 * DENSE), 'UP', ink, title, 'mm')
    d.text((x + w / 2, y + 0.137 * DENSE), 'DOWN', ink, title, 'mm')
    im.save(path)


if __name__ == '__main__':
    import sys
    draw(sys.argv[1])
