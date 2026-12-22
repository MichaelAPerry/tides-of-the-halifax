"""One wind for the whole scene. Gusts cross the river from left to right and everything they pass leans.

Every wind-driven track plays the same list of steps, so trees, grass, water and spray keep time.
"""
import math
from PIL import Image, ImageChops

STEP = 190                    # ms per step
BEAT = 17                     # steps in one gentle sway
GUST = 2 * BEAT               # steps in a gust, crossing the whole bank
WIDTH = 1080
SPEED = 66                    # px a gust front moves per step
# One round is about half a minute: a gust, a long lull, a second gust, a short lull. States 0-16 are the lull.
ROUND = [*range(BEAT), *range(BEAT, BEAT + GUST), *range(BEAT), *range(BEAT), *range(BEAT),
         *range(BEAT, BEAT + GUST), *range(BEAT)]
STATES = BEAT + GUST
# The game's own wind setting for each spot (stock spots run from -6 to 8). Stronger near the open sea.
FORCE = {"harbour": 3.0, "dunlawton": 4.0, "creek": 2.0, "lighthouse": 4.0, "jetty": 6.0, "island": 5.0}


def gust(state, x):
    """Strength of the gust, 0 to 1, over bank column x."""
    if state < BEAT:
        return 0.0
    u = state - BEAT - 1 - x / SPEED
    if u <= 0 or u >= 16:
        return 0.0
    return math.sin(math.pi / 2 * u / 4) if u < 4 else math.cos(math.pi / 2 * (u - 4) / 12) ** 1.3


def lean(state, x):
    """How far a tree at bank column x leans downwind, 0 to 1."""
    turn = 2 * math.pi * state / BEAT
    g = gust(state, x)
    return max(0.0, min(1.0, 0.16 + 0.12 * math.sin(turn - x / 70) + 0.62 * g
                        + 0.14 * g * math.sin(2.4 * state + x / 11)))


def clumps(size, still, full, reach, cell=9):
    """How much each part of a plant gives, 0 to 255, on a canvas `reach` px wider at both sides.

    Leaves move in clumps: every clump shifts whole, more the higher it sits. Leaning each pixel row by its own
    amount sheared the crowns like a slipped picture."""
    import random
    w, h = size[0] + 2 * reach, size[1]
    r = random.Random(w * 1009 + h)
    points = {}
    for j in range(-1, h // cell + 2):
        for i in range(-1, w // cell + 2):
            x, y = (i + r.uniform(.15, .85)) * cell, (j + r.uniform(.15, .85)) * cell
            up = h - 1 - y
            give = min(1.0, max(0.0, (up - still) / max(1, full - still)))
            points[i, j] = x, y, round(255 * give * r.uniform(.72, 1))
    out = Image.new("L", (w, h))
    px = out.load()
    for y in range(h):
        if h - 1 - y < still:
            continue
        for x in range(w):
            i, j = x // cell, y // cell
            px[x, y] = min(((x - p[0]) ** 2 + (y - p[1]) ** 2, p[2]) for p in
                           (points[i + di, j + dj] for di in (-1, 0, 1) for dj in (-1, 0, 1)))[1]
    return out


def bend(img, state, give, reach, at=0.0):
    """img moved by the wind; give is its clumps() map and `at` the bank column of its left edge."""
    w, h = img.size
    W = w + 2 * reach
    wide = Image.new("RGBA", (W, h))
    wide.paste(img, (reach, 0))
    push = Image.new("L", (W, 1))
    push.putdata([round(255 * lean(state, x - reach + at)) for x in range(W)])
    amount = ImageChops.multiply(give, push.resize((W, h)))
    out = Image.new("RGBA", (W, h))
    for s in range(reach + 1):
        mask = amount.point([255 if round(v * reach / 255) == s else 0 for v in range(256)])
        if mask.getbbox():
            moved = Image.new("RGBA", (W, h))
            moved.paste(wide, (s, 0))
            out.paste(moved, (0, 0), mask)
    return out


def states(img, still, full, reach, at=0.0, cell=9):
    """img in every wind state."""
    give = clumps(img.size, still, full, reach, cell)
    return [bend(img, s, give, reach, at) for s in range(STATES)]


def steps(pics, y, dx=0):
    """The round as frames: pics maps a state to its picture number."""
    return [(pics[s], dx, y, STEP) for s in ROUND]


def distinct(images):
    """Drop repeated pictures. Returns the kept ones and, for each input, its number among them."""
    kept, index, seen = [], [], {}
    for im in images:
        key = (im.size, im.tobytes())
        if key not in seen:
            seen[key] = len(kept)
            kept.append(im)
        index.append(seen[key])
    return kept, index


def streak(cell, width):
    """A few broken wind lines, thin enough that the water shows between them."""
    from lagoon import cells
    a = cells("tide")[cell].resize((width, 6), Image.Resampling.BOX)
    # Only the crests: the brighter half of the sheet's foam.
    a.putdata([(min(r, g), g, min(b, g + 14), 255) if o > 70 and g > 150 else (0, 0, 0, 0) for r, g, b, o in a.get_flattened_data()])
    from river import pixel_art
    return pixel_art(a, 4)


def ripples(spot, tools):
    """Wind lines running over the open water while a gust passes."""
    from life import track
    out = []
    for i, (x, z, w) in enumerate(((-250, 30, 44), (-120, 20, 56), (20, 33, 40), (110, 12, 64), (230, 26, 50))):
        x += 17 * (spot.index % 3)
        a, b = streak(6, w), streak(7, w)
        third = w // 3
        pics = [a.crop((third, 0, w - third, a.height)), a, b, b.crop((third, 0, w - third, b.height))]
        col = x + WIDTH / 2
        start = next(s for s in range(BEAT, STATES) if gust(s, col) > 0.3)
        def at(state):
            k = state - start
            if state < BEAT or not 0 <= k < 12:
                return None, 0
            return (0 if k == 0 else 3 if k == 11 else 1 + k // 2 % 2), 5 * k
        frames = [(p, dx, 0, STEP) for p, dx in map(at, ROUND)]
        out.append(track(*tools, "Wind on the water %d" % (i + 1), "ripples%d" % (i + 1), (x, 1, z), pics,
                         [("start", [(None, 0, 0, 100)], [["wind"]], 1), ("wind", frames, [["wind"]], 1)]))
    return out


def spray(tools):
    """Swells breaking on the North Jetty rocks: low in the lull, high when the gust arrives."""
    from lagoon import cells
    from life import track
    from river import pixel_art
    out = []
    for i, (x, w) in enumerate(((478, 34), (571, 40), (664, 46), (757, 52), (850, 44), (915, 58), (1015, 46))):
        k = w / cells("tide")[14].width
        pics = [pixel_art(p.resize((max(1, round(p.width * k)), max(1, round(p.height * k))), Image.Resampling.LANCZOS), 8)
                for p in cells("tide")[12:16]]
        frames = []
        for n, s in enumerate(ROUND):
            beat = (n + 5 * i) % BEAT
            big = gust(s, x) > 0.25
            show = {0: 0, 1: 1, 2: 2 if big else 1, 3: 2 if big else 3, 4: 3}.get(beat)
            if big and beat in (8, 9, 10, 11):
                show = beat - 8
            frames.append((show, 0, 0 if show is None else pics[show].height / 2, STEP))
        out.append(track(*tools, "Jetty spray %d" % (i + 1), "spray%d" % (i + 1), (x - WIDTH / 2, 0, 34), pics,
                         [("start", [(None, 0, 0, 100)], [["wind"]], 1), ("wind", frames, [["wind"]], 1)]))
    return out


def clouds(spot, bank, tools):
    """The painted clouds, drifting slowly downwind."""
    from atmosphere import cloudscape
    from life import track
    out = []
    for i, (img, x, y) in enumerate(cloudscape(spot.index)):
        # x, y: left edge on the 1080 px picture and height of the cloud's foot.
        edge = WIDTH / 2 + img.width
        first = round(x + img.width / 2 - WIDTH / 2)
        span = round(2 * edge)
        frames = [(0, (first + k + edge) % span - edge, 0, 520 - 40 * i) for k in range(span)]
        out.append(track(*tools, "Cloud %d" % (i + 1), "cloud%d" % (i + 1),
                         (bank["pos"]["x"], y + img.height / 2, 61), [img],
                         [("start", frames, [["start"]], 1)]))
    return out
