"""Bottlenose dolphins: full-body frames on the game's own animation tracks (where the stock otters were).

The art is one ElevenLabs Nano Banana 3 sheet (dolphins.png): 3 rows x 4 frames, level / nose-up /
nose-down, each a tail-beat cycle. The path is ours: a dolphin cruises under the surface, rolls up
through it and back down a few times, then turns and swims back. Like the otters, every frame is the
whole animal, so the game shows the part under the waterline when the camera goes below.
"""
import math
import random
import struct
from copy import deepcopy
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
SHEET = HERE / "dolphins.png"
STEP = 50  # ms per frame: twice the otters' rate, so a leap reads as one smooth arc
# Two pods: one close (where the near otter sat) and one farther out. Each pass crosses the whole
# river and starts and ends off screen, so a pod never appears or vanishes in view.
# Both keep close to the boat's own depth. The otters' -28 is so near the camera that perspective lifted the pod
# clear of the water whenever the view went under. 5 is in front of the near surface water (harbour.NEAR_WATER).
PODS = [dict(slot="-28_otter", name="Bottlenose Dolphin", length=70, x=0.0, span=1600, depth=24, rolls=3, size=3, z=1, leaps=True),
        dict(slot="+14_otter2", name="Bottlenose Dolphin Far", length=58, x=0.0, span=1560, depth=22, rolls=3, size=5, z=5)]


def frames(sheet=SHEET):
    """Cut the 12 dolphins out of the magenta sheet: rows level, up, down; 4 tail poses each."""
    img = Image.open(sheet).convert("RGB")
    w, h = img.size
    px = img.load()
    mask = Image.new("L", img.size, 0)
    m = mask.load()
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            if not (r > 170 and b > 170 and g < 120):
                m[x, y] = 255
    # Connected blobs by scanline flood fill; drop specks.
    seen = bytearray(w * h)
    blobs = []
    for y0 in range(h):
        for x0 in range(w):
            if m[x0, y0] and not seen[y0 * w + x0]:
                stack, box, n = [(x0, y0)], [x0, y0, x0, y0], 0
                seen[y0 * w + x0] = 1
                while stack:
                    x, y = stack.pop()
                    n += 1
                    box = [min(box[0], x), min(box[1], y), max(box[2], x), max(box[3], y)]
                    for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                        if 0 <= nx < w and 0 <= ny < h and m[nx, ny] and not seen[ny * w + nx]:
                            seen[ny * w + nx] = 1
                            stack.append((nx, ny))
                if n > 400:
                    blobs.append(box)
    from PIL import ImageFilter
    mask = mask.filter(ImageFilter.MinFilter(3))  # drop the JPEG's pink fringe
    if len(blobs) != 12:
        raise ValueError("Expected 12 dolphins, found %d" % len(blobs))
    blobs.sort(key=lambda b: (b[1] + b[3]) / 2)
    rows = [sorted(blobs[i:i + 4]) for i in (0, 4, 8)]
    out = []
    for row in rows:
        for x0, y0, x1, y1 in row:
            box = (x0 - 2, y0 - 2, x1 + 3, y1 + 3)
            rgba = img.crop(box).convert("RGBA")
            rgba.putalpha(mask.crop(box))
            out.append(rgba)
    # Half-way pitches, so a dolphin tips over its back instead of snapping from one angle to the next.
    for angle in (13, -13):
        for f in out[:4]:
            turned = f.rotate(angle, Image.Resampling.BICUBIC, expand=True)
            turned.putalpha(turned.getchannel("A").point(lambda v: 255 if v > 127 else 0))
            out.append(turned.crop(turned.getbbox()))
    return out


LEVEL, UP, DOWN, HALF_UP, HALF_DOWN = 0, 4, 8, 12, 16   # first of the four tail poses at each pitch
POSES = 20
SPLASH, RIPPLE = 2 * POSES, 2 * POSES + 1               # atlas slots after the right- and left-facing poses


def splash(length, big):
    """White water thrown up where a dolphin leaves or enters the surface (drawn, not generated)."""
    rnd = random.Random(length * 2 + big)
    w = max(7, round(length * (0.5 if big else 0.6)))
    h = max(4, round(length * 0.24)) if big else 3
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = img.load()
    white, foam = (246, 248, 244, 255), (200, 218, 226, 255)
    for x in range(w):
        px[x, h - 1] = foam if x % 3 else white  # the foam line on the water
    if big:
        for _ in range(w * h // 3):
            x = rnd.randrange(w)
            # Droplets sit higher toward the middle, like a crown of spray.
            top = int((h - 1) * (1 - abs(x - w / 2) / (w / 2)) ** 0.7)
            y = h - 2 - rnd.randrange(max(1, top))
            if 0 <= y < h:
                px[x, y] = white if rnd.random() < 0.7 else foam
    else:
        for x in range(1, w - 1, 2):
            px[x, h - 2] = white
    return img


def atlas(cut, length):
    """Scale every pose by one factor (level dolphin = length px), add left-facing copies and splashes."""
    from river import pixel_art
    k = length / cut[0].width
    small = []
    for f in cut:
        s = f.resize((max(1, round(f.width * k)), max(1, round(f.height * k))), Image.Resampling.LANCZOS)
        small.append(pixel_art(s, 12))
    small += [f.transpose(Image.Transpose.FLIP_LEFT_RIGHT) for f in small]
    small += [splash(length, True), splash(length, False)]
    return pack(small)


def pack(pics, limit=2000):
    """Pack images left to right in rows with 2 px gutters; returns (atlas, rects).

    The game's half-float texture coordinates are only exact to a pixel up to 2048, so rows wrap before that."""
    rects, x, y, tall, wide = [], 2, 2, 0, 0
    for f in pics:
        if x > 2 and x + f.width + 2 > limit:
            x, y, tall = 2, y + tall + 2, 0
        rects.append((x, y, f.width, f.height))
        x += f.width + 2
        tall, wide = max(tall, f.height), max(wide, x)
    img = Image.new("RGBA", (wide, y + tall + 2), (0, 0, 0, 0))
    for f, r in zip(pics, rects):
        img.paste(f, r[:2])
    return img, rects


def path(pod, member):
    """One dolphin's pass to the right: a list of (pose, x, y, wet) per STEP; y is the body centre, 0 = waterline.

    A pose is one of the pitches above plus a tail beat from 0 to 3. wet is None or (kind, sx, sy): a
    splash or ripple left standing on the water where the body went out or came back in. Between leaps the
    dolphin cruises under the surface; a leap is quick and clean: it speeds up, climbs nose-up, arcs through
    the air with the body still, and goes back in nose-down."""
    span, deep, leaps, L = pod["span"], pod["depth"], pod["rolls"], pod["length"]
    dx, lag, extra = POD[member]
    cruise = L / 30                     # px per STEP under water (two thirds of a body length a second)
    R, A, D = 8, 18, 8                  # STEPs climbing, in the air, diving
    fast = 2.0 * L / A                  # px per STEP in the air
    y0, launch, high = -deep - extra * L, -0.3 * L, 0.75 * L
    n = int(2 * span / cruise)
    r = random.Random(int(L))           # uneven gaps between leaps, the same every build
    starts = [int((i + 0.5 + r.uniform(-0.3, 0.3)) / leaps * n) + lag for i in range(leaps)]
    sh = max(4, round(L * 0.24))
    out, x, wet = [], -span + dx * L, None
    for f in range(n):
        beat = f // 4 % 4               # a little over one tail beat a second
        pose, y, speed, mark = LEVEL + beat, y0, cruise, None
        for event, s0 in enumerate(starts):
            u = f - s0
            # Only the near leader breaches once on the outbound crossing.
            # Every other breath barely brings the back above the surface.
            if member or event != 1 or not pod.get("leaps") or pod.get("returning"):
                if 0 <= u <= 56:
                    rise = math.sin(math.pi*u/56)**2
                    y = y0 + rise*(-.1*L-y0)
                    # A breath is a slow roll: head first, then the back and fin, then down again nose first.
                    for until, pitch in ((6, LEVEL), (11, HALF_UP), (21, UP), (26, HALF_UP), (31, LEVEL), (36, HALF_DOWN),
                                         (46, DOWN), (51, HALF_DOWN), (57, LEVEL)):
                        if u < until:
                            pose = pitch + (2 if 24 <= u <= 33 else beat)      # the back arched at the top
                            break
                    if 24 <= u <= 32:
                        mark = (RIPPLE,x,0.5)
                continue
            if 0 <= u < R:
                k = (u + 1) / R
                pose, y, speed = (HALF_UP if k < .3 else UP) + 1, y0 + k * k * (launch - y0), cruise + k * (fast - cruise)
            elif R <= u < R + A:
                v = (u - R) / (A - 1)
                pose = UP if v < .3 else HALF_UP if v < .43 else LEVEL if v < .57 else HALF_DOWN if v < .7 else DOWN
                pose, y, speed = pose + 1, launch + math.sin(math.pi * v) * high, fast
                if u == R:
                    mark = (SPLASH, x - 0.2 * L, sh / 2 - 1)
            elif R + A <= u < R + A + D:
                k = (u - R - A + 1) / D
                pose, y, speed = (HALF_DOWN if k > .7 else DOWN) + 1, launch + (1 - (1 - k) ** 2) * (y0 - launch), fast + k * (cruise - fast)
                if u == R + A:
                    mark = (SPLASH, x + 0.2 * L, sh / 2 - 1)
        if mark:
            wet = [mark, 0]
        here = None
        if wet:
            kind, sx, sy = wet[0]
            # The splash stands for 4 STEPs, then settles to a ripple line for 4 more.
            here = (kind, sx, sy) if wet[1] < 4 else (RIPPLE, sx, 0.5)
            wet[1] += 1
            if wet[1] >= 8:
                wet = None
        out.append((pose, x, y, here))
        x += speed
    return out


# Pod members: x offset and leap delay behind the leader (in lengths / STEPs), and how much deeper they cruise.
POD = [(0.0, 0, 0.0), (-1.4, 9, 0.1), (0.8, 4, 0.25), (-2.5, 15, 0.05), (-0.7, 19, 0.35)]


def vertices(rect, tw, th):
    x, y, w, h = rect
    x0, x1, y0, y1 = -w / 2, w / 2, -h / 2, h / 2
    # Unity's v runs up from the texture's bottom row.
    u0, u1 = x / tw, (x + w) / tw
    v0, v1 = 1 - (y + h) / th, 1 - y / th
    return b"".join(struct.pack("<3f2e", *v) for v in
                    ((x0, y0, 0, u0, v0), (x1, y0, 0, u1, v0), (x1, y1, 0, u1, v1), (x0, y1, 0, u0, v1)))


def compose(body, splash, dx, dy):
    """Body with a splash at (dx, dy) from its centre (y up), as one picture; returns it and its centre offset.

    The game draws only the first mesh of an animation frame, so a splash has to be part of the same picture."""
    bw, bh = body.size
    sw, sh = splash.size
    left, right = min(-bw / 2, dx - sw / 2), max(bw / 2, dx + sw / 2)
    bottom, top = min(-bh / 2, dy - sh / 2), max(bh / 2, dy + sh / 2)
    W, H = math.ceil(right - left), math.ceil(top - bottom)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    img.alpha_composite(body, (round(-bw / 2 - left), round(top - bh / 2)))
    img.alpha_composite(splash, (round(dx - sw / 2 - left), round(top - dy - sh / 2)))
    return img, (left + W / 2, bottom + H / 2)


def smooth(frames):
    """Finer steps between plain poses. Pictures with a splash in them stay put: they are centred differently."""
    from motion import glide
    out, run = [], []
    for f in frames:
        if f[0] <= 2 * POSES:
            run.append(f)
            continue
        out += glide(run) + [f]
        run = []
    return out + glide(run)


def anims(stock, objs, add, refs, sheet=SHEET):
    """Replace both otter tracks with dolphin pods, one track per dolphin; returns the new anims list."""
    cut = frames(sheet)
    out = []
    for pod in PODS:
        (src,) = [a for a in stock if a["name"] == pod["slot"]]
        img0, rects0 = atlas(cut, pod["length"])
        pics = [img0.crop((x, y, x + w, y + h)) for x, y, w, h in rects0]
        index = {}

        def picture(pose, mirror, wet, x, y):
            p = pose + (POSES if mirror else 0)
            if not wet:
                return p, x, y
            kind, sx, sy = wet
            dx, dy = round(sx - x), round(sy - y)
            key = (p, kind, dx, dy)
            if key not in index:
                im, (cx, cy) = compose(pics[p], pics[kind], dx, dy)
                index[key] = (len(pics), cx, cy)
                pics.append(im)
            i, cx, cy = index[key]
            return i, x + cx, y + cy

        tracks = []
        for m in range(pod["size"]):
            fr = path(pod, m)
            right = [picture(p, False, w, x, y) for p, x, y, w in fr]
            left = [picture(p, True, w and (w[0], -w[1], w[2]), -x, y) for p, x, y, w in path(dict(pod,returning=True),m)]
            tracks.append((right, left))
        img, rects = pack(pics)
        tex = objs[src["texture"]["m_PathID"]]
        tx = tex.read_typetree()
        tx.update(m_Name="halifax-dolphin%d" % pod["length"], m_Width=img.width, m_Height=img.height,
                  m_CompleteImageSize=img.width * img.height * 4)
        tx["image data"] = img.transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes()
        tx["m_StreamData"].update(offset=0, size=0, path="")
        texture = add(tex, tx)
        refs.append(texture)
        mesh0 = objs[src["data"]["meshes"][0]["mesh"]["m_PathID"]]
        meshes = [deepcopy(src["data"]["meshes"][0])]  # the otters' empty 'hidden' frame
        for r in rects:
            t = mesh0.read_typetree()
            t["m_Name"] = ""
            t["m_VertexData"]["m_DataSize"] = vertices(r, img.width, img.height)
            t["m_StreamData"].update(offset=0, size=0, path="")
            box = {"m_Center": {"x": 0.0, "y": 0.0, "z": 0.0}, "m_Extent": {"x": r[2] / 2, "y": r[3] / 2, "z": 0.0}}
            t["m_LocalAABB"] = deepcopy(box)
            t["m_SubMeshes"][0]["localAABB"] = deepcopy(box)
            ref = add(mesh0, t)
            refs.append(ref)
            meshes.append({"mesh": ref})
        seqs = {s["name"]: s for s in src["data"]["anims"]}
        for m, (right, left) in enumerate(tracks):
            a = deepcopy(src)
            a["depth"] = pod.get("z", a["depth"])
            a["texture"] = texture
            root = {"x": pod["x"], "y": 0.0, "z": float(a["depth"])}
            a["data"]["origin"] = dict(root)
            a["instances"][0]["name"] = pod["name"] + ("" if m == 0 else " %d" % (m + 1))
            a["name"] = "%+d_halifax-dolphin%d" % (a["depth"], m + 1)

            def seq(name, base, frames_, nxt, free=False):
                frames_ = smooth(frames_)
                s = deepcopy(seqs[base])
                if free:
                    s["require"] = {"list": []}
                s.update(name=name, repeat=1, mirror=0, reset=0,
                         driveOffset={"x": 0.0, "y": 0.0, "z": 0.0},
                         next={"list": [{"anims": n} for n in nxt]})
                s["frames"] = [{"meshPos": [{"x": float(round(x)), "y": float(round(y)), "z": 0.0}],
                                "meshIndices": [i], "rootPos": dict(root), "duration": d,
                                "sound": "", "effect": ""} for i, x, y, d in frames_]
                return s

            none = [(0, 0, 0, 500)]
            # One mesh a frame, as the stock otters (the game draws only the first). The pod keeps step
            # because no track takes a random branch: the otters' wait/despawn choices would split it up.
            a["data"]["anims"] = [
                seq("start", "start", none, [["spawn"]]),
                seq("wait", "wait", none, [["spawn"]]),
                seq("despawn", "despawn", none, [["spawn"]]),
                # Dolphins come at any hour: drop the otters' spawn rule (it kept them away all day in testing).
                seq("spawn", "spawn", none, [["right"]], free=True),
                seq("right", "idle", [(i + 1, x, y, STEP) for i, x, y in right], [["pause"]]),
                seq("pause", "idle", [(0, 0, 0, 25000)], [["left"]]),
                seq("left", "idle", [(i + 1, x, y, STEP) for i, x, y in left], [["rest"]]),
                seq("rest", "idle", [(0, 0, 0, 40000)], [["right"]]),
            ]
            a["data"]["meshes"] = meshes
            out.append(a)
    return out
