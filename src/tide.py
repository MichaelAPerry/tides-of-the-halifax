"""The tide. The Halifax has two highs and two lows a day, about three feet at Ponce Inlet.

The game's water stays at one level, so the land moves instead. Dawn and dusk are low water: mud, sand and
oyster bars lie bare below the bank and the near roots and pilings stand tall. Day and night are high water:
the flats are gone and the near roots, bars and pilings sit lower. Animals follow it through the game's own
time-of-day flags.
"""
import random
from functools import cache
from PIL import Image, ImageEnhance

DAWN, DAY, DUSK, NIGHT = 1, 2, 4, 8
LOW, HIGH = DAWN | DUSK, DAY | NIGHT
LOW_TIMES = ("dawn", "dusk")
RISE = 7                                                  # px the near water covers at high tide
SINKS = {"pilings": 8, "oysters": 11, "spoil": 7}         # still props, px under water at high tide
MUD, SHELLS, SAND, BAR = range(4)                         # cells of tide.png
# What lies bare at each place: ground strip, extra strips on top, and the columns where the bank meets water.
FLATS = {
    "harbour": (MUD, (SHELLS, BAR, SHELLS), [(0, 186), (682, 1080)]),    # not the marina or the pier
    "dunlawton": (MUD, (BAR, BAR, SHELLS), [(0, 496), (642, 1080)]),                 # not the boat channel
    "creek": (MUD, (BAR, SHELLS, SHELLS), [(0, 492), (590, 1080)]),
    "lighthouse": (SAND, (SAND,), [(0, 1080)]),
    "jetty": (SAND, (SAND,), [(0, 392)]),
    "island": (SAND, (SAND,), [(250, 815)]),
}


def low(time):
    return time in LOW_TIMES


@cache
def strip(cell, width, height):
    from lagoon import cells
    from river import pixel_art
    return pixel_art(cells("tide")[cell].resize((width, height), Image.Resampling.LANCZOS), 14)


def lit(img, time):
    """The strip in the light of the hour, matching the shoreline art."""
    from estuary import tint
    return tint(img, time)


def flats(spot, time):
    """The bare ground in front of the bank, one 1080 by 310 picture. Empty at high water."""
    out = Image.new("RGBA", (1080, 310))
    if not low(time):
        return out
    ground, extras, spans = FLATS[spot.slug]
    r = random.Random("tide" + spot.slug)
    for a, b in spans:
        x = a - 20
        while x < b:
            w = r.randrange(74, 128)
            h = r.randrange(6, 13)
            left = min(max(x, a), b - w)      # whole strips only, so every flat ends in a natural taper
            s = lit(strip(ground, w, h), time)
            out.alpha_composite(s, (left, 310 - h + r.randrange(4)))
            x += int(w * .62)
        x = a + r.randrange(10, 60)
        while x < b - 40:
            w = r.randrange(38, 66)
            cell = r.choice(extras)
            if x + w > b:
                break
            h = max(6, round(w * (.2 if cell == BAR else .16)))
            s = lit(strip(cell, w, h), time)
            out.alpha_composite(s, (x, 310 - h - r.randrange(3)))
            x += w + r.randrange(28, 120)
    return out


def wet(prop, rows):
    """The band the water has just left, darker than the dry wood above."""
    out = prop.copy()
    part = prop.crop((0, prop.height - rows, prop.width, prop.height))
    dark = ImageEnhance.Brightness(part).enhance(.68)
    dark.putalpha(part.getchannel("A"))
    out.paste(dark, (0, prop.height - rows))
    return out


def level(prop, name, time):
    """A still prop at the hour's water level."""
    sink = min(SINKS.get(name, 0), prop.height // 2)
    if not sink:
        return prop
    return wet(prop, sink) if low(time) else prop.crop((0, 0, prop.width, prop.height - sink))


def drowned(pic, rows):
    """A near root clump with its lowest rows under water. The game draws tracks over the water, so they are cut."""
    return pic.crop((0, 0, pic.width, pic.height - rows)) if rows else pic


def cycle(states):
    """Pictures and actions for a near root clump that sways and that the tide drowns and bares again.

    states: the clump in each wind state. The water comes up or goes down over one round, in the lull."""
    import wind
    n = len(wind.ROUND)
    rise = [(s % wind.BEAT, RISE * k // (n - 1)) for k, s in enumerate(wind.ROUND)]
    need = {(s, r) for s in range(wind.STATES) for r in (0, RISE)} | {(s, q) for s, r in rise for q in (r, RISE - r)}
    keys = sorted(need)
    pics, index = wind.distinct([drowned(states[s], r) for s, r in keys])
    number = dict(zip(keys, index))

    def shown(pairs):
        return [(number[k], 0, pics[number[k]].height / 2, wind.STEP) for k in pairs]
    first = number[0, 0]
    return pics, [("start", [(first, 0, pics[first].height / 2, 100)], [["low"], ["high"]], 1),
                  ("low", shown([(s, 0) for s in wind.ROUND]), [["low"], ["flood"]], 1, LOW),
                  ("flood", shown(rise), [["high"], ["ebb"]], 1),
                  ("high", shown([(s, RISE) for s in wind.ROUND]), [["high"], ["ebb"]], 1, HIGH),
                  ("ebb", shown([(s, RISE - r) for s, r in rise]), [["low"], ["flood"]], 1)]


RACCOONS = {"harbour": 250, "dunlawton": -150, "creek": -95}       # where one stops to feed, px from the centre


def raccoon(spot, tools):
    """At low water a raccoon walks in along the flats, feels for oysters and eats. It leaves on the flood."""
    if spot.slug not in RACCOONS:
        return []
    from lagoon import cells
    from life import track, FLIP
    from river import pixel_art
    from motion import cycle
    pics = cycle("raccoon", 12)                           # nose to tail, about the height of a heron
    foot = max(p.getbbox()[3] for p in pics)
    pics = [p.crop((0, 0, p.width, foot)) for p in pics]
    k = 12 / cells("tide")[8].width
    pics += [pixel_art(p.resize((round(p.width * k), round(p.height * k)), Image.Resampling.LANCZOS), 12)
             for p in cells("tide")[10:12]]
    n = len(pics)
    pics += [p.transpose(FLIP) for p in pics]
    side = 1 if RACCOONS[spot.slug] < 0 else -1               # it comes from the nearer end of the bank
    face = 0 if side > 0 else n
    def pose(c, x, ms, turn=False):
        i = c + (n - face if turn else face)
        return i, x, pics[i].height / 2, ms
    far = 560 - abs(RACCOONS[spot.slug])
    walk = [pose(j // 2 % 4, side * (j - far), 75) for j in range(far + 1)]
    home = [pose(j // 2 % 4, -side * j, 75, True) for j in range(far + 1)]
    feed = [pose(4, 0, 900), pose(4, side, 260), pose(4, 0, 420), pose(4, side, 260), pose(4, 0, 1500)]
    eat = [pose(5, 0, 2600), pose(5, 0, 1800)]
    hidden = [(None, 0, 0, 2500)]
    seqs = [("start", hidden, [["come"], ["away"]], 1),
            ("away", hidden, [["come"], ["away"]], 1),
            ("come", walk, [["feed"], ["leave"]], 1, LOW),
            ("feed", feed, [["eat", "feed", "look"], ["leave"]], 1, LOW),
            ("eat", eat, [["feed", "look"], ["leave"]], 1, LOW),
            ("look", [pose(0, 0, 2200)], [["feed"], ["leave"]], 1, LOW),
            ("leave", home, [["away"]], 1)]
    return [track(*tools, "Raccoon", "raccoon", (RACCOONS[spot.slug], 3, 34), pics, seqs)]


def spawns(scene):
    """Fish use the water the tide gives them: up along the edges on the high, down in the channel on the low."""
    from copy import deepcopy
    from river import BOTTOM, PREFIX
    out = []
    for s in scene["spawns"]:
        if s["fish"][len(PREFIX):] in BOTTOM:
            out.append(s)
            continue
        for flags, move in ((HIGH, 14), (LOW, -24)):
            t = deepcopy(s)
            t["timesOfDay"] = flags & s["timesOfDay"]
            if not t["timesOfDay"]:
                continue
            b = t["worldBounds"]
            top = min(-6.0, b["y"] + b["height"] + move)
            b["y"] = float(b["y"] + move)
            b["height"] = float(max(12, top - b["y"]))
            for p in t["points"]:
                p["y"] = min(int(top) - 2, p["y"] + move)
            out.append(t)
    scene["spawns"] = out
