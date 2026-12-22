"""Load Gemini scenery tiles with a per-time palette, keeping the engine sky transparent."""

from PIL import Image, ImageOps
from functools import cache
from pathlib import Path


@cache
def sheet(asset):
    im = Image.open(Path(__file__).with_name(asset + ".jpg")).convert("RGBA")
    im.putdata(
        [
            (0, 0, 0, 0) if g > max(r, b) + 20 else (r, min(g, max(r, b) + 3), b, 255)
            for r, g, b, a in im.get_flattened_data()
        ]
    )
    return im


@cache
def tile(kind, n, width, time):
    image = sheet(kind)
    if kind == "clouds":
        edges = [0, 403, 720, 1024]
        rect = (0, edges[n], 1024, edges[n + 1])
    else:
        x = (n % 2) * 672
        y = (n // 2) * 378
        rect = (x, y, x + 672, y + 378)
    layer = image.crop(rect)
    layer = layer.crop(layer.getbbox())
    layer = layer.resize(
        (width, round(width * layer.height / layer.width)), Image.Resampling.LANCZOS
    )
    alpha = layer.getchannel("A").point(lambda a: 255 if a >= 110 else 0)
    colors = {
        "dawn": ("#363958", "#ffe5c5"),
        "dusk": ("#312849", "#ffb678"),
        "night": ("#10192c", "#546488"),
        "day": ("#183149", "#fff4d9"),
    }
    tone = ImageOps.colorize(layer.convert("L"), *colors[time])
    blend = {"day": 0.12, "dawn": 0.64, "night": 0.95, "dusk": 0.78}[time]
    result = Image.blend(layer.convert("RGB"), tone, blend)
    result.putalpha(alpha)
    return result


def cloudscape(index):
    """The four clouds as (daylight picture, left edge, height of the foot) on the 1080 px sky."""
    shift = [0, 85, -65, 30, -120, 65][index - 1]
    def clean(img):
        """Take the green backdrop's tint out of the cloud's edge."""
        img = img.copy()
        img.putdata([(r, min(g, max(r, (r + b) // 2)), b, a) for r, g, b, a in img.get_flattened_data()])
        return img
    return [(clean(tile("clouds", n, w, "day")), x + shift, y)
            for n, x, y, w in [(2, 150, 35, 305), (2, 609, 24, 340), (0, 234, 70, 273), (1, 592, 110, 285)]]


def backdrop(base, index, time):
    out = Image.new("RGBA", base.size)
    far_shore(out, index, time)
    out.alpha_composite(base)
    return out


def far_shore(out, index, time):
    """Fill the gap between the perspective water plane and the estuary."""
    from PIL import ImageDraw
    import random, math

    r = random.Random(index)
    water, glint, land, light = {
        "day": ("#729ca4", "#acc6be", "#547673", "#6f9180"),
        "dawn": ("#ad9994", "#ffdcad", "#676378", "#918489"),
        "dusk": ("#a27377", "#ffb578", "#604558", "#935d67"),
        "night": ("#212e46", "#465370", "#172334", "#27384a"),
    }[time]
    d = ImageDraw.Draw(out)
    d.rectangle((0, 279, 1079, 309), water)
    for i in range(700):
        x = r.randrange(1080)
        y = r.randrange(279, 310)
        d.line((x, y, x + r.randrange(1, 14), y), glint if i % 4 else land)
    if index == 5:
        d.line((0, 278, 1079, 278), glint)
        return
    for x in range(0, 1080, 2):
        height = 3 + int(2 * math.sin(x / 24) + 2 * math.cos(x / 39)) + r.randrange(3)
        if index in (3, 6):
            height += 2
        d.rectangle((x, 277 - height, x + 3, 280), land)
        d.line((x, 277 - height, x + 2, 277 - height), light)
