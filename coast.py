"""Original pixel-art panoramas south of Harbour Village, centred on the boat at x=540."""

import random
import estuary
from PIL import Image, ImageDraw
from shore import TIMES
from tide import low

SLUGS = ("dunlawton", "lighthouse", "jetty", "island", "creek")
# white, white shade, stone light/mid/dark, sand, sand shade, brick light/mid/dark
EXTRA = {
    "dawn": "ffe9d6 b59a9c c4a59b 8b7f86 4d5265 efc79b b08f80 c97a68 a05458 663f50",
    "day": "fffbe8 a9bdb6 c9c7b0 8c968f 4c5f66 f4dfa8 c9ac78 d9694a b04638 742f35",
    "dusk": "ffd9a8 b57783 d18f78 8f6070 4b3a56 f5ae74 b56d66 e0644f a83f4c 642c48",
    "night": "8fa3ae 4c6274 536a78 344b5c 172a3c 71808a 465a69 7d4a52 59353f 33202f",
}
WHITE, SHADE, ROCK, STONE, DEEP, SAND, DUNE, RED, BRICK, DARK = range(7, 17)


class Scene:
    """Coordinates count up from the waterline at the bottom edge."""

    def __init__(self, slug, time):
        self.time = time
        self.r = random.Random(slug)
        self.night = time == "night"
        self.c = ["#" + s for s in (TIMES[time] + " " + EXTRA[time]).split()]
        self.lit = 5 if self.night else 1
        self.im = Image.new("RGBA", (1080, 310))
        self.d = ImageDraw.Draw(self.im)

    def box(self, x, y, w, h, k):
        self.d.rectangle((x, 310 - y - h, x + w - 1, 309 - y), self.c[k])

    def line(self, x, y, u, v, k):
        self.d.line((x, 309 - y, u, 309 - v), self.c[k])

    def grove(self, a, b, base, var, y=0, k=(2, 1, 0, 3)):
        estuary.grove(self.im,self.time,self.r,a,b,base,var,y)

    def palm(self,x,h,y=4):
        estuary.place(self.im,self.time,'hammock',int(x%5==0),x,y,h-y,x%2==0)

    def ripples(self, n=300, ks=(0, 1, 2)):
        for _ in range(n):
            self.box(
                self.r.randrange(1080),
                self.r.randrange(2),
                self.r.randint(2, 8),
                1,
                self.r.choice(ks),
            )

    def boat(self, x, y=0, s=1, top=True, hull=WHITE):
        """A boat at anchor, bow toward s."""
        from traffic import moor

        moor(self.im, self.time, ("console", "pontoon")[x % 3 == 0] if top else "skiff", x, y, s < 0)

    def person(self, x, y, k):
        from fauna import angler

        a = estuary.tint(angler(4 if k % 2 else 6, 11), self.time)
        a = a.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if x % 2 else a
        self.im.alpha_composite(a, (x - a.width // 2, 310 - y - a.height))

def dunlawton(p):
    """The Port Orange causeway: mangroves at both ends, the high bridge over the channel between them."""
    from traffic import bridge

    p.grove(0, 1080, 7, 6)
    bridge(p.im, p.time)
    for x in list(range(12, 210, 23)) + list(range(880, 1070, 21)):
        p.palm(x, p.r.randint(17, 25))
    p.grove(0, 236, 8, 6)
    p.grove(858, 1080, 8, 6)
    p.grove(362, 420, 6, 5)
    p.grove(668, 738, 7, 5)
    p.boat(612, 0, -1)


def lighthouse(p):
    """Ponce Inlet from the water: the red tower over a wind-pruned hammock and a wall of rock."""
    import places

    places.lighthouse(p.im, p.time)
    places.inlet_shore(p.im, p.time)
    for x in range(14, 1080, 58):  # the palms that move in the wind
        if abs(x - 540) > 26:
            p.palm(x, p.r.randint(26, 36), 7)


def jetty(p):
    p.grove(0, 330, 11, 7)
    for x in range(0, 452):  # dune ridge with sea oats
        h = max(2, 13 + p.r.randint(0, 1) - max(0, x - 330) // 11)
        p.box(x, 0, 1, h, SAND)
        p.box(x, 0, 1, max(1, h // 3), DUNE)
    for x in range(12, 400, 21):  # sea oats, moved by life.py
        w = p.r.randint(24, 34)
        estuary.tuft(p.im, p.time, 4 if x % 2 else 5, x + p.r.randrange(9), 9 - max(0, x - 330) // 11, w)
    from wind import streak

    for i, x in enumerate(range(870, 1080, 23)):  # foam lines seaward of the rocks; wind.py adds the breaking waves
        foam = estuary.tint(streak(6 + i % 2, 44 + 9 * (i % 3)), p.time)
        foam = foam.crop((0, 0, min(foam.width, 1080 - x), foam.height))
        p.im.alpha_composite(foam, (x, 303 - 3 * (i % 3)))
    import places

    places.jetty(p.im, p.time)
    p.ripples(380, (2, SHADE, WHITE))


def island(p):
    """Disappearing Island: a wide bar with a crowd at low water, a sliver with grass on the flood."""
    p.grove(0, 1080, 8, 5, 3, (2, 2, 1, 3))
    dry = low(p.time)
    import places

    places.sandbar(p.im, p.time)
    for x in (524, 543, 562):
        estuary.tuft(p.im, p.time, 5, x, 12 if dry else 4, p.r.randint(18, 24))
    if dry:
        for x, k in ((487, RED), (590, WHITE)):  # umbrellas
            p.box(x, 8, 1, 13, SHADE)
            for i, half in enumerate((8, 7, 5, 2)):
                p.box(x - half, 19 + i, half * 2 + 1, 1, k)
                p.box(x - half // 3, 19 + i, half // 3 * 2 + 1, 1, WHITE if k == RED else 6)
        for x, k in ((474, 6), (497, 1), (503, WHITE), (578, RED), (601, 1), (648, 6)):
            p.person(x, 8 if x < 610 else 6, k)
    for x, s, top in (
        (372, 1, 1),
        (425, -1, 1),
        (463, 1, 0),
        (556, -1, 1),
        (641, 1, 0),
        (694, -1, 1),
    ) if dry else ((372, 1, 1), (425, -1, 1), (694, -1, 1)):
        p.boat(x, 0, s, top)
    p.ripples(260, (1, 2, SHADE))


def creek(p):
    import places

    places.spruce_creek(p.im, p.time)
    foot = 7 if low(p.time) else 1
    for x in range(20, 1080, 96):  # palms and grass that move in the wind
        p.palm(x + p.r.randrange(30), p.r.randint(38, 50), 18)
    for x in range(0, 1080, 23):
        estuary.place(p.im, p.time, 'marsh', 1 if x % 3 == 0 else 0, x + p.r.randrange(9), foot, p.r.randint(9, 14), x % 2 == 0)
    p.ripples(260)


def coast(slug, time):
    if slug not in SLUGS:
        raise ValueError("Unknown coast " + slug)
    p = Scene(slug, time)
    globals()[slug](p)
    if slug in ("dunlawton", "lighthouse"):
        p.ripples()
    return p.im
