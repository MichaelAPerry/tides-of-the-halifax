"""Smooth movement. The game shows whatever frames it is given, so the frames themselves have to be fine-grained:
a new position about 30 times a second, a pixel or two apart, with wingbeats and tail strokes on their own clock.
"""
from functools import cache
from pathlib import Path
from PIL import Image

TICK = 33                   # ms: two screen frames at 60 a second
LEAP = 14                   # px in one step beyond which a move is a cut to another place, not travel
HERE = Path(__file__).resolve().parent
# cycles.png rows: top, frames, frame width, frame height. In each row the head never moves; only the limbs do.
ROWS = {'osprey': (0, 7, 222, 263), 'pelican': (263, 7, 233, 259), 'manatee': (522, 4, 223, 113),
        'turtle': (635, 4, 218, 175), 'raccoon': (810, 4, 217, 119), 'jelly': (929, 4, 149, 190),
        'stonecrab': (1119, 4, 253, 118), 'horseshoe': (1237, 4, 219, 101), 'tern': (1338, 4, 211, 235)}


def glide(frames, pics=None, tick=TICK):
    """Frames (picture, x, y, ms) with every slow, coarse step split into small even ones. Total time is unchanged.

    y is a picture's centre. With pics given, it is the foot that travels, so a splash that grows or a bird that
    stoops stays standing where it is instead of sliding."""
    out = []

    def half(p):
        return pics[p].height / 2 if pics and p is not None else 0

    def put(p, x, y, ms):
        if out and out[-1][:3] == (p, x, y):
            out[-1] = (p, x, y, out[-1][3] + ms)
        else:
            out.append((p, x, y, ms))
    for a, b in zip(frames, [*frames[1:], None]):
        p, x, y, ms = a
        n = 1
        if p is not None and b is not None and b[0] is not None and max(abs(b[1] - x), abs(b[2] - half(b[0]) - y + half(p))) <= LEAP:
            n = max(1, int(ms / tick))
        if n == 1:
            put(p, round(x), round(y), ms)
            continue
        for k in range(n):
            t = k / n
            put(p, round(x + (b[1] - x) * t), round(y + (b[2] - half(b[0]) - y + half(p)) * t), ms * (k + 1) // n - ms * k // n)
    return out


def fly(where, seconds, poses, tick=TICK):
    """Frames for `seconds` of travel. where(t) gives x, y at t seconds; poses(t) the picture number."""
    n = int(seconds * 1000 / tick)
    return [(poses(k * tick / 1000), *where(k * tick / 1000), tick) for k in range(n)]


@cache
def sheet():
    return Image.open(HERE / "cycles.png").convert("RGBA")


@cache
def cycle(name, width, colours=14, boost=2.0):
    """A movement cycle with every frame on the same canvas, `width` px across the widest reach."""
    from river import pixel_art
    top, n, w, h = ROWS[name]
    size = (width, max(2, round(width * h / w)))
    out = []
    for i in range(n):
        a = sheet().crop((i * w, top, i * w + w, top + h)).resize(size, Image.Resampling.LANCZOS)
        a.putalpha(a.getchannel("A").point(lambda v: min(255, round(v * boost))))
        out.append(pixel_art(a, colours))
    return out


def both(pics):
    """The frames facing right, then the same frames facing left."""
    return pics + [p.transpose(Image.Transpose.FLIP_LEFT_RIGHT) for p in pics]


def beat(order, ms, first=0):
    """poses(t) for a cycle: `order` picture numbers, `ms` each."""
    return lambda t: first + order[int(t * 1000 / ms) % len(order)]


def flap_and_glide(order, ms, beats, rest, soar, first=0):
    """poses(t) for a bird: `beats` whole wingbeats, then `rest` seconds on spread wings."""
    stroke = len(order) * ms / 1000
    span = beats * stroke + rest

    def pose(t):
        u = t % span
        return first + (order[int(u * 1000 / ms) % len(order)] if u < beats * stroke else soar)
    return pose
