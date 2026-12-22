"""Rusty's side of the river: spots and a rod unlocked by tipping, two new mounts for his wall, and the rules.

The stock game does this with "keys": a key names the catches (or the spot) that earn it, and the next tip in Rusty's
jar uses it, says its lines and opens its item. Halifax adds its own keys and lines to the same tables.
In Halifax mode the two shop mounts are the river's own legends. The original game's files, with Evie-Jean's walleye
and Hank's king salmon, come back untouched when the player switches to it.
"""
from copy import copy, deepcopy

from biology import weight_at

BASE = 830100000000000600           # localization ids for the lines below
TROPHY = 90                         # size score that counts as a trophy

# spot: (catch all of these, where the hint shows on the locked pin, what Rusty says)
SPOT_KEYS = {
    "halifax-spot2": (("sheepshead", "pinfish", "mangrove-snapper", "spadefish"),
        "Sheepshead, pinfish, mangrove snapper and spadefish. Catch the lot at Harbour Village, then tip Rusty.",
        ("Sheepshead, snapper, spades and a pinfish? You've fished that pier clean, bud.",
         "Next bridge up is Dunlawton. Drum lie up on them oyster bars, and you'll hear 'em before you see 'em.",
         "Mind the bird island. She's closed January through August so the pelicans can nest in peace.")),
    "halifax-spot3": (("black-drum",),
        "Catch a black drum at Dunlawton Bridge, then tip Rusty.",
        ("A drum! Did ya hear it grumble? Whole hull'll hum when a school goes under ya.",
         "Try Spruce Creek next. Water's brown as sweet tea and the reds nose right up in the grass.",
         "Go at dawn or dusk when she's drained out. The fiddlers come out by the hundred.")),
    "halifax-spot6": (("redfish", "lizardfish"),
        "Catch a redfish and a lizardfish in Spruce Creek, then tip Rusty.",
        ("Now that's a redfish. Copper as a new penny, with that big black spot on the tail.",
         "And a lizardfish! Ugliest fella in the creek. Sits on the sand grinnin' till supper swims by.",
         "Run on down to Disappearin' Island. She's a sandbar at low water and barely a rumour at high.")),
    "halifax-spot4": (("ray", "cownose-ray"),
        "Catch both rays at Disappearing Island, the stingray and the cownose, then tip Rusty.",
        ("Both rays! Shuffle yer feet when ya wade out there. The stingers ain't mean, just startled.",
         "Cownose is the flyin' one. Got a face like a heifer and teeth like pavin' stones, for the clams.",
         "You're ready for the Lighthouse. Clean ocean water pushes in there on the flood.",
         "Look for jacks crashin' bait. Hang on when ya find 'em.")),
    "halifax-spot5": (("jack-crevalle",),
        "Catch a jack crevalle at the Lighthouse, then tip Rusty.",
        ("Arms sore yet? Pound for pound there ain't much that pulls like a jack.",
         "Only one place left, and it's the big one. North Jetty.",
         "Come dawn and dusk the mullet pile up against them rocks, and everything with teeth comes to dinner.")),
}
ROD = "halifax-rod"
ROD_NAME = "Inlet Runner"
ROD_DESC = "Salt-proof, clear leader, strong enough for the inlet. Snook won't see it comin'."
ROD_KEY = (("snook",), (
    "Ya landed a snook? Them fish see a line like you'd see a rope across the road.",
    "I had a rod built for that water. Clear leader, plenty o' backbone. Calls herself the {rod}.",
    "She's on the rack when you're ready."))
# The law, and two good stories, told once each when they matter: (catch, lines).
RULES = {
    "halifax-tale-toadfish": ("toadfish", (
        "Toadfish! Now there's a face. Fella's step-dad hauled one up just the other day and near fell off the dock.",
        "Mind them spines on his back, they'll sting ya good. Then put him back on his rock. He's got a hole to guard.")),
    "halifax-tale-sea-robin": ("sea-robin", (
        "Sea robin, eh? Fish with wings and feelers. Walks along the bottom like he lost his keys.",
        "Folks drop 'em in a bucket just so somebody'll believe 'em.")),
    "halifax-rule-puffer": ("puffer", (
        "Puffer, huh? Let him go, bud. Can't keep a puffer anywhere in Volusia County, and you wouldn't want to.",
        "There's poison in 'em that cookin' don't touch. State shut it down after folks got real sick.")),
    "halifax-rule-redfish": ("redfish", (
        "Down here ya keep a red between eighteen and twenty-seven inches, one a day.",
        "Anything longer is a breeder. She goes back so there's reds next year.")),
    "halifax-rule-snook": ("snook", (
        "Snook's twenty-eight to thirty-two inches, one a day, and closed all summer and over Christmas.",
        "Summer's when they spawn, right there in the inlet.")),
    "halifax-rule-grouper": ("grouper", (
        "Them little gags are just kids. River's their nursery, then they head for the offshore ledges.",
        "Twenty-four inches to keep one, so I'd say you're a few years early.")),
    "halifax-rule-bull-shark": ("bull-shark", (
        "Bull shark pup! They're born small and come up the river where the big sharks won't follow.",
        "Lagoon next door's one of their main nurseries on this whole coast.")),
}
MOUNTS = {          # slot: fish, home spot, hours (time-of-day flags), Rusty before, Rusty after
    1: ("black-drum", "dunlawton", 8, (
        "That empty board? That's for <style=hint>Old Boomer</style>.",
        "Biggest <style=hint>black drum</style> on the river. Lives under the Dunlawton Bridge and only stirs at <style=hint>night</style>.",
        "Folks campin' on the causeway thought it was a boat engine. Nope. Just him, grumblin'.",
        "State record's ninety-six pounds, outta Fernandina. Take the <style=hint>Horizon Caster</style>. You'll need XXL.",
        "Bring me one over <style=hint>{weight} pounds</style> and I'll have a replica made up. He goes back, mind. Fish that old has earned it."),
        ("Well, listen to that. Quiet as a church out there tonight, 'cause you went and met Old Boomer.",
         "Over {weight} pounds o' drum. Fish like that can be older than you are.",
         "Looks good up there. I keep expectin' him to hum.")),
    2: ("tarpon", "jetty", 5, (
        "See that second board? I've had it up there for years. That one's for the <style=hint>Silver King</style>.",
        "That's a <style=hint>tarpon</style>, bud. Scales big as yer palm, and he can breathe air when the water goes bad.",
        "He follows the mullet to the <style=hint>North Jetty</style>. <style=hint>Dawn and dusk</style>, low water, when the bait's packed on the rocks.",
        "Ya can't keep one. Over forty inches he don't even leave the water. That's the law, and it's a good one.",
        "So it's a replica or nothin'. Over <style=hint>{weight} pounds</style>. Take the <style=hint>Horizon Caster</style> for XXL. When he jumps, give him line."),
        ("You're shakin'. That's how I know it's true.",
         "The Silver King, over {weight} pounds, and swimmin' free again by supper.",
         "Took me thirty years o' lookin' at an empty board. Thank ya, bud.")),
}


def pounds(k):
    """A trophy's weight, rounded down to five for Rusty."""
    return int(weight_at(k, TROPHY) // 5 * 5)


def lines():
    """{localization key: text} for everything Rusty says here."""
    out = {}
    for key, (_, _, said) in SPOT_KEYS.items():
        for i, s in enumerate(said):
            out["halifax/key/%s_%s" % (key, "abcdef"[i])] = s
    for i, s in enumerate(ROD_KEY[1]):
        out["halifax/key/%s_%s" % (ROD, "abcdef"[i])] = s.format(rod=ROD_NAME)
    for key, (_, said) in RULES.items():
        for i, s in enumerate(said):
            out["halifax/key/%s_%s" % (key, "abcdef"[i])] = s
    for slot, (fish, _, _, before, after) in MOUNTS.items():
        for part, said in (("intro", before), ("win", after)):
            for i, s in enumerate(said):
                out["halifax/trophy%d/%s/%02d" % (slot, part, i + 1)] = s.replace("{weight}", str(pounds(fish)))
    return out


def add(tables, table, new, pointer, picture, items):
    """Keys, the rod and its levels. tables: title -> pointer list; table(title) -> {id: (object, tree)}."""
    locations = {t["id"]: (o, t, p) for o, t, p in items}
    keys = table("Key")

    def key(ident, order, fish=(), item=None):
        src, stock = keys["river1-spot2"]      # the "catch them all" kind
        t = deepcopy(stock)
        t.update(m_Name=ident, id=ident, order=order, fish=["halifax-" + f for f in fish],
                 item=item or {"m_FileID": 0, "m_PathID": 0}, bundles={"list": ["main"]})
        t["activatedJournalFlag"]["key"] = ident + "-key-used"
        o = new(src)
        o.save_typetree(t)
        p = pointer(o.path_id)
        tables["Key"].append(p)
        return p

    for i, (ident, (fish, _, _)) in enumerate(SPOT_KEYS.items()):
        obj, tree, ptr = locations[ident]
        tree["keys"] = [key(ident, 30 + i, fish, ptr)]
        obj.save_typetree(tree)

    # The rod: the blue baitcaster's build, a fluoro line and a size range no stock rod has.
    rods = table("Rod")
    src, stock = rods["rod03"]
    rod = deepcopy(stock)
    levels = {"strength": ("RodStrength", "weight", (20, 23, 26, 30, 34, 38), 40),
              "length": ("RodLength", "spoolDistance", (280, 310, 345, 380, 415), 60)}
    for part, (title, field, values, cost) in levels.items():
        lsrc, lstock = table(title)["rod03.0"]
        rod[part]["levels"] = []
        for n, v in enumerate(values):
            t = deepcopy(lstock)
            t.update(m_Name="%s.%d" % (ROD, n), id="%s.%d" % (ROD, n), cost=cost * n if part == "strength" else cost * (n > 0))
            t[field] = type(lstock[field])(v)
            if part == "length":
                t["breakDistance"] = float(v + 100)
            o = new(lsrc)
            o.save_typetree(t)
            tables[title].append(pointer(o.path_id))
            rod[part]["levels"].append(pointer(o.path_id))
    size = {}
    for _, t in rods.values():
        for p, name in zip(t["sizes"], {"rod04": "sml", "rod06": ("l", "xl")}.get(t["id"], ())):
            size[name] = p
    rod.update(m_Name=ROD, id=ROD, order=9, altIds=[], altName="", cost=900, bundles={"list": ["main"]},
               sizes=[size["m"], size["l"], size["xl"]], lineType=deepcopy(rods["rod04"][1]["lineType"]))
    rod["viewedJournalFlag"]["key"] = ROD + "-viewed"
    for field, suffix in (("displayName", ""), ("description", "-desc")):
        rod[field]["m_TableReference"]["m_TableCollectionName"] = "Items"
        rod[field]["m_TableEntryReference"].update(m_Key=ROD + suffix, m_KeyId=0)
    for field in ("sprite", "gameSprite"):
        rod[field] = picture(rod[field], "rod-" + field, lambda w, h, stock: coral(stock))
    o = new(src)
    ptr = pointer(o.path_id)
    rod["keys"] = [key(ROD, 40, ROD_KEY[0], ptr)]
    o.save_typetree(rod)
    tables["Rod"].append(ptr)
    for i, (ident, (fish, _)) in enumerate(RULES.items()):
        key(ident, 50 + i, (fish,))


def coral(img):
    """The blue rod's own picture, turned to a sun-faded coral."""
    out = img.convert("RGBA")
    out.putdata([(min(255, round(b * 1.05)), round(g * .82), round(r * .9 + 18), a) if a and b > r + 12 else (r, g, b, a)
                 for r, g, b, a in out.get_flattened_data()])
    return out


def shop(env):
    """Rusty's shop in core_assets_all.bundle: his new lines, the two mounts and what they ask for."""
    objs = {o.path_id: o for o in env.objects}
    dialogue, shops = [], []
    for o in env.objects:
        if o.type.name != "MonoBehaviour":
            continue
        t = o.read_typetree()
        if t.get("m_Name") == "Dialogue" and "trophyIntro" in t:
            dialogue.append((o, t))
        elif "trophy2Key" in t:
            shops.append((o, t))
    if len(dialogue) != 1 or len(shops) != 2:
        raise ValueError("Rusty's shop not found")
    (talk, d), = dialogue
    sample = d["trophyIntro"]["items"][0]

    def say(name):
        s = deepcopy(sample)
        s["m_TableEntryReference"].update(m_KeyId=0, m_Key=name)
        return s
    said = list(lines())
    for field, start in (("trophyIntro", "halifax/trophy1/intro/"), ("trophyWin", "halifax/trophy1/win/"),
                         ("trophy2Intro", "halifax/trophy2/intro/"), ("trophy2Win", "halifax/trophy2/win/")):
        d[field]["items"] = [say(k) for k in said if k.startswith(start)]
    for ident in [*SPOT_KEYS, ROD, *RULES]:
        entry = deepcopy(d["keys"][0])
        entry.update(id=ident, items=[say(k) for k in said if k.startswith("halifax/key/%s_" % ident)])
        d["keys"].append(entry)
    talk.save_typetree(d)

    from travelmap import store
    from fish import fish as draw
    from PIL import Image, ImageEnhance
    done = {}

    def new(src, tree):
        o = copy(src)
        o.path_id = BASE + 5000 + len(done)
        if o.path_id in objs:
            raise ValueError("Duplicate object")
        src.assets_file.objects[o.path_id] = o
        objs[o.path_id] = done[o.path_id] = o
        o.save_typetree(tree)
        return {"m_FileID": 0, "m_PathID": o.path_id}

    goals = {}
    for slot, (fish, *_ ) in MOUNTS.items():
        # A trophy goal of our own, used only by the wall. It is not in the achievement table.
        src = objs[shops[0][1]["trophy%d" % slot]["achievement"]["m_PathID"]]
        t = src.read_typetree()
        t.update(m_Name="halifax-%s-trophy" % fish, id="halifax-%s-trophy" % fish, fish={"id": "halifax-" + fish})
        goals[slot] = new(src, t)
        name = {1: "shop-trophy-fish", 2: "shop-trophy-king"}[slot]
        (tex,) = [o for o in env.objects if o.type.name == "Texture2D" and o.peek_name() == name]
        tt = tex.read_typetree()
        w, h = tt["m_Width"], tt["m_Height"]
        img = draw(fish, w - 2, h - 2)
        if slot == 2:
            img = img.transpose(Image.Transpose.FLIP_LEFT_RIGHT)     # the stock king faces left too
        alpha = img.getchannel("A")
        img = ImageEnhance.Brightness(ImageEnhance.Color(img.convert("RGB")).enhance(.85)).enhance(.78).convert("RGBA")
        img.putalpha(alpha)
        full = Image.new("RGBA", (w, h))
        full.paste(img, (1, 1))
        store(tex, tt, full)
        for o in env.objects:       # the stock outline is cut to the walleye: draw the whole picture
            if o.type.name == "Sprite" and o.peek_name() == name:
                from river import quad
                st = o.read_typetree()
                quad(st)
                o.save_typetree(st)
    for o, t in shops:
        for slot in MOUNTS:
            t["trophy%d" % slot]["achievement"] = goals[slot]
        o.save_typetree(t)
    # The second board goes up with the last spot, as Hank's went up with Safety Cove.
    seen = {t["trophy2Key"]["m_PathID"] for _, t in shops}
    for pid in seen:
        src = objs[pid]
        t = src.read_typetree()
        t.update(m_Name="halifax-spot5", id="halifax-spot5", fish=["halifax-jack-crevalle"])
        t["activatedJournalFlag"]["key"] = "halifax-spot5-key-used"
        ref = new(src, t)
        for o, s in shops:
            if s["trophy2Key"]["m_PathID"] == pid:
                s["trophy2Key"] = ref
                o.save_typetree(s)
