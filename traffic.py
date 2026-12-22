"""The Dunlawton Bridge, what drives over it and the boats under it.

bridge.png was generated from a photo of the real bridge (Port Orange Causeway: a prestressed concrete girder bridge
on T-shaped piers, 65 ft of clearance over the channel). It covers the high middle; its end bays repeat on the way
down to the causeway. traffic.png holds the vehicles and boats.
"""
import math
from functools import cache
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
FLIP = Image.Transpose.FLIP_LEFT_RIGHT
METRE = 3.0                       # px on the far bank
SPAN = 415                        # px of river the drawn part of the bridge covers
CREST, CAUSEWAY = 62, 12          # top of the road wall above the water, px


def road(x):
    """Height of the top of the road's wall at bank column x: an arch, then ramps that ease on to the causeway."""
    u = abs(x - 540)
    if u <= 190:
        return CREST - 14 * (u / 190) ** 2
    slope = 28 / 190
    v = CREST - 14 - slope * (u - 190)
    # Ease out over the last stretch instead of a kink.
    soft = 26
    if v < CAUSEWAY + soft:
        reach = 2 * soft / slope
        w = (u - 190 - (CREST - 14 - CAUSEWAY - soft) / slope) / reach
        v = CAUSEWAY + soft * (1 - w) ** 2 if w < 1 else CAUSEWAY
    return v


@cache
def bridge_parts():
    """The bridge at game size without its lamps, one lamp, and the height of its road wall column by column."""
    from river import pixel_art
    src = Image.open(HERE / "bridge.png").convert("RGBA")
    # Drop the last traces of the pink backdrop from the edges.
    src.putdata([(0, 0, 0, 0) if min(r, b) > g + 14 else (r, g, b, a) for r, g, b, a in src.get_flattened_data()])
    k = SPAN / src.width
    size = (SPAN, round(src.height * k))
    body = src.resize(size, Image.Resampling.LANCZOS)
    solid = body.getchannel("A")
    px = solid.load()
    wall = []
    for x in range(SPAN):
        # First row with ten solid rows under it: the wall, not a lamp's thin pole.
        wall.append(next(y for y in range(size[1] - 10) if all(px[x, y + i] > 120 for i in range(8))))
    # A lamp's pole can fill a column; take the lower of the neighbours.
    wall = [sorted(wall[max(0, x - 5):x + 6])[len(wall[max(0, x - 5):x + 6]) * 3 // 4] for x in range(SPAN)]
    clean = body.copy()
    for x in range(SPAN):
        clean.paste((0, 0, 0, 0), (x, 0, x + 1, wall[x]))
    clean.putalpha(clean.getchannel("A").point(lambda a: 255 if a > 110 else 0))
    # The lamp left of the crest, arm to the right.
    post = src.crop((500, 0, 545, 72))
    post = post.crop(post.getbbox())
    post = post.resize((max(5, round(post.width * k)), round(post.height * k)), Image.Resampling.LANCZOS)
    post.putalpha(post.getchannel("A").point(lambda a: min(255, a * 3)))
    return pixel_art(clean, 16), pixel_art(post, 6), wall


def bridge(im, time):
    """Paint the bridge on a 1080 by 310 bank picture."""
    from estuary import tint
    body, lamp, wall = bridge_parts()
    body, lamp = tint(body, time), tint(lamp, time)
    left = 540 - SPAN // 2
    bay = round(SPAN / 11.17)                       # one pier to the next
    foot = body.height
    for x in range(1080):
        s = x - left
        if s < 0:
            s = bay * 2 + (s % bay)                 # walk back over a middle bay again and again
        elif s >= SPAN:
            s = SPAN - bay * 3 + (s - SPAN) % bay
        column = body.crop((s, wall[s], s + 1, foot))
        high = round(road(x))
        natural = foot - wall[s]
        deck = 14                                   # wall and girders, kept whole
        if natural <= high:
            piece = Image.new("RGBA", (1, high))
            piece.paste(column.crop((0, 0, 1, natural - 6)), (0, 0))
            stretch = column.crop((0, natural - 9, 1, natural - 8)).resize((1, high - natural + 3))
            piece.paste(stretch, (0, natural - 9))
            piece.paste(column.crop((0, natural - 6, 1, natural)), (0, high - 6))
        else:
            piece = Image.new("RGBA", (1, high))
            piece.paste(column.crop((0, 0, 1, max(0, high - 3))), (0, 0))
            if high > deck + 8:
                piece.paste(column.crop((0, natural - 3, 1, natural)), (0, high - 3))
            else:
                piece.paste(column.crop((0, 0, 1, high)), (0, 0))
        im.alpha_composite(piece, (x, 310 - high))
    for i, x in enumerate(range(24, 1080, 43)):
        post = lamp if x < 540 else lamp.transpose(FLIP)
        at = x if x < 540 else x - post.width + 1
        y = 310 - round(road(x)) - post.height
        im.alpha_composite(post, (min(at, 1080 - post.width), y))
        if time in ("night", "dusk"):
            tip = at + (post.width - 2 if x < 540 else 1)
            for dx in (-1, 0, 1):
                if 0 <= tip + dx < 1080:
                    im.putpixel((tip + dx, y + 1), (255, 232, 170, 255))


# cell of traffic.png: length in metres
CARS = {0: 4.8, 1: 4.6, 2: 5.9, 3: 5.1, 4: 13.0, 5: 7.6, 6: 12.0, 7: 4.2, 8: 4.3, 9: 4.7, 10: 2.3, 11: 7.6}
BOATS = {"console": (12, 26), "skiff": (13, 19), "pontoon": (14, 27), "sail": (15, 34)}


@cache
def vehicle(cell, lift=0):
    """A vehicle at bridge scale, nose up or down by `lift` degrees, without the bit the road's wall hides."""
    from lagoon import cells
    from river import pixel_art
    a = cells("traffic")[cell]
    k = CARS[cell] * METRE / a.width
    a = a.crop((0, 0, a.width, a.height - round((1 if cell == 10 else 2) / k)))
    if lift:
        big = Image.new("RGBA", (a.width + 40, a.height + 60))
        big.paste(a, (20, 30))
        a = big.rotate(lift, Image.Resampling.BICUBIC)
    a = a.resize((max(4, round(a.width * k)), max(3, round(a.height * k))), Image.Resampling.LANCZOS)
    a.putalpha(a.getchannel("A").point(lambda v: min(255, round(v * 1.8))))
    a = pixel_art(a, 12)
    return a.crop(a.getbbox())


@cache
def boat(kind, flip=False):
    from lagoon import cells
    from river import pixel_art
    cell, width = BOATS[kind]
    a = cells("traffic")[cell]
    a = a.resize((width, round(width * a.height / a.width)), Image.Resampling.LANCZOS)
    a.putalpha(a.getchannel("A").point(lambda v: min(255, v * 2)))
    a = pixel_art(a, 14)
    return a.transpose(FLIP) if flip else a


def moor(im, time, kind, x, y=0, flip=False):
    """A boat lying at anchor in a bank picture, centred on x."""
    from estuary import tint
    a = tint(boat(kind, flip), time)
    im.alpha_composite(a, (max(0, min(1080 - a.width, x - a.width // 2)), 310 - y - a.height))


def cars(tools):
    """Traffic both ways over the Dunlawton Bridge at about 45 miles an hour, following the road's curve."""
    from life import track
    from motion import TICK
    # They share the bridge's own depth, 38. One step behind it, the game's perspective slid them sideways as the
    # boat moved off, and on the ramps that left them hanging above the road.
    #        cells that take turns, direction, seconds before the first one
    lanes = [((0, 5), 1, 1), ((2, 8), 1, 5.5), ((4,), 1, 10), ((9, 10), 1, 15), ((1, 3), -1, 0.5), ((7, 6), -1, 6), ((11, 0), -1, 11.5),
             ((3, 2), -1, 16)]
    out = []
    for i, (kinds, way, wait) in enumerate(lanes):
        pics, seqs = [], []
        speed = (58, 61, 56, 60, 60, 56, 61, 58)[i]          # px a second
        for j, kind in enumerate(kinds):
            first = len(pics)
            poses = [vehicle(kind, a) for a in (0, 4, 8, -4, -8)]
            pics += poses if way > 0 else [p.transpose(FLIP) for p in poses]
            reach = 570
            frames = []
            for k in range(int(2 * reach / speed * 1000 / TICK)):
                x = way * (-reach + speed * k * TICK / 1000)
                at = min(1079, max(0, 540 + x))
                climb = (road(min(1079, at + 6 * way)) - road(max(0, min(1079, at - 6 * way)))) / 12
                tilt = (abs(climb) > .035) + (abs(climb) > .105)
                pose = first + tilt + (2 if climb < 0 and tilt else 0)
                # On a slope the picture's lowest point is its lower end, not its middle.
                foot = road(at) - (abs(climb) * pics[pose].width / 2 if pose > first else 0)
                frames.append((pose, x, foot + pics[pose].height / 2, TICK))
            gap = [(None, 0, 0, 23000 - len(frames) * TICK)]
            seqs += [("drive%d" % j, frames, [["gap%d" % j]], 1), ("gap%d" % j, gap, [["drive%d" % ((j + 1) % len(kinds))]], 1)]
        out.append(track(*tools, "Traffic %d" % (i + 1), "car%d" % (i + 1), (0, 0, 38), pics,
                         [("start", [(None, 0, 0, int(wait * 1000))], [["drive0"]], 1), *seqs]))
    return out


def passing(spot, tools):
    """Now and then a boat goes by, out in the channel: clear of the flats that the low tide bares."""
    from life import track
    from motion import TICK
    kinds = {"harbour": ("console", "sail"), "dunlawton": ("pontoon", "console"), "lighthouse": ("sail", "console"),
             "jetty": ("console",), "island": ("skiff", "console"), "creek": ("skiff",)}[spot.slug]
    out = []
    for i, kind in enumerate(kinds):
        speed = {"console": 34, "skiff": 17, "pontoon": 14, "sail": 9}[kind]
        pics = [boat(kind), boat(kind, True)]
        n = int(1180 / speed * 1000 / TICK)
        def run(way):
            return [(0 if way > 0 else 1, way * (-590 + speed * k * TICK / 1000),
                     pics[0].height / 2 + .8 * math.sin(k * TICK / 1000 * 1.9), TICK) for k in range(n)]
        seqs = [("start", [(None, 0, 0, 9000 + 26000 * i)], [["out"]], 1), ("out", run(1), [["away"]], 1),
                ("away", [(None, 0, 0, 41000)], [["back"]], 1), ("back", run(-1), [["rest"]], 1),
                ("rest", [(None, 0, 0, 52000)], [["out"]], 1)]
        out.append(track(*tools, "Passing boat %d" % (i + 1), "boat%d" % (i + 1), (0, 0, 17), pics, seqs))
    return out
