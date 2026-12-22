"""Original east-facing shoreline. North (marina) is left."""

import random
import estuary
from PIL import Image, ImageDraw

TIMES = {
    "dawn": "263850 445469 607175 989477 dab68d ffd5ac 975f63",
    "day": "153745 215451 45765a 89a65a c8cf96 fff0cd c87952",
    "dusk": "302e4a 51425b 845568 b96f60 ee9a66 ffce85 ca5652",
    "night": "0a1930 13283c 203b50 31495c 52637a ffe39d 995452",
}


def shore(time):
    r = random.Random(711)
    c = ["#" + s for s in TIMES[time].split()]
    a = Image.new("RGBA", (1080, 310))
    d = ImageDraw.Draw(a)

    def box(x, y, w, h, k):
        d.rectangle((x, 310 - y - h, x + w - 1, 309 - y), c[k])

    def line(x, y, u, v, k):
        d.line((x, 309 - y, u, 309 - v), c[k])

    def grove(start, end, base, scale):
        estuary.grove(a,time,r,start,end,base,scale)

    def palm(x,h):
        estuary.place(a,time,'hammock',0,x,4,h,x%3==0)

    grove(0, 1080, 13, 8)
    from places import condos

    condos(a, time)
    for x in range(160, 880, 17):
        palm(x, r.randint(23, 39))
    grove(0, 294, 10, 5)
    grove(315, 1080, 14, 9)
    from places import marina
    marina(a, time)
    from places import pier
    pier(a, time)
    for _ in range(400):
        box(r.randrange(1080), r.randrange(3), r.randint(1, 7), 1, r.choice([0, 1, 2]))
    return a
