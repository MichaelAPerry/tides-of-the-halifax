"""Build Halifax fish records and English strings in the local Steam installation."""

from region import SPOTS
from copy import copy, deepcopy
import UnityPy
from halifax import BUNDLE, STOCK, build, digest, require, rgba
from fish import ROSTER, fish
from PIL import Image


def hooked_fish(slug, width, height):
    """The fishing rig anchors the mouth on the left edge of the texture."""
    img = fish(slug, width, height).transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    left = img.getbbox()[0]
    if left:
        img = img.crop((left, 0, left + width, height))
    return img


def stock_rgba(obj):
    """Decode a stock RGBA32 texture, reading Unity's resource stream when needed."""
    from UnityPy.helpers import ResourceReader

    tex = obj.read()
    require(tex.m_TextureFormat == 4, "Expected RGBA32")
    data = bytes(tex.image_data)
    if not data:
        sd = tex.m_StreamData
        data = bytes(ResourceReader.get_resource_data(sd.path, obj.assets_file, sd.offset, sd.size))
    return Image.frombytes("RGBA", (tex.m_Width, tex.m_Height), data).transpose(
        Image.Transpose.FLIP_TOP_BOTTOM
    )


def bait_icon(slug, width, height):
    """One of the five Gemini bait icons in baits.png (38, 16 and 8 px rows), fitted."""
    from pathlib import Path

    names = list(BAITS)
    sheet = Image.open(Path(__file__).resolve().parent / "baits.png").convert("RGBA")
    row = 0 if max(width, height) > 16 else 38 if max(width, height) > 8 else 54
    size = 38 if row == 0 else 16 if row == 38 else 8
    x = names.index(slug) * 38
    icon = sheet.crop((x, row, x + size, row + size))
    icon = icon.crop(icon.getbbox())
    if icon.width > width or icon.height > height:
        icon.thumbnail((width, height), Image.Resampling.BOX)
        icon.putalpha(icon.getchannel("A").point(lambda a: 255 if a >= 128 else 0))
    return icon


GLYPHS = {
    "H": ["LDD..LDD", ".LD...LD", ".LD...LD", ".LD...LD", ".LD...LD", ".LDDDDLD",
          ".LD...LD", ".LD...LD", ".LD...LD", ".LD...LD", ".LD...LD", "LDD..LDD"],
    "L": ["LDD.....", ".LD.....", ".LD.....", ".LD.....", ".LD.....", ".LD.....",
          ".LD.....", ".LD.....", ".LD.....", ".LD.....", ".LD....D", "LDDDDDDD"],
    "F": ["LDDDDDDD", ".LD....D", ".LD.....", ".LD.....", ".LD..D..", ".LDDDD..",
          ".LD..D..", ".LD.....", ".LD.....", ".LD.....", ".LD.....", "LDD....."],
    "X": ["LDD...LDD", ".LD...LD.", ".LD...LD.", "..LD.LD..", "..LD.LD..", "...LDD...",
          "...LDD...", "..LD.LD..", "..LD.LD..", ".LD...LD.", ".LD...LD.", "LDD...LDD"],
}
INK_LIGHT, INK_DARK = (112, 135, 157), (98, 117, 135)
PAPER = (235, 227, 216)
# The Icewater card's tower greys, repainted as Ponce Inlet's red brick.
BRICK = {(217, 220, 205): (201, 120, 98), (186, 191, 165): (163, 86, 72), (186, 190, 165): (163, 86, 72),
         (209, 214, 188): (184, 102, 84), (204, 210, 176): (184, 102, 84), (203, 210, 176): (184, 102, 84),
         (168, 168, 148): (139, 70, 60), (201, 207, 178): (184, 102, 84), (201, 207, 179): (184, 102, 84)}
# Its granite headland, repainted as salt marsh.
MARSH = {(116, 114, 85): (110, 115, 80), (110, 108, 76): (102, 107, 72), (88, 88, 57): (82, 88, 56),
         (151, 148, 122): (148, 150, 115), (151, 147, 122): (148, 150, 115), (151, 147, 121): (148, 150, 115),
         (152, 148, 121): (148, 150, 115), (190, 181, 150): (188, 185, 146), (190, 180, 149): (188, 185, 146)}


def area_card(width, height, stock, stamped):
    """The Halifax licence card: the Icewater card relettered, with a red brick tower and marsh."""
    card = stock.copy()
    px = card.load()
    ref = stock.load()

    def ink(p):
        return p[3] and p[2] > p[0] + 15

    # Lift the stock A and I before clearing the old name.
    def lift(x0, x1):
        return [[ink(ref[x, y]) and ref[x, y][:3] for x in range(x0, x1 + 1)] for y in range(5, 17)]

    stock_a, stock_i = lift(41, 50), lift(5, 8)
    for y in range(4, 24):
        for x in range(3, 85):
            if (y >= 19 and x >= 45) or (y >= 22 and x <= 16):
                continue  # the swash and spiral under the name stay
            if ink(px[x, y]):
                px[x, y] = PAPER + (255,)

    def put(x0, rows):
        for j, row in enumerate(rows):
            for i, c in enumerate(row):
                if c:
                    px[x0 + i, 5 + j] = c + (255,)

    def glyph(ch):
        return [[{"L": INK_LIGHT, "D": INK_DARK}.get(c) for c in row] for row in GLYPHS[ch]]

    x = 5
    for ch in "HALIFAX":
        rows = stock_a if ch == "A" else stock_i if ch == "I" else glyph(ch)
        put(x, rows)
        x += len(rows[0]) + 2
    for y in range(10, 39):
        for x in range(86, 97):
            p = px[x, y]
            if p[:3] in BRICK:
                px[x, y] = BRICK[p[:3]] + (p[3],)
    for y in range(36, height):
        for x in range(width):
            p = px[x, y]
            if p[:3] in MARSH:
                px[x, y] = MARSH[p[:3]] + (p[3],)
    return card


def quad(st):
    """Replace a sprite's tight outline mesh (traced from the stock fish) with its whole texture rectangle."""
    import struct

    rd = st["m_RD"]
    vd = rd["m_VertexData"]
    require([c["dimension"] for c in vd["m_Channels"]][:2] == [3, 0], "Sprite mesh layout")
    if vd["m_VertexCount"] == 4:
        return
    r, w, h = rd["textureRect"], st["m_Rect"]["width"], st["m_Rect"]["height"]
    px, py = st["m_Pivot"]["x"] * w, st["m_Pivot"]["y"] * h
    from math import ceil, floor

    # Whole pixels, as the stock rectangles are.
    x0, x1 = floor(r["x"] - px), ceil(r["x"] + r["width"] - px)
    y0, y1 = floor(r["y"] - py), ceil(r["y"] + r["height"] - py)
    vd["m_VertexCount"] = 4
    vd["m_DataSize"] = struct.pack("<12f", x0, y1, 0, x1, y1, 0, x0, y0, 0, x1, y0, 0) + bytes(32)
    rd["m_IndexBuffer"] = struct.pack("<6H", 0, 1, 2, 2, 1, 3)
    rd["m_SubMeshes"][0].update(indexCount=6, vertexCount=4)


def fitted(slug, width, height):
    """A hooked-orientation fish no larger than width x height, mouth at the left."""
    img = hooked_fish(slug, max(width, 8), max(height, 8))
    img = img.crop(img.getbbox())
    if img.width > width or img.height > height:
        img.thumbnail((width, height), Image.Resampling.LANCZOS)
    return pixel_art(img)


def pixel_art(img, colours=14):
    """Hard edges and a small flat palette, like the game's own sprites."""
    alpha = img.getchannel("A").point(lambda a: 255 if a >= 115 else 0)
    flat = img.convert("RGB").quantize(colours, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    out = flat.convert("RGBA")
    out.putalpha(alpha)
    return out


PROD = BUNDLE.parent / "build#prod_assets_all.bundle"
SHARED = BUNDLE.parent / "localization-assets-shared_assets_all.bundle"
EN = BUNDLE.parent / "localization-string-tables-english(unitedstates)(en-us)_assets_all.bundle"
from harbour import catalog

CORE = BUNDLE.parent / "core_assets_all.bundle"
CAT = BUNDLE.parent.parent / "catalog.bin"
HASHES = {
    CAT: "3080e287e71d59b86476ebd5e4ffbe543bc4286e9f8dcd307e8888d8a4b42205",
    BUNDLE: STOCK,
    PROD: "e5b43cc67b27b6508e1179b22b2e5fccc31523c83bfa7d66e37087c8e666bcfd",
    SHARED: "037d7f1c265062c9c3a0147eff730390b870d9b2548005a0821ddbfa869544ae",
    EN: "74027eeeb7d86770d221cbd0938a440695d0baddcdc2be52b3c2563765d7076b",
    CORE: "8ba3a42b37c8ea597f1c15920db33274150fa00a280dfda6cc54534e0b4c49c8",
}
# Stamina, speed and the rigs each fish takes. Sizes and behaviour come from biology.py.
TACKLE = {
    "sheepshead": (4, 3, "jighead float"),
    "whiting": (2, 3, "dropshot float"),
    "bonnethead": (4, 5, "glidebait dropshot"),
    "sharpnose": (4, 5, "glidebait dropshot"),
    "blacktip": (5, 5, "glidebait dropshot"),
    "mangrove-snapper": (3, 4, "jighead float"),
    "pinfish": (1, 2, "float"),
    "spadefish": (3, 3, "float"),
    "lizardfish": (2, 3, "dropshot"),
    "hardhead": (2, 2, "dropshot"),
    "sailcat": (3, 3, "dropshot"),
    "flounder": (3, 3, "jighead glidebait dropshot"),
    "redfish": (4, 4, "glidebait jighead dropshot"),
    "ray": (3, 2, "dropshot jighead"),
    "jack-crevalle": (5, 5, "glidebait float"),
    "puffer": (1, 2, "dropshot float"),
    "lane-snapper": (2, 4, "jighead float"),
    "grouper": (4, 3, "jighead float"),
    "cutlassfish": (2, 4, "jighead glidebait dropshot"),
    "black-drum": (4, 2, "dropshot jighead"),
    "seatrout": (2, 4, "float glidebait"),
    "snook": (4, 5, "glidebait float"),
    "tarpon": (5, 5, "glidebait jighead"),
    "croaker": (2, 2, "dropshot float"),
    "bull-shark": (5, 4, "glidebait"),
    "cownose-ray": (4, 4, "dropshot jighead"),
    "sea-robin": (1, 2, "dropshot"),
    "toadfish": (2, 1, "dropshot jighead"),
}
import biology
STATS = {k: (*biology.FISH[k].typical, *v) for k, v in TACKLE.items()}
LIMITS = {k: biology.limits(k) for k in TACKLE}
PREFIX = "halifax-"
BOTTOM = ("flounder", "ray")
# Stock size sprites to draw on, by canvas width: (fish, which of its sizes, px).
CANVASES = (("bluegill-sunfish", 0, 10), ("bluegill-sunfish", 1, 14), ("walleye", 2, 20), ("walleye", 3, 30),
            ("coho-salmon", 2, 45), ("chinook-salmon", 2, 63))
LABEL = 830100000000000000
IDS = {k: LABEL + i for i, k in enumerate(STATS)}
BAITS = {     # name, stock rig, what it is best for (the shop card has room for about five)
    "live-shrimp": ("Live shrimp", "bobber01", "seatrout mangrove-snapper lane-snapper spadefish grouper"),
    "frozen-shrimp": ("Frozen shrimp", "dropshot01", "whiting hardhead sailcat croaker puffer sea-robin"),
    "fiddler": ("Fiddler crab", "jighead01", "sheepshead black-drum toadfish ray cownose-ray"),
    "mullet": ("Mullet", "glide02", "tarpon snook jack-crevalle blacktip bull-shark"),
    "cut-bait": ("Cut bait", "dropshot01", "sharpnose bonnethead cutlassfish redfish lizardfish"),
}


def pointer(pid):
    return {"m_FileID": 0, "m_PathID": pid}


def rows(env):
    for obj in list(env.objects):
        if obj.type.name == "MonoBehaviour":
            yield obj, obj.read_typetree()


def production(raw):
    env = UnityPy.load(raw)
    records = list(rows(env))
    (main,) = [(o, t) for o, t in records if t.get("id") == "main" and "tables" in t]
    tables = {v["title"]: v["list"] for v in main[1]["tables"]}
    idx = {o.path_id: (o, t) for o, t in records}

    def table(title):
        return {idx[p["m_PathID"]][1]["id"]: idx[p["m_PathID"]] for p in tables[title]}

    base = table("Fish")
    rigs = {
        t["id"]: o.path_id
        for o, t in records
        if t.get("id") in set("jighead float dropshot swimbait glidebait".split())
        and "displayName" in t
    }
    loc, stock = table("Location")["ocean1-spot3"]
    lt = deepcopy(stock)
    lt["fish"] = [PREFIX + k for k in STATS]

    objects = loc.assets_file.objects

    def new(obj):
        n = copy(obj)
        n.path_id = LABEL + len(objects)
        require(n.path_id not in objects, "Path ID conflict")
        objects[n.path_id] = n
        return n

    def picture(p, name, draw):
        """Clone a stock sprite and its RGBA32 texture, filling the shown window with draw(w, h, stock)."""
        from math import ceil, floor

        src = objects[p["m_PathID"]]
        st = src.read_typetree()
        orig = objects[st["m_RD"]["texture"]["m_PathID"]]
        tex = new(orig)
        tx = orig.read_typetree()
        w, h = tx["m_Width"], tx["m_Height"]
        require(tx["m_TextureFormat"] == 4 and tx["m_MipCount"] == 1, "Texture layout")
        r = st["m_RD"]["textureRect"]
        x0, x1 = floor(r["x"]), ceil(r["x"] + r["width"])
        y0, y1 = h - ceil(r["y"] + r["height"]), h - floor(r["y"])
        stock = stock_rgba(orig)
        piece = draw(x1 - x0, y1 - y0, stock.crop((x0, y0, x1, y1)))
        require(piece.width <= x1 - x0 and piece.height <= y1 - y0, "Picture too large " + name)
        img = Image.new("RGBA", (w, h))
        img.paste(piece, (x0 + (x1 - x0 - piece.width) // 2, y0 + (y1 - y0 - piece.height) // 2))
        tx["m_Name"] = PREFIX + name + str(tex.path_id)
        tx["image data"] = img.transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes()
        tx["m_StreamData"].update(offset=0, size=0, path="")
        tex.save_typetree(tx)
        spr = new(src)
        st["m_Name"] = tx["m_Name"]
        st["m_RD"]["texture"] = pointer(tex.path_id)
        spr.save_typetree(st)
        return pointer(spr.path_id)

    area_src, area_base = table("Area")["ocean1"]
    area = deepcopy(area_base)
    area.update(
        id="halifax", m_Name="halifax", altName="", altIds=[], cost=0, keys=[], order=9
    )
    area["displayName"]["m_TableEntryReference"].update(m_Key="halifax", m_KeyId=0)
    area["description"]["m_TableEntryReference"].update(m_Key="halifax-desc", m_KeyId=0)
    area["viewedJournalFlag"]["key"] = "halifax-viewed"
    for field in ("sprite", "thumbSprite", "stampedSprite", "translateSprite", "stampedTranslateSprite"):
        stamped = "stamped" in field.lower()
        area[field] = picture(area[field], "card", lambda w, h, stock, st=stamped: area_card(w, h, stock, st))
    region = new(area_src)
    region.save_typetree(area)
    tables["Area"].append(pointer(region.path_id))
    places = []
    for spot in SPOTS:
        lt = deepcopy(stock)
        lt["fish"] = [PREFIX + k for k in STATS if spot.has(k)]
        lt.update(
            m_Name=spot.id,
            id=spot.id,
            order=17 + spot.index,
            spotIndex=spot.index,
            area=pointer(region.path_id),
            mapPos=dict(x=spot.x, y=spot.y),
            keys=[],
            altIds=[],
            altName="",
            assetName=spot.name.lower(),
            assetHash=spot.guid,
            bundles={"list": ["main"]},
        )
        lt["asset"]["m_AssetGUID"] = spot.guid
        lt["displayName"]["m_TableEntryReference"].update(m_Key=spot.id, m_KeyId=0)
        lt["viewedJournalFlag"]["key"] = spot.id + "-viewed"
        lt["visitedJournalFlag"]["key"] = spot.id + "-visited"
        lt["hint"]["m_TableEntryReference"].update(m_Key=spot.id + "-hint", m_KeyId=0)
        lt["hint"]["m_TableReference"]["m_TableCollectionName"] = "Location"
        added = new(loc)
        added.save_typetree(lt)
        tables["Location"].append(pointer(added.path_id))
        places.append((added, lt, pointer(added.path_id)))


    drawn = {}

    def art(p, k, *, thumbnail=False, length=None):
        src = objects[p["m_PathID"]]
        st = src.read_typetree()
        orig = objects[st["m_RD"]["texture"]["m_PathID"]]
        tex = new(orig)
        tx = orig.read_typetree()
        tx["m_Name"] = PREFIX + k + str(tex.path_id)
        w, h = tx["m_Width"], tx["m_Height"]
        require(tx["m_TextureFormat"] == 4 and tx["m_MipCount"] == 1, "Texture layout")
        # Fill only the area the stock template fish fills, so a Halifax fish is the
        # same size as a stock fish of its class in the journal, shop and hook.
        x0, y0, x1, y1 = stock_rgba(orig).getbbox() or (0, 0, w, h)
        img = Image.new("RGBA", (w, h))
        if thumbnail and k in ("blacktip", "sharpnose", "bonnethead"):
            # Keep the long axis inside the same row when the icon rotates vertically.
            fit = fitted(k, 14, 8)
            x0 = (w - fit.width) // 2
            y0, y1 = 0, h
        else:
            fit = fitted(k, x1 - x0, y1 - y0) if length is None else fitted(k, min(length, w - x0 - 1), h - 2)
        img.paste(fit, (x0, max(0, min(h - fit.height, y0 + (y1 - y0 - fit.height) // 2))))
        require(img.size == (w, h) and img.getbbox(), "Missing fish")
        drawn[tex.path_id] = img
        tx["image data"] = img.transpose(1).tobytes()
        tx["m_StreamData"].update(offset=0, size=0, path="")
        tex.save_typetree(tx)
        spr = new(src)
        st["m_Name"] = tx["m_Name"]
        st["m_RD"]["texture"] = pointer(tex.path_id)
        if length is None:
            quad(st)
        else:
            from scenery import whole

            whole(st)     # the fish may be longer than the stock one this canvas was cut to
        spr.save_typetree(st)
        return pointer(spr.path_id)

    import progress
    legends = {m[0] for m in progress.MOUNTS.values()}
    named = {o.path_id: t.get("id") for o, t in records}
    manner, size_class = {}, {}
    for _, t in base.values():
        for field in ("idleAction", "chaseAction", "fightAction", "fleeAction", "rarity"):
            manner[field, named[t[field]["m_PathID"]]] = t[field]
        for p in t["sizes"]:
            size_class[named[p["m_PathID"]]] = p
    for i, (k, (length, weight, stamina, speed, lures)) in enumerate(STATS.items()):
        template = (
            "creek-chub"
            if k == "pinfish"
            else "bluegill-sunfish"
            if length < 13
            else "smallmouth-bass"
            if length <= 18
            else "american-shad"
            if length < 25
            else "coho-salmon"
            if length < 32
            else "chinook-salmon"
        )
        src, data = base[template]
        t = deepcopy(data)
        key = PREFIX + k
        animal = biology.FISH[k]
        t.update(
            id=key,
            m_Name=key,
            order=100 + i,
            locations=[s.id for s in SPOTS if s.has(k)],
            keys=[],
            altIds=[],
            altName="",
            preferredLureTypes=[pointer(rigs[s]) for s in lures.split()],
            ignoreLureTypes=[],
            speed=speed,
            stamina=stamina,
        )
        for field, name in zip(("idleAction", "chaseAction", "fightAction", "fleeAction", "rarity"),
                               (animal.idle, animal.chase, animal.fight, animal.flee, animal.rarity)):
            t[field] = manner[field, name]
        t["trophySize"] = 90
        t["legendary"] = int(k in legends)
        t["viewedJournalFlag"]["key"] = key + "-viewed"
        t["displayName"]["m_TableEntryReference"].update(m_Key=key, m_KeyId=0)
        lo, hi, light, heavy = LIMITS[k]
        lengths, weights = biology.curves(k)
        t["length"].update(lengths)
        t["weight"].update(weights)
        t["value"].update(min=max(2, light * 5), avg=max(2, weight * 5), max=max(4, min(900, heavy * 5)))
        # The right weight classes, each drawn at the animal's real length on the river's one scale.
        t["sizes"], t["sizeSprites"] = [], []
        for name, px in biology.classes(k):
            fish_, n, _ = next(c for c in CANVASES if c[2] >= px + 2)
            t["sizes"].append(size_class[name])
            t["sizeSprites"].append(art(base[fish_][1]["sizeSprites"][n], k, length=px))
        t["sprite"] = art(t["sprite"], k)
        # Stock thumbnails are a separate 20 x 20 image, never a size sprite.
        t["thumbSprite"] = art(t["thumbSprite"], k, thumbnail=True)
        obj = new(src)
        obj.save_typetree(t)
        tables["Fish"].append(pointer(obj.path_id))
    lures = table("Lure")
    for i, (slug, (_, rig, bonus)) in enumerate(BAITS.items()):
        src, data = lures[rig]
        t = deepcopy(data)
        key = PREFIX + slug
        t.update(
            bundles={"list": ["main"]},
            id=key,
            m_Name=key,
            order=120 + i,
            keys=[],
            altIds=[],
            altName="",
            # Free from the start: baits sold in the shop stay out of the lure menu until bought.
            cost=0,
            startAvailable=1,
            bonuses=[PREFIX + x for x in bonus.split()],
        )
        if slug == "fiddler":
            # A crab suits everything from a sheepshead to Old Boomer. The stock jighead stops at XL.
            t["sizes"].append(size_class["xxl"])
        if slug == "cut-bait":
            t["sizes"].append(size_class["xl"])      # a sinker rig, big enough for a grown bonnethead
        t["viewedJournalFlag"]["key"] = key + "-viewed"
        for field, suffix in [("displayName", ""), ("description", "-desc")]:
            t[field]["m_TableEntryReference"].update(m_Key=key + suffix, m_KeyId=0)
        for field in ("sprite", "thumbSprite", "thumbHalfSprite"):
            t[field] = picture(t[field], slug, lambda w, h, _, s=slug: bait_icon(s, w, h))
        obj = new(src)
        obj.save_typetree(t)
        tables["Lure"].append(pointer(obj.path_id))
    progress.add(tables, table, new, pointer, picture, places)
    from pelican import add_ponce
    tables["Companion"].append(add_ponce(objects,new,table("Companion")["dog01"]))
    main[0].save_typetree(main[1])
    out = env.file.save(packer="lz4")
    check = UnityPy.load(out)
    after = {o.path_id: t for o, t in rows(check) if "spotIndex" in t}
    before = {o.path_id: t for o, t in records if "spotIndex" in t}
    require(
        len(after) == len(before) + len(SPOTS)
        and all(after.get(i) == t for i, t in before.items()),
        "Original location changed",
    )
    require(
        after[added.path_id]["asset"]["m_AssetGUID"] == SPOTS[-1].guid,
        "Harbour Village address mismatch",
    )
    found = {t["id"]: t for _, t in rows(check) if t.get("id", "").startswith(PREFIX)}
    require(
        set(found)
        == {s.id for s in SPOTS}
        | {PREFIX + k for k in STATS}
        | {PREFIX + x for x in BAITS}
        | {progress.ROD, *progress.RULES}
        | {t["id"] for _, t in rows(check) if t.get("id", "").startswith(progress.ROD + ".")},
        "Missing records after export",
    )
    exported = {o.path_id: o for o in check.objects}
    for k in STATS:
        f = found[PREFIX + k]
        for ptr in [f["sprite"], f["thumbSprite"], *f["sizeSprites"]]:
            pid = exported[ptr["m_PathID"]].read_typetree()["m_RD"]["texture"]["m_PathID"]
            img = rgba(exported[pid].read())
            require(
                img.convert("RGBA").tobytes() == drawn[pid].tobytes(),
                "Sprite mismatch " + k,
            )
    return out


def labels(shared, english):
    a, b = UnityPy.load(shared), UnityPy.load(english)
    sh = {t["m_Name"]: (o, t) for o, t in rows(a)}
    en = {t["m_Name"]: (o, t) for o, t in rows(b)}
    so, st = sh["Fish Shared Data"]
    eo, et = en["Fish_en-US"]
    for k, i in IDS.items():
        st["m_Entries"].append(
            dict(m_Id=i, m_Key=PREFIX + k, m_Metadata={"m_Items": []})
        )
        et["m_TableData"].append(
            dict(m_Id=i, m_Localized=ROSTER[k], m_Metadata={"m_Items": []})
        )
    so.save_typetree(st)
    eo.save_typetree(et)
    so, st = sh["Items Shared Data"]
    eo, et = en["Items_en-US"]
    from pelican import KEY, NAME
    st["m_Entries"].append(dict(m_Id=LABEL+200,m_Key=KEY,m_Metadata={"m_Items":[]}))
    et["m_TableData"].append(dict(m_Id=LABEL+200,m_Localized=NAME,m_Metadata={"m_Items":[]}))
    for i, (slug, (name, _, bonus)) in enumerate(BAITS.items()):
        desc = "Best for " + ", ".join(ROSTER[x] for x in bonus.split()) + "."
        for n, (suffix, text) in enumerate([("", name), ("-desc", desc)]):
            item = LABEL + 100 + i * 2 + n
            st["m_Entries"].append(
                dict(
                    m_Id=item, m_Key=PREFIX + slug + suffix, m_Metadata={"m_Items": []}
                )
            )
            et["m_TableData"].append(
                dict(m_Id=item, m_Localized=text, m_Metadata={"m_Items": []})
            )
    so.save_typetree(st)
    eo.save_typetree(et)
    for i, (table, key, text) in enumerate(
        [
            ("Area", "halifax", "Halifax River"),
            (
                "Items",
                "halifax-desc",
                "Fish the estuary from Port Orange to Ponce Inlet.",
            ),
        ]
    ):
        so, st = sh[table + " Shared Data"]
        o, t = en[table + "_en-US"]
        # Items already has the new tackle entries held in the same tree.
        st["m_Entries"].append(
            dict(m_Id=LABEL + 500 + i, m_Key=key, m_Metadata={"m_Items": []})
        )
        t["m_TableData"].append(
            dict(m_Id=LABEL + 500 + i, m_Localized=text, m_Metadata={"m_Items": []})
        )
        so.save_typetree(st)
        o.save_typetree(t)
    import progress
    for table, entries in (("Dialogue", progress.lines()),
                           ("Items", {progress.ROD: progress.ROD_NAME, progress.ROD + "-desc": progress.ROD_DESC})):
        so, st = sh[table + " Shared Data"]
        o, t = en[table + "_en-US"]
        for n, (key, text) in enumerate(entries.items()):
            i = progress.BASE + n + (500 if table == "Items" else 0)
            st["m_Entries"].append(dict(m_Id=i, m_Key=key, m_Metadata={"m_Items": []}))
            t["m_TableData"].append(dict(m_Id=i, m_Localized=text, m_Metadata={"m_Items": []}))
        so.save_typetree(st)
        o.save_typetree(t)
    so, st = sh["Location Shared Data"]
    o, t = en["Location_en-US"]
    for spot in SPOTS:
        for n, (suffix, text) in enumerate([("", spot.title), ("-hint", progress.SPOT_KEYS[spot.id][1] if spot.id in progress.SPOT_KEYS else spot.hint)]):
            i = 2 * spot.index + n
            st["m_Entries"].append(
                dict(
                    m_Id=LABEL + 300 + i,
                    m_Key=spot.id + suffix,
                    m_Metadata={"m_Items": []},
                )
            )
            t["m_TableData"].append(
                dict(m_Id=LABEL + 300 + i, m_Localized=text, m_Metadata={"m_Items": []})
            )
    so.save_typetree(st)
    o.save_typetree(t)
    return a.file.save(packer="lz4"), b.file.save(packer="lz4")


ZONES = {
    "sheepshead": 0,
    "whiting": 7,
    "bonnethead": 6,
    "sharpnose": 2,
    "blacktip": 3,
    "mangrove-snapper": 5,
    "pinfish": 1,
    "spadefish": 0,
    "lizardfish": 9,
    "hardhead": 8,
    "sailcat": 5,
    # Zone 4 is the stock scene's deepest, thinnest band: flounder lie on the bottom with the rays.
    "flounder": 4,
    "redfish": 7,
    "ray": 4,
    "jack-crevalle": 6,
    "puffer": 9,
    "lane-snapper": 5,
    "grouper": 3,
    "cutlassfish": 1,
    "black-drum": 7,
    "seatrout": 5,
    "snook": 7,
    "tarpon": 2,
    "croaker": 8,
    "bull-shark": 3,
    "cownose-ray": 6,
    "sea-robin": 9,
    "toadfish": 9,
}
FLOOR_X = (330, 450)
# Loners get a single spawn point; the rest school.
SOLITARY = ("blacktip", "sharpnose", "bonnethead", "ray", "redfish", "flounder", "grouper", "snook", "bull-shark", "toadfish")


def populate(scene, spot):
    import progress
    legends = {m[0]: m for m in progress.MOUNTS.values()}
    old = scene["spawns"]
    scene["spawns"] = []
    for k, zone in ZONES.items():
        if not spot.has(k):
            continue
        s = deepcopy(old[zone])
        s["fish"] = PREFIX + k
        # The stock zones carry their own fish's hours and trophy sizes: zone 4 is one big salmon at dusk only.
        s["timesOfDay"] = 15
        # The two legends of Rusty's wall never turn up at trophy size by chance: see below.
        s["sizeRange"] = dict(min=10, max=88 if k in legends else 100)
        # One point is one fish: loners get a single point (a 5-point spawn put flounder in schools).
        if k in SOLITARY:
            s["points"] = s["points"][:1]
        if k == "flounder":
            # Zone 4 also spans shallow bed, so lift_spawns raised it to mid-water. Keep the flounder in the
            # stock riverbed's deep basin (x 330-450, bed at y -310 to -322), its one point on the floor.
            # Start below the bed: lift_spawns then rests the zone 10 px above it, wherever it is.
            s["worldBounds"].update(x=float(FLOOR_X[0]), width=float(FLOOR_X[1] - FLOOR_X[0]), y=-400.0)
            s["points"] = [dict(s["points"][0], x=sum(FLOOR_X) // 2, y=int(s["worldBounds"]["y"]))]
        scene["spawns"].append(s)
        if k in legends and legends[k][1] == spot.slug:
            one = deepcopy(s)
            one.update(timesOfDay=legends[k][2], sizeRange=dict(min=progress.TROPHY, max=100), points=deepcopy(s["points"][:1]))
            scene["spawns"].append(one)
    # Reserve distinct columns even when tide and bed clamp several depths together.
    used = {390, -124}  # flounder and the ray relocated by lift_spawns
    for spawn in scene["spawns"]:
        if spawn["fish"] == PREFIX + "flounder":
            continue
        b = spawn["worldBounds"]
        species = list(ZONES).index(spawn["fish"][len(PREFIX):])
        phase = spot.index * 7 + species * 13 + (19 if spawn["sizeRange"]["min"] == progress.TROPHY else 0)
        for n, point in enumerate(spawn["points"]):
            x = int(b["x"] + b["width"] * (.12 + .76 * ((phase + n * 17) % 53) / 53))
            while x in used:
                x += 1
            point["x"] = x
            used.add(x)



def compile_pack(original):
    import travelmap
    for path, h in HASHES.items():
        require(digest(original[path]) == h, "Unsupported or changed " + path.name)
    shared, english = labels(original[SHARED], original[EN])
    result = {
        SHARED: shared,
        EN: english,
        PROD: production(original[PROD]),
        BUNDLE: build(original[BUNDLE], populate),
        CORE: travelmap.core(original[CORE]),
        CAT: catalog(original[CAT]),
    }
    from harbour import bundle_metadata

    result[CAT] = bundle_metadata(
        result[CAT], {p: (original[p], result[p]) for p in [SHARED, EN, PROD, BUNDLE, CORE]}
    )
    from halifax import parse

    stock = parse(original[BUNDLE])[3]
    require(parse(result[BUNDLE], stock["m_Name"])[3] == stock, "Safety Cove changed")
    for p in [SHARED, EN]:
        entries = [
            t
            for _, t in rows(UnityPy.load(result[p]))
            if t["m_Name"].startswith("Fish")
        ]
        key = "m_Entries" if p == SHARED else "m_TableData"
        require(
            set(IDS.values()) <= {v["m_Id"] for v in entries[0][key]},
            "Localization mismatch",
        )
    return result
