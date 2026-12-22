"""Things that move: wind-blown shoreline and props, shore birds, an osprey, crabs and shrimp.

Each is an animation track built like the game's own (one mesh per frame; the game draws only the first).
Track art is the daytime art: the game tints animated sprites with the location's light.
"""
import math
import random
from copy import deepcopy
from functools import cache
from PIL import Image

import wind
from tide import LOW
from dolphin import pack, vertices

SWAYING = {"palm", "palms", "pines", "mangrove"}  # props that move in the wind
GROUND_LEFT, GROUND_TOP = -920, 1                 # world x of the riverbed's first column, y of its top row
FLIP = Image.Transpose.FLIP_LEFT_RIGHT


def track(template, objs, add, refs, name, label, root, pics, seqs):
    """One animation track. pics: images; seqs: (name, [(picture or None, x, y, ms)], next groups, repeat[, hours]).

    The game tries the next groups in order and skips any whose hours (time-of-day flags) are not now."""
    from motion import glide
    seqs = [(sname, glide(frames, pics), *rest) for sname, frames, *rest in seqs]
    a = deepcopy(template)
    img, rects = pack(pics)
    tex = objs[template["texture"]["m_PathID"]]
    tx = tex.read_typetree()
    tx.update(m_Name="halifax-" + label, m_Width=img.width, m_Height=img.height,
              m_CompleteImageSize=img.width * img.height * 4)
    tx["image data"] = img.transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes()
    tx["m_StreamData"].update(offset=0, size=0, path="")
    a["texture"] = add(tex, tx)
    refs.append(a["texture"])
    blank = template["data"]["meshes"][0]
    mesh0 = objs[blank["mesh"]["m_PathID"]]
    meshes = [deepcopy(blank)]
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
    root = {k: float(v) for k, v in zip("xyz", root)}
    a["depth"] = int(root["z"])
    a["name"] = "%+d_halifax-%s" % (a["depth"], label)
    a["instances"] = [deepcopy(template["instances"][0])]
    a["instances"][0]["name"] = name
    base = template["data"]["anims"][0]
    a["data"]["origin"] = dict(root)
    a["data"]["meshes"] = meshes
    a["data"]["anims"] = []
    for sname, frames, nxt, repeat, *hours in seqs:
        s = deepcopy(base)
        s.update(name=sname, repeat=repeat, mirror=0, reset=0, chance=100, require={"list": [{"flags": f} for f in hours]},
                 driveOffset={"x": 0.0, "y": 0.0, "z": 0.0}, next={"list": [{"anims": n} for n in nxt]})
        s["frames"] = [{"meshPos": [{"x": float(round(x)), "y": float(round(y)), "z": 0.0}],
                        "meshIndices": [0 if i is None else i + 1], "rootPos": dict(root), "duration": int(ms),
                        "sound": "", "effect": ""} for i, x, y, ms in frames]
        a["data"]["anims"].append(s)
    return a


@cache
def greenery(spot, kind):
    """The shoreline's trees or grass as drawn by day: what the painting loses when they are left out."""
    from PIL import ImageChops
    show = {"tree": ("tree",), "grass": ("tree", "grass")}[kind]
    full, bare = spot.painting("day", show), spot.painting("day", tuple(k for k in show if k != kind))
    diff = ImageChops.difference(full, bare)
    mask = Image.new("L", full.size, 0)
    for c in diff.split():
        mask = ImageChops.lighter(mask, c.point(lambda v: 255 if v else 0))
    if not mask.getbbox():
        return None
    out = Image.new("RGBA", full.size, (0, 0, 0, 0))
    out.paste(full, (0, 0), mask)
    top = out.getbbox()[1]
    return out.crop((0, top, out.width, out.height))


def shoreline(spot, bank, tools):
    """The bank's trees and grass, bent by the gusts that wind.py sends along it. Two halves keep textures small."""
    out = []
    for kind, title, still, full, reach, depth in (("tree", "Shoreline trees", 9, 30, 3, 1),
                                                   ("grass", "Shoreline grass", 3, 16, 2, 2)):
        art = greenery(spot, kind)
        if art is None:
            continue
        if spot.slug == "island" and kind == "tree":
            depth = -1  # far mangroves, behind the bar and its people
        frames = wind.states(art, still, full, reach, cell=8 if kind == "tree" else 5)
        half = frames[0].width // 2
        for n in (0, 1):
            box = (n * half, 0, (n + 1) * half, art.height)
            pics, index = wind.distinct([f.crop(box) for f in frames])
            x = bank["pos"]["x"] + (n - 0.5) * half
            y = art.height / 2
            out.append(track(*tools, "%s %d" % (title, n + 1), "%s%d" % (kind, n + 1), (x, 0, bank["pos"]["z"] - depth),
                             pics, [("start", [(index[0], 0, y, 100)], [["wind"]], 1),
                                    ("wind", wind.steps(index, y), [["wind"]], 1)]))
    return out


def prop(layer, picture, name, number, tools):
    """A near tree or root clump. Mangrove roots also go under at high water."""
    from tide import cycle
    p = layer["pos"]
    # px at full gust, and the share of the height that stands firm
    reach, still, full = {"mangrove": (2, .42, 1), "pines": (3, .3, .8)}.get(name, (4, .3, .75))
    # The scene is wider than the bank; its columns decide when the gust arrives.
    at = max(-120, p["x"] - picture.width / 2 + wind.WIDTH / 2)
    states = wind.states(picture, picture.height * still, picture.height * full, reach, at, 11)
    if name == "mangrove":
        pics, seqs = cycle(states)
    else:
        pics, index = wind.distinct(states)
        y = picture.height / 2
        seqs = [("start", [(index[0], 0, y, 100)], [["wind"]], 1), ("wind", wind.steps(index, y), [["wind"]], 1)]
    return track(*tools, "Tree %d" % number, "tree%d" % number, (p["x"], p["y"], p["z"]), pics, seqs)


def bird(spot, i, n, x, y, h, flip, bank, tools):
    """A wader on the bank: stands, looks round, pecks at the water, walks a few steps."""
    from lagoon import cells
    from river import pixel_art
    wild = cells("wild")
    poses = {3: [wild[8], wild[10], wild[9], wild[9]], 4: [wild[11]] * 4}.get(n) or cells("flight")[4+n*4:8+n*4]
    scale = h / poses[0].height
    pics=[]
    for a in poses:
        size=tuple(max(1,round(k*scale)) for k in a.size)
        pose=pixel_art(a.resize(size,Image.Resampling.LANCZOS),12)
        if flip:pose=pose.transpose(FLIP)
        pics.append(pose)
    side = -1 if flip else 1
    cy = h/2
    r = random.Random(spot.index * 10 + i)
    walk = [(k%2,side*k,pics[k%2].height/2,330) for k in range(1,7)]
    back = [(k%2,side*k,pics[k%2].height/2,330) for k in range(5,-1,-1)]
    # Low water: they feed along the edge. High water: they stand and wait.
    calm = [["feed"], ["stand", "look"]]
    seqs = [
        ("start", [(0, 0, cy, r.randint(500, 4000))], [["stand"]], 1),
        ("stand", [(0, 0, cy, 3500)], calm, 1),
        ("feed", [(0, 0, cy, 700)], [["peck", "peck", "walk", "look"]], 1, LOW),
        ("look", [(1, 0, pics[1].height/2, 1400), (0, 0, cy, 900)], [["stand"]], 1),
        ("peck", [(2, 0, pics[2].height/2, 160), (3, 0, pics[3].height/2, 420), (2, 0, pics[2].height/2, 200), (0, 0, cy, 500)], [["stand"]], 1),
        ("walk", walk + [(0, side * 6, cy, 2500)] + back, [["stand"]], 1),
    ]
    root = (bank["pos"]["x"] + x - 540, y, bank["pos"]["z"] - 4)
    return track(*tools, "Shore bird %d" % (i + 1), "bird%d" % (i + 1), root, pics, seqs)


def osprey(spot, tools):
    """An osprey hunting along the river: a few strong beats, a long glide, over and over, in a slow wander."""
    from motion import both, cycle, flap_and_glide, fly
    pics = both(cycle("osprey", 17))
    order, n = (0, 1, 2, 3, 4, 5, 6), 7
    speed, reach = 27, 600                              # px a second, px either side

    def way(sign, first):
        def where(t):
            return sign * (-reach + speed * t), 9 * math.sin(t / 5.1) + 3 * math.sin(t / 2.3)
        return fly(where, 2 * reach / speed, flap_and_glide(order, 66, 5, 2.6, 2, first))
    first = 9000 + 5000 * spot.index
    seqs = [("start", [(None, 0, 0, first)], [["right"]], 1), ("right", way(1, 0), [["away"]], 1),
            ("away", [(None, 0, 0, 45000)], [["left"]], 1), ("left", way(-1, n), [["gone"]], 1),
            ("gone", [(None, 0, 0, 60000)], [["right"]], 1)]
    return track(*tools, "Osprey", "osprey", (0, 118, 30), pics, seqs)


CRAB = 12     # px across, legs included, on the fish's own scale (river.SCALE)


def crab_frames():
    """Walk A, walk B and claws up, cut straight from the full-size ElevenLabs sheet."""
    from lagoon import cells
    from river import pixel_art
    small = [pixel_art(a.resize((CRAB, round(CRAB * a.height / a.width)), Image.Resampling.BOX), 12)
             for a in cells("lagoon")[:3]]
    return [a.crop((0, 0, a.width, a.getbbox()[3])) for a in small]      # feet on the last row


def crab(spot, i, column, top, tools, pics):
    """A blue crab walking sideways over the sand, following its slope."""
    def at(k, pose=0):  # centre height on the sand at k px along
        return GROUND_TOP - min(top[column + k - 7:column + k + 8]) + pics[pose].height / 2 - 1
    go = [(k // 2 % 2, k, at(k, k // 2 % 2), 130) for k in range(0, 49)]
    far = 48
    seqs = [
        ("start", [(0, 0, at(0), 700 + 900 * i)], [["idle"]], 1),
        ("idle", [(0, 0, at(0), 1800)], [["idle", "wave", "go"]], 1),
        ("wave", [(2, 0, at(0, 2), 350), (0, 0, at(0), 300)] * 3, [["idle"]], 1),
        ("go", go, [["there"]], 1),
        ("there", [(0, far, at(far), 1900), (2, far, at(far, 2), 400), (0, far, at(far), 1500)], [["back"]], 1),
        ("back", go[::-1], [["idle"]], 1),
    ]
    return track(*tools, "Blue crab %d" % (i + 1), "crab%d" % (i + 1), (GROUND_LEFT + column, 0, -1), pics, seqs)


def shrimp(spot, i, column, top, tools):
    """A shrimp picking along above the sand; now and then it flicks itself backwards."""
    from fauna import art
    body = art("jetty", 15, 10).transpose(FLIP)          # faces left
    curled = body.resize((max(6, body.width * 3 // 4), body.height), Image.Resampling.NEAREST)
    pics = [body, curled]
    floor = GROUND_TOP - min(top[column - 40:column + 41]) + body.height / 2 + 4 + 5 * (i % 3)
    drift = [(0, -k * 0.5, floor + 1.5 * math.sin(k / 5), 170) for k in range(48)]
    x, y = drift[-1][1], drift[-1][2]
    flick = [(1, x + d, y + u, 70) for d, u in ((5, 3), (12, 6), (18, 8), (22, 8))]
    settle = [(0, x + 22 + 2 * k / 12, y + 8 - (y + 8 - floor) * k / 12, 150) for k in range(13)]
    seqs = [("start", [(0, 0, floor, 400 + 700 * i)], [["drift"]], 1), ("drift", drift, [["flick"]], 1),
            ("flick", flick, [["settle"]], 1), ("settle", settle, [["drift"]], 1)]
    return track(*tools, "Shrimp %d" % (i + 1), "shrimp%d" % (i + 1), (GROUND_LEFT + column, 0, -1), pics, seqs)


CRABS = (330, 610, 890, 1290, 1610)      # riverbed columns
SHRIMP = (420, 700, 760, 1120, 1400, 1700)


def tracks(spot, bank, top, tools):
    """Everything that lives at a location, apart from the dolphins and the swaying props."""
    from estuary import BIRDS
    import tide
    out = shoreline(spot, bank, tools) + [osprey(spot, tools)] + wind.ripples(spot, tools)
    out += wind.clouds(spot, bank, tools) + tide.raccoon(spot, tools)
    if spot.slug == "jetty":
        out += wind.spray(tools)
    out += [bird(spot, i, *b, bank, tools) for i, b in enumerate(BIRDS[spot.slug])]
    poses = crab_frames()
    out += [crab(spot, i, c + 7 * spot.index, top, tools, poses) for i, c in enumerate(CRABS)]
    out += [shrimp(spot, i, c + 11 * spot.index, top, tools) for i, c in enumerate(SHRIMP)]
    from lagoon import residents
    import fauna
    import traffic
    out += traffic.passing(spot, tools)
    if spot.slug == "dunlawton":
        out += traffic.cars(tools)
    return out + residents(spot,bank,tools) + fauna.tracks(spot, top, tools)
