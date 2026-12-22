"""The six later catches and the solitary bottom flounder."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from PIL import Image
import fish as f
import river as r
from region import SPOTS

NEW = ("jack-crevalle", "puffer", "lane-snapper", "grouper", "cutlassfish", "black-drum")
OLD = ("sheepshead", "whiting", "bonnethead", "sharpnose", "blacktip", "mangrove-snapper", "pinfish",
       "spadefish", "lizardfish", "hardhead", "sailcat", "flounder", "redfish", "ray")


class Roster(unittest.TestCase):
    def test_bait_tables(self):
        root = Path(__file__).resolve().parent.parent
        readme = (root / "README.md").read_text().splitlines()
        guide = (root / "Guide.txt").read_text().splitlines()
        for name, _, keys in r.BAITS.values():
            targets = ", ".join(f.ROSTER[k] for k in keys.split())
            self.assertIn(f"| {name} | {targets} |", readme)
            self.assertIn(f"{name:<16}{targets}", guide)

    def test_weight_curves(self):
        import biology as b
        from statistics import median
        errors = []
        upper = []
        for k, fish in b.FISH.items():
            length, weight = b.curves(k)
            for table, usual, ceiling in zip((length, weight), fish.typical, b.limits(k)[1::2]):
                values = [b.interpolate(table, s) for s in range(101)]
                self.assertTrue(all(x < y for x, y in zip(values, values[1:])), k)
                self.assertAlmostEqual(values[70], usual, delta=.15 * usual + 1e-10, msg=k)
                self.assertAlmostEqual(values[100], ceiling, msg=k)
            for score in range(10, 101):
                implied = fish.heaviest * (b.interpolate(length, score) / fish.longest)**3
                error = abs(b.weight_at(k, score) / implied - 1)
                errors.append(error)
                if score >= 50:
                    upper.append(error)
        # Rounded regression ceilings. Spadefish at 10 dominates the worst
        # error, so also guard ordinary performance and the upper scores.
        self.assertLess(max(errors), 1.65)
        self.assertLess(median(errors), .15)
        self.assertLess(max(upper), .61)

    def test_trophy_quotes(self):
        import biology as b
        import progress
        lines = progress.lines()
        for slot, (k, *_) in progress.MOUNTS.items():
            pounds = int(b.weight_at(k, 90) // 5 * 5)
            for part in ("intro", "win"):
                prefix = f"halifax/trophy{slot}/{part}/"
                self.assertTrue(any(f"{pounds} pounds" in line for key, line in lines.items()
                                    if key.startswith(prefix)), (k, part))

    def test_old_kept_new_added(self):
        self.assertEqual(tuple(f.ROSTER)[:len(OLD)], OLD)
        self.assertEqual(f.CATCHES, NEW)
        self.assertEqual(set(f.ROSTER), set(OLD) | set(NEW) | set(f.MORE) | set(f.BUCKET))
        for table in (r.STATS, r.LIMITS, r.ZONES):
            self.assertEqual(set(table), set(f.ROSTER))
        # Label ids stay below the bait, pelican and location ranges.
        self.assertLess(max(r.IDS.values()), r.LABEL + 100)

    def test_new_catches_have_places_baits_and_names(self):
        baited = {k for _, _, bonus in r.BAITS.values() for k in bonus.split()}
        self.assertLessEqual(baited, set(f.ROSTER))
        for k in NEW:
            self.assertIn(k, baited)
            self.assertTrue(f.ROSTER[k].strip())
            self.assertTrue([s for s in SPOTS if s.catches and s.has(k)], k)
            lo, hi, light, heavy = r.LIMITS[k]
            length, weight, stamina, speed, lures = r.STATS[k]
            self.assertTrue(lo < length < hi and light < weight < heavy, k)
            self.assertTrue(1 <= stamina <= 5 and 1 <= speed <= 5, k)
            self.assertLessEqual(set(lures.split()), {"jighead", "float", "dropshot", "swimbait", "glidebait"})
        for s in SPOTS:
            self.assertLessEqual(set(s.catches.split()), set(f.ROSTER), s.slug)
            # The travel map's card has room for about 140 letters of names.
            self.assertLessEqual(len(", ".join(f.ROSTER[k] for k in s.catches.split())), 140, s.slug)
        self.assertEqual({k for s in SPOTS for k in s.catches.split()}, set(f.ROSTER))

    def test_flounder_solitary_on_the_bottom(self):
        import halifax as h
        from bed import surface
        from harbour import lift_spawns
        from tests import original
        self.assertIn("flounder", r.SOLITARY)
        self.assertIn("flounder", r.BOTTOM)
        _, objects, _, stock = h.parse(original(h.BUNDLE))
        zones = [s["worldBounds"]["y"] for s in stock["spawns"]]
        self.assertEqual(zones[r.ZONES["flounder"]], min(zones))
        ground = next(l for l in stock["layers"] if "physics" in l["tags"])
        st = objects[ground["variants"][0]["sprite"]["m_PathID"]].read_typetree()
        top = surface(r.stock_rgba(objects[st["m_RD"]["texture"]["m_PathID"]]))
        for spot in SPOTS:
            if not spot.has("flounder"):
                continue
            _, _, _, scene = h.parse(original(h.BUNDLE))
            r.populate(scene, spot)
            lift_spawns(scene, ground, top)
            (flat,) = [s for s in scene["spawns"] if s["fish"] == r.PREFIX + "flounder"]
            self.assertEqual(len(flat["points"]), 1, spot.slug)
            others = [s for s in scene["spawns"] if s is not flat]
            # Its zone and its one fish sit no higher than any other zone's floor.
            self.assertLessEqual(flat["worldBounds"]["y"], min(s["worldBounds"]["y"] for s in others) + 1e-6)
            self.assertLessEqual(flat["points"][0]["y"], min(p["y"] for s in others for p in s["points"]))
            # Lying on the bed: within 24 px of the stock riverbed under it (lift_spawns keeps zones 10 px clear, points 4 more).
            point = flat["points"][0]
            bed = ground["pos"]["y"] + 373 - top[int(point["x"] - (ground["pos"]["x"] - len(top) / 2))]
            self.assertLessEqual(point["y"] - bed, 24, spot.slug)


class Sheet(unittest.TestCase):
    def synthetic(self, folder, mode="RGBA", touch=False):
        # Coloured blocks stand in for the artwork in a temporary folder; never shipped.
        path = Path(folder) / "catches.png"
        img = Image.new("RGBA", (40, 30))
        for i in range(6):
            x, y = i % 2 * 20, i // 2 * 10
            for px in range(x + 2, x + 18 - i):
                for py in range(y + 3, y + 7):
                    img.putpixel((px, py), (i * 40, 90, 60, 255))
        if touch:
            img.putpixel((0, 5), (1, 1, 1, 255))
        img.convert(mode).save(path)
        return path

    def test_order_and_crop(self):
        with TemporaryDirectory() as folder:
            cells = f.catch_cells(self.synthetic(folder))
            self.assertEqual([c.getpixel((0, 0))[0] for c in cells], [i * 40 for i in range(6)])
            self.assertEqual([c.size for c in cells], [(16 - i, 4) for i in range(6)])

    def test_rejects_bad_sheets(self):
        with TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                f.catch_cells(Path(folder) / "missing.png")
            with self.assertRaises(ValueError):
                f.catch_cells(self.synthetic(folder, mode="RGB"))
            with self.assertRaises(ValueError):
                f.catch_cells(self.synthetic(folder, touch=True))

    @unittest.skipUnless(f.CATCH_SHEET.is_file(), "catches.png not supplied yet")
    def test_supplied_sheet(self):
        for k in NEW:
            for size in (10, 20, 47, 88):
                sprite = f.fish(k, size, size)
                self.assertIsNotNone(sprite.getbbox(), k)
                self.assertEqual(set(sprite.getchannel("A").getdata()) - {0, 255}, set(), k)
            hooked = r.hooked_fish(k, 40, 40)
            self.assertEqual(hooked.getbbox()[0], 0, k)


if __name__ == "__main__":
    unittest.main()
