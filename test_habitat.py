import unittest
import copy
import halifax
import river
from habitat import configure, WATER
from harbour import lift_spawns
from region import SPOTS
from tests import original
from dolphin import PODS, path

class Habitat(unittest.TestCase):
    def test_all_locations(self):
        stock=halifax.parse(original(halifax.BUNDLE))[3]
        profiles=set()
        for spot in SPOTS:
            world=copy.deepcopy(stock)
            ground=next(l for l in world['layers'] if 'physics' in l['tags'])
            river.populate(world,spot)
            top=configure(world,spot,ground)
            profiles.add(tuple(top))
            self.assertAlmostEqual(top[1200], WATER[spot.slug][-1], delta=16 if spot.slug=='jetty' else 0)
            import tide
            tide.spawns(world)
            lift_spawns(world,ground,top)
            for hour in (1,2,4,8):
                points=[(p["x"],p["y"]) for s in world["spawns"] if s["timesOfDay"] & hour for p in s["points"]]
                self.assertEqual(len(points),len(set(points)),(spot.slug,hour))
            for spawn in world['spawns']:
                b=spawn['worldBounds']
                for p in spawn['points']:
                    self.assertTrue(b["x"] <= p["x"] <= b["x"]+b["width"],spawn["fish"])
                    self.assertTrue(b['y'] <= p['y'] <= b['y']+b['height'],spawn['fish'])
                    ix=int(p['x']+920)
                    self.assertGreater(p['y'],1-top[ix],(spot.slug,spawn['fish']))
                    if spawn['fish']=='halifax-flounder':
                        self.assertLessEqual(p['y']+top[ix],20)
        self.assertEqual(len(profiles),6)

    def test_rare_leap(self):
        crossings=[path(dict(pod,returning=back),member)
                   for pod in PODS for member in range(pod['size']) for back in (False,True)]
        peaks=[max(frame[2] for frame in track) for track in crossings]
        self.assertEqual(sum(y>0 for y in peaks),1)
        self.assertGreater(min(peaks),-8)

class RiverDetail(unittest.TestCase):
    def test_continuous_depth(self):
        from bed import water
        from habitat import LIGHT, tone
        for spot in SPOTS:
            for light in LIGHT:
                img=water(light,spot.slug)
                # Last column is sampled away from most of the light shafts.
                column=list(img.crop((1964,0,1965,373)).get_flattened_data())
                self.assertGreater(len(set(column)),25,(spot.slug,light))
                self.assertEqual(column[-1],(*tone(WATER[spot.slug][1],light),255))
                self.assertEqual(img.getchannel('A').getextrema(),(255,255))

    def test_wildlife_scale(self):
        import life, lagoon
        from unittest.mock import patch
        poses=life.crab_frames()
        self.assertEqual(len({p.tobytes() for p in poses}),3)
        for p in poses:
            self.assertLessEqual(p.width,16)      # half a redfish, not twice a pinfish
            self.assertEqual(p.getbbox()[3],p.height)
        with patch.object(life,'track',side_effect=lambda *args:args):
            animals=lagoon.residents(SPOTS[0],{'pos':dict(x=0,z=38)},())
        _,_,root,pics,actions=next(a for a in animals if a[0]=='Manatee')
        self.assertAlmostEqual(pics[0].width,PODS[0]['length'],delta=8)
        peak=max(root[1]+y+pics[0].height/2 for _,_,y,_ in actions[1][1])
        self.assertTrue(0<peak<=4)
