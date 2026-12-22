import unittest
import struct
import harbour
import halifax as h
import river as r


def original(p):
    if not p.exists():
        raise unittest.SkipTest("Cast n Chill is not installed here")
    data = p.read_bytes()
    return (
        data
        if h.digest(data) == r.HASHES[p]
        else p.with_suffix(".halifax-original").read_bytes()
    )


class Tests(unittest.TestCase):
    def test_pack(self):
        raw = {p: original(p) for p in r.HASHES}
        pack = r.compile_pack(raw)
        self.assertEqual(set(pack), set(raw))
        loc = h.parse(pack[r.BUNDLE], harbour.NAME)[3]
        b = pack[r.CAT]

        def u(i):
            return struct.unpack_from("<I", b, i)[0]

        keys_at = u(8)
        self.assertEqual(b[keys_at : keys_at + u(32)], raw[r.CAT][36 : 36 + u(32)])
        self.assertEqual(u(keys_at - 4), u(32) + 16 * len(r.SPOTS))
        for i, name in enumerate([harbour.NAME, harbour.GUID]):
            at = keys_at + u(32) + 8 * i
            label = u(u(u(at) + 4))
            self.assertEqual(b[label : label + u(label - 4)].decode(), name)
            guid = u(u(u(at + 4)) + 4)
            self.assertEqual(b[guid : guid + 32].decode(), harbour.GUID)
        old = h.parse(raw[r.BUNDLE])[3]
        self.assertEqual(old, h.parse(pack[r.BUNDLE], old["m_Name"])[3])
        (holder,) = [
            o.read_typetree()
            for o in h.UnityPy.load(pack[r.BUNDLE]).objects
            if o.type.name == "AssetBundle"
        ]
        self.assertIn(harbour.GUID, dict(holder["m_Container"]))
        self.assertIn(harbour.COVE, dict(holder["m_Container"]))
        keys = {s["fish"] for s in loc["spawns"]}
        self.assertEqual(keys, {r.PREFIX + k for k in r.ROSTER if r.SPOTS[0].has(k)})
        env = h.UnityPy.load(pack[r.PROD])
        items = {o.path_id: t for o, t in r.rows(env)}
        (main,) = [t for t in items.values() if t.get("id") == "main" and "tables" in t]
        tables = {
            v["title"]: {
                items[p["m_PathID"]]["id"]: items[p["m_PathID"]] for p in v["list"]
            }
            for v in main["tables"]
        }
        import pelican
        objects = {o.path_id: o for o in env.objects}
        def read(p):
            return objects[p["m_PathID"]].read_typetree()
        companion = tables["Companion"][pelican.KEY]
        self.assertIn("dog01", tables["Companion"])
        self.assertEqual(len(companion["cabinSprites"]), 8)
        animator = read(companion["animator"])
        ctrl = read(animator["m_Controller"])
        clips = [read(p) for p in ctrl["m_AnimationClips"]]
        self.assertCountEqual([c["m_Name"] for c in clips], pelican.POSES)
        for clip in clips:
            frames = clip["m_ClipBindingConstant"]["pptrCurveMapping"]
            self.assertEqual([read(p)["m_Name"] for p in frames],
                             [f"Ponce-pose{i}" for i in pelican.POSES[clip["m_Name"]]])
        old_locs = {
            o.path_id: t
            for o, t in r.rows(h.UnityPy.load(raw[r.PROD]))
            if "spotIndex" in t
        }
        self.assertEqual(len(old_locs), 17)
        self.assertEqual(sum("spotIndex" in t for t in items.values()), 23)
        for pid, t in old_locs.items():
            self.assertEqual(t, items[pid])
        self.assertEqual(
            tables["Location"][harbour.SPOT]["asset"]["m_AssetGUID"], harbour.GUID
        )
        for path, table, key in [
            (r.SHARED, "Location Shared Data", "m_Entries"),
            (r.EN, "Location_en-US", "m_TableData"),
        ]:

            def entries(src):
                return next(
                    t[key]
                    for _, t in r.rows(h.UnityPy.load(src))
                    if t["m_Name"] == table
                )

            old = entries(raw[path])
            self.assertEqual(entries(pack[path])[: len(old)], old)
        self.assertEqual(set(tables["Location"][harbour.SPOT]["fish"]), keys)
        self.assertEqual(len(tables["Fish"]), 50 + len(r.STATS))
        for key in keys:
            self.assertEqual(
                tables["Fish"][key]["locations"],
                [s.id for s in r.SPOTS if s.has(key[len(r.PREFIX) :])],
            )
        self.assertEqual(tables["Area"]["halifax"]["cost"], 0)
        for spot in r.SPOTS:
            t = tables["Location"][spot.id]
            self.assertEqual(items[t["area"]["m_PathID"]]["id"], "halifax")
            self.assertEqual(t["asset"]["m_AssetGUID"], spot.guid)
            self.assertIn(spot.guid, dict(holder["m_Container"]))
            self.assertEqual(
                set(t["fish"]), {r.PREFIX + k for k in r.STATS if spot.has(k)}
            )
        self.progress(tables, items)
        self.tackle(tables, items)
        for k in r.BAITS:
            bait = tables["Lure"][r.PREFIX + k]
            self.assertTrue(set(bait["bonuses"]) <= {r.PREFIX + x for x in r.STATS})
            self.assertEqual(bait["bundles"]["list"], ["main"])
        for p in raw:
            self.assertEqual(raw[p], original(p))

    def progress(self, tables, items):
        """Rusty's keys: each spot opens with fish the player can already reach, in one order down the river."""
        import progress as p
        import biology
        spots = {s.id: s for s in r.SPOTS}
        opened = [r.SPOTS[0]]
        self.assertEqual(tables["Location"][harbour.SPOT]["keys"], [])
        for ident, (fish, hint, said) in p.SPOT_KEYS.items():
            key = tables["Key"][ident]
            self.assertEqual(items[key["item"]["m_PathID"]]["id"], ident)
            self.assertEqual([items[k["m_PathID"]]["id"] for k in tables["Location"][ident]["keys"]], [ident])
            self.assertEqual(key["fish"], [r.PREFIX + f for f in fish])
            self.assertTrue(all(any(s.has(f) for s in opened) for f in fish), ident)
            # Not before the latest spot is open: something in the list lives only there and beyond.
            self.assertTrue(len(opened) == 1 or any(not any(s.has(f) for s in opened[:-1]) for f in fish), ident)
            opened.append(spots[ident])
        self.assertEqual(len(opened), len(r.SPOTS))
        rod = tables["Rod"][p.ROD]
        self.assertEqual([items[s["m_PathID"]]["id"] for s in rod["sizes"]], ["m", "l", "xl"])
        self.assertEqual(items[rod["lineType"]["m_PathID"]]["id"], "fluoro")
        self.assertEqual(items[rod["keys"][0]["m_PathID"]]["item"]["m_PathID"],
                         next(i for i, t in items.items() if t is rod))
        for part, title in (("strength", "RodStrength"), ("length", "RodLength")):
            ids = [items[x["m_PathID"]]["id"] for x in rod[part]["levels"]]
            self.assertTrue(set(ids) <= set(tables[title]))
        for ident in p.RULES:
            self.assertEqual(tables["Key"][ident]["item"]["m_PathID"], 0)
        # Fish: real limits, the right weight classes, and the two legends.
        starts = dict(biology.CLASSES)
        for k in r.STATS:
            t = tables["Fish"][r.PREFIX + k]
            self.assertAlmostEqual(t["weight"]["max"], biology.limits(k)[3], places=3)
            names = [items[s["m_PathID"]]["id"] for s in t["sizes"]]
            self.assertEqual(len(names), len(t["sizeSprites"]))
            self.assertLessEqual(starts[names[-1]], t["weight"]["max"])
            self.assertLessEqual(starts[names[0]], max(t["weight"]["min"], 0.99) if names[0] != "s" else 0)
            self.assertEqual(t["legendary"], int(k in ("black-drum", "tarpon")))
            self.assertTrue(t["weight"]["min"] < t["weight"]["avg"] < t["weight"]["max"], k)
            self.assertTrue(t["length"]["min"] < t["length"]["avg"] < t["length"]["max"], k)
            # Length and weight tell the same story.
            f = biology.FISH[k]
            self.assertLess(abs(f.length_at(f.typical[1]) / f.typical[0] - 1), .3, k)

    def tackle(self, tables, items):
        """Every fish, in every size it comes in, has a bait and a rod that fit it."""
        name = lambda p: items[p["m_PathID"]]["id"]
        lures = [(name(l["lureType"]), {name(s) for s in l["sizes"]}, set(l["bonuses"])) for l in tables["Lure"].values()]
        rods = {name(s) for rod in tables["Rod"].values() for s in rod["sizes"]}
        for k in r.STATS:
            fish = tables["Fish"][r.PREFIX + k]
            kinds = {name(p) for p in fish["preferredLureTypes"]}
            for size in map(name, fish["sizes"]):
                self.assertIn(size, rods, k)
                self.assertTrue(any(kind in kinds and size in sizes for kind, sizes, _ in lures), (k, size))
        for k in r.BAITS:                 # a bait named for a fish is a kind that fish takes, in one of its sizes
            bait = tables["Lure"][r.PREFIX + k]
            for fish in bait["bonuses"]:
                t = tables["Fish"][fish]
                self.assertIn(name(bait["lureType"]), {name(p) for p in t["preferredLureTypes"]}, (k, fish))
                self.assertTrue({name(x) for x in bait["sizes"]} & {name(x) for x in t["sizes"]}, (k, fish))
        self.assertIn("xxl", {name(x) for x in tables["Lure"]["halifax-fiddler"]["sizes"]})

    def test_legend_rod(self):
        import progress as p
        items = {o.path_id: t for o,t in r.rows(h.UnityPy.load(original(r.PROD)))}
        rod = next(t for t in items.values() if t.get("id") == "rod05" and "sizes" in t)
        self.assertIn("xxl", [items[s["m_PathID"]]["id"] for s in rod["sizes"]])
        for slot in p.MOUNTS:
            intro = " ".join(v for k,v in p.lines().items() if k.startswith(f"halifax/trophy{slot}/intro/"))
            self.assertIn("Horizon Caster", intro)
            self.assertIn("XXL", intro)

    def test_shop(self):
        """Rusty's wall holds the Halifax legends, and every line he is given exists."""
        import progress as p
        import travelmap
        env = h.UnityPy.load(travelmap.core(original(r.CORE)))
        objs = {o.path_id: o for o in env.objects}
        said = p.lines()
        shops = talk = 0
        for o in env.objects:
            if o.type.name != "MonoBehaviour":
                continue
            t = o.read_typetree()
            if "trophy2Key" in t:
                shops += 1
                for slot, (fish, *_ ) in p.MOUNTS.items():
                    goal = objs[t["trophy%d" % slot]["achievement"]["m_PathID"]].read_typetree()
                    self.assertEqual(goal["fish"]["id"], r.PREFIX + fish)
                    self.assertTrue(goal["id"].startswith("halifax-"))
                self.assertEqual(objs[t["trophy2Key"]["m_PathID"]].read_typetree()["id"], "halifax-spot5")
            elif t.get("id") == "walleye-trophy":
                self.assertEqual(t["fish"]["id"], "walleye")      # the Steam achievement is left alone
            elif t.get("m_Name") == "Dialogue" and "trophyIntro" in t:
                talk += 1
                used = [i["m_TableEntryReference"]["m_Key"] for f in ("trophyIntro", "trophyWin", "trophy2Intro", "trophy2Win")
                        for i in t[f]["items"]]
                ours = [k for k in t["keys"] if k["id"].startswith("halifax-")]
                used += [i["m_TableEntryReference"]["m_Key"] for k in ours for i in k["items"]]
                self.assertEqual(sorted(used), sorted(said))
                self.assertEqual({k["id"] for k in ours}, {*p.SPOT_KEYS, p.ROD, *p.RULES})
        self.assertEqual((shops, talk), (2, 1))
        self.assertTrue(all("{" not in s for s in said.values()))
        table = {}
        for raw, key in zip(r.labels(original(r.SHARED), original(r.EN)), ("m_Entries", "m_TableData")):
            table[key] = next(t for _, t in r.rows(h.UnityPy.load(raw)) if t["m_Name"].startswith("Dialogue") and key in t)
        names = {e["m_Key"]: e["m_Id"] for e in table["m_Entries"]["m_Entries"]}
        text = {e["m_Id"]: e["m_Localized"] for e in table["m_TableData"]["m_TableData"]}
        for k, s in said.items():
            self.assertEqual(text[names[k]], s)

    def test_stock_guard(self):
        with self.assertRaises(ValueError):
            h.build(b"unexpected")

    def test_roundtrip(self):
        # Real input in memory only. No Windows game files staged on WSL disk.
        data = original(h.BUNDLE)
        result = h.build(data)
        _, _, _, before = h.parse(data)
        _, _, _, after = h.parse(result, before["m_Name"])
        for key in before.keys() - {"layers"}:
            self.assertEqual(before[key], after[key], key)
        for layer in before["layers"]:
            if "physics" in layer["tags"] or layer["pos"]["z"] >= 67:
                self.assertIn(layer, after["layers"])
        self.assertEqual(len(after["spawns"]), 10)
        self.assertEqual(len({s["fish"] for s in after["spawns"]}), 5)

    def test_hook_at_head(self):
        from PIL import Image
        for slug in r.STATS:
            for side in (10, 14, 20, 45, 65, 88):
                src = r.fish(slug, side, side)
                out = r.hooked_fish(slug, side, side)
                self.assertEqual(out.getbbox()[0], 0)
                self.assertEqual(out.crop(out.getbbox()).tobytes(),
                                 src.crop(src.getbbox()).transpose(Image.Transpose.FLIP_LEFT_RIGHT).tobytes())

    def test_sprite_sheet(self):
        from fish import fish, ROSTER

        for k in ROSTER:
            for size in [10, 14, 20, 32, 88]:
                sprite = fish(k, size, size)
                self.assertIsNotNone(sprite.getbbox())
                self.assertEqual(sprite.getchannel("A").getextrema(), (0, 255))
        self.assertEqual(fish("ray", 20, 20).getbbox()[0], 0)

    def test_scale(self):
        for k, (lo, hi, a, b) in r.LIMITS.items():
            length, wt, *_ = r.STATS[k]
            self.assertTrue(lo < length < hi and a < wt < b)
        self.assertEqual(r.LIMITS["ray"][1], 24)      # the Atlantic stingray, wing to wing


if __name__ == "__main__":
    unittest.main()
