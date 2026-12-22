"""Real places on the river, generated from photographs of them (credits in Guide.txt): the Ponce de Leon Inlet
Lighthouse, the shore of the inlet as seen from a boat, a Halifax River marina, the marsh of Spruce Creek, the rock jetty
and the bars inside the inlet."""
from functools import cache
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
FLIP = Image.Transpose.FLIP_LEFT_RIGHT
TOWER = 107                 # px tall: puts the lantern where beacon.py's beam starts


@cache
def piece(name, height, colours=28):
    from river import pixel_art
    a = Image.open(HERE / ("place-%s.png" % name)).convert("RGBA")
    a = a.resize((round(a.width * height / a.height), height), Image.Resampling.LANCZOS)
    a.putalpha(a.getchannel("A").point(lambda v: min(255, round(v * 1.5))))
    return pixel_art(a, colours)


def lay(im, time, art, x, y=0):
    """Stand a picture on the bank at height y, cut at the edges of the bank picture."""
    from estuary import tint
    a = tint(art, time)
    if time in ("dawn", "dusk"):    # keep the greens and reds beside the palms, which the game lights itself
        solid = a.getchannel("A")
        a = Image.blend(art.convert("RGB"), a.convert("RGB"), .5).convert("RGBA")
        a.putalpha(solid)
    left, right = max(0, -x), min(a.width, im.width - x)
    if right > left:
        im.alpha_composite(a.crop((left, 0, right, a.height)), (x + left, 310 - y - a.height))


def inlet_shore(im, time):
    """The rock wall, hammock and beach pavilions along the inlet: two stretches, turned about to avoid repeats."""
    one, two = piece("shore1", 25), piece("shore2", 25)
    x = -40
    for i in range(9):
        a = (one, two, one.transpose(FLIP), two.transpose(FLIP))[i % 4]
        lay(im, time, feather(a, 14) if i else a, x)
        x += a.width - 14
        if x > 1080:
            break


def lighthouse(im, time):
    a = piece("tower", TOWER)
    lay(im, time, a, 540 - a.width // 2, 4)


def marina(im, time):
    lay(im, time, piece("marina", 46, 64), 186)


def feather(art, width=26):
    """Thin out the left edge with a pixel pattern, so one stretch grows into the last instead of ending in a line."""
    from beacon import BAYER
    out = art.copy()
    px = out.load()
    for x in range(min(width, out.width)):
        for y in range(out.height):
            if BAYER[y % 4][x % 4] >= 16 * (x + 1) / (width + 1):
                px[x, y] = (0, 0, 0, 0)
    return out


def slope_ends(art, reach, share=.62):
    """Let both ends sink away into the water."""
    out = Image.new("RGBA", art.size)
    for x in range(art.width):
        near = min(x, art.width - 1 - x)
        drop = round(art.height * share * max(0, 1 - near / reach) ** 2)
        out.paste(art.crop((x, 0, x + 1, art.height - drop)), (x, drop))
    return out


def under(art, rows):
    """art with its lowest rows under water."""
    return art.crop((0, 0, art.width, art.height - rows))


def spruce_creek(im, time):
    """Cordgrass before pines, oaks and cabbage palms. High water covers the mud and the oysters at its foot."""
    from tide import low
    one, two = piece("marsh1", 62, 40), piece("marsh2", 60, 40)
    x = -60
    for i in range(6):
        a = (one, two.transpose(FLIP), two, one.transpose(FLIP))[i % 4]
        a = a if low(time) else under(a, 6)
        lay(im, time, feather(a) if i else a, x)
        x += a.width - 26
        if x > 1080:
            break


WALK = 26                   # height of the jetty's walkway above the water


def jetty(im, time):
    """The North Jetty: dark granite with a railed walkway, stepping down into the sea at its end."""
    from tide import low
    one, two = piece("jetty1", 33, 40), piece("jetty2", 33, 40).transpose(FLIP)
    left = 366
    run = Image.new("RGBA", (one.width + two.width - 2, 33))
    run.alpha_composite(one, (0, 0))
    run.alpha_composite(two, (one.width - 2, 0))
    blocks = one.crop((0, 0, 66, 33))                       # the plain rocks at the shore end
    end = left + run.width - 30
    for i, sunk in enumerate((26, 22, 17, 12, 7, 3)):       # farthest first
        lay(im, time, under(blocks, sunk), end + (5 - i) * 13)
    for i, sunk in enumerate((20, 13, 6)):
        lay(im, time, under(blocks.transpose(FLIP), sunk), left - 34 + i * 12)
    if not low(time):
        # The weed line is covered: show dry stone down to the water.
        dry = run.crop((40, 14, run.width, 22))
        run.paste(dry, (0, 25))
        run.paste(run.crop((60, 14, 100, 22)), (run.width - 40, 25))
    lay(im, time, run, left)


def sandbar(im, time):
    """Disappearing Island: a wide bar with mangroves on the low, a strip of green on the flood."""
    from tide import low
    a = piece("bar", 40, 40)
    a = slope_ends(a, 90) if low(time) else slope_ends(under(a, 21), 60, .95)
    lay(im, time, a, 545 - a.width // 2)


def pier(im, time):
    """Harbour Village's covered fishing pier. Its deck stands 15 px above the water, one foot to 2.6 px."""
    lay(im, time, piece("pier", 49), 497)


def condos(im, time):
    """Harbour Village's own buildings: teal gables, white columns, balconies on the river. Set back behind the marina."""
    for height, x, turned in ((66, 372, True), (74, 146, False)):
        a = piece("condo", height, 40)
        a = a.transpose(FLIP) if turned else a
        lay(im, time, a, x, 8)
        if time in ("dusk", "night"):
            lamps(im, a, x, 310 - 8 - height, 4 if time == "night" else 9)


def lamps(im, art, x, top, one_in):
    """Somebody is home: warm light in some of the building's own dark window panes."""
    from random import Random
    home = Random(x)
    storey = art.height * .172
    lit = {(c, f): home.randrange(one_in) == 0 for c in range(art.width // 9 + 1) for f in range(4)}
    for f in range(4):
        for v in range(round(art.height * .2 + f * storey), round(art.height * .2 + (f + .66) * storey)):
            for u in range(art.width):
                r, g, b, solid = art.getpixel((u, v))
                if solid and b >= r and r + g + b < 260 and lit[u // 9, f]:
                    im.putpixel((x + u, top + v), (244, 196, 112, 255))
