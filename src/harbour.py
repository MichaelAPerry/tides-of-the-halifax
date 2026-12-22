"""Append a Unity Addressables v2 key pair and a parallel location configuration."""

import struct
from copy import copy, deepcopy
from uuid import uuid5, NAMESPACE_URL
from region import SPOTS

SPOT = "halifax-spot1"
NAME = "Halifax-Spot1-HarbourVillage"
NEAR_WATER = (6, 14, 24, 34)
GUID = uuid5(NAMESPACE_URL, "halifax-river/" + SPOT).hex
COVE = "b18285ff8df2d4d5dbb8227105a478de"


def catalog(raw):
    # Version and all source offsets are pinned to the checked Steam build.
    b = bytearray(raw)

    def read(pos, n=1):
        return struct.unpack_from("<%dI" % n, b, pos)

    def append(*words):
        pos = len(b)
        b.extend(struct.pack("<%dI" % len(words), *words))
        return pos

    def block(payload):
        append(len(payload))
        start = len(b)
        b.extend(payload)
        return start

    def string(pos):
        return bytes(b[pos : pos + read(pos - 4)[0]]).decode("ascii")

    def key(offset):
        # ObjectTypeData wrapping a simple string without a separator.
        return append(36927, append(offset, 0))

    if (
        read(4, 2) != (2, 36)
        or read(56888, 2) != (36183, 36211)
        or string(36151) != COVE
    ):
        raise ValueError("Unexpected Addressables layout")
    primary, internal, *rest = read(36183, 7)
    if (
        internal != 36151
        or string(primary) != "Ocean1-Spot3-SafetyCove"
        or GUID.encode() in b
    ):
        raise ValueError("Unexpected location key")
    keys = b[36 : 36 + read(32)[0]]
    for spot in SPOTS:
        name = block(spot.name.encode())
        guid = block(spot.guid.encode())
        # Retain the native provider, bundle dependency and LocationConfig type.
        location = append(name, guid, *rest)
        locset = block(struct.pack("<I", location))
        keys.extend(struct.pack("<4I", key(name), locset, key(guid), locset))
    struct.pack_into("<I", b, 8, block(keys))
    return bytes(b)


def lift_spawns(scene, ground, top, margin=10, least=30):
    """Keep every fish zone above the riverbed under it: fish are drawn in front of the ground."""
    w, h = len(top), 373
    left = ground["pos"]["x"] - w / 2
    for s in scene["spawns"]:
        b = s["worldBounds"]
        c0, c1 = max(0, int(b["x"] - left)), min(w, int(b["x"] + b["width"] - left) + 1)
        if c0 >= c1:
            continue
        floor = max(ground["pos"]["y"] + h - top[c] for c in range(c0, c1)) + margin
        high = b["y"] + b["height"]
        if b["y"] < floor:
            # Raise the floor; move the top up too if the zone would get too thin (never above -10).
            high = min(-10, max(high, floor + least))
            b.update(y=float(floor), height=float(max(1, high - floor)))
        if s['fish']=="halifax-ray" and ground['pos']['y']==-372:
            b.update(x=-326.,width=510.,height=26.)
            b['y']=float(max(ground['pos']['y']+h-top[c] for c in range(int(-326-left),int(184-left)+1))+16)
            s["points"][0].update(x=-124,y=int(b["y"])+6)
        if s['fish']=="halifax-flounder":
            b.update(y=float(floor),height=6.)
        for p in s["points"]:
            p["y"] = min(int(b["y"]+b["height"])-1,max(p["y"], int(b["y"]) + 4))


def register(env, config, scenes):
    # Leave the original scene, sprites, textures and preload ranges intact.
    objs = config.assets_file.objects
    (holder,) = [o for o in env.objects if o.type.name == "AssetBundle"]
    root = holder.read_typetree()
    template = root["m_Container"][0][1]

    def add(src, data):
        obj = copy(src)
        obj.path_id = 830200000000000000 + len(objs)
        if obj.path_id in objs:
            raise ValueError("Duplicate object")
        objs[obj.path_id] = obj
        obj.save_typetree(data)
        return {"m_FileID": 0, "m_PathID": obj.path_id}

    for spot, scene in zip(SPOTS, scenes, strict=True):
        (bank,) = [l for l in scene["layers"] if l["name"] == "+38_layer-6795"]
        refs = []
        from bed import bottom, surface_band, water
        from river import stock_rgba
        # Keep the water behind the fish and ahead of the distant sky.
        ground = next(l for l in scene["layers"] if "physics" in l["tags"])
        fill = deepcopy(ground)
        fill.update(name="+45_halifax-water", tags=[], flags=0,
                    segments=[dict(x=x, y=373) for x in (0,81,1964)])
        fill["pos"].update(y=-373,z=45)
        behind = next(i for i, l in enumerate(scene["layers"]) if l["pos"]["z"] > 45)
        scene["layers"].insert(behind,fill)
        # The same band of surface water at four nearer depths, behind the boat and the river's animals.
        bands = []
        for z in NEAR_WATER:
            band = deepcopy(fill)
            band["name"] = "+%d_halifax-surface" % z
            band["pos"]["z"] = z
            i = next(i for i, l in enumerate(scene["layers"]) if l["pos"]["z"] > z)
            scene["layers"].insert(i, band)
            bands.append(band)
        far = deepcopy(bank)
        far["name"] = "+60_halifax-far"
        far["pos"]["z"] = 60
        behind = next(i for i, l in enumerate(scene["layers"]) if l["pos"]["z"] > 60)
        scene["layers"].insert(behind,far)
        # Bare flats in front of the bank at low water; empty pictures at high water.
        from tide import flats, level, spawns
        shoal = deepcopy(bank)
        shoal["name"] = "+35_halifax-tide"
        shoal["pos"]["z"] = 35
        behind = next(i for i, l in enumerate(scene["layers"]) if l["pos"]["z"] > 35)
        scene["layers"].insert(behind,shoal)
        import wind
        scene["wind"] = wind.FORCE[spot.slug]
        from habitat import configure, outline
        top = configure(scene,spot,ground)
        # Segments only trim the picture: each strip is cut at the height of its left end. Show all of it.
        ground["segments"] = [dict(x=x, y=373) for x in (0,81,1964)]
        # The old submerged plants and rocky ridges float over the reshaped flats.
        scene["layers"] = [l for l in scene["layers"] if l is ground or l is fill or any(l is b for b in bands) or
                           l["pos"]["y"] >= -10 or l["pos"]["z"]>=67]
        spawns(scene)
        lift_spawns(scene, ground, top)
        for layer, paint in [(bank,spot.art),(shoal,lambda t: flats(spot,t)),(far,spot.far),(fill,lambda t: water(t,spot.slug)),
                             (bands[0],lambda t: surface_band(t,spot.slug)),
                             (ground,lambda t, top=top: bottom(spot,top,t))]:
            for v in layer["variants"]:
                spr = objs[v["sprite"]["m_PathID"]]
                st = spr.read_typetree()
                texture = objs[st["m_RD"]["texture"]["m_PathID"]]
                tx = texture.read_typetree()
                st["m_Name"] = tx["m_Name"] = spot.name + layer["name"] + v["name"]
                tx["image data"] = paint(v["name"]).transpose(1).tobytes()
                tx["m_StreamData"].update(offset=0, size=0, path="")
                st["m_RD"]["texture"] = add(texture, tx)
                if st.get("m_PhysicsShape"):
                    # The bed, the only solid one. The water fills are cut from the same sprite and are not.
                    st["m_PhysicsShape"] = outline(top) if layer is ground else []
                v["sprite"] = add(spr, st)
                refs.extend([st["m_RD"]["texture"], v["sprite"]])
        for band in bands[1:]:
            band["variants"] = deepcopy(bands[0]["variants"])
        # Florida props on the stock near and middle layers (scenery.py); alternate sheets from spot to spot.
        import scenery
        kit = scenery.props(SPOTS.index(spot) % 2)
        import life
        tools = (next(a for a in scene["anims"] if a["name"] == "-28_otter"), objs, add, refs)
        swaying = []
        for layer in list(scene["layers"]):
            if layer["name"] not in scenery.REPLACE:
                continue
            name, tallest = scenery.REPLACE[layer["name"]]
            if name in life.SWAYING:
                r = objs[layer["variants"][0]["sprite"]["m_PathID"]].read_typetree()["m_Rect"]
                swaying.append(life.prop(layer, scenery.fitted(kit[name], r["width"], r["height"], tallest),
                                         name, len(swaying) + 1, tools))
                scene["layers"].remove(layer)
                continue
            stock = {}
            for v in layer["variants"]:
                st = objs[v["sprite"]["m_PathID"]].read_typetree()
                stock[v["name"]] = stock_rgba(objs[st["m_RD"]["texture"]["m_PathID"]])
            day = stock.get("day") or next(iter(stock.values()))
            for v in layer["variants"]:
                spr = objs[v["sprite"]["m_PathID"]]
                st = spr.read_typetree()
                texture = objs[st["m_RD"]["texture"]["m_PathID"]]
                tx = texture.read_typetree()
                r = st["m_Rect"]
                rect = (r["x"], r["y"], r["width"], r["height"])
                prop = level(scenery.fitted(kit[name], r["width"], r["height"], tallest), name, v["name"])
                img = scenery.paint(prop, rect, (tx["m_Width"], tx["m_Height"]),
                                    scenery.shift(day, stock[v["name"]]))
                st["m_Name"] = tx["m_Name"] = spot.name + layer["name"] + v["name"]
                tx["image data"] = img.transpose(1).tobytes()
                tx["m_StreamData"].update(offset=0, size=0, path="")
                tx["m_TextureFormat"], tx["m_MipCount"] = 4, 1
                tx["m_CompleteImageSize"] = tx["m_Width"] * tx["m_Height"] * 4
                scenery.whole(st)
                st["m_RD"]["texture"] = add(texture, tx)
                v["sprite"] = add(spr, st)
                refs.extend([st["m_RD"]["texture"], v["sprite"]])
        scene["m_Name"] = spot.name
        from dolphin import anims
        scene["anims"] = anims(scene["anims"], objs, add, refs)
        scene["anims"] += swaying + life.tracks(spot, bank, top, tools)
        if spot.slug == "lighthouse":
            import beacon
            scene["anims"].append(beacon.light(bank, tools))
        ptr = add(config, scene)
        preload = root["m_PreloadTable"]
        start = len(preload)
        i = template["preloadIndex"]
        shared = [
            x
            for x in preload[i : i + template["preloadSize"]]
            if x != template["asset"]
        ]
        preload.extend([*shared, *refs, ptr])
        root["m_Container"].append(
            (
                spot.guid,
                dict(preloadIndex=start, preloadSize=len(preload) - start, asset=ptr),
            )
        )
    holder.save_typetree(root)


def content_crc(data):
    import zlib
    from UnityPy.files.BundleFile import BundleFile
    from UnityPy.streams import EndianBinaryReader

    class Content(BundleFile):
        def read_files(self, reader, nodes):
            self.crc = zlib.crc32(reader.bytes)

    return Content(EndianBinaryReader(data), None).crc


def bundle_metadata(raw, bundles):
    """Update Unity's native size and CRC fields for the four rebuilt local bundles."""
    out = bytearray(raw)
    for path, (original, rebuilt) in bundles.items():
        name = path.name.encode()
        if raw.count(name) != 1:
            raise ValueError(path.name)
        start = raw.index(name) + len(name) + 60
        crc, size = struct.unpack_from("<II", raw, start)
        if size != len(original) or (crc and content_crc(original) != crc):
            raise ValueError("Unexpected bundle metadata " + path.name)
        struct.pack_into(
            "<II", out, start, content_crc(rebuilt) if crc else 0, len(rebuilt)
        )
    return bytes(out)
