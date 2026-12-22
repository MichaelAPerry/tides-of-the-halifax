import struct
import unittest
import UnityPy
import halifax as h
import river as r
from region import SPOTS
from tests import original

# Stock location pins (mapPos) on Steam 1.3.1(174).
STOCK_PINS = [(0, -44), (50, -26), (61, 40), (-33, 9), (1, 31), (85, -45), (126, -24),
              (126, -49), (-76, 43), (-110, 27), (-147, 55), (17, 73), (-42, 77)]


class Pins(unittest.TestCase):
    def test_on_lower_river_clear_of_stock(self):
        for s in SPOTS:
            near = min(((s.x - x) ** 2 + (s.y - y) ** 2) ** .5 for x, y in STOCK_PINS)
            self.assertGreaterEqual(near, 14, s.slug)
            # The estuary and lower river: south of every lake and "?" area.
            self.assertLess(s.y, 0, s.slug)
        for a in SPOTS:
            for b in SPOTS:
                if a is not b:
                    self.assertGreaterEqual(((a.x - b.x) ** 2 + (a.y - b.y) ** 2) ** .5, 14)

    def test_river_painted_on_both_maps(self):
        from PIL import Image
        import travelmap
        env = UnityPy.load(original(r.CORE))
        stock = {t["m_Name"]: travelmap.decode(o) for o, t in
                 ((o, o.read_typetree()) for o in env.objects if o.type.name == "Texture2D") if t["m_Name"] in travelmap.PATCHES}
        self.assertEqual(set(stock), set(travelmap.PATCHES))
        for name, img in stock.items():
            new = travelmap.paint(name, img)
            changed = [(x, y) for y in range(img.height) for x in range(img.width) if new.getpixel((x, y)) != img.getpixel((x, y))]
            self.assertGreater(len(changed), 2000, name)
            # Inside the map's frame, below or right of every stock river spot.
            for x, y in changed:
                X, Y = (x, y) if name == "map-bg" else (y + 80, 390 - x)
                self.assertTrue(190 <= X <= 402 and 245 <= Y <= 298, (name, X, Y))
        # Every pin is on the repainted stretch.
        patch = Image.open("halifax-map.png").getchannel("A")
        for s in SPOTS:
            x, y = s.x + 248, 216 - s.y
            self.assertTrue(patch.crop((x - 5, y - 5, x + 6, y + 6)).getbbox(), s.slug)


class Pictures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = UnityPy.load(r.production(original(r.PROD)))
        recs = list(r.rows(env))
        cls.objs = {o.path_id: o for o in env.objects}
        idx = {o.path_id: t for o, t in recs}
        (main,) = [t for _, t in recs if t.get("id") == "main" and "tables" in t]
        cls.tables = {v["title"]: [idx[p["m_PathID"]] for p in v["list"]] for v in main["tables"]}

    def sprite(self, ptr):
        return self.objs[ptr["m_PathID"]].read_typetree()

    def img(self, ptr):
        return r.stock_rgba(self.objs[self.sprite(ptr)["m_RD"]["texture"]["m_PathID"]])

    def test_fish_fit_and_whole_meshes(self):
        for f in self.tables["Fish"]:
            if not f["id"].startswith(r.PREFIX):
                continue
            self.assertEqual(self.img(f["thumbSprite"]).size, (20, 20), f["id"])
            for ptr in [f["sprite"], f["thumbSprite"], *f["sizeSprites"]]:
                st = self.sprite(ptr)
                rd = st["m_RD"]
                self.assertEqual(rd["m_VertexData"]["m_VertexCount"], 4, f["id"])
                xs = struct.unpack_from("<12f", bytes(rd["m_VertexData"]["m_DataSize"]))[0::3]
                tr = rd["textureRect"]
                self.assertTrue(tr["width"] <= max(xs) - min(xs) <= tr["width"] + 2, f["id"])
                i = self.img(ptr)
                x0, y0, x1, y1 = i.getbbox()
                self.assertTrue(tr["x"] <= x0 and x1 <= tr["x"] + tr["width"] + 1e-3, f["id"])
                self.assertEqual(set(i.getchannel("A").getdata()) - {0, 255}, set(), f["id"])

    def test_shark_thumbnail_keeps_swimming_size(self):
        by_id = {f["id"]: f for f in self.tables["Fish"]}
        for species in ("blacktip", "sharpnose", "bonnethead"):
            record = by_id[r.PREFIX + species]
            left, top, right, bottom = self.img(record["thumbSprite"]).getbbox()
            self.assertLessEqual(right-left, 14)
            self.assertAlmostEqual(left+right, 20, delta=2)
            self.assertAlmostEqual(top+bottom, 20, delta=2)
            for ptr in record["sizeSprites"]:
                self.assertGreaterEqual(self.img(ptr).crop(self.img(ptr).getbbox()).width, 8)

    def test_baits_free_with_icons(self):
        baits = [t for t in self.tables["Lure"] if t["id"].startswith(r.PREFIX)]
        self.assertEqual(len(baits), len(r.BAITS))
        for t in baits:
            self.assertEqual((t["cost"], t["startAvailable"]), (0, 1))
            sizes = [self.img(t[k]).size for k in ("sprite", "thumbSprite", "thumbHalfSprite")]
            self.assertEqual(sizes, [(38, 38), (16, 16), (8, 8)], t["id"])

    def test_own_area_card(self):
        (area,) = [t for t in self.tables["Area"] if t["id"] == "halifax"]
        (ice,) = [t for t in self.tables["Area"] if t["id"] == "ocean1"]
        for k in ("sprite", "stampedSprite", "translateSprite", "stampedTranslateSprite"):
            self.assertNotEqual(area[k]["m_PathID"], ice[k]["m_PathID"], k)
            ours, theirs = self.img(area[k]), self.img(ice[k])
            self.assertEqual(ours.size, (126, 76))
            # Same card: only the name, the tower and the headland change.
            same = sum(a == b for a, b in zip(ours.getdata(), theirs.getdata()))
            self.assertGreater(same / (126 * 76), .5)
            self.assertNotEqual(ours.crop((3, 4, 84, 18)).tobytes(), theirs.crop((3, 4, 84, 18)).tobytes())


class Riverbed(unittest.TestCase):
    def test_bed_starts_at_stock_ground_art(self):
        from bed import bottom, surface
        from region import SPOTS
        env, objects, config, scene = h.parse(original(h.BUNDLE))
        ground = next(l for l in scene["layers"] if "physics" in l["tags"])
        st = objects[ground["variants"][0]["sprite"]["m_PathID"]].read_typetree()
        top = surface(r.stock_rgba(objects[st["m_RD"]["texture"]["m_PathID"]]))
        art = bottom(SPOTS[0], top, "day").getchannel("A").load()
        for x in range(0, 1965, 7):
            # Nothing solid above the stock ground except thin grass and pebbles (<= 16 px).
            solid = [y for y in range(0, max(0, top[x] - 16)) if art[x, y]]
            self.assertEqual(solid, [], "column %d" % x)



class Spawns(unittest.TestCase):
    def test_zones_above_riverbed(self):
        from bed import surface
        from harbour import lift_spawns
        env, objects, config, scene = h.parse(original(h.BUNDLE))
        ground = next(l for l in scene["layers"] if "physics" in l["tags"])
        st = objects[ground["variants"][0]["sprite"]["m_PathID"]].read_typetree()
        top = surface(r.stock_rgba(objects[st["m_RD"]["texture"]["m_PathID"]]))
        from region import SPOTS
        r.populate(scene, SPOTS[0])
        lift_spawns(scene, ground, top)
        left = ground["pos"]["x"] - len(top) / 2
        for s in scene["spawns"]:
            b = s["worldBounds"]
            cols = range(max(0, int(b["x"] - left)), min(len(top), int(b["x"] + b["width"] - left) + 1))
            floor = max(ground["pos"]["y"] + 373 - top[c] for c in cols)
            self.assertGreaterEqual(b["y"], floor, s["fish"])
            self.assertTrue(all(p["y"] >= b["y"] for p in s["points"]), s["fish"])


class Dolphins(unittest.TestCase):
    def test_tracks_replace_otters(self):
        import struct
        built = h.UnityPy.load(h.build(original(h.BUNDLE), r.populate))
        from region import SPOTS
        env, objects, config, scene = h.parse(built, SPOTS[0].name)
        pods = [a for a in scene["anims"] if "dolphin" in a["name"]]
        # One track per dolphin: a pod of 3 close in and 5 farther out.
        self.assertEqual([a["instances"][0]["name"] for a in pods],
                         ["Bottlenose Dolphin"] + ["Bottlenose Dolphin %d" % i for i in (2, 3)]
                         + ["Bottlenose Dolphin Far"] + ["Bottlenose Dolphin Far %d" % i for i in (2, 3, 4, 5)])
        self.assertEqual(len({a["name"] for a in scene["anims"]}), len(scene["anims"]))
        for a in pods:
            tex = objects[a["texture"]["m_PathID"]].read()
            img = h.rgba(tex)
            self.assertEqual(set(img.getchannel("A").getdata()) - {0, 255}, set())
            meshes = a["data"]["meshes"]
            self.assertGreater(len(meshes), 43)  # hidden frame, 40 poses, 2 splashes, then splash composites
            for m in meshes[1:]:
                vd = objects[m["mesh"]["m_PathID"]].read_typetree()["m_VertexData"]
                xs = [struct.unpack_from("<3f2e", bytes(vd["m_DataSize"]), i * 16) for i in range(4)]
                self.assertTrue(all(0 <= v[3] <= 1 and 0 <= v[4] <= 1 for v in xs))
            seqs = {s["name"]: s for s in a["data"]["anims"]}
            for s in seqs.values():
                for f in s["frames"]:
                    # The game draws only a frame's first mesh, so every frame has exactly one.
                    self.assertEqual(len(f["meshIndices"]), 1)
                    self.assertEqual(len(f["meshPos"]), 1)
                    self.assertTrue(0 <= f["meshIndices"][0] < len(meshes))
                for group in s["next"]["list"]:
                    self.assertTrue(set(group["anims"]) <= set(seqs), s["name"])
                    # No random branch: a pod's tracks must keep step.
                self.assertLessEqual(len(s["next"]["list"]), 1, s["name"])
            # One near leader leaps. Others roll just under the surface. Passes start and
            # end off screen (wider than the 2544 px scene's half).
            ys = [f["meshPos"][0]["y"] for f in seqs["right"]["frames"]]
            xs_ = [f["meshPos"][0]["x"] for f in seqs["right"]["frames"]]
            if a is pods[0]:
                self.assertGreater(max(ys), 10)
            else:
                self.assertTrue(-9 <= max(ys) <= 4)
            self.assertLessEqual(max(f["meshPos"][0]["y"] for f in seqs["left"]["frames"]),4)
            self.assertLess(min(ys), -5)
            self.assertLess(xs_[0], -1300)
            self.assertGreater(xs_[-1], 1300)
            self.assertTrue(any(f["meshIndices"][0] > 42 for f in seqs["right"]["frames"]))  # splashes drawn
        self.living_things(built)

    def test_swimming(self):
        """Dolphins tip up to rise and down to dive, and stay level with the boat so the waterline fits them."""
        import dolphin as d
        for pod in d.PODS:
            self.assertLessEqual(abs(pod["z"]), 5)
            for m in range(pod["size"]):
                steps = d.path(pod, m)
                for a, b in zip(steps, steps[1:]):
                    rise = b[2] - a[2]
                    if a[0] in range(d.UP, d.UP + 4):
                        self.assertGreaterEqual(rise, -.6)
                    elif a[0] in range(d.DOWN, d.DOWN + 4):
                        self.assertLessEqual(rise, .6)
                    else:
                        self.assertLess(abs(rise), .08 * pod["length"])

    def test_shoal_keeps_station(self):
        """From one picture to the next the school's fish stay where they are; only tails and a pixel of drift change."""
        from PIL import Image, ImageFilter
        import fauna
        pics = fauna.shoal(("jetty", 13), fauna.MULLET, 34, (120, 34), 0)
        for a, b in zip(pics, pics[1:] + pics[:1]):
            near = a.getchannel("A").filter(ImageFilter.MaxFilter(7))
            stray = sum(1 for v, w in zip(b.getchannel("A").tobytes(), near.tobytes()) if v and not w)
            self.assertEqual(stray, 0)

    def living_things(self, built):
        """Every location: trees, birds, osprey, crabs and shrimp on tracks the game can play."""
        from estuary import BIRDS
        from region import SPOTS
        for spot in SPOTS:
            env, objects, config, scene = h.parse(built, spot.name)
            names = [a["instances"][0]["name"] for a in scene["anims"]]
            for start, n in (("Shoreline trees", 2),
                             ("Cloud", 4), ("Wind on the water", 5), ("Jetty spray", 7 if spot.slug == "jetty" else 0),
                             ("Angler", {"jetty": 6, "harbour": 2}.get(spot.slug, 0)),
                             ("Fiddler", {"harbour": 22, "dunlawton": 22, "creek": 24}.get(spot.slug, 0)),
                             ("Royal tern", 2 if spot.slug in ("jetty", "island", "lighthouse") else 0),
                             ("Ponce Inlet Light", 1 if spot.slug == "lighthouse" else 0),
                             ("Traffic", 8 if spot.slug == "dunlawton" else 0),
                             ("Passing boat", 1 if spot.slug in ("jetty", "creek") else 2),
                             ("Raccoon", int(spot.slug in ("harbour", "dunlawton", "creek"))), ("Osprey", 1), ("Shore bird", len(BIRDS[spot.slug])),
                             ("Blue crab", 5), ("Shrimp", 14 if spot.slug in ("harbour", "dunlawton", "creek", "lighthouse") else 6), ("Bottlenose", 8), ("Tree ", 7)):
                self.assertEqual(sum(x.startswith(start) for x in names), n, (spot.slug, start))
            self.assertEqual(len(set(names)), len(names))
            for a in scene["anims"]:
                tex = objects[a["texture"]["m_PathID"]].read_typetree()
                self.assertLessEqual(max(tex["m_Width"], tex["m_Height"]), 2048 if a["name"].split("-")[-1][:4] in ("tree", "gras", "ripp", "spra", "clou", "racc", "fidd", "mull", "leap", "run1", "angl", "car1", "boat") else 16384, a["name"])
                seqs = {s["name"] for s in a["data"]["anims"]}
                for s in a["data"]["anims"]:
                    self.assertTrue(s["frames"], a["name"])
                    for f in s["frames"]:
                        self.assertEqual((len(f["meshIndices"]), len(f["meshPos"])), (1, 1))
                        self.assertLess(f["meshIndices"][0], len(a["data"]["meshes"]))
                        self.assertGreater(f["duration"], 0)
                    # Nothing lurches: anything on the move takes small steps, many times a second.
                    for f, g in zip(s["frames"], s["frames"][1:]):
                        if 0 in (f["meshIndices"][0], g["meshIndices"][0]) or "olphin" in a["name"]:
                            continue
                        step = 0 if "beacon" in a["name"] else max(abs(f["meshPos"][0][k] - g["meshPos"][0][k]) for k in
                                   ("xy" if f["meshIndices"] == g["meshIndices"] else "x"))
                        if step <= 14:
                            self.assertLessEqual(step, 5, (a["name"], s["name"]))
                            if step > 1:
                                self.assertLessEqual(f["duration"], 70, (a["name"], s["name"], step))
                    for g in s["next"]["list"]:
                        self.assertTrue(set(g["anims"]) <= seqs)
            # What a lure lands on is the bed as drawn, everywhere.
            (bed,) = [l for l in scene["layers"] if "physics" in l["tags"]]
            self.assertEqual({p["y"] for p in bed["segments"]}, {373})
            for v in bed["variants"]:
                st = objects[v["sprite"]["m_PathID"]].read_typetree()
                art = h.rgba(objects[st["m_RD"]["texture"]["m_PathID"]].read())
                (shape,) = st["m_PhysicsShape"]
                for p in shape[5:-6:9]:
                    x = int(p["x"] + art.width / 2)
                    column = art.crop((x, 0, x + 1, art.height)).getchannel("A").getbbox()
                    self.assertTrue(-24 <= (art.height - p["y"]) - column[1] <= 40, (spot.slug, x))
                    self.assertEqual(art.getpixel((x, min(372, int(art.height - p["y"]) + 2)))[3], 255)
            zs = [l["pos"]["z"] for l in scene["layers"] if l["name"] in ("+38_layer-6795", "+45_halifax-water", "+35_halifax-tide", "+60_halifax-far")]
            near = [l for l in scene["layers"] if l["name"].endswith("_halifax-surface")]
            self.assertEqual([l["pos"]["z"] for l in near], [6, 14, 24, 34])
            self.assertEqual([l["pos"]["z"] for l in scene["layers"]], sorted(l["pos"]["z"] for l in scene["layers"]))
            # Nothing that swims is hidden behind the nearest band.
            for a in scene["anims"]:
                if a["instances"][0]["name"].startswith(("Bottlenose", "Manatee", "Striped", "Anchov", "Terrapin", "Shrimp", "Blue crab")):
                    self.assertLess(a["depth"], 6, a["name"])
            self.assertEqual(zs, [35, 38, 45, 60])

if __name__ == "__main__":
    unittest.main()
