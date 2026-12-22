"""Florida props on Safety Cove's foreground and midground layers.

Safety Cove's near and middle layers are Pacific-Northwest cliffs, pines and boulders. Halifax keeps their
places, depths and parallax but repaints them with river props cut from two ElevenLabs Nano Banana 3
sheets (props1.png, props2.png): pilings, an oyster bar, mangrove islands, cabbage palms, slash pines,
a spoil island and a channel marker. Each time of day takes the colour shift of the stock layer it replaces.
Sand strips, drift sticks and small rocks stay as they are. Trees that only sat on top of cliffs go.
"""
from pathlib import Path
from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent
SHEETS = [HERE / "props1.png", HERE / "props2.png"]
NAMES = ["mangrove", "palms", "palm", "pines", "pilings", "marker", "oysters", "spoil"]

# Stock layers kept unchanged (Florida enough): sand strips, drift sticks, small rocks.
KEEP = {
    "-35_layer-1556", "-35_layer-6853", "-35_layer-6859", "-36_+4_layer-6857", "-30_layer-6813",
    "-29_layer-1558", "-25_layer-6812", "-21_layer-1495", "-21_layer-1518", "-21_layer-6809",
    "-21_+4_layer-1545", "-15_layer-6808", "-11_layer-1521", "-11_layer-6807", "-6_layer-6806",
    "-4_-1_layer-6779", "-4_layer-1507", "-1_layer-6811", "+10_-2_layer-6819", "+10_layer-1520",
    "+14_-1_layer-6820", "+18_+2_layer-1537", "+18_+5_layer-1538",
    "+18_+6_layer-1536",
}
# Stock layer -> (prop, tallest it may be in game pixels).
REPLACE = {
    "-36_layer-6815": ("pilings", 44),
    "-36_layer-6821": ("oysters", 22),
    "+3_layer-6826": ("mangrove", 59),
    "+10_-1_layer-6849": ("palms", 72),
    "+10_layer-6825-copy": ("mangrove", 46),
    "+14_-1_layer-6817": ("oysters", 16),
    "+14_layer-6824": ("pines", 92),
    "+18_-1_layer-6845": ("spoil", 40),
    "+18_layer-6842": ("palm", 80),
    "+25_-1_layer-6840": ("mangrove", 28),
    "+25_layer-6841": ("palms", 70),
    "+25_+1_layer-6844": ("marker", 30),
}


def cut(sheet):
    """The eight props of one sheet, by row bands and the three widest column gaps in each band."""
    img = Image.open(sheet).convert("RGB")
    w, h = img.size
    px = img.load()
    mask = Image.new("L", img.size, 0)
    m = mask.load()
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            if not (r > 170 and b > 150 and g < 130):
                m[x, y] = 255
    mask = mask.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))
    m = mask.load()
    rows = [any(m[x, y] for x in range(0, w, 2)) for y in range(h)]
    bands, y = [], 0
    while y < h:
        if rows[y]:
            y0 = y
            while y < h and rows[y]:
                y += 1
            if y - y0 > 20:
                bands.append((y0, y))
        y += 1
    if len(bands) != 2:
        raise ValueError("Expected two rows of props, found %d" % len(bands))
    props = []
    for y0, y1 in bands:
        cols = [any(m[x, y] for y in range(y0, y1)) for x in range(w)]
        runs, x = [], 0
        while x < w:
            if cols[x]:
                x0 = x
                while x < w and cols[x]:
                    x += 1
                runs.append([x0, x])
            x += 1
        gaps = sorted(range(len(runs) - 1), key=lambda i: runs[i][1] - runs[i + 1][0])[:3]
        cuts = sorted(gaps)
        groups, start = [], 0
        for i in cuts + [len(runs) - 1]:
            groups.append((runs[start][0], runs[i][1]))
            start = i + 1
        for x0, x1 in groups:
            box = (x0, y0, x1, y1)
            prop = despill(img.crop(box)).convert("RGBA")
            prop.putalpha(mask.crop(box).filter(ImageFilter.MinFilter(5)))
            props.append(prop.crop(prop.getbbox()))
    return dict(zip(NAMES, props))


def despill(img):
    """Take the magenta background's tint out of edge pixels."""
    def fix(p):
        r, g, b = p
        extra = min(r, b) - g
        return (r - extra, g, b - extra) if extra > 0 else p
    out = img.copy()
    out.putdata([fix(p) for p in img.getdata()])
    return out


_CACHE = {}


def props(i):
    """Props from sheet i (0 or 1), cut once."""
    if i not in _CACHE:
        _CACHE[i] = cut(SHEETS[i])
        if i == 1:
            # The second sheet's mangrove is cut off square at the foot: use the first one, turned round.
            _CACHE[i]["mangrove"] = props(0)["mangrove"].transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    return _CACHE[i]


def fitted(prop, width, height, tallest):
    """Scale a prop to fit (width, min(height, tallest)) and make it pixel art."""
    from river import pixel_art
    k = min(width / prop.width, min(height, tallest) / prop.height)
    small = prop.resize((max(1, round(prop.width * k)), max(1, round(prop.height * k))), Image.Resampling.LANCZOS)
    small.putalpha(small.getchannel("A").point(lambda a: min(255, round(a * 1.9))))  # keep thin trunks whole
    return pixel_art(small, 16)


def shift(stock_day, stock_time):
    """Per-channel colour ratio of a stock layer's time-of-day variant to its day variant (opaque pixels)."""
    def mean(img):
        r = g = b = n = 0
        for (pr, pg, pb, pa) in img.getdata():
            if pa > 128:
                r, g, b, n = r + pr, g + pg, b + pb, n + 1
        return (r / n, g / n, b / n) if n else (1, 1, 1)
    d, t = mean(stock_day), mean(stock_time)
    return tuple(min(2.0, tv / max(1.0, dv)) for dv, tv in zip(d, t))


def paint(prop, rect, size, ratio):
    """A full texture of `size` with the prop bottom-centred in the sprite rect (Unity rect: y from the bottom)."""
    w, h = size
    x, y, rw, rh = rect
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    r, g, b = ratio
    lit = Image.merge("RGBA", [c.point(lambda v, k=k: min(255, round(v * k))) for c, k in zip(prop.split()[:3], (r, g, b))] + [prop.getchannel("A")])
    top = h - (y + rh)  # rect top in image rows
    out.paste(lit, (round(x + (rw - prop.width) / 2), round(top + rh - prop.height)), lit)
    return out


def whole(st):
    """Draw the sprite's whole rectangle: textureRect = rect, and a 4-vertex quad around the pivot."""
    import struct
    rd, r = st["m_RD"], st["m_Rect"]
    rd["textureRect"] = {k: r[k] for k in ("x", "y", "width", "height")}
    rd["textureRectOffset"] = {"x": 0.0, "y": 0.0}
    px, py = st["m_Pivot"]["x"] * r["width"], st["m_Pivot"]["y"] * r["height"]
    x0, x1, y0, y1 = -px, r["width"] - px, -py, r["height"] - py
    vd = rd["m_VertexData"]
    vd["m_VertexCount"] = 4
    vd["m_DataSize"] = struct.pack("<12f", x0, y1, 0, x1, y1, 0, x0, y0, 0, x1, y0, 0) + bytes(32)
    rd["m_IndexBuffer"] = struct.pack("<6H", 0, 1, 2, 2, 1, 3)
    rd["m_SubMeshes"][0].update(indexCount=6, vertexCount=4)
