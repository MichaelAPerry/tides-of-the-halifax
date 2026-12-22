"""What each catch really is: size, behaviour, haunts and the law. The game's fish are built from this table.

Sizes: longest and heaviest from FishBase or the Florida Museum. Where Florida's record is lighter, the record is the
ceiling and the length is scaled to match (weight goes with the cube of length). `e` marks an estimate.
Rules: Florida Atlantic state waters, Northeast region, read 22 December 2026. Sources in BIO-COMPENDIUM.md section 10.
"""
from dataclasses import dataclass
from functools import lru_cache
from itertools import product


@dataclass(frozen=True)
class Fish:
    typical: tuple      # usual catch here: inches, pounds
    small: tuple        # smallest worth a bite: inches, pounds
    longest: float      # inches (wing to wing for rays)
    heaviest: float     # pounds
    law: str            # what you may keep
    idle: str           # stock behaviours, chosen to match the animal
    chase: str
    fight: str
    flee: str
    rarity: str
    source: str

    def ceiling(self, cap=None):
        """(inches, pounds) at the top of the game's range."""
        if cap and cap < self.heaviest:
            return round(self.longest * (cap / self.heaviest) ** (1 / 3), 1), cap
        return self.longest, self.heaviest

    def length_at(self, pounds):
        return self.longest * (pounds / self.heaviest) ** (1 / 3)


# Florida all-tackle records, pounds (catchafloridamemory.com). Lizardfish and others without one have no entry.
RECORD = {
    "sheepshead": 15.13, "whiting": 2.8, "blacktip": 152.13, "mangrove-snapper": 17, "hardhead": 4.5, "sailcat": 9,
    "flounder": 20.56, "redfish": 52.31, "jack-crevalle": 57, "lane-snapper": 6.38, "black-drum": 96,
    "seatrout": 17.44, "snook": 45.75, "tarpon": 243.19, "croaker": 4.94,
    "cutlassfish": 8.1,       # world record; Florida keeps none
    "grouper": 6,             # e: young gags inside the river; the big ones live offshore
    "bull-shark": 92,         # e: a six-footer. The estuary is a nursery; adults are not modelled
}

FISH = {
    "sheepshead": Fish((15, 3), (7, .3), 29.5, 21.2, "12 in minimum, 8 a day",
                       "hoverer", "tentative", "diver", "stoic", "common", "FM"),
    "whiting": Fish((12, .8), (6, .1), 19.7, 2.4 * 1.17, "no size limit",
                    "hoverer", "steady", "zigzag", "cautious", "common", "FB"),
    "bonnethead": Fish((36, 8), (14, 1), 59.1, 23.8, "no minimum, 1 shark a day",
                       "predator", "steady", "charger", "ninja", "uncommon", "FM"),
    "sharpnose": Fish((28, 5), (12, .5), 43.3, 16.1, "no minimum, 1 shark a day",
                      "predator", "aggressive", "zigzag", "ninja", "uncommon", "FM"),
    "blacktip": Fish((48, 22), (24, 3), 112.6, 270.7, "no minimum, 1 shark a day",
                     "predator", "aggressive", "breacher", "ninja", "rare", "FB"),
    "mangrove-snapper": Fish((12, 1), (5, .1), 35, 44.1, "10 in minimum, 5 a day",
                             "school", "skittish", "diver", "ninja", "common", "FB"),
    "pinfish": Fish((7, .25), (3, .03), 15.7, 3.3, "no size limit",
                    "school", "tentative", "zigzag", "goldfish", "common", "FB"),
    "spadefish": Fish((10, .5), (4, .1), 35.8, 19.8, "no size limit",
                      "school", "tentative", "diver", "cautious", "common", "FB"),
    "lizardfish": Fish((12, .5), (5, .1), 21.2, 1.98, "no size limit",
                       "ambusher", "aggressive", "zigzag", "stoic", "common", "FB"),
    "hardhead": Fish((12, .8), (6, .15), 27.6, 12.1, "no size limit",
                     "drifter", "steady", "diver", "stoic", "common", "FB"),
    "sailcat": Fish((20, 3.5), (8, .3), 27.2, 9.7, "no size limit",
                    "drifter", "steady", "diver", "stoic", "uncommon", "FB"),
    "flounder": Fish((16, 2), (8, .3), 32.7, 20.5 * 1.003, "14 in minimum, 5 a day, closed 15 Oct to 30 Nov",
                     "ambusher", "steady", "diver", "ghost", "uncommon", "FB"),
    "redfish": Fish((27, 8), (10, .5), 61, 99.2, "18 to 27 in, 1 a day",
                    "drifter", "aggressive", "charger", "cautious", "uncommon", "FM"),
    "ray": Fish((12, 1.5), (6, .3), 24, 10.8, "no size limit",
                "drifter", "tentative", "diver", "stoic", "uncommon", "FB, wing to wing"),
    "jack-crevalle": Fish((22, 6), (8, .4), 48.8, 70.5, "no size limit",
                          "school", "aggressive", "charger", "ninja", "uncommon", "FB"),
    "puffer": Fish((8, .5), (3, .05), 11.8, 1.6, "may not be kept in Volusia County",
                   "hoverer", "tentative", "zigzag", "stoic", "uncommon", "FB, weight e"),
    "lane-snapper": Fish((10, .6), (5, .1), 23.6, 7.7, "8 in minimum, 10 a day",
                         "school", "skittish", "diver", "cautious", "uncommon", "FB"),
    "grouper": Fish((16, 2), (8, .3), 57.1, 80.5, "24 in minimum, so these all go back",
                    "ambusher", "aggressive", "diver", "stoic", "rare", "FB, gag"),
    "cutlassfish": Fish((36, 1), (14, .1), 92.1, 11, "no size limit",
                        "predator", "aggressive", "zigzag", "ninja", "rare", "FB"),
    "black-drum": Fish((20, 4), (8, .3), 66.9, 113.1, "14 to 24 in, 5 a day, one may be over 24",
                       "drifter", "tentative", "diver", "stoic", "uncommon", "FB"),
    "seatrout": Fish((16, 1.4), (8, .2), 39.4, 17.4 * 1.003, "15 to 19 in, 3 a day",
                     "predator", "aggressive", "breacher", "cautious", "common", "FM"),
    "snook": Fish((26, 6), (12, .6), 55.1, 53.6, "28 to 32 in, 1 a day, closed 15 Dec to 31 Jan and Jun to Aug",
                  "ambusher", "aggressive", "breacher", "ghost", "rare", "FB"),
    "tarpon": Fish((51, 48), (26, 7), 98.4, 355, "catch and release only; over 40 in it stays in the water",
                   "school", "aggressive", "breacher", "ninja", "rare", "FB"),
    "croaker": Fish((11, .7), (5, .1), 21.7, 5.7, "no size limit, 50 a day",
                    "school", "steady", "diver", "goldfish", "common", "FB"),
    "bull-shark": Fish((40, 16), (27, 5), 141.7, 698, "54 in to the fork, 1 shark a day",
                       "predator", "aggressive", "charger", "stoic", "rare", "FB"),
    "cownose-ray": Fish((26, 14), (14, 2.5), 47.2, 80, "no size limit",
                        "school", "steady", "charger", "cautious", "uncommon", "FB width, weight e"),
    "sea-robin": Fish((7, .16), (3, .02), 9.8, .45, "no size limit found",
                      "hoverer", "steady", "zigzag", "goldfish", "uncommon", "FB, leopard sea robin, weight e"),
    "toadfish": Fish((9, .75), (4, .07), 17, 4.9, "no size limit found",
                     "ambusher", "aggressive", "diver", "stoic", "uncommon", "FB"),
}


def limits(k):
    """(shortest, longest, lightest, heaviest) in the game."""
    f = FISH[k]
    long, heavy = f.ceiling(RECORD.get(k))
    return f.small[0], long, f.small[1], heavy


# The game's five weight classes and where they start, in pounds.
CLASSES = (("s", 0), ("m", 1), ("l", 5), ("xl", 20), ("xxl", 60))
SCALE = .8        # game pixels per inch under water. A 27 in redfish is 21 px


def classes(k):
    """[(class, sprite length in px)] for the weights this fish can reach."""
    lo, hi = FISH[k].small[1], limits(k)[3]
    out = []
    for i, (name, start) in enumerate(CLASSES):
        end = CLASSES[i + 1][1] if i + 1 < len(CLASSES) else 1e9
        a, b = max(lo, start), min(hi, end)
        if a < b or (i == 0 and lo < end):
            px = FISH[k].length_at((max(a, .01) * b) ** .5) * SCALE
            out.append((name, max(8, min(61, round(px)))))
    return out


def interpolate(table, score):
    x = score / 100
    p = table["pivot"]
    if x <= p:
        return table["min"] + (table["avg"] - table["min"]) * x / p
    return table["avg"] + (table["max"] - table["avg"]) * (x - p) / (1 - p)


def _table(low, high, usual, pivot):
    # Solve the segment containing score 70 for its value at the pivot.
    if pivot >= .7:
        avg = low + (usual - low) * pivot / .7
    else:
        avg = high - (high - usual) * (1 - pivot) / .3
    return dict(min=low, avg=avg, max=high, pivot=pivot)


@lru_cache(None)
def curves(k):
    """Fit the two game tables once per species, keeping score 70 ordinary."""
    fish = FISH[k]
    lo, hi, light, heavy = limits(k)
    inches, pounds = fish.typical
    scale = fish.longest**3 / fish.heaviest

    def tables(a, b, x, y):
        return (_table(lo, hi, inches * x, a), _table(light, heavy, pounds * y, b))

    def loss(params):
        a, b, x, y = params
        # Leave room for rounding when Unity stores the tables as floats.
        if not (.1 <= a <= b <= .99 and .851 <= x <= 1.149 and .851 <= y <= 1.149):
            return float('inf')
        length, weight = tables(*params)
        if any(t['avg'] <= t['min'] or t['avg'] >= t['max'] for t in (length, weight)):
            return float('inf')
        errors = [abs(scale * interpolate(weight, s) / interpolate(length, s)**3 - 1)
                  for s in range(10, 101)]
        # Balance worst and mean error. Penalize large upper-half misses
        # separately so a poor match at the smallest sizes cannot mask them.
        return max(errors) + max(0, max(errors[40:]) - .5) + 2 * sum(errors) / len(errors)

    # Refine both pivots and both usual sizes together at decreasing step sizes.
    best = (.7, .8, 1., 1.)
    for step in (.05, .02, .01, .005, .002, .001):
        for _ in range(5):
            choices = product(*[(v, round(v - step, 4), round(v + step, 4)) for v in best])
            candidate = min(choices, key=loss)
            if candidate == best:
                break
            best = candidate
    return tables(*best)


def weight_at(k, percent):
    return interpolate(curves(k)[1], percent)
