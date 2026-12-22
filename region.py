"""Boat fishing spots, ordered from the home dock. Coordinates are game map pixels."""

from dataclasses import dataclass
from uuid import uuid5, NAMESPACE_URL
from shore import shore
from coast import coast


@dataclass(frozen=True)
class Spot:
    index: int
    slug: str
    title: str
    x: int
    y: int
    hint: str
    catches: str = ""

    @property
    def id(self):
        return f"halifax-spot{self.index}"

    @property
    def name(self):
        return f"Halifax-Spot{self.index}-" + self.title.replace(" ", "")

    @property
    def guid(self):
        return uuid5(NAMESPACE_URL, "halifax-river/" + self.id).hex

    def art(self, time):
        """The shoreline painting. Its trees, grass and birds are left out: life.py draws them moving."""
        return self.painting(time, ())

    def far(self, time):
        """The far shore, on its own layer well behind the bank so it moves apart from it. wind.py drifts the clouds."""
        from atmosphere import backdrop
        from PIL import Image
        return backdrop(Image.new("RGBA", (1080, 310)), self.index, time)

    def painting(self, time, show=("tree", "grass")):
        import estuary

        before, estuary.SHOW = estuary.SHOW, set(show)
        try:
            base = shore(time) if self.index == 1 else coast(self.slug, time)
            estuary.details(base, self.slug, time)
        finally:
            estuary.SHOW = before
        return base

    def has(self, k):
        return not self.catches or k in self.catches.split()


SPOTS = [
    Spot(
        1,
        "harbour",
        "Harbour Village",
        79,
        -69,
        "Fish the pier from the river. Try fiddler crabs for sheepshead.",
        "sheepshead spadefish mangrove-snapper pinfish whiting flounder hardhead croaker puffer lane-snapper sea-robin",
    ),
    Spot(
        2,
        "dunlawton",
        "Dunlawton Bridge",
        124,
        -67,
        "Cast toward the bridge pilings at Port Orange.",
        "black-drum sheepshead snook seatrout redfish croaker mangrove-snapper sailcat hardhead flounder toadfish",
    ),
    Spot(
        3,
        "creek",
        "Spruce Creek",
        70,
        -51,
        "Work a jig along the marsh edge.",
        "redfish seatrout flounder lizardfish ray hardhead sailcat snook bull-shark black-drum",
    ),
    Spot(
        4,
        "lighthouse",
        "Ponce Inlet Lighthouse",
        55,
        -68,
        "Look for snapper and sheepshead along the shoreline.",
        "jack-crevalle sharpnose bonnethead cutlassfish lane-snapper mangrove-snapper whiting snook pinfish sea-robin",
    ),
    Spot(
        5,
        "jetty",
        "North Jetty",
        36,
        -78,
        "Try mullet or cut bait along the rocks.",
        "tarpon bull-shark blacktip snook jack-crevalle redfish spadefish sheepshead grouper toadfish",
    ),
    Spot(
        6,
        "island",
        "Disappearing Island",
        4,
        -65,
        "Watch for rays along the sandbar.",
        "ray cownose-ray whiting flounder lizardfish pinfish bonnethead puffer seatrout croaker",
    ),
]
