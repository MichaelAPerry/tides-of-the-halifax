"""Shared helpers: reading the game's bundles and building one location scene."""
import hashlib
import os
from pathlib import Path
import tempfile

import UnityPy
from shore import TIMES

UnityPy.config.FALLBACK_UNITY_VERSION = "6000.3.26f1"
# The launcher finds the game itself. The tests use this path, or the one in CASTNCHILL.
ROOT = Path(os.environ.get("CASTNCHILL", "/mnt/c/Program Files (x86)/Steam/steamapps/common/Cast n Chill"))
BUNDLE = (
    ROOT
    / "castnchill_Data/StreamingAssets/aa/StandaloneWindows64/locations#main_assets_ocean1-spot3-safetycove.bundle"
)
STOCK = "b4983e1314722b41dcf420fe08d1a19ed23ffc535483aa6179681ca28eca4128"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def parse(data, name=None):
    env = UnityPy.load(data) if isinstance(data, bytes) else data
    objects = {o.path_id: o for o in env.objects}
    (config,) = [
        o
        for o in objects.values()
        if o.type.name == "MonoBehaviour"
        and (name is None or o.read_typetree()["m_Name"] == name)
    ]
    return env, objects, config, config.read_typetree()


def rgba(tex):
    """Decode our uncompressed RGBA32 sprites without UnityPy's audio/export hooks."""
    from PIL import Image
    require(tex.m_TextureFormat==4 and tex.m_MipCount==1, "Expected RGBA32")
    return Image.frombytes("RGBA",(tex.m_Width,tex.m_Height),bytes(tex.image_data)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)

def textures(objects, layer):
    for v in layer["variants"]:
        sprite = objects[v["sprite"]["m_PathID"]].read()
        yield v["name"], sprite.m_RD.texture.read()


def build(data, populate=None):
    require(digest(data) == STOCK, "Expected unmodified Steam 1.3.1(174) Safety Cove")
    env, objects, config, scene = parse(data)
    bank = scene["layers"][76]
    require(bank["name"] == "+38_layer-6795", "Unexpected layer")
    bank["pos"]["y"] = 0.0
    bank["segments"] = [dict(x=x, y=310) for x in (0, 81, 1079)]
    # Keep physics, submerged layers and the animated sky. Preserve all spawns.
    from scenery import KEEP, REPLACE
    scene["layers"] = [
        l
        for l in scene["layers"]
        if l is bank
        or l["pos"]["y"] < -10
        or l["pos"]["z"] >= 67
        or "physics" in l["tags"]
        or l["name"] in KEEP
        or l["name"] in REPLACE
    ]
    from harbour import register
    from region import SPOTS
    from copy import deepcopy

    scenes = [deepcopy(scene) for spot in SPOTS]
    if populate:
        for spot, world in zip(SPOTS, scenes):
            populate(world, spot)
    register(env, config, scenes)
    result = env.file.save(packer="lz4")
    loaded = UnityPy.load(result)
    for spot, world in zip(SPOTS, scenes):
        verify(loaded, world, spot)
    return result


def verify(data, expected, spot):
    env, objects, _, scene = parse(data, expected["m_Name"])
    require(scene == expected, "Scene did not round-trip")
    (bank,) = [l for l in scene["layers"] if l["name"] == "+38_layer-6795"]
    seen = set()
    for name, tex in textures(objects, bank):
        require(
            rgba(tex).tobytes() == spot.art(name).tobytes(), "Image mismatch " + name
        )
        seen.add(name)
    require(seen == set(TIMES), "Incomplete lighting cycle")
    print("Verified four lighting states and", len(scene["spawns"]), "spawn records")


def replace(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    require(Path(f.name).read_bytes() == data, "Staged bytes differ")
    os.replace(f.name, path)
