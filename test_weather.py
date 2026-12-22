"""Wind and tide: gusts cross the bank in step, and dawn and dusk are low water."""
import unittest
from unittest.mock import patch
from PIL import Image
import life
import motion_check
import tide
import wind
from region import SPOTS


class Wind(unittest.TestCase):
    def test_gust_crosses_and_dies(self):
        peak = [max(range(wind.STATES), key=lambda s: wind.gust(s, x)) for x in (0, 540, 1079)]
        self.assertEqual(peak, sorted(peak))
        self.assertGreater(peak[2] - peak[0], 10)
        for x in range(0, 1080, 40):
            self.assertLess(wind.gust(wind.STATES - 1, x), 0.12)
            self.assertEqual(wind.gust(3, x), 0)
            for s in range(wind.STATES):
                self.assertTrue(0 <= wind.lean(s, x) <= 1)

    def test_lull_joins_gust(self):
        for a, b in zip(wind.ROUND, wind.ROUND[1:] + wind.ROUND[:1]):
            for x in (0, 300, 1079):
                self.assertLess(abs(wind.lean(a, x) - wind.lean(b, x)), 0.55)

    def test_bend_keeps_the_foot(self):
        post = Image.new("RGBA", (9, 40))
        post.paste((90, 60, 30, 255), (4, 0, 5, 40))
        give = wind.clumps(post.size, 5, 30, 4)
        seen = set()
        for s in range(wind.STATES):
            out = wind.bend(post, s, give, 4, 500)
            self.assertEqual(out.size, (17, 40))
            self.assertEqual(out.crop((0, 36, 17, 40)).getbbox()[0], 8)
            seen.add(out.crop((0, 0, 17, 1)).getbbox()[0])
        self.assertGreaterEqual(max(seen) - min(seen), 2)

    def test_crowns_do_not_shear(self):
        """Inside a clump every row moves together: most neighbouring rows share one shift."""
        block = Image.new("RGBA", (60, 48), (40, 90, 40, 255))
        out = wind.states(block, 10, 40, 4, 300)
        gust = max(out, key=lambda i: i.crop((0, 0, i.width, 1)).getbbox()[0])
        edge = [gust.crop((0, y, gust.width, y + 1)).getbbox()[0] for y in range(30)]
        self.assertLess(sum(a != b for a, b in zip(edge, edge[1:])), 9)

    def test_tracks_keep_step(self):
        lengths = {}
        with patch.object(life, "track", side_effect=lambda *a: a[-5:]):
            for spot in SPOTS:
                for name, _, _, _, seqs in life.tracks(spot, {"pos": dict(x=0, z=38)}, [200] * 1965, ()):
                    for key, frames, *_ in seqs:
                        if key == "wind":
                            lengths[spot.slug, name] = sum(f[3] for f in frames)
        self.assertGreater(len(lengths), 30)
        self.assertEqual(len(set(lengths.values())), 1)


class Motion(unittest.TestCase):
    def test_glide_keeps_time_and_takes_small_steps(self):
        import motion
        walk = [(0, 5 * k, 0, 360) for k in range(20)] + [(None, 0, 0, 500), (0, 400, 0, 100), (1, 0, 0, 100)]
        out = motion.glide(walk)
        self.assertEqual(sum(f[3] for f in out), sum(f[3] for f in walk))
        moves = [abs(b[1] - a[1]) for a, b in zip(out, out[1:]) if None not in (a[0], b[0])]
        self.assertEqual(sorted(set(moves)), [1, 400])          # one pixel at a time; the cut stays a cut
        self.assertEqual(out[-1], (1, 0, 0, 100))

    def test_growing_splash_keeps_its_foot(self):
        import motion
        pics = [Image.new("RGBA", (9, h)) for h in (6, 20)]
        out = motion.glide([(0, 0, 3, 190), (1, 0, 10, 190), (0, 0, 3, 190)], pics)
        self.assertEqual({y - pics[p].height / 2 for p, _, y, _ in out}, {0})

    def test_heads_stay_still_while_wings_beat(self):
        import motion
        for name, right in (("osprey", .8), ("pelican", .8), ("manatee", .85)):
            frames = motion.cycle(name, 40)
            self.assertEqual(len({f.size for f in frames}), 1)
            box = lambda f: f.crop((int(f.width * right), 0, f.width, f.height)).getbbox()
            tips = [box(f)[3] for f in frames[:3]]
            self.assertLessEqual(max(tips) - min(tips), 3, name)

    def test_road_is_smooth(self):
        import traffic
        road = [traffic.road(x) for x in range(1080)]
        slopes = [b - a for a, b in zip(road, road[1:])]
        self.assertLess(max(map(abs, slopes)), .16)
        self.assertLess(max(abs(b - a) for a, b in zip(slopes, slopes[1:])), .02)
        self.assertGreater(road[540], 60)


class Tide(unittest.TestCase):
    def test_two_lows_a_day(self):
        for spot in SPOTS:
            for time in ("dawn", "day", "dusk", "night"):
                box = tide.flats(spot, time).getbbox()
                self.assertEqual(bool(box), time in ("dawn", "dusk"), (spot.slug, time))
                if box:
                    self.assertLess(310 - box[1], 24)

    def test_disappearing_island(self):
        island = next(s for s in SPOTS if s.slug == "island")
        # The crowd's red umbrella stands only while the bar is bare.
        def red(time):
            return sum(p[0] > 150 and p[0] > 1.8 * p[1] and p[3] for p in
                       island.painting(time).crop((475, 280, 500, 296)).get_flattened_data())
        self.assertGreater(red("dusk"), 10)
        self.assertEqual(red("day"), 0)

    def test_hours(self):
        clump = Image.new("RGBA", (30, 40), (50, 80, 30, 255))
        pics, table = tide.cycle(wind.states(clump, 14, 40, 2, 300))
        def height(hour):
            i, _, y, _ = motion_check.playing(table, hour, 100000)
            self.assertEqual(y, pics[i].height / 2)       # the foot always meets the water
            return pics[i].height
        self.assertEqual([height(h) for h in ("dawn", "day", "dusk", "night")], [40, 40 - tide.RISE] * 2)
        self.assertEqual({sum(f[3] for f in frames) for name, frames, *_ in table if name != "start"},
                         {wind.STEP * len(wind.ROUND)})
        with patch.object(life, "track", side_effect=lambda *a: a[-5:]):
            (_, _, _, _, seqs), = tide.raccoon(SPOTS[0], ())
        self.assertIsNone(motion_check.playing(seqs, "day", 300000)[0])
        self.assertIsNotNone(motion_check.playing(seqs, "dusk", 300000)[0])

    def test_fish_follow_the_water(self):
        import copy
        import halifax
        import river
        from tests import original
        stock = halifax.parse(original(halifax.BUNDLE))[3]
        for spot in SPOTS:
            scene = copy.deepcopy(stock)
            river.populate(scene, spot)
            kinds = {s["fish"] for s in scene["spawns"]}
            tide.spawns(scene)
            for fish in kinds:
                hours = 0
                for s in scene["spawns"]:
                    if s["fish"] == fish and s["sizeRange"]["min"] < 90:
                        self.assertFalse(hours & s["timesOfDay"], fish)
                        hours |= s["timesOfDay"]
                self.assertEqual(hours, 15, fish)     # every catch is there at every hour


if __name__ == "__main__":
    unittest.main()
