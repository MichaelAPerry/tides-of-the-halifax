"""Animals and people from the jetty and wild sheets: anglers, fiddlers, the mullet run, the shrimp run and the
rest of the river's cast. Sizes follow river.SCALE under water and the shoreline's own scale on the bank.
Sources for who lives where: BIO-COMPENDIUM.md.
"""
import math
import random
from functools import cache
from PIL import Image

from tide import LOW, NIGHT

FLIP = Image.Transpose.FLIP_LEFT_RIGHT


@cache
def art(sheet, cell, width, boost=2.2):
    """One sheet cell at `width` px. boost keeps thin legs, whiskers and rods whole."""
    from lagoon import cells
    from river import pixel_art
    a = cells(sheet)[cell]
    a = a.resize((width, max(2, round(width * a.height / a.width))), Image.Resampling.LANCZOS)
    a.putalpha(a.getchannel("A").point(lambda v: min(255, round(v * boost))))
    return pixel_art(a, 14)


# How tall the person stands in each angler cell, as a share of the cell (the rod reaches above the hat).
STANDS = {4: .9, 5: .85, 6: .98, 7: .82}


@cache
def angler(cell, height):
    """4 standing, 5 casting, 6 sitting on a bucket, 7 sitting with a fish on. height: hat to foot, px."""
    from lagoon import cells
    from river import pixel_art
    tall = cells("jetty")[4 if cell < 6 else 6]
    k = height / (tall.height * STANDS[4 if cell < 6 else 6]) * (1 if cell < 6 else .78)
    a = cells("jetty")[cell]
    a = a.resize((round(a.width * k), round(a.height * k)), Image.Resampling.LANCZOS)
    a.putalpha(a.getchannel("A").point(lambda v: min(255, v * 4)))
    return pixel_art(a, 14)


def foot(img):
    """Column of the feet: the middle of what touches the ground."""
    row = img.crop((0, img.height - 2, img.width, img.height)).getbbox()
    return (row[0] + row[2]) / 2


def anglers(spot, tools):
    """People fishing, on the rocks and on the pier. Every so often one casts, and now and then one hooks up."""
    from life import track
    places = {"jetty": [(4, 486, 26, False), (6, 536, 26, False), (4, 590, 26, True), (6, 640, 26, False),
                        (4, 690, 26, False), (6, 738, 26, True)],
              "harbour": [(4, 635, 15, False), (4, 556, 15, True)]}.get(spot.slug, [])
    out = []
    for i, (kind, x, y, flip) in enumerate(places):
        pics = [angler(kind, 15), angler(kind + 1, 15)]
        if flip:
            pics = [p.transpose(FLIP) for p in pics]
        feet = [foot(p) for p in pics]
        if spot.slug == "harbour":              # they stand behind the pier's railing
            pics, y = [p.crop((0, 0, p.width, p.height - 9)) for p in pics], y + 9

        def pose(n, ms, dy=0):
            return n, pics[n].width / 2 - feet[n], pics[n].height / 2 + dy, ms
        wait = [pose(0, 5200 + 700 * i)]
        action = [pose(1, 620), pose(0, 900)] if kind == 4 else [pose(1, 700), pose(1, 260, 1), pose(1, 900), pose(1, 260, 1), pose(1, 700)]
        out.append(track(*tools, "Angler %d" % (i + 1), "angler%d" % (i + 1),
                         # The jetty's painting, railing and all, is drawn over the people on it.
                         (x - 540, y, 39 if spot.slug == "jetty" else 34), pics,
                         [("start", [pose(0, 800 + 900 * i)], [["wait"]], 1),
                          ("wait", wait, [["wait", "wait", "action"]], 1), ("action", action, [["wait"]], 1)]))
    return out


def fiddlers(spot, tools):
    """Small mud fiddlers out on the bared flats. They sidle about, wave, and go down their holes on the flood."""
    from life import track
    r = random.Random("fiddler" + spot.slug)
    banks = {"harbour": [(690, 1000, 15)], "dunlawton": [(395, 492, 4), (648, 1000, 11)],
             "creek": [(330, 486, 5), (596, 1000, 12)]}.get(spot.slug, [])
    places = [(r.randrange(a, b) - 540, r.randrange(1, 6), 34, 7) for a, b, n in banks for _ in range(n)]
    if banks:  # and close by the dock: round the feet of the near mangroves and on the little mud island
        places += [(x, y, 2, 7) for x, y in ((-884, 1), (-846, 3), (-803, 1), (-768, 2))]
        places += [(x, y, 16, 7) for x, y in ((-578, 2), (-541, 7), (-506, 3))]
    out = []
    for i, (x, y, z, w) in enumerate(places):
        female = i % 4 == 3
        cells = (11, 11, 11) if female else (8, 9, 10)
        pics = [art("jetty", c, w, 1.8) for c in cells]
        if i % 2:
            pics = [p.transpose(FLIP) for p in pics]
        low = pics[0].crop((0, 0, pics[0].width, max(1, pics[0].height // 2)))
        pics.append(low)
        def at(n, dx, ms):
            return n, dx, pics[n].height / 2, ms
        span = r.randrange(5, 13) * (1 if i % 2 else -1)
        n = abs(span)
        go = [at(k % 2, round(span * k / n), 150) for k in range(n + 1)]
        wave = [at(2, span, 420), at(0, span, 340)] * r.randrange(2, 4)
        rest = r.randrange(900, 2600)
        seqs = [("start", [(None, 0, 0, 400 + 170 * i)], [["up"], ["hole"]], 1),
                ("hole", [(None, 0, 0, 1500 + 90 * i)], [["up"], ["hole"]], 1),
                ("up", [at(3, 0, 300)], [["feed"]], 1, LOW),
                ("feed", [at(0, 0, rest)] + go + wave + [at(0, span, rest)] + go[::-1], [["feed"], ["down"]], 1, LOW),
                ("down", [at(3, 0, 300)], [["hole"]], 1)]
        out.append(track(*tools, "Fiddler %d" % (i + 1), "fiddler%d" % (i + 1), (x, y, z), pics, seqs))
    return out


MULLET = 15      # px long: about 18 inches on the river's fish scale


@cache
def school(cell, width, count, box, seed):
    """Many of one animal as a single picture, each a little higher, lower or paler than the next."""
    r = random.Random(seed)
    one = art(*cell, width)
    out = Image.new("RGBA", (box[0] + one.width, box[1] + one.height))
    for _ in range(count):
        t = r.gauss(.5, .2)
        a = one
        if r.random() < .35:
            a = one.resize((max(4, one.width - 2), max(2, one.height - 1)), Image.Resampling.NEAREST)
        out.alpha_composite(a, (min(box[0], max(0, round(t * box[0]))), min(box[1], max(0, round(r.gauss(.5, .24) * box[1])))))
    return out


def shoal(cell, width, count, box, seed, steps=16):
    """A school swimming in place, as `steps` pictures. Every fish keeps its station: its tail sweeps at its own
    moment and it eases a pixel ahead or behind, so the school moves as fish and not as a flicker."""
    r = random.Random(seed)
    one = art(*cell, width)
    fish = []
    for _ in range(count):
        a = one
        if r.random() < .35:
            a = one.resize((max(4, one.width - 2), max(2, one.height - 1)), Image.Resampling.NEAREST)
        fish.append((a, min(box[0], max(0, round(r.gauss(.5, .2) * box[0]))), min(box[1], max(0, round(r.gauss(.5, .24) * box[1]))),
                     r.randrange(4), r.random() * math.tau))
    out = []
    for k in range(steps):
        im = Image.new("RGBA", (box[0] + one.width + 2, box[1] + one.height))
        for a, x, y, phase, slow in fish:
            tail = round(a.width * .36)
            sweep = tail - (0, 1, 2, 1)[(k + phase) % 4]            # seen from the side, a sweeping tail looks shorter
            b = Image.new("RGBA", a.size)
            b.paste(a.crop((0, 0, tail, a.height)).resize((sweep, a.height), Image.Resampling.NEAREST), (tail - sweep, 0))
            b.paste(a.crop((tail, 0, a.width, a.height)), (tail, 0))
            im.alpha_composite(b, (x + 1 + round(math.sin(slow + k * math.tau / steps)), y))
        out.append(im)
    return out


def mullet_run(spot, tools):
    """Striped mullet pour past on the low tide at dawn and dusk, thickest at the North Jetty, where the rocks turn
    the fall run back on itself. Schools pass under water and fish after fish clears the surface."""
    from life import track
    strength = {"jetty": 40, "lighthouse": 16, "island": 16, "harbour": 12, "dunlawton": 9, "creek": 6}[spot.slug]
    out = []
    for i in range(1 + min(4, strength // 6)):
        pics = shoal(("jetty", 13), MULLET, 10 + min(24, strength), (120, 34), i)
        go = [(k % len(pics), -1000 + 6 * k, 2 * math.sin(k / 8 + i), 85) for k in range(334)]
        seqs = [("start", [(None, 0, 0, 600 + 5200 * i)], [["run"], ["away"]], 1),
                ("away", [(None, 0, 0, 3000)], [["run"], ["away"]], 1),
                ("run", go, [["gap"]], 1, LOW), ("gap", [(None, 0, 0, 2600 + 900 * i)], [["run"], ["away"]], 1)]
        out.append(track(*tools, "Mullet school %d" % (i + 1), "mullet%d" % (i + 1), (0, -22 - 9 * (i % 2), 2), pics, seqs))
    r = random.Random("run" + spot.slug)
    for i in range(strength):
        z = (1, 9, 18, 28, 4, 14, 23, 31, 2)[i % 9]
        # The boat ranges about 850 px either side near by; farther back the whole width is narrower.
        wide = 850 - 11 * z
        size = round(MULLET - .28 * z)          # 15 px beside the boat, 6 by the far bank, where a person is 15
        up, level, down = (art("jetty", c, size) for c in (12, 13, 14))
        drop = art("tide", 13, max(5, size - 4))
        x, high = round(-wide + 2 * wide * (i * 11 % strength + r.random()) / strength), round(r.randrange(13, 24) * size / MULLET)
        def leap(x):
            """Out and back in one clean arc, with a small splash at both ends."""
            arc = []
            for k in range(21):
                t = k / 20
                arc.append((0 if t < .35 else 1 if t < .62 else 2, x + 34 * t * size / MULLET, high * 4 * t * (1 - t), 33))
            wet = drop.height / 2
            return [(3, x, wet, 70)] + arc + [(3, x + 34 * size / MULLET, wet, 90), (None, x + 34, 0, 60)]
        frames = []
        for k in range(3):
            frames += leap(k * 58) + [(None, 0, 0, r.randrange(260, 1100))]
        frames.append((None, 0, 0, r.randrange(900, 3600)))
        out.append(track(*tools, "Leaping mullet %d" % (i + 1), "leap%d" % (i + 1), (x, 0, z), [up, level, down, drop],
                         [("start", [(None, 0, 0, 500 + 170 * i)], [["run"], ["away"]], 1),
                          ("away", [(None, 0, 0, 2500)], [["run"], ["away"]], 1),
                          ("run", frames, [["run"], ["away"]], 1, LOW)]))
    return out


def shrimp_run(spot, tools):
    """At night shrimp leave the mud and ride the tide toward the inlet near the surface."""
    from life import track
    if spot.slug not in ("harbour", "dunlawton", "creek", "lighthouse"):
        return []
    out = []
    for i in range(8):
        # Lifted a little: the night tint would hide them, and in a light they do shine.
        from PIL import ImageEnhance
        lit = school(("jetty", 15), 10, 16, (110, 30), 7 * i)
        bright = ImageEnhance.Brightness(lit.convert("RGB")).enhance(1.5)
        bright.putalpha(lit.getchannel("A"))
        pics = [bright, bright]
        pics[1] = pics[0].resize((pics[0].width - 2, pics[0].height), Image.Resampling.NEAREST)   # a flick of the legs
        go = [(k // 2 % 2, -950 + 3 * k, 3 * math.sin(k / 9 + i), 120) for k in range(634)]
        out.append(track(*tools, "Shrimp run %d" % (i + 1), "run%d" % (i + 1), (0, -20 - 7 * i, 3), pics,
                         [("start", [(None, 0, 0, 500 + 9500 * i)], [["run"], ["away"]], 1),
                          ("away", [(None, 0, 0, 3000)], [["run"], ["away"]], 1),
                          ("run", go, [["run"], ["away"]], 1, NIGHT)]))
    return out


def crawl(spot, tools, title, kind, width, column, top, ms, span=70, order=(0, 1, 2, 3)):
    """A slow bottom animal following the bed from one column to another and back. ms: time for each px."""
    from life import track, GROUND_LEFT, GROUND_TOP
    from motion import both, cycle
    pics = [art("wild", kind, width)] if isinstance(kind, int) else cycle(kind, width)
    if len(pics) == 1:
        order = (0,)
    foot = max(p.getbbox()[3] for p in pics)
    pics = both([p.crop((0, 0, p.width, foot)) for p in pics])
    n = len(pics) // 2

    def at(k):
        return GROUND_TOP - min(top[column + k - width // 2:column + k + width // 2 + 1]) + foot / 2 - 1
    there = [(order[k % len(order)], k, at(k), ms) for k in range(span)]
    back = [(n + order[k % len(order)], k, at(k), ms) for k in range(span - 1, -1, -1)]
    return track(*tools, title, title.lower().replace(" ", "-"), (GROUND_LEFT + column, 0, -1), pics,
                 [("start", there + [(0, span - 1, at(span - 1), 4000)] + back + [(n, 0, at(0), 5000)], [["start"]], 1)])


def terns(spot, tools):
    """Royal terns beating along the inlet, looking down for fish."""
    from life import track
    from motion import beat, both, cycle, fly
    pics = both(cycle("tern", 9))
    out = []
    for i in range(2):
        speed, high = 42 + 9 * i, 52 + 21 * i
        def way(sign, first):
            return fly(lambda t: (sign * (-600 + speed * t), 7 * math.sin(t * 1.1 + i) + 2 * math.sin(t * 2.7)), 1200 / speed,
                       beat((0, 1, 2, 3, 2, 1), 70, first))
        out.append(track(*tools, "Royal tern %d" % (i + 1), "tern%d" % (i + 1), (0, high, 25 + 3 * i), pics,
                         [("start", [(None, 0, 0, 4000 + 17000 * i)], [["out"]], 1), ("out", way(1, 0), [["away"]], 1),
                          ("away", [(None, 0, 0, 15000)], [["back"]], 1), ("back", way(-1, 4), [["gone"]], 1),
                          ("gone", [(None, 0, 0, 26000)], [["out"]], 1)]))
    return out


def drift(spot, tools, title, name, width, y, speed, order, ms, delay, bob=4):
    """A swimmer crossing under water on its own stroke, then coming back."""
    from life import track
    from motion import beat, both, cycle, fly
    pics = both(cycle(name, width))
    n = len(pics) // 2
    stroke = len(order) * ms / 1000

    def where(way):
        # It gains a little on each stroke and slows between them.
        return lambda t: (way * (-950 + speed * (t + stroke * .11 * math.sin(2 * math.pi * t / stroke))),
                          bob * math.sin(t / 2.7))
    span = 1900 / speed
    return track(*tools, title, title.lower().replace(" ", "-"), (0, y, 3), pics,
                 [("start", [(None, 0, 0, delay)], [["out"]], 1), ("out", fly(where(1), span, beat(order, ms)), [["gone"]], 1),
                  ("gone", [(None, 0, 0, 2 * delay)], [["back"]], 1),
                  ("back", fly(where(-1), span, beat(order, ms, n)), [["start"]], 1)])


def alligator(tools):
    """In Spruce Creek: eyes and back, drifting. Then only water."""
    from life import track
    from pathlib import Path
    from river import pixel_art
    a = Image.open(Path(__file__).with_name("gator.png")).transpose(FLIP)
    a = a.resize((30, max(4, round(30 * a.height / a.width))), Image.Resampling.LANCZOS)      # a ten-footer
    a.putalpha(a.getchannel("A").point(lambda v: min(255, v * 2)))
    a = pixel_art(a, 14)
    pics = [a, a.crop((0, 0, a.width, a.height - 2)), a.crop((0, 0, a.width, max(1, a.height - 4)))]
    glide = [(0, k, a.height / 2, 520) for k in range(76)]
    sink = [(1, 75, pics[1].height / 2, 500), (2, 75, pics[2].height / 2, 500), (None, 0, 0, 14000)]
    rise = [(2, 0, pics[2].height / 2, 500), (1, 0, pics[1].height / 2, 500)]
    return track(*tools, "Alligator", "alligator", (-60, 0, 24), pics, [("start", rise + glide + sink, [["start"]], 1)])


def cormorant(x, y, tools):
    from life import track
    a = art("wild", 7, 12)
    return track(*tools, "Cormorant", "cormorant", (x - 540, y, 34), [a],
                 [("start", [(0, 0, a.height / 2, 5200), (0, 1, a.height / 2, 260), (0, 0, a.height / 2, 240)], [["start"]], 1)])


def sandpipers(spot, tools):
    """They chase the edge of the water on the low tide: a quick run, a stop, a run back."""
    from life import track
    out = []
    for i, x in enumerate({"island": (420, 470, 575), "lighthouse": (470, 590), "jetty": (300, 335)}.get(spot.slug, ())):
        stand, run = art("wild", 14, 6), art("wild", 15, 7)
        pics = [stand, run, stand.transpose(FLIP), run.transpose(FLIP)]
        d = 26 + 6 * i
        def at(n, dx, ms):
            return n, dx, pics[n].height / 2, ms
        seqs = [("start", [(None, 0, 0, 700 + 400 * i)], [["feed"], ["gone"]], 1),
                ("gone", [(None, 0, 0, 2500)], [["feed"], ["gone"]], 1),
                ("feed", [at(0, 0, 1300 + 500 * i)] + [at(k % 2, 2 * k, 70) for k in range(1, d // 2 + 1)]
                 + [at(0, d, 1700)] + [at(2 + k % 2, d - 2 * k, 70) for k in range(1, d // 2 + 1)], [["feed"], ["gone"]], 1, LOW)]
        out.append(track(*tools, "Sandpiper %d" % (i + 1), "sandpiper%d" % (i + 1), (x - 540, 2, 34), pics, seqs))
    return out


def tracks(spot, top, tools):
    out = anglers(spot, tools) + fiddlers(spot, tools) + mullet_run(spot, tools) + shrimp_run(spot, tools)
    out += sandpipers(spot, tools)
    here = spot.slug
    if here in ("island", "jetty", "lighthouse"):
        out.append(crawl(spot, tools, "Horseshoe crab", "horseshoe", 15, 820 + 40 * spot.index, top, 420))
        out.append(crawl(spot, tools, "Hermit crab", 3, 6, 1120 + 30 * spot.index, top, 520, 36))
        out += terns(spot, tools)
    if here in ("jetty", "dunlawton"):
        out.append(crawl(spot, tools, "Stone crab", "stonecrab", 9, 960 + 20 * spot.index, top, 700, 14))
    if here in ("jetty", "lighthouse"):
        out.append(drift(spot, tools, "Green turtle", "turtle", 27, -62, 21, (0, 1, 2, 3, 3, 1), 230, 21000, 5))
    if here in ("harbour", "lighthouse", "jetty"):
        out.append(drift(spot, tools, "Moon jelly", "jelly", 9, -44, 6, (0, 1, 2, 2, 3, 0), 260, 6000, 7))
    if here == "creek":
        out.append(alligator(tools))
    if here in ("dunlawton", "harbour"):
        out.append(cormorant(*{"dunlawton": (703, 11), "harbour": (578, 24)}[here], tools))
    return out
