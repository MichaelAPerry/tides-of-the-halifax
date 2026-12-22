"""The Ponce Inlet Lighthouse beam: a third animation track at the bank's depth, Ponce Inlet only.

Drawn here, not generated: a pale wedge from the lamp whose length follows the beam's turn (long when it
points along the shore, a flash when it faces the camera, nothing while it points away).
"""
import math
from PIL import Image

LAMP = (540, 208)       # lamp centre in the Ponce bank painting (1080 x 310, rows from the top)
LENGTH = 230            # longest beam in game pixels
STEPS = 200             # frames per turn
TURN = 9600             # ms per turn
CREAM = (238, 228, 186, 255)


BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))


def wedge(length, left):
    """A thin ray pointing left or right from x=0 at mid-height. It widens a little and thins out to nothing."""
    mid = 1 + int(length * 0.02)
    img = Image.new("RGBA", (max(2, length), 2 * mid + 1), (0, 0, 0, 0))
    px = img.load()
    for x in range(length):
        far = x / max(1, length)
        half = 0.6 + mid * far
        for y in range(2 * mid + 1):
            off = abs(y - mid) / half
            if off <= 1 and BAYER[y % 4][x % 4] < 16 * 0.62 * (1 - far) ** 1.1 * (1 - 0.55 * off):
                px[x, y] = CREAM
    return img.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if left else img


def flash():
    img = Image.new("RGBA", (9, 9), (0, 0, 0, 0))
    px = img.load()
    for x in range(9):
        for y in range(9):
            if abs(x - 4) + abs(y - 4) <= 4 and (abs(x - 4) == 0 or abs(y - 4) == 0 or abs(x - 4) + abs(y - 4) <= 2):
                px[x, y] = CREAM
    return img


def frames():
    """(image or None, anchor offset x) per step; the anchor puts the beam's root on the lamp."""
    out = []
    for i in range(STEPS):
        a = 2 * math.pi * i / STEPS
        side, toward = math.sin(a), math.cos(a)
        if toward < -0.85:
            out.append(None)  # pointing away: hidden behind the lantern
        elif abs(side) < 0.2:
            out.append(("flash", 0))
        else:
            n = int(LENGTH * abs(side))
            out.append(((n, side < 0), -n / 2 if side < 0 else n / 2))
    return out


def light(bank, tools):
    """The beam as an ordinary track (life.track). Lit from dusk to dawn."""
    from life import track
    pics, number, turn = [], {}, []
    for f in frames():
        if f is None:
            turn.append((None, 0, 0, TURN // STEPS))
            continue
        if f[0] not in number:
            number[f[0]] = len(pics)
            pics.append(flash() if f[0] == "flash" else wedge(*f[0]))
        turn.append((number[f[0]], f[1], 0, TURN // STEPS))
    root = (bank["pos"]["x"] + LAMP[0] - 540, 310 - LAMP[1], bank["pos"]["z"] - 1)
    dark = [(None, 0, 0, 2000)]
    return track(*tools, "Ponce Inlet Light", "beacon", root, pics,
                 [("start", dark, [["turn"], ["day"]], 1), ("day", dark, [["turn"], ["day"]], 1),
                  ("turn", turn, [["turn"], ["day"]], 1, 13)])          # 13: dawn, dusk and night
