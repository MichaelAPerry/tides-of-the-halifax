import unittest
from unittest.mock import patch
from itertools import cycle
import motion
import traffic


class Traffic(unittest.TestCase):
    def test_half_hour(self):
        def samples(*args):
            pics, sequences = args[-2:]
            time = tick = 0
            time = sequences[0][1][0][3]
            while tick < time:
                yield None
                tick += 33
            loop = [frame for _, frames, _, _ in sequences[1:] for frame in motion.glide(frames, pics)]
            for p, x, _, ms in cycle(loop):
                time += ms
                while tick < time:
                    yield None if p is None else (x, x + pics[p].width)
                    tick += 33

        with patch("life.track", samples):
            cars = traffic.cars(())
        for lane in (cars[:4], cars[4:]):
            for _ in range(1800000 // 33 + 1):
                visible = sorted(filter(None, (next(car) for car in lane)))
                for a, b in zip(visible, visible[1:]):
                    self.assertLess(a[1], b[0])

    def test_wheels_on_the_road(self):
        """Every vehicle keeps to the bridge's own depth, and its lower end touches the road wherever it is."""
        tracks = []
        with patch("life.track", lambda *a: tracks.append(a[-3:])):
            traffic.cars(())
        for root, pics, sequences in tracks:
            self.assertEqual(root[2], 38)
            for _, frames, _, _ in sequences:
                for p, x, y, _ in motion.glide(frames, pics):
                    if p is None or abs(x) > 520:
                        continue
                    half = pics[p].width / 2
                    ends = [traffic.road(540 + x - half), traffic.road(540 + x + half)]
                    self.assertAlmostEqual(y - pics[p].height / 2, min(ends), delta=2)
